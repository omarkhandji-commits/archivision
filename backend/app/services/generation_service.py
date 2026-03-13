from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.core.exceptions import ArchivisionError
from app.db.session import SessionLocal
from app.models.generation import Generation
from app.schemas.generation import GenerationCreate, GenerationType
from app.services.replicate_service import ReplicateService
from app.utils.prompts import (
    build_exterior_prompt_en,
    build_interior_prompt_en,
    normalize_room_type,
)


logger = logging.getLogger(__name__)


def _ensure_results_dir(results_dir: str) -> Path:
    path = Path(results_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def create_generation(
    db: Session,
    payload: GenerationCreate,
    results_dir: str,
) -> Generation:
    generation = Generation(
        project_id=payload.project_id,
        type=payload.type,
        status="queued",
        params={
            "style": payload.style,
            "room_type": payload.room_type,
        },
        input_path=payload.input_path,
    )
    db.add(generation)
    db.commit()
    db.refresh(generation)
    logger.info(
        "generation_created",
        extra={
            "generation_id": generation.id,
            "project_id": generation.project_id,
            "generation_type": generation.type,
        },
    )
    return generation


def get_generation(db: Session, generation_id: int) -> Generation | None:
    return db.query(Generation).filter(Generation.id == generation_id).first()


def run_generation_task(
    generation_id: int,
    results_dir: str,
    extra_params: dict[str, Any] | None = None,
) -> None:
    with SessionLocal() as db:
        generation = (
            db.query(Generation).filter(Generation.id == generation_id).first()
        )
        if not generation:
            return

        try:
            logger.info(
                "generation_task_started",
                extra={"generation_id": generation.id, "project_id": generation.project_id},
            )
            run_generation(db, generation, results_dir, extra_params=extra_params)
        except ArchivisionError as exc:
            _mark_generation_failed(db, generation, str(exc.message))
        except Exception as exc:  # pragma: no cover - garde-fou
            _mark_generation_failed(
                db,
                generation,
                "Une erreur inattendue est survenue pendant la génération.",
                model_used=f"unexpected_error:{type(exc).__name__}",
            )


def run_generation(
    db: Session,
    generation: Generation,
    results_dir: str,
    extra_params: dict[str, Any] | None = None,
) -> Generation:
    service = ReplicateService()

    params = generation.params or {}
    style = params.get("style")
    room_type = params.get("room_type")

    prompt = _build_prompt_for_generation(
        generation_type=generation.type,
        style=style,
        room_type=room_type,
    )

    kind = "exterior" if generation.type == "exterieur" else "interior"

    merged_extra: dict[str, Any] = dict(extra_params) if extra_params else {}
    if kind == "interior":
        merged_extra.setdefault("type_room", normalize_room_type(room_type))

    generation.status = "processing"
    generation.failure_reason = None
    generation.started_at = datetime.now(timezone.utc)
    db.add(generation)
    db.commit()
    db.refresh(generation)

    result = service.generate(
        kind=kind,
        image_path=generation.input_path or "",
        prompt_en=prompt,
        extra_params=merged_extra,
    )

    urls = result["output_urls"]
    output_url = urls[0] if urls else None

    # Télécharger localement le premier rendu si possible
    local_filename: str | None = None
    if output_url:
        results_base = _ensure_results_dir(results_dir)
        try:
            with httpx.Client(timeout=60) as client:
                resp = client.get(output_url)
                resp.raise_for_status()
                # On dérive une extension simple depuis l'URL ou le Content-Type
                ext = ".webp"
                content_type = resp.headers.get("content-type", "")
                if "png" in content_type:
                    ext = ".png"
                elif "jpeg" in content_type or "jpg" in content_type:
                    ext = ".jpg"
                elif "webp" in content_type:
                    ext = ".webp"
                local_filename = f"generation-{generation.id}-0{ext}"
                target_path = results_base / local_filename
                target_path.write_bytes(resp.content)
        except Exception:
            logger.exception("Failed to download generated image from Replicate")
            local_filename = None

    generation.prompt_used = result["prompt_used"]
    generation.model_used = result["model_used"]
    generation.generation_version = (
        "v1_exterior_prompt" if generation.type == "exterieur" else "v1_interior_prompt"
    )
    generation.status = "completed" if local_filename else "failed"
    generation.output_path = local_filename
    if generation.status == "failed":
        generation.model_used = generation.model_used or "download_failed"
        generation.failure_reason = (
            "Le rendu a été généré mais son téléchargement local a échoué."
        )
    generation.finished_at = datetime.now(timezone.utc)
    if generation.started_at and generation.finished_at:
        start = generation.started_at
        end = generation.finished_at

        # Normalise les anciennes valeurs naïves (sans timezone) en UTC
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)

        generation.duration_seconds = int((end - start).total_seconds())
    db.add(generation)
    db.commit()
    db.refresh(generation)
    logger.info(
        "generation_finished",
        extra={
            "generation_id": generation.id,
            "project_id": generation.project_id,
            "generation_status": generation.status,
            "duration_seconds": generation.duration_seconds,
        },
    )
    return generation


def cleanup_old_results(db: Session, results_dir: str, days: int = 30) -> None:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    try:
        all_generations = db.query(Generation).all()
    except Exception:
        # Si le schéma ne correspond pas encore (premier démarrage, migration manquante),
        # on n'empêche pas l'application de démarrer.
        return

    base_dir = Path(results_dir)

    for gen in all_generations:
        created_at = gen.created_at
        if created_at is None:
            continue
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        if created_at >= cutoff:
            continue

        if gen.output_path:
            path = Path(gen.output_path)
            if not path.is_absolute():
                path = base_dir / gen.output_path
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass

        gen.status = "expired"
        gen.output_path = None
        db.add(gen)

    db.commit()


def _build_prompt_for_generation(
    generation_type: GenerationType,
    style: str | None,
    room_type: str | None,
) -> str:
    if generation_type == "exterieur":
        return build_exterior_prompt_en(style=style)
    return build_interior_prompt_en(room_type=room_type, style=style)


def _mark_generation_failed(
    db: Session,
    generation: Generation,
    reason: str,
    model_used: str | None = None,
) -> None:
    generation.status = "failed"
    generation.finished_at = datetime.now(timezone.utc)
    generation.output_path = None
    generation.model_used = model_used or generation.model_used
    generation.failure_reason = reason

    if generation.started_at and generation.finished_at:
        start = generation.started_at
        end = generation.finished_at
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        generation.duration_seconds = int((end - start).total_seconds())

    db.add(generation)
    db.commit()
    logger.warning(
        "generation_failed",
        extra={
            "generation_id": generation.id,
            "project_id": generation.project_id,
            "failure_reason": reason,
        },
    )

