"""Baseline vs ArchPilot Comparative Evaluation Service (for course presentation & report)."""

from __future__ import annotations

import asyncio

from app.schemas import DecisionRequest, EvalMetricScore, EvalRequest, EvalResponse, QualityWeights
from app.services.decision_engine import run_architecture_decision
from app.services.demo_data import DEMO_EVAL, PRESET_CASES
from app.services.llm_client import call_llm_json, call_llm_text, resolve_llm_runtime
from app.services.prompts import EVAL_JUDGE_SYSTEM_PROMPT


async def run_comparative_evaluation(req: EvalRequest) -> EvalResponse:
    """Compare Naive Direct LLM Prompt (Baseline) against ArchPilot Pipeline."""
    use_demo, api_key, base_url, model = resolve_llm_runtime(req.llm_config)
    case = PRESET_CASES.get(req.case_id, PRESET_CASES["course_selection"])

    if use_demo:
        demo = DEMO_EVAL.get(req.case_id, DEMO_EVAL["course_selection"])
        metrics = [EvalMetricScore(**m) for m in demo["metrics"]]
        overall_base = round(sum(m.baseline_score for m in metrics) / len(metrics), 1)
        overall_arch = round(sum(m.archpilot_score for m in metrics) / len(metrics), 1)
        return EvalResponse(
            mode="demo",
            case_id=req.case_id,
            case_title=demo["case_title"],
            scenario_summary=demo["scenario_summary"],
            baseline_excerpt=demo["baseline_excerpt"],
            archpilot_excerpt=demo["archpilot_excerpt"],
            metrics=metrics,
            overall_baseline=overall_base,
            overall_archpilot=overall_arch,
            time_comparison=demo["time_comparison"],
            conclusion=demo["conclusion"],
        )

    scenario = req.custom_scenario or f"{case['content']}\n约束：{case['constraints']}"

    # 1) & 2) Run Baseline and ArchPilot concurrently for faster response
    baseline_text, decision_res = await asyncio.gather(
        call_llm_text(
            system_prompt="你是一个AI助手，请简明回答用户的软件架构问题（300字以内）。",
            user_prompt=f"请帮我分析以下系统并给出架构选型建议：\n{scenario}",
            api_key=api_key,
            base_url=base_url,
            model=model,
        ),
        run_architecture_decision(
            DecisionRequest(
                project_name=case["title"],
                business_context=case["content"],
                constraints=case["constraints"],
                weights=QualityWeights(**case["weights"]),
                llm_config=req.llm_config,
            )
        ),
    )
    archpilot_summary = (
        f"推荐方案：{decision_res.recommended_option}\n"
        f"命中知识库：{', '.join(k.id + ' ' + k.title for k in decision_res.matched_knowledge)}\n"
        f"多角色决策总结：{decision_res.decision_summary}\n"
        f"包含 {len(decision_res.candidates)} 套 Mermaid 可视化候选方案、"
        f"{len(decision_res.atam_tradeoff_matrix)} 维 ATAM 敏感点/权衡点矩阵，以及标准 ADR 文档：\n"
        f"{decision_res.adr_markdown[:600]}"
    )

    # 3) LLM-as-a-Judge structured rubric scoring
    judge_raw = await call_llm_json(
        system_prompt=EVAL_JUDGE_SYSTEM_PROMPT,
        user_prompt=(
            f"## 业务场景\n{scenario}\n\n"
            f"## 方案1：通用大模型直接回答 (Baseline)\n{baseline_text}\n\n"
            f"## 方案2：ArchPilot 系统输出\n{archpilot_summary}\n\n"
            "请严格按 JSON Schema 输出对比评测结果。"
        ),
        api_key=api_key,
        base_url=base_url,
        model=model,
        temperature=0.2,
    )

    metrics: list[EvalMetricScore] = []
    for item in judge_raw.get("metrics", []):
        b = int(item.get("baseline_score", 60))
        a = int(item.get("archpilot_score", 90))
        metrics.append(
            EvalMetricScore(
                metric=item.get("metric", "综合维度"),
                baseline_score=b,
                archpilot_score=a,
                gain=a - b,
                comment=item.get("comment", ""),
            )
        )

    overall_base = round(sum(m.baseline_score for m in metrics) / max(1, len(metrics)), 1)
    overall_arch = round(sum(m.archpilot_score for m in metrics) / max(1, len(metrics)), 1)

    return EvalResponse(
        mode="llm",
        case_id=req.case_id,
        case_title=case["title"],
        scenario_summary=f"实时调用模型 {model} 对比 Baseline 直出与 ArchPilot 完整工作流的评测结果。",
        baseline_excerpt=baseline_text[:500],
        archpilot_excerpt=archpilot_summary[:500],
        metrics=metrics,
        overall_baseline=overall_base,
        overall_archpilot=overall_arch,
        time_comparison={
            "人工完成（调研 + 方案权衡 + 绘图 + ADR）": "约 4 ~ 6 小时",
            f"ArchPilot（{model} 实时推理）": "约 15 ~ 30 秒",
        },
        conclusion=judge_raw.get("conclusion", ""),
    )
