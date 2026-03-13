from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.models.generation import Generation
from app.models.project import Project


class ArchivisionApiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_health_endpoint(self) -> None:
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_project_creation_without_redirect(self) -> None:
        response = self.client.post(
            "/api/projects",
            json={
                "name": "Smoke Test Project",
                "type": "exterieur",
                "description": "Validation smoke test",
            },
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["name"], "Smoke Test Project")

    def test_generation_tracking_endpoint(self) -> None:
        db = SessionLocal()
        try:
            project = Project(name="Tracked Project", type="exterieur")
            db.add(project)
            db.commit()
            db.refresh(project)

            generation = Generation(
                project_id=project.id,
                type="exterieur",
                status="queued",
                input_path="uploads/test.png",
            )
            db.add(generation)
            db.commit()
            db.refresh(generation)
            generation_id = generation.id
        finally:
            db.close()

        response = self.client.get(f"/api/generations/{generation_id}")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["id"], generation_id)
        self.assertEqual(body["data"]["status"], "queued")

    def test_generation_creation_returns_queued(self) -> None:
        db = SessionLocal()
        try:
            project = Project(name="Queued Project", type="exterieur")
            db.add(project)
            db.commit()
            db.refresh(project)
            project_id = project.id

            uploads_dir = Path("uploads")
            uploads_dir.mkdir(exist_ok=True)
            input_path = uploads_dir / f"queued-project-{project_id}.png"
            input_path.write_bytes(b"fake-image")
        finally:
            db.close()

        with patch("app.api.routes_generations.generation_service.run_generation_task") as mocked_task:
            mocked_task.return_value = None
            response = self.client.post(
                "/api/generations/exterior",
                json={
                    "project_id": project_id,
                    "type": "exterieur",
                    "input_path": str(input_path),
                },
            )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["status"], "queued")


if __name__ == "__main__":
    unittest.main()
