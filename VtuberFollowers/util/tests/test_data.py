from datetime import datetime

from data import (
    FollowerData,
    UserData,
    json_to_follower_data,
    json_to_user_data,
)


def make_user_json(login="alice", deleted_at=None):
    return {
        "id": "12345",
        "login": login,
        "createdAt": "2020-01-02T03:04:05+00:00",
        "deletedAt": deleted_at,
        "follows": {"totalCount": 42},
    }


def test_json_to_user_data_parses_fields():
    user = json_to_user_data(make_user_json())

    assert user == UserData(
        id=12345,
        login="alice",
        created_at=datetime.fromisoformat("2020-01-02T03:04:05+00:00"),
        deleted_at=None,
        follows_count=42,
    )


def test_json_to_user_data_parses_deleted_at():
    user = json_to_user_data(make_user_json(deleted_at="2023-05-06T07:08:09+00:00"))

    assert user.deleted_at == datetime.fromisoformat("2023-05-06T07:08:09+00:00")


def test_json_to_follower_data_with_node():
    edge = {
        "followedAt": "2024-02-03T04:05:06+00:00",
        "node": make_user_json(),
    }

    follower = json_to_follower_data(edge)

    assert follower == FollowerData(
        user=UserData(
            id=12345,
            login="alice",
            created_at=datetime.fromisoformat("2020-01-02T03:04:05+00:00"),
            deleted_at=None,
            follows_count=42,
        ),
        followed_at=datetime.fromisoformat("2024-02-03T04:05:06+00:00"),
    )


def test_json_to_follower_data_with_none_node():
    edge = {
        "followedAt": "2024-02-03T04:05:06+00:00",
        "node": None,
    }

    follower = json_to_follower_data(edge)

    assert follower.user is None
    assert follower.followed_at == datetime.fromisoformat("2024-02-03T04:05:06+00:00")
