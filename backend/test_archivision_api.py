import json
import time
from pathlib import Path

import httpx
from PIL import Image, ImageDraw


BASE = "http://127.0.0.1:8010"


def ensure_test_image(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new("RGB", (768, 768), color=(250, 250, 250))
    draw = ImageDraw.Draw(img)

    # Petit plan 2D simple pour éviter les faux positifs du filtre de sécurité.
    draw.rectangle((80, 80, 688, 688), outline=(20, 20, 20), width=10)
    draw.line((384, 80, 384, 688), fill=(20, 20, 20), width=8)
    draw.line((80, 280, 688, 280), fill=(20, 20, 20), width=8)
    draw.line((80, 500, 688, 500), fill=(20, 20, 20), width=8)

    # Ouvertures / portes
    draw.rectangle((340, 80, 428, 110), fill=(250, 250, 250))
    draw.rectangle((80, 240, 110, 320), fill=(250, 250, 250))
    draw.rectangle((658, 460, 688, 540), fill=(250, 250, 250))

    # Cotes / annotations minimales
    draw.text((120, 120), "Salon", fill=(40, 40, 40))
    draw.text((430, 120), "Cuisine", fill=(40, 40, 40))
    draw.text((120, 340), "Chambre", fill=(40, 40, 40))
    draw.text((430, 340), "SDB", fill=(40, 40, 40))
    draw.text((120, 560), "Terrasse", fill=(40, 40, 40))

    img.save(path, format="PNG")


def main() -> None:
    # 1) Health
    health = httpx.get(f"{BASE}/api/health")

    # 2) Créer un projet
    project_resp = httpx.post(
        f"{BASE}/api/projects",
        json={
            "name": "Test Archivision API",
            "type": "exterieur",
            "description": "Projet de test automatique",
        },
    )
    project_resp.raise_for_status()
    project = project_resp.json()["data"]
    project_id = project["id"]

    # 3) Image de test + upload
    img_path = Path("test-data") / "plan-test.png"
    ensure_test_image(img_path)

    with img_path.open("rb") as f:
        files = {"file": ("plan-test.png", f, "image/png")}
        upload_resp = httpx.post(f"{BASE}/api/uploads/{project_id}", files=files)
    upload_resp.raise_for_status()
    upload_data = upload_resp.json()["data"]
    input_path = upload_data["path"]

    # 4) Lancer une génération IA extérieure
    gen_resp = httpx.post(
        f"{BASE}/api/generations/exterior",
        json={
            "project_id": project_id,
            "type": "exterieur",
            "style": "modern luxury villa",
            "room_type": None,
            "input_path": input_path,
        },
        timeout=180,
    )
    gen_resp.raise_for_status()

    generation_state = gen_resp.json()
    generation_id = generation_state["data"]["id"]
    generation_poll = None
    for _ in range(20):
        generation_poll = httpx.get(
            f"{BASE}/api/generations/{generation_id}",
            timeout=30,
        )
        generation_poll.raise_for_status()
        generation_data = generation_poll.json()["data"]
        if generation_data["status"] not in {"queued", "processing"}:
            break
        time.sleep(1)

    result = {
        "health_status": health.status_code,
        "project": project_resp.json(),
        "upload": upload_resp.json(),
        "generation_status_code": gen_resp.status_code,
        "generation_body": generation_state,
        "generation_poll": generation_poll.json() if generation_poll is not None else None,
    }

    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

