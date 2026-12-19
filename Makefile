.PHONY: help publish-local test clean

PROJECTS := \
	core/iridium-gradle \
	core/forgery \
	core/iridium-framework \
	components/iridium-web-undertow \
	components/iridium-json-avaje \
	core/iridium-devtools \
	components/iridium-xml-jackson \
	extensions/iridium-openapi \
	extensions/iridium-actuator

GRADLE_ARGS ?=

help:
	@echo "Targets:"
	@echo "  make publish-local                  Publish all projects to Maven Local in dependency order"
	@echo "  make publish-local PROJECTS='...'   Publish only the specified projects"
	@echo "  make publish-<path>                 Publish a single project (e.g. make publish-core/iridium-framework)"
	@echo "  make test                           Run tests across all projects"
	@echo "  make clean                          Clean all projects"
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
