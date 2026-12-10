"""ArchPilot FastAPI Web Application (REST API + OpenAPI Docs + SQLite Persistence + Static SPA Host)."""

from __future__ import annotations

import traceback
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import PROJECT_ROOT, settings
from app.knowledge.retriever import retriever
from app.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    DecisionRequest,
    DecisionResponse,
    EvalRequest,
    EvalResponse,
)
from app.services.analyzer import run_architecture_analysis
from app.services.decision_engine import run_architecture_decision
from app.services.demo_data import PRESET_CASES
from app.services.evaluator import run_comparative_evaluation
from app.storage.history_repo import history_repo

FRONTEND_DIR = PROJECT_ROOT / "frontend"

app = FastAPI(
    title="ArchPilot API",
    description="AI 辅助软件架构分析与多智能体 ATAM/ADR 决策平台（SCUT 软件体系结构课程大作业）",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["系统与知识库"], summary="服务健康检查与模型配置状态")
async def health_check() -> dict:
    return {
        "status": "ok",
        "app": "ArchPilot",
        "framework": "FastAPI",
        "has_server_api_key": settings.has_api_key,
        "default_base_url": settings.llm_base_url,
        "default_model": settings.llm_model,
        "kb_count": len(retriever.items),
        "history_count": history_repo.count(),
    }


@app.get("/api/presets", tags=["系统与知识库"], summary="获取内置课程基准案例列表")
async def list_presets() -> dict:
    return {"cases": list(PRESET_CASES.values())}


@app.get("/api/knowledge", tags=["系统与知识库"], summary="检索本地软件体系结构知识库")
async def list_knowledge(
    category: Optional[str] = Query(default=None, description="知识分类过滤"),
    q: Optional[str] = Query(default=None, description="关键词搜索"),
) -> dict:
    items = retriever.list_all(category=category, query=q)
    return {"items": [it.model_dump() for it in items]}


@app.post(
    "/api/analyze",
    response_model=AnalysisResponse,
    tags=["架构诊断分析"],
    summary="执行 AI 辅助架构诊断（自动持久化至本地 SQLite）",
)
async def api_analyze(req: AnalysisRequest) -> AnalysisResponse:
    try:
        result = await run_architecture_analysis(req)
        avg = (
            round(sum(q.score for q in result.quality_scores) / len(result.quality_scores))
            if result.quality_scores
            else 0
        )
        history_repo.save(
            record_type="analysis",
            title=result.project_name,
            mode=result.mode,
            model_used=result.model_used,
            summary=f"健康度 {avg}/100 · {result.detected_style}",
            request_payload=req.model_dump(),
            response_payload=result.model_dump(),
        )
        return result
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"架构分析执行失败：{exc}") from exc


@app.post(
    "/api/decide",
    response_model=DecisionResponse,
    tags=["架构决策"],
    summary="执行多智能体 ATAM 权衡分析与标准 ADR 决策记录生成（自动持久化）",
)
async def api_decide(req: DecisionRequest) -> DecisionResponse:
    try:
        result = await run_architecture_decision(req)
        history_repo.save(
            record_type="decision",
            title=result.project_name,
            mode=result.mode,
            model_used=result.model_used,
            summary=f"推荐：{result.recommended_option}",
            request_payload=req.model_dump(),
            response_payload=result.model_dump(),
        )
        return result
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"架构决策执行失败：{exc}") from exc


@app.post(
    "/api/evaluate",
    response_model=EvalResponse,
    tags=["效果对比实验"],
    summary="运行 Baseline 通用模型直出 vs ArchPilot 效果对比评测（自动持久化）",
)
async def api_evaluate(req: EvalRequest) -> EvalResponse:
    try:
        result = await run_comparative_evaluation(req)
        gain = round(result.overall_archpilot - result.overall_baseline, 1)
        history_repo.save(
            record_type="evaluation",
            title=result.case_title,
            mode=result.mode,
            model_used=settings.llm_model if result.mode == "llm" else "离线基准实验",
            summary=f"Baseline {result.overall_baseline} -> ArchPilot {result.overall_archpilot} (+{gain})",
            request_payload=req.model_dump(),
            response_payload=result.model_dump(),
        )
        return result
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"效果对比实验执行失败：{exc}") from exc


# ---------------- History Persistence Endpoints ----------------

@app.get("/api/history", tags=["历史记录与持久化"], summary="查询已持久化的分析/决策/评测历史记录列表")
async def list_history(
    record_type: Optional[str] = Query(default=None, description="记录类型：analysis / decision / evaluation"),
    limit: int = Query(default=30, ge=1, le=100),
) -> dict:
    return {
        "total": history_repo.count(),
        "items": history_repo.list_records(record_type=record_type, limit=limit),
    }


@app.get("/api/history/latest", tags=["历史记录与持久化"], summary="获取三大模块最近一次持久化结果用于页面自动恢复")
async def get_latest_history() -> dict:
    return history_repo.get_latest_by_type()


@app.get("/api/history/{record_id}", tags=["历史记录与持久化"], summary="按 ID 获取单条完整历史记录")
async def get_history_detail(record_id: int) -> dict:
    rec = history_repo.get_record(record_id)
    if not rec:
        raise HTTPException(status_code=404, detail="历史记录不存在或已被删除")
    return rec


@app.delete("/api/history/{record_id}", tags=["历史记录与持久化"], summary="删除单条历史记录")
async def delete_history_item(record_id: int) -> dict:
    deleted = history_repo.delete_record(record_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="历史记录不存在")
    return {"deleted": True, "id": record_id}


@app.delete("/api/history", tags=["历史记录与持久化"], summary="清空历史记录（可按类型过滤）")
async def clear_history(
    record_type: Optional[str] = Query(default=None, description="可选：仅清空指定类型"),
) -> dict:
    removed = history_repo.clear_records(record_type=record_type)
    return {"cleared": removed}


@app.get("/", include_in_schema=False)
async def serve_index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR)), name="assets")
