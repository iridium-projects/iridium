---
name: iridium-template-skills-sync
description: >-
  Updates the bundled AI framework skills inside
  templates/iridium-project-template, templates/iridium-extension-template, and
  templates/iridium-component-template (and root workspace skills) whenever
  breaking changes or public API, annotation, SPI, slot, lifecycle, or Gradle
  DSL changes are made to Iridium. Use after making breaking changes, modifying
  public framework/plugin APIs, or before cutting a release with **BREAKING:**
  changelog entries.
---

# Syncing Template & Workspace AI Skills

Each template repository ships its own **self-contained** AI skill so users who
clone or copy a template immediately get accurate, up-to-date guidance. Whenever
Iridium's public APIs, annotations, SPIs, lifecycle events, slots, or Gradle DSL
change, update the affected template skills (and matching root workspace skills)
in the same change set or before cutting a release.

## Skill Inventory

### Template Skills (self-contained — NO links outside their template repo!)

| Template Repo | Skill Directory | Reference File(s) |
| --- | --- | --- |
| `templates/iridium-project-template` | `.agents/skills/iridium-framework/` | `references/annotations-and-apis.md` |
| `templates/iridium-extension-template` | `.agents/skills/iridium-extension-development/` | `references/codegen-and-spi.md` |
| `templates/iridium-component-template` | `.agents/skills/iridium-component-development/` | `references/slot-contracts.md` |

> Also keep `components/iridium-websocket-netty/.agents/skills/iridium-component-development/` in sync when updating component skills.

### Root Workspace Skills (`.agents/skills/`)

- `iridium-app-development/` (`SKILL.md`, `references/gradle-dsl-and-devtools.md`)
- `iridium-codegen-processor/` (`SKILL.md`, `references/codegen-and-forgery-api.md`)
- `iridium-module-authoring/` (`SKILL.md`)
- `iridium-workspace-build/` (`SKILL.md`, `references/module-dependency-order.md`)
- `iridium-benchmarking/` (`SKILL.md`)
- `iridium-docs-and-release/` (`SKILL.md`)

## Change-to-Skill Impact Matrix

| Changed Area | Template Skill(s) to Update | Root Workspace Skill(s) to Update |
| --- | --- | --- |
| `iridium-core` (`@Component`, `@Bean`, `BeanPool`, `Result`, `@Internal`) | All 3 templates | `iridium-app-development`, `iridium-module-authoring`, `iridium-codegen-processor` |
| `iridium-web` (routing, `@Blocking`, `Response`, `MiddlewareHandler`, `Router`, `Request`, `@HttpClient`) | `project` (`SKILL.md` + `annotations-and-apis.md`), `extension` (if `WebRegistrar` / `MiddlewareHandler` changed) | `iridium-app-development` |
| `iridium-web` (`WebServer` SPI) | `component` (`SKILL.md` + `slot-contracts.md`) | `iridium-module-authoring` |
| `iridium-config` (`Config`, `@Value`, `@ConfigurationProperties`, `@Default`, server keys) | `project` (`SKILL.md` + `annotations-and-apis.md`) | `iridium-app-development` |
| `iridium-validation` (`Validation`, `@Valid`, constraints, `@EscapeHtml`) | `project` (`SKILL.md` + `annotations-and-apis.md`) | `iridium-app-development` |
| `iridium-serialization` (`@Serializable`, `ObjectMapper`, `JsonMapper`, `XMLMapper`, `SerializationContributor`) | `project` (`@Serializable`), `component` (`SKILL.md` + `slot-contracts.md`) | `iridium-module-authoring`, `iridium-codegen-processor` |
| `iridium-event` (`@Event`, `@Subscribe`, `EventBus`, `StartupEvent`, `ShutdownEvent`) | `project` (`SKILL.md` + `annotations-and-apis.md`), `extension`, `component` (`WebServer.stop()`) | `iridium-app-development`, `iridium-codegen-processor` |
| `iridium-ws` (`@WSController`, `WebSocketServer`, `WebSocket`, `WebSocketConfig`, `WebSocketEndpointResolver`, `WebSocketTargetEndpoint`, `WebSocketServerLifecycle`, `module.properties`) | `project` (`SKILL.md` + `annotations-and-apis.md`), `component` (`SKILL.md` + `slot-contracts.md`) | `iridium-module-authoring`, `iridium-app-development` |
| `iridium-codegen` (`Processor`, `@ServiceProvider`, `@Register`, `@Generated`, `BeanContributor`, `BeanRegistration`, `SourceWriter`, `Registrar`, helpers) | `extension` (`SKILL.md` + `codegen-and-spi.md`), `component` (`@ServiceProvider` section) | `iridium-codegen-processor` |
| `iridium-gradle` (app plugin DSL, tasks, defaults, slots, `Kind.MODULE`, `module.properties`, `requires`, `io.iridium4j.component`/`io.iridium4j.extension`, `iridium.java`/`test`/`publish`/`settings`, version bumps) | All affected templates (`project` for `iridium { }` & tasks; `extension` for `iridiumExtension`; `component` for `iridiumComponent` & `Slots`) | `iridium-app-development`, `iridium-module-authoring`, `iridium-workspace-build`, `iridium-docs-and-release` |
| `extensions/iridium-openapi` or `extensions/iridium-actuator` | `project` (`SKILL.md` + `annotations-and-apis.md`) | `iridium-app-development` |

## Update Procedure

1. **Collect breaking & API changes** from `git diff` across modified
   submodules and any `**BREAKING:**` entries in `CHANGELOG.md`.
2. **Verify against source code** (never copy blindly from `docs/iridium-docs/`):
   check actual Java/Kotlin declarations for annotation names, package FQNs,
   method signatures, Gradle DSL properties/defaults, task names, and `Slots`.
3. **Update affected template skills** and their `references/*.md` files.
   - Keep them **100% self-contained**: only link to `./references/...` or
     files inside the same template repo; do not reference root-only commands
     such as `make publish-local`.
4. **Update template starter code if broken** by the same change (e.g.,
   `build.gradle.kts`, `GreetingController.java`, `AppConfig.java`,
   `AppHealthIndicator.java`, `ApplicationTest.java`,
   `TemplateWebRegistrar.java`, `TemplateWebServer.java`).
5. **Sync matching root `.agents/skills/iridium-*` files** so workspace skills
   never drift from template skills.
6. **Run the verification script below**, then inspect `git status` in root and
   each modified `templates/iridium-*-template` submodule. Commit inside each
   submodule first, then update the root submodule pointers when requested.

## Verification

Run from the `iridium-workspace` root:

```bash
python3 -c '
import re, sys
from pathlib import Path

root = Path(".").resolve()
errors = []

def check_tree(base: Path, self_contained_root: Path | None):
    for md in sorted(base.rglob("*.md")):
        text = md.read_text(encoding="utf-8")
        if md.name == "SKILL.md":
            m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
            if not m:
                errors.append(f"{md}: missing YAML frontmatter")
            else:
                fm = m.group(1)
                nm = re.search(r"^name:\s*(\S+)\s*$", fm, re.M)
                if not nm or nm.group(1) != md.parent.name:
                    errors.append(f"{md}: frontmatter name mismatch")
                if not re.search(r"^description:\s*(.+)", fm, re.M):
                    errors.append(f"{md}: missing description")
        for lm in re.finditer(r"\[[^\]]+\]\((\.\.?/[^)#]+)\)", text):
            target = (md.parent / lm.group(1)).resolve()
            if not target.exists():
                errors.append(f"{md}: broken link {lm.group(1)}")
            elif self_contained_root and self_contained_root not in target.parents and target != self_contained_root:
                errors.append(f"{md}: link escapes template root: {lm.group(1)} -> {target}")

check_tree(root / ".agents" / "skills", None)
for tpl in sorted((root / "templates").glob("iridium-*-template")):
    s = tpl / ".agents" / "skills"
    if s.exists():
        check_tree(s, tpl.resolve())

if errors:
    print("\n".join(errors), file=sys.stderr)
    sys.exit(1)
print("All workspace and template skills verified OK!")
'
```
