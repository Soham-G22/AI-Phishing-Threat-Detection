from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.dependencies import get_db
from backend.app.models.detection import DetectionEvent


router = APIRouter(
    prefix="/detections",
    tags=["Detections"],
)


@router.post("/")
def create_detection(
    input_type: str,
    content: str,
    prediction: str,
    risk_score: float,
    db: Session = Depends(get_db),
):
    detection = DetectionEvent(
        input_type=input_type,
        content=content,
        prediction=prediction,
        risk_score=risk_score,
    )

    db.add(detection)
    db.commit()
    db.refresh(detection)

    return detection


@router.get("/")
def get_detections(db: Session = Depends(get_db)):
    return db.query(DetectionEvent).order_by(
        DetectionEvent.created_at.desc()
    ).all()
