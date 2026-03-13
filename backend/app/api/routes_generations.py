from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    enforce_generation_rate_limit,
    require_internal_api_key,
)
from app.db.session import get_db
from app.models.generation import Generation
from app.schemas.generation import (
    GenerationCreate,
    GenerationListResponse,
    GenerationResponse,
)
from app.services import generation_service


router = APIRouter()


@router.get(
    "/{generation_id}",
    response_model=GenerationResponse,
)
def get_generation(generation_id: int, db: Session = Depends(get_db)) -> GenerationResponse:
    generation = generation_service.get_generation(db, generation_id)
    if not generation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Génération introuvable")
    return GenerationResponse(success=True, data=generation)


@router.get(
    "/project/{project_id}",
    response_model=GenerationListResponse,
)
def list_generations_for_project(
    project_id: int, db: Session = Depends(get_db)
) -> GenerationListResponse:
    generations = (
        db.query(Generation)
        .filter(Generation.project_id == project_id)
        .order_by(Generation.created_at.desc())
        .all()
    )
    return GenerationListResponse(success=True, data=generations)


@router.post(
    "/exterior",
    response_model=GenerationResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_exterior(
    payload: GenerationCreate,
    background_tasks: BackgroundTasks,
    request: Request,
    _: None = Depends(require_internal_api_key),
    db: Session = Depends(get_db),
):
    enforce_generation_rate_limit(request)
    generation = generation_service.create_generation(
        db=db, payload=payload, results_dir=settings.results_dir
    )
    background_tasks.add_task(
        generation_service.run_generation_task,
        generation.id,
        results_dir=settings.results_dir,
        extra_params=None,
    )
    return GenerationResponse(success=True, data=generation)


@router.post(
    "/interior",
    response_model=GenerationResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_interior(
    payload: GenerationCreate,
    background_tasks: BackgroundTasks,
    request: Request,
    _: None = Depends(require_internal_api_key),
    db: Session = Depends(get_db),
):
    enforce_generation_rate_limit(request)
    generation = generation_service.create_generation(
        db=db, payload=payload, results_dir=settings.results_dir
    )
    background_tasks.add_task(
        generation_service.run_generation_task,
        generation.id,
        results_dir=settings.results_dir,
        extra_params=None,
    )
    return GenerationResponse(success=True, data=generation)

