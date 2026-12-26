from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from gitlab_integration.auth import verify_api_key

from gitlab_integration.client import (
    get_merge_request,
    get_merge_request_diffs
)
from gitlab_integration.storage import (
    save_merge_request,
    save_mr_feedback,
    get_merge_request as get_stored_merge_request
)

from gitlab_integration.context_agent import analyze_mr_context
from gitlab_integration.code_review_agent import analyze_code_review
from gitlab_integration.security_agent import analyze_security
from gitlab_integration.quality_agent import assess_quality_and_priority
from gitlab_integration.review_agent import create_consolidated_review
from gitlab_integration.adaptive_risk_model import adaptive_risk_model


router = APIRouter(prefix="/api/gitlab", tags=["GitLab MR Review"], dependencies=[Depends(verify_api_key)])


class MergeRequestRequest(BaseModel):
    project: str = Field(min_length=1, max_length=200)
    mr_iid: int = Field(gt=0)


class HumanFeedbackRequest(BaseModel):
    project: str = Field(min_length=1, max_length=200)
    mr_iid: int = Field(gt=0)
    reviewed_priority: str
    review_notes: str | None = Field(default=None, max_length=1000)
    independently_reviewed: bool = False

    @classmethod
    def validate_priority(cls, value):
        if value not in {"normal", "medium", "high"}:
            raise ValueError("Priority must be normal, medium, or high.")
        return value



@router.post("/review")
def review_merge_request(request: MergeRequestRequest):
    try:
        mr_data = get_merge_request(request.project, request.mr_iid)

        if not mr_data:
            raise HTTPException(
                status_code=404,
                detail="Merge request not found."
            )

        diffs = get_merge_request_diffs(
            request.project,
            request.mr_iid
        )

        if diffs is None:
            raise HTTPException(
                status_code=502,
                detail="Could not retrieve merge request changes."
            )

        save_merge_request(request.project, mr_data, diffs)

        context = analyze_mr_context(mr_data, diffs)
        code = analyze_code_review(mr_data, diffs)
        security = analyze_security(mr_data, diffs)

        quality = assess_quality_and_priority(
            mr_data, context, code, security
        )

        ml_features = {
            "changed_files": quality.get("changed_files_count", 0),
            "added_lines": quality.get("added_lines", 0),
            "removed_lines": quality.get("removed_lines", 0),
            "code_findings": quality.get("code_findings_count", 0),
            "security_findings": quality.get("security_findings_count", 0),
            "high_code_findings": sum(
                1 for item in code.get("findings", [])
                if item.get("severity") == "high"
            ),
            "high_security_findings": sum(
                1 for item in security.get("findings", [])
                if item.get("severity") == "high"
            ),
        }

        ml_result = adaptive_risk_model.predict(ml_features)

        report = create_consolidated_review(
            mr_data, context, code, security, quality
        )

        report["adaptive_ml_assessment"] = ml_result

        return {
            "status": "success",
            "report": report
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Merge request review failed: {str(exc)}"
        )




@router.post("/feedback")
def submit_human_feedback(request: HumanFeedbackRequest):
    priority = request.reviewed_priority
    if not request.independently_reviewed:
        raise HTTPException(
            status_code=403,
            detail="Independent human review confirmation is required."
        )

    if priority not in {"normal", "medium", "high"}:
        raise HTTPException(
            status_code=422,
            detail="Priority must be normal, medium, or high."
        )

    try:
        stored = get_stored_merge_request(
            request.project,
            request.mr_iid
        )

        if stored is None:
            raise HTTPException(
                status_code=404,
                detail="Fetch and analyze this merge request before submitting feedback."
            )

        mr_data = stored["mr_data"]
        diffs = stored["diffs"]

        context = analyze_mr_context(mr_data, diffs)
        code = analyze_code_review(mr_data, diffs)
        security = analyze_security(mr_data, diffs)

        quality = assess_quality_and_priority(
            mr_data, context, code, security
        )

        features = {
            "changed_files": quality.get("changed_files_count", 0),
            "added_lines": quality.get("added_lines", 0),
            "removed_lines": quality.get("removed_lines", 0),
            "code_findings": quality.get("code_findings_count", 0),
            "security_findings": quality.get("security_findings_count", 0),
            "high_code_findings": sum(
                1 for item in code.get("findings", [])
                if item.get("severity") == "high"
            ),
            "high_security_findings": sum(
                1 for item in security.get("findings", [])
                if item.get("severity") == "high"
            ),
        }

        saved_review = save_mr_feedback(
            project=request.project,
            mr_iid=request.mr_iid,
            reviewed_priority=priority,
            features=features,
            review_notes=request.review_notes
        )

        return {
            "status": "success",
            "message": "Human review feedback saved with actual MR features.",
            "feedback": saved_review
        }

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not save human feedback: {str(exc)}"
        )
