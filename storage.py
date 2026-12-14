
import sqlite3
from datetime import datetime, timezone


def initialize_database(db_path="monitoring.db"):

    connection = sqlite3.connect(db_path)

    try:
       
        query = """ CREATE TABLE IF NOT EXISTS monitoring_checks (
                    id INTEGER PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    url TEXT NOT NULL,
                    status TEXT NOT NULL,
                    http_code INTEGER,
                    duration_ms REAL NOT NULL
                ) """
        connection.execute(query)

        connection.commit()
        

    finally:
        connection.close()


def insert_monitoring_result(result, db_path="monitoring.db"):

    connection = sqlite3.connect(db_path)

    try:
        # TODO 1:
        # أنشئ timestamp باستخدام datetime.now(timezone.utc) 
        timestamp = datetime.now(timezone.utc).isoformat()

        http_code = result["http_code"]
        if http_code == "N/A":
            http_code = None
        # TODO 2:
        # أنشئ SQL INSERT باستخدام علامات ?
        query = """
                INSERT INTO monitoring_checks
                (timestamp, url, status, http_code, duration_ms)
                VALUES (?, ?, ?, ?, ?)
                """
        # TODO 3:
        # جهز values من بيانات result مع timestamp
        values = (
                    timestamp,
                    result["url"],
                    result["status"],
                    http_code,
                    result["duration_ms"],
                    
                )
        # TODO 4:
        # نفذ الاستعلام باستخدام connection.execute()
        connection.execute(query,values)
        # TODO 5:
        # احفظ التغييرات باستخدام commit()
        connection.commit()

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
