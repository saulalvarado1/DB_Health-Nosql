#!/bin/sh
# Run against a newly migrated, disposable PostgreSQL cluster.
set -eu
test "${PGDATABASE:-}" = backup_fixture
dir=$(mktemp -d)
trap 'rm -f "$dir"/db.dump "$dir"/checksum; rmdir "$dir"' EXIT
cd "$dir"
psql -Xq -v ON_ERROR_STOP=1 -c "INSERT INTO users(id,email,password_hash,is_active) VALUES ('00000000-0000-4000-8000-000000000001','dr@example.invalid','fixture',true);"
pg_dump -Fc -f db.dump
sha256sum db.dump > checksum
sha256sum -c checksum >&2
createdb backup_restored
start=$(date +%s)
pg_restore --single-transaction -d backup_restored db.dump
elapsed=$(( $(date +%s) - start ))
snapshot() {
  psql -XAtq -v ON_ERROR_STOP=1 -d "$1" <<'SQL'
SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename;
SELECT version_num FROM alembic_version ORDER BY version_num;
SELECT count(*) FROM users WHERE email='dr@example.invalid';
SQL
}
test "$(snapshot backup_fixture)" = "$(snapshot backup_restored)"
test "$(psql -XAtq -d backup_restored -c "SELECT count(*) FROM users WHERE email='dr@example.invalid'")" = 1
printf '# Ensayo de recuperación\n\nPostgreSQL %s. SHA-256 verificado. Tablas, revisión Alembic y fila testigo comprobadas. Restauración en %s s.\n' "$(psql -XAtq -c 'SHOW server_version')" "$elapsed"
