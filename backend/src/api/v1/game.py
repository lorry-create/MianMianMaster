from datetime import datetime, timezone
from typing import List, Dict
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from src.api.deps import get_db, get_current_active_user
from src.core.audit import log_audit
from src.core.scoring import evaluate_interview_answer
from src.models.business import Question, InterviewSession
from src.models.extended import GameLevel, UserGameProgress, Achievement, UserAchievement
from src.models.user import User as UserModel
from src.schemas.extended import (
    GameLevelOut,
    GameOverviewOut,
    GameLevelDetailOut,
    GameSubmitRequest,
    GameSubmitResultOut,
    AchievementOut,
    LeaderboardEntryOut,
)
from src.schemas.interview import QuestionOut

router = APIRouter()


def _resolve_levels_for_user(db: Session, user_id: int) -> List[GameLevelOut]:
    levels = db.query(GameLevel).order_by(GameLevel.sort_order.asc()).all()
    prog_rows = db.query(UserGameProgress).filter(UserGameProgress.user_id == user_id).all()
    prog_map: Dict[int, UserGameProgress] = {p.level_id: p for p in prog_rows}

    completed_ids = {lid for lid, p in prog_map.items() if p.progress >= 100 or p.status == "completed"}

    out: List[GameLevelOut] = []
    for lv in levels:
        prog = prog_map.get(lv.id)
        is_unlocked = (
            lv.unlock_after_level_id is None
            or lv.unlock_after_level_id in completed_ids
            or (prog is not None and prog.status in ("unlocked", "completed"))
        )
        if prog and (prog.status == "completed" or prog.progress >= 100):
            status_label = "已通关"
        elif is_unlocked:
            status_label = "已解锁"
        else:
            status_label = "待解锁"

        out.append(
            GameLevelOut(
                id=lv.id,
                name=lv.name,
                title=lv.title,
                description=lv.description,
                difficulty=lv.difficulty,
                difficulty_label=lv.difficulty_label,
                interviewer_role=lv.interviewer_role,
                company_type=lv.company_type,
                interview_type=lv.interview_type,
                question_count=lv.question_count,
                time_limit_minutes=lv.time_limit_minutes,
                reward=lv.reward,
                skills=lv.skills or [],
                objectives=lv.objectives or [],
                unlock_after_level_id=lv.unlock_after_level_id,
                icon=lv.icon,
                background=lv.background,
                status=status_label,
                progress=prog.progress if prog else 0,
                attempts=prog.attempts if prog else 0,
                best_score=prog.best_score if prog else 0.0,
                total_time_seconds=prog.total_time_seconds if prog else 0,
                questions_answered=prog.questions_answered if prog else 0,
                questions_correct=prog.questions_correct if prog else 0,
                badge=prog.badge if prog else None,
            )
        )
    return out


def _sync_achievements(db: Session, user_id: int) -> List[str]:
    achievements = db.query(Achievement).all()
    prog_rows = db.query(UserGameProgress).filter(UserGameProgress.user_id == user_id).all()
    completed_cnt = sum(1 for p in prog_rows if p.status == "completed" or p.progress >= 100)
    best_score = max((p.best_score or 0.0 for p in prog_rows), default=0.0)
    total_attempts = sum(p.attempts or 0 for p in prog_rows) + (
        db.query(InterviewSession).filter(InterviewSession.candidate_id == user_id).count()
    )

    newly_unlocked: List[str] = []
    now = datetime.now(timezone.utc)
    for ach in achievements:
        ua = (
            db.query(UserAchievement)
            .filter(UserAchievement.user_id == user_id, UserAchievement.achievement_id == ach.id)
            .first()
        )
        if ach.target_type == "level_complete":
            pct = min(100, int((completed_cnt / max(1, ach.target_value)) * 100))
            reached = completed_cnt >= ach.target_value
        elif ach.target_type == "best_score":
            pct = min(100, int((best_score / max(1, ach.target_value)) * 100))
            reached = best_score >= ach.target_value
        else:
            pct = min(100, int((total_attempts / max(1, ach.target_value)) * 100))
            reached = total_attempts >= ach.target_value

        if ua is None:
            ua = UserAchievement(
                user_id=user_id,
                achievement_id=ach.id,
                unlocked=reached,
                progress=100 if reached else pct,
                unlocked_at=now if reached else None,
            )
            db.add(ua)
            if reached:
                newly_unlocked.append(ach.name)
        else:
            was_unlocked = ua.unlocked
            ua.progress = 100 if reached else pct
            if reached and not was_unlocked:
                ua.unlocked = True
                ua.unlocked_at = now
                newly_unlocked.append(ach.name)
    db.commit()
    return newly_unlocked


@router.get("/levels", response_model=GameOverviewOut)
def get_game_overview(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    levels = _resolve_levels_for_user(db, current_user.id)
    completed = sum(1 for lv in levels if lv.status == "已通关")
    total_attempts = sum(lv.attempts for lv in levels)
    total_answered = sum(lv.questions_answered for lv in levels)
    total_correct = sum(lv.questions_correct for lv in levels)
    accuracy = round((total_correct / total_answered) * 100) if total_answered > 0 else 0
    total_time_min = round(sum(lv.total_time_seconds for lv in levels) / 60)
    total_score = int(sum(lv.best_score * 5 for lv in levels))
    return GameOverviewOut(
        completed_levels=completed,
        total_levels=len(levels),
        total_attempts=total_attempts,
        total_questions_answered=total_answered,
        accuracy_rate=accuracy,
        total_time_minutes=total_time_min,
        total_score=total_score,
        levels=levels,
    )


@router.get("/levels/{level_id}", response_model=GameLevelDetailOut)
def get_game_level_detail(
    level_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    levels = _resolve_levels_for_user(db, current_user.id)
    target = next((lv for lv in levels if lv.id == level_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="关卡不存在")

    q_query = db.query(Question).filter(Question.difficulty == target.difficulty)
    questions = q_query.limit(target.question_count).all()
    if len(questions) < target.question_count:
        existing_ids = {q.id for q in questions}
        extra = (
            db.query(Question)
            .filter(~Question.id.in_(existing_ids) if existing_ids else True)
            .limit(target.question_count - len(questions))
            .all()
        )
        questions.extend(extra)

    return GameLevelDetailOut(
        **target.model_dump(),
        questions=[QuestionOut.model_validate(q) for q in questions],
    )


@router.post("/levels/{level_id}/submit", response_model=GameSubmitResultOut)
def submit_game_level(
    level_id: int,
    payload: GameSubmitRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    level = db.query(GameLevel).filter(GameLevel.id == level_id).first()
    if not level:
        raise HTTPException(status_code=404, detail="关卡不存在")

    feedbacks = []
    scores = []
    correct_count = 0

    for item in payload.answers:
        q_obj = db.query(Question).filter(Question.id == item.question_id).first() if item.question_id else None
        ev = evaluate_interview_answer(
            question_text=item.question_text or (q_obj.content if q_obj else "关卡问题"),
            answer=item.answer,
            standard_answer=q_obj.standard_answer if q_obj else "",
            tags=q_obj.tags if q_obj else [],
            question_type=q_obj.question_type if q_obj else "technical",
            difficulty=level.difficulty,
            duration_seconds=item.duration_seconds,
        )
        scores.append(ev["score"])
        if ev["score"] >= 70:
            correct_count += 1
        feedbacks.append({
            "question_id": item.question_id,
            "question_text": item.question_text or (q_obj.content if q_obj else ""),
            "score": ev["score"],
            "feedback": ev["feedback"],
        })

    avg_score = round(sum(scores) / len(scores), 1) if scores else 65.0
    passed = avg_score >= 60.0
    badge = "gold" if avg_score >= 90 else ("silver" if avg_score >= 80 else ("bronze" if passed else None))

    prog = (
        db.query(UserGameProgress)
        .filter(UserGameProgress.user_id == current_user.id, UserGameProgress.level_id == level_id)
        .first()
    )
    if prog is None:
        prog = UserGameProgress(
            user_id=current_user.id,
            level_id=level_id,
            status="completed" if passed else "unlocked",
            progress=100 if passed else min(90, int(avg_score)),
            attempts=1,
            best_score=avg_score,
            total_time_seconds=payload.total_time_seconds,
            questions_answered=len(payload.answers),
            questions_correct=correct_count,
            badge=badge,
        )
        db.add(prog)
    else:
        prog.attempts = (prog.attempts or 0) + 1
        prog.best_score = max(prog.best_score or 0.0, avg_score)
        prog.total_time_seconds = (prog.total_time_seconds or 0) + payload.total_time_seconds
        prog.questions_answered = (prog.questions_answered or 0) + len(payload.answers)
        prog.questions_correct = (prog.questions_correct or 0) + correct_count
        if passed:
            prog.status = "completed"
            prog.progress = 100
            if badge:
                prog.badge = badge
        else:
            prog.progress = max(prog.progress or 0, min(90, int(avg_score)))

    unlocked_next_id = None
    if passed:
        next_lv = db.query(GameLevel).filter(GameLevel.unlock_after_level_id == level_id).first()
        if next_lv:
            unlocked_next_id = next_lv.id
            next_prog = (
                db.query(UserGameProgress)
                .filter(UserGameProgress.user_id == current_user.id, UserGameProgress.level_id == next_lv.id)
                .first()
            )
            if next_prog is None:
                db.add(UserGameProgress(user_id=current_user.id, level_id=next_lv.id, status="unlocked", progress=0))

    db.commit()
    newly_unlocked = _sync_achievements(db, current_user.id)

    log_audit(
        db,
        action="submit_game_level",
        resource=f"game_level:{level_id}",
        user_id=current_user.id,
        request=request,
        details={"score": avg_score, "passed": passed},
    )

    return GameSubmitResultOut(
        level_id=level_id,
        score=avg_score,
        passed=passed,
        correct_count=correct_count,
        total_questions=len(payload.answers),
        badge=badge,
        unlocked_next_level_id=unlocked_next_id,
        unlocked_achievements=newly_unlocked,
        item_feedbacks=feedbacks,
    )


@router.get("/achievements", response_model=List[AchievementOut])
def get_game_achievements(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    _sync_achievements(db, current_user.id)
    achs = db.query(Achievement).order_by(Achievement.id.asc()).all()
    ua_map = {
        ua.achievement_id: ua
        for ua in db.query(UserAchievement).filter(UserAchievement.user_id == current_user.id).all()
    }
    return [
        AchievementOut(
            id=a.id,
            code=a.code,
            name=a.name,
            description=a.description,
            icon=a.icon,
            points=a.points,
            unlocked=bool(ua_map[a.id].unlocked) if a.id in ua_map else False,
            progress=ua_map[a.id].progress if a.id in ua_map else 0,
            unlocked_at=ua_map[a.id].unlocked_at if a.id in ua_map else None,
        )
        for a in achs
    ]


@router.get("/leaderboard", response_model=List[LeaderboardEntryOut])
def get_game_leaderboard(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    users = db.query(UserModel).filter(UserModel.is_active == True).all()  # noqa: E712
    board = []
    for u in users:
        progs = db.query(UserGameProgress).filter(UserGameProgress.user_id == u.id).all()
        completed = sum(1 for p in progs if p.status == "completed" or p.progress >= 100)
        game_pts = int(sum((p.best_score or 0) * 5 for p in progs))
        ach_pts = sum(
            ua.achievement.points
            for ua in db.query(UserAchievement).filter(UserAchievement.user_id == u.id, UserAchievement.unlocked == True).all()  # noqa: E712
            if ua.achievement
        )
        sess_pts = db.query(InterviewSession).filter(InterviewSession.candidate_id == u.id, InterviewSession.status == "completed").count() * 120
        total_pts = game_pts + ach_pts + sess_pts
        board.append({
            "name": u.name or u.username,
            "score": total_pts,
            "avatar": "🧑‍💻" if u.id == current_user.id else "👨‍💻",
            "completed_levels": completed,
            "is_current_user": u.id == current_user.id,
        })

    # Add baseline rival entries if fewer than 5 users in local DB
    baselines = [
        {"name": "张三", "score": 1650, "avatar": "👨‍💻", "completed_levels": 4, "is_current_user": False},
        {"name": "李四", "score": 1420, "avatar": "👩‍💻", "completed_levels": 3, "is_current_user": False},
        {"name": "王五", "score": 1180, "avatar": "👨‍💻", "completed_levels": 2, "is_current_user": False},
    ]
    if len(board) < 5:
        existing_names = {b["name"] for b in board}
        for b in baselines:
            if b["name"] not in existing_names:
                board.append(b)

    board.sort(key=lambda x: x["score"], reverse=True)
    return [
        LeaderboardEntryOut(rank=idx, **entry)
        for idx, entry in enumerate(board[:10], start=1)
    ]
