
import httpx
import pytest
import json

from frontend.Services.api_client import ApiClient


@pytest.fixture
def api():
    client = ApiClient()

    yield client

    client.close()


def set_transport(api, handler):
    api.client.close()

    api.client = httpx.Client(
        base_url=api.client.base_url,
        transport=httpx.MockTransport(handler)
    )


def test_default_api_url(api):
    assert str(api.client.base_url) == "https://localhost:8000/api/"


@pytest.mark.parametrize(
    "method,args,path",
    [
        ("get_cereals", (), "/api/cereals"),
        ("get_cereal", (1,), "/api/cereals/1"),
        ("get_manufacturers", (), "/api/manufacturers"),
        ("get_cereal_types", (), "/api/cereal-types")
    ]
)
def test_get_requests(api, method, args, path):
    expected = {"test": "response"}

    def handler(request):
        assert request.method == "GET"
        assert request.url.path == path
        assert "Authorization" not in request.headers

        return httpx.Response(200, json=expected)

    set_transport(api, handler)

    result = getattr(api, method)(*args)

    assert result == expected


@pytest.mark.parametrize("status_code", [200, 503])
def test_check_health(api, status_code):
    def handler(request):
        assert request.method == "GET"
        assert request.url.path == "/api/health"
        assert "Authorization" not in request.headers
        assert request.extensions["timeout"]["read"] == 1.0
        return httpx.Response(status_code)

    set_transport(api, handler)

    if status_code == 200:
        api.check_health()
    else:
        with pytest.raises(httpx.HTTPStatusError):
            api.check_health()


def test_get_cereals_with_filters(api):
    params = {
        "calories_lte": 100,
        "fat_eq": 0,
        "sort": "rating",
        "order": "desc"
    }

    def handler(request):
        assert request.url.path == "/api/cereals"
        assert dict(request.url.params) == {
            key: str(value)
            for key, value in params.items()
        }

        return httpx.Response(200, json=[])

    set_transport(api, handler)

    assert api.get_cereals(params) == []


def test_get_image(api):
    image_data = b"test-image-data"

    def handler(request):
        assert request.method == "GET"
        assert request.url.path == "/api/cereals/1/image"

        return httpx.Response(200, content=image_data)

    set_transport(api, handler)

    assert api.get_image(1) == image_data


def test_login(api):
    expected = {
        "user_id": 1,
        "username": "admin"
    }

    def handler(request):
        assert request.method == "POST"
        assert request.url.path == "/api/auth/login"
        assert json.loads(request.content) == {"username": "admin", "password": "password"}
        return httpx.Response(200, json={"access_token": "test-token", "user": expected})

    set_transport(api, handler)

    assert not api.is_authenticated
    assert api.login("admin", "password") == expected
    assert api.is_authenticated


def test_login_invalid_credentials(api):
    def handler(request):
        return httpx.Response(
            401,
            json={"detail": "Invalid username or password."}
        )

    set_transport(api, handler)

    with pytest.raises(httpx.HTTPStatusError):
        api.login("admin", "incorrect")

    assert not api.is_authenticated
    assert api.access_token is None


@pytest.mark.parametrize("status_code", [204, 401, 500])
def test_logout(api, status_code):
    api.access_token = "test-token"

    assert api.is_authenticated

    def handler(request):
        assert request.method == "POST"
        assert request.url.path == "/api/auth/logout"
        assert request.headers["Authorization"] == "Bearer test-token"
        return httpx.Response(status_code)

    set_transport(api, handler)
    if status_code == 500:
        with pytest.raises(httpx.HTTPStatusError):
            api.logout()
    else:
        api.logout()

    assert not api.is_authenticated
    assert api.access_token is None


@pytest.mark.parametrize(
    "method,http_method,path,status_code",
    [
        ("create_cereal", "POST", "/api/cereals", 201),
        ("update_cereal", "PUT", "/api/cereals/1", 200)
    ]
)
def test_write_requests(
    api, method, http_method, path, status_code
):
    api.access_token = "test-token"

    data = {
        "name": "Test cereal",
        "calories": 100
    }

    expected = {
        "cereal_id": 1,
        **data
    }

    def handler(request):
        assert request.method == http_method
        assert request.url.path == path
        assert json.loads(request.content) == data
        assert request.headers["Authorization"] == "Bearer test-token"

        return httpx.Response(status_code, json=expected)

    set_transport(api, handler)

    if method == "create_cereal":
        result = api.create_cereal(data)
    else:
        result = api.update_cereal(1, data)

    assert result == expected


def test_delete_cereal(api):
    api.access_token = "test-token"

    def handler(request):
        assert request.method == "DELETE"
        assert request.url.path == "/api/cereals/1"
        assert request.headers["Authorization"] == "Bearer test-token"

        return httpx.Response(204)

    set_transport(api, handler)

    assert api.delete_cereal(1) is None


@pytest.mark.parametrize("status_code", [401, 404, 409, 422, 500])
def test_http_error(api, status_code):
    def handler(request):
        return httpx.Response(status_code)

    set_transport(api, handler)

    with pytest.raises(httpx.HTTPStatusError) as error:
        api.get_cereals()

    assert error.value.response.status_code == status_code


def test_connection_error(api):
    def handler(request):
        raise httpx.ConnectError(
            "Connection refused",
            request=request
        )

    set_transport(api, handler)

    with pytest.raises(httpx.ConnectError):
        api.get_cereals()
