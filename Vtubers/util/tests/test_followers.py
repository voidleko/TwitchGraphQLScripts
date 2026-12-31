import json
from datetime import datetime
from unittest.mock import Mock

from data import FollowerData, UserData
from followers import (
    API_CLIENT_ID,
    API_URL,
    get_followers,
    send_request,
)


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.status_code = status_code
        self.text = json.dumps(payload)

    def json(self):
        return json.loads(self.text)


def make_edge(cursor, login, followed_at, node=True):
    return {
        "cursor": cursor,
        "followedAt": followed_at,
        "node": None
        if not node
        else {
            "id": "1",
            "login": login,
            "createdAt": "2020-01-01T00:00:00+00:00",
            "deletedAt": None,
            "follows": {"totalCount": 5},
        },
    }


def make_followers_payload(edges, has_next_page):
    return {
        "data": {
            "user": {
                "followers": {
                    "totalCount": len(edges),
                    "pageInfo": {"hasNextPage": has_next_page},
                    "edges": edges,
                }
            }
        }
    }


def test_send_request_retries_on_bad_status(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("followers.time.sleep", sleep)
    session = Mock()
    success = FakeResponse({"data": {}})
    session.post.side_effect = [FakeResponse({}, status_code=500), success]

    response = send_request(
        session=session,
        streamer="alice",
        cursor=None,
        log=False,
        repeat_times=3,
        repeat_delay=0.5,
    )

    assert response is success
    assert session.post.call_count == 2
    sleep.assert_called_once_with(0.5)
    call = session.post.call_args
    assert call.kwargs["url"] == API_URL
    assert call.kwargs["headers"] == {"Client-ID": API_CLIENT_ID}
    assert call.kwargs["json"]["variables"] == {"login": "alice", "after": None}


def test_send_request_retries_on_graphql_errors(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("followers.time.sleep", sleep)
    session = Mock()
    error = FakeResponse({"errors": [{"message": "blocked"}]})
    success = FakeResponse({"data": {}})
    session.post.side_effect = [error, error, success]

    response = send_request(session, "alice", "cursor", False, 5, 0.1)

    assert response is success
    assert session.post.call_count == 3
    assert sleep.call_count == 2


def test_send_request_returns_none_after_retries(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("followers.time.sleep", sleep)
    session = Mock()
    session.post.return_value = FakeResponse({}, status_code=503)

    response = send_request(session, "alice", None, False, 2, 0.01)

    assert response is None
    assert session.post.call_count == 2
    sleep.assert_called_once_with(0.01)


def test_get_followers_paginates_and_parses(monkeypatch):
    monkeypatch.setattr("followers.time.sleep", Mock())
    session = Mock()
    first_page = FakeResponse(
        make_followers_payload(
            [make_edge("c1", "bob", "2024-01-01T00:00:00+00:00")],
            has_next_page=True,
        )
    )
    second_page = FakeResponse(
        make_followers_payload(
            [make_edge("c2", "deleted", "2024-01-02T00:00:00+00:00", node=False)],
            has_next_page=False,
        )
    )
    session.post.side_effect = [first_page, second_page]
    monkeypatch.setattr("followers.requests.Session", Mock(return_value=session))

    result = get_followers("alice")

    assert len(result) == 2
    assert isinstance(result[0], FollowerData)
    assert result[0].user == UserData(
        id=1,
        login="bob",
        created_at=datetime.fromisoformat("2020-01-01T00:00:00+00:00"),
        deleted_at=None,
        follows_count=5,
    )
    assert result[1].user is None

    assert session.post.call_count == 2
    first_vars = session.post.call_args_list[0].kwargs["json"]["variables"]
    second_vars = session.post.call_args_list[1].kwargs["json"]["variables"]
    assert first_vars == {"login": "alice", "after": None}
    assert second_vars == {"login": "alice", "after": "c1"}


def test_get_followers_returns_none_on_request_failure(monkeypatch):
    monkeypatch.setattr("followers.time.sleep", Mock())
    session = Mock()
    session.post.return_value = FakeResponse({}, status_code=500)
    monkeypatch.setattr("followers.requests.Session", Mock(return_value=session))

    assert get_followers("alice", repeat_times=2, repeat_delay=0) is None


def test_get_followers_returns_none_on_malformed_response(monkeypatch):
    session = Mock()
    session.post.return_value = FakeResponse({"data": {"user": None}})
    monkeypatch.setattr("followers.requests.Session", Mock(return_value=session))

    assert get_followers("alice") is None
