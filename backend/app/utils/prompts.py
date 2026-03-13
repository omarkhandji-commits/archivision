from typing import Literal

ProjectType = Literal["exterieur", "interieur"]


_EXTERIOR_STYLE_MAP: dict[str, str] = {
    "moderne": "modern contemporary",
    "luxe": "luxury villa",
    "minimaliste": "minimalist scandinavian",
}

_VALID_INTERIOR_STYLES = {
    "midCenturyModern", "coastal", "contemporary", "traditional",
    "modern", "scandinavian", "industrial", "minimalist",
}

_INTERIOR_STYLE_MAP: dict[str, str] = {
    "moderne": "modern",
    "luxe": "contemporary",
    "minimaliste": "minimalist",
    "scandinave": "scandinavian",
    "industriel": "industrial",
    "traditionnel": "traditional",
    "côtier": "coastal",
    "mid-century": "midCenturyModern",
}

_VALID_ROOM_TYPES = {"bedroom", "bathroom", "kitchen", "diningRoom", "livingRoom"}

_ROOM_TYPE_MAP: dict[str, str] = {
    "salon": "livingRoom",
    "chambre": "bedroom",
    "cuisine": "kitchen",
    "salle de bain": "bathroom",
    "bureau": "livingRoom",
    "salle à manger": "diningRoom",
}


def _normalize_exterior_style(style: str | None) -> str:
    if not style:
        return "modern contemporary"
    return _EXTERIOR_STYLE_MAP.get(style.lower().strip(), style)


def _normalize_interior_style(style: str | None) -> str:
    """Retourne une des valeurs exactes acceptées par virtual_staging_iii."""
    if not style:
        return "modern"
    mapped = _INTERIOR_STYLE_MAP.get(style.lower().strip())
    if mapped:
        return mapped
    if style in _VALID_INTERIOR_STYLES:
        return style
    return "modern"


def normalize_room_type(room_type: str | None) -> str:
    """Retourne une des valeurs exactes acceptées par virtual_staging_iii."""
    if not room_type:
        return "livingRoom"
    mapped = _ROOM_TYPE_MAP.get(room_type.lower().strip())
    if mapped:
        return mapped
    if room_type in _VALID_ROOM_TYPES:
        return room_type
    return "livingRoom"


def build_exterior_prompt_en(style: str | None = None) -> str:
    """Prompt extérieur optimisé pour ControlNet Canny."""
    _ = _normalize_exterior_style(style)  # style conservé pour évolutions futures
    return (
        "photorealistic architectural photography, "
        "professional real estate photo, "
        "enhance realism and details, "
        "improve lighting quality, add realistic shadows, "
        "sharpen materials and textures, "
        "maintain exact input colors unchanged, "
        "preserve all structural elements, "
        "natural daylight, clear sky, "
        "8k resolution, ultra detailed, crisp focus, "
        "CRITICAL: keep exact same brick color as input, "
        "CRITICAL: keep exact same siding color as input, "
        "CRITICAL: keep exact same roof color as input, "
        "CRITICAL: keep exact same window colors as input"
    )


def build_interior_prompt_en(room_type: str | None = None, style: str | None = None) -> str:
    """Prompt pour remodela-ai/virtual_staging_iii.
    Combine le type de pièce et le style pour un staging cohérent."""
    base_style = _normalize_interior_style(style)
    room = (room_type or "").lower().strip()

    if room in ("salon", "living room", "living_room"):
        core = (
            "professionally staged living room, modern furniture layout, "
            "PRESERVE EXACT room dimensions from input image, "
            "maintain exact wall positions, maintain exact window locations, "
            "preserve exact flooring color and material from input, "
            "preserve exact ceiling height, "
            "furniture scale must match room size perfectly, "
            "coherent perspective matching input geometry, "
            "natural lighting from existing windows, "
            "professional interior staging photography, realistic placement"
        )
    elif room in ("chambre", "bedroom"):
        core = (
            "professionally staged bedroom, "
            "PRESERVE EXACT room dimensions from input image, "
            "maintain exact wall positions, maintain exact window locations, "
            "preserve exact flooring color and material from input, "
            "bed with headboard, nightstands, dresser, "
            "furniture scale must match room size perfectly, "
            "coherent perspective matching input geometry, "
            "natural lighting from existing windows, "
            "professional interior staging photography"
        )
    elif room in ("cuisine", "kitchen"):
        core = (
            "professionally staged kitchen, "
            "PRESERVE EXACT room dimensions from input image, "
            "maintain exact wall positions, maintain exact window locations, "
            "preserve exact flooring color and material from input, "
            "modern cabinetry, island with bar stools, pendant lights, "
            "furniture scale must match room size perfectly, "
            "coherent perspective matching input geometry, "
            "natural lighting from existing windows, "
            "professional interior staging photography"
        )
    elif room in ("bureau", "office"):
        core = (
            "professionally staged home office, modern desk with ergonomic chair, shelving or bookcase, "
            "proper lighting setup, minimal professional decor, coherent workspace layout, "
            "natural window lighting, organized clean appearance, executive office photography"
        )
    else:
        core = (
            "professionally staged interior, realistic furniture placement, coherent perspective, "
            "natural lighting, high-end real estate photography, accurate room geometry, tasteful decor"
        )

    return f"{base_style}, {core}"

