from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Float, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from src.db.database import Base


class KnowledgeGraph(Base):
    """知识图谱节点"""
    __tablename__ = "knowledge_graphs"

    id = Column(Integer, primary_key=True, index=True)
    concept_name = Column(String, index=True, nullable=False)
    description = Column(Text)
    parent_id = Column(Integer, ForeignKey("knowledge_graphs.id"), nullable=True)
    tags = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    children = relationship("KnowledgeGraph", backref="parent", remote_side=[id])


class InterviewConfig(Base):
    """面试配置（包含音视频参数与业务默认配置）"""
    __tablename__ = "interview_configs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    mode = Column(String, default="technical")  # technical, behavioral, pressure
    difficulty = Column(String, default="medium")  # easy, medium, hard
    language = Column(String, default="zh")  # zh, en, jp, de
    job_title = Column(String, default="frontend")
    video_resolution = Column(String, default="1080p")
    audio_codec = Column(String, default="opus")
    enable_recording = Column(Boolean, default=True)
    max_duration_minutes = Column(Integer, default=60)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class AIStrategy(Base):
    """AI策略优化参数"""
    __tablename__ = "ai_strategies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    model_name = Column(String, nullable=False)
    temperature = Column(Float, default=0.7)
    max_tokens = Column(Integer, default=1024)
    system_prompt = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class AgentState(Base):
    """AI Agent状态管理"""
    __tablename__ = "agent_states"

    id = Column(Integer, primary_key=True, index=True)
    agent_id = Column(String, unique=True, index=True, nullable=False)
    agent_type = Column(String, nullable=False)  # e.g., 'interviewer', 'evaluator'
    status = Column(String, default="idle")  # idle, running, error, offline
    current_session_id = Column(String, nullable=True)
    last_heartbeat = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    metadata_info = Column(JSON, default=dict)


class QuestionBank(Base):
    """题库分组"""
    __tablename__ = "question_banks"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    job_category = Column(String, index=True, nullable=False)  # frontend, backend, product, ai, uiux, marketing, general
    description = Column(Text, default="")
    difficulty = Column(String, default="medium")
    icon = Column(String, default="Briefcase")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    questions = relationship("Question", back_populates="bank")


class Question(Base):
    """面试题库"""
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("question_banks.id"), nullable=True)
    content = Column(Text, nullable=False)
    job_category = Column(String, index=True, nullable=False, default="frontend")
    sub_category = Column(String, index=True, default="")
    question_type = Column(String, index=True, nullable=False, default="technical")  # technical, behavioral, pressure
    difficulty = Column(String, index=True, nullable=False, default="medium")  # easy, medium, hard
    options = Column(JSON, nullable=True)
    standard_answer = Column(Text, default="")
    explanation = Column(Text, default="")
    tags = Column(JSON, default=list)
    likes = Column(Integer, default=0)
    views = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    bank = relationship("QuestionBank", back_populates="questions")


class InterviewSession(Base):
    """面试会话（同时支持经典题库模式与 AI 智能体多轮/语音模式）"""
    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    config_id = Column(Integer, ForeignKey("interview_configs.id"), nullable=True)
    strategy_id = Column(Integer, ForeignKey("ai_strategies.id"), nullable=True)
    session_type = Column(String, default="classic", index=True)  # classic, ai_text, ai_voice
    title = Column(String, default="")
    mode = Column(String, default="technical")  # technical, behavioral, pressure, mock, voice
    difficulty = Column(String, default="medium")  # easy, medium, hard
    language = Column(String, default="zh")  # zh, en, jp, de
    job_title = Column(String, default="frontend")
    company = Column(String, default="面面俱到 AI 模拟面试")
    question_ids = Column(JSON, default=list)
    status = Column(String, default="in_progress")  # scheduled, in_progress, active, completed, failed, archived
    score = Column(Float, nullable=True)
    feedback = Column(Text, nullable=True)
    total_duration_seconds = Column(Integer, default=0)
    start_time = Column(DateTime(timezone=True), nullable=True)
    end_time = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # AI Interview Agent fields
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=True)
    resume_filename = Column(String, nullable=True)
    resume_content = Column(Text, nullable=True)
    job_description = Column(Text, nullable=True)
    company_info = Column(String, nullable=True)
    interviewer_personality = Column(String, default="friendly")  # friendly, pressure, guidance
    interview_plan = Column(JSON, nullable=True)
    question_count = Column(Integer, default=0)
    max_questions = Column(Integer, default=5)
    pinned = Column(Boolean, default=False)
    series_id = Column(String, index=True, nullable=True)
    round_index = Column(Integer, default=1)
    round_type = Column(String, default="tech_initial")  # tech_initial, tech_deep, hr_comprehensive
    parent_session_id = Column(Integer, ForeignKey("interview_sessions.id"), nullable=True)
    candidate_profile = Column(JSON, nullable=True)

    candidate = relationship("User", foreign_keys=[candidate_id])
    config = relationship("InterviewConfig")
    strategy = relationship("AIStrategy")
    answers = relationship("InterviewAnswer", back_populates="session", cascade="all, delete-orphan")
    messages = relationship(
        "InterviewMessage",
        back_populates="session",
        order_by="InterviewMessage.id",
        cascade="all, delete-orphan",
    )
    report = relationship("Report", back_populates="session", uselist=False, cascade="all, delete-orphan")


class InterviewMessage(Base):
    """AI 面试多轮对话消息记录"""
    __tablename__ = "interview_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String, nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False, default="")
    question_index = Column(Integer, default=0)
    audio_url = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("InterviewSession", back_populates="messages")


class UserAbilityProfile(Base):
    """用户跨场次综合能力画像（基于最近 5 次面试系列加权聚合）"""
    __tablename__ = "user_ability_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False, index=True)
    profile_data = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User")


class InterviewAnswer(Base):
    """面试逐题作答明细"""
    __tablename__ = "interview_answers"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=True)
    question_text = Column(Text, nullable=False)
    answer = Column(Text, default="")
    score = Column(Float, default=0.0)
    feedback = Column(Text, default="")
    keywords_matched = Column(JSON, default=list)
    duration_seconds = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("InterviewSession", back_populates="answers")
    question = relationship("Question")


class Report(Base):
    """面试多维评估报告"""
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id"), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    job_title = Column(String, default="")
    mode = Column(String, default="technical")
    overall_score = Column(Float, default=0.0)
    technical_score = Column(Float, default=0.0)
    behavioral_score = Column(Float, default=0.0)
    communication_score = Column(Float, default=0.0)
    problem_solving_score = Column(Float, default=0.0)
    percentile = Column(Integer, default=50)
    ranking = Column(String, default="TOP 50%")
    summary = Column(Text, default="")
    strengths = Column(JSON, default=list)
    weaknesses = Column(JSON, default=list)
    suggestions = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("InterviewSession", back_populates="report")
    user = relationship("User")
    dimensions = relationship("ReportDimension", back_populates="report", cascade="all, delete-orphan")


class ReportDimension(Base):
    """报告各维度评分明细"""
    __tablename__ = "report_dimensions"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    score = Column(Float, default=0.0)
    comment = Column(Text, default="")

    report = relationship("Report", back_populates="dimensions")


# ================= P1: 知识库三级结构 =================

class KnowledgeCategory(Base):
    """知识库一级分类"""
    __tablename__ = "knowledge_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    icon = Column(String, default="BookOpen")
    color = Column(String, default="text-primary")
    description = Column(Text, default="")
    sort_order = Column(Integer, default=0)

    topics = relationship("KnowledgeTopic", back_populates="category", cascade="all, delete-orphan")
    resources = relationship("KnowledgeResource", back_populates="category", cascade="all, delete-orphan")


class KnowledgeTopic(Base):
    """知识库二级主题"""
    __tablename__ = "knowledge_topics"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("knowledge_categories.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, default="")
    is_hot = Column(Boolean, default=False)
    resource_count = Column(Integer, default=0)
    sort_order = Column(Integer, default=0)

    category = relationship("KnowledgeCategory", back_populates="topics")
    resources = relationship("KnowledgeResource", back_populates="topic")


class KnowledgeResource(Base):
    """知识库三级学习资源"""
    __tablename__ = "knowledge_resources"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("knowledge_categories.id"), nullable=False, index=True)
    topic_id = Column(Integer, ForeignKey("knowledge_topics.id"), nullable=True, index=True)
    title = Column(String, nullable=False)
    resource_type = Column(String, default="文章")  # 视频课程, 文章, 实战项目, 电子书
    level = Column(String, default="中级")
    duration = Column(String, default="30分钟")
    instructor = Column(String, default="面面俱到教研组")
    rating = Column(Float, default=4.8)
    summary = Column(Text, default="")
    content = Column(Text, default="")
    cover_url = Column(String, default="")
    tags = Column(JSON, default=list)
    views = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    category = relationship("KnowledgeCategory", back_populates="resources")
    topic = relationship("KnowledgeTopic", back_populates="resources")


# ================= P1: 岗职测评 =================

class AssessmentQuestion(Base):
    """岗位匹配与职业测评题目"""
    __tablename__ = "assessment_questions"

    id = Column(Integer, primary_key=True, index=True)
    assessment_type = Column(String, index=True, nullable=False)  # jobSkill, psychological, technical, learningPlan
    category = Column(String, nullable=False)
    subcategory = Column(String, default="")
    question = Column(Text, nullable=False)
    question_type = Column(String, default="single")  # single, multiple, scale, text
    options = Column(JSON, default=list)
    weight = Column(Float, default=1.0)
    description = Column(Text, default="")
    sort_order = Column(Integer, default=0)


class AssessmentResult(Base):
    """测评结果持久化"""
    __tablename__ = "assessment_results"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    assessment_type = Column(String, index=True, nullable=False)
    answers = Column(JSON, default=list)
    score = Column(Float, default=0.0)
    percentage = Column(Integer, default=0)
    total_possible_score = Column(Float, default=0.0)
    personality_type = Column(String, default="")
    strengths = Column(JSON, default=list)
    weaknesses = Column(JSON, default=list)
    recommendations = Column(JSON, default=list)
    career_fit = Column(JSON, default=list)
    skill_gaps = Column(JSON, default=list)
    detailed_scores = Column(JSON, default=dict)
    learning_plan = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User")


# ================= P1: 错题本 / 收藏 =================

class UserQuestionRecord(Base):
    """用户错题本与收藏记录"""
    __tablename__ = "user_question_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False, index=True)
    record_type = Column(String, index=True, nullable=False)  # wrong, favorite
    status = Column(String, default="unreviewed")  # unreviewed, reviewed, active
    user_answer = Column(Text, default="")
    mistake_count = Column(Integer, default=1)
    last_practiced_at = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User")
    question = relationship("Question")


# ================= P1: 学习路径 =================

class LearningPath(Base):
    """能力提升学习路径"""
    __tablename__ = "learning_paths"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    job_category = Column(String, index=True, default="frontend")
    level = Column(String, default="中级")
    description = Column(Text, default="")
    estimated_hours = Column(Integer, default=20)
    tags = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    steps = relationship("PathStep", back_populates="path", order_by="PathStep.step_order", cascade="all, delete-orphan")


class PathStep(Base):
    """学习路径阶段步骤"""
    __tablename__ = "path_steps"

    id = Column(Integer, primary_key=True, index=True)
    path_id = Column(Integer, ForeignKey("learning_paths.id"), nullable=False, index=True)
    step_order = Column(Integer, default=1)
    title = Column(String, nullable=False)
    description = Column(Text, default="")
    resource_type = Column(String, default="实战课程")
    duration = Column(String, default="3小时")
    question_ids = Column(JSON, default=list)

    path = relationship("LearningPath", back_populates="steps")


class UserPathProgress(Base):
    """用户学习路径进度"""
    __tablename__ = "user_path_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    path_id = Column(Integer, ForeignKey("learning_paths.id"), nullable=False, index=True)
    step_id = Column(Integer, ForeignKey("path_steps.id"), nullable=False, index=True)
    completed = Column(Boolean, default=False)
    progress = Column(Integer, default=0)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
