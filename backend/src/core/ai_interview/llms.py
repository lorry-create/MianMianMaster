"""Dual-channel & Voice LLM factory supporting both frontend overrides and server .env defaults."""

import logging
from typing import Any, Dict, Optional
from src.core.config import settings

logger = logging.getLogger(__name__)


def _normalize_channel(cfg: Optional[Dict[str, Any]]) -> Optional[Dict[str, str]]:
    if not cfg or not isinstance(cfg, dict):
        return None
    api_key = (cfg.get("api_key") or "").strip()
    base_url = (cfg.get("base_url") or "").strip()
    model = (cfg.get("model") or "").strip()
    if not api_key or not model:
        return None
    return {
        "api_key": api_key,
        "base_url": base_url or "https://api.openai.com/v1",
        "model": model,
    }


def resolve_channel_config(api_config: Optional[Dict[str, Any]], channel: str = "smart") -> Dict[str, str]:
    """Resolve channel config: frontend api_config first, then server .env defaults."""
    user_ch = _normalize_channel((api_config or {}).get(channel))
    if user_ch:
        return user_ch

    # If fast not supplied by user, allow falling back to user's smart channel
    if channel == "fast":
        user_smart = _normalize_channel((api_config or {}).get("smart"))
        if user_smart:
            return user_smart

    # Server .env fallback
    if channel == "smart" and settings.SMART_LLM_API_KEY:
        return {
            "api_key": settings.SMART_LLM_API_KEY,
            "base_url": settings.SMART_LLM_BASE_URL,
            "model": settings.SMART_LLM_MODEL,
        }
    if channel == "fast":
        if settings.FAST_LLM_API_KEY:
            return {
                "api_key": settings.FAST_LLM_API_KEY,
                "base_url": settings.FAST_LLM_BASE_URL,
                "model": settings.FAST_LLM_MODEL,
            }
        if settings.SMART_LLM_API_KEY:
            return {
                "api_key": settings.SMART_LLM_API_KEY,
                "base_url": settings.SMART_LLM_BASE_URL,
                "model": settings.SMART_LLM_MODEL,
            }
    if channel == "voice":
        if settings.VOICE_LLM_API_KEY:
            return {
                "api_key": settings.VOICE_LLM_API_KEY,
                "base_url": settings.VOICE_LLM_BASE_URL,
                "model": settings.VOICE_LLM_MODEL,
            }

    raise ValueError(
        f"未检测到 {channel.upper()} 通道的大模型 API 配置。请在「AI 模型设置」中填写 API Key，或在后端 .env 中配置默认密钥。"
    )


def get_server_llm_status() -> Dict[str, Any]:
    """Return whether server-side default models are configured (never leaks API keys)."""
    has_smart = bool(settings.SMART_LLM_API_KEY)
    has_fast = bool(settings.FAST_LLM_API_KEY or settings.SMART_LLM_API_KEY)
    has_voice = bool(settings.VOICE_LLM_API_KEY)
    return {
        "has_smart": has_smart,
        "has_fast": has_fast,
        "has_voice": has_voice,
        "smart_model": settings.SMART_LLM_MODEL if has_smart else None,
        "fast_model": (settings.FAST_LLM_MODEL if settings.FAST_LLM_API_KEY else settings.SMART_LLM_MODEL) if has_fast else None,
        "voice_model": settings.VOICE_LLM_MODEL if has_voice else None,
    }


def get_llm_for_request(
    api_config: Optional[Dict[str, Any]] = None,
    channel: str = "smart",
    temperature: float = 0.7,
    max_tokens: int = 4096,
):
    """Create a ChatOpenAI instance for the requested channel."""
    from langchain_openai import ChatOpenAI

    cfg = resolve_channel_config(api_config, channel=channel)
    logger.info("[LLM] channel=%s model=%s", channel, cfg["model"])
    return ChatOpenAI(
        temperature=temperature,
        max_tokens=max_tokens,
        model=cfg["model"],
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
    )


def get_async_omni_client(api_config: Optional[Dict[str, Any]] = None):
    """Return (AsyncOpenAI client, model_name) for streaming multimodal voice chat."""
    from openai import AsyncOpenAI

    cfg = resolve_channel_config(api_config, channel="voice")
    client = AsyncOpenAI(
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
    )
    return client, cfg["model"]
