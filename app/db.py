import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()
DATABASE_URL = os.environ["DATABASE_URL"]


def init_db(conn):

    conn.execute(
        """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
    )

    conn.execute(
        """
            CREATE TABLE IF NOT EXISTS applications (
                id SERIAL PRIMARY KEY,
                company TEXT NOT NULL,
                position TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'saved',
                user_id INTEGER NOT NULL REFERENCES users(id)
            )
            """
    )
    conn.commit()


def get_db():
    conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
    init_db(conn)
    try:
        yield conn
    finally:
        conn.close()
