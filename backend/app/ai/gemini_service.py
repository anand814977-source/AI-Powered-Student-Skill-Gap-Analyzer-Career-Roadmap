"""Real Google Gemini API service using the official google-genai SDK."""

import asyncio
import json
import logging
import re
from typing import Any, Dict, List, Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.ai.schemas import (
    CareerAIExplanation,
    GeneratedRoadmapPayload,
    LearningSuggestionsPayload,
    SkillGapAIExplanation,
    StudentPerformanceAnalysisPayload,
)
from app.core.config import Settings, get_settings
from app.utils.helpers import new_id, utc_now_iso

logger = logging.getLogger("skillgap.ai.gemini")
T = TypeVar("T", bound=BaseModel)


class GeminiNotConfiguredError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing or invalid."""


class GeminiExecutionError(RuntimeError):
    """Raised when Gemini API fails after retries or returns invalid structured output."""


def _extract_json_block(raw_text: str) -> str:
    text = (raw_text or "").strip()
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()
    return text


class GeminiService:
    """Wrapper around official google-genai SDK with retries, timeouts, Pydantic validation, and logging."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self._client: Optional[genai.Client] = None

    def is_configured(self) -> bool:
        return self.settings.is_gemini_configured

    def _get_client(self) -> genai.Client:
        if not self.is_configured():
            raise GeminiNotConfiguredError(
                "Google Gemini API is NOT CONFIGURED. Set GEMINI_API_KEY in .env to enable AI generation."
            )
        if self._client is None:
            self._client = genai.Client(api_key=self.settings.GEMINI_API_KEY)
        return self._client

    async def _log_usage(
        self,
        db: Any,
        user_id: Optional[str],
        feature: str,
        model: str,
        status: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        total_tokens: int = 0,
        error_message: Optional[str] = None,
    ) -> None:
        if db is None:
            return
        try:
            await db["ai_usage_logs"].insert_one(
                {
                    "id": new_id(),
                    "user_id": user_id,
                    "feature": feature,
                    "provider": "google-gemini",
                    "model": model,
                    "status": status,
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": total_tokens,
                    "error_message": error_message,
                    "created_at": utc_now_iso(),
                }
            )
        except Exception as exc:
            logger.warning("Failed to persist AI usage log: %s", exc)

    async def generate_structured(
        self,
        *,
        feature: str,
        prompt: str,
        response_schema: Type[T],
        system_instruction: str,
        db: Any = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Call Gemini with timeout, exponential backoff retry, and strict Pydantic validation."""
        client = self._get_client()
        model_name = self.settings.GEMINI_MODEL
        last_error: Optional[Exception] = None

        for attempt in range(1, self.settings.GEMINI_MAX_RETRIES + 1):
            try:
                config = types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.3,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                )

                def _call_sync() -> Any:
                    return client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=config,
                    )

                response = await asyncio.wait_for(
                    asyncio.to_thread(_call_sync),
                    timeout=self.settings.GEMINI_TIMEOUT_SECONDS,
                )
                raw_text = getattr(response, "text", None) or ""
                cleaned_json = _extract_json_block(raw_text)
                parsed_dict = json.loads(cleaned_json)
                validated = response_schema.model_validate(parsed_dict)

                usage = getattr(response, "usage_metadata", None)
                prompt_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
                completion_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
                total_tokens = int(getattr(usage, "total_token_count", 0) or (prompt_tokens + completion_tokens))

                await self._log_usage(
                    db=db,
                    user_id=user_id,
                    feature=feature,
                    model=model_name,
                    status="SUCCESS",
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                )
                return {
                    "data": validated.model_dump(),
                    "model": model_name,
                    "token_usage": {
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": total_tokens,
                    },
                }
            except (asyncio.TimeoutError, ValidationError, json.JSONDecodeError, Exception) as exc:
                last_error = exc
                err_str = str(exc)
                logger.warning(
                    "Gemini attempt %d/%d failed for feature=%s: %s",
                    attempt,
                    self.settings.GEMINI_MAX_RETRIES,
                    feature,
                    err_str,
                )
                is_rate_limit = "429" in err_str or "RESOURCE_EXHAUSTED" in err_str.upper()
                if attempt < self.settings.GEMINI_MAX_RETRIES:
                    backoff = (2**attempt) if is_rate_limit else (0.8 * attempt)
                    await asyncio.sleep(backoff)

        await self._log_usage(
            db=db,
            user_id=user_id,
            feature=feature,
            model=model_name,
            status="FAILED",
            error_message=str(last_error),
        )
        raise GeminiExecutionError(f"Gemini API execution failed: {last_error}")

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate a dense embedding vector using the configured Gemini embedding model."""
        client = self._get_client()
        model_name = self.settings.GEMINI_EMBEDDING_MODEL

        def _embed_sync() -> Any:
            return client.models.embed_content(
                model=model_name,
                contents=text,
            )

        response = await asyncio.wait_for(
            asyncio.to_thread(_embed_sync),
            timeout=self.settings.GEMINI_TIMEOUT_SECONDS,
        )
        embeddings = getattr(response, "embeddings", None)
        if not embeddings or not getattr(embeddings[0], "values", None):
            raise GeminiExecutionError("Gemini embedding API returned an empty vector.")
        return list(embeddings[0].values)

    async def explain_skill_gap(
        self,
        *,
        db: Any,
        user_id: str,
        career_title: str,
        calculated_report: Dict[str, Any],
        rag_context: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        sources_text = "\n".join(
            f"- [{doc.get('title', 'Knowledge Source')}] ({doc.get('source', 'knowledge_base')}): {doc.get('content', '')}"
            for doc in rag_context
        )
        prompt = (
            f"Analyze the following BACKEND-CALCULATED skill gap report for target career '{career_title}'.\n"
            "CRITICAL RULE: Do NOT alter, invent, or recalculate any numerical scores. Use the exact numbers provided.\n\n"
            f"Calculated Metrics:\n{json.dumps(calculated_report, indent=2)}\n\n"
            f"Retrieved Knowledge Base Context:\n{sources_text or 'No external context retrieved.'}\n\n"
            "Provide a clear executive summary, priority focus areas, concrete actionable recommendations, "
            "a practical study strategy, and cite referenced_sources from the retrieved context titles."
        )
        return await self.generate_structured(
            feature="skill_gap_explanation",
            prompt=prompt,
            response_schema=SkillGapAIExplanation,
            system_instruction="You are an expert technical career mentor. Never invent numerical scores.",
            db=db,
            user_id=user_id,
        )

    async def explain_career_recommendation(
        self,
        *,
        db: Any,
        user_id: str,
        student_profile: Dict[str, Any],
        career_match: Dict[str, Any],
        rag_context: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        sources_text = "\n".join(
            f"- [{doc.get('title', 'Source')}]: {doc.get('content', '')}" for doc in rag_context
        )
        prompt = (
            "Explain why the recommended career fits (or what gaps must be bridged) based strictly on these "
            "backend-computed compatibility metrics and student profile.\n"
            f"Student Profile Summary: {json.dumps(student_profile, indent=2)}\n"
            f"Career Match Metrics: {json.dumps(career_match, indent=2)}\n"
            f"Knowledge Base Context:\n{sources_text or 'None'}\n"
        )
        return await self.generate_structured(
            feature="career_explanation",
            prompt=prompt,
            response_schema=CareerAIExplanation,
            system_instruction="You are a career advisor grounded strictly in verified assessment metrics and RAG context.",
            db=db,
            user_id=user_id,
        )

    async def generate_personalized_roadmap(
        self,
        *,
        db: Any,
        user_id: str,
        career_title: str,
        skill_gap_summary: Dict[str, Any],
        weekly_hours: int,
        target_weeks: int,
        rag_context: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        sources_text = "\n".join(
            f"- [{doc.get('title', 'Source')}]: {doc.get('content', '')}" for doc in rag_context
        )
        prompt = (
            f"Generate a personalized {target_weeks}-week learning roadmap ({weekly_hours} hours/week) for career '{career_title}'.\n"
            "Include exactly 3 level sections: 'beginner', 'intermediate', and 'advanced'.\n"
            "- Beginner: programming fundamentals, basic concepts, required tools, basic practice exercises.\n"
            "- Intermediate: advanced concepts, frameworks, practical assignments, mini projects.\n"
            "- Advanced: industry-level skills, advanced projects, portfolio development, interview preparation.\n"
            "Create specific weekly tasks mapped to weeks 1..{target_weeks}, monthly milestones, and project suggestions.\n\n"
            f"Verified Skill Gap Summary:\n{json.dumps(skill_gap_summary, indent=2)}\n\n"
            f"Retrieved Career & Resource Knowledge:\n{sources_text or 'None'}\n"
        )
        return await self.generate_structured(
            feature="roadmap_generation",
            prompt=prompt,
            response_schema=GeneratedRoadmapPayload,
            system_instruction="You are a curriculum architect building structured, practical engineering roadmaps.",
            db=db,
            user_id=user_id,
        )

    async def generate_learning_suggestions(
        self,
        *,
        db: Any,
        user_id: str,
        weak_skills: List[str],
        missing_skills: List[str],
        career_title: str,
    ) -> Dict[str, Any]:
        prompt = (
            f"Provide targeted learning suggestions for a student aiming for '{career_title}'.\n"
            f"Weak skills: {weak_skills}\nMissing skills: {missing_skills}\n"
        )
        return await self.generate_structured(
            feature="learning_suggestions",
            prompt=prompt,
            response_schema=LearningSuggestionsPayload,
            system_instruction="Provide concise, practical engineering study advice.",
            db=db,
            user_id=user_id,
        )

    async def analyze_student_performance(
        self,
        *,
        db: Any,
        user_id: str,
        assessment_history: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        prompt = (
            "Summarize the student's actual assessment performance history below without inventing numbers.\n"
            f"Assessments: {json.dumps(assessment_history, indent=2)}\n"
        )
        return await self.generate_structured(
            feature="student_performance_analysis",
            prompt=prompt,
            response_schema=StudentPerformanceAnalysisPayload,
            system_instruction="You are an academic performance analyst.",
            db=db,
            user_id=user_id,
        )


gemini_service = GeminiService()
