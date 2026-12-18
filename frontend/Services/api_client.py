import httpx


class ApiClient:
    def __init__(
        self,
        base_url: str = "http://localhost:8000/api"
    ):
        self.client = httpx.Client(
            base_url=base_url,
            timeout=10.0
        )
        self.auth: httpx.BasicAuth | None = None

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
            auth=self.auth
        )
        response.raise_for_status()
        return response.json()

    def update_cereal(self, cereal_id: int, data: dict) -> dict:
        response = self.client.put(
            f"/cereals/{cereal_id}",
            json=data,
            auth=self.auth
        )
        response.raise_for_status()
        return response.json()

    def delete_cereal(self, cereal_id: int) -> None:
        response = self.client.delete(
            f"/cereals/{cereal_id}",
            auth=self.auth
        )
        response.raise_for_status()


    def login(self, username: str, password: str) -> dict:
        auth = httpx.BasicAuth(username, password)

        response = self.client.get(
            "/auth/me",
            auth=auth
        )
        response.raise_for_status()

        user = response.json()
        self.auth = auth

        return user

    def logout(self) -> None:
        self.auth = None

    @property
    def is_authenticated(self) -> bool:
        return self.auth is not None

    def close(self) -> None:
        self.client.close()
