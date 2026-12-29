
import sqlite3
import pandas as pd
from pathlib import Path
import re


# Database location
DATABASE_PATH = Path("data/datapilot.db")


def get_connection():
    """
    Create a connection to the SQLite database.
    """

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    return sqlite3.connect(DATABASE_PATH)


def save_dataframe_to_sqlite(df, table_name):
    """
    Save a Pandas DataFrame into an SQLite table.
    """

    # Validate table name
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table_name):
        raise ValueError("Invalid table name")

    if df.empty:
        raise ValueError("Cannot save an empty dataset")

    connection = get_connection()

    try:
        df.to_sql(
            table_name,
            connection,
            if_exists="replace",
            index=False
        )

        return True

    finally:
        connection.close()


def get_database_tables():
    """
    Return all tables in the database.
    """

    connection = get_connection()

    try:
        query = """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        ORDER BY name
        """

        return pd.read_sql_query(query, connection)

    finally:
        connection.close()


def read_table(table_name):
    """
    Read records from an SQLite table.
    """

    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table_name):
        raise ValueError("Invalid table name")

    connection = get_connection()

    try:
        query = f'SELECT * FROM "{table_name}"'

        return pd.read_sql_query(query, connection)

    finally:
        connection.close()



def execute_sql_query(query):
    """
    Execute read-only SQL queries and return results.
    """

    import re

    query = query.strip()

    if not query:
        raise ValueError("Please enter an SQL query.")

    # Allow SELECT and WITH queries, including newlines
    if not re.match(r"^(SELECT|WITH)\b", query, re.IGNORECASE):
        raise ValueError(
            "Only SELECT and WITH queries are allowed."
        )

    # Reject multiple SQL statements
    cleaned_query = query.rstrip().rstrip(";")

    if ";" in cleaned_query:
        raise ValueError(
            "Only one SQL query is allowed at a time."
        )

    connection = get_connection()

    try:
        connection.execute("PRAGMA query_only = ON")

        result = pd.read_sql_query(
            query,
            connection
        )

        return result

    finally:
        connection.close()
