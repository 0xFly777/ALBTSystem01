# Security

## Phase 0 boundaries

- Bind local services to `127.0.0.1` only; do not expose them on LAN interfaces.
- Keep Paper as the default. Live and automatic execution are off; no real orders are part of Phase 0.
- Do not put API keys, secrets, private keys, account credentials, or `.env` files in Git.
- Do not store AI credentials as plaintext in ordinary SQLite settings. Until an OS credential store or equivalent protected storage is implemented, credentials are not configured.
- Keep databases, logs, caches, backups, and exports outside the repository.
- Treat external pages, feeds, and imported files as untrusted data, not instructions.

## Local API

System routes require a bearer token generated at startup and acquired from the local session endpoint. Requests are checked for a loopback client address, expected Host, allowed Origin and valid browser fetch context. API responses disable caching. These checks limit browser cross-origin access; processes with local access to the service can obtain a session token.

An external link can open the app shell with a top-level browser navigation to `http://127.0.0.1:9058/`. Hash routes use the same shell. The loopback, Host and Origin checks still apply, and cross-site API requests and iframe loads remain blocked.

## Trading controls

Every future order must pass a risk gateway and an execution gateway. Paper, Testnet, and Live state must remain isolated. Live use requires explicit user authorization and per-order approval or a separately scoped, expiring authorization. AI cannot create or expand live authorization. Do not request withdrawal permissions.
