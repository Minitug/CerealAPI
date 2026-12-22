import ssl

import httpx
import truststore


class ApiClient:
    def __init__(
        self,
        base_url: str = "https://localhost:8000/api"
    ):
        self.client = httpx.Client(
            base_url=base_url,
            timeout=10.0,
            verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT),
            trust_env=False
        )
        self.access_token: str | None = None

    def check_health(self) -> None:
        response = self.client.get("/health", timeout=1.0)
        response.raise_for_status()

    def get_cereals(self, params: dict | None = None) -> list[dict]:
        response = self.client.get("/cereals", params=params)
        response.raise_for_status()
        return response.json()

    def get_cereal(self, cereal_id: int) -> dict:
        response = self.client.get(f"/cereals/{cereal_id}")
        response.raise_for_status()
        return response.json()

    def get_manufacturers(self) -> list[dict]:
        response = self.client.get("/manufacturers")
        response.raise_for_status()
        return response.json()

    def get_cereal_types(self) -> list[dict]:
        response = self.client.get("/cereal-types")
        response.raise_for_status()
        return response.json()

    def get_image(self, cereal_id: int) -> bytes:
        response = self.client.get(f"/cereals/{cereal_id}/image")
        response.raise_for_status()
        return response.content


    def create_cereal(self, data: dict) -> dict:
        response = self.client.post(
            "/cereals",
            json=data,
            headers=self._session_headers()
        )
        response.raise_for_status()
        return response.json()

    def update_cereal(self, cereal_id: int, data: dict) -> dict:
        response = self.client.put(
            f"/cereals/{cereal_id}",
            json=data,
            headers=self._session_headers()
        )
        response.raise_for_status()
        return response.json()

    def delete_cereal(self, cereal_id: int) -> None:
        response = self.client.delete(
            f"/cereals/{cereal_id}",
            headers=self._session_headers()
        )
        response.raise_for_status()


    def _session_headers(self) -> dict[str, str]:
        if self.access_token is None:
            return {}
        return {"Authorization": f"Bearer {self.access_token}"}

    def login(self, username: str, password: str) -> dict:
        response = self.client.post(
            "/auth/login", json={"username": username, "password": password}
        )
        response.raise_for_status()

        session = response.json()
        user = session["user"]
        self.access_token = session["access_token"]
        return user

    def logout(self) -> None:
        headers = self._session_headers()
        self.clear_session()
        if headers:
            response = self.client.post("/auth/logout", headers=headers)
            if response.status_code != 401:
                response.raise_for_status()

    def clear_session(self) -> None:
        self.access_token = None

    @property
    def is_authenticated(self) -> bool:
        return self.access_token is not None

    def close(self) -> None:
        self.client.close()
