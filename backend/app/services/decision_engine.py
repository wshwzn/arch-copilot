"""Multi-Agent ATAM Trade-off & ADR Decision Engine Service."""

from __future__ import annotations

from app.knowledge.retriever import retriever
from app.schemas import (
    AgentOpinion,
    CandidateOption,
    DecisionRequest,
    DecisionResponse,
    TradeoffRow,
)
from app.services.demo_data import DEMO_DECISION, PRESET_CASES
from app.services.llm_client import call_llm_json, resolve_llm_runtime
from app.services.prompts import DECISION_SYSTEM_PROMPT


def _infer_decision_preset(req: DecisionRequest) -> str | None:
    if req.preset_case_id and req.preset_case_id in DEMO_DECISION:
        return req.preset_case_id
    text = f"{req.project_name} {req.business_context} {req.constraints}".lower()
    if any(k in text for k in ("选课", "教务", "公选课")):
        return "course_selection"
    if any(k in text for k in ("秒杀", "双十一", "抢购", "黄牛", "电商")):
        return "flash_sale"
    if any(k in text for k in ("多租户", "saas", "工单", "tenant_id")):
        return "saas_ticket"
    return None


def _reweight_demo_decision(preset: dict, req: DecisionRequest, matched_kb) -> DecisionResponse:
    """Adjust candidate fit_scores dynamically based on user's quality attribute sliders."""
    w = req.weights
    total_w = max(1, w.performance + w.availability + w.scalability + w.security + w.cost_delivery)
    weight_vec = [w.performance, w.availability, w.scalability, w.security, w.cost_delivery]

    matrix = preset["atam_tradeoff_matrix"]
    candidates = [dict(c) for c in preset["candidates"]]
    for cand in candidates:
        name = cand["name"]
        weighted_sum = 0.0
        for idx, row in enumerate(matrix[:5]):
            score = row["option_scores"].get(name, cand["fit_score"])
            weighted_sum += score * weight_vec[idx]
        cand["fit_score"] = int(round(weighted_sum / total_w))

    best = max(candidates, key=lambda c: c["fit_score"])
    recommended = best["name"]

    project_name = (
        req.project_name
        if req.project_name and req.project_name != "未命名系统"
        else preset.get("project_name", "目标系统")
    )

    return DecisionResponse(
        mode="demo",
        model_used="ArchPilot 多智能体 ATAM 决策引擎（离线权重加权演练模式）",
        project_name=project_name,
        recommended_option=recommended,
        decision_summary=preset["decision_summary"],
        agent_opinions=[AgentOpinion(**a) for a in preset["agent_opinions"]],
        candidates=[CandidateOption(**c) for c in candidates],
        atam_tradeoff_matrix=[TradeoffRow(**r) for r in matrix],
        adr_markdown=preset["adr_markdown"],
        matched_knowledge=matched_kb,
    )


def _build_generic_demo_decision(req: DecisionRequest, matched_kb) -> DecisionResponse:
    """Build a dynamic weight-sensitive decision report for custom user scenarios in offline mode."""
    w = req.weights
    opt_a = "方案A：模块化单体 + 缓存加速"
    opt_b = "方案B：模块化单体 + 事件驱动（Redis/MQ）"
    opt_c = "方案C：核心域微服务 + 分布式治理"

    matrix_raw = [
        {
            "quality_attribute": "性能",
            "option_scores": {opt_a: 72, opt_b: 91, opt_c: 88},
            "sensitivity_point": "热点读写是否引入缓存与队列削峰直接决定峰值吞吐能力。",
            "tradeoff_note": "方案B 以轻量最终一致性换取高吞吐；方案C 存在跨服务 RPC 网络开销。",
        },
        {
            "quality_attribute": "可用性",
            "option_scores": {opt_a: 74, opt_b: 88, opt_c: 92},
            "sensitivity_point": "关键链路故障隔离粒度与限流熔断完备度。",
            "tradeoff_note": "方案C 故障隔离最好，但组件数量上升也引入运维复杂度。",
        },
        {
            "quality_attribute": "可扩展性",
            "option_scores": {opt_a: 68, opt_b: 84, opt_c: 96},
            "sensitivity_point": "是否需要针对不同业务子域实施异构技术栈与独立扩缩容。",
            "tradeoff_note": "方案B 通过模块边界与异步事件为后期演进留好接缝。",
        },
        {
            "quality_attribute": "安全性",
            "option_scores": {opt_a: 86, opt_b: 86, opt_c: 84},
            "sensitivity_point": "统一 API 网关鉴权、数据隔离与最小权限原则落实力度。",
            "tradeoff_note": "分布式微服务通信面更大，需额外投入服务间 mTLS 与令牌传递治理。",
        },
        {
            "quality_attribute": "成本与交付",
            "option_scores": {opt_a: 95, opt_b: 86, opt_c: 48},
            "sensitivity_point": "团队人数、预算上限与上线周期决定架构复杂度上限。",
            "tradeoff_note": "方案C 在中小团队与紧工期下极易触发过度设计风险。",
        },
    ]

    total_w = max(1, w.performance + w.availability + w.scalability + w.security + w.cost_delivery)
    weight_vec = [w.performance, w.availability, w.scalability, w.security, w.cost_delivery]

    def _calc(name: str) -> int:
        return int(
            round(
                sum(matrix_raw[i]["option_scores"][name] * weight_vec[i] for i in range(5)) / total_w
            )
        )

    candidates = [
        CandidateOption(
            name=opt_a,
            style="模块化单体架构",
            overview="以清晰领域模块组织单仓应用，辅以 Redis 缓存与主从数据库，交付最快、运维最简。",
            pros=["交付速度最快、团队上手零门槛", "基础设施与云资源成本最低"],
            cons=["极高突发写入峰值下数据库易成瓶颈", "无法单模块独立扩缩容"],
            estimated_cost="低",
            complexity="低",
            fit_score=_calc(opt_a),
            mermaid_diagram="flowchart LR\n  U[\"客户端\"] --> APP[\"模块化单体\"]\n  APP --> RDS[\"Redis 缓存\"]\n  APP --> DB[(\"主从数据库\")]",
        ),
        CandidateOption(
            name=opt_b,
            style="模块化单体 + 事件驱动（EDA）",
            overview="保持核心代码模块化单体开发体验，引入消息队列与 Redis 对热点写入与下游联动实施异步削峰解耦。",
            pros=["兼顾高并发峰值韧性与低运维成本", "天然具备平滑向微服务演进的模块边界"],
            cons=["核心写链路存在短时间最终一致性延迟", "需增加消息幂等与对账补偿逻辑"],
            estimated_cost="低",
            complexity="中",
            fit_score=_calc(opt_b),
            mermaid_diagram="flowchart LR\n  U[\"客户端\"] --> GW[\"网关限流\"]\n  GW --> APP[\"模块化单体\"]\n  APP --> RDS[\"Redis\"]\n  APP --> MQ[\"消息队列\"]\n  MQ --> DB[(\"数据库落库\")]",
        ),
        CandidateOption(
            name=opt_c,
            style="微服务架构",
            overview="按限界上下文拆分为多个独立部署服务，引入网关、服务发现、限流熔断与分布式可观测体系。",
            pros=["极致水平扩展与故障舱壁隔离", "适合多研发小组并行独立发布"],
            cons=["运维与联调复杂度高，分布式事务难处理", "小团队与紧张工期下易延期"],
            estimated_cost="高",
            complexity="高",
            fit_score=_calc(opt_c),
            mermaid_diagram="flowchart LR\n  U[\"客户端\"] --> GW[\"微服务网关\"]\n  GW --> S1[\"核心服务A\"]\n  GW --> S2[\"核心服务B\"]\n  S1 --> MQ[\"事件总线\"]",
        ),
    ]

    best = max(candidates, key=lambda c: c.fit_score)
    adr = (
        f"# ADR-001: {req.project_name} 核心架构风格与技术选型\n\n"
        f"- **状态 (Status)**：已采纳 (Accepted)\n"
        f"- **决策日期 (Date)**：2026-12-09\n\n"
        f"## 1. 背景与约束 (Context)\n{req.business_context}\n\n"
        f"关键约束：{req.constraints or '兼顾系统质量属性与团队可控交付周期'}\n\n"
        f"质量属性优先级权重：性能 {w.performance}/10、可用性 {w.availability}/10、可扩展性 {w.scalability}/10、安全性 {w.security}/10、成本与交付 {w.cost_delivery}/10。\n\n"
        f"## 2. 备选方案 (Considered Options)\n"
        f"1. **{opt_a}**（加权适配度 {_calc(opt_a)} 分）\n"
        f"2. **{opt_b}**（加权适配度 {_calc(opt_b)} 分）\n"
        f"3. **{opt_c}**（加权适配度 {_calc(opt_c)} 分）\n\n"
        f"## 3. 最终决策 (Decision)\n"
        f"经 ATAM 权重加权权衡分析，最终选定 **{best.name}**。\n\n"
        f"## 4. 后果与缓解措施 (Consequences)\n"
        f"- **正向收益**：在当前质量属性权重下取得最高综合适配度（{best.fit_score} 分），有效平衡业务诉求与团队交付能力。\n"
        f"- **风险缓解**：配合自动化监控告警、接口幂等校验与定期架构复盘，随业务体量增长按需演进。\n"
    )

    return DecisionResponse(
        mode="demo",
        model_used="ArchPilot 多智能体 ATAM 引擎（自定义离线加权模式）",
        project_name=req.project_name,
        recommended_option=best.name,
        decision_summary=(
            f"基于您设定的五维质量属性权重（性能 {w.performance} / 可用性 {w.availability} / 扩展性 {w.scalability} / 安全 {w.security} / 成本交付 {w.cost_delivery}），"
            f"ATAM 加权计算显示【{best.name}】以 {best.fit_score} 分居首，兼顾了架构质量目标与工程落地可行性。"
        ),
        agent_opinions=[
            AgentOpinion(
                role="首席架构师",
                badge="演进与结构",
                stance="强调演进式架构原则：架构复杂度必须与业务阶段和团队规模相匹配。",
                key_points=["优先明确领域边界与接口契约，防止初期演变为强耦合大泥球。", "通过事件解耦或接口抽象预留后续拆分能力。"],
                concerns=["需在 CI 中保持模块依赖清晰与 ADR 持续更新。"],
            ),
            AgentOpinion(
                role="性能与高可用专家",
                badge="并发与韧性",
                stance="核心在于将热点流量拦截在缓存与异步队列层，守住数据库与入口防线。",
                key_points=["网关限流 + Redis 缓存 + MQ 削峰是性价比最高的性能高可用组合拳。", "关键接口必须具备幂等性与超时熔断兜底。"],
                concerns=["需重点关注缓存一致性与高峰期监控告警阈值。"],
            ),
            AgentOpinion(
                role="成本与交付评审官",
                badge="工期与 ROI",
                stance="警惕过度设计，以最小必要技术栈确保按期上线并控制云基础设施开销。",
                key_points=["对比方案的加权总分已体现交付与运维约束，优先选择团队掌控力最强的架构。"],
                concerns=["避免引入过多缺乏专职运维人员的分布式中间件。"],
            ),
        ],
        candidates=candidates,
        atam_tradeoff_matrix=[TradeoffRow(**r) for r in matrix_raw],
        adr_markdown=adr,
        matched_knowledge=matched_kb,
    )


async def run_architecture_decision(req: DecisionRequest) -> DecisionResponse:
    """Run Multi-Agent ATAM Trade-off & ADR Decision Engine."""
    matched_kb = retriever.retrieve(
        f"{req.project_name} {req.business_context} {req.constraints}",
        top_k=6,
        extra_keywords=["ATAM", "ADR", "权衡"],
    )
    use_demo, api_key, base_url, model = resolve_llm_runtime(req.llm_config)

    if use_demo:
        preset_key = _infer_decision_preset(req)
        if preset_key and preset_key in DEMO_DECISION:
            preset = dict(DEMO_DECISION[preset_key])
            preset["project_name"] = PRESET_CASES[preset_key]["title"]
            return _reweight_demo_decision(preset, req, matched_kb)
        return _build_generic_demo_decision(req, matched_kb)

    kb_context = retriever.format_for_prompt(matched_kb)
    w = req.weights
    user_prompt = (
        f"## 项目名称\n{req.project_name}\n\n"
        f"## 业务背景与需求\n{req.business_context}\n\n"
        f"## 团队/工期/预算等关键约束\n{req.constraints or '无额外补充，请按常规中小型工程团队约束评估'}\n\n"
        f"## 用户设定的质量属性优先级权重（1-10分）\n"
        f"- 性能: {w.performance}/10\n"
        f"- 可用性: {w.availability}/10\n"
        f"- 可扩展性: {w.scalability}/10\n"
        f"- 安全性: {w.security}/10\n"
        f"- 成本与交付速度: {w.cost_delivery}/10\n\n"
        f"## 检索命中的本地软件架构知识库参考\n{kb_context}\n\n"
        "请模拟三位专家展开评审并严格按 JSON Schema 输出多方案对比、ATAM 权衡矩阵与完整 ADR 文档。"
    )

    raw = await call_llm_json(
        system_prompt=DECISION_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        api_key=api_key,
        base_url=base_url,
        model=model,
    )

    return DecisionResponse(
        mode="llm",
        model_used=model,
        project_name=req.project_name,
        recommended_option=raw.get("recommended_option", ""),
        decision_summary=raw.get("decision_summary", ""),
        agent_opinions=[AgentOpinion(**a) for a in raw.get("agent_opinions", [])],
        candidates=[CandidateOption(**c) for c in raw.get("candidates", [])],
        atam_tradeoff_matrix=[TradeoffRow(**r) for r in raw.get("atam_tradeoff_matrix", [])],
        adr_markdown=raw.get("adr_markdown", ""),
        matched_knowledge=matched_kb,
    )
