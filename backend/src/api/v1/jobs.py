from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from src.api.deps import get_db, get_current_active_user
from src.core.audit import log_audit
from src.models.business import AssessmentResult
from src.models.extended import JobPosting, UserJobAction
from src.models.user import User as UserModel
from src.schemas.extended import JobPostingOut, JobApplyRequest, JobApplicationOut

router = APIRouter()


def _compute_dynamic_match_rate(job: JobPosting, user: UserModel, latest_assessment: Optional[AssessmentResult]) -> int:
    rate = job.base_match_rate or 80
    user_skills = {str(s).lower() for s in (user.skills or [])}
    job_tags = {str(t).lower() for t in (job.tags or [])}
    overlap = len(user_skills & job_tags)
    rate += overlap * 3
    if latest_assessment and latest_assessment.percentage:
        delta = round((latest_assessment.percentage - 75) * 0.15)
        rate += delta
    return max(55, min(99, rate))


@router.get("", response_model=List[JobPostingOut])
def list_jobs(
    keyword: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    jobs = db.query(JobPosting).order_by(JobPosting.id.asc()).all()
    actions = db.query(UserJobAction).filter(UserJobAction.user_id == current_user.id).all()
    fav_ids = {a.job_id for a in actions if a.action_type == "favorite"}
    applied_ids = {a.job_id for a in actions if a.action_type == "apply"}
    latest_assessment = (
        db.query(AssessmentResult)
        .filter(AssessmentResult.user_id == current_user.id)
        .order_by(AssessmentResult.created_at.desc())
        .first()
    )

    results = []
    for j in jobs:
        if location and location != "全部" and j.location != location:
            continue
        if keyword and keyword.strip():
            kw = keyword.strip().lower()
            if kw not in j.title.lower() and kw not in j.company.lower() and not any(kw in str(t).lower() for t in (j.tags or [])):
                continue
        results.append(
            JobPostingOut(
                id=j.id,
                title=j.title,
                company=j.company,
                matchRate=_compute_dynamic_match_rate(j, current_user, latest_assessment),
                salary=j.salary,
                location=j.location,
                experience=j.experience,
                education=j.education,
                jobType=j.job_type,
                logo=j.logo,
                tags=j.tags or [],
                description=j.description,
                responsibilities=j.responsibilities or [],
                requirements=j.requirements or [],
                benefits=j.benefits or [],
                companyInfo=j.company_info,
                publishDate=j.publish_date,
                deadline=j.deadline,
                isFavorite=j.id in fav_ids,
                isApplied=j.id in applied_ids,
            )
        )
    results.sort(key=lambda x: x.matchRate, reverse=True)
    return results


@router.post("/{job_id}/favorite")
def toggle_favorite_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    job = db.query(JobPosting).filter(JobPosting.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    existing = (
        db.query(UserJobAction)
        .filter(
            UserJobAction.user_id == current_user.id,
            UserJobAction.job_id == job_id,
            UserJobAction.action_type == "favorite",
        )
        .first()
    )
    if existing:
        db.delete(existing)
        is_fav = False
    else:
        db.add(UserJobAction(user_id=current_user.id, job_id=job_id, action_type="favorite", status="active"))
        is_fav = True
    db.commit()
    return {"job_id": job_id, "isFavorite": is_fav}


@router.post("/{job_id}/apply", response_model=JobApplicationOut)
def apply_job(
    job_id: int,
    payload: JobApplyRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    job = db.query(JobPosting).filter(JobPosting.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")

    existing = (
        db.query(UserJobAction)
        .filter(
            UserJobAction.user_id == current_user.id,
            UserJobAction.job_id == job_id,
            UserJobAction.action_type == "apply",
        )
        .first()
    )
    if existing:
        return JobApplicationOut(
            id=existing.id,
            job_id=job.id,
            job_title=job.title,
            company=job.company,
            status=existing.status,
            note=existing.note or "",
            created_at=existing.created_at,
        )

    action = UserJobAction(
        user_id=current_user.id,
        job_id=job_id,
        action_type="apply",
        resume_id=payload.resume_id,
        note=payload.note,
        status="submitted",
    )
    db.add(action)
    db.commit()
    db.refresh(action)
    log_audit(db, action="apply_job", resource=f"job:{job_id}", user_id=current_user.id, request=request, details={"company": job.company, "title": job.title})
    return JobApplicationOut(
        id=action.id,
        job_id=job.id,
        job_title=job.title,
        company=job.company,
        status=action.status,
        note=action.note or "",
        created_at=action.created_at,
    )


@router.get("/applications", response_model=List[JobApplicationOut])
def list_job_applications(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    rows = (
        db.query(UserJobAction)
        .filter(UserJobAction.user_id == current_user.id, UserJobAction.action_type == "apply")
        .order_by(UserJobAction.created_at.desc())
        .all()
    )
    return [
        JobApplicationOut(
            id=r.id,
            job_id=r.job_id,
            job_title=r.job.title if r.job else "",
            company=r.job.company if r.job else "",
            status=r.status,
            note=r.note or "",
            created_at=r.created_at,
        )
        for r in rows
    ]
