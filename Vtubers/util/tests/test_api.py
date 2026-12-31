import api


def test_api_constants():
    assert api.API_URL == "https://gql.twitch.tv/gql"
    assert isinstance(api.API_CLIENT_ID, str)
    assert api.API_CLIENT_ID
