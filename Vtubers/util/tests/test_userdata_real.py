from datetime import datetime

from userdata import get_userdata, get_userdata_by_login

NYAMURAS_ID = 121607683
NYAMURAS_CREATED_AT = datetime.fromisoformat("2016-04-12T13:19:30.896955+00:00")


def test_get_userdata_by_login_real_user_nyamuras():
    user = get_userdata_by_login("nyamuras")

    assert user is not None
    assert user.id == NYAMURAS_ID
    assert user.login == "nyamuras"
    assert user.created_at == NYAMURAS_CREATED_AT
    assert user.deleted_at is None
    assert user.follows_count >= 0


def test_get_userdata_by_id_real_user_nyamuras():
    user = get_userdata(NYAMURAS_ID)

    assert user is not None
    assert user.id == NYAMURAS_ID
    assert user.login == "nyamuras"
    assert user.created_at == NYAMURAS_CREATED_AT
    assert user.deleted_at is None
    assert user.follows_count >= 0
