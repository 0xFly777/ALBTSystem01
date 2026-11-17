# ALBTSystem V1.0.0 — CODEX_DEVELOPMENT.md

本文件是项目开发总约定。所有本地 Codex 会话必须先读取 `ALBTSystem_MASTER.md`、本文件和 `CODEX_START_TASKS.md`。

## 1. 基本工作纪律

1. 开始前检查 Git 状态、目录、环境和已有改动；不得覆盖用户工作。
2. 先拆任务、依赖和验收标准，再实施。
3. 小步开发，每个模块可运行、可测试。
4. 未真实运行的测试不得报告为通过。
5. 不伪造行情、账户、订单、模型调用或测试结果。
6. 不得将真实密钥、私钥、助记词或账户凭据写入代码、日志、测试快照或 Git。
7. 未获明确授权，不连接 Mainnet、不下真实订单、不进行资金操作。
8. Live 默认关闭；自动执行必须由后端授权和风控验证。
9. AI 不得绕过 Risk Gateway 下单。
10. 不得为了省模型成本而省略关键测试或安全审查。
11. 每次同步 GitHub 前，核查本次修改涉及的旧入口、文件、样式和依赖。确认已被替代且无引用后删除，验证正常入口和测试，再推送。用户文件和仍依赖的历史资料需保留。

12. 新增或改变用户可见功能、入口、操作步骤、限制或注意事项时，在同一提交中更新「系统管理 → 使用中心」的中英文分类与指南（`frontend/src/usageGuides.ts`）。按用户任务归类，保持分类卡片默认折叠，展开后提供实际可用的步骤和入口。同步清理过时说明，并验证分类展开、相关入口和步骤。

13. 每次完成开发后，在交付回复末尾附一条可直接复制的「下一步提示词」，与开发交接中的最近待办一致。

14. 每次提交影响产品设计、研究流程、板块能力、边界或最佳实践的改动时，在同一提交更新「使用中心 → 关于 ALBT」（`frontend/src/aboutAlbt.ts`）的中英文现状、最佳实践和后续方向，并新增带日期的用户可见更新记录。以实际交付与验证为依据，区分已实现、入口预留和计划；与 CHANGELOG 和开发交接核对。

15. 后续开发排期、验收与「下一步提示词」以 [EPIC-ROADMAP.md](docs/EPIC-ROADMAP.md) 的 Epic 编号、依赖、验收与已批准的后续顺序为准。开始前对照路线图和开发交接，交付时标明所属任务及尚未完成的原计划条目。

## 2. 子代理与模型自动调度

每个任务开始时，主代理评估复杂度、风险、可并行性和上下文规模，并在当前 Codex 环境实际支持的范围内选择子代理角色及模型。

复杂度路由：
- 低：文档、注释、简单 UI 文案、格式整理、常规测试样板。优先快速/低成本模型。
- 中：常规前后端功能、API、数据转换、一般调试。使用平衡型模型。
- 高：架构、复杂价格行为算法、异步并发、性能、数据库迁移、疑难故障。使用高推理模型。
- 高风险：交易执行、密钥、授权、风控、实盘安全。由高能力代理实现或复核，并由主代理最终审查。

可选角色：
- Architect：架构和接口
- Backend：Python/FastAPI/数据库
- Frontend：Vue/TypeScript/i18n
- Trading：交易引擎和交易所适配
- Price Action Research：阿布价格行为和案例研究
- AI/ML：模型、MCP、Agent、学习流程
- QA：测试与验收
- Security Reviewer：密钥、权限、风控
- Documentation：文档和指南

调度规则：
1. 小任务不必委派；协调成本高于收益时主代理直接做。
2. 先明确子任务输入、输出文件、接口、验收标准和禁止事项。
3. 只有互不依赖的任务并行。
4. 指定文件/模块所有者，避免多个代理同时改同一文件。
5. 子代理只获得最小必要上下文，不提供真实密钥。
6. 主代理必须审查 diff、运行测试、处理冲突。
7. 实现代理不得自我批准高风险变更，必须独立审查。
8. 模型名和能力以本机 Codex 实际可用选项为准；不可用时顺序执行并说明，不得编造模型路由。

每个子代理交付：摘要、文件清单、依赖、实际测试结果、风险、未解决事项、接口影响。

## 3. 本地运行规范

- 正式地址：`http://127.0.0.1:9058`
- 默认监听 `127.0.0.1`，禁止默认 `0.0.0.0`。
- API 前缀 `/api/v1`。
- 健康检查 `GET /api/v1/health`。
- 系统状态 `GET /api/v1/system/status`。
- 9058 被占用时报告占用进程和处理方式，不得静默换端口。
- 生产构建由 FastAPI 提供前端静态资源，实现单端口访问。
- 开发时 Vite 可用独立端口，但 API 代理至 9058，启动信息必须清楚。
- 本地 API 必须有会话令牌/访问控制，防止未授权调用。
- 新电脑从 Git clone 开始，由 Codex 检查环境、生成配置计划、创建虚拟环境、安装依赖、初始化数据库、运行测试并启动。
- 需要系统级安装或修改时先解释并等待用户确认。

## 4. 技术边界

- Frontend：Vue 3 + TypeScript + Vite
- UI：Ant Design Vue + Vue ProLayout，遵循 [图表与页面设计约定](docs/UI-DESIGN.md)
- Backend：Python + FastAPI
- i18n：Vue I18n
- Charts：Lightweight Charts
- Persistence：SQLite + DuckDB + Parquet
- Exchange：Hyperliquid SDK、CCXT（按需）
- Trading Engine：NautilusTrader（先做 PoC）
- AI：模型适配层、Agent 编排、MCP 工具服务
- Tests：pytest、Vitest、Playwright

不要求 Tauri、EXE 安装包或 Docker 作为个人本地运行前提。不要把所有业务写进一个文件。模块通过明确领域接口连接。

## 5. 建议目录

```text
ALBTSystem/
├── frontend/
│   └── src/
│       ├── app/
│       ├── components/
│       ├── pages/
│       ├── router/
│       ├── stores/
│       ├── i18n/zh-CN/
│       ├── i18n/en/
│       └── services/
├── backend/
│   └── app/
│       ├── api/
│       ├── config/
│       ├── services/
│       └── main.py
├── core/
│   ├── domain/
│   ├── market_data/
│   ├── price_action/
│   ├── strategies/
│   ├── backtesting/
│   ├── risk/
│   └── execution/
├── integrations/
│   ├── exchanges/
│   ├── brokers/
│   ├── ai_providers/
│   └── data_providers/
├── ai/
│   ├── agents/
│   ├── mcp/
│   ├── prompts/
│   └── tools/
├── scripts/
├── tests/
├── docs/
├── .env.example
├── .gitignore
├── pyproject.toml
├── package.json
└── README.md
```

目录可经 PoC 调整，但必须保留清晰模块边界。

## 6. 国际化

支持 `zh-CN` 与 `en`。所有 UI 文本使用 i18n key，不得硬编码。新增页面必须同时新增两种语言。切换即时生效。AI 输出语言默认跟随软件语言，可独立设置。建立缺失 key 检查与 UI smoke tests。

## 7. 安全与交易规范

- API 凭据使用操作系统凭据库或本机安全加密存储。
- `.env`、数据库、日志、备份、行情缓存、密钥文件必须加入 `.gitignore`。
- `.env.example` 只能放占位值。
- 所有订单经过 Risk Gateway。
- Paper/Testnet/Live 的账户、订单和执行适配器隔离。
- Live 默认关闭。
- Manual Approval 必须对每笔订单确认。
- Authorized Auto 绑定账户、策略版本、品种白名单、风险限制和有效期。
- AI 不得创建、延长或扩大实盘授权。
- 行情陈旧、风控不可用、订单状态不明时禁止新开仓。
- 重试下单前先查询交易所状态，并使用 client order ID 防止重复订单。
- Stop New Orders、Cancel Open Orders、Close Positions 是独立操作。
- 不申请提现权限。

## 8. 价格行为长期学习

价格行为引擎不设固定功能上限。必须支持形态扩展、案例归档、人工标注、规则/模型版本、实验、样本外验证、Paper/Shadow、审批和回滚。

收集成功、失败、无效和不确定案例。评估不能只看胜率，至少考虑净期望值、Profit Factor、最大回撤、样本量、置信区间、MFE/MAE、成本和样本外表现。

AI 可以提出新规则和训练实验，但不得直接修改生产规则或自动部署实盘。新版本必须经过测试、样本外验证、Paper/Shadow、人工批准；实盘权限单独授权。

## 9. 测试和交付

每项任务：
1. Inspect
2. Plan
3. Implement
4. Test
5. Review
6. Report

Python 使用类型标注和 pytest；前端使用 TypeScript strict、Vitest；关键流程用 Playwright。订单状态机、风险、价格行为、数据聚合必须有回归测试。

报告必须列出完成内容、修改文件、实际命令、测试结果、未完成项、风险和下一步。重要架构变化同步更新 MASTER 和 CHANGELOG。
