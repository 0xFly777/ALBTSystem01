# ALBTSystem

ALBTSystem is a local-first workspace for multi-market trading research. The application provides Hyperliquid Testnet charts, historical replay and price action research.

For current progress, pending verification and the next development task, see the [development handoff](docs/DEVELOPMENT-STATUS.md).

See the [original E00–E16 roadmap](docs/EPIC-ROADMAP.md) for the Epic, task, dependency and acceptance baseline.

## Requirements

Use PowerShell 7 on Windows, Git, CPython 3.13.x, Node.js 24.18, and npm 11.16. `scripts/setup.ps1` creates `.venv` when needed, installs the locked backend requirements and frontend npm dependencies, and builds the frontend. It does not install system software.

## Clone and start

```powershell
git clone https://github.com/0xFly777/ALBTSystem01.git ALBTSystem
cd ALBTSystem
.\scripts\setup.ps1
.\scripts\check.ps1
.\scripts\start.ps1
```

Open [http://127.0.0.1:9058](http://127.0.0.1:9058). The FastAPI service runs through Uvicorn on `127.0.0.1:9058`; it checks port availability first and exits with an error if the port is occupied. Press Ctrl+C to stop the foreground server, or run `.\scripts\stop.ps1` from another PowerShell window; the stop script verifies that the listener belongs to this checkout before stopping it. `scripts/check.ps1` runs backend pytest, frontend typecheck/tests/build, then checks ignored-path examples.

The canonical project decisions are in [ALBTSystem_MASTER.md](ALBTSystem_MASTER.md), [CODEX_DEVELOPMENT.md](CODEX_DEVELOPMENT.md), and [PHASE_0_TASKS.md](PHASE_0_TASKS.md). See [docs/CONFIGURATION.md](docs/CONFIGURATION.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and [docs/SECURITY.md](docs/SECURITY.md).

For tutorials and operating notes, open **System → Usage Center** in the app.

## Data and safety

Runtime data belongs outside the clone. `ALBT_DATA_DIR` may override the platform user-data default; see configuration docs. Never commit `.env`, credentials, databases, logs, backups, or market data. Default trading mode is Paper; Live and automatic execution remain disabled. No real orders are in scope for Phase 0.

## Market data and trading

System Settings saves the interface language, AI response language, and appearance to SQLite. Other settings display the current availability or configuration status. For public Hyperliquid Testnet market data, start with `-MarketData`. See [market data operation and APIs](docs/MARKET-DATA.md) and the [chart workspace plan](docs/CHART-WORKSPACE.md). Trading execution, model calls, and backtests are not active.
