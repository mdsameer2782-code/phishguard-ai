from pathlib import Path

path = Path("backend/app/models/entities.py")
source = path.read_text(encoding="utf-8-sig")

if "class ReviewedTrainingSample" not in source:
    source += '''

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
'''

    path.write_text(source, encoding="utf-8")

print("Reviewed training sample model implemented.")
