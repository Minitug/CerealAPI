from dataclasses import dataclass, field


@dataclass
class User:
    username: str
    password_hash: str = field(repr=False)
    user_id: int | None = None
