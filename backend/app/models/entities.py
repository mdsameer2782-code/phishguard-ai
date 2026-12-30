
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Text,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(20), default="user", nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    version: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False
    )

    artifact_path: Mapped[str] = mapped_column(
        String(500), nullable=False
    )

    metrics: Mapped[dict] = mapped_column(
        JSON, default=dict
    )

    threshold: Mapped[float] = mapped_column(
        Float, default=0.5
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


class URLCheck(Base):
    __tablename__ = "url_checks"

    __table_args__ = (
        CheckConstraint(
            "score >= 0 AND score <= 1",
            name="valid_prediction_score",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    model_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("model_versions.id"), nullable=True
    )

    url: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    domain: Mapped[str] = mapped_column(
        String(253), index=True
    )

    verdict: Mapped[str] = mapped_column(
        String(30), index=True
    )

    score: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    reasons: Mapped[list] = mapped_column(
        JSON, default=list
    )

    decision_source: Mapped[str] = mapped_column(
        String(30), default="model"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        index=True,
    )


class DomainPolicy(Base):
    __tablename__ = "domain_policies"

    __table_args__ = (
        CheckConstraint(
            "policy IN ('allow', 'block')",
            name="valid_domain_policy",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    domain: Mapped[str] = mapped_column(
        String(253), unique=True, nullable=False
    )

    policy: Mapped[str] = mapped_column(
        String(10), nullable=False
    )

    reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )


class FeedbackReport(Base):
    __tablename__ = "feedback_reports"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    check_id: Mapped[int] = mapped_column(
        ForeignKey("url_checks.id"), nullable=False
    )

    report_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20), default="pending"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now
    )



class ReviewedTrainingSample(Base):
    __tablename__ = "reviewed_training_samples"

    __table_args__ = (
        CheckConstraint(
            "label IN (0, 1)",
            name="valid_reviewed_training_label",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    report_id: Mapped[int] = mapped_column(
        ForeignKey("feedback_reports.id"),
        unique=True,
        nullable=False,
    )

    url: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    label: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    review_note: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
    )
