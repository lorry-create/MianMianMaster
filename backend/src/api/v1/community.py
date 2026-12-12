from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from src.api.deps import get_db, get_current_active_user
from src.core.audit import log_audit
from src.models.extended import (
    CommunityPost,
    PostComment,
    PostInteraction,
    CommunityTopic,
    UserFollow,
    WisdomCourse,
    UserCourseProgress,
)
from src.models.user import User as UserModel
from src.schemas.extended import (
    CommunityPostCreate,
    CommunityPostOut,
    PostCommentCreate,
    PostCommentOut,
    CommunityTopicOut,
    FollowRequest,
    WisdomCourseOut,
    CourseProgressUpdate,
)

router = APIRouter()


@router.get("/posts", response_model=List[CommunityPostOut])
def list_posts(
    post_type: Optional[str] = Query(default=None),
    topic_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(CommunityPost)
    if post_type and post_type != "all":
        query = query.filter(CommunityPost.post_type == post_type)
    if topic_id is not None:
        query = query.filter(CommunityPost.topic_id == topic_id)
    posts = query.order_by(CommunityPost.created_at.desc()).all()

    interactions = (
        db.query(PostInteraction)
        .filter(PostInteraction.user_id == current_user.id)
        .all()
    )
    liked_ids = {i.post_id for i in interactions if i.interaction_type == "like"}
    bookmarked_ids = {i.post_id for i in interactions if i.interaction_type == "bookmark"}

    results = []
    for p in posts:
        results.append(
            CommunityPostOut(
                id=p.id,
                author_name=p.author_name,
                author_avatar=p.author_avatar,
                post_type=p.post_type,
                topic_id=p.topic_id,
                content=p.content,
                is_anonymous=p.is_anonymous,
                report_session_id=p.report_session_id,
                likes=p.likes,
                comments_count=len(p.comments),
                liked=p.id in liked_ids,
                bookmarked=p.id in bookmarked_ids,
                created_at=p.created_at,
                comments=[PostCommentOut.model_validate(c) for c in p.comments],
            )
        )
    return results


@router.post("/posts", response_model=CommunityPostOut)
def create_post(
    payload: CommunityPostCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    author_name = "匿名同学" if payload.is_anonymous else (current_user.name or current_user.username)
    post = CommunityPost(
        user_id=current_user.id,
        author_name=author_name,
        author_avatar="🎭" if payload.is_anonymous else "🧑‍💻",
        post_type=payload.post_type,
        topic_id=payload.topic_id,
        content=payload.content.strip(),
        is_anonymous=payload.is_anonymous,
        report_session_id=payload.report_session_id,
        likes=0,
        comments_count=0,
    )
    db.add(post)
    if payload.topic_id:
        topic = db.query(CommunityTopic).filter(CommunityTopic.id == payload.topic_id).first()
        if topic:
            topic.post_count = (topic.post_count or 0) + 1
    db.commit()
    db.refresh(post)
    log_audit(db, action="create_post", resource=f"community_post:{post.id}", user_id=current_user.id, request=request)
    return CommunityPostOut(
        id=post.id,
        author_name=post.author_name,
        author_avatar=post.author_avatar,
        post_type=post.post_type,
        topic_id=post.topic_id,
        content=post.content,
        is_anonymous=post.is_anonymous,
        report_session_id=post.report_session_id,
        likes=0,
        comments_count=0,
        liked=False,
        bookmarked=False,
        created_at=post.created_at,
        comments=[],
    )


@router.post("/posts/{post_id}/like")
def toggle_like_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    existing = (
        db.query(PostInteraction)
        .filter(
            PostInteraction.user_id == current_user.id,
            PostInteraction.post_id == post_id,
            PostInteraction.interaction_type == "like",
        )
        .first()
    )
    if existing:
        db.delete(existing)
        post.likes = max(0, (post.likes or 0) - 1)
        liked = False
    else:
        db.add(PostInteraction(user_id=current_user.id, post_id=post_id, interaction_type="like"))
        post.likes = (post.likes or 0) + 1
        liked = True
    db.commit()
    return {"post_id": post_id, "liked": liked, "likes": post.likes}


@router.post("/posts/{post_id}/bookmark")
def toggle_bookmark_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    existing = (
        db.query(PostInteraction)
        .filter(
            PostInteraction.user_id == current_user.id,
            PostInteraction.post_id == post_id,
            PostInteraction.interaction_type == "bookmark",
        )
        .first()
    )
    if existing:
        db.delete(existing)
        bookmarked = False
    else:
        db.add(PostInteraction(user_id=current_user.id, post_id=post_id, interaction_type="bookmark"))
        bookmarked = True
    db.commit()
    return {"post_id": post_id, "bookmarked": bookmarked}


@router.get("/posts/{post_id}/comments", response_model=List[PostCommentOut])
def list_post_comments(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    return (
        db.query(PostComment)
        .filter(PostComment.post_id == post_id)
        .order_by(PostComment.created_at.asc())
        .all()
    )


@router.post("/posts/{post_id}/comments", response_model=PostCommentOut)
def create_post_comment(
    post_id: int,
    payload: PostCommentCreate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    post = db.query(CommunityPost).filter(CommunityPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    comment = PostComment(
        post_id=post_id,
        user_id=current_user.id,
        author_name=current_user.name or current_user.username,
        content=payload.content.strip(),
    )
    db.add(comment)
    post.comments_count = (post.comments_count or 0) + 1
    db.commit()
    db.refresh(comment)
    return comment


@router.get("/topics", response_model=List[CommunityTopicOut])
def list_topics(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    return db.query(CommunityTopic).order_by(CommunityTopic.post_count.desc()).all()


@router.get("/following", response_model=List[str])
def list_following(
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    rows = db.query(UserFollow).filter(UserFollow.follower_id == current_user.id).all()
    return [r.target_name for r in rows]


@router.post("/follow")
def toggle_follow(
    payload: FollowRequest,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    existing = (
        db.query(UserFollow)
        .filter(UserFollow.follower_id == current_user.id, UserFollow.target_name == payload.target_name)
        .first()
    )
    if existing:
        db.delete(existing)
        followed = False
    else:
        db.add(UserFollow(follower_id=current_user.id, target_name=payload.target_name))
        followed = True
    db.commit()
    return {"target_name": payload.target_name, "followed": followed}


@router.get("/courses", response_model=List[WisdomCourseOut])
def list_courses(
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    query = db.query(WisdomCourse)
    if category and category != "全部课程":
        query = query.filter(WisdomCourse.category == category)
    courses = query.all()
    prog_map = {
        p.course_id: p
        for p in db.query(UserCourseProgress).filter(UserCourseProgress.user_id == current_user.id).all()
    }
    return [
        WisdomCourseOut(
            id=c.id,
            title=c.title,
            category=c.category,
            level=c.level,
            duration=c.duration,
            rating=c.rating,
            students=c.students,
            description=c.description,
            modules=c.modules or [],
            completed_modules=prog_map[c.id].completed_modules if c.id in prog_map else [],
            progress=prog_map[c.id].progress if c.id in prog_map else 0,
        )
        for c in courses
    ]


@router.put("/courses/{course_id}/progress", response_model=WisdomCourseOut)
def update_course_progress(
    course_id: int,
    payload: CourseProgressUpdate,
    db: Session = Depends(get_db),
    current_user: UserModel = Depends(get_current_active_user),
):
    course = db.query(WisdomCourse).filter(WisdomCourse.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="课程不存在")

    total_mods = max(1, len(course.modules or []))
    unique_mods = sorted({m for m in payload.completed_modules if 0 <= m < total_mods})
    pct = round((len(unique_mods) / total_mods) * 100)

    prog = (
        db.query(UserCourseProgress)
        .filter(UserCourseProgress.user_id == current_user.id, UserCourseProgress.course_id == course_id)
        .first()
    )
    if prog:
        prog.completed_modules = unique_mods
        prog.progress = pct
    else:
        prog = UserCourseProgress(
            user_id=current_user.id,
            course_id=course_id,
            completed_modules=unique_mods,
            progress=pct,
        )
        db.add(prog)
    db.commit()

    return WisdomCourseOut(
        id=course.id,
        title=course.title,
        category=course.category,
        level=course.level,
        duration=course.duration,
        rating=course.rating,
        students=course.students,
        description=course.description,
        modules=course.modules or [],
        completed_modules=unique_mods,
        progress=pct,
    )
