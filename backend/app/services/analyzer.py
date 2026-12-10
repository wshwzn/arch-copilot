"""Architecture Analysis Service: KB Retrieval + LLM Structured Analysis + Smart Offline Demo."""

from __future__ import annotations

from app.knowledge.retriever import retriever
from app.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    ArchitectureRisk,
    QualityAttributeScore,
)
from app.services.demo_data import DEMO_ANALYSIS, PRESET_CASES
from app.services.llm_client import call_llm_json, resolve_llm_runtime
from app.services.prompts import ANALYSIS_SYSTEM_PROMPT


def _infer_preset_key(req: AnalysisRequest) -> str | None:
    if req.preset_case_id and req.preset_case_id in DEMO_ANALYSIS:
        return req.preset_case_id
    text = f"{req.project_name} {req.content}".lower()
    if any(k in text for k in ("选课", "教务", "公选课")):
        return "course_selection"
    if any(k in text for k in ("秒杀", "双十一", "抢购", "黄牛", "电商")):
        return "flash_sale"
    if any(k in text for k in ("多租户", "saas", "工单", "tenant_id")):
        return "saas_ticket"
    return None


def _build_dynamic_demo_analysis(req: AnalysisRequest, matched_kb) -> AnalysisResponse:
    """Generate a tailored offline analysis even for arbitrary user-typed architecture text."""
    text = req.content.lower()
    has_cache = any(k in text for k in ("redis", "缓存", "cache", "cdn"))
    has_mq = any(k in text for k in ("kafka", "rabbitmq", "消息队列", "mq", "异步", "事件"))
    has_micro = any(k in text for k in ("微服务", "microservice", "gateway", "网关", "k8s"))
    has_high_qps = any(k in text for k in ("高并发", "qps", "峰值", "秒杀", "并发"))
    has_auth = any(k in text for k in ("鉴权", "rbac", "jwt", "oauth", "隔离", "安全"))

    detected_style = (
        "微服务与分布式架构" if has_micro else ("事件驱动分层架构" if has_mq else "单体/传统分层架构")
    )
    perf_score = 52 + (18 if has_cache else 0) + (15 if has_mq else 0) - (10 if has_high_qps and not has_cache else 0)
    avail_score = 56 + (16 if has_mq else 0) + (14 if has_micro else 0)
    scale_score = 55 + (20 if has_micro else 0) + (14 if has_mq else 0)
    sec_score = 62 + (20 if has_auth else 0)
    maint_score = 72 - (8 if has_micro else 0) + (6 if has_mq else 0)

    def _level(score: int) -> str:
        if score >= 85:
            return "优秀"
        if score >= 70:
            return "良好"
        if score >= 55:
            return "中等"
        return "存在隐患"

    scores = [
        QualityAttributeScore(
            attribute="性能",
            score=min(95, max(35, perf_score)),
            level=_level(perf_score),
            analysis="已结合缓存/异步机制与预期并发特征评估端到端响应与吞吐表现。",
        ),
        QualityAttributeScore(
            attribute="可用性",
            score=min(95, max(40, avail_score)),
            level=_level(avail_score),
            analysis="评估单点故障冗余度、限流熔断保护以及故障隔离半径。",
        ),
        QualityAttributeScore(
            attribute="可扩展性",
            score=min(95, max(40, scale_score)),
            level=_level(scale_score),
            analysis="评估计算层无状态水平扩展能力与存储层读写分离/分片演进空间。",
        ),
        QualityAttributeScore(
            attribute="安全性",
            score=min(95, max(40, sec_score)),
            level=_level(sec_score),
            analysis="评估统一网关鉴权、细粒度权限控制（RBAC）及敏感数据隔离完整性。",
        ),
        QualityAttributeScore(
            attribute="可维护性",
            score=min(95, max(45, maint_score)),
            level=_level(maint_score),
            analysis="评估领域模块清晰度、代码耦合程度以及团队运维认知负担。",
        ),
    ]

    risks: list[ArchitectureRisk] = []
    if not has_cache:
        risks.append(
            ArchitectureRisk(
                title="缺少多级缓存保护导致数据库读压力过大",
                severity="高" if has_high_qps else "中",
                category="性能瓶颈",
                description="高频查询直接穿透至关系型数据库，峰值场景下易触发连接池饱和与慢查询堆积。",
                mitigation="引入 Redis 分布式缓存（Cache-Aside 模式），热点元数据配合本地缓存与随机 TTL 防雪崩。",
            )
        )
    if not has_mq:
        risks.append(
            ArchitectureRisk(
                title="同步链路紧耦合与突发流量无缓冲",
                severity="高" if has_high_qps else "中",
                category="耦合度",
                description="核心写业务与非核心日志/通知同步执行，下游抖动会直接拖垮主链路响应时间。",
                mitigation="引入消息队列（RabbitMQ/Kafka）对写峰值削峰填谷，并将通知/审计等副作用改为异步事件消费。",
            )
        )
    if not has_auth:
        risks.append(
            ArchitectureRisk(
                title="入口统一鉴权与接口防刷机制不够明确",
                severity="中",
                category="安全合规",
                description="若缺少统一网关鉴权、权限校验与限流策略，容易产生越权访问或恶意脚本耗尽服务资源。",
                mitigation="在 API 网关层统一实施 JWT/OAuth2 鉴权、RBAC 权限拦截与单用户令牌桶限流。",
            )
        )
    risks.append(
        ArchitectureRisk(
            title="关键存储与接入节点需排查单点故障 (SPOF)",
            severity="高",
            category="单点故障",
            description="若数据库或应用实例缺少主从热备与健康检查摘除机制，单机异常将导致全站不可用。",
            mitigation="应用层采用无状态多实例负载均衡部署，数据库配置主从高可用与自动化定时备份。",
        )
    )

    mermaid = (
        "flowchart TD\n"
        f"  C[\"用户/客户端请求\"] --> GW[\"API 网关 鉴权与限流\"]\n"
        f"  GW --> APP[\"{req.project_name[:16]} 核心服务层\"]\n"
        "  APP --> CACHE[\"Redis 热点缓存层\"]\n"
        "  APP --> MQ[\"消息队列 异步解耦\"]\n"
        "  APP --> DB[(\"主从关系型数据库\")]\n"
        "  MQ --> WORKER[\"异步消费者 通知/审计/统计\"]"
    )

    return AnalysisResponse(
        mode="demo",
        model_used="ArchPilot 离线规则与知识库引擎（未配置 API Key 时自动启用）",
        project_name=req.project_name,
        detected_style=detected_style,
        executive_summary=(
            f"针对【{req.project_name}】的架构描述已完成基于软件体系结构知识库的静态诊断。"
            f"当前系统呈现“{detected_style}”特征，已识别 {len(risks)} 项关键架构风险并生成建议演进拓扑与五维质量属性评分。"
            "（如需针对该自定义文本调用真实大模型深度推理，可在右上角配置 DeepSeek/通义千问等 API Key。）"
        ),
        mermaid_diagram=mermaid,
        quality_scores=scores,
        risks=risks,
        recommendations=[
            "【P0】明确核心领域边界与入口 API 网关层，统一收口鉴权、限流与熔断策略。",
            "【P0】针对高频读/写热点落地 Redis 缓存与异步消息队列削峰，保护核心关系型数据库。",
            "【P1】消除单点故障，核心应用双实例部署并建立数据库主从与自动巡检对账机制。",
            "【P2】补齐可观测性（Metrics/Logging/Tracing）并沉淀关键设计至 ADR 文档。",
        ],
        matched_knowledge=matched_kb,
    )


async def run_architecture_analysis(req: AnalysisRequest) -> AnalysisResponse:
    """Execute KB-augmented architecture analysis via LLM or offline demo engine."""
    matched_kb = retriever.retrieve(f"{req.project_name} {req.content}", top_k=5)
    use_demo, api_key, base_url, model = resolve_llm_runtime(req.llm_config)

    if use_demo:
        preset_key = _infer_preset_key(req)
        if preset_key and preset_key in DEMO_ANALYSIS:
            preset = DEMO_ANALYSIS[preset_key]
            project_name = (
                req.project_name
                if req.project_name and req.project_name != "未命名系统"
                else PRESET_CASES[preset_key]["title"]
            )
            return AnalysisResponse(
                mode="demo",
                model_used="ArchPilot 离线演练模式（内置基准案例 + 实时知识库 RAG）",
                project_name=project_name,
                matched_knowledge=matched_kb,
                **preset,
            )
        return _build_dynamic_demo_analysis(req, matched_kb)

    input_label = {
        "requirement": "系统业务需求描述",
        "architecture_doc": "现有系统架构方案描述",
        "code_structure": "项目代码目录与模块结构",
    }.get(req.input_type, "架构描述")

    kb_context = retriever.format_for_prompt(matched_kb)
    user_prompt = (
        f"## 项目名称\n{req.project_name}\n\n"
        f"## 输入类型\n{input_label}\n\n"
        f"## 待分析内容\n{req.content}\n\n"
        f"## 检索命中的本地软件架构知识库参考\n{kb_context}\n\n"
        "请严格按照 System Prompt 规定的 JSON Schema 输出完整架构诊断报告。"
    )

    raw = await call_llm_json(
        system_prompt=ANALYSIS_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        api_key=api_key,
        base_url=base_url,
        model=model,
    )

    return AnalysisResponse(
        mode="llm",
        model_used=model,
        project_name=req.project_name,
        detected_style=raw.get("detected_style", "混合分层架构"),
        executive_summary=raw.get("executive_summary", ""),
        mermaid_diagram=raw.get("mermaid_diagram", "flowchart TD\n  A[\"Client\"] --> B[\"Server\"]"),
        quality_scores=[QualityAttributeScore(**q) for q in raw.get("quality_scores", [])],
        risks=[ArchitectureRisk(**r) for r in raw.get("risks", [])],
        recommendations=raw.get("recommendations", []),
        matched_knowledge=matched_kb,
    )
