from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime


# ================= Questions & Question Banks =================

class QuestionBankOut(BaseModel):
    id: int
    name: str
    job_category: str
    description: str = ""
    difficulty: str = "medium"
    icon: str = "Briefcase"
    question_count: int = 0
    model_config = ConfigDict(from_attributes=True)


class QuestionBase(BaseModel):
    content: str
    job_category: str = "frontend"
    sub_category: str = ""
    question_type: str = "technical"
    difficulty: str = "medium"
    bank_id: Optional[int] = None
    options: Optional[List[Dict[str, Any]]] = None
    standard_answer: str = ""
    explanation: str = ""
    tags: List[str] = Field(default_factory=list)


class QuestionCreate(QuestionBase):
    pass


class QuestionOut(QuestionBase):
    id: int
    likes: int = 0
    views: int = 0
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class PaginatedQuestions(BaseModel):
    items: List[QuestionOut]
    total: int
    page: int
    size: int
    pages: int


# ================= Interview Session Flow =================

class StartInterviewRequest(BaseModel):
    mode: str = "technical"
    difficulty: str = "medium"
    language: str = "zh"
    job_title: str = "frontend"
    company: str = "面面俱到 AI 模拟面试"
    count: int = Field(default=5, ge=1, le=20)
    config_id: Optional[int] = None
    strategy_id: Optional[int] = None


class InterviewAnswerSubmit(BaseModel):
    question_id: Optional[int] = None
    question_text: Optional[str] = None
    answer: str = ""
    duration_seconds: int = Field(default=0, ge=0)


class InterviewAnswerOut(BaseModel):
    id: int
    session_id: int
    question_id: Optional[int] = None
    question_text: str
    answer: str
    score: float
    feedback: str
    keywords_matched: List[str] = Field(default_factory=list)
    duration_seconds: int = 0
    fluency_score: Optional[int] = None
    logic_score: Optional[int] = None
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class InterviewSessionDetail(BaseModel):
    id: int
    candidate_id: int
    config_id: Optional[int] = None
    strategy_id: Optional[int] = None
    mode: str
    difficulty: str
    language: str
    job_title: str
    company: str
    status: str
    score: Optional[float] = None
    feedback: Optional[str] = None
    total_duration_seconds: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    created_at: Optional[datetime] = None
    questions: List[QuestionOut] = Field(default_factory=list)
    answers: List[InterviewAnswerOut] = Field(default_factory=list)
    has_report: bool = False
    model_config = ConfigDict(from_attributes=True)


class PaginatedSessions(BaseModel):
    items: List[InterviewSessionDetail]
    total: int
    page: int
    size: int


# ================= Reports =================

class ReportDimensionOut(BaseModel):
    id: Optional[int] = None
    name: str
    score: float
    comment: str = ""
    model_config = ConfigDict(from_attributes=True)


class ReportSummaryOut(BaseModel):
    id: int
    session_id: int
    user_id: int
    job_title: str
    mode: str
    overall_score: float
    technical_score: float
    behavioral_score: float
    communication_score: float
    problem_solving_score: float
    percentile: int
    ranking: str
    summary: str
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    dimensions: List[ReportDimensionOut] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class ReportDetailOut(ReportSummaryOut):
    candidate_name: str = ""
    interview_time: Optional[datetime] = None
    duration_seconds: int = 0
    answers: List[InterviewAnswerOut] = Field(default_factory=list)


class PaginatedReports(BaseModel):
    items: List[ReportSummaryOut]
    total: int
    page: int
    size: int


# ================= P1: User Question Records =================

class UserQuestionRecordCreate(BaseModel):
    question_id: int
    record_type: str = Field(pattern="^(wrong|favorite)$")
    user_answer: Optional[str] = ""
    status: Optional[str] = None


class UserQuestionRecordUpdate(BaseModel):
    status: Optional[str] = None
    user_answer: Optional[str] = None


class UserQuestionRecordOut(BaseModel):
    id: int
    user_id: int
    question_id: int
    record_type: str
    status: str
    user_answer: str = ""
    mistake_count: int = 1
    last_practiced_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    question: Optional[QuestionOut] = None
    model_config = ConfigDict(from_attributes=True)


# ================= P1: Knowledge Base =================

class KnowledgeTopicOut(BaseModel):
    id: int
    category_id: int
    name: str
    description: str = ""
    is_hot: bool = False
    resource_count: int = 0
    model_config = ConfigDict(from_attributes=True)


class KnowledgeResourceOut(BaseModel):
    id: int
    category_id: int
    topic_id: Optional[int] = None
    title: str
    resource_type: str
    level: str
    duration: str
    instructor: str
    rating: float
    summary: str
    content: str
    cover_url: str
    tags: List[str] = Field(default_factory=list)
    views: int = 0
    likes: int = 0
    model_config = ConfigDict(from_attributes=True)


class KnowledgeCategoryOut(BaseModel):
    id: int
    name: str
    icon: str
    color: str
    description: str
    resource_count: int = 0
    topics: List[KnowledgeTopicOut] = Field(default_factory=list)
    model_config = ConfigDict(from_attributes=True)


# ================= P1: Assessments =================

class AssessmentQuestionOut(BaseModel):
    id: int
    assessment_type: str
    category: str
    subcategory: str = ""
    question: str
    type: str = Field(validation_alias="question_type")
    options: List[Dict[str, Any]] = Field(default_factory=list)
    weight: float = 1.0
    description: str = ""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class AssessmentSubmitRequest(BaseModel):
    assessment_type: str = "jobSkill"
    answers: List[Any]


class AssessmentResultOut(BaseModel):
    id: int
    user_id: int
    assessment_type: str
    score: float
    percentage: int
    totalPossibleScore: float = Field(validation_alias="total_possible_score")
    personalityType: str = Field(default="", validation_alias="personality_type")
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    careerFit: List[str] = Field(default_factory=list, validation_alias="career_fit")
    skillGaps: List[str] = Field(default_factory=list, validation_alias="skill_gaps")
    detailedScores: Dict[str, int] = Field(default_factory=dict, validation_alias="detailed_scores")
    learningPlan: Dict[str, Any] = Field(default_factory=dict, validation_alias="learning_plan")
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# ================= P1: Learning Paths =================

class PathStepOut(BaseModel):
    id: int
    path_id: int
    step_order: int
    title: str
    description: str
    resource_type: str
    duration: str
    completed: bool = False
    progress: int = 0
    model_config = ConfigDict(from_attributes=True)


class LearningPathOut(BaseModel):
    id: int
    title: str
    job_category: str
    level: str
    description: str
    estimated_hours: int
    tags: List[str] = Field(default_factory=list)
    progress: int = 0
    steps: List[PathStepOut] = Field(default_factory=list)
    model_config = ConfigDict(from_attributes=True)


class PathStepProgressUpdate(BaseModel):
    completed: bool
    progress: Optional[int] = None
