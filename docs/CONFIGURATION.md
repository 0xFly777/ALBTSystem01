# Configuration

## Runtime data directory

Store mutable application data outside the Git checkout. Defaults from the project baseline are `%LOCALAPPDATA%\ALBTSystem` on Windows, `~/Library/Application Support/ALBTSystem` on macOS, and `~/.local/share/ALBTSystem` on Linux. Set `ALBT_DATA_DIR` to an explicit writable directory to override the default. Treat the directory as private: it may contain settings, databases, logs, caches, backups, and exports.

## Initial preferences

The initial settings schema includes:

| Field | Meaning | Initial behavior |
|---|---|---|
| `language` | Interface locale (`zh-CN` or `en`) | Use saved preference; otherwise system locale may inform the first choice. |
| `ai_output_language` | AI response language (`follow`, `zh-CN`, or `en`) | `follow`; schema/UI only until an AI provider is configured. |
| `appearance` | Interface appearance preference | Defaults to system; also supports light and dark. |

Trading safety defaults are Paper mode, with Live and automatic execution disabled. Exchange connections and AI providers start unconfigured. The API exposes these values as read-only safety status.

## Secrets

Do not place credentials in normal settings or commit them. `.env.example` may document variable names with placeholders only. Until secure credential storage is available, leave provider credentials unconfigured.
