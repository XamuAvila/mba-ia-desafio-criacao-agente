import json
from functools import cache

from aurora.config import DADOS


def ler(arquivo: str) -> list[dict]:
    return json.loads((DADOS / arquivo).read_text(encoding="utf-8"))


@cache
def areas() -> dict[str, dict]:
    return {area["id"]: area for area in ler("areas.json")}


@cache
def apartamentos() -> frozenset[str]:
    return frozenset(apartamento["numero"] for apartamento in ler("apartamentos.json"))
