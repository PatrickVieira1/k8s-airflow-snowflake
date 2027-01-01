from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG(
    dag_id='snowflake_load',
    description='Insert a sample row into Snowflake on a schedule',
    schedule='@daily',
    start_date=datetime(2024, 3, 1),
    catchup=False,
    tags=['snowflake', 'kubernetes'],
) as dag:
    load = BashOperator(
        task_id='insert_sample_row',
        bash_command='python -m snowflake_loader.loader',
    )
