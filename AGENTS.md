# Agent interaction

- Ask questions that need user input with the ncurses `dialog` utility by
  default. Use appropriate dialog widgets such as `--yesno`, `--menu`, or
  `--inputbox` instead of plain terminal prompts.
- If `dialog` is unavailable or no interactive terminal is available, use a
  clear fallback that preserves safe defaults and does not treat silence as
  approval.

After modifying any Zabbix script, run `sudo ./zabbix/update-zabbix-metadata.sh` from the homelab repository root on the host where you made the change.

# Codex reasoning effort

Never run the Codex CLI with the default `xhigh` effort from `~/.codex/config.toml`: not from a terminal, a skill, a Makefile or a script. Every `codex` call (`codex exec` too) sets the effort explicitly, e.g. `codex exec -c model_reasoning_effort=low ...`. The default is `low`; `CODEX_EFFORT=low|medium|high` changes it, and `xhigh` is not allowed.
