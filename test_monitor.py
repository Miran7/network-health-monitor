from monitor import get_check, check_service, get_services, main, load_services
from unittest.mock import patch
import requests
import pytest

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
