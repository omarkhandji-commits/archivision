"""
Routes API pour le système de rendu professionnel.
Ces routes sont parallèles et ne modifient pas les routes existantes.
Logique de téléchargement/stockage = copie de l'ancien système (generation_service).
"""

import logging
import time
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.core.config import settings
from app.services.pro_rendering.exterior_pro import ExteriorProRenderer
from app.services.pro_rendering.interior_pro import InteriorProRenderer


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/pro", tags=["pro"])

_exterior_renderer = ExteriorProRenderer()
_interior_renderer = InteriorProRenderer()


def _download_and_store_image(replicate_url: str, prefix: str) -> str:
    """
    Télécharge l'image depuis Replicate et la sauvegarde dans results_dir.
    Même logique que generation_service.run_generation (ancien système).

    Returns:
        URL publique pour le frontend : /files/results/<filename>
    """
    replicate_url = str(replicate_url).strip()
    if not replicate_url.startswith(("http://", "https://")):
        raise ValueError(f"URL Replicate invalide (pas http(s)): {replicate_url[:80]}")

    results_base = Path(settings.results_dir)
    results_base.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=60) as client:
        resp = client.get(replicate_url)
        resp.raise_for_status()
        content_type = resp.headers.get("content-type", "")
        body = resp.content

    ext = ".webp"
    if "png" in content_type:
        ext = ".png"
    elif "jpeg" in content_type or "jpg" in content_type:
        ext = ".jpg"
    elif "webp" in content_type:
        ext = ".webp"

    timestamp = int(time.time())
    filename = f"{prefix}_{timestamp}{ext}"
    target_path = results_base / filename
    target_path.write_bytes(body)

    return f"/files/results/{filename}"


@router.post("/render/exterior")
async def render_exterior_pro(
    image: Annotated[UploadFile, File(description="Rendu 3D architectural")],
    seed: Annotated[int | None, Form()] = 42,
) -> dict:
    """
    Rendu extérieur professionnel (95-98% fidélité).

    Form-data:
        image: fichier image (rendu 3D architectural)
        seed: int (optionnel, défaut 42)
    """
    if not image:
        raise HTTPException(status_code=400, detail="Aucune image fournie")

    try:
        image_bytes = await image.read()
        replicate_url = _exterior_renderer.render(image_file=image_bytes, seed=seed or 42)
    except Exception as exc:  # pragma: no cover - dépend de Replicate
        raise HTTPException(
            status_code=500,
            detail=f"Erreur rendu extérieur PRO: {exc}",
        ) from exc

    try:
        image_url = _download_and_store_image(replicate_url, "pro_exterior")
    except Exception as exc:
        logger.exception("Téléchargement image PRO extérieur échoué")
        raise HTTPException(
            status_code=500,
            detail="Le rendu a été généré mais son téléchargement local a échoué.",
        ) from exc

    return {
        "status": "success",
        "image_url": image_url,
        "pipeline": "multi-controlnet-depth-ip-adapter",
        "fidelity": "95-98%",
        "seed": seed,
    }


@router.post("/render/interior")
async def render_interior_pro(
    image: Annotated[UploadFile, File(description="Pièce vide à meubler")],
    room_type: Annotated[str | None, Form()] = "living_room",
    style: Annotated[str | None, Form()] = "modern",
    seed: Annotated[int | None, Form()] = 42,
) -> dict:
    """
    Virtual staging professionnel (95-98% fidélité géométrie).

    Form-data:
        image: fichier image (pièce vide)
        room_type: living_room | bedroom | kitchen | dining_room | office | bathroom
        style: modern | scandinavian | industrial | contemporary | traditional
        seed: int (optionnel, défaut 42)
    """
    if not image:
        raise HTTPException(status_code=400, detail="Aucune image fournie")

    valid_rooms = {
        "living_room",
        "bedroom",
        "kitchen",
        "dining_room",
        "office",
        "bathroom",
    }
    final_room = room_type or "living_room"
    if final_room not in valid_rooms:
        raise HTTPException(
            status_code=400,
            detail=f"room_type invalide. Options: {', '.join(sorted(valid_rooms))}",
        )

    try:
        image_bytes = await image.read()
        replicate_url = _interior_renderer.render(
            image_file=image_bytes,
            room_type=final_room,
            style=style or "modern",
            seed=seed or 42,
        )
    except Exception as exc:  # pragma: no cover
        raise HTTPException(
            status_code=500,
            detail=f"Erreur virtual staging PRO: {exc}",
        ) from exc

    try:
        image_url = _download_and_store_image(replicate_url, "pro_interior")
    except Exception as exc:
        logger.exception("Téléchargement image PRO intérieur échoué")
        raise HTTPException(
            status_code=500,
            detail="Le rendu a été généré mais son téléchargement local a échoué.",
        ) from exc

    return {
        "status": "success",
        "image_url": image_url,
        "pipeline": "depth-controlnet-pro",
        "room_type": final_room,
        "style": style,
        "fidelity": "95-98%",
        "seed": seed,
    }

