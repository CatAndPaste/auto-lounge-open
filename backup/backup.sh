#!/bin/sh
set -eu

DB_HOST="${POSTGRES_HOST:-db}"
DB_PORT="${POSTGRES_PORT:-5432}"
DB_USER="${POSTGRES_USER}"
DB_NAME="${POSTGRES_DB}"
MAX_FILES="${BACKUP_MAX_FILES:-10}"

mkdir -p /backups

timestamp="$(date +'%d%m%H%M%S')"
outfile="dump_${timestamp}.sql.gz"

PGPASSWORD="${POSTGRES_PASSWORD}" pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" "$DB_NAME" \
  | gzip > "/backups/$outfile"

ls -1t /backups/dump_*.sql.gz 2>/dev/null | tail -n +"$((MAX_FILES + 1))" | xargs -r rm -f
