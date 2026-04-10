from datetime import datetime, timedelta, timezone
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.database import SessionLocal
from app.models import UsageLog, ApiKey
from app.config import RATE_LIMIT_PER_MINUTE


class RateLimitingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            return await call_next(request)

        db = SessionLocal()
        try:
            key_record = db.query(ApiKey).filter(
                ApiKey.key == api_key, ApiKey.is_active == True
            ).first()
            if not key_record:
                return await call_next(request)

            one_minute_ago = datetime.now(timezone.utc) - timedelta(minutes=1)
            request_count = (
                db.query(UsageLog)
                .filter(
                    UsageLog.user_id == key_record.user_id,
                    UsageLog.timestamp >= one_minute_ago,
                )
                .count()
            )

            if request_count >= RATE_LIMIT_PER_MINUTE:
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": f"Rate limit exceeded. Maximum {RATE_LIMIT_PER_MINUTE} requests per minute.",
                        "retry_after_seconds": 60,
                    },
                )
        finally:
            db.close()

        return await call_next(request)
