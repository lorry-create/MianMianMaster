from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from src.api.deps import get_db, get_current_active_user
from src.core.audit import log_audit
from src.core.scoring import calculate_assessment_result, evaluate_interview_answer
from src.models.business import (
    Question,
    QuestionBank,
    InterviewSession,
    Report,
    UserQuestionRecord,
    KnowledgeCategory,
    KnowledgeResource,
    AssessmentQuestion,
    AssessmentResult,
    LearningPath,
    PathStep,
    UserPathProgress,
)
from src.models.extended import (
    UserBankFavorite,
    PracticeAttempt,
    KnowledgeResourceInteraction,
    UserAchievement,
)
from src.models.user import User as UserModel
from src.schemas.extended import (
    PracticeSubmitRequest,
    PracticeSubmitResultOut,
    ProfileAbilitySummaryOut,
    ResourceInteractRequest,
)
from src.schemas.interview import (
    UserQuestionRecordCreate,
    UserQuestionRecordUpdate,
    UserQuestionRecordOut,
    QuestionOut,
    KnowledgeCategoryOut,
    KnowledgeTopicOut,
    KnowledgeResourceOut,
    AssessmentQuestionOut,
    AssessmentSubmitRequest,
    AssessmentResultOut,
    LearningPathOut,
    PathStepOut,
    PathStepProgressUpdate,
)

router = APIRouter()


# ================= User Question Records (Wrong Book / Favorites) =================

@router.post("/user-question-records", response_model=UserQuestionRecordOut)
def upsert_user_question_record(
    payload: UserQuestionRecordCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    question = db.query(Question).filter(Question.id == payload.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="题目不存在")

    existing = (
        db.query(UserQuestionRecord)
        .filter(
            UserQuestionRecord.user_id == current_user.id,
            UserQuestionRecord.question_id == payload.question_id,
            UserQuestionRecord.record_type == payload.record_type,
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if existing:
        if payload.record_type == "wrong":
            existing.mistake_count = (existing.mistake_count or 0) + 1
            existing.status = payload.status or "unreviewed"
        if payload.user_answer:
            existing.user_answer = payload.user_answer
        existing.last_practiced_at = now
        db.commit()
        db.refresh(existing)
        record = existing
    else:
        record = UserQuestionRecord(
            user_id=current_user.id,
            question_id=payload.question_id,
            record_type=payload.record_type,
            status=payload.status or ("unreviewed" if payload.record_type == "wrong" else "active"),
            user_answer=payload.user_answer or "",
            mistake_count=1,
            last_practiced_at=now,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

    out = UserQuestionRecordOut.model_validate(record)
    out.question = QuestionOut.model_validate(question)
    return out


@router.get("/user-question-records", response_model=List[UserQuestionRecordOut])
def list_user_question_records(
    type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(UserQuestionRecord).filter(UserQuestionRecord.user_id == current_user.id)
    if type in ("wrong", "favorite"):
        query = query.filter(UserQuestionRecord.record_type == type)
    records = query.order_by(UserQuestionRecord.updated_at.desc()).all()
    results = []
    for rec in records:
        out = UserQuestionRecordOut.model_validate(rec)
        if rec.question:
            out.question = QuestionOut.model_validate(rec.question)
        results.append(out)
    return results


@router.patch("/user-question-records/{record_id}", response_model=UserQuestionRecordOut)
def update_user_question_record(
    record_id: int,
    payload: UserQuestionRecordUpdate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    rec = (
        db.query(UserQuestionRecord)
        .filter(UserQuestionRecord.id == record_id, UserQuestionRecord.user_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="记录不存在")
    if payload.status is not None:
        rec.status = payload.status
    if payload.user_answer is not None:
        rec.user_answer = payload.user_answer
    rec.last_practiced_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(rec)
    out = UserQuestionRecordOut.model_validate(rec)
    if rec.question:
        out.question = QuestionOut.model_validate(rec.question)
    return out


@router.delete("/user-question-records/{record_id}")
def delete_user_question_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    rec = (
        db.query(UserQuestionRecord)
        .filter(UserQuestionRecord.id == record_id, UserQuestionRecord.user_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="记录不存在")
    db.delete(rec)
    db.commit()
    return {"deleted": True, "id": record_id}


# ================= Knowledge Base (3-level) =================

@router.get("/knowledge/categories", response_model=List[KnowledgeCategoryOut])
def list_knowledge_categories(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    cats = db.query(KnowledgeCategory).order_by(KnowledgeCategory.sort_order.asc()).all()
    results = []
    for cat in cats:
        results.append(
            KnowledgeCategoryOut(
                id=cat.id,
                name=cat.name,
                icon=cat.icon,
                color=cat.color,
                description=cat.description,
                resource_count=len(cat.resources) + sum(t.resource_count for t in cat.topics),
                topics=[KnowledgeTopicOut.model_validate(t) for t in cat.topics],
            )
        )
    return results


@router.get("/knowledge/resources", response_model=List[KnowledgeResourceOut])
def list_knowledge_resources(
    category_id: Optional[int] = Query(default=None),
    topic_id: Optional[int] = Query(default=None),
    keyword: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(KnowledgeResource)
    if category_id is not None:
        query = query.filter(KnowledgeResource.category_id == category_id)
    if topic_id is not None:
        query = query.filter(KnowledgeResource.topic_id == topic_id)
    items = query.order_by(KnowledgeResource.id.asc()).all()
    if keyword and keyword.strip():
        kw = keyword.strip().lower()
        items = [
            r for r in items
            if kw in (r.title or "").lower()
            or kw in (r.summary or "").lower()
            or any(kw in str(t).lower() for t in (r.tags or []))
        ]
    return items


# ================= Assessments (Ported from assessment.ts) =================

@router.get("/assessments/questions", response_model=List[AssessmentQuestionOut])
def list_assessment_questions(
    type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(AssessmentQuestion)
    if type and type != "all":
        query = query.filter(AssessmentQuestion.assessment_type == type)
    return query.order_by(AssessmentQuestion.sort_order.asc()).all()


@router.post("/assessments/submit", response_model=AssessmentResultOut)
def submit_assessment(
    payload: AssessmentSubmitRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(AssessmentQuestion)
    if payload.assessment_type and payload.assessment_type != "all":
        query = query.filter(AssessmentQuestion.assessment_type == payload.assessment_type)
    questions = query.order_by(AssessmentQuestion.sort_order.asc()).all()
    if not questions:
        raise HTTPException(status_code=400, detail="未找到对应类型的测评题目")

    q_dicts = [
        {
            "id": q.id,
            "category": q.category,
            "subcategory": q.subcategory,
            "question": q.question,
            "type": q.question_type,
            "options": q.options or [],
            "weight": q.weight,
        }
        for q in questions
    ]
    calc = calculate_assessment_result(q_dicts, payload.answers, payload.assessment_type)

    res_obj = AssessmentResult(
        user_id=current_user.id,
        assessment_type=payload.assessment_type,
        answers=payload.answers,
        score=calc["score"],
        percentage=calc["percentage"],
        total_possible_score=calc["totalPossibleScore"],
        personality_type=calc["personalityType"],
        strengths=calc["strengths"],
        weaknesses=calc["weaknesses"],
        recommendations=calc["recommendations"],
        career_fit=calc["careerFit"],
        skill_gaps=calc["skillGaps"],
        detailed_scores=calc["detailedScores"],
        learning_plan=calc["learningPlan"],
    )
    db.add(res_obj)
    db.commit()
    db.refresh(res_obj)

    log_audit(
        db,
        action="submit_assessment",
        resource=f"assessment:{res_obj.id}",
        user_id=current_user.id,
        request=request,
        details={"assessment_type": payload.assessment_type, "percentage": res_obj.percentage},
    )
    return res_obj


@router.get("/assessments/results", response_model=List[AssessmentResultOut])
def list_assessment_results(
    type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(AssessmentResult).filter(AssessmentResult.user_id == current_user.id)
    if type:
        query = query.filter(AssessmentResult.assessment_type == type)
    return query.order_by(AssessmentResult.created_at.desc()).all()


# ================= Learning Paths =================

@router.get("/learning-paths", response_model=List[LearningPathOut])
def list_learning_paths(
    job: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(LearningPath)
    if job and job != "all":
        query = query.filter(LearningPath.job_category == job)
    paths = query.order_by(LearningPath.id.asc()).all()

    progress_rows = (
        db.query(UserPathProgress)
        .filter(UserPathProgress.user_id == current_user.id)
        .all()
    )
    prog_map = {p.step_id: p for p in progress_rows}

    out_list = []
    for p in paths:
        steps_out = []
        completed_cnt = 0
        for s in p.steps:
            up = prog_map.get(s.id)
            done = bool(up.completed) if up else False
            pct = up.progress if up else (100 if done else 0)
            if done:
                completed_cnt += 1
            steps_out.append(
                PathStepOut(
                    id=s.id,
                    path_id=s.path_id,
                    step_order=s.step_order,
                    title=s.title,
                    description=s.description,
                    resource_type=s.resource_type,
                    duration=s.duration,
                    completed=done,
                    progress=pct,
                )
            )
        overall_pct = round((completed_cnt / len(p.steps)) * 100) if p.steps else 0
        out_list.append(
            LearningPathOut(
                id=p.id,
                title=p.title,
                job_category=p.job_category,
                level=p.level,
                description=p.description,
                estimated_hours=p.estimated_hours,
                tags=p.tags or [],
                progress=overall_pct,
                steps=steps_out,
            )
        )
    return out_list


@router.put("/learning-paths/{path_id}/steps/{step_id}", response_model=PathStepOut)
def update_learning_path_step(
    path_id: int,
    step_id: int,
    payload: PathStepProgressUpdate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    step = db.query(PathStep).filter(PathStep.id == step_id, PathStep.path_id == path_id).first()
    if not step:
        raise HTTPException(status_code=404, detail="学习阶段不存在")

    prog = (
        db.query(UserPathProgress)
        .filter(
            UserPathProgress.user_id == current_user.id,
            UserPathProgress.path_id == path_id,
            UserPathProgress.step_id == step_id,
        )
        .first()
    )
    pct = payload.progress if payload.progress is not None else (100 if payload.completed else 0)
    if prog:
        prog.completed = payload.completed
        prog.progress = pct
    else:
        prog = UserPathProgress(
            user_id=current_user.id,
            path_id=path_id,
            step_id=step_id,
            completed=payload.completed,
            progress=pct,
        )
        db.add(prog)
    db.commit()

    return PathStepOut(
        id=step.id,
        path_id=step.path_id,
        step_order=step.step_order,
        title=step.title,
        description=step.description,
        resource_type=step.resource_type,
        duration=step.duration,
        completed=prog.completed,
        progress=prog.progress,
    )


# ================= P1 Gaps: Resource Interact, Favorite Banks, Practice, Ability Summary =================

@router.get("/knowledge/resources/{resource_id}", response_model=KnowledgeResourceOut)
def get_knowledge_resource_detail(
    resource_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    res = db.query(KnowledgeResource).filter(KnowledgeResource.id == resource_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="知识资源不存在")
    res.views = (res.views or 0) + 1
    db.commit()
    db.refresh(res)
    return res


@router.post("/knowledge/resources/{resource_id}/interact")
def interact_knowledge_resource(
    resource_id: int,
    payload: ResourceInteractRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    res = db.query(KnowledgeResource).filter(KnowledgeResource.id == resource_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="知识资源不存在")
    existing = (
        db.query(KnowledgeResourceInteraction)
        .filter(
            KnowledgeResourceInteraction.user_id == current_user.id,
            KnowledgeResourceInteraction.resource_id == resource_id,
            KnowledgeResourceInteraction.interaction_type == payload.action,
        )
        .first()
    )
    if existing:
        db.delete(existing)
        if payload.action == "like":
            res.likes = max(0, (res.likes or 0) - 1)
        active = False
    else:
        db.add(KnowledgeResourceInteraction(user_id=current_user.id, resource_id=resource_id, interaction_type=payload.action))
        if payload.action == "like":
            res.likes = (res.likes or 0) + 1
        active = True
    db.commit()
    return {"resource_id": resource_id, "action": payload.action, "active": active, "likes": res.likes}


@router.get("/question-banks/favorites", response_model=List[int])
def list_favorite_banks(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    rows = db.query(UserBankFavorite).filter(UserBankFavorite.user_id == current_user.id).all()
    return [r.bank_id for r in rows]


@router.post("/question-banks/{bank_id}/favorite")
def toggle_favorite_bank(
    bank_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    bank = db.query(QuestionBank).filter(QuestionBank.id == bank_id).first()
    if not bank:
        raise HTTPException(status_code=404, detail="题库不存在")
    existing = (
        db.query(UserBankFavorite)
        .filter(UserBankFavorite.user_id == current_user.id, UserBankFavorite.bank_id == bank_id)
        .first()
    )
    if existing:
        db.delete(existing)
        favorited = False
    else:
        db.add(UserBankFavorite(user_id=current_user.id, bank_id=bank_id))
        favorited = True
    db.commit()
    return {"bank_id": bank_id, "favorited": favorited}


@router.get("/practice/bank/{bank_id}")
def get_bank_practice_questions(
    bank_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    bank = db.query(QuestionBank).filter(QuestionBank.id == bank_id).first()
    if not bank:
        bank = db.query(QuestionBank).first()
    if not bank:
        raise HTTPException(status_code=404, detail="暂无题库")
    questions = db.query(Question).filter(Question.bank_id == bank.id).limit(10).all()
    return {
        "id": bank.id,
        "title": bank.name,
        "description": bank.description,
        "category": bank.job_category,
        "questionCount": len(questions),
        "estimatedTime": f"{max(15, len(questions) * 5)}分钟",
        "passRate": 75,
        "questions": [QuestionOut.model_validate(q) for q in questions],
    }


@router.post("/practice/submit", response_model=PracticeSubmitResultOut)
def submit_practice_attempt(
    payload: PracticeSubmitRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    details = []
    scores = []
    correct_cnt = 0
    wrong_recorded = 0
    now = datetime.now(timezone.utc)

    for item in payload.answers:
        q = db.query(Question).filter(Question.id == item.question_id).first()
        if not q:
            continue
        ev = evaluate_interview_answer(
            question_text=q.content,
            answer=item.answer,
            standard_answer=q.standard_answer or "",
            tags=q.tags or [],
            question_type=q.question_type,
            difficulty=q.difficulty,
        )
        scores.append(ev["score"])
        is_ok = ev["score"] >= 70
        if is_ok:
            correct_cnt += 1
        else:
            existing_wrong = (
                db.query(UserQuestionRecord)
                .filter(
                    UserQuestionRecord.user_id == current_user.id,
                    UserQuestionRecord.question_id == q.id,
                    UserQuestionRecord.record_type == "wrong",
                )
                .first()
            )
            if existing_wrong:
                existing_wrong.mistake_count = (existing_wrong.mistake_count or 0) + 1
                existing_wrong.user_answer = item.answer
                existing_wrong.status = "unreviewed"
                existing_wrong.last_practiced_at = now
            else:
                db.add(UserQuestionRecord(
                    user_id=current_user.id,
                    question_id=q.id,
                    record_type="wrong",
                    status="unreviewed",
                    user_answer=item.answer,
                    mistake_count=1,
                    last_practiced_at=now,
                ))
            wrong_recorded += 1

        details.append({
            "question_id": q.id,
            "content": q.content,
            "score": ev["score"],
            "passed": is_ok,
            "feedback": ev["feedback"],
            "standard_answer": q.standard_answer,
        })

    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    attempt = PracticeAttempt(
        user_id=current_user.id,
        bank_id=payload.bank_id,
        path_name=payload.path_name,
        total_questions=len(details),
        correct_count=correct_cnt,
        score=avg_score,
        answers=details,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    log_audit(db, action="submit_practice", resource=f"practice:{attempt.id}", user_id=current_user.id, request=request, details={"score": avg_score, "wrong_recorded": wrong_recorded})
    return PracticeSubmitResultOut(
        attempt_id=attempt.id,
        total_questions=len(details),
        correct_count=correct_cnt,
        score=avg_score,
        wrong_recorded=wrong_recorded,
        details=details,
    )


@router.get("/profile/ability-summary", response_model=ProfileAbilitySummaryOut)
def get_profile_ability_summary(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    reports = db.query(Report).filter(Report.user_id == current_user.id).all()
    sessions_cnt = db.query(InterviewSession).filter(InterviewSession.candidate_id == current_user.id).count()
    certs_cnt = db.query(UserAchievement).filter(UserAchievement.user_id == current_user.id, UserAchievement.unlocked == True).count()  # noqa: E712
    fav_banks = [r.bank_id for r in db.query(UserBankFavorite).filter(UserBankFavorite.user_id == current_user.id).all()]

    names = ["专业技术", "问题解决", "项目深度", "沟通表达", "行为素养", "团队协作"]
    required = [90, 88, 85, 85, 82, 85]

    if reports:
        avg_overall = round(sum(r.overall_score for r in reports) / len(reports), 1)
        dim_buckets: dict[str, list[float]] = {n: [] for n in names}
        for r in reports:
            for d in (r.dimensions or []):
                if d.name in dim_buckets:
                    dim_buckets[d.name].append(d.score)
        current_scores = [
            round(sum(dim_buckets[n]) / len(dim_buckets[n])) if dim_buckets[n] else round(avg_overall)
            for n in names
        ]
    else:
        avg_overall = 0.0
        current_scores = [78, 76, 72, 82, 79, 80]

    gaps = []
    strengths = []
    for n, cur, req in zip(names, current_scores, required):
        diff = req - cur
        if diff > 5:
            gaps.append({"name": n, "gap": diff, "level": "high" if diff >= 15 else "medium"})
        else:
            strengths.append({"name": n, "score": cur})

    return ProfileAbilitySummaryOut(
        total_interviews=sessions_cnt,
        average_score=avg_overall,
        certifications_count=certs_cnt,
        radar_indicators=[{"name": n, "max": 100} for n in names],
        current_scores=current_scores,
        required_scores=required,
        gap_skills=gaps,
        strengths=strengths,
        favorite_bank_ids=fav_banks,
    )

