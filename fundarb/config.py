"""Load config/fundarb.json and apply dotted overrides (key.sub=value, value parsed as JSON when possible)."""
from __future__ import annotations

import copy
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "config", "fundarb.json")


def load(path=PATH, overrides: list[str] | None = None) -> dict:
    cfg = json.load(open(path))
    for o in overrides or []:
        k, _, v = o.partition("=")
        try:
            v = json.loads(v)
        except ValueError:
            pass
        d = cfg
        parts = k.split(".")
        for p in parts[:-1]:
            d = d.setdefault(p, {})
        d[parts[-1]] = v
    return cfg


def per_asset(table: dict, asset: str):
    return table.get(asset, table.get("_other"))


def merged(a: dict, b: dict) -> dict:
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = merged(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out
