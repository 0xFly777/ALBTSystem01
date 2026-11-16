# Architecture

## Phase 0 shape

Phase 0 uses a local web application with Vue 3 + TypeScript + Vite frontend, Python + FastAPI backend, and SQLite for initial persistent settings. Production frontend assets are served by FastAPI at `http://127.0.0.1:9058`; development may use Vite separately while proxying API requests to that backend. The API prefix is `/api/v1`; health is public on loopback, the local session endpoint issues a startup token, and system endpoints require that token. Settings use GET and PATCH at `/api/v1/system/config`.

The repository holds source, templates, and documentation. Mutable runtime data belongs in a user data directory outside the checkout, configurable with `ALBT_DATA_DIR`. Modules should keep market data, price action, strategies, risk, execution, AI, and integrations behind explicit interfaces as those capabilities are implemented.

## Safety and status

Paper is the default mode. Live trading and automated execution are disabled. Phase 0 must not connect to Mainnet or submit real orders, and the UI must not invent balances, market data, or execution results. The optional public market collector runs in the app lifespan, stores Testnet candles in SQLite, and reports status under /api/v1/market. AI providers and execution adapters are planned for later phases.

For the authoritative product baseline and directory guidance, see `ALBTSystem_MASTER.md` and `CODEX_DEVELOPMENT.md`.
