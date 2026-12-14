from monitor import get_check, check_service, get_services, main, load_services, run_continuously, detect_state_changes, update_previous_statuses, run_monitoring_cycle
from unittest.mock import patch
import requests
import pytest
from unittest.mock import Mock
import json
from monitor import save_monitoring_history


def test_save_monitoring_history(tmp_path):

    history_file = tmp_path / "history.jsonl"

    results = [
        {
            "url": "http://web-server:8000",
            "status": "UP",
            "http_code": 200,
            "duration_ms": 5.2
        }
    ]

    save_monitoring_history(results, history_file)
    save_monitoring_history(results, history_file)

    lines = history_file.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 2

    first_record = json.loads(lines[0])

    assert first_record["url"] == "http://web-server:8000"
    assert first_record["status"] == "UP"
    assert first_record["http_code"] == 200
    assert "timestamp" in first_record


# def test_continuous_monitoring_detects_changes(capsys):

#     simulated_results = [
#         [{"url": "server1", "status": "UP"}],
#         [{"url": "server1", "status": "DOWN"}],
#         [{"url": "server1", "status": "UP"}]
#     ]

#     with patch(
#         "monitor.collect_results",
#         side_effect=simulated_results
#     ) as mock_collect:

#         with patch(
#             "monitor.time.sleep",
#             side_effect=[None, None, KeyboardInterrupt]
#         ) as mock_sleep:

#             # with pytest.raises(KeyboardInterrupt):
#                  run_continuously(5)

#     output = capsys.readouterr().out
#     assert output
#     # أضف Assertions هنا


def test_continuous_monitoring_detects_changes(capsys):

    simulated_results = [
        [{"url": "server1", "status": "UP"}],
        [{"url": "server1", "status": "DOWN"}],
        [{"url": "server1", "status": "UP"}]
    ]

    with (
        patch("monitor.initialize_database") as mock_init,
        patch("monitor.insert_monitoring_result") as mock_insert,
        patch("monitor.save_monitoring_history") as mock_save,
        patch(
            "monitor.collect_results",
            side_effect=simulated_results
        ) as mock_collect,
        patch(
            "monitor.time.sleep",
            side_effect=[None, None, KeyboardInterrupt]
        ) as mock_sleep,
    ):

        result = run_continuously(5)

    output = capsys.readouterr().out

    assert result == 0

    mock_init.assert_called_once_with("monitoring.db")

    assert mock_collect.call_count == 3
    assert mock_insert.call_count == 3
    assert mock_save.call_count == 3
    assert mock_sleep.call_count == 3

    assert "UP -> DOWN" in output
    assert "DOWN -> UP" in output
    assert output.count("STATE CHANGE:") == 2


def test_service_url_override(monkeypatch):

    monkeypatch.setenv(
        "SERVICE_URL",
        "http://web-server:8000"
    )

    result = get_services()

    assert result == ["http://web-server:8000"]

# def test_default_services(monkeypatch):

#     with patch("monitor.load_services") as mock_load:

#         monkeypatch.delenv("SERVICE_URL", raising=False)

#         mock_load.assert_not_called()

#         result = get_services()

#         assert len(result) == 4

#         assert "https://example.com" in result

#         assert "http://127.0.0.1:9999" in result


def test_default_services(monkeypatch):

    monkeypatch.delenv("SERVICE_URL", raising=False)

    with patch("monitor.load_services") as mock_load:

        mock_load.return_value = [
            "https://example.com",
            "http://api:8000"
        ]

        result = get_services()

        assert result

        assert load_services()



def test_connection_error():
    with patch("monitor.requests.get") as mock_get:

        mock_get.side_effect = requests.exceptions.ConnectionError(
            "Connection refused"
        )

        result = check_service("http://127.0.0.1:8000/not_found_123")

        assert result["status"] == "DOWN"
        assert result["http_code"] == "N/A"

def test_timeout():
    with patch("monitor.requests.get") as mock_get:

        mock_get.side_effect = requests.exceptions.Timeout(
            "Timeout"
        )


        result = check_service("http://127.0.0.1:9999")

        mock_get.assert_called_once_with(
                            "http://127.0.0.1:9999",
                            timeout=5
                                )

        assert result["status"] == "DOWN"
        assert result["http_code"] == "N/A"
        assert result["duration_ms"] >= 0



def test_default_status():
    result = get_check("https://example.com")

    assert result["status"] == "DOWN"



def test_service_up():

    with patch("monitor.requests.get") as mock_get:

        mock_get.return_value.status_code = 200

        result = check_service("https://example.com")

        assert result["status"] == "UP"
        assert result["http_code"] == 200

def test_service_down():
    with patch("monitor.requests.get") as mock_get:

        mock_get.return_value.status_code = 500

        result = check_service("http://127.0.0.1:9999")

        assert result["status"] == "DOWN"
        assert result["http_code"] == 500

def test_main_success_exit_code():

    with patch("monitor.get_services") as mock_services:
        with patch("monitor.check_service") as mock_check:

            mock_services.return_value = ["http://test-server:8000"]

            mock_check.return_value = {
                "url": "http://test-server:8000",
                "status": "UP",
                "http_code": 200,
                "duration_ms": 5.0
            }

            result = main()

            assert result == 0

def test_main_failure_exit_code():

    with patch("monitor.get_services") as mock_services:
        with patch("monitor.check_service") as mock_check:

            mock_services.return_value = ["http://test-server:9999"]

            mock_check.return_value = {
                "url": "http://test-server:9999",
                "status": "DOWN",
                "http_code": "N/A",
                "duration_ms": 3.0
            }

            result = main()
            assert result == 1


def test_load_services_from_yaml(tmp_path):

    config_file = tmp_path / "test_services.yaml"

    config_file.write_text(
        """\
services:
  - name: Website
    url: https://example.com
  - name: API
    url: http://api:8000
""",
        encoding="utf-8"
    )

    result = load_services(config_file)

    assert result == [
        "https://example.com",
        "http://api:8000"
    ]

def test_load_services_empty_file(tmp_path):

    config_file = tmp_path / "empty.yaml"

    config_file.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="empty"):
        load_services(config_file)

def test_load_services_missing_key(tmp_path):

    config_file = tmp_path / "missing_key.yaml"

    config_file.write_text(
        """\
settings:
  interval: 60
""",
        encoding="utf-8"
    )

    with pytest.raises(ValueError, match="services"):
        load_services(config_file)


def test_load_services_missing_url(tmp_path):

    config_file = tmp_path / "missing_url.yaml"

    config_file.write_text(
        """\
services:
  - name: Website
    url: https://example.com

  - name: Database API
""",
        encoding="utf-8"
    )

    with pytest.raises(ValueError, match="Database API"):
        load_services(config_file)


def test_load_services_missing_url_other_service(tmp_path):

    config_file = tmp_path / "missing_url.yaml"

    config_file.write_text(
        """\
services:
  - name: Website
    url: https://example.com

  - name: Payment API
""",
        encoding="utf-8"
    )

    with pytest.raises(ValueError, match="Payment API"):
        load_services(config_file)

def test_load_services_empty_url(tmp_path):

    config_file = tmp_path / "empty_url.yaml"

    config_file.write_text(
        """\
services:
  - name: Payment API
    url: ""
""",
        encoding="utf-8"
    )

    with pytest.raises(ValueError, match="Payment API"):
        load_services(config_file)


@pytest.mark.parametrize(
    "invalid_url",
    ["", "   ", 12345]
)
def test_load_services_invalid_url(tmp_path, invalid_url):

    config_file = tmp_path / "invalid.yaml"

    config_file.write_text(
        f"""\
services:
  - name: Payment API
    url: {repr(invalid_url)}
""",
        encoding="utf-8"
    )

    with pytest.raises(ValueError, match="Payment API"):
        load_services(config_file)


@pytest.mark.parametrize(
    "invalid_url",
    [
        "ftp://server.com",
        "example.com"
    ]
)
def test_load_services_invalid_scheme(tmp_path, invalid_url):

    config_file = tmp_path / "invalid_scheme.yaml"

    config_file.write_text(
        f"""\
services:
  - name: Payment API
    url: {invalid_url}
""",
        encoding="utf-8"
    )

    with pytest.raises(ValueError, match="Payment API"):
        load_services(config_file)

def test_get_services_uses_yaml(monkeypatch):

    monkeypatch.delenv("SERVICE_URL", raising=False)

    with patch("monitor.load_services") as mock_load:

        mock_load.return_value = [
            "https://example.com",
            "http://api:8000"
        ]

        result = get_services()

        assert result == [
            "https://example.com",
            "http://api:8000"
        ]

        mock_load.assert_called_once_with()


def test_load_services_empty_list(tmp_path):

    config_file = tmp_path / "empty_services.yaml"

    config_file.write_text(
        "services: []\n",
        encoding="utf-8"
    )

    with pytest.raises(ValueError, match="services"):
        load_services(config_file)


def test_load_services_invalid_type(tmp_path):

    config_file = tmp_path / "invalid_type.yaml"

    config_file.write_text(
        'services: "hello"\n',
        encoding="utf-8"
    )

    with pytest.raises(ValueError, match="services"):
        load_services(config_file)

def test_load_services_invalid_service_entry(tmp_path):

    config_file = tmp_path / "invalid_entry.yaml"

    config_file.write_text(
        """\
services:
  - name: Web Server
    url: http://web-server:8000

  - hello
""",
        encoding="utf-8"
    )

    with pytest.raises(ValueError, match="service"):
        load_services(config_file)

# def test_run_continuously():
#     with patch("monitor.main") as mock_main:
#         with patch("monitor.time.sleep", side_effect=KeyboardInterrupt) as mock_sleep:

#             mock_main.return_value = 0

#             with pytest.raises(KeyboardInterrupt):
#                 run_continuously(5)

#             mock_main.assert_called_once_with()
#             mock_sleep.assert_called_once_with(5)

def test_run_continuously():

    with (
        patch("monitor.initialize_database") as mock_init,
        patch("monitor.insert_monitoring_result") as mock_insert,
        patch(
            "monitor.run_monitoring_cycle",
            return_value=([], [])
        ) as mock_cycle,
        patch("monitor.save_monitoring_history") as mock_save,
        patch(
            "monitor.time.sleep",
            side_effect=KeyboardInterrupt
        ) as mock_sleep,
    ):

        result = run_continuously(5)

        assert result == 0

        mock_init.assert_called_once_with()
        mock_cycle.assert_called_once_with({})
        mock_save.assert_called_once_with([])
        mock_insert.assert_not_called()
        mock_sleep.assert_called_once_with(5)


def test_detect_state_changes_up_to_down():

    previous_statuses = {
        "http://web-server:8000": "UP"
    }

    current_results = [
        {
            "url": "http://web-server:8000",
            "status": "DOWN"
        }
    ]

    changes = detect_state_changes(
        previous_statuses,
        current_results
    )

    assert changes == [
        {
            "url": "http://web-server:8000",
            "previous_status": "UP",
            "current_status": "DOWN"
        }
    ]


def test_detect_state_changes_down_to_up():

    previous_statuses = {
        "http://web-server:8000": "DOWN"
    }

    current_results = [
        {
            "url": "http://web-server:8000",
            "status": "UP"
        }
    ]

    changes = detect_state_changes(
        previous_statuses,
        current_results
    )

    assert changes == [
        {
            "url": "http://web-server:8000",
            "previous_status": "DOWN",
            "current_status": "UP"
        }
    ]
def test_detect_state_changes_first_check():
    previous_statuses = {}

    current_results = [
            {
                "url": "http://web-server:8000",
                "status": "UP"
            }
        ]

    changes = detect_state_changes(
            previous_statuses,
            current_results
        )

    assert changes == []


def test_update_previous_statuses():

    previous_statuses = {
        "server1": "UP"
    }

    current_results = [
        {"url": "server1", "status": "DOWN"},
        {"url": "server2", "status": "UP"}
    ]

    update_previous_statuses(
        previous_statuses,
        current_results
    )

    assert previous_statuses == {
        "server1": "DOWN",
        "server2": "UP"
    }

def test_run_monitoring_cycle():

    previous_statuses = {
        "http://web-server:8000": "UP"
    }

    current_results = [
        {
            "url": "http://web-server:8000",
            "status": "DOWN"
        }
    ]

    with patch("monitor.collect_results", return_value=current_results):

        results, changes = run_monitoring_cycle(previous_statuses)

    assert results == current_results

    assert changes == [
        {
            "url": "http://web-server:8000",
            "previous_status": "UP",
            "current_status": "DOWN"
        }
    ]

    assert previous_statuses == {
        "http://web-server:8000": "DOWN"
    }

def test_run_continuously():

    with patch("monitor.run_monitoring_cycle", return_value=([], [])) as mock_cycle:
        with patch("monitor.time.sleep", side_effect=KeyboardInterrupt) as mock_sleep:
            with patch("monitor.save_monitoring_history") as mock_save:

                result = run_continuously(5)

                assert result == 0

                mock_cycle.assert_called_once_with({})
                mock_sleep.assert_called_once_with(5)
                mock_save.assert_called_once_with([])
