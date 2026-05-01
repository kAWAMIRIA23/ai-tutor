"""
MCP-style tool registry: strict Pydantic inputs/outputs, JSON-serializable.
Tools are independent of FastAPI; they receive dependencies via ToolContext.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, TypeVar

from pydantic import BaseModel, Field, field_validator

from llm.ollama_client import OllamaClient
from rag.retriever import retrieve
from rag.vector_store import FaissVectorStore
from utils.config import get_settings


# --- IO models ---


class SearchKnowledgeInput(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int | None = Field(default=None, ge=1, le=50)


class SourceItem(BaseModel):
    text: str
    file: str
    score: float


class SearchKnowledgeOutput(BaseModel):
    context: str
    sources: list[SourceItem]


class RetrieveContextInput(BaseModel):
    topic: str = Field(..., min_length=1)
    top_k: int | None = Field(default=None, ge=1, le=50)


class RetrieveContextOutput(BaseModel):
    context: str
    sources: list[SourceItem]


class QuizQuestion(BaseModel):
    question: str
    choices: list[str] = Field(default_factory=list, description="Optional multiple choice")
    answer: str | None = None


class GenerateQuizInput(BaseModel):
    topic: str = Field(..., min_length=1)
    difficulty: str = Field(default="intermediate")

    @field_validator("difficulty", mode="before")
    @classmethod
    def _low_diff(cls, v: Any) -> str:
        s = str(v or "intermediate").lower().strip()
        if s not in ("beginner", "intermediate", "advanced"):
            return "intermediate"
        return s


class GenerateQuizOutput(BaseModel):
    topic: str
    difficulty: str
    questions: list[QuizQuestion]


class SummarizeTextInput(BaseModel):
    text: str = Field(..., min_length=1)


class SummarizeTextOutput(BaseModel):
    summary: str
    bullet_points: list[str] = Field(default_factory=list)


class ExplainConceptInput(BaseModel):
    concept: str = Field(..., min_length=1)
    level: str = Field(default="beginner")

    @field_validator("level", mode="before")
    @classmethod
    def _low_lvl(cls, v: Any) -> str:
        s = str(v or "beginner").lower().strip()
        if s not in ("beginner", "intermediate", "advanced"):
            return "beginner"
        return s


class ExplainConceptOutput(BaseModel):
    concept: str
    level: str
    simple_explanation: str
    deeper_explanation: str
    example: str


@dataclass
class ToolContext:
    ollama: OllamaClient
    store: FaissVectorStore

    async def search_kb(self, inp: SearchKnowledgeInput) -> SearchKnowledgeOutput:
        settings = get_settings()
        data = await retrieve(
            self.ollama,
            self.store,
            inp.query,
            top_k=inp.top_k or settings.rag_top_k,
        )
        sources = [
            SourceItem(text=s["text"], file=s["file"], score=float(s["score"]))
            for s in data.get("sources", [])
        ]
        return SearchKnowledgeOutput(context=data.get("context", ""), sources=sources)

    async def retrieve_ctx(self, inp: RetrieveContextInput) -> RetrieveContextOutput:
        q = f"Teaching materials and explanations about: {inp.topic}"
        data = await retrieve(
            self.ollama,
            self.store,
            q,
            top_k=inp.top_k or get_settings().rag_top_k,
            metadata_filter={"topic": inp.topic} if len(inp.topic) > 2 else None,
        )
        if not data.get("sources"):
            data = await retrieve(
                self.ollama,
                self.store,
                inp.topic,
                top_k=inp.top_k or get_settings().rag_top_k,
            )
        sources = [
            SourceItem(text=s["text"], file=s["file"], score=float(s["score"]))
            for s in data.get("sources", [])
        ]
        return RetrieveContextOutput(context=data.get("context", ""), sources=sources)

    async def generate_quiz(self, inp: GenerateQuizInput) -> GenerateQuizOutput:
        sys = "You answer only with valid JSON, no markdown."
        prompt = (
            f"Create a short quiz on topic {inp.topic!r} at {inp.difficulty} level. "
            "Return JSON: {\"questions\": ["
            "{\"question\": str, \"choices\": [str, ...] (3-4 items), \"answer\": str}"
            "] } with 3-5 questions."
        )
        raw = await self.ollama.chat([{"role": "user", "content": prompt}], system=sys)
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            obj = {"questions": []}
        qs: list[QuizQuestion] = []
        for item in obj.get("questions") or []:
            try:
                qs.append(QuizQuestion.model_validate(item))
            except Exception:
                continue
        if not qs:
            qs.append(
                QuizQuestion(
                    question=f"Name one key idea about {inp.topic}.",
                    choices=[],
                    answer=None,
                )
            )
        return GenerateQuizOutput(topic=inp.topic, difficulty=inp.difficulty, questions=qs)

    async def summarize_text(self, inp: SummarizeTextInput) -> SummarizeTextOutput:
        sys = "You answer only with valid JSON."
        prompt = (
            "Summarize the following text. Return JSON "
            "{\"summary\": str, \"bullet_points\": [str, str, ...]} with 3-7 bullets.\n\n"
            f"TEXT:\n{inp.text[:12000]}"
        )
        raw = await self.ollama.chat([{"role": "user", "content": prompt}], system=sys)
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            obj = {"summary": raw[:2000], "bullet_points": []}
        return SummarizeTextOutput(
            summary=str(obj.get("summary", "")),
            bullet_points=list(obj.get("bullet_points") or []),
        )

    async def explain_concept(self, inp: ExplainConceptInput) -> ExplainConceptOutput:
        sys = "You answer only with valid JSON."
        prompt = (
            f"Explain the concept {inp.concept!r} for a {inp.level} learner. "
            "Return JSON with keys: simple_explanation, deeper_explanation, example (strings)."
        )
        raw = await self.ollama.chat([{"role": "user", "content": prompt}], system=sys)
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            obj = {
                "simple_explanation": raw[:1500],
                "deeper_explanation": "",
                "example": "",
            }
        return ExplainConceptOutput(
            concept=inp.concept,
            level=inp.level,
            simple_explanation=str(obj.get("simple_explanation", "")),
            deeper_explanation=str(obj.get("deeper_explanation", "")),
            example=str(obj.get("example", "")),
        )


I = TypeVar("I", bound=BaseModel)
O = TypeVar("O", bound=BaseModel)


class ToolRegistry:
    def __init__(self, ctx: ToolContext) -> None:
        self._ctx = ctx
        self._handlers: dict[str, tuple[type[BaseModel], type[BaseModel], Callable[..., Awaitable[Any]]]] = {
            "search_knowledge_base": (
                SearchKnowledgeInput,
                SearchKnowledgeOutput,
                self._wrap(SearchKnowledgeInput, self._ctx.search_kb),
            ),
            "retrieve_context": (
                RetrieveContextInput,
                RetrieveContextOutput,
                self._wrap(RetrieveContextInput, self._ctx.retrieve_ctx),
            ),
            "generate_quiz": (
                GenerateQuizInput,
                GenerateQuizOutput,
                self._wrap(GenerateQuizInput, self._ctx.generate_quiz),
            ),
            "summarize_text": (
                SummarizeTextInput,
                SummarizeTextOutput,
                self._wrap(SummarizeTextInput, self._ctx.summarize_text),
            ),
            "explain_concept": (
                ExplainConceptInput,
                ExplainConceptOutput,
                self._wrap(ExplainConceptInput, self._ctx.explain_concept),
            ),
        }

    @staticmethod
    def _wrap(
        model: type[I],
        fn: Callable[[I], Awaitable[O]],
    ) -> Callable[[dict[str, Any]], Awaitable[O]]:
        async def inner(data: dict[str, Any]) -> O:
            inp = model.model_validate(data)
            return await fn(inp)

        return inner

    def list_tools(self) -> list[dict[str, Any]]:
        tools = []
        for name, (inp, out, _) in self._handlers.items():
            tools.append(
                {
                    "name": name,
                    "input_schema": inp.model_json_schema(),
                    "output_schema": out.model_json_schema(),
                }
            )
        return tools

    async def call(self, name: str, raw_json: str | dict[str, Any]) -> BaseModel:
        if name not in self._handlers:
            raise KeyError(f"Unknown tool: {name}")
        inp_model, out_model, handler = self._handlers[name]
        payload = json.loads(raw_json) if isinstance(raw_json, str) else raw_json
        result = await handler(payload)
        if not isinstance(result, out_model):
            result = out_model.model_validate(result)
        return result
