from fastapi import FastAPI
from app.database import engine, Base
from app.routers import auth, users, usage, qa
from app.middleware.rate_limiter import RateLimitingMiddleware
from app.middleware.usage_tracker import UsageTrackingMiddleware

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Mini AI SaaS API",
    description="A mini AI SaaS backend with user management, API key auth, usage tracking, rate limiting, and AI-powered Q&A.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Middleware (order matters: rate limiting runs before usage tracking)
app.add_middleware(UsageTrackingMiddleware)
app.add_middleware(RateLimitingMiddleware)

# Routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(usage.router)
app.include_router(qa.router)


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "healthy", "service": "Mini AI SaaS API", "version": "1.0.0"}
