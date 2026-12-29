#!/usr/bin/env bash
# Fail-closed verification gate.
# Committed state lives in .factory-state (FACTORY_INITIALIZED=0 until kickoff).
# FACTORY_INITIALIZED in the environment overrides the committed value.
# Template mode: unwired hooks are allowed.
# Factory mode: every hook must be a real command, tests and live work must run,
# and required placeholders must be gone.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

fail() {
  echo "verify: $*" >&2
  exit 1
}

read_committed_initialized() {
  local file="$ROOT/.factory-state"
  local value=""
  if [[ -f "$file" ]]; then
    value="$(grep -E '^FACTORY_INITIALIZED=' "$file" | tail -n 1 | cut -d= -f2- | tr -d '[:space:]')"
  fi
  if [[ -z "$value" ]]; then
    value="0"
  fi
  printf '%s' "$value"
}

if [[ -n "${FACTORY_INITIALIZED+x}" ]]; then
  initialized="$FACTORY_INITIALIZED"
else
  initialized="$(read_committed_initialized)"
fi

# Hooks: replace each empty value with a real command after kickoff.
# TEST_CMD must fail on zero tests. LIVE_CMD must fail on zero work.
# Examples:
#   TYPECHECK_CMD="npm run typecheck"
#   LINT_CMD="npm run lint"
#   TEST_CMD="npm test"
#   LIVE_CMD="scripts/live.sh"
TYPECHECK_CMD=""
LINT_CMD=""
TEST_CMD=""
LIVE_CMD=""

echo "verify: commit $(git rev-parse HEAD 2>/dev/null || echo unknown)"
echo "verify: FACTORY_INITIALIZED=$initialized"

count_from_output() {
  local kind="$1"
  local output="$2"
  local n=""

  if [[ "$kind" == "tests" ]]; then
    n="$(printf '%s\n' "$output" | sed -n 's/.*verify-tests:[[:space:]]*\([0-9][0-9]*\).*/\1/p' | tail -n 1)"
    if [[ -z "$n" ]]; then
      n="$(printf '%s\n' "$output" | sed -n 's/.*Tests:[[:space:]]*\([0-9][0-9]*\) passed.*/\1/p' | tail -n 1)"
    fi
    if [[ -z "$n" ]]; then
      n="$(printf '%s\n' "$output" | sed -n 's/.*\([0-9][0-9]*\) passed.*/\1/p' | tail -n 1)"
    fi
    if [[ -z "$n" ]]; then
      n="$(printf '%s\n' "$output" | sed -n 's/.*test result:.* \([0-9][0-9]*\) passed.*/\1/p' | tail -n 1)"
    fi
  else
    n="$(printf '%s\n' "$output" | sed -n 's/.*verify-work:[[:space:]]*\([0-9][0-9]*\).*/\1/p' | tail -n 1)"
  fi

  printf '%s' "$n"
}

assert_positive_count() {
  local kind="$1"
  local output="$2"
  local n
  n="$(count_from_output "$kind" "$output")"
  if [[ -z "$n" ]]; then
    fail "$kind ran, but no positive $kind count was found (print verify-${kind}: N with N>0)"
  fi
  if [[ "$n" -eq 0 ]]; then
    fail "$kind ran zero $kind"
  fi
}

run_hook() {
  local name="$1"
  local cmd="$2"
  local kind="${3:-}"
  local output=""
  local status=0

  if [[ -z "$cmd" ]]; then
    if [[ "$initialized" == "1" ]]; then
      fail "$name is not wired (FACTORY_INITIALIZED=1)"
    fi
    echo "verify: $name hook not wired; template pass"
    return 0
  fi

  echo "verify: running $name"
  set +e
  output="$(bash -c "$cmd" 2>&1)"
  status=$?
  set -e
  printf '%s\n' "$output"
  if [[ "$status" -ne 0 ]]; then
    fail "$name failed"
  fi
  if [[ -n "$kind" ]]; then
    assert_positive_count "$kind" "$output"
  fi
}

check_frontmatter() {
  local file="$1"
  local first second
  first="$(sed -n '1p' "$file")"
  if [[ "$first" != "---" ]]; then
    fail "$file is missing YAML frontmatter"
  fi
  if ! grep -q '^name: .\+' "$file"; then
    fail "$file frontmatter is missing name"
  fi
  if ! grep -q '^description: .\+' "$file"; then
    fail "$file frontmatter is missing description"
  fi
  second="$(awk 'NR>1 && $0=="---" { print NR; exit }' "$file")"
  if [[ -z "$second" ]]; then
    fail "$file frontmatter is not closed"
  fi
}

check_local_links() {
  local file="$1"
  local dir link target
  dir="$(dirname "$file")"
  while IFS= read -r link; do
    [[ -z "$link" ]] && continue
    case "$link" in
      http://*|https://*|mailto:*|\#*) continue ;;
    esac
    target="${link%%#*}"
    [[ -z "$target" ]] && continue
    if [[ "$target" != /* ]]; then
      target="$dir/$target"
    fi
    if [[ ! -e "$target" ]]; then
      fail "$file has a broken local link: $link"
    fi
  done < <(grep -oE '\[[^]]+\]\([^)]+\)' "$file" | sed -E 's/.*\(([^)]+)\)/\1/')
}

check_skills() {
  local skill dir listed
  echo "verify: checking skill integrity"
  shopt -s nullglob
  for skill in .agents/skills/*/SKILL.md; do
    dir="$(basename "$(dirname "$skill")")"
    check_frontmatter "$skill"
    if ! grep -q ".agents/skills/${dir}/SKILL.md" AGENTS.md; then
      fail "$skill is not listed in AGENTS.md"
    fi
    check_local_links "$skill"
  done
  shopt -u nullglob
  check_local_links AGENTS.md
  listed="$(find .agents/skills -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')"
  if [[ "$listed" -eq 0 ]]; then
    fail "no skills found under .agents/skills"
  fi
}

check_placeholders() {
  local hits
  if [[ "$initialized" != "1" ]]; then
    return 0
  fi
  hits="$(grep -RIn 'TODO' AGENTS.md .agents/skills || true)"
  if [[ -n "$hits" ]]; then
    printf '%s\n' "$hits" >&2
    fail "required placeholders remain"
  fi
}

check_skills
check_placeholders

run_hook "typecheck" "$TYPECHECK_CMD"
run_hook "lint" "$LINT_CMD"
run_hook "tests" "$TEST_CMD" "tests"
run_hook "live" "$LIVE_CMD" "work"

echo "verify: ok"
