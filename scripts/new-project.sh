#!/usr/bin/env bash
set -euo pipefail

KIND="${1:-}"
NAME="${2:-}"
EXTRA="${3:-}"
GIT_HOST="${GIT_HOST:-ssh://git@git.int.yyuh.de/iridium4j.io}"

usage() {
  cat <<EOF
Usage:
  scripts/new-project.sh component <name> [slot]      (default slot: web-server)
  scripts/new-project.sh extension <name>
  scripts/new-project.sh demo <name>
  scripts/new-project.sh template <name> [base]       (base: extension|component|project, default: extension)
  scripts/new-project.sh devtool <name>
EOF
  exit 1
}

if [ -z "$KIND" ] || [ -z "$NAME" ]; then
  usage
fi

if [[ ! "$NAME" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
  echo "Error: invalid project name '$NAME' (use lowercase letters, digits, and hyphens)" >&2
  exit 1
fi

copy_template() {
  local src="$1"
  local dst="$2"
  local old_name="$3"
  local new_name="$4"

  if [ -e "$dst" ]; then
    echo "Error: destination '$dst' already exists" >&2
    exit 1
  fi

  mkdir -p "$dst"
  tar -C "$src" \
    --exclude='.git' \
    --exclude='.gradle' \
    --exclude='.idea' \
    --exclude='.settings' \
    --exclude='build' \
    -cf - . | tar -C "$dst" -xf -

  for file in settings.gradle.kts README.md sonar-project.properties CHANGELOG.md; do
    if [ -f "$dst/$file" ]; then
      sed -i "s|${old_name}|${new_name}|g" "$dst/$file"
    fi
  done
}

init_git_repo() {
  local dst="$1"
  local name="$2"
  local kind="$3"

  if [ ! -f "$dst/.gitignore" ]; then
    cat > "$dst/.gitignore" <<'EOF'
.gradle/
build/
**/build/
.idea/
*.iml
.settings/
.classpath
.project
.DS_Store
EOF
  fi

  git -C "$dst" init -b main >/dev/null
  git -C "$dst" remote add origin "${GIT_HOST}/${name}.git"
  git -C "$dst" add -A
  git -C "$dst" commit -m "init: scaffold ${name} ${kind}" >/dev/null
}

add_include_build() {
  local rel_path="$1"
  local line="includeBuild(\"${rel_path}\")"
  if ! grep -Fq "$line" settings.gradle.kts; then
    printf '\n%s\n' "$line" >> settings.gradle.kts
    echo "Added ${line} to settings.gradle.kts"
  fi
}

case "$KIND" in
  component)
    SLOT="${EXTRA:-web-server}"
    DST="components/${NAME}"
    copy_template "templates/iridium-component-template" "$DST" "iridium-component-template" "$NAME"
    sed -i "s|provides.set(\"[^\"]*\")|provides.set(\"${SLOT}\")|g" "$DST/build.gradle.kts"
    init_git_repo "$DST" "$NAME" "component"
    add_include_build "$DST"
    echo "Created component at ${DST} (slot: ${SLOT})"
    echo "Next: create ${GIT_HOST}/${NAME}.git and run: git -C ${DST} push -u origin main"
    ;;

  extension)
    DST="extensions/${NAME}"
    copy_template "templates/iridium-extension-template" "$DST" "iridium-extension-template" "$NAME"
    init_git_repo "$DST" "$NAME" "extension"
    add_include_build "$DST"
    echo "Created extension at ${DST}"
    echo "Next: create ${GIT_HOST}/${NAME}.git and run: git -C ${DST} push -u origin main"
    ;;

  demo)
    DST="demos/${NAME}"
    copy_template "templates/iridium-project-template" "$DST" "iridium-project-template" "$NAME"
    init_git_repo "$DST" "$NAME" "demo"
    add_include_build "$DST"
    echo "Created demo at ${DST}"
    echo "Next: create ${GIT_HOST}/${NAME}.git and run: git -C ${DST} push -u origin main"
    ;;

  template)
    BASE="${EXTRA:-extension}"
    case "$BASE" in
      component) SRC="templates/iridium-component-template"; OLD="iridium-component-template" ;;
      extension) SRC="templates/iridium-extension-template"; OLD="iridium-extension-template" ;;
      project)   SRC="templates/iridium-project-template";   OLD="iridium-project-template" ;;
      *) echo "Error: BASE must be component, extension, or project" >&2; exit 1 ;;
    esac
    DST="templates/${NAME}"
    copy_template "$SRC" "$DST" "$OLD" "$NAME"
    init_git_repo "$DST" "$NAME" "template"
    echo "Created template at ${DST} (based on ${BASE})"
    echo "Next: create ${GIT_HOST}/${NAME}.git and run: git -C ${DST} push -u origin main"
    ;;

  devtool)
    DST="core/iridium-devtools/${NAME}"
    if [ -e "$DST" ]; then
      echo "Error: destination '$DST' already exists" >&2
      exit 1
    fi
    mkdir -p "$DST/src/main/java" "$DST/src/test/java"
    cat > "$DST/build.gradle.kts" <<'EOF'
plugins {
    id("java-library")
    id("iridium.java")
    id("iridium.publish")
    id("iridium.test")
}

dependencies {
    api(platform(iridiumLibs.iridium.platform))
    api(iridiumLibs.iridium.core)
    compileOnly(iridiumLibs.iridium.codegen)
    annotationProcessor(iridiumLibs.iridium.codegen)
}
EOF
    INCLUDE_LINE="include(\"${NAME}\")"
    if ! grep -Fq "$INCLUDE_LINE" core/iridium-devtools/settings.gradle.kts; then
      printf '%s\n' "$INCLUDE_LINE" >> core/iridium-devtools/settings.gradle.kts
    fi
    echo "Created devtool subproject at ${DST} and registered in core/iridium-devtools/settings.gradle.kts"
    ;;

  *)
    usage
    ;;
esac
