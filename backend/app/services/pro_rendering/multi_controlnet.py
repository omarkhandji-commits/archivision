"""
Rendu avec Multi-ControlNet (Depth + Canny) + IP-Adapter.
Stack professionnelle pour fidélité maximale.
"""

from typing import Any

import replicate

from app.core.config import settings
from app.core.exceptions import ArchivisionError


class MultiControlNetRenderer:
    """Pipeline Multi-ControlNet + IP-Adapter."""

    def __init__(self) -> None:
        # Modèle principal : SDXL Multi-ControlNet Union
        self.model_primary = (
            "fofr/controlnet-union-sdxl:"
            "44ab48ba0ff85ab5395c96413e983c52b5f734d8c4ca750f039db38a1e7e158a"
        )

        # Fallback si union pas disponible
        self.model_fallback = (
            "lucataco/controlnet-sdxl:"
            "59cf24444f22cd799c5f379191e2dad3de1abe8f53c3e7b527a2fab0cc059a5e"
        )

        if not settings.replicate_api_token:
            raise ArchivisionError(
                "Le token Replicate n'est pas configuré pour MultiControlNetRenderer.",
                code="replicate_not_configured",
            )
        self._client = replicate.Client(api_token=settings.replicate_api_token)

    def render(
        self,
        image_file: Any,
        depth_map: str,
        prompt: str,
        negative_prompt: str,
        depth_weight: float = 0.85,
        ip_adapter_scale: float = 0.90,
        num_steps: int = 50,
        guidance: float = 10.0,
        seed: int = 42,
    ) -> str:
        """
        Génère un rendu photoréaliste avec contraintes multiples.

        Args:
            image_file: Image originale (référence couleurs)
            depth_map: URL de la depth map
            prompt: Prompt de génération
            negative_prompt: Negative prompt
            depth_weight: Force contrainte depth (0.0-1.0)
            ip_adapter_scale: Force couleurs input (0.0-1.0)
            num_steps: Étapes d'inférence
            guidance: Guidance scale
            seed: Seed pour reproductibilité

        Returns:
            URL de l'image générée
        """

        # Tentative Multi-ControlNet Union
        try:
            output = self._client.run(
                self.model_primary,
                input={
                    "image": image_file,
                    "prompt": prompt,
                    "negative_prompt": negative_prompt,
                    # Depth ControlNet
                    "control_image_1": depth_map,
                    "control_type_1": "depth",
                    "controlnet_1_conditioning_scale": depth_weight,
                    # IP-Adapter pour couleurs
                    "ip_adapter_image": image_file,
                    "ip_adapter_scale": ip_adapter_scale,
                    # Paramètres génération
                    "num_inference_steps": num_steps,
                    "guidance_scale": guidance,
                    "seed": seed,
                    "num_outputs": 1,
                    "output_format": "png",
                    "output_quality": 95,
                },
            )

            if isinstance(output, list) and output:
                return str(output[0])
            if isinstance(output, str):
                return output

            raise ArchivisionError(
                "Le modèle Multi-ControlNet n'a pas renvoyé de sortie exploitable.",
                code="multicontrolnet_empty_output",
            )

        except Exception as exc:  # pragma: no cover - dépendant du modèle externe
            # Fallback vers un ControlNet SDXL plus simple
            try:
                output = self._client.run(
                    self.model_fallback,
                    input={
                        "image": image_file,
                        "control_image": depth_map,
                        "prompt": prompt,
                        "negative_prompt": negative_prompt,
                        "controlnet_conditioning_scale": depth_weight,
                        "num_inference_steps": num_steps,
                        "guidance_scale": guidance,
                        "seed": seed,
                    },
                )

                if isinstance(output, list) and output:
                    return str(output[0])
                if isinstance(output, str):
                    return output

                raise ArchivisionError(
                    "Le modèle ControlNet fallback n'a pas renvoyé de sortie exploitable.",
                    code="multicontrolnet_fallback_empty_output",
                )
            except Exception as exc2:
                raise ArchivisionError(
                    f"Tous les modèles Multi-ControlNet ont échoué: {exc2}",
                    code="multicontrolnet_failed",
                ) from exc2

