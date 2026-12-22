"""Daily pipeline: land files, validate and load them, build and test the star schema, report."""

from datetime import datetime, timedelta, timezone

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param

VENV = "/home/airflow/pipeline-venv/bin"
# Each run covers production up to the day before it runs.
STEP_ENV = {
    "PROCESS_THROUGH": "{{ (dag_run.run_after - macros.timedelta(days=1)).strftime('%Y-%m-%d') }}",
    "REPROCESS_FROM": "{{ params.reprocess_from or '' }}",
}


def step(name: str, command: str, env: dict | None = None) -> BashOperator:
    return BashOperator(task_id=name, bash_command=command, env=env, append_env=True)


with DAG(
    dag_id="manufacturing_quality_daily",
    description=__doc__,
    schedule="0 6 * * *",
    start_date=datetime(2026, 10, 2, tzinfo=timezone.utc),
    catchup=False,  # The extract step finds and loads every missed day in one run.
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=1),
        "execution_timeout": timedelta(minutes=15),
    },
    params={
        "reprocess_from": Param(
            None,
            type=["null", "string"],
            format="date",
            description="Load this production day and all later ones again.",
        )
    },
    tags=["manufacturing", "quality"],
) as dag:
    extract = step("extract_to_landing", f"{VENV}/python -m quality_pipeline extract", STEP_ENV)
    load = step("validate_and_load", f"{VENV}/python -m quality_pipeline load", STEP_ENV)
    staging = step(
        "dbt_build_staging",
        f"cd /opt/project/dbt && {VENV}/dbt build --select staging intermediate",
    )
    marts = step("dbt_build_marts", f"cd /opt/project/dbt && {VENV}/dbt build --select marts")
    report = step("write_report", f"{VENV}/python -m quality_pipeline report")

    extract >> load >> staging >> marts >> report
