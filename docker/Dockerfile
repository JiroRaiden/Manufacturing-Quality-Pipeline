FROM apache/airflow:3.4.1-python3.12

# dbt and the ingestion code live in their own virtualenv, so their
# dependencies can never conflict with Airflow's pinned ones.
COPY docker/requirements.txt /tmp/requirements.txt
RUN python -m venv /home/airflow/pipeline-venv \
 && /home/airflow/pipeline-venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt
