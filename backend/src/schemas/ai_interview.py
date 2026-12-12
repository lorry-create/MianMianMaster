"""Pydantic schemas for AI Interview Agent (text + voice + multi-round + 6D profiling)."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class LLMChannelConfig(BaseModel):
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = ""


class DualApiConfig(BaseModel):
    smart: Optional[LLMChannelConfig] = None
    fast: Optional[LLMChannelConfig] = None
    voice: Optional[LLMChannelConfig] = None


class ApiConfigValidateRequest(BaseModel):
    api_key: str
    base_url: str
    model: str


class ApiConfigStatusOut(BaseModel):
    has_smart: bool
    has_fast: bool
    has_voice: bool
    smart_model: Optional[str] = None
    fast_model: Optional[str] = None
    voice_model: Optional[str] = None


class InterviewMessageOut(BaseModel):
    id: int
    role: str
    content: str
    question_index: int = 0
    audio_url: Optional[str] = None
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class AISessionSummaryOut(BaseModel):
    id: int
    title: str
    session_type: str
    mode: str
    status: str
    pinned: bool = False
    job_title: str = ""
    company_info: Optional[str] = None
    interviewer_personality: str = "friendly"
    question_count: int = 0
    max_questions: int = 5
    round_index: int = 1
    round_type: str = "tech_initial"
    series_id: Optional[str] = None
    parent_session_id: Optional[int] = None
    score: Optional[float] = None
    has_profile: bool = False
    has_report: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class AISessionDetailOut(AISessionSummaryOut):
    resume_id: Optional[int] = None
    resume_filename: Optional[str] = None
    resume_content: Optional[str] = None
    job_description: Optional[str] = None
    interview_plan: List[Dict[str, Any]] = Field(default_factory=list)
    candidate_profile: Optional[Dict[str, Any]] = None
    messages: List[InterviewMessageOut] = Field(default_factory=list)


class AISessionUpdateRequest(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    pinned: Optional[bool] = None


class AIInterviewStartRequest(BaseModel):
    session_id: Optional[int] = None
    resume_id: Optional[int] = None
    resume_filename: Optional[str] = None
    resume_context: str = ""
    job_title: str = ""
    job_description: str = ""
    company_info: str = ""
    interviewer_personality: Literal["pressure", "friendly", "guidance"] = "friendly"
    max_questions: int = Field(default=5, ge=3, le=10)
    api_config: Optional[DualApiConfig] = None


class AIInterviewStartResponse(BaseModel):
    success: bool = True
    session_id: int
    title: str
    max_questions: int
    round_index: int = 1
    round_type: str = "tech_initial"
    first_question: str


class AIChatStreamRequest(BaseModel):
    session_id: int
    message: str
    api_config: Optional[DualApiConfig] = None


class AIRollbackRequest(BaseModel):
    session_id: int
    index: int = Field(ge=0)


class NextRoundRequest(BaseModel):
    max_questions: int = Field(default=5, ge=3, le=10)


class OverallProfileGenerateRequest(BaseModel):
    api_config: Optional[DualApiConfig] = None


# ================= Voice Interview =================

class AIVoiceStartRequest(BaseModel):
    session_id: Optional[int] = None
    resume_id: Optional[int] = None
    resume_filename: Optional[str] = None
    resume_context: str = ""
    job_title: str = ""
    job_description: str = ""
    company_info: str = ""
    interviewer_personality: Literal["pressure", "friendly", "guidance"] = "friendly"
    max_questions: int = Field(default=5, ge=3, le=10)
    api_config: Optional[DualApiConfig] = None


class AIVoiceStartResponse(BaseModel):
    success: bool = True
    session_id: int
    title: str
    system_prompt: str
    first_question: str
    greeting_text: Optional[str] = None
    history: List[Dict[str, Any]] = Field(default_factory=list)
    round_index: int = 1
    question_count: int = 0
    max_questions: int = 5


class AIVoiceChatRequest(BaseModel):
    session_id: int
    history: List[Dict[str, Any]] = Field(default_factory=list)
    audio: Optional[str] = None  # Base64 WAV
    message: Optional[str] = None
    audio_id: Optional[str] = None
    is_greeting: bool = False
    api_config: Optional[DualApiConfig] = None


class AIVoiceCloneRequest(BaseModel):
    source_session_id: int
    max_questions: Optional[int] = None


class AIVoiceSummaryRequest(BaseModel):
    session_id: int
    api_config: Optional[DualApiConfig] = None
