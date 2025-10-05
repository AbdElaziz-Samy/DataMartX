from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta

def run_python_transform():
    import subprocess
    subprocess.run(['python','/path/to/transform_and_scd.py'], check=True)

default_args = {
    'owner': 'team',
    'depends_on_past': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5)
}

with DAG('ecom_etl_pipeline', start_date=datetime(2025,9,1), schedule_interval='@daily', default_args=default_args, catchup=False) as dag:
    # example: Talend extraction could be invoked via shell script that runs Talend job
    t_extract = BashOperator(task_id='talend_extract', bash_command='bash /opt/jobs/run_talend_extract.sh')
    t_transform = PythonOperator(task_id='transform_and_scd', python_callable=run_python_transform)
    t_quality = BashOperator(task_id='quality_checks', bash_command='python /path/to/quality_checks.py')

    t_extract >> t_transform >> t_quality
