
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.database.connection import (
    connect_to_database,
    close_database_connection,get_database
)

from app.api.routes.ingestion import router as ingestion_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    connect_to_database()
    yield
    close_database_connection()


app = FastAPI(
    title="EvalPipe API",
    description="Scalable and fault-tolerant LLM evaluation data pipeline",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(ingestion_router)


@app.get("/health")
def health_check():
    try:
        database = get_database()
        database.command("ping")

        return {
            "status": "healthy",
            "service": "EvalPipe API",
            "database": "connected",
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unhealthy",
                "service": "EvalPipe API",
                "database": "disconnected",
            },
        )
