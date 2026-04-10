from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, UsageLog
from app.schemas import UsageLogResponse
from app.dependencies import get_user_from_api_key

router = APIRouter(prefix="/usage", tags=["Usage Tracking"])


@router.get("", response_model=list[UsageLogResponse])
def get_usage_logs(
    current_user: User = Depends(get_user_from_api_key),
    db: Session = Depends(get_db),
):
    return (
        db.query(UsageLog)
        .filter(UsageLog.user_id == current_user.id)
        .order_by(UsageLog.timestamp.desc())
        .limit(100)
        .all()
    )


@router.get("/stats")
def get_usage_stats(
    current_user: User = Depends(get_user_from_api_key),
    db: Session = Depends(get_db),
):
    total = db.query(UsageLog).filter(UsageLog.user_id == current_user.id).count()
    return {"user_id": current_user.id, "total_requests": total}
