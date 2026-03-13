"""
Extraction de depth map pour préservation géométrie 3D.
"""

from typing import Any

import replicate

from app.core.config import settings
from app.core.exceptions import ArchivisionError


class DepthExtractor:
    """Extrait la carte de profondeur avec MiDaS sur Replicate."""

    def __init__(self) -> None:
        # Modèle MiDaS pour depth map
        self.model = (
            "cjwbw/midas:"
            "96d49279f90b6e6a22e6d622a3ac265c6d02f0f1f21c6ab5bf915d24d21a0d75"
        )
        if not settings.replicate_api_token:
            raise ArchivisionError(
                "Le token Replicate n'est pas configuré pour DepthExtractor.",
                code="replicate_not_configured",
            )
        self._client = replicate.Client(api_token=settings.replicate_api_token)

    def extract(self, image_file: Any) -> str:
        """
        Extrait une depth map à partir d'une image.

        Args:
            image_file: Données binaires de l'image (bytes) ou chemin/URL accepté par Replicate.

        Returns:
            URL de la depth map générée.
        """
        try:
            output = self._client.run(
                self.model,
                input={"image": image_file},
            )
        except Exception as exc:  # pragma: no cover - dépend de Replicate
            raise ArchivisionError(
                f"Erreur lors de l'extraction de depth map: {exc}",
                code="depth_extraction_failed",
            ) from exc

        # La plupart des modèles Replicate retournent soit une string, soit une liste d'URLs.
        if isinstance(output, list) and output:
            return str(output[0])
        if isinstance(output, str):
            return output

        raise ArchivisionError(
            "Le modèle MiDaS n'a pas renvoyé de depth map exploitable.",
            code="depth_empty_output",
        )

