.DEFAULT_GOAL := help
export JAVA_HOME := $(shell /usr/libexec/java_home -v 17)
PYTHON_BOOTSTRAP ?= python3.13
PYTHON := .venv/bin/python3
PYTHON_DEPS := .venv/.requirements-installed
.PHONY: help build test clean run run-local start restart stop status logs panel docker-up docker-down docker-logs docker-pg-shell docker-pg-backup docker-pg-backup-rotate install-pg-backup-cron install-pg-backup-logrotate login-gck photos-access check-mac codex-commit claude-commit bump-patch bump-minor

help:
	@printf "GCK · Opacka — Makefile targets\n"
	@printf "\n"
	@printf "  \033[1;94m%s\033[0m\n" "Application"
	@printf "    %-31s %s\n" "start" "Start PostgreSQL, build the app, and load it into the current user's launchd session"
	@printf "    %-31s %s\n" "restart" "Run all tests, start the app, and open the panel"
	@printf "    %-31s %s\n" "stop" "Unload the app from the current session"
	@printf "    %-31s %s\n" "status" "Show the process state and panel URL"
	@printf "    %-31s %s\n" "logs" "Follow run/gck.log"
	@printf "    %-31s %s\n" "panel" "Open the panel at http://127.0.0.1:8876/"
	@printf "    %-31s %s\n" "run-local" "Run in the foreground (after stopping the service)"
	@printf "    %-31s %s\n" "login-gck" "Check the GCK account in a separate Chrome window"
	@printf "    %-31s %s\n" "photos-access" "Ask macOS once for full Photos access for the archive app"
	@printf "\n"
	@printf "  \033[1;94m%s\033[0m\n" "Build and test"
	@printf "    %-31s %s\n" "build" "Build the OCR and archive tools and the Spring Boot jar"
	@printf "    %-31s %s\n" "check-mac" "Compile OCR, run adapter tests, check JXA and JS syntax, validate Compose"
	@printf "    %-31s %s\n" "test" "check-mac plus Kotlin tests and migrations on a temporary PostgreSQL"
	@printf "    %-31s %s\n" "clean" "Remove Gradle build output"
	@printf "\n"
	@printf "  \033[1;94m%s\033[0m\n" "Docker"
	@printf "    %-31s %s\n" "docker-up" "Start PostgreSQL from compose.yaml"
	@printf "    %-31s %s\n" "docker-down" "Stop PostgreSQL and keep the volume"
	@printf "    %-31s %s\n" "docker-logs" "Show PostgreSQL logs (follow mode)"
	@printf "    %-31s %s\n" "docker-pg-shell" "Open psql in the running PostgreSQL container"
	@printf "\n"
	@printf "  \033[1;94m%s\033[0m\n" "Backups"
	@printf "    %-31s %s\n" "docker-pg-backup" "Dump the database with photos to run/backup/gck.dump (checked before it replaces the last one)"
	@printf "    %-31s %s\n" "docker-pg-backup-rotate" "Backup plus logrotate history: 31 daily and 12 monthly copies (what cron runs)"
	@printf "    %-31s %s\n" "install-pg-backup-logrotate" "Write and check the logrotate configuration in run/backup (needs brew install logrotate)"
	@printf "    %-31s %s\n" "install-pg-backup-cron" "Install the daily 02:30 backup cron job (CRON_SCHEDULE='...', DRY_RUN=1 to only print)"
	@printf "\n"
	@printf "  \033[1;94m%s\033[0m\n" "Repository"
	@printf "    %-31s %s\n" "bump-patch" "Increment the patch of the x.y.z-SNAPSHOT version in build.gradle.kts"
	@printf "    %-31s %s\n" "bump-minor" "Increment the minor and reset the patch of the x.y.z-SNAPSHOT version"
	@printf "    %-31s %s\n" "codex-commit" "Commit staged changes with Codex, and optionally push"
	@printf "    %-31s %s\n" "claude-commit" "Commit staged changes with Claude, and optionally push"
	@printf "\n"
codex-commit:
	utilities/codex-commit.sh
claude-commit:
	utilities/claude-commit.sh
build/ocr: mac/ocr.swift
	@mkdir -p build
	swiftc -module-cache-path build/swift-cache $< -o $@
# PhotoKit grants Photos access to an app bundle, so the archive tool is a small signed app behind a wrapper.
build/GckArchive.app/Contents/MacOS/archive: mac/archive.swift mac/archive-Info.plist
	@mkdir -p build/GckArchive.app/Contents/MacOS
	swiftc -module-cache-path build/swift-cache mac/archive.swift -o $@
	cp mac/archive-Info.plist build/GckArchive.app/Contents/Info.plist
	codesign --force --sign - build/GckArchive.app
build/archive: build/GckArchive.app/Contents/MacOS/archive mac/archive.sh
	cp mac/archive.sh $@
	chmod +x $@
# Asks macOS once for full Photos access. Click "Allow Full Access" in the dialog.
photos-access: build/archive
	build/archive --verify "$$(grep '^ALBUM=' .env | cut -d= -f2-)" none; test $$? -ne 3
$(PYTHON_DEPS): mac/requirements.txt
	$(PYTHON_BOOTSTRAP) -m venv .venv
	$(PYTHON) -m pip install -r $<
	touch $@

check-mac: build/ocr build/archive $(PYTHON_DEPS)
	$(PYTHON) -B -m unittest discover -s mac
	for script in src/main/resources/static/*.js; do node --check "$$script" || exit 1; done
	node --test src/test/js/*.test.cjs
	@mkdir -p build
	osacompile -l JavaScript -o build/photos.scpt mac/photos.js
	docker compose config -q
test: check-mac
	./gradlew test
build: build/ocr build/archive $(PYTHON_DEPS)
	./gradlew bootJar
clean:
	./gradlew clean
docker-up:
	docker compose up -d --wait postgres
docker-down:
	docker compose down
docker-logs:
	docker compose logs -f postgres
docker-pg-shell:
	docker compose exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'
# Private dump with the photos in run/backup/gck.dump (checked before it replaces the previous one).
docker-pg-backup:
	bash mac/pg-backup.sh
# The backup plus logrotate history: 31 daily and 12 monthly copies. This is what the cron job runs.
docker-pg-backup-rotate: docker-pg-backup
	bash mac/pg-backup-rotate.sh
# Daily cron job for the backup (CRON_SCHEDULE='30 2 * * *' by default, DRY_RUN=1 only prints the crontab).
install-pg-backup-cron:
	bash mac/install-pg-backup-cron.sh
# Writes and checks the logrotate configuration for the backup history (needs: brew install logrotate).
install-pg-backup-logrotate:
	bash mac/install-pg-backup-logrotate.sh
run run-local: docker-up build
	"$(JAVA_HOME)/bin/java" -Duser.timezone=UTC -jar build/libs/gck.jar
start: docker-up build
	bash mac/agent.sh start
restart:
	$(MAKE) test && $(MAKE) start && $(MAKE) panel
stop status:
	bash mac/agent.sh $@
logs:
	tail -f run/gck.log
panel:
	open http://127.0.0.1:8876/
login-gck: $(PYTHON_DEPS)
	$(PYTHON) -B mac/draft.py --login

# Auto-bump patch for semantic snapshot versions, e.g. 0.1.0-SNAPSHOT -> 0.1.1-SNAPSHOT
bump-patch:
	@current=$$(perl -ne 'print $$1 if /^version\s*=\s*"([^"]+)"/' build.gradle.kts); \
	if echo "$$current" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+-SNAPSHOT$$'; then \
		major=$$(echo "$$current" | cut -d. -f1); \
		minor=$$(echo "$$current" | cut -d. -f2); \
		patch=$$(echo "$$current" | sed -E 's/^[0-9]+\.[0-9]+\.([0-9]+)-SNAPSHOT$$/\1/'); \
		next_patch=$$((patch + 1)); \
		next="$$major.$$minor.$$next_patch-SNAPSHOT"; \
		perl -i -pe "s/^version\s*=\s*\"[^\"]+\"/version = \"$$next\"/" build.gradle.kts; \
		echo "✓ Version set to $$next"; \
	else \
		echo "Current version '$$current' is not x.y.z-SNAPSHOT; cannot auto-bump patch"; \
		exit 1; \
	fi

# Auto-bump minor for semantic snapshot versions, e.g. 0.1.5-SNAPSHOT -> 0.2.0-SNAPSHOT
bump-minor:
	@current=$$(perl -ne 'print $$1 if /^version\s*=\s*"([^"]+)"/' build.gradle.kts); \
	if echo "$$current" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+-SNAPSHOT$$'; then \
		major=$$(echo "$$current" | cut -d. -f1); \
		minor=$$(echo "$$current" | cut -d. -f2); \
		next_minor=$$((minor + 1)); \
		next="$$major.$$next_minor.0-SNAPSHOT"; \
		perl -i -pe "s/^version\s*=\s*\"[^\"]+\"/version = \"$$next\"/" build.gradle.kts; \
		echo "✓ Version set to $$next"; \
	else \
		echo "Current version '$$current' is not x.y.z-SNAPSHOT; cannot auto-bump minor"; \
		exit 1; \
	fi
