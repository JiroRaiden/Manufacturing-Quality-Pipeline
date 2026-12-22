#!/usr/bin/env bash
# One entry point for everything. On Windows use pipeline.cmd, which calls this in WSL.
set -euo pipefail
cd "$(dirname "$0")"

DAG=manufacturing_quality_daily
VENV=/home/airflow/pipeline-venv/bin
in_airflow() { docker compose exec -T airflow-scheduler "$@"; }

create_env() {
  [ -f .env ] && return
  while IFS= read -r line; do
    case "$line" in
      *=generate-fernet) echo "${line%%=*}=$(head -c 32 /dev/urandom | base64 | tr '+/' '-_')" ;;
      *=generate) echo "${line%%=*}=$(head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n')" ;;
      *) echo "$line" ;;
    esac
  done < .env.example > .env
  echo "Created .env with random local passwords."
}

create_env
mkdir -p data/landing reports

case "${1:-help}" in
  up)     docker compose up -d --build --wait postgres airflow-api airflow-scheduler airflow-dag-processor
          echo "Airflow: http://localhost:$(grep ^AIRFLOW_PORT= .env | cut -d= -f2)" ;;
  run)    in_airflow airflow dags trigger "$DAG" ;;
  status) docker compose ps
          in_airflow airflow dags list-runs "$DAG" ;;
  test)   in_airflow "$VENV/python" -m pytest -p no:cacheprovider /opt/project/tests -v ;;
  dbt)    shift; in_airflow bash -c 'cd /opt/project/dbt && exec "$@"' _ "$VENV/dbt" "$@" ;;
  sql)    shift; docker compose exec -T postgres psql -U warehouse -d warehouse ${1:+-c "$*"} ;;
  logs)   docker compose logs --tail 100 ;;
  down)   docker compose down ;;
  *)      echo "Usage: pipeline {up|run|status|test|dbt ...|sql \"...\"|logs|down}" ;;
esac
