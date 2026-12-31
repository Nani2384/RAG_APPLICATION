#!/bin/sh
set -eu

# Ensure local storage directories exist
mkdir -p "${UPLOAD_DIR:-/tmp/rag_uploads}"
FAISS_DIR=$(dirname "${FAISS_INDEX_PATH:-/app/storage/faiss_index}")
mkdir -p "${FAISS_DIR}"

# Ensure SQLite parent directory exists if DATABASE_URL points to a file
case "${DATABASE_URL:-}" in
    sqlite*///*)
        DB_FILE=$(echo "${DATABASE_URL}" | sed -E 's|^sqlite[^:]*:///||')
        if [ -n "${DB_FILE}" ] && [ "${DB_FILE}" != ":memory:" ]; then
            mkdir -p "$(dirname "${DB_FILE}")"
        fi
        ;;
esac

# Run Alembic database migrations automatically on startup unless skipped
if [ "${SKIP_MIGRATIONS:-false}" != "true" ]; then
    echo "Running Alembic migrations..."
    alembic upgrade head
fi

APP_PORT="${PORT:-8000}"
echo "Starting FastAPI server on 0.0.0.0:${APP_PORT}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${APP_PORT}" --proxy-headers --forwarded-allow-ips="*"
