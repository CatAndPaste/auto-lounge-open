import json, pathlib
from typing import Any

BASE = pathlib.Path(__file__).parent
DICT = BASE / "dictionaries"

TOPLEVEL_SKIP = {"version", "status", "precision", "messages", "errors", "duration"}

# in-memory dicts
value_map: dict[str, str] = {}
id_map:    dict[str, str] = {}
brand_map: dict[str, str] = {}
model_map: dict[str, str] = {}
field_map: dict[str, str] = {}
manu_field_map: dict[str, str] = {}
block_map: dict[str, str] = {}

for p in DICT.glob("*.json"):
    data = json.loads(p.read_text(encoding="utf-8"))
    items: list[dict[str, Any]] = (
        data["dictionary"] if isinstance(data, dict) and "dictionary" in data else data
    )

    name = p.stem

    if name == "brandsAndModels":
        for row in items:
            brand_map[row["brandId"]] = row["brand"]
            model_map[row["modelId"]] = (
                f'{row["brand"]} {row["model"]} {row["generation"]}'.strip()
            )
        continue

    if name == "blocks":
        for row in items:
            block_map[row["id"]] = row["name"]
        continue

    if name == "fields":
        for row in items:
            field_map[row["id"]] = row["mean"]
        continue

    if name == "manuFields":
        for row in items:
            manu_field_map[row["id"]] = row["mean"]
        continue

    for it in items:
        if "value" in it and "mean" in it:
            value_map[it["value"]] = it["mean"]
        if "id" in it and "mean" in it:
            id_map[it["id"]] = it["mean"]
        if "dictID" in it and "name" in it:
            id_map[it["dictID"]] = it["name"]


def prettify_value(s: str) -> str:
    return (
        value_map.get(s)
        or id_map.get(s)
        or brand_map.get(s)
        or model_map.get(s)
        or s
    )


def humanize_top_level(raw: dict) -> dict:
    cleaned = raw.copy()

    if len(cleaned.get("reports", [])) == 1:
        cleaned.pop("jointReport", None)

    for key in TOPLEVEL_SKIP:
        cleaned.pop(key, None)

    return humanize(cleaned)


def humanize(obj: Any) -> Any:
    if isinstance(obj, str):
        return prettify_value(obj)

    if isinstance(obj, list):
        return [humanize(x) for x in obj]

    if isinstance(obj, dict):
        if "vinformer_ID" in obj:
            return prettify_value(obj["vinformer_ID"])

        new: dict[str, Any] = {}
        for k, v in obj.items():
            pretty_key = (
                field_map.get(k)
                or manu_field_map.get(k)
                or block_map.get(k)
                or k
            )
            new[pretty_key] = humanize(v)
        return new

    return obj  # int, float, bool, None