# codex-statusline

[English](README.md)

一个很小的本地 OpenAI Codex CLI 状态栏辅助工具。

![Codex statusline 展示会话名、模型、上下文、token 和限额](assets/codex-statusline-demo.png)

它会读取本机 Codex 状态，并输出一行紧凑的会话摘要，包括当前会话名、模型、token 用量、cached input token、缓存命中率、reasoning output token、上下文使用量，以及 5 小时 / 每周额度的重置时间。

```text
Fix checkout bug | gpt-5.5 high | tok 1.2M | in 1.1M | cache 930k/85% | out 42k | rsn 18k | ctx 63% | last 74k | 5h 14% reset 15:00 | week 50% reset 09:58
```

## 为什么做这个

Codex CLI 已经支持通过 `~/.codex/config.toml` 或 `/statusline` 命令配置内置 TUI 状态栏。这个原生状态栏最适合直接展示模型、会话标题、上下文使用量、总输入 / 输出 token，以及额度限制等内置字段。

`codex-statusline` 是对原生状态栏的补充。它会读取本地 Codex rollout 文件里已经存在、但不一定暴露为内置状态栏片段的细节，尤其是：

- cached input token
- cache 命中率
- reasoning output token
- 5 小时和每周额度的重置时间
- 可给 tmux、shell prompt、外部状态栏使用的 JSON 输出

## 安装

使用 `uv`：

```bash
uv tool install git+https://github.com/yanhui-channel/codex-statusline
```

使用 `pipx`：

```bash
pipx install git+https://github.com/yanhui-channel/codex-statusline
```

从本地源码安装：

```bash
python -m pip install -e .
```

## 使用

显示所有目录中最近更新的 Codex 会话：

```bash
codex-statusline --latest
```

显示当前目录最近更新的 Codex 会话：

```bash
codex-statusline
```

每 5 秒刷新一次：

```bash
codex-statusline --latest --watch 5
```

输出机器可读 JSON：

```bash
codex-statusline --latest --json
```

指定某个会话：

```bash
codex-statusline --thread-id 019ed43c-8dc3-7a52-8091-c8854f4aaf27
```

使用非默认的 Codex home：

```bash
CODEX_HOME=/path/to/.codex codex-statusline --latest
codex-statusline --codex-home /path/to/.codex --latest
```

## Codex 原生 TUI 状态栏

如果你想配置 Codex 底部原生状态栏，可以在 Codex 里使用 `/statusline`，或者把下面配置加到 `~/.codex/config.toml`：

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

## 数据来源

`codex-statusline` 只读取本地文件。它不会请求 OpenAI、GitHub 或任何其他网络服务。

它会读取：

- `~/.codex/state_*.sqlite`：会话元数据
- `~/.codex/session_index.jsonl`：会话名
- `~/.codex/sessions/**/rollout-*.jsonl`：最新的 `token_count` 事件

Codex 本地文件格式属于内部实现细节，未来版本可能变化。这个工具刻意保持很小，方便后续快速适配。

## 限制

- 这个工具不能把自定义文本直接注入 Codex TUI 底栏。Codex 当前只支持固定的一组内置状态栏片段。
- `--latest` 会选择本地最近更新的会话。如果你需要固定某个会话，请使用 `--thread-id`。
- 上下文使用量是根据 rollout 文件里最新的 token 统计事件和模型上下文窗口估算的。

## 开发

```bash
python -m pip install -e .
python -m unittest discover -s tests
```

## 许可证

MIT
