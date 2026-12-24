#!/bin/bash
# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
# AlgoQuest - Artifact-based Deployment & Rollback Script
#
# Usage:
#   Deploy release artifact:
#     ./deploy/deploy.sh --artifact /tmp/algoquest-<sha>.tar.gz --sha <sha> [--skip-backup] [--render-configs]
#   One-click rollback:
#     ./deploy/deploy.sh --rollback [target_sha] [--restore-db /path/to/backup.dump]

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() { echo -e "${BLUE}[$(date '+%H:%M:%S')]${NC} $1"; }
success() { echo -e "${GREEN}[$(date '+%H:%M:%S')]${NC} $1"; }
warn() { echo -e "${YELLOW}[$(date '+%H:%M:%S')]${NC} $1"; }
error() { echo -e "${RED}[$(date '+%H:%M:%S')]${NC} $1" >&2; exit 1; }

APP_DIR="${APP_DIR:-/home/appuser/AlgoQuest-LMS}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENVIRONMENT="${ENVIRONMENT:-staging}"
RELEASE_RETENTION="${RELEASE_RETENTION:-5}"
HEALTHCHECK_URL="${HEALTHCHECK_URL:-http://127.0.0.1:8000/readyz}"
FRONTEND_HEALTHCHECK_URL="${FRONTEND_HEALTHCHECK_URL:-http://127.0.0.1:3000/}"

ARTIFACT_PATH=""
RELEASE_SHA=""
ROLLBACK_MODE=false
ROLLBACK_SHA=""
RESTORE_DB_PATH=""
SKIP_BACKUP=false
RENDER_CONFIGS=false

while [[ $# -gt 0 ]]; do
    case "$1" in
        --artifact)
            ARTIFACT_PATH="${2:?--artifact requires a file path}"
            shift 2
            ;;
        --sha)
            RELEASE_SHA="${2:?--sha requires a commit SHA}"
            shift 2
            ;;
        --rollback)
            ROLLBACK_MODE=true
            if [[ $# -gt 1 && "$2" != --* ]]; then
                ROLLBACK_SHA="$2"
                shift 2
            else
                shift
            fi
            ;;
        --restore-db)
            RESTORE_DB_PATH="${2:?--restore-db requires a dump file path}"
            shift 2
            ;;
        --skip-backup)
            SKIP_BACKUP=true
            shift
            ;;
        --render-configs)
            RENDER_CONFIGS=true
            shift
            ;;
        --help)
            cat <<'EOF'
Usage:
  ./deploy/deploy.sh --artifact <tar.gz> --sha <sha> [options]
  ./deploy/deploy.sh --rollback [target_sha] [--restore-db <dump_file>]

Options:
  --artifact <path>     Path to pre-built release tarball
  --sha <sha>           Release identifier (typically git commit SHA)
  --rollback [sha]      Roll back to previous release (or specified SHA)
  --restore-db <file>   Optional pg_restore dump file during rollback
  --skip-backup         Skip pre-migration pg_dump backup
  --render-configs      Render Nginx & systemd configs via envsubst
EOF
            exit 0
            ;;
        *)
            error "Unknown argument: $1"
            ;;
    esac
done

RELEASES_DIR="${APP_DIR}/releases"
SHARED_DIR="${APP_DIR}/shared"
CURRENT_LINK="${APP_DIR}/current"
PREVIOUS_FILE="${APP_DIR}/.previous_release"
VENV_DIR="${SHARED_DIR}/venv"

mkdir -p "${RELEASES_DIR}" "${SHARED_DIR}/logs" "${SHARED_DIR}/media" "${SHARED_DIR}/backups"

load_backend_env() {
    if [[ -f "${SHARED_DIR}/.env.backend" ]]; then
        set -a
        # shellcheck disable=SC1091
        source "${SHARED_DIR}/.env.backend"
        set +a
    fi
}

restart_services() {
    log "Restarting Gunicorn..."
    sudo systemctl restart gunicorn

    log "Restarting PM2 frontend..."
    if pm2 describe algoquest-frontend >/dev/null 2>&1; then
        pm2 restart algoquest-frontend --update-env
    else
        pm2 start "${CURRENT_LINK}/deploy/ecosystem.config.js" --update-env
    fi

    if [[ "${RENDER_CONFIGS}" == "true" ]]; then
        "${CURRENT_LINK}/deploy/scripts/render_configs.sh"
        sudo systemctl reload nginx
    fi
}

run_smoke_test() {
    HEALTHCHECK_URL="${HEALTHCHECK_URL}" \
    FRONTEND_HEALTHCHECK_URL="${FRONTEND_HEALTHCHECK_URL}" \
        "${CURRENT_LINK}/deploy/scripts/smoke_test.sh"
}

restore_database_if_requested() {
    local dump_file="$1"
    if [[ -z "${dump_file}" ]]; then
        return 0
    fi
    if [[ "${dump_file}" != */* ]]; then
        dump_file="${SHARED_DIR}/backups/${dump_file}"
    fi
    local backup_name
    backup_name="$(basename "${dump_file}")"
    RESTORE_DB_BACKUP="${backup_name}" "${SCRIPT_DIR}/scripts/validate_rollback_inputs.sh"

    local resolved_backups resolved_dir
    resolved_backups="$(cd "${SHARED_DIR}/backups" && pwd -P)"
    resolved_dir="$(cd "$(dirname "${dump_file}")" 2>/dev/null && pwd -P)" || error "Invalid DB backup path: ${dump_file}"
    [[ "${resolved_dir}" == "${resolved_backups}" ]] || error "DB backup must reside inside ${SHARED_DIR}/backups/"

    dump_file="${resolved_backups}/${backup_name}"
    [[ -f "${dump_file}" ]] || error "DB backup file not found: ${dump_file}"
    load_backend_env
    [[ -n "${DATABASE_URL:-}" ]] || error "DATABASE_URL is not set; cannot restore database."
    log "Restoring database from ${dump_file}..."
    pg_restore --clean --if-exists --no-owner --no-privileges --dbname="${DATABASE_URL}" "${dump_file}"
    success "Database restore complete."
}

perform_rollback() {
    local target_sha="${1:-}"
    if [[ -z "${target_sha}" ]]; then
        if [[ -f "${PREVIOUS_FILE}" ]]; then
            target_sha="$(cat "${PREVIOUS_FILE}")"
        else
            error "No previous release recorded in ${PREVIOUS_FILE}; pass an explicit SHA."
        fi
    fi

    TARGET_SHA="${target_sha}" "${SCRIPT_DIR}/scripts/validate_rollback_inputs.sh"
    local target_dir="${RELEASES_DIR}/${target_sha}"
    [[ -d "${target_dir}" ]] || error "Rollback target release does not exist: ${target_dir}"

    warn "Rolling back ${ENVIRONMENT} to release ${target_sha}..."
    restore_database_if_requested "${RESTORE_DB_PATH}"
    ln -sfn "${target_dir}" "${CURRENT_LINK}"
    restart_services
    run_smoke_test
    success "Rollback to ${target_sha} succeeded and passed /readyz smoke test."
}

if [[ "${ROLLBACK_MODE}" == "true" ]]; then
    perform_rollback "${ROLLBACK_SHA}"
    exit 0
fi

[[ -n "${ARTIFACT_PATH}" ]] || error "--artifact is required unless --rollback is used."
[[ -f "${ARTIFACT_PATH}" ]] || error "Artifact not found: ${ARTIFACT_PATH}"
[[ -n "${RELEASE_SHA}" ]] || error "--sha is required."

RELEASE_DIR="${RELEASES_DIR}/${RELEASE_SHA}"
PREVIOUS_TARGET=""
if [[ -L "${CURRENT_LINK}" ]]; then
    PREVIOUS_TARGET="$(basename "$(readlink -f "${CURRENT_LINK}")")"
fi

BACKUP_CREATED=""
SWITCHED_SYMLINK=false

on_failure() {
    local exit_code=$?
    warn "Deployment failed (exit ${exit_code}). Starting automatic rollback..."
    if [[ "${SWITCHED_SYMLINK}" == "true" && -n "${PREVIOUS_TARGET}" && -d "${RELEASES_DIR}/${PREVIOUS_TARGET}" ]]; then
        ln -sfn "${RELEASES_DIR}/${PREVIOUS_TARGET}" "${CURRENT_LINK}"
        restart_services || warn "Service restart failed during automatic rollback."
        if run_smoke_test; then
            warn "Automatic rollback to ${PREVIOUS_TARGET} succeeded."
        else
            warn "Automatic rollback completed, but smoke test failed."
        fi
    else
        warn "Current symlink was not switched; live release remains unchanged."
    fi
    if [[ -n "${BACKUP_CREATED}" ]]; then
        warn "Pre-migration DB backup saved at: ${BACKUP_CREATED}"
    fi
    exit "${exit_code}"
}
trap on_failure ERR

log "Extracting artifact ${ARTIFACT_PATH} -> ${RELEASE_DIR}..."
rm -rf "${RELEASE_DIR}"
mkdir -p "${RELEASE_DIR}"
tar -xzf "${ARTIFACT_PATH}" -C "${RELEASE_DIR}"

# Link shared runtime configuration and persistent directories.
if [[ -f "${SHARED_DIR}/.env.backend" ]]; then
    ln -sfn "${SHARED_DIR}/.env.backend" "${RELEASE_DIR}/backend/.env"
fi
if [[ -f "${SHARED_DIR}/.env.frontend" ]]; then
    ln -sfn "${SHARED_DIR}/.env.frontend" "${RELEASE_DIR}/frontend/.env"
fi
rm -rf "${RELEASE_DIR}/backend/media"
ln -sfn "${SHARED_DIR}/media" "${RELEASE_DIR}/backend/media"
ln -sfn "${SHARED_DIR}/logs" "${RELEASE_DIR}/logs"

# Install backend dependencies into shared venv.
if [[ ! -d "${VENV_DIR}" ]]; then
    log "Creating Python virtualenv at ${VENV_DIR}..."
    python3 -m venv "${VENV_DIR}"
fi
log "Installing backend Python dependencies..."
"${VENV_DIR}/bin/pip" install --quiet -r "${RELEASE_DIR}/backend/requirements.txt"

# Install frontend production runtime dependencies (react-router-serve).
log "Installing frontend production Node dependencies..."
(cd "${RELEASE_DIR}/frontend" && npm ci --omit=dev --silent)

# Backup database before running migrations.
load_backend_env
if [[ "${SKIP_BACKUP}" == "false" ]]; then
    BACKUP_CREATED="$(APP_DIR="${APP_DIR}" ENVIRONMENT="${ENVIRONMENT}" "${RELEASE_DIR}/deploy/scripts/backup_db.sh")"
    success "Pre-migration DB backup created: ${BACKUP_CREATED}"
fi

log "Running database migrations..."
(cd "${RELEASE_DIR}/backend" && "${VENV_DIR}/bin/python" manage.py migrate --noinput)

log "Collecting static files..."
(cd "${RELEASE_DIR}/backend" && "${VENV_DIR}/bin/python" manage.py collectstatic --noinput)

# Record previous release and flip current symlink atomically.
if [[ -n "${PREVIOUS_TARGET}" && "${PREVIOUS_TARGET}" != "${RELEASE_SHA}" ]]; then
    echo "${PREVIOUS_TARGET}" > "${PREVIOUS_FILE}"
fi
ln -sfn "${RELEASE_DIR}" "${CURRENT_LINK}"
SWITCHED_SYMLINK=true

restart_services
run_smoke_test

# Disable failure trap once smoke tests succeed.
trap - ERR

# Prune old releases while preserving current and previous rollback target.
if [[ "${RELEASE_RETENTION}" =~ ^[0-9]+$ ]] && [[ "${RELEASE_RETENTION}" -gt 0 ]]; then
    for dir in $(ls -1dt "${RELEASES_DIR}"/*/ 2>/dev/null | tail -n +"$((RELEASE_RETENTION + 1))"); do
        base="$(basename "${dir}")"
        if [[ "${base}" != "${RELEASE_SHA}" && "${base}" != "${PREVIOUS_TARGET}" ]]; then
            rm -rf "${dir}"
        fi
    done
fi

success "Deployment of ${RELEASE_SHA} to ${ENVIRONMENT} complete and verified via /readyz."
