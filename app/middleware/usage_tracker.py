from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from app.database import SessionLocal
from app.models import UsageLog, ApiKey


class UsageTrackingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)

        # Only track requests that include an API key
        api_key = request.headers.get("X-API-Key")
        if api_key and response.status_code < 400:
            db = SessionLocal()
            try:
                key_record = db.query(ApiKey).filter(
                    ApiKey.key == api_key, ApiKey.is_active == True
                ).first()
                if key_record:
                    log = UsageLog(
                        user_id=key_record.user_id,
                        endpoint=request.url.path,
                        method=request.method,
                    )
                    db.add(log)
                    db.commit()
            finally:
                db.close()

        return response
