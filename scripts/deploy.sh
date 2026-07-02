#!/usr/bin/env bash
# Interactive Docker deployment manager — works for any project using this boilerplate.
# Usage: ./scripts/deploy.sh [--action <action>] [--port <port>] [--branch <branch>]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$SCRIPT_DIR")"
cd "$ROOT"

OVERRIDE_FILE="${SCRIPT_DIR}/.deploy-override.yml"
STATE_FILE="${SCRIPT_DIR}/.deploy-state"
trap 'rm -f "$OVERRIDE_FILE"' EXIT

# ── Colors (disabled if not a terminal) ──────────────────────────────────────
if [[ -t 1 ]]; then
  R='\033[0;31m' G='\033[0;32m' Y='\033[1;33m' B='\033[0;34m'
  C='\033[0;36m' BOLD='\033[1m' DIM='\033[2m' NC='\033[0m'
else
  R='' G='' Y='' B='' C='' BOLD='' DIM='' NC=''
fi

# ── Arg parsing ───────────────────────────────────────────────────────────────
ARG_ACTION="" ARG_PORT="" ARG_BRANCH=""
while [[ $# -gt 0 ]]; do
  case $1 in
    --action) ARG_ACTION="$2"; shift 2 ;;
    --port)   ARG_PORT="$2";   shift 2 ;;
    --branch) ARG_BRANCH="$2"; shift 2 ;;
    *) shift ;;
  esac
done

# ── Docker daemon check ───────────────────────────────────────────────────────
if ! docker info >/dev/null 2>&1; then
  echo -e "${R}Docker daemon is not running. Start Docker and try again.${NC}" >&2
  exit 1
fi

# ── Helpers ───────────────────────────────────────────────────────────────────
die()     { echo -e "${R}Error: $1${NC}" >&2; exit 1; }
slugify() { echo "$1" | tr '[:upper:]' '[:lower:]' | sed 's|[^a-z0-9]|-|g' | sed 's|-\+|-|g' | sed 's|^-||;s|-$||'; }

port_in_use()  { lsof -i :"$1" -sTCP:LISTEN -t >/dev/null 2>&1; }
next_free_port() { local p=$1; while port_in_use "$p"; do ((p++)); done; echo "$p"; }

# ── Project name detection ────────────────────────────────────────────────────
detect_project() {
  PROJECT_NAME=""

  # 1. pyproject.toml  name = "..."
  if [[ -f pyproject.toml ]]; then
    PROJECT_NAME=$(grep -m1 '^name\s*=' pyproject.toml \
      | sed 's/.*=\s*["'"'"']\(.*\)["'"'"'].*/\1/' || true)
  fi

  # 2. package.json  "name": "..."
  if [[ -z "$PROJECT_NAME" && -f package.json ]]; then
    PROJECT_NAME=$(grep -m1 '"name"' package.json \
      | sed 's/.*"name"\s*:\s*"\(.*\)".*/\1/' || true)
  fi

  # 3. Git remote URL  → repo name
  if [[ -z "$PROJECT_NAME" ]] && git remote get-url origin &>/dev/null; then
    PROJECT_NAME=$(git remote get-url origin | sed 's|.*[/:]||' | sed 's|\.git$||')
  fi

  # 4. Directory name as last resort
  [[ -z "$PROJECT_NAME" ]] && PROJECT_NAME=$(basename "$ROOT")

  PROJECT_SLUG=$(slugify "$PROJECT_NAME")
}

# ── Banner ────────────────────────────────────────────────────────────────────
banner() {
  clear
  local title="Deploy Manager  ·  ${PROJECT_NAME}"
  echo -e "${BOLD}${B}"
  echo "  ╔══════════════════════════════════════════╗"
  printf "  ║  %-40s║\n" "$title"
  echo "  ╚══════════════════════════════════════════╝"
  echo -e "${NC}"
}

# ── Show running containers for this project ──────────────────────────────────
show_running() {
  echo -e "${BOLD}Running containers (${PROJECT_NAME}):${NC}"
  docker ps --format "  {{.Names}}  |  port {{.Ports}}  |  {{.Status}}" 2>/dev/null \
    | grep -i "$PROJECT_SLUG" \
    || echo -e "  ${DIM}(none)${NC}"
  echo ""
}

# ── Generic menu helper ───────────────────────────────────────────────────────
menu() {
  # menu "Prompt" item1 item2 ...  →  sets MENU_RESULT and MENU_INDEX (1-based)
  local prompt="$1"; shift
  local -a items=("$@")
  echo -e "${C}${BOLD}${prompt}${NC}"
  local i=1
  for item in "${items[@]}"; do
    printf "  ${DIM}%d)${NC} %s\n" "$i" "$item"
    ((i++))
  done
  local ch
  while true; do
    printf "${BOLD}  > ${NC}"; read -r ch
    [[ "$ch" =~ ^[0-9]+$ ]] && (( ch >= 1 && ch <= ${#items[@]} )) && break
    echo -e "  ${R}Enter 1-${#items[@]}${NC}"
  done
  MENU_RESULT="${items[$((ch-1))]}"
  MENU_INDEX="$ch"
}

# ── Branch selection ──────────────────────────────────────────────────────────
select_branch() {
  local current
  current=$(git rev-parse --abbrev-ref HEAD)

  if [[ -n "$ARG_BRANCH" ]]; then
    SELECTED_BRANCH="$ARG_BRANCH"
    if [[ "$SELECTED_BRANCH" != "$current" ]]; then
      [[ -n "$(git status --porcelain 2>/dev/null)" ]] \
        && die "Uncommitted changes — commit or stash before switching branches."
      git checkout "$SELECTED_BRANCH" --quiet
    fi
    echo -e "${DIM}Branch: ${SELECTED_BRANCH}${NC}"
    return
  fi

  local -a branches=() labels=()
  while IFS='|' read -r branch date; do
    [[ -z "$branch" ]] && continue
    if [[ "$branch" == "$current" ]]; then
      labels+=("${G}${branch}${NC}  ${DIM}(${date}) ← current${NC}")
    else
      labels+=("${branch}  ${DIM}(${date})${NC}")
    fi
    branches+=("$branch")
  done < <(git for-each-ref --sort=-committerdate refs/heads \
    --format='%(refname:short)|%(committerdate:relative)')

  [[ ${#branches[@]} -eq 0 ]] && die "No local branches found"

  echo -e "${C}${BOLD}Select branch:${NC}"
  local i=1
  for label in "${labels[@]}"; do
    printf "  ${DIM}%d)${NC} " "$i"; echo -e "$label"; ((i++))
  done
  local ch
  while true; do
    printf "${BOLD}  > ${NC}"; read -r ch
    [[ "$ch" =~ ^[0-9]+$ ]] && (( ch >= 1 && ch <= ${#branches[@]} )) && break
    echo -e "  ${R}Enter 1-${#branches[@]}${NC}"
  done
  SELECTED_BRANCH="${branches[$((ch-1))]}"

  if [[ "$SELECTED_BRANCH" != "$current" ]]; then
    [[ -n "$(git status --porcelain 2>/dev/null)" ]] \
      && die "Uncommitted changes — commit or stash before switching."
    echo -e "  ${B}Switching to ${BOLD}${SELECTED_BRANCH}${NC}..."
    git checkout "$SELECTED_BRANCH" --quiet
    echo ""
  fi
}

# ── Env file selection ────────────────────────────────────────────────────────
select_env() {
  local -a envfiles=()
  while IFS= read -r f; do envfiles+=("$f"); done \
    < <({ ls .env* 2>/dev/null; ls *.env 2>/dev/null; } \
        | grep -vE "\.example$|\.example\." | sort -u)

  [[ ${#envfiles[@]} -eq 0 ]] \
    && die "No .env files found — copy .env.example to .env.local and fill in values."

  if [[ ${#envfiles[@]} -eq 1 ]]; then
    SELECTED_ENV="${envfiles[0]}"
    echo -e "${DIM}Env: ${SELECTED_ENV} (only one found)${NC}"
    return
  fi

  menu "Select .env file:" "${envfiles[@]}"
  SELECTED_ENV="$MENU_RESULT"
}

# ── Compose file selection (looks in deploy/) ─────────────────────────────────
select_compose() {
  local deploy_dir="${ROOT}/deploy"
  local -a files=() labels=()

  while IFS= read -r f; do
    files+=("deploy/$(basename "$f")")
    labels+=("$(basename "$f")")
  done < <(ls "${deploy_dir}"/docker-compose*.yml 2>/dev/null | sort)

  [[ ${#files[@]} -eq 0 ]] && die "No docker-compose*.yml files found in deploy/"

  if [[ ${#files[@]} -eq 1 ]]; then
    SELECTED_COMPOSE="${files[0]}"
    echo -e "${DIM}Compose: ${SELECTED_COMPOSE} (only one found)${NC}"
    return
  fi

  menu "Select compose file:" "${labels[@]}"
  SELECTED_COMPOSE="${files[$((MENU_INDEX-1))]}"
}

# ── Port selection ────────────────────────────────────────────────────────────
select_port() {
  # Read PORT from selected .env, fall back to 8000
  local env_port
  env_port=$(grep -E "^PORT=" "$SELECTED_ENV" 2>/dev/null | cut -d= -f2 | tr -d ' "' || true)
  [[ -z "$env_port" ]] && env_port="8000"

  if [[ -n "$ARG_PORT" ]]; then
    SELECTED_PORT="$ARG_PORT"
    echo -e "${DIM}Port: ${SELECTED_PORT} (from --port arg)${NC}"
    return
  fi

  echo -e "${C}${BOLD}Port configuration:${NC}"

  local docker_ports
  docker_ports=$(docker ps --format "  {{.Names}}  →  {{.Ports}}" 2>/dev/null | grep -v "^$" || true)
  if [[ -n "$docker_ports" ]]; then
    echo -e "  ${DIM}In use by Docker:${NC}"
    echo -e "${DIM}${docker_ports}${NC}"
  fi

  local suggested="$env_port"
  if port_in_use "$env_port"; then
    local owner
    owner=$(lsof -i :"$env_port" -sTCP:LISTEN -Fc 2>/dev/null | grep "^c" | head -1 | sed 's/^c//' || echo "unknown")
    echo -e "  ${Y}Port ${env_port} is in use (${owner})${NC}"
    suggested=$(next_free_port $((env_port + 1)))
    echo -e "  ${DIM}Next free: ${suggested}${NC}"
  else
    echo -e "  ${G}Port ${env_port} is available${NC}"
  fi

  printf "  Enter host port ${DIM}[${suggested}]${NC}: "
  read -r input
  SELECTED_PORT="${input:-$suggested}"
}

# ── Container name selection ──────────────────────────────────────────────────
select_container_name() {
  local branch_slug suggested
  branch_slug=$(slugify "$SELECTED_BRANCH")
  suggested="${PROJECT_SLUG}-${branch_slug}"

  echo -e "${C}${BOLD}Container name:${NC}"
  printf "  Enter name ${DIM}[${suggested}]${NC}: "
  read -r input
  CONTAINER_NAME="${input:-$suggested}"
}

# ── Action selection ──────────────────────────────────────────────────────────
select_action() {
  if [[ -n "$ARG_ACTION" ]]; then
    SELECTED_ACTION="$ARG_ACTION"
    return
  fi

  local -a labels=(
    "redeploy        (down + build + start)"
    "up -d --build   (start + rebuild image)"
    "up -d           (start, skip rebuild)"
    "down            (stop + remove container)"
    "restart         (restart running container)"
    "logs -f         (follow container logs)"
    "ps              (show container status)"
    "build           (build image only)"
  )
  local -a cmds=("redeploy" "up -d --build" "up -d" "down" "restart" "logs -f" "ps" "build")

  menu "Select action:" "${labels[@]}"
  SELECTED_ACTION="${cmds[$((MENU_INDEX-1))]}"
}

# ── Generate per-deployment override ─────────────────────────────────────────
# Overrides: container name, image tag, and env file.
# Host port is injected via PORT= in the shell env so compose resolves ${PORT:-8000}.
generate_override() {
  local service
  service=$(grep -m1 "^  [a-z][a-z-]*:$" "$SELECTED_COMPOSE" | tr -d ' :')
  [[ -z "$service" ]] && die "Could not detect service name in ${SELECTED_COMPOSE}"

  cat > "$OVERRIDE_FILE" <<EOF
services:
  ${service}:
    container_name: ${CONTAINER_NAME}
    image: ${CONTAINER_NAME}
    env_file:
      - ${SELECTED_ENV}
EOF
}

# ── Persist last-used values ──────────────────────────────────────────────────
save_state() {
  cat > "$STATE_FILE" <<EOF
LAST_BRANCH=${SELECTED_BRANCH}
LAST_ENV=${SELECTED_ENV}
LAST_COMPOSE=${SELECTED_COMPOSE}
LAST_PORT=${SELECTED_PORT}
LAST_CONTAINER=${CONTAINER_NAME}
EOF
}

# ── Execute compose command ───────────────────────────────────────────────────
run_compose() {
  local branch_slug
  branch_slug=$(slugify "$SELECTED_BRANCH")
  # -p sets the Docker Compose project (scopes networks + volumes per deployment)
  local compose_project="${PROJECT_SLUG}-${branch_slug}"
  local cmd="docker compose -p ${compose_project} -f ${SELECTED_COMPOSE} -f ${OVERRIDE_FILE} --env-file ${SELECTED_ENV}"

  echo ""
  echo -e "${BOLD}${B}  ─────────────────────────────────────────${NC}"
  echo -e "  Project:   ${BOLD}${PROJECT_NAME}${NC}"
  echo -e "  Branch:    ${G}${BOLD}${SELECTED_BRANCH}${NC}"
  echo -e "  Container: ${BOLD}${CONTAINER_NAME}${NC}"
  echo -e "  Port:      ${BOLD}${SELECTED_PORT}${NC} (host) → 8000 (container)"
  echo -e "  Env:       ${SELECTED_ENV}"
  echo -e "  Compose:   ${SELECTED_COMPOSE}"
  echo -e "  Action:    ${Y}${BOLD}${SELECTED_ACTION}${NC}"
  echo -e "${BOLD}${B}  ─────────────────────────────────────────${NC}"
  echo ""
  printf "${BOLD}  Press Enter to deploy, Ctrl+C to abort...${NC} "
  read -r

  save_state

  # PORT drives the host-side port in compose: ports: ["${PORT:-8000}:8000"]
  if [[ "$SELECTED_ACTION" == "redeploy" ]]; then
    PORT="$SELECTED_PORT" $cmd down
    PORT="$SELECTED_PORT" $cmd up -d --build
  else
    PORT="$SELECTED_PORT" $cmd $SELECTED_ACTION
  fi
}

# ── Main ──────────────────────────────────────────────────────────────────────
PROJECT_NAME="" PROJECT_SLUG=""
SELECTED_BRANCH="" SELECTED_ENV="" SELECTED_COMPOSE="" SELECTED_PORT=""
SELECTED_ACTION="" CONTAINER_NAME=""

detect_project
banner
show_running
select_branch
echo ""
select_env
echo ""
select_compose
echo ""
select_port
echo ""
select_container_name
echo ""
select_action
echo ""
generate_override
run_compose
