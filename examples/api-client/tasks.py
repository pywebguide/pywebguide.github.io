import requests

URL = "https://pywebguide.github.io/assets/data/tasks.json"


def get_json(url):
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.HTTPError as error:
        print("Сервер ответил ошибкой:", error.response.status_code)
        return None
    except requests.ConnectionError:
        print("Нет связи с сервером")
        return None
    except requests.Timeout:
        print("Сервер не ответил за 10 секунд")
        return None
    return response.json()


if __name__ == "__main__":
    tasks = get_json(URL)
    if tasks is not None:
        print("Задач:", len(tasks))
    get_json("https://pywebguide.github.io/assets/data/no-such-file.json")
    get_json("https://no-such-host.invalid/tasks.json")
