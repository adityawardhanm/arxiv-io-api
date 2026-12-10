# built by aditywardhanm
# You need a Kaggle API Key to run this code.

import subprocess
import os
import psycopg
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

dataset_name = 'Cornell-University/arxiv'        
dataset = 'arxiv'                                   

def get_db_connection():
    return psycopg.connect(
        host=os.environ["PGHOST"],
        port=os.environ["PGPORT"],
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=os.environ["PGPASSWORD"],
    )


def week_check():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT finished_at FROM download_log WHERE status = 'success' ORDER BY finished_at DESC LIMIT 1"
            )
            row = cur.fetchone()
    if row is None:
        return True  # never run successfully before
    last_success = row[0]
    return datetime.now(timezone.utc) - last_success >= timedelta(days=7)


def run_download():
    download_command = f'kaggle datasets download -d {dataset_name}'
    subprocess.run(download_command, shell=True, check=True)
    unzip_command = f'unzip -o {dataset}.zip -d {os.getcwd()}'
    subprocess.run(unzip_command, shell=True, check=True)


def data_setup():
    started_at = datetime.now(timezone.utc)
    if not week_check():
        print("Download skipped. A week has not passed since the last successful run.")
        return

    try:
        run_download()
        status, detail = 'success', None
        print("Download and extraction completed successfully.")
    except Exception as e:
        status, detail = 'error', str(e)
        print(f"Error during download or extraction: {e}")

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO download_log (started_at, finished_at, status, detail) VALUES (%s, %s, %s, %s)",
                (started_at, datetime.now(timezone.utc), status, detail),
            )
        conn.commit()


if __name__ == "__main__":
    data_setup()

