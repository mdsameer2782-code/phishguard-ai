from backend.app.core.config import settings
from pathlib import Path

from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.app.db.session import get_db
from backend.app.core.rate_limit import limit_predictions, limit_reports

from backend.app.api.admin import router as admin_router
from backend.app.api.reports import router as reports_router

from backend.app.services.prediction_service import predict_url
from backend.app.services.history_service import save_prediction
from backend.app.services.cache_service import cache_available


ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = ROOT / settings.model_path

app = FastAPI(
    title="PhishGuard AI",
    description="Explainable phishing detection service",
    version="0.5.0",
)

app.include_router(admin_router)
app.include_router(reports_router, dependencies=[Depends(limit_reports)])


class PredictionRequest(BaseModel):
    url: str = Field(min_length=1, max_length=8192)


@app.get("/")
def root():
    return {
        "service": "PhishGuard AI",
        "version": "0.5.0",
    }


@app.get("/health")
def health(db: Session = Depends(get_db)):
    model_available = MODEL_PATH.is_file()

    try:
        db.execute(text("SELECT 1"))
        database_available = True
    except SQLAlchemyError:
        database_available = False

    return {
        "status": (
            "healthy"
            if model_available and database_available
            else "degraded"
        ),
        "model_available": model_available,
        "database_available": database_available,
        "cache_available": cache_available(),
        "version": "0.5.0",
    }


@app.post("/api/v1/predict", dependencies=[Depends(limit_predictions)])
def predict(
    request: PredictionRequest,
    db: Session = Depends(get_db),
):
    try:
        result = predict_url(request.url, db)

        check_id = save_prediction(
            db,
            request.url,
            result,
        )

        result["check_id"] = check_id

        return result

    except ValueError as exc:
        raise HTTPException(
            422, "Invalid or unsupported URL"
        ) from exc

    except FileNotFoundError as exc:
        raise HTTPException(
            503, "Required service resource unavailable"
        ) from exc

    except SQLAlchemyError as exc:
        db.rollback()

        raise HTTPException(
            503, "Database temporarily unavailable"
        ) from exc

