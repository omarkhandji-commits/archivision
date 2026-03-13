from __future__ import annotations

import io
import logging
import time
from pathlib import Path
from typing import Any, Literal, TypedDict

import httpx
import replicate
from PIL import Image
from replicate.exceptions import ModelError, ReplicateError

from app.core.config import settings
from app.core.exceptions import ArchivisionError


logger = logging.getLogger(__name__)

GenerationKind = Literal["exterior", "interior"]

MAX_INPUT_DIMENSION = 1024


class ReplicateResult(TypedDict):
    output_urls: list[str]
    model_used: str
    prompt_used: str


def _url_from_item(item: Any) -> str | None:
    """Extract a download URL from a Replicate output item.

    The SDK v1.x returns FileOutput objects with a .url attribute.
    Older versions or some models return plain strings."""
    if hasattr(item, "url") and item.url:
        return str(item.url)
    s = str(item)
    if s.startswith(("http://", "https://")):
        return s
    return None


def _extract_output_urls(output: Any) -> list[str]:
    """Turn whatever Replicate returns into a flat list of URLs."""
    if hasattr(output, "url") and output.url:
        return [str(output.url)]

    if isinstance(output, str):
        if output.startswith(("http://", "https://")):
            return [output]
        return []

    if isinstance(output, list):
        urls: list[str] = []
        for item in output:
            url = _url_from_item(item)
            if url:
                urls.append(url)
        return urls

    url = _url_from_item(output)
    if url:
        return [url]

    return []


def _downscale_image(image_path: str) -> io.BytesIO:
    """Redimensionne l'image si elle dépasse MAX_INPUT_DIMENSION px
    sur l'un de ses côtés.  Retourne un BytesIO prêt à être envoyé."""
    img = Image.open(image_path)
    img = img.convert("RGB")
    w, h = img.size

    if w > MAX_INPUT_DIMENSION or h > MAX_INPUT_DIMENSION:
        ratio = min(MAX_INPUT_DIMENSION / w, MAX_INPUT_DIMENSION / h)
        new_w = int(w * ratio)
        new_h = int(h * ratio)
        # Arrondir aux multiples de 8 (requis par SDXL)
        new_w = (new_w // 8) * 8
        new_h = (new_h // 8) * 8
        img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        logger.info(
            "Input image downscaled for Replicate",
            extra={"original": f"{w}x{h}", "resized": f"{new_w}x{new_h}"},
        )

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    buf.seek(0)
    return buf


class ReplicateService:
    """
    Service d'intégration avec Replicate, isolé du reste du code.

    - Ne retourne jamais directement des réponses brutes de Replicate.
    - Lève des exceptions métier claires en cas d'erreur.
    """

    def __init__(self) -> None:
        if not settings.replicate_api_token:
            raise ArchivisionError(
                "Le token Replicate n'est pas configuré côté serveur.",
                code="replicate_not_configured",
            )
        self._client = replicate.Client(api_token=settings.replicate_api_token)

    def generate(
        self,
        kind: GenerationKind,
        image_path: str,
        prompt_en: str,
        extra_params: dict[str, Any] | None = None,
        timeout_seconds: int | None = None,
    ) -> ReplicateResult:
        """
        Lance une génération guidée par image sur Replicate.
        """
        timeout_seconds = timeout_seconds or settings.replicate_timeout_seconds
        wait_seconds = max(1, min(timeout_seconds, 60))
        model = self._get_model_for_kind(kind)

        logger.info(
            "Replicate generate start",
            extra={
                "model": model,
                "kind": kind,
                "image_path": image_path,
                "prompt_preview": prompt_en[:200],
            },
        )

        try:
            image_buf = _downscale_image(image_path)
        except FileNotFoundError as exc:
            logger.exception("Input file not found for Replicate", exc_info=exc)
            raise ArchivisionError(
                "Le fichier d'entrée est introuvable côté serveur.",
                code="input_file_not_found",
            ) from exc

        try:
            output: Any | None = None
            for attempt in range(3):
                try:
                    image_buf.seek(0)
                    input_payload = self._build_input_payload(
                        kind=kind,
                        image_file=image_buf,
                        prompt_en=prompt_en,
                        extra_params=extra_params,
                    )
                    output = self._client.run(
                        model,
                        input=input_payload,  # type: ignore[arg-type]
                        wait=wait_seconds,
                    )
                    break
                except ModelError as exc:
                    message = str(exc)
                    if "CUDA OUT OF MEMORY" in message.upper() and attempt < 2:
                        logger.warning(
                            "Replicate GPU OOM, waiting before retry",
                            extra={
                                "attempt": attempt + 1,
                                "model": model,
                                "kind": kind,
                            },
                        )
                        time.sleep(3 * (attempt + 1))
                        continue
                    raise
                except httpx.RequestError as exc:
                    logger.warning(
                        "Replicate network error, retrying",
                        extra={
                            "attempt": attempt + 1,
                            "model": model,
                            "kind": kind,
                        },
                    )
                    if attempt == 2:
                        raise

        except httpx.TimeoutException as exc:
            logger.exception("Replicate timeout", exc_info=exc)
            raise ArchivisionError(
                "Le modèle met trop de temps à répondre.",
                code="replicate_timeout",
            ) from exc
        except httpx.RequestError as exc:
            logger.exception(
                "Replicate network error after retries",
                exc_info=exc,
            )
            raise ArchivisionError(
                "Erreur réseau lors de l'appel au modèle Replicate (après plusieurs tentatives).",
                code="replicate_network_error",
            ) from exc
        except ModelError as exc:
            logger.exception("Replicate model error", exc_info=exc)
            message = str(exc)
            if "NSFW" in message.upper():
                raise ArchivisionError(
                    "Le rendu a été bloqué par le filtre de sécurité du modèle. "
                    "Essayez une image de plan plus explicite ou un prompt plus neutre.",
                    code="replicate_content_filtered",
                ) from exc
            if "CUDA OUT OF MEMORY" in message.upper():
                raise ArchivisionError(
                    "Le GPU Replicate est temporairement saturé. "
                    "Réessayez dans quelques instants.",
                    code="replicate_gpu_saturated",
                ) from exc
            raise ArchivisionError(
                f"Le modèle Replicate a refusé la génération : {message}",
                code="replicate_model_error",
            ) from exc
        except ReplicateError as exc:
            logger.exception("Replicate API error", exc_info=exc)
            raise ArchivisionError(
                f"Erreur Replicate : {exc}",
                code="replicate_api_error",
            ) from exc
        except Exception as exc:  # pragma: no cover
            logger.exception("Unexpected Replicate error", exc_info=exc)
            raise ArchivisionError(
                "Erreur lors de l'appel au modèle Replicate.",
                code="replicate_error",
            ) from exc

        if not output:
            logger.error("Replicate returned empty output", extra={"model": model})
            raise ArchivisionError(
                "Le modèle n'a renvoyé aucun résultat.",
                code="replicate_empty_output",
            )

        urls = _extract_output_urls(output)
        if not urls:
            logger.error(
                "Replicate unexpected output type",
                extra={
                    "model": model,
                    "output_type": type(output).__name__,
                },
            )
            raise ArchivisionError(
                "Réponse inattendue du modèle Replicate.",
                code="replicate_unexpected_output",
            )

        logger.info(
            "Replicate generate success",
            extra={
                "model": model,
                "kind": kind,
                "output_count": len(urls),
            },
        )

        return ReplicateResult(
            output_urls=urls,
            model_used=model,
            prompt_used=prompt_en,
        )

    def _get_model_for_kind(self, kind: GenerationKind) -> str:
        if kind == "exterior":
            # Utilise ControlNet Canny pour l'extérieur.
            return (
                "jagilley/controlnet-canny:"
                "aff48af9c68d162388d230a2ab003f68d2638d88307bdaf1c2f1ac95079c9613"
            )
        if kind == "interior":
            # Laisse la configuration pointer vers remodela-ai/virtual_staging_iii.
            return settings.replicate_interior_model
        raise ValueError(f"Generation kind not supported: {kind}")

    def _build_input_payload(
        self,
        kind: GenerationKind,
        image_file: Any,
        prompt_en: str,
        extra_params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if kind == "exterior":
            payload = self._build_exterior_payload(image_file, prompt_en)
        else:
            payload = self._build_interior_payload(image_file, prompt_en)

        if extra_params:
            payload.update(extra_params)
        return payload

    def _build_exterior_payload(
        self, image_file: Any, prompt_en: str
    ) -> dict[str, Any]:
        """ControlNet Canny - Préservation maximale structure + couleurs."""
        return {
            "image": image_file,
            "prompt": prompt_en,
            "negative_prompt": (
                "cartoon, 3d render, sketch, painting, unrealistic, "
                "COLOR CHANGES, beige brick, cream brick, tan brick, light brick, gray brick, "
                "orange roof, terracotta roof, red roof tiles, clay tiles, "
                "white siding, cream siding, beige walls, tan walls, "
                "recolored materials, color variations, different colors than input, "
                "distorted geometry, wrong proportions, modified structure, added elements, removed windows, "
                "blurry, low quality, deformed, watermark, artistic interpretation"
            ),
            "num_inference_steps": 50,
            "guidance_scale": 12.0,
            "controlnet_conditioning_scale": 1.8,
            "detect_resolution": 512,
            "image_resolution": 1024,
            "low_threshold": 100,
            "high_threshold": 200,
            "num_outputs": 1,
            "seed": 42,
        }

    def _build_interior_payload(
        self, image_file: Any, prompt_en: str
    ) -> dict[str, Any]:
        """remodela-ai/virtual_staging_iii — Virtual staging spécialisé."""
        return {
            "image": image_file,
            "prompt": prompt_en,
            "negative_prompt": (
                "blurry, distorted walls, floating furniture, unrealistic perspective, "
                "cartoonish, oversaturated, deformed geometry, wrong proportions, "
                "cluttered, cheap furniture, inconsistent lighting, distorted room shape, "
                "CHANGED room size, moved windows, different floor color, enlarged room, shrunk room, "
                "modified wall positions, wrong room dimensions, "
                "nsfw, nudity, people, person, watermark, text, logo"
            ),
            "num_inference_steps": 60,
            "condition_scale": 1.6,
            "seed": 42,
        }

    # ------------------------------------------------------------------
    # Fonctions utilitaires demandées par le plan utilisateur
    # ------------------------------------------------------------------

    def generate_exterior_render(self, image_path: str) -> str:
        """Génère un rendu extérieur photoréaliste avec SDXL img2img.

        - Conserve la structure (strength très faible).
        - Télécharge l'image générée dans le dossier results.
        - Retourne le chemin local du fichier généré.
        """
        prompt = (
            "photorealistic architectural render, preserve exact structure, "
            "same perspective, realistic materials, realistic lighting"
        )
        result = self.generate(kind="exterior", image_path=image_path, prompt_en=prompt)
        urls = result["output_urls"]
        if not urls:
            raise ArchivisionError(
                "Le modèle n'a renvoyé aucun résultat.",
                code="replicate_empty_output",
            )

        first_url = urls[0]
        results_base = Path(settings.results_dir)
        results_base.mkdir(parents=True, exist_ok=True)

        filename = f"exterior-{int(time.time())}.png"
        target_path = results_base / filename

        try:
            with httpx.Client(timeout=60) as client:
                resp = client.get(first_url)
                resp.raise_for_status()
                content_type = resp.headers.get("content-type", "")
                ext = ".png"
                if "png" in content_type:
                    ext = ".png"
                elif "jpeg" in content_type or "jpg" in content_type:
                    ext = ".jpg"
                elif "webp" in content_type:
                    ext = ".webp"
                target_path = target_path.with_suffix(ext)
                target_path.write_bytes(resp.content)
        except Exception as exc:  # pragma: no cover - téléchargment best-effort
            logger.exception("Failed to download generated exterior image from Replicate", exc_info=exc)
            raise ArchivisionError(
                "Le rendu a été généré mais son téléchargement local a échoué.",
                code="download_failed",
            ) from exc

        return str(target_path)

    def generate_interior_render(
        self,
        image_path: str,
        room_type: str,
        style: str,
    ) -> str:
        """Génère un rendu intérieur photoréaliste avec virtual_staging_iii.

        - room_type: ex. \"livingRoom\", \"bedroom\".
        - style: ex. \"modern\", \"scandinavian\".
        - Télécharge l'image générée dans le dossier results.
        - Retourne le chemin local du fichier généré.
        """
        prompt = style or "modern"
        extra_params: dict[str, Any] = {"type_room": room_type}
        result = self.generate(
            kind="interior",
            image_path=image_path,
            prompt_en=prompt,
            extra_params=extra_params,
        )
        urls = result["output_urls"]
        if not urls:
            raise ArchivisionError(
                "Le modèle n'a renvoyé aucun résultat.",
                code="replicate_empty_output",
            )

        first_url = urls[0]
        results_base = Path(settings.results_dir)
        results_base.mkdir(parents=True, exist_ok=True)

        filename = f"interior-{int(time.time())}.png"
        target_path = results_base / filename

        try:
            with httpx.Client(timeout=60) as client:
                resp = client.get(first_url)
                resp.raise_for_status()
                content_type = resp.headers.get("content-type", "")
                ext = ".png"
                if "png" in content_type:
                    ext = ".png"
                elif "jpeg" in content_type or "jpg" in content_type:
                    ext = ".jpg"
                elif "webp" in content_type:
                    ext = ".webp"
                target_path = target_path.with_suffix(ext)
                target_path.write_bytes(resp.content)
        except Exception as exc:  # pragma: no cover
            logger.exception("Failed to download generated interior image from Replicate", exc_info=exc)
            raise ArchivisionError(
                "Le rendu a été généré mais son téléchargement local a échoué.",
                code="download_failed",
            ) from exc

        return str(target_path)

