"""Pre-built realistic benchmark cases & offline demo responses for reliable presentation."""

from __future__ import annotations

PRESET_CASES: dict[str, dict] = {
    "course_selection": {
        "id": "course_selection",
        "title": "高校高并发在线选课系统",
        "tag": "高并发尖峰 · 防超卖 · 校园经典场景",
        "input_type": "architecture_doc",
        "content": (
            "系统背景：某高校 35,000 名在校生在选课开放瞬间同时涌入系统抢热门公选课，瞬时峰值 QPS 约 12,000，"
            "平时日常访问 QPS 不足 50。现有系统采用单台 Spring Boot 应用直连单机 MySQL 数据库，"
            "选课接口采用同步事务：校验时间冲突 -> SELECT 查询余量 -> UPDATE 扣减名额 -> 插入选课记录 -> 同步发送邮件/站内信通知。"
            "历史痛点：每次选课开放前 3 分钟页面白屏、数据库连接池打满报超时，甚至出现热门课程超选（60 人上限选进 67 人）。"
        ),
        "constraints": "研发团队 5 人（高校信息中心+外包），预算有限（仅 3 台 8C16G 云服务器），需在 6 周内完成改造上线，允许选课结果异步延迟 2 秒内确认。",
        "weights": {
            "performance": 10,
            "availability": 9,
            "scalability": 8,
            "security": 7,
            "cost_delivery": 8,
        },
    },
    "flash_sale": {
        "id": "flash_sale",
        "title": "电商大促秒杀与订单系统",
        "tag": "极高并发 · 事务一致性 · 多下游解耦",
        "input_type": "requirement",
        "content": (
            "系统背景：中型垂直电商平台计划支撑双十一 50 万用户同时抢购限量爆品（峰值 QPS 50,000+），"
            "需要支持商品详情页高并发浏览、防黄牛脚本刷单、库存绝对不超卖、15 分钟未支付自动释放库存，"
            "同时下单后联动优惠券核销、积分计算、物流推单与风控审计。当前团队已有基础单体电商后台，"
            "但数据库主库 CPU 在上次小促期间已飙升至 98%。"
        ),
        "constraints": "研发团队 18 人（分商品、交易、营销、基础设施 4 组），支持云原生弹性扩容，要求核心下单链路 SLA ≥ 99.95%。",
        "weights": {
            "performance": 10,
            "availability": 10,
            "scalability": 9,
            "security": 8,
            "cost_delivery": 5,
        },
    },
    "saas_ticket": {
        "id": "saas_ticket",
        "title": "中小企业多租户 SaaS 工单平台",
        "tag": "多租户隔离 · 低成本快交付 · 演进式架构",
        "input_type": "code_structure",
        "content": (
            "项目目标：为 200+ 家中小企业提供在线客服工单流转、SLA 倒计时提醒、知识库搜索与可视化报表。"
            "团队目前提交的初始目录结构如下：\n"
            "src/\n"
            "  ├── api/ (所有路由混在 routes.py，未区分租户鉴权中间件)\n"
            "  ├── services/ (ticket_service 直接跨模块调用 billing_db 和 user_db)\n"
            "  ├── models/ (MySQL 单库单表，部分表缺少 tenant_id 字段)\n"
            "  └── jobs/ (进程内定时轮询全表扫描超时工单)"
        ),
        "constraints": "创业团队仅 6 名全栈工程师，要求 2 个月上线 MVP 签约首批付费客户，预算紧凑但企业客户极其关注数据安全与租户隔离。",
        "weights": {
            "performance": 6,
            "availability": 8,
            "scalability": 7,
            "security": 10,
            "cost_delivery": 10,
        },
    },
}


DEMO_ANALYSIS: dict[str, dict] = {
    "course_selection": {
        "detected_style": "传统单机单体架构（同步直连关系型数据库）",
        "executive_summary": (
            "当前选课系统在低负载日常教务场景下结构简单，但完全无法承受开课瞬间的脉冲式高并发（峰值/日常流量比达 240:1）。"
            "核心瓶颈在于单机部署形成的单点故障（SPOF）、同步长链路阻塞导致数据库行锁与连接池耗尽，以及缺乏原子并发控制引发的课程名额超卖问题。"
        ),
        "mermaid_diagram": (
            "flowchart TD\n"
            "  U[\"35000 学生并发请求\"] --> LB[\"Nginx 网关与限流层\"]\n"
            "  LB --> APP1[\"选课服务实例 1\"]\n"
            "  LB --> APP2[\"选课服务实例 2\"]\n"
            "  APP1 --> REDIS[\"Redis 集群 Lua 原子预扣名额\"]\n"
            "  APP2 --> REDIS\n"
            "  REDIS --> MQ[\"消息队列 Kafka/RabbitMQ 削峰\"]\n"
            "  MQ --> WORKER[\"异步落库消费者 幂等写入\"]\n"
            "  WORKER --> DB[(\"MySQL 主从库 + 乐观锁兜底\")]\n"
            "  MQ --> NOTIFY[\"异步通知服务 邮件/站内信\"]"
        ),
        "quality_scores": [
            {
                "attribute": "性能",
                "score": 38,
                "level": "存在隐患",
                "analysis": "选课峰值 12,000 QPS 直击单机 MySQL，热门课程同一行记录产生剧烈行锁竞争，RT 急剧恶化并耗尽连接池。",
            },
            {
                "attribute": "可用性",
                "score": 42,
                "level": "存在隐患",
                "analysis": "单实例应用与单机数据库均存在单点故障（SPOF），且缺少网关限流与降级保护，高并发下易引发全站雪崩。",
            },
            {
                "attribute": "可扩展性",
                "score": 48,
                "level": "存在隐患",
                "analysis": "同步紧耦合设计使核心抢课与非核心通知共享线程池，无法针对抢课峰值单独水平扩容。",
            },
            {
                "attribute": "安全性",
                "score": 68,
                "level": "中等",
                "analysis": "常规教务认证基本满足，但缺乏针对抢课脚本的接口令牌校验、单用户频率限制与防重放机制。",
            },
            {
                "attribute": "可维护性",
                "score": 74,
                "level": "良好",
                "analysis": "单体代码库体量可控、排障直观，但业务事务内混杂通知等副作用，模块边界仍需进一步清晰化。",
            },
        ],
        "risks": [
            {
                "title": "热点课程行锁竞争与数据库连接池耗尽",
                "severity": "高",
                "category": "性能瓶颈",
                "description": "数千名学生同时对同一门公选课执行 SELECT + UPDATE，MySQL InnoDB 行锁排队导致请求堆积，瞬间打满应用与数据库连接池。",
                "mitigation": "将课程余量预热至 Redis，采用 Redis Lua 脚本原子校验时间冲突标志与扣减名额，通过消息队列异步削峰写入 MySQL。",
            },
            {
                "title": "非原子检查-更新导致的课程名额超卖",
                "severity": "高",
                "category": "数据一致性",
                "description": "应用层先查余量再更新存在典型竞态条件（Race Condition），并发线程同时读到余量=1 时会导致实际选课人数突破课程容量上限。",
                "mitigation": "入口采用 Redis Lua 原子预扣，数据库落库层增加 `UPDATE course SET remain = remain - 1 WHERE id=? AND remain > 0` 乐观锁兜底，并建 `(student_id, course_id)` 唯一索引防重复选课。",
            },
            {
                "title": "单机部署引发的单点故障 (SPOF)",
                "severity": "高",
                "category": "单点故障",
                "description": "单台应用节点与单机 MySQL 无冗余热备，任意进程 OOM 或宿主机故障将造成全校选课中断。",
                "mitigation": "在 3 台云主机上通过 Nginx 负载均衡部署至少 2 个无状态应用节点，MySQL 配置主从复制与自动备份。",
            },
            {
                "title": "同步通知阻塞核心选课事务",
                "severity": "中",
                "category": "耦合度",
                "description": "邮件/站内信发送耗时波动大，放在选课主事务内会拉长数据库事务持有锁的时间，放大并发冲突。",
                "mitigation": "剥离非核心通知动作，改为发布“选课成功事件”至消息队列，由独立消费者异步触发通知。",
            },
        ],
        "recommendations": [
            "【P0 立即改造】引入 Redis 预热热门课程列表与余量，使用 Lua 脚本完成原子预扣与重复选课拦截。",
            "【P0 立即改造】引入轻量级消息队列（RabbitMQ/Redis Stream）实现“请求排队 + 异步落库”，前端返回“排队处理中”并轮询结果。",
            "【P1 架构加固】在 Nginx 入口层增加静态资源 CDN/缓存、单学号限流（令牌桶）及验证码防脚本机制。",
            "【P1 数据兜底】MySQL 增加 `(student_id, course_id)` 联合唯一约束与 `remain > 0` 乐观锁条件，建立选课结束后 Redis-MySQL 自动对账脚本。",
            "【P2 弹性与观测】接入 Prometheus + Grafana 监控 QPS、Redis 命中率、队列积压长度与数据库连接池水位。",
        ],
    },
    "flash_sale": {
        "detected_style": "成长型单体向分布式演进过渡期架构",
        "executive_summary": (
            "目标秒杀场景具有极高瞬时读/写峰值（50,000+ QPS）、强库存一致性与多下游联动特征。"
            "现有单体电商后台数据库主库 CPU 已达 98%，若直接承接大促必然发生级联雪崩，必须将“秒杀热点链路”与“常规交易/营销链路”彻底隔离，并引入多级缓存与事件驱动架构。"
        ),
        "mermaid_diagram": (
            "flowchart TD\n"
            "  C[\"50万用户抢购入口\"] --> CDN[\"CDN 静态页与边缘风控\"]\n"
            "  CDN --> GW[\"API 网关 限流与防刷\"]\n"
            "  GW --> SEC[\"独立秒杀服务集群\"]\n"
            "  SEC --> L1[\"本地缓存 + Redis 集群 Lua 扣库存\"]\n"
            "  L1 --> MQ[\"Kafka 削峰与死信延迟队列\"]\n"
            "  MQ --> ORD[\"订单服务 分库分表落库\"]\n"
            "  MQ --> MKT[\"营销优惠券与积分服务\"]\n"
            "  MQ --> DELAY[\"15分钟超时未支付回补库存\"]"
        ),
        "quality_scores": [
            {
                "attribute": "性能",
                "score": 45,
                "level": "存在隐患",
                "analysis": "现有主库 CPU 逼近 98%，商品浏览与下单共用数据源，无法应对 50,000 QPS 突发洪峰。",
            },
            {
                "attribute": "可用性",
                "score": 52,
                "level": "存在隐患",
                "analysis": "缺少独立秒杀隔离舱与熔断降级机制，秒杀流量异常会直接拖垮平台常规商品购买与支付。",
            },
            {
                "attribute": "可扩展性",
                "score": 58,
                "level": "中等",
                "analysis": "18 人分 4 组研发但代码仍耦合在单体仓库中，大促前集成冲突频发且无法针对秒杀模块单独弹性扩容。",
            },
            {
                "attribute": "安全性",
                "score": 60,
                "level": "中等",
                "analysis": "尚未建立动态秒杀令牌（隐藏下单 URL）、设备指纹风控与黄牛脚本分层拦截体系。",
            },
            {
                "attribute": "可维护性",
                "score": 65,
                "level": "中等",
                "analysis": "订单、优惠券、积分、物流逻辑耦合在主交易流程中，牵一发而动全身。",
            },
        ],
        "risks": [
            {
                "title": "大促流量未做舱壁隔离导致全站连带雪崩",
                "severity": "高",
                "category": "可用性风险",
                "description": "秒杀流量与普通交易共享应用线程池和数据库实例，热点商品瞬间打垮主站所有核心收入链路。",
                "mitigation": "实施舱壁隔离（Bulkhead）：将秒杀服务独立部署集群、独立 Redis 分片与独立队列，非秒杀链路完全隔离。",
            },
            {
                "title": "热点 Key 缓存击穿与大 Key 倾斜",
                "severity": "高",
                "category": "性能瓶颈",
                "description": "单一爆品库存 Key 落在单个 Redis 分片上可能打满单核 CPU 或网卡，造成热点倾斜。",
                "mitigation": "引入本地内存售罄标记（Guava/Caffeine）拦截 95% 售罄后流量，并对超热爆品库存做分桶拆分（如拆为 10 个子 Key）。",
            },
            {
                "title": "超时未支付库存回补的分布式一致性漏洞",
                "severity": "高",
                "category": "数据一致性",
                "description": "用户取消支付与 15 分钟延迟关单并发执行时，容易出现重复加回库存或支付成功却被关单的资损。",
                "mitigation": "基于订单状态机（CAS 条件更新）+ 幂等流水表 + RocketMQ/Kafka 延迟消息，确保关单与支付回调互斥。",
            },
            {
                "title": "黄牛自动化脚本恶意占锁库存",
                "severity": "中",
                "category": "安全合规",
                "description": "无门槛直接下单会导致机器人瞬间锁光库存但不付款，真实用户零体验。",
                "mitigation": "采用“动态下单路径 + 行为验证码 + 单账号/IP/设备多维限流 + 限购名单”。",
            },
        ],
        "recommendations": [
            "【P0】静动分离：商品详情页静态化推至 CDN，仅库存状态通过轻量级多级缓存接口查询。",
            "【P0】独立拆分秒杀服务与库存预扣中心，利用“本地售罄标记 + Redis 分桶 Lua 原子扣减 + MQ 异步建单”抗住 50,000 QPS。",
            "【P1】通过事件驱动架构解耦优惠券、积分、风控与物流推单，全部采用幂等消费者异步处理。",
            "【P1】引入 Sentinel/Resilience4j 实施网关与服务级限流熔断，并配置大促前全链路压测与一键降级开关。",
        ],
    },
    "saas_ticket": {
        "detected_style": "边界模糊的早期单体（存在跨层与多租户安全隐患）",
        "executive_summary": (
            "该创业团队仅 6 人且要求 2 个月上线 MVP，选择单体起步在成本与交付节奏上是务实合理的。"
            "但当前目录结构暴露出三大致命架构坏味道：缺少统一租户安全拦截层、服务间直接跨库/跨模块耦合、以及进程内全表扫库定时任务，若不及时重构为“模块化单体 + 强租户隔离”，将面临严重的数据串库合规事故。"
        ),
        "mermaid_diagram": (
            "flowchart TD\n"
            "  T[\"多企业租户浏览器\"] --> GW[\"统一鉴权与 TenantContext 网关\"]\n"
            "  GW --> MONO[\"模块化单体应用 Core\"]\n"
            "  subgraph MONO[\"模块化单体内部边界\"]\n"
            "    M1[\"工单领域模块\"]\n"
            "    M2[\"知识库搜索模块\"]\n"
            "    M3[\"计费与租户管理模块\"]\n"
            "    M1 -.->|领域事件/接口| M3\n"
            "  end\n"
            "  MONO --> ORM[\"ORM 强制 TenantID 拦截器\"]\n"
            "  ORM --> DB[(\"MySQL 共享库 + 租户行级隔离\")]\n"
            "  MONO --> SCHED[\"分布式定时调度 + 索引扫描 SLA\"]"
        ),
        "quality_scores": [
            {
                "attribute": "性能",
                "score": 66,
                "level": "中等",
                "analysis": "200 家中小企业初期 QPS 较低，但进程内全表扫描 SLA 超时工单会随工单量增长迅速拖慢数据库。",
            },
            {
                "attribute": "可用性",
                "score": 62,
                "level": "中等",
                "analysis": "进程内定时任务无法在多实例部署下避免重复触发，缺少分布式锁与优雅容错机制。",
            },
            {
                "attribute": "可扩展性",
                "score": 55,
                "level": "中等",
                "analysis": "路由混杂与服务直接跨表访问导致模块间强耦合，未来客户增长后难以平滑拆分独立服务。",
            },
            {
                "attribute": "安全性",
                "score": 35,
                "level": "存在隐患",
                "analysis": "缺少统一租户鉴权中间件且部分核心表无 tenant_id，存在极高风险的越权访问与跨租户数据泄露隐患。",
            },
            {
                "attribute": "可维护性",
                "score": 50,
                "level": "存在隐患",
                "analysis": "routes.py 单文件堆积与跨模块直连数据表正滑向“大泥球（Big Ball of Mud）”反模式。",
            },
        ],
        "risks": [
            {
                "title": "多租户逻辑隔离缺失引发的数据串库风险",
                "severity": "高",
                "category": "安全合规",
                "description": "部分数据表缺少 `tenant_id` 且依赖开发者手工拼 SQL 条件，一旦遗漏 WHERE 条件即导致 A 企业看到 B 企业敏感工单。",
                "mitigation": "全表强制补齐 `tenant_id` 联合索引，在鉴权中间件注入 `TenantContext`，并在 ORM 数据访问层实现自动租户过滤拦截器（或 PostgreSQL RLS 行级安全）。",
            },
            {
                "title": "跨模块直连底层数据表形成“大泥球”耦合",
                "severity": "高",
                "category": "耦合度",
                "description": "`ticket_service` 直接读写 `billing_db` 与 `user_db`，破坏了模块封装边界，表结构一改引发大面积回归故障。",
                "mitigation": "重构为模块化单体（Modular Monolith）：禁止跨模块直接查表，仅允许通过清晰的模块 Service 接口或进程内领域事件交互。",
            },
            {
                "title": "进程内全表轮询定时任务不可水平扩展",
                "severity": "中",
                "category": "性能瓶颈",
                "description": "全表扫描超时工单效率极低；且一旦部署 2 个应用实例做高可用，定时任务会重复触发发送双倍告警。",
                "mitigation": "为 `(tenant_id, status, sla_deadline)` 建立复合索引，采用 Redis 分布式锁或轻量级任务队列（Celery/APScheduler+锁）调度。",
            },
        ],
        "recommendations": [
            "【P0 安全底线】立即落地统一 JWT + RBAC + TenantContext 中间件与 ORM 自动租户隔离拦截器，并编写跨租户越权自动化单测。",
            "【P0 结构治理】按业务域拆分路由与代码包（`tickets/`、`kb/`、`tenants/`、`billing/`），严禁跨模块直接导入 ORM Model。",
            "【P1 避免过度设计】坚持模块化单体，暂不引入微服务与 K8s，确保 6 人团队按期 2 个月交付 MVP。",
            "【P2 预留演进路径】对大客户预留“独立 Schema/独立库”数据源路由抽象，待后期签约大型政企客户时平滑升级。",
        ],
    },
}


DEMO_DECISION: dict[str, dict] = {
    "course_selection": {
        "recommended_option": "方案B：模块化单体 + Redis/MQ 异步削峰（推荐）",
        "decision_summary": (
            "综合用户赋予的高权重【性能 10、可用性 9、成本与交付 8】以及“5 人团队、3 台云主机、6 周工期”的刚性约束，"
            "全量微服务架构（方案C）会引入过高治理与运维成本导致延期风险；传统单体加读写分离（方案A）无法根治热点行锁与超卖。"
            "因此决策委员会一致推荐【方案B：模块化单体 + Redis Lua 原子预扣 + 消息队列异步落库】，以极低硬件和研发成本解决 99% 的高并发尖峰痛点。"
        ),
        "agent_opinions": [
            {
                "role": "首席架构师",
                "badge": "演进与结构",
                "stance": "强烈反对 5 人团队盲目拆分微服务，主张“业务模块化 + 热点链路事件驱动”。",
                "key_points": [
                    "选课系统除开课前 10 分钟外属于典型低频教务应用，采用模块化单体可保持代码清晰、联调极快。",
                    "将“高并发抢课预扣”抽象为独立事件流边界，既满足当前诉求又为未来拆分为独立服务留好接缝。",
                ],
                "concerns": ["必须建立严格的对账补偿机制，防止 Redis 宕机导致预扣名额与 MySQL 实际记录短暂不一致。"],
            },
            {
                "role": "性能与高可用专家",
                "badge": "并发与韧性",
                "stance": "核心原则是“不让 12,000 QPS 的写请求直接打穿关系型数据库”。",
                "key_points": [
                    "利用 Redis Lua 脚本单线程原子执行“防重选 + 查余量 + 扣名额”，单节点轻松支撑 50,000+ QPS。",
                    "配合 Nginx 令牌桶限流与消息队列削峰，将数据库写入平滑控制在 500 TPS 以内，彻底消除连接池雪崩。",
                ],
                "concerns": ["3 台服务器需做好资源隔离：2 台部署应用+Nginx，1 台重点保障 MySQL+Redis，并开启 AOF 持久化与从库热备。"],
            },
            {
                "role": "成本与交付评审官",
                "badge": "工期与 ROI",
                "stance": "6 周工期 + 5 人团队容错率极低，必须选择技术栈熟悉、零额外运维组件爆炸的方案。",
                "key_points": [
                    "方案B 仅需在现有 Spring Boot + MySQL 栈上增量引入 Redis 与 RabbitMQ/Redis Stream，开发量约 2.5 周，留足 2 周压测。",
                    "3 台 8C16G 云主机无需扩容即可平稳度过选课季，年度云成本几乎为零增量。",
                ],
                "concerns": ["若强行上微服务+注册中心+链路追踪，仅环境搭建与联调就会吃掉 3 周，必然逾期。"],
            },
        ],
        "candidates": [
            {
                "name": "方案A：传统单体 + MySQL 读写分离 + 悲观锁",
                "style": "分层单体架构",
                "overview": "保留现有单体代码，通过增加 MySQL 只读从库分担课程查询压力，写接口用数据库悲观锁或乐观锁控制超卖。",
                "pros": ["改造成本最低，2 周内可上线", "强一致性天然保证，无需考虑缓存同步"],
                "cons": ["热门课程写请求仍集中打向 MySQL 主库同一行，12,000 QPS 下必然超时雪崩", "无法解决同步通知阻塞问题"],
                "estimated_cost": "低",
                "complexity": "低",
                "fit_score": 56,
                "mermaid_diagram": (
                    "flowchart LR\n"
                    "  U[\"学生请求\"] --> APP[\"单体 Spring Boot\"]\n"
                    "  APP --> RDB[(\"MySQL 从库 读课程\")]\n"
                    "  APP --> WDB[(\"MySQL 主库 锁行写选课\")]"
                ),
            },
            {
                "name": "方案B：模块化单体 + Redis/MQ 异步削峰（推荐）",
                "style": "模块化单体 + 事件驱动（EDA）",
                "overview": "入口 Nginx 限流分流，课程余量预热进 Redis 并通过 Lua 原子预扣防超卖，校验通过后投递 MQ 由后台消费者幂等异步写库与发通知。",
                "pros": [
                    "轻松抗住 12,000+ QPS 瞬时尖峰，彻底根治超卖与连接池打满",
                    "契合 5 人团队与 3 台云主机预算，6 周内稳妥交付",
                    "异步解耦通知与审计，核心链路响应时间降至 30ms 以内",
                ],
                "cons": ["存在 1-2 秒最终一致性延迟，前端需增加排队结果轮询提示", "需额外开发 Redis-MySQL 异常对账脚本"],
                "estimated_cost": "低",
                "complexity": "中",
                "fit_score": 93,
                "mermaid_diagram": (
                    "flowchart LR\n"
                    "  U[\"学生请求\"] --> NGX[\"Nginx 限流\"]\n"
                    "  NGX --> APP[\"模块化单体集群\"]\n"
                    "  APP --> RDS[\"Redis Lua 原子预扣\"]\n"
                    "  RDS --> MQ[\"消息队列削峰\"]\n"
                    "  MQ --> DB[(\"MySQL 幂等落库\")]"
                ),
            },
            {
                "name": "方案C：全量微服务架构 + 分布式事务",
                "style": "微服务架构（Spring Cloud / K8s）",
                "overview": "拆分为用户、课程、选课、通知、教务 5 个独立微服务，引入网关、Nacos、Sentinel、Seata 分布式事务与 K8s 编排。",
                "pros": ["各子域完全独立扩缩容与故障隔离", "面向未来全校教务中台演进弹性最高"],
                "cons": ["5 人团队难以承受高昂的治理与联调开销，6 周工期极高概率延期", "3 台 8C16G 服务器部署全套中间件内存捉襟见肘"],
                "estimated_cost": "高",
                "complexity": "高",
                "fit_score": 62,
                "mermaid_diagram": (
                    "flowchart LR\n"
                    "  U[\"学生请求\"] --> GW[\"Spring Cloud Gateway\"]\n"
                    "  GW --> S1[\"选课服务\"]\n"
                    "  GW --> S2[\"课程服务\"]\n"
                    "  S1 --> MQ[\"Kafka\"]\n"
                    "  S1 --> N[\"Nacos/Sentinel/Seata\"]"
                ),
            },
        ],
        "atam_tradeoff_matrix": [
            {
                "quality_attribute": "性能（峰值吞吐）",
                "option_scores": {
                    "方案A：传统单体 + MySQL 读写分离 + 悲观锁": 42,
                    "方案B：模块化单体 + Redis/MQ 异步削峰（推荐）": 94,
                    "方案C：全量微服务架构 + 分布式事务": 86,
                },
                "sensitivity_point": "临界资源（课程余量）是否前移至内存原子扣减，是峰值吞吐量的核心敏感点。",
                "tradeoff_note": "方案B 以“1~2 秒最终一致性”换取了数量级的吞吐量提升；方案C 跨服务 RPC 反而增加额外网络延迟。",
            },
            {
                "quality_attribute": "可用性与容错",
                "option_scores": {
                    "方案A：传统单体 + MySQL 读写分离 + 悲观锁": 48,
                    "方案B：模块化单体 + Redis/MQ 异步削峰（推荐）": 88,
                    "方案C：全量微服务架构 + 分布式事务": 91,
                },
                "sensitivity_point": "队列削峰与入口限流阈值直接决定系统能否在 240 倍流量脉冲下存活。",
                "tradeoff_note": "方案C 隔离性略优，但在仅 3 台主机的物理限制下，过多微服务组件反而增加了自身故障面。",
            },
            {
                "quality_attribute": "可扩展性",
                "option_scores": {
                    "方案A：传统单体 + MySQL 读写分离 + 悲观锁": 50,
                    "方案B：模块化单体 + Redis/MQ 异步削峰（推荐）": 82,
                    "方案C：全量微服务架构 + 分布式事务": 95,
                },
                "sensitivity_point": "无状态应用层与消息消费者的水平扩容能力。",
                "tradeoff_note": "方案B 牺牲了单模块细粒度独立部署能力，换取架构简洁度，足以覆盖高校未来 5 年用户规模。",
            },
            {
                "quality_attribute": "数据一致性与安全",
                "option_scores": {
                    "方案A：传统单体 + MySQL 读写分离 + 悲观锁": 90,
                    "方案B：模块化单体 + Redis/MQ 异步削峰（推荐）": 87,
                    "方案C：全量微服务架构 + 分布式事务": 78,
                },
                "sensitivity_point": "Redis 原子脚本 + 数据库联合唯一索引 + 乐观锁三道防线决定是否发生超卖。",
                "tradeoff_note": "方案A 强一致但不可用；方案B 采用最终一致+对账兜底，在业务允许 2 秒延迟前提下收益最大。",
            },
            {
                "quality_attribute": "成本与 6 周交付确定性",
                "option_scores": {
                    "方案A：传统单体 + MySQL 读写分离 + 悲观锁": 92,
                    "方案B：模块化单体 + Redis/MQ 异步削峰（推荐）": 89,
                    "方案C：全量微服务架构 + 分布式事务": 35,
                },
                "sensitivity_point": "团队人数（5人）与基础设施规模（3台机器）对架构复杂度的硬约束。",
                "tradeoff_note": "方案C 的运维与研发成本远超项目预算，属于典型过度设计（Over-Engineering）。",
            },
        ],
        "adr_markdown": (
            "# ADR-001: 高校高并发在线选课系统核心架构选型\n\n"
            "- **状态 (Status)**：已采纳 (Accepted)\n"
            "- **决策日期 (Date)**：2026-12-09\n"
            "- **决策委员会**：ArchPilot 多智能体架构评审委员会（首席架构师 / 性能与高可用专家 / 成本与交付评审官）\n\n"
            "## 1. 背景与约束 (Context)\n"
            "高校 35,000 名学生在选课开放瞬间产生约 12,000 QPS 峰值流量，平时仅不足 50 QPS。"
            "现有单机单体直连 MySQL 架构频发连接池耗尽、页面白屏与热门课程超卖事故。"
            "项目硬约束为：5 人研发团队、3 台 8C16G 云主机、6 周交付周期，业务可接受选课结果 2 秒内异步确认。\n\n"
            "## 2. 备选方案 (Considered Options)\n"
            "1. **方案A：传统单体 + MySQL 读写分离 + 悲观锁** —— 改造成本低，但写热点依然集中于 MySQL 主库行锁，高并发下无法存活。\n"
            "2. **方案B：模块化单体 + Redis Lua 原子预扣 + MQ 异步削峰** —— 内存级原子扣减防超卖，队列平滑写库，契合小团队与有限预算。\n"
            "3. **方案C：全量微服务架构 + 分布式事务** —— 扩展性最强，但运维与治理成本过高，3 台主机与 6 周工期无法承受。\n\n"
            "## 3. 最终决策 (Decision)\n"
            "采用 **方案B：模块化单体 + Redis/MQ 异步削峰架构**：\n"
            "- **入口防护**：Nginx 实现静态页缓存、负载均衡与按学号令牌桶限流。\n"
            "- **原子预扣**：开课前预热热门课程容量至 Redis，通过 Lua 脚本原子完成防重复校验与名额预扣。\n"
            "- **异步削峰**：预扣成功后写入消息队列，消费者幂等落库（MySQL 联合唯一索引 + `remain > 0` 乐观锁兜底），并异步触发邮件/站内信通知。\n\n"
            "## 4. 权衡与后果 (Consequences)\n"
            "- **正向收益**：核心选课接口 P99 响应时间预计从 >8s 降至 <50ms；彻底消除超卖与数据库连接池雪崩；5 人团队可在 6 周内完成开发与全链路压测。\n"
            "- **负向代价与缓解措施**：\n"
            "  - 引入 1~2 秒最终一致性延迟 $\\to$ 前端改造为“排队中”态并自动短轮询确认结果。\n"
            "  - Redis 极端宕机可能造成缓存与库短暂偏差 $\\to$ 开启 Redis AOF 持久化并配套选课结束后自动化对账回补任务。\n"
        ),
    },
    "flash_sale": {
        "recommended_option": "方案B：独立秒杀隔离舱 + 多级缓存 + 事件驱动微服务（推荐）",
        "decision_summary": (
            "面对 50,000+ QPS 峰值与 99.95% SLA 要求，且团队具备 18 人 4 组与云原生弹性能力，"
            "不能继续在原有单体上修补，也不宜一次性把全站所有非核心后台都重构为重型微服务。"
            "推荐采用【绞杀者模式】：先将“秒杀热点链路”独立拆分为隔离舱集群，结合多级缓存、分桶预扣与 Kafka 事件驱动，实现高吞吐与故障零扩散。"
        ),
        "agent_opinions": [
            {
                "role": "首席架构师",
                "badge": "演进与结构",
                "stance": "采用绞杀者模式（Strangler Fig），优先剥离高并发秒杀与交易域，保留低频后台模块渐进演进。",
                "key_points": [
                    "按康威定律契合现有 4 个研发小组（商品、交易、营销、基础设施）的职责边界。",
                    "通过领域事件解耦营销优惠券与物流推单，杜绝分布式单体反模式。",
                ],
                "concerns": ["需要严格定义核心交易事件 Schema 版本，避免下游消费契约破坏。"],
            },
            {
                "role": "性能与高可用专家",
                "badge": "并发与韧性",
                "stance": "必须坚持“流量漏斗层层拦截”原则，把 99% 无效请求挡在数据库之前。",
                "key_points": [
                    "CDN 承接静态详情页 + 网关防刷限流 + 本地内存售罄标记 + Redis 分桶 Lua 扣减。",
                    "基于延迟消息队列与订单状态机 CAS 更新保障 15 分钟未支付自动释锁不资损。",
                ],
                "concerns": ["大促前必须进行生产等比影子库全链路压测，验证限流与降级阈值。"],
            },
            {
                "role": "成本与交付评审官",
                "badge": "工期与 ROI",
                "stance": "利用云原生 HPA 仅在大促窗口弹性扩容秒杀与订单集群，兼顾高 SLA 与成本可控。",
                "key_points": [
                    "相比全站彻底微服务重写，仅独立拆分热点秒杀链路可节省约 50% 研发人月。",
                    "大促结束后自动缩容无状态节点与只读副本，避免常态化高昂云账单。",
                ],
                "concerns": ["需设置云资源弹性扩容上限与预算告警，防止恶意刷流量触发自动扩容产生天价账单。"],
            },
        ],
        "candidates": [
            {
                "name": "方案A：原单体垂直升级 + Redis 缓存加速",
                "style": "单体扩容架构",
                "overview": "升级数据库高配实例并增加 Redis 缓存，不拆分秒杀服务，仅优化代码热点。",
                "pros": ["无跨服务治理成本，短期开发快"],
                "cons": ["单点故障波及全站，50,000 QPS 下极易拖垮主站正常交易", "4 组 18 人共用代码库发布冲突严重"],
                "estimated_cost": "中",
                "complexity": "低",
                "fit_score": 52,
                "mermaid_diagram": (
                    "flowchart LR\n"
                    "  U[\"大促流量\"] --> M[\"原单体集群\"]\n"
                    "  M --> R[\"Redis\"]\n"
                    "  M --> DB[(\"高配主从 MySQL\")]"
                ),
            },
            {
                "name": "方案B：独立秒杀隔离舱 + 多级缓存 + 事件驱动微服务（推荐）",
                "style": "核心域微服务 + 事件驱动（EDA）",
                "overview": "将秒杀、订单、营销拆分为独立核心服务，秒杀走 CDN+本地缓存+Redis分桶预扣+Kafka削峰，其他低频后台维持单体。",
                "pros": [
                    "舱壁隔离确保秒杀异常绝不连累主站常规购物",
                    "支撑 50,000+ QPS 且满足 99.95% 高可用 SLA",
                    "与 18 人 4 组组织架构高度对齐，投入产出比最优",
                ],
                "cons": ["需建设分布式链路追踪与幂等对账平台", "存在短暂异步建单延迟"],
                "estimated_cost": "中",
                "complexity": "中",
                "fit_score": 95,
                "mermaid_diagram": (
                    "flowchart LR\n"
                    "  U[\"50万抢购\"] --> CDN[\"CDN+网关风控\"]\n"
                    "  CDN --> SEC[\"独立秒杀舱\"]\n"
                    "  SEC --> RDS[\"本地缓存+Redis分桶\"]\n"
                    "  RDS --> MQ[\"Kafka+延迟队列\"]\n"
                    "  MQ --> ORD[\"订单服务\"]\n"
                    "  MQ --> MKT[\"营销与物流\"]"
                ),
            },
            {
                "name": "方案C：全站 Serverless + 全量细粒度微服务",
                "style": "Serverless + 微服务网格",
                "overview": "将平台全部 20+ 业务模块彻底重写为 FaaS/微服务 + Service Mesh。",
                "pros": ["极致按量弹性，理论吞吐无上限"],
                "cons": ["冷启动抖动影响秒杀 P99 延迟", "全站重写周期过长，赶不上双十一窗口"],
                "estimated_cost": "高",
                "complexity": "高",
                "fit_score": 68,
                "mermaid_diagram": (
                    "flowchart LR\n"
                    "  U[\"流量\"] --> MESH[\"Service Mesh\"]\n"
                    "  MESH --> F1[\"FaaS 秒杀\"]\n"
                    "  MESH --> F2[\"FaaS 订单\"]\n"
                    "  MESH --> F3[\"20+ 微服务\"]"
                ),
            },
        ],
        "atam_tradeoff_matrix": [
            {
                "quality_attribute": "性能（50k QPS 吞吐）",
                "option_scores": {
                    "方案A：原单体垂直升级 + Redis 缓存加速": 55,
                    "方案B：独立秒杀隔离舱 + 多级缓存 + 事件驱动微服务（推荐）": 96,
                    "方案C：全站 Serverless + 全量细粒度微服务": 84,
                },
                "sensitivity_point": "热点爆品 Key 分桶与本地内存售罄标记决定 Redis 是否成为新瓶颈。",
                "tradeoff_note": "方案C 的函数冷启动会拖慢秒杀瞬间首包响应，方案B 预热常驻集群性能最稳。",
            },
            {
                "quality_attribute": "可用性（SLA ≥ 99.95%）",
                "option_scores": {
                    "方案A：原单体垂直升级 + Redis 缓存加速": 45,
                    "方案B：独立秒杀隔离舱 + 多级缓存 + 事件驱动微服务（推荐）": 94,
                    "方案C：全站 Serverless + 全量细粒度微服务": 88,
                },
                "sensitivity_point": "秒杀流量是否与主站交易进行物理/实例级舱壁隔离。",
                "tradeoff_note": "方案B 以适度运维投入换取核心交易零连带雪崩。",
            },
            {
                "quality_attribute": "可扩展性",
                "option_scores": {
                    "方案A：原单体垂直升级 + Redis 缓存加速": 50,
                    "方案B：独立秒杀隔离舱 + 多级缓存 + 事件驱动微服务（推荐）": 92,
                    "方案C：全站 Serverless + 全量细粒度微服务": 96,
                },
                "sensitivity_point": "大促窗口弹性扩缩容速度与下游营销/物流服务的解耦程度。",
                "tradeoff_note": "方案B 在扩展性与可控性之间达成最佳平衡。",
            },
            {
                "quality_attribute": "安全与防超卖一致性",
                "option_scores": {
                    "方案A：原单体垂直升级 + Redis 缓存加速": 72,
                    "方案B：独立秒杀隔离舱 + 多级缓存 + 事件驱动微服务（推荐）": 93,
                    "方案C：全站 Serverless + 全量细粒度微服务": 85,
                },
                "sensitivity_point": "防刷风控前置与 15 分钟关单状态机幂等设计。",
                "tradeoff_note": "方案B 通过独立风控网关 + 延迟队列状态机实现防刷与零资损兼顾。",
            },
            {
                "quality_attribute": "成本与交付节奏",
                "option_scores": {
                    "方案A：原单体垂直升级 + Redis 缓存加速": 85,
                    "方案B：独立秒杀隔离舱 + 多级缓存 + 事件驱动微服务（推荐）": 84,
                    "方案C：全站 Serverless + 全量细粒度微服务": 42,
                },
                "sensitivity_point": "是否采用渐进式绞杀改造而非推倒重写。",
                "tradeoff_note": "方案B 聚焦大促核心链路，避免非核心重构拖慢上线进度。",
            },
        ],
        "adr_markdown": (
            "# ADR-002: 电商大促秒杀系统隔离与事件驱动架构决策\n\n"
            "- **状态 (Status)**：已采纳 (Accepted)\n"
            "- **决策日期 (Date)**：2026-12-09\n\n"
            "## 1. 背景 (Context)\n"
            "电商平台需支撑双十一 50,000+ QPS 秒杀流量与 99.95% SLA，同时解耦优惠券、积分、物流推单与 15 分钟未支付自动释锁。"
            "现有单体主库 CPU 已达 98%，具备 18 人 4 组研发力量与云原生弹性能力。\n\n"
            "## 2. 备选方案 (Considered Options)\n"
            "1. **方案A：原单体垂直升级** —— 无法做到故障隔离，存在拖垮全站风险。\n"
            "2. **方案B：独立秒杀隔离舱 + 多级缓存 + 事件驱动微服务** —— 聚焦核心域拆分与漏斗式削峰，兼顾高可用与交付周期。\n"
            "3. **方案C：全站 Serverless 重写** —— 冷启动抖动大且全站重构周期不可控。\n\n"
            "## 3. 最终决策 (Decision)\n"
            "采用 **方案B**：独立拆分秒杀服务与订单服务，构建“CDN 静态化 $\\to$ 网关防刷限流 $\\to$ 本地售罄缓存 $\\to$ Redis 分桶 Lua 原子预扣 $\\to$ Kafka 异步建单与延迟关单”五层防线。\n\n"
            "## 4. 后果 (Consequences)\n"
            "- **正面**：主站与秒杀故障彻底隔离；峰值吞吐提升 20 倍以上；4 个研发小组独立迭代发版。\n"
            "- **风险缓解**：引入 OpenTelemetry 全链路追踪与库存定时核对任务，保障分布式可观测性与账实一致。\n"
        ),
    },
    "saas_ticket": {
        "recommended_option": "方案A：模块化单体 + 共享库行级强租户隔离（推荐）",
        "decision_summary": (
            "针对 6 人创业团队、2 个月交付 MVP 且企业客户高度重视安全的约束（安全权重 10、成本与交付权重 10），"
            "微服务拆分与每客户独立数据库均会导致运维成本爆表与工期延误。"
            "推荐【方案A：模块化单体 + 共享库强租户隔离拦截器】，用最精简的架构把安全底线与代码边界牢牢守住，同时预留面向大客户的独立库数据源抽象。"
        ),
        "agent_opinions": [
            {
                "role": "首席架构师",
                "badge": "演进与结构",
                "stance": "6 人团队的最佳架构就是边界清晰的模块化单体（Modular Monolith），坚决拒绝过早微服务化。",
                "key_points": [
                    "将工单、知识库、计费、租户划为四个强内聚模块，禁止跨模块直接访问数据库表。",
                    "抽象数据源路由接口，当前默认走共享表 TenantID 隔离，未来大客户可无缝切换独立 Schema/库。",
                ],
                "concerns": ["需要通过架构守护测试（ArchUnit/Import-Linter）在 CI 阶段防止开发者再次写出跨模块耦合代码。"],
            },
            {
                "role": "性能与高可用专家",
                "badge": "并发与韧性",
                "stance": "200 家中小企业初期流量平稳，重点是消除全表扫描与定时任务单点/重复执行问题。",
                "key_points": [
                    "对 `(tenant_id, status, sla_deadline)` 建联合索引，并用分布式锁托管 SLA 提醒任务，支持双实例高可用。",
                    "工单全文检索可先用数据库全文索引或单节点 Meilisearch，无需过早引入重型 ES 集群。",
                ],
                "concerns": ["需防范单个大租户恶意导出海量报表拖慢共享数据库（Noisy Neighbor 问题），应对租户接口加配额限流。"],
            },
            {
                "role": "成本与交付评审官",
                "badge": "工期与 ROI",
                "stance": "2 个月签约首批付费客户是生死线，安全合规不能省，分布式基础设施能省则省。",
                "key_points": [
                    "单一代码库 + 单体部署使 6 名全栈工程师开发、联调、CI/CD 效率最大化。",
                    "共享库模式云数据库成本仅为“一租户一库”方案的 1/10，前期毛利率最高。",
                ],
                "concerns": ["一旦发生跨租户数据泄露会直接毁掉 B2B 品牌信誉，必须把 ORM 强制租户隔离作为第一周核心任务。"],
            },
        ],
        "candidates": [
            {
                "name": "方案A：模块化单体 + 共享库行级强租户隔离（推荐）",
                "style": "模块化单体架构（Modular Monolith）",
                "overview": "按领域严格划分内部模块，统一鉴权中间件注入 TenantContext，ORM 拦截器/PostgreSQL RLS 强制行级隔离，单仓库部署双实例。",
                "pros": [
                    "2 个月稳妥上线 MVP，6 人团队维护零心智负担",
                    "框架层强制租户隔离，杜绝手工漏写 tenant_id 导致的串库事故",
                    "基础设施成本极低，且保留向独立库/微服务平滑演进的边界",
                ],
                "cons": ["单个超大租户极端查询可能影响邻居（需租户级限流缓解）", "物理隔离要求极高的金融政企客户需额外扩展独立库模式"],
                "estimated_cost": "低",
                "complexity": "低",
                "fit_score": 94,
                "mermaid_diagram": (
                    "flowchart LR\n"
                    "  T[\"200+租户\"] --> GW[\"鉴权+TenantContext\"]\n"
                    "  GW --> MONO[\"模块化单体双实例\"]\n"
                    "  MONO --> RLS[\"ORM/RLS 强制租户拦截\"]\n"
                    "  RLS --> DB[(\"共享高可用数据库\")]"
                ),
            },
            {
                "name": "方案B：模块化单体 + 每租户独立数据库（Database-per-Tenant）",
                "style": "物理多库多租户架构",
                "overview": "应用层保持单体，但为每家入驻企业自动创建独立数据库实例或独立 Schema。",
                "pros": ["数据物理隔离级别最高，彻底消除邻居干扰，易于按租户单独备份恢复"],
                "cons": ["200+ 数据库连接池管理与 Schema 批量迁移升级运维极其痛苦", "云数据库费用与冷资源浪费成倍上升"],
                "estimated_cost": "高",
                "complexity": "中",
                "fit_score": 69,
                "mermaid_diagram": (
                    "flowchart LR\n"
                    "  T[\"200+租户\"] --> RT[\"动态数据源路由\"]\n"
                    "  RT --> DB1[(\"租户A库\")]\n"
                    "  RT --> DB2[(\"租户B库\")]\n"
                    "  RT --> DBN[(\"租户N库...\")]"
                ),
            },
            {
                "name": "方案C：多租户微服务集群架构",
                "style": "微服务架构",
                "overview": "将工单、知识库、通知、计费、租户中心拆为 5 个独立微服务，容器化编排部署。",
                "pros": ["各模块可独立扩缩容与独立技术栈演进"],
                "cons": ["6 人全栈团队被运维与跨服务联调拖垮，2 个月内无法交付 MVP", "初期流量完全用不到微服务扩展能力"],
                "estimated_cost": "高",
                "complexity": "高",
                "fit_score": 48,
                "mermaid_diagram": (
                    "flowchart LR\n"
                    "  T[\"租户\"] --> GW[\"微服务网关\"]\n"
                    "  GW --> S1[\"工单服务\"]\n"
                    "  GW --> S2[\"知识库服务\"]\n"
                    "  GW --> S3[\"计费与租户服务\"]"
                ),
            },
        ],
        "atam_tradeoff_matrix": [
            {
                "quality_attribute": "性能与邻居隔离",
                "option_scores": {
                    "方案A：模块化单体 + 共享库行级强租户隔离（推荐）": 80,
                    "方案B：模块化单体 + 每租户独立数据库（Database-per-Tenant）": 92,
                    "方案C：多租户微服务集群架构": 85,
                },
                "sensitivity_point": "共享库下是否存在租户级限流与复合索引，决定是否出现“吵闹邻居”效应。",
                "tradeoff_note": "方案A 用租户限流与索引优化补足共享库短板，换取极低运维复杂度。",
            },
            {
                "quality_attribute": "可用性",
                "option_scores": {
                    "方案A：模块化单体 + 共享库行级强租户隔离（推荐）": 86,
                    "方案B：模块化单体 + 每租户独立数据库（Database-per-Tenant）": 82,
                    "方案C：多租户微服务集群架构": 84,
                },
                "sensitivity_point": "双实例无状态部署与分布式锁调度 SLA 定时任务。",
                "tradeoff_note": "方案B 200+ 库 Schema 迁移期间失败面更大。",
            },
            {
                "quality_attribute": "可扩展性",
                "option_scores": {
                    "方案A：模块化单体 + 共享库行级强租户隔离（推荐）": 82,
                    "方案B：模块化单体 + 每租户独立数据库（Database-per-Tenant）": 75,
                    "方案C：多租户微服务集群架构": 94,
                },
                "sensitivity_point": "内部领域模块边界是否清晰（决定未来能否低成本拆分）。",
                "tradeoff_note": "方案A 采用演进式架构，先满足 0→1，未来按需拆分热点模块。",
            },
            {
                "quality_attribute": "多租户安全性",
                "option_scores": {
                    "方案A：模块化单体 + 共享库行级强租户隔离（推荐）": 90,
                    "方案B：模块化单体 + 每租户独立数据库（Database-per-Tenant）": 98,
                    "方案C：多租户微服务集群架构": 88,
                },
                "sensitivity_point": "租户过滤是否在框架/数据库底层强制自动注入，而非依赖业务代码手工编写。",
                "tradeoff_note": "方案A 借助 PostgreSQL RLS / ORM 拦截器 + 自动化越权测试达到高安全水准，避免一租户一库的运维灾难。",
            },
            {
                "quality_attribute": "成本与 2 个月交付确定性",
                "option_scores": {
                    "方案A：模块化单体 + 共享库行级强租户隔离（推荐）": 96,
                    "方案B：模块化单体 + 每租户独立数据库（Database-per-Tenant）": 64,
                    "方案C：多租户微服务集群架构": 38,
                },
                "sensitivity_point": "6 人创业团队的研发聚焦度与基础设施运维开销。",
                "tradeoff_note": "方案A 是唯一能确保 2 个月高质量交付 MVP 并维持高毛利的方案。",
            },
        ],
        "adr_markdown": (
            "# ADR-003: 多租户 SaaS 工单平台模块化单体与租户隔离决策\n\n"
            "- **状态 (Status)**：已采纳 (Accepted)\n"
            "- **决策日期 (Date)**：2026-12-09\n\n"
            "## 1. 背景 (Context)\n"
            "6 人创业团队需在 2 个月内上线服务 200+ 中小企业的多租户工单 SaaS 平台。现有原型存在跨模块直连表、部分表缺少 `tenant_id`、全表轮询定时任务等严重架构隐患。\n\n"
            "## 2. 备选方案 (Considered Options)\n"
            "1. **方案A：模块化单体 + 共享库行级强租户隔离** —— 交付快、成本低、安全由框架底层兜底。\n"
            "2. **方案B：每租户独立数据库** —— 隔离最高但 200+ 库迁移与连接池运维成本过高。\n"
            "3. **方案C：微服务架构** —— 过度设计，6 人团队无法在 2 个月交付。\n\n"
            "## 3. 最终决策 (Decision)\n"
            "采用 **方案A**：重构为领域边界清晰的模块化单体；全表补齐 `tenant_id` 并通过中间件 + ORM 强制拦截器（或数据库 RLS）自动隔离租户数据；定时 SLA 检查改为索引查询 + 分布式锁。\n\n"
            "## 4. 后果 (Consequences)\n"
            "- **正面**：按期 2 个月交付 MVP；从架构底层消除跨租户数据泄露风险；云成本极低。\n"
            "- **演进预留**：数据访问层抽象租户路由策略，未来签约大型政企客户时支持按租户配置独立库。\n"
        ),
    },
}


DEMO_EVAL: dict[str, dict] = {
    "course_selection": {
        "case_title": "高校高并发在线选课系统（35,000 学生 / 12,000 QPS）",
        "scenario_summary": "对比【通用大模型直接提问（Baseline）】与【ArchPilot（知识库RAG + 多智能体ATAM + ADR工作流）】在架构诊断与选型输出质量上的差异。",
        "baseline_excerpt": (
            "【通用大模型直出摘要】建议把选课系统升级为微服务架构，使用 Spring Cloud + Redis 缓存 + Kafka 消息队列，并做数据库分库分表和 Kubernetes 自动扩缩容来提升并发性能。"
            "（问题：未考虑“5人团队/3台机器/6周工期”约束，给出了过度设计的微服务方案；未识别行锁/超卖的乐观锁兜底细节；缺少可视化架构图、质量属性量化评分与规范 ADR 文档。）"
        ),
        "archpilot_excerpt": (
            "【ArchPilot 输出摘要】命中知识库 [STYLE-01/STYLE-03/TACTIC-03/ANTI-03]，经三位评审专家辩论后否决高风险微服务方案，"
            "推荐“模块化单体 + Redis Lua 原子预扣 + MQ 异步削峰”，自动生成 Mermaid 架构图、5 维质量属性雷达评分、ATAM 敏感点/权衡点矩阵与可直接入库的 ADR-001 文档。"
        ),
        "metrics": [
            {
                "metric": "质量属性覆盖度",
                "baseline_score": 62,
                "archpilot_score": 94,
                "gain": 32,
                "comment": "Baseline 偏重性能泛泛而谈；ArchPilot 系统性覆盖 ISO/IEC 25010 五维质量属性并量化评分。",
            },
            {
                "metric": "风险与反模式识别深度",
                "baseline_score": 58,
                "archpilot_score": 92,
                "gain": 34,
                "comment": "ArchPilot 依托知识库精准定位行锁竞争、非原子超卖、SPOF 与同步通知阻塞四大高危反模式。",
            },
            {
                "metric": "架构决策规范度 (ATAM/ADR)",
                "baseline_score": 45,
                "archpilot_score": 96,
                "gain": 51,
                "comment": "Baseline 仅给出单一笼统建议；ArchPilot 完整呈现多方案对比、ATAM 权衡矩阵与标准化 ADR。",
            },
            {
                "metric": "约束贴合与可落地性",
                "baseline_score": 52,
                "archpilot_score": 93,
                "gain": 41,
                "comment": "成本评审官角色有效拦截了“5人团队盲目上微服务/K8s”的过度设计陷阱，可直接指导 6 周排期。",
            },
        ],
        "time_comparison": {
            "人工完成（含调研、画图、ATAM 权衡与 ADR 编写）": "约 4 ~ 6 小时",
            "ArchPilot 辅助生成初稿 + 人工复核": "约 3 ~ 5 分钟（效率提升 > 95%）",
        },
        "conclusion": (
            "在高校高并发选课案例中，ArchPilot 综合得分达到 93.8 分，较通用大模型直接问答（54.3 分）提升 +39.5 分。"
            "引入本地架构知识库 RAG 与多角色成本/性能制衡机制后，显著抑制了大模型“逢并发必推微服务”的过度设计幻觉，并实现了架构图与 ADR 文档的一键标准化产出。"
        ),
    },
    "flash_sale": {
        "case_title": "电商大促秒杀与订单系统（50,000+ QPS / 99.95% SLA）",
        "scenario_summary": "评估在极高并发与多团队研发场景下，Baseline 与 ArchPilot 对舱壁隔离、热点 Key 分桶及超时关单一致性的覆盖能力。",
        "baseline_excerpt": (
            "【通用大模型直出摘要】推荐使用 Redis 扣库存、消息队列异步下单和限流熔断，注意做好数据库主从复制和分库分表。"
            "（问题：遗漏了秒杀链路与主站的舱壁隔离、超热爆品单 Key 分片倾斜以及 15 分钟延迟关单与支付回调并发资损问题。）"
        ),
        "archpilot_excerpt": (
            "【ArchPilot 输出摘要】命中 [STYLE-02/STYLE-03/TACTIC-01/TACTIC-02/TACTIC-03]，提出绞杀者模式拆分独立秒杀舱，"
            "给出本地售罄缓存 + Redis 分桶预扣 + 延迟队列状态机完整闭环，并量化对比单体扩容/独立秒杀舱/全站 Serverless 三套方案。"
        ),
        "metrics": [
            {
                "metric": "质量属性覆盖度",
                "baseline_score": 68,
                "archpilot_score": 95,
                "gain": 27,
                "comment": "ArchPilot 明确量化 SLA、吞吐、防刷安全与弹性成本四方博弈。",
            },
            {
                "metric": "风险与反模式识别深度",
                "baseline_score": 61,
                "archpilot_score": 94,
                "gain": 33,
                "comment": "精准指出全站连带雪崩、热点大 Key 倾斜与超时关单并发资损等生产级深坑。",
            },
            {
                "metric": "架构决策规范度 (ATAM/ADR)",
                "baseline_score": 48,
                "archpilot_score": 95,
                "gain": 47,
                "comment": "完整输出 ATAM 敏感点/权衡点分析表及标准 ADR-002 决策文档。",
            },
            {
                "metric": "约束贴合与可落地性",
                "baseline_score": 64,
                "archpilot_score": 92,
                "gain": 28,
                "comment": "结合 18 人 4 组组织架构（康威定律）给出务实的渐进式拆分路线。",
            },
        ],
        "time_comparison": {
            "人工完成（架构评审会议 + 方案对比 + ADR）": "约 1 ~ 2 人日",
            "ArchPilot 辅助生成初稿 + 专家审校": "约 5 分钟（效率提升 > 96%）",
        },
        "conclusion": (
            "在电商秒杀案例中，ArchPilot 综合得分 94.0 分，较 Baseline（60.3 分）提升 +33.7 分，"
            "在生产级极端边界风险（热点分桶、舱壁隔离、状态机幂等）识别上优势尤为突出。"
        ),
    },
    "saas_ticket": {
        "case_title": "中小企业多租户 SaaS 工单平台（6 人团队 / 2 个月 MVP）",
        "scenario_summary": "评估面对代码目录坏味道审查与多租户隔离选型时，Baseline 与 ArchPilot 的诊断精度与反过度设计能力。",
        "baseline_excerpt": (
            "【通用大模型直出摘要】建议整理目录结构，加上 tenant_id 字段，并可考虑使用微服务与独立数据库提升系统隔离性与扩展性。"
            "（问题：未指出 ORM 强制拦截器/RLS 兜底机制，未识别进程内轮询定时任务在多实例下的重复执行缺陷，且盲目提及微服务。）"
        ),
        "archpilot_excerpt": (
            "【ArchPilot 输出摘要】命中 [STYLE-01/TACTIC-04/ANTI-02]，精准定位跨模块直连表、租户串库高危漏洞与定时任务不可扩展缺陷，"
            "在安全与交付权重均为 10 的约束下坚定推荐“模块化单体 + 行级强隔离 + 演进数据源抽象”。"
        ),
        "metrics": [
            {
                "metric": "质量属性覆盖度",
                "baseline_score": 60,
                "archpilot_score": 92,
                "gain": 32,
                "comment": "精准抓住 B2B SaaS 最核心的多租户安全合规与可维护性短板。",
            },
            {
                "metric": "风险与反模式识别深度",
                "baseline_score": 54,
                "archpilot_score": 93,
                "gain": 39,
                "comment": "直击“大泥球跨表耦合”、“手工 tenant_id 漏写串库”与“多实例定时任务重发”三大隐患。",
            },
            {
                "metric": "架构决策规范度 (ATAM/ADR)",
                "baseline_score": 44,
                "archpilot_score": 95,
                "gain": 51,
                "comment": "清晰对比共享表、独立库、微服务三种多租户形态并生成标准 ADR-003。",
            },
            {
                "metric": "约束贴合与可落地性",
                "baseline_score": 56,
                "archpilot_score": 95,
                "gain": 39,
                "comment": "完美契合 6 人创业团队 2 个月上线 MVP 的现实约束，避免过早分布式化。",
            },
        ],
        "time_comparison": {
            "人工完成（代码结构审计 + 多租户选型论证）": "约 4 ~ 5 小时",
            "ArchPilot 辅助生成初稿 + 团队确认": "约 3 分钟（效率提升 > 95%）",
        },
        "conclusion": (
            "在多租户 SaaS 案例中，ArchPilot 综合得分 93.8 分，较 Baseline（53.5 分）提升 +40.3 分，"
            "证明了结构化知识库与多角色权重评审在小团队演进式架构决策中的高实用价值。"
        ),
    },
}
