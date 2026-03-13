from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    enforce_upload_rate_limit,
    require_internal_api_key,
)
from app.db.session import get_db
from app.models.project import Project


router = APIRouter()


ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
}


def _ensure_directories() -> None:
    Path(settings.uploads_dir).mkdir(parents=True, exist_ok=True)


@router.post(
    "/{project_id}",
    status_code=status.HTTP_201_CREATED,
)
def upload_project_file(
    project_id: int,
    request: Request,
    file: UploadFile = File(...),
    _: None = Depends(require_internal_api_key),
    db: Session = Depends(get_db),
):
    enforce_upload_rate_limit(request)
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Projet introuvable"
        )

    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Type de fichier non pris en charge. "
                "Utilisez une image JPG, PNG, WEBP ou un PDF."
            ),
        )

    contents = file.file.read()
    max_size_bytes = 20 * 1024 * 1024
    if len(contents) > max_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fichier trop volumineux (max 20 Mo).",
        )

    _ensure_directories()

    uploads_dir = Path(settings.uploads_dir)
    original_name = file.filename or "upload"
    stem = Path(original_name).stem

    if file.content_type == "application/pdf":
        # Conversion de la première page du PDF en image PNG
        try:
            from pdf2image import convert_from_bytes
        except ImportError:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=(
                    "Support PDF indisponible sur le serveur "
                    "(bibliothèque 'pdf2image' manquante)."
                ),
            )

        try:
            pages = convert_from_bytes(
                contents,
                first_page=1,
                last_page=1,
                fmt="png",
                poppler_path=settings.poppler_path or None,
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Impossible de convertir le PDF en image utilisable pour l’IA : {exc}",
            )

        if not pages:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Le PDF ne contient aucune page exploitable.",
            )

        image = pages[0]
        target_path = uploads_dir / f"project-{project_id}-{stem}.png"
        try:
            image.save(target_path, "PNG")
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Échec de l’enregistrement de l’image générée depuis le PDF : {exc}",
            )

    else:
        extension = Path(original_name).suffix or ".png"
        target_path = uploads_dir / f"project-{project_id}-{stem}{extension}"
        try:
            target_path.write_bytes(contents)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Impossible d’enregistrer le fichier importé : {exc}",
            )

    public_url = f"/files/uploads/{target_path.name}"

    return {
        "success": True,
        "data": {
            "path": str(target_path),
            "public_url": public_url,
            "filename": original_name,
            "content_type": file.content_type,
        },
    }

