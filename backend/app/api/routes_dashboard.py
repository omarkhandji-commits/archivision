from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.project import Project
from app.models.generation import Generation


def _format_status(status: str) -> str:
    mapping = {
        "queued": "EN ATTENTE",
        "processing": "EN COURS",
        "completed": "TERMINE",
        "failed": "ECHEC",
        "expired": "EXPIRE",
    }
    return mapping.get(status, status.upper())


def get_overview(db: Session):
    now = datetime.now(timezone.utc)
    start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    renders_this_month = (
        db.query(Generation)
        .filter(Generation.created_at >= start_of_month)
        .count()
    )

    # Calcul simple de l'espace disque utilisé par uploads + results
    used_bytes = 0
    for directory in (settings.uploads_dir, settings.results_dir):
        base = Path(directory)
        if base.exists():
            for p in base.rglob("*"):
                if p.is_file():
                    used_bytes += p.stat().st_size

    # Quota fictif de 10 Go pour l'UI, configurable plus tard si besoin
    quota_bytes = 10 * 1024 * 1024 * 1024
    storage_used_percent = (
        round(min(100.0, (used_bytes / quota_bytes) * 100), 1)
        if used_bytes > 0
        else 0.0
    )

    recent_projects = (
        db.query(Project)
        .order_by(Project.created_at.desc())
        .limit(3)
        .all()
    )

    project_summaries = []
    for project in recent_projects:
        latest_gen = (
            db.query(Generation)
            .filter(Generation.project_id == project.id)
            .order_by(Generation.created_at.desc())
            .first()
        )

        if latest_gen:
            subtitle = (
                "Rendu IA"
                if latest_gen.type == "exterieur"
                else "Décoration intérieure"
            )
            subtitle = f"{subtitle} • {latest_gen.created_at.date()}"
            status = _format_status(latest_gen.status)
        else:
            subtitle = f"Projet créé • {project.created_at.date()}"
            status = "SANS_RENDU"

        project_summaries.append(
            {
                "id": project.id,
                "name": project.name,
                "subtitle": subtitle,
                "status": status,
            }
        )

    return {
        "success": True,
        "data": {
            "rendersThisMonth": renders_this_month,
            "storageUsedPercent": storage_used_percent,
            "recentProjects": project_summaries,
        },
    }

