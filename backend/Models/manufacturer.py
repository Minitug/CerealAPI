from dataclasses import dataclass


@dataclass
class Manufacturer:
    manufacturer_id: int
    code: str
    name: str
