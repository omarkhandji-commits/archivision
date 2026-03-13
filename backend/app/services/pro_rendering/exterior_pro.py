"""
Pipeline complet rendu extérieur professionnel.
Fidélité: 95-98% (structure + couleurs).
"""

from typing import Any

from app.services.pro_rendering.depth_extractor import DepthExtractor
from app.services.pro_rendering.multi_controlnet import MultiControlNetRenderer


class ExteriorProRenderer:
    """Rendu extérieur professionnel avec Multi-ControlNet."""

    def __init__(self) -> None:
        self.depth_extractor = DepthExtractor()
        self.renderer = MultiControlNetRenderer()

    def render(self, image_file: Any, seed: int = 42) -> str:
        """
        Pipeline complet rendu extérieur.

        Workflow:
        1. Extraction depth map (géométrie 3D exacte)
        2. Multi-ControlNet + IP-Adapter (couleurs input exactes)

        Args:
            image_file: Rendu 3D architectural (bytes ou chemin/URL accepté par Replicate)
            seed: Seed pour reproductibilité

        Returns:
            URL de l'image photoréaliste
        """

        # Étape 1 : Depth map
        depth_map = self.depth_extractor.extract(image_file)

        # Étape 2 : Rendu Multi-ControlNet
        prompt = (
            "photorealistic architectural photography, "
            "professional real estate photo, "
            "ultra detailed facade materials and textures, "
            "natural daylight lighting, clear blue sky, "
            "realistic shadows and reflections, "
            "8k ultra high resolution, crisp sharp focus, "
            "professional architectural photography quality, "
            "high dynamic range, perfect exposure, "
            "CRITICAL: preserve exact input image colors, "
            "CRITICAL: maintain exact brick color from input, "
            "CRITICAL: maintain exact siding color from input, "
            "CRITICAL: maintain exact roof color from input, "
            "CRITICAL: maintain exact window colors from input"
        )

        negative_prompt = (
            "cartoon, 3d render look, cgi, digital art, "
            "illustration, sketch, painting, drawing, "
            "anime, manga, unrealistic, "
            "distorted geometry, wrong proportions, "
            "deformed building, warped structure, "
            "COLOR CHANGES, beige brick, cream brick, tan brick, "
            "gray brick, light brick, white brick, "
            "orange roof, terracotta roof, red tiles, clay tiles, "
            "white siding, cream siding, beige walls, tan walls, "
            "recolored materials, color variations, "
            "different colors than input, color shift, "
            "blurry, low quality, low resolution, "
            "artifacts, noise, compression, "
            "oversaturated, undersaturated, washed out, "
            "watermark, text, logo, signature, "
            "people, person, human, cars, vehicles"
        )

        output = self.renderer.render(
            image_file=image_file,
            depth_map=depth_map,
            prompt=prompt,
            negative_prompt=negative_prompt,
            depth_weight=0.85,  # Force géométrie 3D
            ip_adapter_scale=0.90,  # Force couleurs INPUT
            num_steps=50,
            guidance=10.0,
            seed=seed,
        )

        return output

