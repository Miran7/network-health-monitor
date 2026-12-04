import requests
import time
import os
import yaml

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

def main():
    services = get_services()
    service_results = []

    for url in services:
        result = check_service(url)
        service_results.append(result)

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

