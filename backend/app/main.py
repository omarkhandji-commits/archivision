from pathlib import Path

from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.exceptions import setup_exception_handlers
from app.core.logging import setup_logging
from app.api import routes_projects, routes_generations, routes_uploads, pro_routes
from app.db.bootstrap import run_startup_database_setup
from app.db.session import engine, SessionLocal, get_db
from app.services.generation_service import cleanup_old_results
from sqlalchemy.orm import Session
from app.api.routes_dashboard import get_overview


def create_app() -> FastAPI:
    setup_logging(settings.log_level)

    # Créer les dossiers uploads/results s'ils n'existent pas encore
    Path(settings.uploads_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.results_dir).mkdir(parents=True, exist_ok=True)

    # Initialisation du schéma et compatibilité SQLite locale.
    run_startup_database_setup(engine, auto_create_tables=settings.auto_create_tables)

    if settings.cleanup_on_startup:
        try:
            with SessionLocal() as db:
                cleanup_old_results(
                    db,
                    settings.results_dir,
                    days=settings.cleanup_retention_days,
                )
        except Exception:
            import logging as _log
            _log.getLogger(__name__).warning("Startup cleanup failed", exc_info=True)

    app = FastAPI(
        title="Archivision API",
        version="0.1.0",
        description="Backend FastAPI pour l'application d'architecture assistée par IA Archivision.",
    )

    # CORS pour autoriser le frontend local (Next.js sur 3001)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Archivision-Key"],
    )

    # Routes de base
    @app.get("/api/health", tags=["system"])
    async def health_check():
        return {"status": "ok"}

    @app.get("/api/dashboard/overview", tags=["dashboard"])
    def dashboard_overview(db: Session = Depends(get_db)):
        return get_overview(db)

    # Inclusion des routeurs
    app.include_router(
        routes_projects.router, prefix="/api/projects", tags=["projects"]
    )
    app.include_router(
        routes_generations.router, prefix="/api/generations", tags=["generations"]
    )
    app.include_router(routes_uploads.router, prefix="/api/uploads", tags=["uploads"])
    app.include_router(pro_routes.router)

    # Fichiers statiques (plans / rendus) pour affichage dans le frontend
    app.mount(
        "/files/uploads",
        StaticFiles(directory=settings.uploads_dir),
        name="uploads_files",
    )
    app.mount(
        "/files/results",
        StaticFiles(directory=settings.results_dir),
        name="results_files",
    )

    # Gestion centralisée des exceptions
    setup_exception_handlers(app)

    return app


app = create_app()

