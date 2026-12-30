from pathlib import Path

path = Path("backend/app/api/admin.py")
source = path.read_text(encoding="utf-8-sig")

if "class TrainingReviewRequest" not in source:
    source += '''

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
'''

    path.write_text(source, encoding="utf-8")

print("Authenticated training review endpoint implemented.")
