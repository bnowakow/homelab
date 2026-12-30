.DEFAULT_GOAL := help
.PHONY: help upgrade restart logs install-cron delete-low-rated

COMPOSE := docker compose -f $(CURDIR)/compose.yaml
MAKEFILE_DIR = $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
DELETE_LOW_RATED := .claude/skills/delete-low-rated-movies/delete_low_rated.py
MAX_CRITIC_RATING ?= 60
APPLY ?=

help:
	@printf '\033[1;32mEmby and Nubile targets\033[0m\n\n'
	@printf '  \033[36m%-22s\033[0m %s\n' 'make upgrade' 'Check images and update Emby and Nubile' 'make restart' 'Recreate Emby and Nubile and wait until healthy' 'make logs' 'Follow logs (SERVICE=emby|nubile to filter)' 'make install-cron' 'Install daily updates at 04:30 (requires sudo)'
	@printf '  \033[36m%-22s\033[0m %s\n' 'make delete-low-rated' 'Preview deletion of low-rated movies and finished Whisparr downloads (APPLY=1 deletes, MAX_CRITIC_RATING=60; macOS)'

upgrade:
	./upgrade.sh

# Recreate rather than `docker compose restart`, so mounts and config are
# re-established from scratch; --wait fails if a media healthcheck fails.
restart:
	$(COMPOSE) up -d --force-recreate --wait --wait-timeout 120

# Follow the last 100 lines; SERVICE=emby or SERVICE=nubile limits output.
logs:
	$(COMPOSE) logs -f --tail=100 $(SERVICE)

install-cron:
	./install-cron.sh

# Uses the signed-in incognito Chrome tabs; see the skill's SKILL.md.
delete-low-rated:
	python3 -B "$(MAKEFILE_DIR)$(DELETE_LOW_RATED)" --max-rating "$(MAX_CRITIC_RATING)" $(if $(filter 1,$(APPLY)),--apply)
