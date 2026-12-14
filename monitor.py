import requests
import time
import os
import yaml
import json
from datetime import datetime, timezone
from storage import initialize_database, insert_monitoring_result

# def load_services(path="services.yaml"):

#     with open(path, "r", encoding="utf-8") as file:
#         config = yaml.safe_load(file)
#     if config is not None:
#         urls = []

#         services = config["services"]

#         for service in services:
#             urls.append(service["url"])
#             return urls
#     else:
#         raise ValueError("Empty")


def load_services(path="services.yaml"):

    with open(path, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if config is None:
        raise ValueError("Configuration file is empty")
    if "services" not in config:
        raise ValueError("Missing services key in configuration")

    urls = []

    services = config["services"]

    if not isinstance(services, list):
        raise ValueError("services must be a list")


    if not services:
        raise ValueError("services list is empty")

    for service in services:
        if not isinstance(service, dict):
            raise ValueError("service entry must be a dictionary")
        url = service.get("url")
        name = service.get("name", "Unknown")


        if not isinstance(url, str) or not url.strip():
            raise ValueError(f"Missing or invalid url for service: {name}")

        url = url.strip()

        if not url.startswith(("http://", "https://")):
            raise ValueError(f"Unsupported URL scheme for service: {name}")

        urls.append(url)


    return urls

def detect_state_changes(previous_statuses, current_results):

    changes = []

    for result in current_results:
        url = result["url"]
        current_status = result["status"]

        previous_status = previous_statuses.get(url)

        if previous_status is not None and current_status != previous_status:
            changes.append({
                "url": url,
                "previous_status": previous_status,
                "current_status": current_status
            })

    return changes

def update_previous_statuses(previous_statuses, current_results):
    for result in current_results:
        url = result["url"]
        status = result["status"]

        previous_statuses[url] = status

def check_service(url):
    check = get_check(url)
    start = time.perf_counter()

    try:

        response = requests.get(url, timeout=5)


    except requests.exceptions.RequestException as error:
        print(f"Request failed: {error}")

    else:
        check["http_code"] = response.status_code
        if 200 <= check["http_code"] < 400:
            check["status"] = "UP"

    end = time.perf_counter()
    duration_mss = (end - start) * 1000
    check["duration_ms"] = duration_mss

    return check

def get_check(url):
    check = {
        "url": url,
        "status": "DOWN",
        "http_code": "N/A",
        "duration_ms": 0
    }
    return check

def get_services():
    # services = [
    #     "https://example.com",
    #     "http://127.0.0.1:8000",
    #     "http://127.0.0.1:9999",
    #     "http://127.0.0.1:8000/not_found_123"
    # ]

    custom_url = os.getenv("SERVICE_URL")

    if custom_url:
        return [custom_url]

    services = load_services()

    return services

def run_monitoring_cycle(previous_statuses):

    results = collect_results()

    d_changes = detect_state_changes(previous_statuses, results)

    update_previous_statuses(previous_statuses, results)

    return results, d_changes

def run_continuously(interval_seconds=60):

    previous_statuses = {}
    db_path = os.getenv("MONITOR_DB_PATH", "monitoring.db")
    initialize_database(db_path)

    try:

        while True:
            results, changes = run_monitoring_cycle(previous_statuses)

            save_monitoring_history(results)
            for result in results:
                insert_monitoring_result(result, db_path)

            for change in changes:
                print(
                    f"STATE CHANGE: {change['url']} | "
                    f"{change['previous_status']} -> {change['current_status']}"
                )

            time.sleep(interval_seconds)

    except KeyboardInterrupt:
        print("Monitoring stopped by user.")
        return 0


def save_monitoring_history(results, path="monitoring_history.jsonl"):

    with open(path, "a", encoding="utf-8") as file:

        for result in results:

            record = result.copy()

            record["timestamp"] = datetime.now(
                timezone.utc
            ).isoformat()
            json_text = json.dumps(record)
            file.write(json_text + "\n")

def collect_results():

    services = get_services()
    service_results = []

    for url in services:
        result = check_service(url)
        service_results.append(result)

    return service_results

def main():
    service_results = collect_results()

    number_of_result = len(service_results)


    print("\n-------------------------")
    print("NETWORK MONITORING REPORT")
    print("-------------------------\n")


    for result in service_results:

        print(f"Service Results: {result['url']}")
        print("HTTP Status:", result["http_code"])
        print(f"Status: {result["status"]}")
        print(f"Response Time: {result['duration_ms']:.2f} ms\n")


    up_counter = 0
    down_counter = 0
    for result in service_results:
        if result["status"] == "UP":
            up_counter += 1
        else:
            down_counter += 1
    if number_of_result > 0:
            availability_rate = up_counter / number_of_result * 100
    else:
            availability_rate = 0

    print("-------------------------\n")
    print(f"Total Services: {number_of_result}")
    print(f"Up: {up_counter}")
    print(f"Down: {down_counter}")
    print(f"Availability: {availability_rate:.2f}%")

    if down_counter > 0:
        return 1

    return 0

if __name__ == "__main__":
    raise SystemExit(main())

