from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Float, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from src.db.database import Base


# ================= P2: 游戏化面试 =================

class GameLevel(Base):
    """游戏化面试关卡配置"""
    __tablename__ = "game_levels"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, default="")
    difficulty = Column(String, default="easy")  # easy, medium, hard, expert, master
    difficulty_label = Column(String, default="简单")
    interviewer_role = Column(String, default="AI 面试官")
    company_type = Column(String, default="互联网公司")
    interview_type = Column(String, default="校招")
    question_count = Column(Integer, default=5)
    time_limit_minutes = Column(Integer, default=30)
    reward = Column(String, default="面试认证")
    skills = Column(JSON, default=list)
    objectives = Column(JSON, default=list)
    unlock_after_level_id = Column(Integer, nullable=True)
    icon = Column(String, default="🎓")
    background = Column(String, default="bg-blue-50")
    sort_order = Column(Integer, default=1)


class UserGameProgress(Base):
    """用户关卡挑战进度"""
    __tablename__ = "user_game_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    level_id = Column(Integer, ForeignKey("game_levels.id"), nullable=False, index=True)
    status = Column(String, default="unlocked")  # locked, unlocked, completed
    progress = Column(Integer, default=0)  # 0-100
    attempts = Column(Integer, default=0)
    best_score = Column(Float, default=0.0)
    total_time_seconds = Column(Integer, default=0)
    questions_answered = Column(Integer, default=0)
    questions_correct = Column(Integer, default=0)
    badge = Column(String, nullable=True)  # bronze, silver, gold
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    level = relationship("GameLevel")


class Achievement(Base):
    """成就定义"""
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, default="")
    icon = Column(String, default="Sparkles")
    target_type = Column(String, default="level_complete")
    target_value = Column(Integer, default=1)
    points = Column(Integer, default=100)


class UserAchievement(Base):
    """用户成就解锁记录"""
    __tablename__ = "user_achievements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    achievement_id = Column(Integer, ForeignKey("achievements.id"), nullable=False, index=True)
    unlocked = Column(Boolean, default=False)
    progress = Column(Integer, default=0)
    unlocked_at = Column(DateTime(timezone=True), nullable=True)

    achievement = relationship("Achievement")


# ================= P2: 面试社区 =================

class CommunityTopic(Base):
    """社区热门话题"""
    __tablename__ = "community_topics"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, unique=True, nullable=False)
    description = Column(Text, default="")
    post_count = Column(Integer, default=0)
    participant_count = Column(Integer, default=0)


class CommunityPost(Base):
    """社区帖子 / 匿名复盘分享"""
    __tablename__ = "community_posts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    author_name = Column(String, default="匿名同学")
    author_avatar = Column(String, default="👨‍💻")
    post_type = Column(String, default="经验分享")
    topic_id = Column(Integer, ForeignKey("community_topics.id"), nullable=True)
    content = Column(Text, nullable=False)
    is_anonymous = Column(Boolean, default=False)
    report_session_id = Column(Integer, nullable=True)
    likes = Column(Integer, default=0)
    comments_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    comments = relationship("PostComment", back_populates="post", cascade="all, delete-orphan")


class PostComment(Base):
    """社区评论"""
    __tablename__ = "post_comments"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("community_posts.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    author_name = Column(String, default="匿名同学")
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    post = relationship("CommunityPost", back_populates="comments")


class PostInteraction(Base):
    """帖子点赞/收藏"""
    __tablename__ = "post_interactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    post_id = Column(Integer, ForeignKey("community_posts.id"), nullable=False, index=True)
    interaction_type = Column(String, nullable=False)  # like, bookmark
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class UserFollow(Base):
    """用户关注关系"""
    __tablename__ = "user_follows"

    id = Column(Integer, primary_key=True, index=True)
    follower_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    target_name = Column(String, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class WisdomCourse(Base):
    """社区智慧课程"""
    __tablename__ = "wisdom_courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    category = Column(String, default="面试技巧")
    level = Column(String, default="初级")
    duration = Column(String, default="6小时")
    rating = Column(Float, default=4.8)
    students = Column(Integer, default=1000)
    description = Column(Text, default="")
    modules = Column(JSON, default=list)


class UserCourseProgress(Base):
    """用户课程学习进度"""
    __tablename__ = "user_course_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    course_id = Column(Integer, ForeignKey("wisdom_courses.id"), nullable=False, index=True)
    completed_modules = Column(JSON, default=list)
    progress = Column(Integer, default=0)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


# ================= P2: 简历上传与 AI 诊断 =================

class Resume(Base):
    """用户简历与 AI 诊断结果"""
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    filename = Column(String, default="个人在线档案")
    file_path = Column(String, default="")
    file_size = Column(Integer, default=0)
    content_type = Column(String, default="text/plain")
    extracted_text = Column(Text, default="")
    summary = Column(Text, default="")
    overall_score = Column(Float, default=0.0)
    diagnosis_result = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ================= P2: 岗位库与投递 =================

class JobPosting(Base):
    """招聘岗位库"""
    __tablename__ = "job_postings"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    company = Column(String, nullable=False)
    salary = Column(String, default="20K-30K")
    location = Column(String, default="北京")
    experience = Column(String, default="3-5年")
    education = Column(String, default="本科及以上")
    job_type = Column(String, default="全职")
    logo = Column(String, default="/logos/bytedance.svg")
    tags = Column(JSON, default=list)
    description = Column(Text, default="")
    responsibilities = Column(JSON, default=list)
    requirements = Column(JSON, default=list)
    benefits = Column(JSON, default=list)
    company_info = Column(Text, default="")
    base_match_rate = Column(Integer, default=82)
    publish_date = Column(String, default="2026-11-01")
    deadline = Column(String, default="2026-12-31")


class UserJobAction(Base):
    """用户岗位收藏与投递记录"""
    __tablename__ = "user_job_actions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    job_id = Column(Integer, ForeignKey("job_postings.id"), nullable=False, index=True)
    action_type = Column(String, nullable=False)  # favorite, apply
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=True)
    note = Column(Text, default="")
    status = Column(String, default="submitted")  # active, submitted, reviewing
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    job = relationship("JobPosting")


# ================= P1 补齐: 题库收藏 / 刷题记录 / 知识库互动 =================

class UserBankFavorite(Base):
    """用户收藏题库分组"""
    __tablename__ = "user_bank_favorites"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    bank_id = Column(Integer, ForeignKey("question_banks.id"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PracticeAttempt(Base):
    """专项刷题提交记录"""
    __tablename__ = "practice_attempts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    bank_id = Column(Integer, ForeignKey("question_banks.id"), nullable=True)
    path_name = Column(String, default="")
    total_questions = Column(Integer, default=0)
    correct_count = Column(Integer, default=0)
    score = Column(Float, default=0.0)
    answers = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class KnowledgeResourceInteraction(Base):
    """知识库资源点赞/收藏"""
    __tablename__ = "knowledge_resource_interactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    resource_id = Column(Integer, ForeignKey("knowledge_resources.id"), nullable=False, index=True)
    interaction_type = Column(String, nullable=False)  # like, bookmark
    created_at = Column(DateTime(timezone=True), server_default=func.now())
