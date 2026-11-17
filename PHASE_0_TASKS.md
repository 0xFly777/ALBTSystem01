# ALBTSystem V1.0.0 — PHASE_0_TASKS.md

目标：在当前 Windows 开发电脑建立可运行的 ALBTSystem 本地 Web 应用骨架，并确保新电脑 clone 仓库后可由 Codex 重复配置。

正式访问地址：`http://127.0.0.1:9058`

## 1. Phase 0 范围

必须完成：
- 环境检查与报告。
- Git 仓库结构。
- Vue 3 + TypeScript + Vite 前端。
- Python + FastAPI 后端。
- SQLite 初始化。
- 简体中文 / English 切换。
- 设置中心第一版可保存配置。
- 本地服务固定监听 127.0.0.1:9058。
- 健康检查与系统状态 API。
- Paper 默认、Live 和自动执行关闭。
- README 与启动脚本。
- 基础自动化测试。

本阶段不接入真实 Mainnet、不提交真实订单、不伪造行情和账户信息。

## 2. 环境检查

Codex 先只读检查：
- 操作系统与架构
- Git
- Python 与 venv
- Node.js 与 npm/pnpm
- 可用磁盘空间
- 现有仓库状态
- 9058 端口是否被占用

不要擅自卸载或升级系统软件。缺少依赖时，提供官方来源、用途、版本和影响，等待用户确认后再安装。

## 3. 初始化仓库

建立 MASTER 指定的模块目录。先创建真正需要的文件，不要生成大量无用空模块。建立：
- `.gitignore`
- `.env.example`
- `README.md`
- `CHANGELOG.md`
- `docs/ARCHITECTURE.md`
- `docs/SECURITY.md`
- `docs/CONFIGURATION.md`

`.gitignore` 排除 `.env`、venv、node_modules、数据库、日志、行情缓存、备份、导出文件、凭据和本地配置。

## 4. 后端

建立 FastAPI 服务：
- `GET /api/v1/health`
- `GET /api/v1/system/info`
- `GET /api/v1/system/status`
- `GET /api/v1/system/config`（绝不返回密钥）

要求：
- 默认 host `127.0.0.1`
- 默认 port `9058`
- 启动前检查端口占用；占用时清晰报错，不静默改端口。
- 结构化日志与统一异常响应。
- 本地 API 访问控制设计。
- SQLite 建立 app_settings、system_events、migration_history 最小表。
- 用户数据放仓库外的数据目录，可由 `ALBT_DATA_DIR` 覆盖。

## 5. 前端

建立 Vue 3 + TypeScript + Vite：
- Dashboard
- Market Terminal（明确标注未接入实时数据）
- Abu Price Action（明确标注开发中）
- AI Intelligence（明确标注未配置模型）
- Strategy Center
- Backtest Center
- Trading Center
- Risk Center
- Research Lab / 研究实验室
- System Settings

生产构建由 FastAPI 同源提供，浏览器访问 `http://127.0.0.1:9058`。开发时 Vite 可用独立端口，代理 API 到 9058。

不得显示伪造余额、实时行情、交易结果或 Agent 运行状态。

## 6. 双语

- 建立 `zh-CN` 与 `en` 资源。
- 首次启动选择语言；无保存偏好时可参考系统语言。
- 设置中心即时切换。
- 所有可见 UI 文本使用 i18n key。
- 建立语言 key 完整性测试。
- AI 输出语言配置先完成 schema/UI，不要求此阶段调用 LLM。

## 7. 设置中心第一版

页面包含：
1. Language
2. AI Providers
3. AI Agents
4. Market Data
5. Exchanges & Accounts
6. Trading Modes
7. Risk Limits
8. Notifications
9. Storage & Backup
10. Appearance
11. Diagnostics

配置能持久化。AI API Key 不得明文存入普通 SQLite 配置；先建立安全凭据接口或明确标注尚未实现。

## 8. 默认安全状态

- mode = PAPER
- live_enabled = false
- auto_execution_enabled = false
- exchange_connections = empty
- ai_provider = not_configured
- credentials = not_configured

## 9. 测试

至少执行：
- FastAPI health 测试
- SQLite 初始化/读写
- 前端类型检查与构建
- zh-CN/en 切换
- i18n key 完整性
- 设置持久化
- 默认 Paper / Live disabled
- 9058 端口监听地址检查
- `.gitignore` 敏感文件排除检查

## 10. Phase 0 验收

- [ ] 新 clone 仓库后可按 README 配置。
- [ ] `http://127.0.0.1:9058` 可打开。
- [ ] 服务仅监听 loopback。
- [ ] 9058 被占用时有明确错误。
- [ ] FastAPI 健康检查成功。
- [ ] SQLite 可持久化。
- [ ] 中英文即时切换。
- [ ] 设置可保存。
- [ ] 默认 Paper。
- [ ] Live/自动执行关闭。
- [ ] 无真实凭据进入 Git。
- [ ] 测试真实通过。
- [ ] README 包含另一台电脑的配置与启动步骤。
