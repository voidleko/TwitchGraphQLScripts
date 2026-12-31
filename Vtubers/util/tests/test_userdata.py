import json
from datetime import datetime
from unittest.mock import Mock

from data import UserData
from userdata import (
    API_CLIENT_ID,
    API_URL,
    get_userdata,
    get_userdata_by_login,
    send_request,
)


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.status_code = status_code
        self.text = json.dumps(payload)

    def json(self):
        return json.loads(self.text)


def make_user_payload(login="alice", deleted_at=None):
    return {
        "data": {
            "user": {
                "id": "12345",
                "login": login,
                "createdAt": "2020-01-02T03:04:05+00:00",
                "deletedAt": deleted_at,
                "follows": {"totalCount": 42},
            }
        }
    }


def test_send_request_by_login_builds_payload():
    session = Mock()
    success = FakeResponse({"data": {}})
    session.post.return_value = success

    response = send_request(session=session, login="alice")

    assert response is success
    call = session.post.call_args
    assert call.kwargs["url"] == API_URL
    assert call.kwargs["headers"] == {"Client-ID": API_CLIENT_ID}
    assert call.kwargs["json"]["variables"] == {"login": "alice", "id": None}


def test_send_request_by_id_converts_id_to_string():
    session = Mock()
    session.post.return_value = FakeResponse({"data": {}})

    send_request(session=session, id=12345)

    call = session.post.call_args
    assert call.kwargs["json"]["variables"] == {"login": None, "id": "12345"}


def test_send_request_retries_on_bad_status_and_graphql_errors(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("userdata.time.sleep", sleep)
    session = Mock()
    error = FakeResponse({"errors": [{"message": "temporary error"}]})
    success = FakeResponse({"data": {}})
    session.post.side_effect = [FakeResponse({}, status_code=500), error, success]

    response = send_request(session, login="alice", repeat_times=4, repeat_delay=0.25)

    assert response is success
    assert session.post.call_count == 3
    assert sleep.call_count == 2
    sleep.assert_called_with(0.25)


def test_send_request_returns_none_after_retries(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("userdata.time.sleep", sleep)
    session = Mock()
    session.post.return_value = FakeResponse({}, status_code=503)

    response = send_request(session, login="alice", repeat_times=2, repeat_delay=0.01)

    assert response is None
    assert session.post.call_count == 2
    sleep.assert_called_once_with(0.01)


def test_get_userdata_by_login_parses_user(monkeypatch):
    session = Mock()
    session.post.return_value = FakeResponse(make_user_payload())
    monkeypatch.setattr("userdata.requests.Session", Mock(return_value=session))

    user = get_userdata_by_login("alice")

    assert user == UserData(
        id=12345,
        login="alice",
        created_at=datetime.fromisoformat("2020-01-02T03:04:05+00:00"),
        deleted_at=None,
        follows_count=42,
    )
    variables = session.post.call_args.kwargs["json"]["variables"]
    assert variables == {"login": "alice", "id": None}


def test_get_userdata_by_login_returns_none_for_unknown_user(monkeypatch):
    session = Mock()
    session.post.return_value = FakeResponse({"data": {"user": None}})
    monkeypatch.setattr("userdata.requests.Session", Mock(return_value=session))

    assert get_userdata_by_login("missing") is None


def test_get_userdata_by_id_parses_deleted_user(monkeypatch):
    session = Mock()
    session.post.return_value = FakeResponse(
        make_user_payload(deleted_at="2023-05-06T07:08:09+00:00")
    )
    monkeypatch.setattr("userdata.requests.Session", Mock(return_value=session))

    user = get_userdata(12345)

    assert user.id == 12345
    assert user.login == "alice"
    assert user.deleted_at == datetime.fromisoformat("2023-05-06T07:08:09+00:00")
    variables = session.post.call_args.kwargs["json"]["variables"]
    assert variables == {"login": None, "id": "12345"}


def test_get_userdata_returns_none_for_unknown_id(monkeypatch):
    session = Mock()
    session.post.return_value = FakeResponse({"data": {"user": None}})
    monkeypatch.setattr("userdata.requests.Session", Mock(return_value=session))

    assert get_userdata(999) is None
