.DEFAULT_GOAL := help
export JAVA_HOME := $(shell /usr/libexec/java_home -v 17)
PYTHON := ../../../cozadzban_non-public/.venv/bin/python3
.PHONY: help build test clean run run-local start restart stop status logs panel docker-up docker-down docker-logs docker-pg-shell docker-pg-backup login-gck photos-access check-mac codex-commit claude-commit

help:
	@echo 'make test | build | run-local | start | restart | stop | status | logs | panel | login-gck'
	@echo 'make docker-up | docker-down | docker-logs | docker-pg-shell | docker-pg-backup'
	@echo 'make codex-commit | claude-commit (commit staged homelab changes with Codex or Claude)'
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
check-mac: build/ocr build/archive
	$(PYTHON) -B -m unittest discover -s mac
	for script in src/main/resources/static/*.js; do node --check "$$script" || exit 1; done
	node --test src/test/js/*.test.cjs
	@mkdir -p build
	osacompile -l JavaScript -o build/photos.scpt mac/photos.js
	docker compose config -q
test: check-mac
	./gradlew test
build: build/ocr build/archive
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
docker-pg-backup:
	@umask 077; mkdir -p run; docker compose exec -T postgres sh -c 'pg_dump -Fc -U "$$POSTGRES_USER" "$$POSTGRES_DB"' > "run/gck-$$(TZ=Europe/Warsaw date +%Y%m%d-%H%M%S%z).dump"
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
login-gck:
	$(PYTHON) -B mac/draft.py --login
