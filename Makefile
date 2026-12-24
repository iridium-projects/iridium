.PHONY: help publish-local test clean new-component new-extension new-demo new-template new-devtool

PROJECTS := \
	core/iridium-gradle \
	core/forgery \
	core/iridium-framework \
	components/iridium-web-undertow \
	components/iridium-json-avaje \
	core/iridium-devtools \
	components/iridium-xml-jackson \
	components/iridium-netty-websocket \
	extensions/iridium-openapi \
	extensions/iridium-actuator

GRADLE_ARGS ?=

help:
	@echo "Build targets:"
	@echo "  make publish-local                  Publish all projects to Maven Local in dependency order"
	@echo "  make publish-local PROJECTS='...'   Publish only the specified projects"
	@echo "  make publish-<path>                 Publish a single project (e.g. make publish-core/iridium-framework)"
	@echo "  make test                           Run tests across all projects"
	@echo "  make clean                          Clean all projects"
	@echo ""
	@echo "Scaffolding targets:"
	@echo "  make new-component NAME=<name> [SLOT=web-server]"
	@echo "                                      Create a new component in components/<name>"
	@echo "  make new-extension NAME=<name>      Create a new extension in extensions/<name>"
	@echo "  make new-demo NAME=<name>           Create a new demo app in demos/<name>"
	@echo "  make new-template NAME=<name> [BASE=extension|component|project]"
	@echo "                                      Create a new template in templates/<name>"
	@echo "  make new-devtool NAME=<name>        Create a new subproject in core/iridium-devtools/<name>"
	@echo ""
	@echo "Projects (in order):"
	@for p in $(PROJECTS); do echo "  - $$p"; done

publish-local:
	@set -e; \
	for project in $(PROJECTS); do \
		if [ ! -f "$$project/gradlew" ]; then \
			echo "==> Skipping $$project (no gradlew)"; \
			continue; \
		fi; \
		echo "==> Publishing $$project to Maven Local..."; \
		(cd "$$project" && ./gradlew publishToMavenLocal $(GRADLE_ARGS)); \
	done; \
	echo "==> Published all projects to Maven Local."

publish-%:
	@set -e; \
	if [ ! -f "$*/gradlew" ]; then \
		echo "Project '$*' not found or has no gradlew" >&2; \
		exit 1; \
	fi; \
	echo "==> Publishing $* to Maven Local..."; \
	(cd "$*" && ./gradlew publishToMavenLocal $(GRADLE_ARGS))

test:
	@set -e; \
	for project in $(PROJECTS); do \
		if [ ! -f "$$project/gradlew" ]; then continue; fi; \
		echo "==> Testing $$project..."; \
		(cd "$$project" && ./gradlew test $(GRADLE_ARGS)); \
	done

clean:
	@set -e; \
	for project in $(PROJECTS); do \
		if [ ! -f "$$project/gradlew" ]; then continue; fi; \
		echo "==> Cleaning $$project..."; \
		(cd "$$project" && ./gradlew clean $(GRADLE_ARGS)); \
	done

new-component:
	@./scripts/new-project.sh component "$(NAME)" "$(SLOT)"

new-extension:
	@./scripts/new-project.sh extension "$(NAME)"

new-demo:
	@./scripts/new-project.sh demo "$(NAME)"

new-template:
	@./scripts/new-project.sh template "$(NAME)" "$(BASE)"

new-devtool:
	@./scripts/new-project.sh devtool "$(NAME)"
