from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, Base, SessionLocal
from app.core.security import init_default_admin
from app.models.models import User, WoodTheme, Cabinet, Guide, InkBatch, InkPad, BorrowRecord, Reservation, SystemConfig
from app.crud.crud_reservation import reservation

from app.api.routers import auth, admin, field, query


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        init_default_admin(db)
        reservation.init_default_global_config(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="木版拓包领还与墨垫损耗管理系统API",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)
app.include_router(field.router, prefix=settings.API_V1_STR)
app.include_router(query.router, prefix=settings.API_V1_STR)


@app.get("/health", tags=["健康检查"])
def health_check():
    return {"status": "healthy", "service": settings.PROJECT_NAME}


@app.get("/", tags=["根路径"])
def root():
    return {
        "message": f"欢迎使用{settings.PROJECT_NAME}",
        "version": settings.PROJECT_VERSION,
        "docs": "/docs",
        "api_prefix": settings.API_V1_STR
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.SERVER_HOST,
        port=settings.SERVER_PORT,
        reload=True
    )
