import math
import random
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from src.api.deps import get_db, get_current_active_user
from src.models.business import Question, QuestionBank
from src.models.user import User as UserModel
from src.schemas.interview import (
    QuestionBankOut,
    QuestionCreate,
    QuestionOut,
    PaginatedQuestions,
)

router = APIRouter()


@router.get("/banks", response_model=List[QuestionBankOut])
def list_question_banks(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    banks = db.query(QuestionBank).all()
    counts = dict(
        db.query(Question.job_category, func.count(Question.id))
        .group_by(Question.job_category)
        .all()
    )
    results = []
    for b in banks:
        results.append(
            QuestionBankOut(
                id=b.id,
                name=b.name,
                job_category=b.job_category,
                description=b.description or "",
                difficulty=b.difficulty or "medium",
                icon=b.icon or "Briefcase",
                question_count=counts.get(b.job_category, 0),
            )
        )
    return results


@router.get("/random", response_model=List[QuestionOut])
def get_random_questions(
    job: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    mode: Optional[str] = Query(default=None),
    count: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(Question)
    if mode in ("technical", "behavioral", "pressure"):
        query = query.filter(Question.question_type == mode)
    if job and job != "all" and mode == "technical":
        query = query.filter(Question.job_category == job)
    if difficulty and difficulty != "all":
        query = query.filter(Question.difficulty == difficulty)

    candidates = query.all()

    # Relax difficulty filter if not enough questions
    if len(candidates) < count:
        relaxed = db.query(Question)
        if mode in ("technical", "behavioral", "pressure"):
            relaxed = relaxed.filter(Question.question_type == mode)
        if job and job != "all" and mode == "technical":
            relaxed = relaxed.filter(Question.job_category == job)
        extra = [q for q in relaxed.all() if q.id not in {c.id for c in candidates}]
        candidates.extend(extra)

    # Final fallback across entire bank
    if len(candidates) < count:
        existing_ids = {c.id for c in candidates}
        fallback = [q for q in db.query(Question).all() if q.id not in existing_ids]
        candidates.extend(fallback)

    random.shuffle(candidates)
    return candidates[:count]


@router.get("", response_model=PaginatedQuestions)
def list_questions(
    job: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    type: Optional[str] = Query(default=None),
    keyword: Optional[str] = Query(default=None),
    bank_id: Optional[int] = Query(default=None),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(Question)
    if job and job != "all":
        query = query.filter(Question.job_category == job)
    if difficulty and difficulty != "all":
        query = query.filter(Question.difficulty == difficulty)
    if type and type != "all":
        query = query.filter(Question.question_type == type)
    if bank_id is not None:
        query = query.filter(Question.bank_id == bank_id)

    all_matched = query.order_by(Question.id.asc()).all()
    if keyword and keyword.strip():
        kw = keyword.strip().lower()
        all_matched = [
            q for q in all_matched
            if kw in (q.content or "").lower()
            or kw in (q.standard_answer or "").lower()
            or any(kw in str(t).lower() for t in (q.tags or []))
        ]

    total = len(all_matched)
    pages = max(1, math.ceil(total / size))
    start = (page - 1) * size
    items = all_matched[start : start + size]

    return PaginatedQuestions(items=items, total=total, page=page, size=size, pages=pages)


@router.get("/{question_id}", response_model=QuestionOut)
def get_question(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="题目不存在")
    q.views = (q.views or 0) + 1
    db.commit()
    db.refresh(q)
    return q


@router.post("", response_model=QuestionOut)
def create_question(
    obj_in: QuestionCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    q = Question(**obj_in.model_dump())
    db.add(q)
    db.commit()
    db.refresh(q)
    return q


@router.post("/{question_id}/like", response_model=QuestionOut)
def like_question(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    q = db.query(Question).filter(Question.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="题目不存在")
    q.likes = (q.likes or 0) + 1
    db.commit()
    db.refresh(q)
    return q
