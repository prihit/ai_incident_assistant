import os

import psycopg2
from psycopg2.extras import register_uuid
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():
    connection =  psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        # password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        connect_timeout = 3
    )
    register_uuid(conn_or_curs=connection)
    return connection
