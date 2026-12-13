.PHONY: help install-git-hooks codex-commit claude-commit install-claude-codex-skills claude-codex-repo-find-hardware-invoices cron-install-rancher sync-dotfiles install-dotfiles

.DEFAULT_GOAL := help

CLAUDE_CONFIG_DIR ?= $(HOME)/.claude
linked_skill_targets := $(shell for skill in "$(CLAUDE_CONFIG_DIR)"/skills/codex-*; do \
	if [ -L "$$skill" ] && [ -f "$$skill/SKILL.md" ]; then \
		printf 'claude-%s\n' "$$(basename "$$skill")"; \
	fi; \
done)
claude_skill_targets := $(filter-out claude-codex-repo-find-hardware-invoices,$(linked_skill_targets))

help:
	@echo "Rancher helper targets"
	@echo ""
	@echo "  install-git-hooks  Configure repository git hooks"
	@echo "  codex-commit          Commit staged changes with Codex, and optionally push"
	@echo "  claude-commit         Commit staged changes with Claude, and optionally push"
	@echo "  install-claude-codex-skills  Link Codex skills into Claude Code"
	@echo "  claude-codex-repo-find-hardware-invoices  Find invoices and generate a Polish resale PDF for all servers (optional ARGS='...')"
	@echo "  claude-codex-<skill>  Run a linked skill in Claude Code (optional ARGS='...')"
	@$(foreach target,$(claude_skill_targets),printf '    %s\n' '$(target)';) :
	@echo "  cron-install-rancher  Install Rancher maintenance cron and logrotate"
	@echo "  sync-dotfiles         Copy this host's dotfiles from ~ into the repo and stage them"
	@echo "  install-dotfiles      Copy repo dotfiles into ~, backing up existing files"

install-git-hooks:
	git config core.hooksPath .githooks
	chmod +x .githooks/pre-commit
	@if bash .githooks/pre-commit --check-dependencies; then \
		ggshield auth login --method oob; \
	else \
		printf 'Install ggshield now? [y/N] '; \
		read -r answer; \
		case "$$answer" in \
			y|Y|yes|YES) \
				if ! command -v pipx >/dev/null 2>&1 && command -v sudo >/dev/null 2>&1 && command -v apt-get >/dev/null 2>&1; then \
					sudo apt-get install -y pipx; \
				fi; \
				if command -v pipx >/dev/null 2>&1; then \
					pipx install ggshield; \
				elif command -v sudo >/dev/null 2>&1; then \
					sudo python3 -m pip install --break-system-packages ggshield; \
				else \
					printf 'Unable to install ggshield: pipx and sudo are unavailable.\n' >&2; \
					exit 1; \
				fi; \
				bash .githooks/pre-commit --check-dependencies; \
				ggshield auth login --method oob; \
				;; \
			*) printf 'ggshield was not installed; secrets will not be verified for commits.\n' ;; \
			esac; \
	fi
	@echo "✓ Git hooks installed"

codex-commit:
	utilities/codex-commit.sh

# Same flow as codex-commit, with Claude Code writing the message and resolving pull conflicts.
claude-commit:
	utilities/claude-commit.sh

install-claude-codex-skills:
	python3 utilities/install-codex-skills-for-claude.py

claude-codex-repo-find-hardware-invoices:
	@servers=$$(python3 nas/ansible/skills/find-hardware-invoices/servers.py) || exit 1; \
	codex --search "Read and follow nas/ansible/skills/find-hardware-invoices/SKILL.md. Default scope: $$servers plus any additional physical servers in the inventory. Research used prices online and generate the private Polish resale PDF for every physical server even if Mail is unavailable. Report results per server."'$(if $(ARGS), $(subst ','"'"',$(ARGS)))'

.PHONY: $(claude_skill_targets)
ifneq ($(strip $(claude_skill_targets)),)
$(claude_skill_targets):
	CLAUDE_CONFIG_DIR="$(CLAUDE_CONFIG_DIR)" claude '/$(patsubst claude-%,%,$@)$(if $(ARGS), $(subst ','"'"',$(ARGS)))'
endif

cron-install-rancher:
	rancher/install-cron-rancher.sh

sync-dotfiles:
	utilities/sync-dotfiles.sh

install-dotfiles:
	utilities/install-dotfiles.sh
