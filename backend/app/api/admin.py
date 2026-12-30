import re
import ipaddress

from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.core.admin_auth import require_admin
from backend.app.db.session import get_db

from backend.app.models.entities import (
    URLCheck,
    User,
    DomainPolicy,
    FeedbackReport,
    ModelVersion,
)

from backend.app.services.domain_policy_service import (
    normalize_domain,
)


router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],
)


class PolicyRequest(BaseModel):
    domain: str = Field(min_length=1, max_length=253)
    policy: Literal["allow", "block"]
    reason: str | None = Field(default=None, max_length=1000)


class ReportStatusRequest(BaseModel):
    status: Literal["pending", "reviewed", "resolved", "dismissed"]


def serialize_policy(record):
    return {
        "id": record.id,
        "domain": record.domain,
        "policy": record.policy,
        "reason": record.reason,
        "created_at": record.created_at,
    }


def validate_domain(value):
    domain = normalize_domain(value)

    try:
        ipaddress.ip_address(domain)
        return domain
    except ValueError:
        pass

    labels = domain.split(".")

    if len(domain) > 253 or len(labels) < 2:
        raise ValueError("Invalid domain")

    for label in labels:
        if not re.fullmatch(
            r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
            label,
        ):
            raise ValueError("Invalid domain")

    return domain


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    total = db.scalar(
        select(func.count(URLCheck.id))
    )

    phishing = db.scalar(
        select(func.count(URLCheck.id)).where(
            URLCheck.verdict == "phishing"
        )
    )

    benign = db.scalar(
        select(func.count(URLCheck.id)).where(
            URLCheck.verdict == "benign"
        )
    )

    pending = db.scalar(
        select(func.count(FeedbackReport.id)).where(
            FeedbackReport.status == "pending"
        )
    )

    allowed = db.scalar(
        select(func.count(DomainPolicy.id)).where(
            DomainPolicy.policy == "allow"
        )
    )

    blocked = db.scalar(
        select(func.count(DomainPolicy.id)).where(
            DomainPolicy.policy == "block"
        )
    )

    active = db.scalar(
        select(ModelVersion).where(
            ModelVersion.is_active.is_(True)
        )
    )

    flagged_count = func.count(URLCheck.id)

    flagged_domains = db.execute(
        select(URLCheck.domain, flagged_count.label("count"))
        .where(URLCheck.verdict == "phishing")
        .group_by(URLCheck.domain)
        .order_by(flagged_count.desc(), URLCheck.domain.asc())
        .limit(10)
    ).all()

    return {
        "top_flagged_domains": [
            {"domain": domain, "count": count}
            for domain, count in flagged_domains
        ],
        "total_checks": total,
        "phishing_checks": phishing,
        "benign_checks": benign,
        "pending_reports": pending,
        "allowlist_count": allowed,
        "blocklist_count": blocked,
        "active_model": active.version if active else None,
    }


@router.get("/history")
def history(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    verdict: Literal["benign", "phishing"] | None = None,
    db: Session = Depends(get_db),
):
    query = (
        select(URLCheck, User.email, ModelVersion.version)
        .outerjoin(User, URLCheck.user_id == User.id)
        .outerjoin(
            ModelVersion,
            URLCheck.model_version_id == ModelVersion.id,
        )
    )

    if verdict:
        query = query.where(URLCheck.verdict == verdict)

    rows = db.execute(
        query.order_by(
            URLCheck.created_at.desc(),
            URLCheck.id.desc(),
        ).offset(offset).limit(limit)
    ).all()

    return [
        {
            "id": record.id,
            "user": email,
            "url": record.url,
            "domain": record.domain,
            "verdict": record.verdict,
            "phishing_score": record.score,
            "reasons": record.reasons,
            "decision_source": record.decision_source,
            "model_version": version,
            "created_at": record.created_at,
        }
        for record, email, version in rows
    ]


@router.get("/policies")
def list_policies(db: Session = Depends(get_db)):
    records = db.scalars(
        select(DomainPolicy).order_by(
            DomainPolicy.created_at.desc()
        )
    ).all()

    return [serialize_policy(record) for record in records]


@router.post("/policies", status_code=201)
def create_policy(
    request: PolicyRequest,
    db: Session = Depends(get_db),
):
    try:
        domain = validate_domain(request.domain)
    except ValueError:
        raise HTTPException(422, "Invalid domain")

    record = DomainPolicy(
        domain=domain,
        policy=request.policy,
        reason=request.reason,
    )

    db.add(record)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Domain policy already exists")

    db.refresh(record)

    return serialize_policy(record)


@router.put("/policies/{policy_id}")
def update_policy(
    policy_id: int,
    request: PolicyRequest,
    db: Session = Depends(get_db),
):
    record = db.get(DomainPolicy, policy_id)

    if record is None:
        raise HTTPException(404, "Policy not found")

    try:
        record.domain = validate_domain(request.domain)
    except ValueError:
        raise HTTPException(422, "Invalid domain")

    record.policy = request.policy
    record.reason = request.reason

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Domain policy already exists")

    db.refresh(record)

    return serialize_policy(record)


@router.delete("/policies/{policy_id}")
def delete_policy(
    policy_id: int,
    db: Session = Depends(get_db),
):
    record = db.get(DomainPolicy, policy_id)

    if record is None:
        raise HTTPException(404, "Policy not found")

    db.delete(record)
    db.commit()

    return {"deleted": True, "id": policy_id}


@router.get("/reports")
def list_reports(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(FeedbackReport, URLCheck)
        .join(URLCheck, FeedbackReport.check_id == URLCheck.id)
        .order_by(FeedbackReport.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return [
        {
            "id": report.id,
            "check_id": report.check_id,
            "domain": check.domain,
            "original_verdict": check.verdict,
            "report_type": report.report_type,
            "reason": report.reason,
            "status": report.status,
            "created_at": report.created_at,
        }
        for report, check in rows
    ]


@router.patch("/reports/{report_id}")
def update_report(
    report_id: int,
    request: ReportStatusRequest,
    db: Session = Depends(get_db),
):
    report = db.get(FeedbackReport, report_id)

    if report is None:
        raise HTTPException(404, "Report not found")

    report.status = request.status

    db.commit()

    return {
        "id": report.id,
        "status": report.status,
    }


@router.get("/models")
def list_models(db: Session = Depends(get_db)):
    records = db.scalars(
        select(ModelVersion).order_by(
            ModelVersion.created_at.desc()
        )
    ).all()

    return [
        {
            "id": record.id,
            "version": record.version,
            "metrics": record.metrics,
            "threshold": record.threshold,
            "is_active": record.is_active,
            "created_at": record.created_at,
        }
        for record in records
    ]


from backend.app.models.entities import ReviewedTrainingSample
from backend.app.services.domain_policy_service import extract_hostname
from urllib.parse import urlsplit


class TrainingReviewRequest(BaseModel):
    url: str = Field(min_length=1, max_length=8192)
    label: Literal[0, 1]
    review_note: str = Field(min_length=10, max_length=2000)


@router.post("/reports/{report_id}/training-review", status_code=201)
def review_training_sample(
    report_id: int,
    request: TrainingReviewRequest,
    db: Session = Depends(get_db),
):
    report = db.get(FeedbackReport, report_id)

    if report is None:
        raise HTTPException(404, "Report not found")

    check = db.get(URLCheck, report.check_id)

    try:
        hostname = extract_hostname(request.url)
        parsed = urlsplit(request.url)

        if parsed.query or parsed.fragment:
            raise ValueError(
                "Remove query parameters and fragments"
            )

    except ValueError:
        raise HTTPException(
            422, "Invalid URL or sensitive URL components"
        )

    if hostname != check.domain:
        raise HTTPException(
            422, "URL domain does not match reported domain"
        )

    existing = db.scalar(
        select(ReviewedTrainingSample).where(
            ReviewedTrainingSample.report_id == report_id
        )
    )

    if existing is not None:
        raise HTTPException(
            409, "Training review already exists"
        )

    sample = ReviewedTrainingSample(
        report_id=report_id,
        url=request.url,
        label=request.label,
        review_note=request.review_note,
    )

    report.status = "reviewed"
    db.add(sample)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Duplicate training review")

    db.refresh(sample)

    return {
        "id": sample.id,
        "report_id": report_id,
        "label": sample.label,
        "status": "reviewed",
    }
