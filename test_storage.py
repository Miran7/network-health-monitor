
import sqlite3
from storage import initialize_database, insert_monitoring_result


def test_initialize_database(tmp_path):

    db_path = tmp_path / "test_monitoring.db"

    initialize_database(db_path)

    connection = sqlite3.connect(db_path)

    try:
        query = """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name = 'monitoring_checks'
        """

        result = connection.execute(query).fetchone()

        assert result == ("monitoring_checks",)

    finally:
        connection.close()



def test_insert_monitoring_result_up(tmp_path):

    db_path = tmp_path / "test_monitoring.db"

    initialize_database(db_path)

    result = {
        "url": "https://example.com",
        "status": "UP",
        "http_code": 200,
        "duration_ms": 145.7
    }

    insert_monitoring_result(result, db_path)

    connection = sqlite3.connect(db_path)

    try:
        query = """
        SELECT url, status, http_code, duration_ms
        FROM monitoring_checks
        """

        results = connection.execute(query).fetchone()

        assert results == (
            "https://example.com",
            "UP",
            200,
            145.7
        )

    finally:
        connection.close()


def test_insert_monitoring_result_down(tmp_path):

    db_path = tmp_path / "test_monitoring.db"

    initialize_database(db_path)

    result = {
        "url": "http://127.0.0.1:9999",
        "status": "DOWN",
        "http_code": "N/A",
        "duration_ms": 0
    }

    # TODO 1:
    # استدعِ insert_monitoring_result()
    insert_monitoring_result(result, db_path)


    connection = sqlite3.connect(db_path)

    try:
        # TODO 2:
        # استرجع url, status, http_code, duration_ms

        query = """
        SELECT url, status, http_code, duration_ms
        FROM monitoring_checks
        """

        # TODO 3:
        # نفذ الاستعلام باستخدام fetchone()
        results = connection.execute(query).fetchone()

        assert results == (
            "http://127.0.0.1:9999",
            "DOWN",
            None,
            0
        )
        # TODO 4:
        # استخدم assert للتحقق من القيم الأربع
        # تذكر أن http_code المتوقع هو None

        

    finally:
        connection.close()
