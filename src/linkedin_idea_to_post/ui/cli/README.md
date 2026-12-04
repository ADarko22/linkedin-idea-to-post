# linkedin-idea-to-post - CLI (`li2p`)

Command-line interface for inspecting configuration, importing historical posts, browsing stored posts, and generating
LinkedIn post drafts.

## Requirements & Running

Requires Python `>=3.12,<3.14` and `uv` (or an installed `li2p` entry point).

```bash
# Installed via uv tool / pipx
li2p --help

# Or from a local repo checkout
uv run li2p --help
```

## Commands

| Command       | Description                                                                                               |
|---------------|-----------------------------------------------------------------------------------------------------------|
| `show-config` | Show the resolved config path and active application settings (API keys are always masked in CLI output). |
| `draft`       | Generate a LinkedIn draft from an input idea using retrieved voice/knowledge context and CrewAI. |
| `csv-import`  | Import historical posts from a LinkedIn export CSV (such as `Shares.csv`).                       |
| `list-posts`  | List posts stored in the local SQLite database (supports `--hashtag`, `--sort`, `--limit`).      |
| `insights`    | Show post counts grouped by hashtag (supports `--hashtag`, `--sort`, `--limit`, `--page`).       |

## Configuration

The CLI shares the same configuration resolution (`LI2P_CONFIG` → `./config.toml` → `APP_DIR / "config.toml"`),
`APP_DIR / "secrets.toml"` secret storage, and 12-factor `SECTION__FIELD` environment-variable precedence as the GUI.
See the root [README](../../../../README.md#configuration) for details.

## Examples

```bash
li2p show-config
li2p csv-import path/to/Shares.csv
li2p list-posts --hashtag python --sort asc -n 5 -I
li2p insights --sort desc --limit 20 --page 1
li2p draft "Why boring architectures beat over-engineered microservices" --commit
```
