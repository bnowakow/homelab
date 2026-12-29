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

# Makefiles and terminal help

- For new or edited Makefiles, make `help` the default with `.DEFAULT_GOAL := help` and declare command targets as `.PHONY`. Running `make` or `make help` only displays help; it must not start services, agents, deployments or maintenance tasks.
- Keep service-specific commands in the nearest service Makefile and repository-wide commands in the root Makefile. Keep the corresponding help entries current, with a short description of each command and its supported variables. Preserve variable overrides with `?=` where appropriate and use `$(MAKE)` for recursive calls so options, variables, dry runs and parallel execution keep working.
- Use one help palette: bold green titles (`1;32`, as in `proxmox/emby/Makefile`), bold blue section headings (`1;94`, as in `taerar/gck/Makefile`), cyan command names (`36`), and plain descriptions. Reset formatting (`0`) after every highlighted span and align columns before adding ANSI escapes. In shell recipes, use `printf` for ANSI output.
- For new or edited color helpers, default to `COLOR=auto`: enable colors only for a terminal, except when `TERM=dumb`. Support `COLOR=always` to force colors and `COLOR=never` to disable them. The presence of `NO_COLOR` takes precedence and disables colors. Automatic output to pipes and files, and all machine-readable target lists, must contain no ANSI escapes.
- Quote directory, interpreter and script paths, including paths expanded from Make variables. Resolve paths relative to the repository or Makefile instead of hard-coding a checkout or mount point. Do not pass full paths containing spaces to Make list functions such as `notdir` or `wildcard`; use a quoted shell operation or a relative lookup instead.
- Verify changed targets from their intended working directories and from a checkout path containing spaces. Use dry runs and stub agents or services for checks; testing help or dispatch must not trigger real sends, publications, deployments or maintenance. Check help both in a terminal and through a pipe.
