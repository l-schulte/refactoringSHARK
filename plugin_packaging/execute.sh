#!/usr/bin/env bash
set -euo pipefail

PLUGIN_PATH="${1:?plugin_path is required}"
REPOSITORY_PATH="${2:?repository_path is required}"
REVISION="${3:?revision is required}"
REPOSITORY_URL="${4:?repository_url is required}"
PROJECT_NAME="${5:?project_name is required}"
DB_HOSTNAME="${6:?db_hostname is required}"
DB_PORT="${7:?db_port is required}"
DB_DATABASE="${8:?db_database is required}"
DB_USER="${9:-}"
DB_PASSWORD="${10:-}"
DB_AUTH="${11:-}"
SSL_ENABLED="${12:-}"
LOG_LEVEL="${13:-}"
SKIP_REVISIONS="${14:-}"

NEW_UUID=$(cat /proc/sys/kernel/random/uuid)
SHM_REPO="/dev/shm/$NEW_UUID"
# Set before copying, so a job cancelled during the copy does not leave a partial copy in /dev/shm.
trap 'rm -rf "$SHM_REPO"' EXIT
# RefactoringMiner reads commits from .git only; copying the checked-out files can take very long.
mkdir -p "$SHM_REPO"
cp -R "$REPOSITORY_PATH/.git" "$SHM_REPO/.git"

ARGS=(
    --path "$SHM_REPO"
    --revision "$REVISION"
    --url "$REPOSITORY_URL"
    --project-name "$PROJECT_NAME"
    --db-hostname "$DB_HOSTNAME"
    --db-port "$DB_PORT"
    --db-database "$DB_DATABASE"
)

if [ -n "$DB_USER" ] && [ "$DB_USER" != "None" ]; then
    ARGS+=(--db-user "$DB_USER")
fi
if [ -n "$DB_PASSWORD" ] && [ "$DB_PASSWORD" != "None" ]; then
    ARGS+=(--db-password "$DB_PASSWORD")
fi
if [ -n "$DB_AUTH" ] && [ "$DB_AUTH" != "None" ]; then
    ARGS+=(--db-authentication "$DB_AUTH")
fi
if [ -n "$SSL_ENABLED" ] && [ "$SSL_ENABLED" != "None" ]; then
    ARGS+=(--ssl)
fi
if [ -n "$LOG_LEVEL" ] && [ "$LOG_LEVEL" != "None" ]; then
    ARGS+=(--log-level "$LOG_LEVEL")
fi
if [ -n "$SKIP_REVISIONS" ] && [ "$SKIP_REVISIONS" != "None" ]; then
    ARGS+=(--skip-revisions "$SKIP_REVISIONS")
fi

APPTAINER_ARGS=(
    --no-home
    --bind "/shared/$USER:/shared/$USER"
    --bind "/dev/shm:/dev/shm"
    # Without this the JVM caps the RefactoringMiner heap at 25% of the SLURM memory limit.
    --env "JAVA_OPTS=-XX:MaxRAMPercentage=60"
)

if [ -n "${PYCOSHARK_DEV:-}" ]; then
    if [ ! -d "$PYCOSHARK_DEV" ]; then
        echo "ERROR: PYCOSHARK_DEV directory does not exist: $PYCOSHARK_DEV" >&2
        exit 1
    fi
    APPTAINER_ARGS+=(--bind "$PYCOSHARK_DEV:/pycoSHARK:ro" --env PYTHONPATH=/pycoSHARK)
fi

apptainer exec \
    "${APPTAINER_ARGS[@]}" \
    "$PLUGIN_PATH/refactoringSHARK.sif" \
    python3 /refactoringSHARK/smartshark_plugin.py "${ARGS[@]}"
