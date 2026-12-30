from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.models.entities import (
    URLCheck,
    FeedbackReport,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["Reports"],
)


class ReportRequest(BaseModel):
    check_id: int = Field(gt=0)
    report_type: Literal[
        "false_positive",
        "false_negative",
        "other",
    ]
    reason: str | None = Field(
        default=None,
        max_length=2000,
    )


@router.post("/reports", status_code=201)
def create_report(
    request: ReportRequest,
    db: Session = Depends(get_db),
):
    check = db.get(URLCheck, request.check_id)

    if check is None:
        raise HTTPException(404, "Prediction not found")

    if (
        request.report_type == "false_positive"
        and check.verdict != "phishing"
    ):
        raise HTTPException(
            422, "Report type does not match prediction"
        )

    if (
        request.report_type == "false_negative"
        and check.verdict != "benign"
    ):
        raise HTTPException(
            422, "Report type does not match prediction"
        )

    report = FeedbackReport(
        check_id=request.check_id,
        report_type=request.report_type,
        reason=request.reason,
        status="pending",
    )

    db.add(report)
    db.commit()
    db.refresh(report)

    return {
        "id": report.id,
        "check_id": report.check_id,
        "status": report.status,
        "message": "Report submitted successfully",
    }
