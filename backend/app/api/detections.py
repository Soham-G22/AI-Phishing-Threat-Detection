
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.core.dependencies import get_db
from backend.app.models.detection import DetectionEvent
from backend.app.schemas.detection import DetectionCreate, DetectionRead
from backend.app.services.prediction import predict_detection


router = APIRouter(
    prefix="/detections",
    tags=["Detections"],
)


@router.post("/", response_model=DetectionRead, status_code=201)
def create_detection(
    request: DetectionCreate,
    db: Session = Depends(get_db),
):
    try:
        result = predict_detection(
            input_type=request.input_type,
            content=request.content,
            subject=request.subject,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    stored_content = request.content
    if request.input_type == "email" and request.subject:
        stored_content = (
            f"Subject: {request.subject}\n\n{request.content}"
        )

    detection = DetectionEvent(
        input_type=request.input_type,
        content=stored_content,
        prediction=result["prediction"],
        risk_score=result["risk_score"],
        model_version=result["model_version"],
    )

    try:
        db.add(detection)
        db.commit()
        db.refresh(detection)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Prediction was calculated, but saving the result failed.",
        ) from exc

    return detection


@router.get("/", response_model=list[DetectionRead])
def get_detections(db: Session = Depends(get_db)):
    return (
        db.query(DetectionEvent)
        .order_by(
            DetectionEvent.created_at.desc(),
            DetectionEvent.id.desc(),
        )
        .all()
    )
