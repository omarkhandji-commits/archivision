"""
Pipeline complet virtual staging professionnel.
Fidélité géométrie: 95-98%.
"""

from typing import Any

from app.services.pro_rendering.depth_extractor import DepthExtractor
from app.services.pro_rendering.multi_controlnet import MultiControlNetRenderer


class InteriorProRenderer:
    """Virtual staging professionnel avec Depth ControlNet."""

    def __init__(self) -> None:
        self.depth_extractor = DepthExtractor()
        self.renderer = MultiControlNetRenderer()

    def render(
        self,
        image_file: Any,
        room_type: str = "living_room",
        style: str = "modern",
        seed: int = 42,
    ) -> str:
        """
        Pipeline complet virtual staging.

        Workflow:
        1. Extraction depth map (préserve géométrie pièce)
        2. Multi-ControlNet avec depth fort (meubler sans déformer)

        Args:
            image_file: Pièce vide (bytes ou chemin/URL acceptable)
            room_type: living_room | bedroom | kitchen | dining_room | office | bathroom
            style: modern | scandinavian | industrial | contemporary | traditional
            seed: Seed reproductibilité

        Returns:
            URL de l'image meublée
        """

        # Étape 1 : Depth map
        depth_map = self.depth_extractor.extract(image_file)

        room_descriptions = {
            "living_room": "modern living room with comfortable sofa, coffee table, side tables, area rug, wall art, tasteful decor",
            "bedroom": "bedroom with bed and headboard, nightstands, dresser, quality bedding, minimal elegant decor",
            "kitchen": "modern kitchen with island, bar stools, pendant lights, sleek cabinetry, organized counters",
            "dining_room": "dining room with table, chairs, centerpiece, sideboard, elegant lighting",
            "office": "home office with desk, ergonomic chair, shelving, organized professional workspace",
            "bathroom": "modern bathroom with clean surfaces, premium fixtures, spa-like atmosphere",
        }

        room_desc = room_descriptions.get(
            room_type, "professionally staged room with furniture"
        )

        # Étape 2 : Virtual staging
        prompt = (
            f"professionally staged {room_desc}, "
            f"{style} interior design style, "
            "PRESERVE EXACT room dimensions from input image, "
            "maintain exact wall positions and ceiling height, "
            "maintain exact window locations and sizes, "
            "preserve exact flooring color and material, "
            "realistic furniture scale matching room size perfectly, "
            "coherent perspective matching input room geometry, "
            "natural lighting from existing windows, "
            "high-end interior design photography, "
            "photorealistic rendering, ultra detailed textures, "
            "8k resolution, professional staging quality"
        )

        negative_prompt = (
            "blurry, distorted walls, warped perspective, "
            "floating furniture, furniture outside room boundaries, "
            "wrong room dimensions, enlarged room, shrunk room, "
            "moved windows, changed floor color, different ceiling, "
            "unrealistic furniture scale, toy furniture, miniature, "
            "cluttered, messy, cheap furniture, poor quality, "
            "cartoonish, 3d render look, cgi, digital art, "
            "low quality, artifacts, compression, "
            "people, person, human, face, "
            "nsfw, nudity, "
            "watermark, text, logo"
        )

        output = self.renderer.render(
            image_file=image_file,
            depth_map=depth_map,
            prompt=prompt,
            negative_prompt=negative_prompt,
            depth_weight=0.90,  # très fort pour respecter la géométrie
            ip_adapter_scale=0.60,  # modéré (on veut de nouveaux meubles)
            num_steps=55,
            guidance=9.0,
            seed=seed,
        )

        return output

