import requests

import tasks


class FakeResponse:
    def __init__(self, status_code, data=None):
        self.status_code = status_code
        self.data = data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(response=self)

    def json(self):
        return self.data


def test_returns_data(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda url, timeout: FakeResponse(200, [{"id": 1}]))
    assert tasks.get_json("https://example.com/tasks.json") == [{"id": 1}]


def test_http_error(monkeypatch, capsys):
    monkeypatch.setattr(requests, "get", lambda url, timeout: FakeResponse(404))
    assert tasks.get_json("https://example.com/nope.json") is None
    assert "404" in capsys.readouterr().out


def test_no_connection(monkeypatch, capsys):
    def broken(url, timeout):
        raise requests.ConnectionError()

    monkeypatch.setattr(requests, "get", broken)
    assert tasks.get_json("https://example.com/tasks.json") is None
    assert "Cannot reach" in capsys.readouterr().out
