# Manufacturing quality data pipeline

A daily batch pipeline that takes machine sensor and production data, validates it, loads it into a PostgreSQL star schema, tests the result, and writes a quality report. Airflow schedules it, dbt builds the models, and everything runs in Docker.

```mermaid
flowchart LR
    A[AI4I 2020 source file] --> B[Daily landing files<br>sensor + production]
    B --> C{Python validation}
    C -->|valid units| D[(raw tables)]
    C -->|bad rows| E[(quarantine)]
    D --> F[dbt staging views]
    F --> G[dbt star schema and marts]
    G --> H[Quality report]
```

## Run it

You need Docker with Compose. On Windows, `pipeline.cmd` runs everything in your default WSL distribution. On Linux or macOS, use `./pipeline.sh` with the same commands.

```powershell
.\pipeline.cmd up       # build and start, then open http://localhost:8088
.\pipeline.cmd run      # start a run now, without waiting for the schedule
.\pipeline.cmd status   # containers and recent runs
.\pipeline.cmd test     # Python tests
.\pipeline.cmd dbt test # dbt data tests
.\pipeline.cmd sql "select * from marts.mart_failure_modes"
.\pipeline.cmd down     # stop (data is kept)
```

The first `up` creates `.env` with random local passwords. On first start Airflow runs the pipeline once by itself and loads every production day so far. The report is written to `reports/latest.md`.

To connect a SQL client, use host `localhost`, port `5434`, database and user `warehouse`, and `WAREHOUSE_PASSWORD` from `.env`.

## Schedule

The DAG `manufacturing_quality_daily` runs at 06:00 UTC and covers production up to the previous day. Each run loads whichever days are missing, so if the computer was off for three days, the next run loads all three. To load days again, trigger the DAG with `reprocess_from` set to the first day.

Airflow can only run while Docker is running. WSL shuts down when idle, so on a Windows PC the 06:00 run happens the next time WSL starts.

## Star schema

| Table | One row per |
|---|---|
| `fact_production` | produced unit, with sensor readings, power, strain and result |
| `fact_unit_failure` | unit and failure mode, because one unit can have several modes |
| `dim_date` | calendar day |
| `dim_product_grade` | product grade (Low, Medium, High) |
| `dim_tool` | cutting tool |
| `dim_failure_mode` | failure mode |

Three summary tables sit on top: `mart_daily_quality`, `mart_failure_modes` and `mart_grade_quality`.

## Data quality

- **Before loading:** each row is checked for missing values, types, physical limits, allowed values, duplicates, and a matching row in the other feed. Bad rows go to `ops.quarantine` with the reasons. If more than 5% of a day's units fail, none of that day is loaded and the run fails.
- **Loading:** each day is one transaction that replaces that day, so running it twice changes nothing.
- **After modelling:** dbt tests check keys, relationships, allowed values, and that every loaded unit reached the fact table.

One dbt test shows a warning on purpose. In the published dataset, 27 units have a failure flag that contradicts their failure modes: 9 are marked failed with no mode, and 18 have a random failure mode but are not marked failed. The pipeline keeps them, labels them in `label_status`, and fails if there are ever more than 27.

## What is simulated

The source is a synthetic dataset in one file, with no dates and no tool ids.

- **Dates** are assigned by this project: 100 units per day in the original order, starting 2026-10-01. The data therefore ends on 2027-01-08, and later runs find nothing new. Change `PIPELINE_START_DATE` in `.env` before the first run to move the window. Trends over time are not real trends.
- **The two feeds** are the columns of the one file, split into sensor and production files.
- **Tools** are inferred: when tool wear drops, a new tool is assumed.

No measurement or failure flag is changed. The original file has no invalid rows, so the quarantine is empty in normal runs. The tests corrupt copies of the files to show that it works.

## Data source

AI4I 2020 Predictive Maintenance Dataset, UCI Machine Learning Repository, https://doi.org/10.24432/C5HS5C, licensed CC BY 4.0.
