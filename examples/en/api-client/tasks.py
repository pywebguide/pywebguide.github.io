import requests

URL = "https://pywebguide.github.io/assets/data/tasks.en.json"


def get_json(url):
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.HTTPError as error:
        print("The server responded with an error:", error.response.status_code)
        return None
    except requests.ConnectionError:
        print("Cannot reach the server")
        return None
    except requests.Timeout:
        print("The server did not respond within 10 seconds")
        return None
    return response.json()


if __name__ == "__main__":
    tasks = get_json(URL)
    if tasks is not None:
        print("Tasks:", len(tasks))
    get_json("https://pywebguide.github.io/assets/data/no-such-file.json")
    get_json("https://no-such-host.invalid/tasks.json")
