# codex-statusline

[中文说明](README.zh-CN.md)

A tiny local statusline helper for OpenAI Codex CLI sessions.

![Codex statusline showing session name, model, context usage, token usage, and limits](assets/codex-statusline-demo.png)

It reads your local Codex state and prints a compact one-line summary with the current thread title, model, token usage, cached input tokens, cache hit rate, reasoning output tokens, context usage, and rate-limit reset times.

```text
Fix checkout bug | gpt-5.5 high | tok 1.2M | in 1.1M | cache 930k/85% | out 42k | rsn 18k | ctx 63% | last 74k | 5h 14% reset 15:00 | week 50% reset 09:58
```

## Why

Codex CLI already supports a built-in TUI status line through `~/.codex/config.toml` or the `/statusline` command. That built-in status line is the best way to show native fields such as model, thread title, context usage, total input/output tokens, and rate limits inside the Codex TUI.

This tool complements the native status line by exposing details that are available in local Codex rollout files but are not always available as built-in status-line segments, especially:

- cached input tokens
- cache hit percentage
- reasoning output tokens
- reset time for the 5-hour and weekly buckets
- JSON output for tmux, shell prompts, or external status bars

## Install

With `uv`:

```bash
uv tool install git+https://github.com/yanhui-channel/codex-statusline
```

With `pipx`:

```bash
pipx install git+https://github.com/yanhui-channel/codex-statusline
```

From a local checkout:

```bash
python -m pip install -e .
```

## Usage

Show the latest Codex thread across all directories:

```bash
codex-statusline --latest
```

Show the latest Codex thread for the current directory:

```bash
codex-statusline
```

Refresh every five seconds:

```bash
codex-statusline --latest --watch 5
```

Print machine-readable JSON:

```bash
codex-statusline --latest --json
```

Select a specific thread:

```bash
codex-statusline --thread-id 019ed43c-8dc3-7a52-8091-c8854f4aaf27
```

Use a non-default Codex home:

```bash
CODEX_HOME=/path/to/.codex codex-statusline --latest
codex-statusline --codex-home /path/to/.codex --latest
```

## Native Codex TUI status line

For the built-in Codex footer, use `/statusline` inside Codex or add this to `~/.codex/config.toml`:

```toml
[tui]
status_line = [
    "thread-title",
    "model-with-reasoning",
    "context-used",
    "used-tokens",
    "total-input-tokens",
    "total-output-tokens",
    "five-hour-limit",
    "weekly-limit",
    "current-dir",
    "git-branch",
]
```

## Data sources

`codex-statusline` is local-only. It does not call OpenAI, GitHub, or any other network service.

It reads:

- `~/.codex/state_*.sqlite` for thread metadata
- `~/.codex/session_index.jsonl` for thread names
- `~/.codex/sessions/**/rollout-*.jsonl` for the latest `token_count` event

The exact Codex local file formats are internal implementation details and may change across Codex releases. This tool is intentionally small so it can be adjusted quickly.

## Limitations

- The tool cannot inject custom text directly into the Codex TUI footer. Codex currently supports a fixed list of built-in status-line segment identifiers.
- `--latest` selects the most recently updated local thread. If you need a specific session, use `--thread-id`.
- Context usage is estimated from the latest token-count event and model context window in the rollout file.

## Development

```bash
python -m pip install -e .
python -m unittest discover -s tests
```

## License

MIT
