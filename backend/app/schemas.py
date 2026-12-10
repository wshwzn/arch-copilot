"""Pydantic schemas for Architecture Analysis, Multi-Agent ATAM Decision, and Evaluation."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class LLMRuntimeConfig(BaseModel):
    """Optional per-request LLM overrides (allows configuring API key directly in UI)."""

    api_key: Optional[str] = Field(default=None, description="OpenAI-compatible API Key")
    base_url: Optional[str] = Field(default=None, description="OpenAI-compatible Base URL")
    model: Optional[str] = Field(default=None, description="Model name, e.g. deepseek-chat")
    use_demo: bool = Field(default=False, description="Force offline demo mode")


class KnowledgeItem(BaseModel):
    id: str
    title: str
    category: Literal["架构风格", "质量属性战术", "架构反模式", "决策方法论"]
    summary: str
    when_to_use: str
    tradeoffs: str
    tags: list[str]
    relevance_score: float = 0.0


# ---------------- 1. Architecture Analysis ----------------

class AnalysisRequest(BaseModel):
    project_name: str = Field(default="未命名系统", max_length=120)
    input_type: Literal["requirement", "architecture_doc", "code_structure"] = "architecture_doc"
    content: str = Field(..., min_length=10, description="需求描述、现有架构说明或项目目录结构")
    preset_case_id: Optional[str] = None
    llm_config: Optional[LLMRuntimeConfig] = None


class QualityAttributeScore(BaseModel):
    attribute: str
    score: int = Field(..., ge=0, le=100)
    level: Literal["优秀", "良好", "中等", "存在隐患"]
    analysis: str


class ArchitectureRisk(BaseModel):
    title: str
    severity: Literal["高", "中", "低"]
    category: str
    description: str
    mitigation: str


class AnalysisResponse(BaseModel):
    mode: Literal["llm", "demo"]
    model_used: str
    project_name: str
    detected_style: str
    executive_summary: str
    mermaid_diagram: str
    quality_scores: list[QualityAttributeScore]
    risks: list[ArchitectureRisk]
    recommendations: list[str]
    matched_knowledge: list[KnowledgeItem]


# ---------------- 2. Multi-Agent ATAM & ADR Decision ----------------

class QualityWeights(BaseModel):
    performance: int = Field(default=8, ge=1, le=10)
    availability: int = Field(default=8, ge=1, le=10)
    scalability: int = Field(default=7, ge=1, le=10)
    security: int = Field(default=7, ge=1, le=10)
    cost_delivery: int = Field(default=6, ge=1, le=10)


class DecisionRequest(BaseModel):
    project_name: str = Field(default="未命名系统", max_length=120)
    business_context: str = Field(..., min_length=10, description="业务背景、并发量、团队规模、预算周期等约束")
    constraints: str = Field(default="", description="关键约束，如团队人数、工期、预算、合规要求")
    weights: QualityWeights = Field(default_factory=QualityWeights)
    preset_case_id: Optional[str] = None
    llm_config: Optional[LLMRuntimeConfig] = None


class AgentOpinion(BaseModel):
    role: str
    badge: str
    stance: str
    key_points: list[str]
    concerns: list[str]


class CandidateOption(BaseModel):
    name: str
    style: str
    overview: str
    pros: list[str]
    cons: list[str]
    estimated_cost: Literal["低", "中", "高"]
    complexity: Literal["低", "中", "高"]
    fit_score: int = Field(..., ge=0, le=100)
    mermaid_diagram: str


class TradeoffRow(BaseModel):
    quality_attribute: str
    option_scores: dict[str, int]
    sensitivity_point: str
    tradeoff_note: str


class DecisionResponse(BaseModel):
    mode: Literal["llm", "demo"]
    model_used: str
    project_name: str
    recommended_option: str
    decision_summary: str
    agent_opinions: list[AgentOpinion]
    candidates: list[CandidateOption]
    atam_tradeoff_matrix: list[TradeoffRow]
    adr_markdown: str
    matched_knowledge: list[KnowledgeItem]


# ---------------- 3. Baseline vs ArchPilot Evaluation ----------------

class EvalRequest(BaseModel):
    case_id: str = Field(default="course_selection")
    custom_scenario: Optional[str] = None
    llm_config: Optional[LLMRuntimeConfig] = None


class EvalMetricScore(BaseModel):
    metric: str
    baseline_score: int = Field(..., ge=0, le=100)
    archpilot_score: int = Field(..., ge=0, le=100)
    gain: int
    comment: str


class EvalResponse(BaseModel):
    mode: Literal["llm", "demo"]
    case_id: str
    case_title: str
    scenario_summary: str
    baseline_excerpt: str
    archpilot_excerpt: str
    metrics: list[EvalMetricScore]
    overall_baseline: float
    overall_archpilot: float
    time_comparison: dict[str, str]
    conclusion: str
