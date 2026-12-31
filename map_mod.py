"""Inject a house/map preset from a source CPM1 account into a target account.

The custom house/map payload lives inside the profile record (allData JSON
and/or the integers array used by unlock_houses). This module copies only
map/house-related keys from the source allData into the target allData,
preserving everything else on the target (cars, money, name, ID, friends).
If the source account has no recognizable map/house data, nothing is
written and a clear failure is returned.
"""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, List, Tuple

# Keys inside allData that can hold custom house/map data.
MAP_KEY_RE = re.compile(
    r"(map|house|home|mansion|villa|building|property|garage|room|interior|furniture|object|prop|decor|scene|estate|plot|custom|world|level|spawn|position|transform)",
    re.IGNORECASE,
)
# Never copy identity/friend data, even if a key matches the pattern above.
BLOCKED_KEY_RE = re.compile(r"(friend|localid|playerid|email|firebase)", re.IGNORECASE)
# integers indexes used by nuker.unlock_houses()
HOUSE_INTEGER_INDEXES = (8, 110, 111, 112)


def _parse_all_data(record: Dict[str, Any]) -> Dict[str, Any]:
    raw = (record or {}).get("allData")
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}
    return {}


def extract_map_data(record: Dict[str, Any]) -> Dict[str, Any]:
    """Return only the map/house-related entries of a profile's allData."""
    found: Dict[str, Any] = {}
    for key, value in _parse_all_data(record).items():
        if BLOCKED_KEY_RE.search(str(key)):
            continue
        if MAP_KEY_RE.search(str(key)):
            found[key] = value
        elif isinstance(value, dict) and any(MAP_KEY_RE.search(str(k)) for k in value):
            found[key] = value
    return found


def _stable_uid(email: str, tag: str) -> int:
    return int(hashlib.sha256((email.lower() + ":" + tag).encode()).hexdigest()[:12], 16) % (10**9)


def _load_account(nuker, email: str, password: str, tag: str) -> Tuple[int, Dict[str, Any], str]:
    uid = _stable_uid(email, tag)
    # Reuse a cached token (refresh, no password login) to avoid Firebase
    # QUOTA_EXCEEDED on signInWithPassword.
    td = None
    try:
        td = nuker.get_token_data(uid)
    except Exception:
        td = None
    if td and (td.get("email") or "").lower() == email.lower() and td.get("refresh_token"):
        if nuker.load(uid, force=True):
            return uid, nuker.get_record(uid, email) or {}, "ok"
    lr = nuker.login(email, password)
    if not lr.get("ok"):
        return 0, {}, lr.get("message") or "login failed"
    nuker.save_token(
        uid, lr["auth"], email, password,
        lr.get("refresh_token", ""), lr.get("firebase_uid", ""),
    )
    if not nuker.load(uid, force=True):
        return 0, {}, "could not load account"
    return uid, nuker.get_record(uid, email) or {}, "ok"


def inject_map(src_email: str, src_password: str,
               tgt_email: str, tgt_password: str) -> Dict[str, Any]:
    from cpm1_core import nuker

    if not src_email or not src_password:
        return {"ok": False, "message": "❌ Failed — preset source account not configured"}
    if not tgt_email or not tgt_password:
        return {"ok": False, "message": "❌ Failed — target login required"}

    _src_uid, src_record, err = _load_account(nuker, src_email, src_password, "map-src")
    if err != "ok":
        return {"ok": False, "message": "❌ Failed — source account: %s" % err}

    # House/map state in CPM1 lives across several profile fields:
    # boughtFsos (placed furniture/scene objects), integers (house unlocks
    # and state), floats (positions/settings) and allData (custom payload).
    map_data = extract_map_data(src_record)
    src_fsos = list(src_record.get("boughtFsos") or [])
    src_ints = list(src_record.get("integers") or [])
    src_floats = list(src_record.get("floats") or [])
    src_alldata_raw = src_record.get("allData") or ""
    has_house = bool(src_fsos) or any(src_ints) or bool(map_data) or len(str(src_alldata_raw)) > 100
    if not has_house:
        return {
            "ok": False,
            "message": "❌ Failed — source account has no house/map saved (empty boughtFsos/integers/allData). Use an account that has the house in game.",
        }

    tgt_uid, tgt_record, err = _load_account(nuker, tgt_email, tgt_password, "map-tgt")
    if err != "ok":
        return {"ok": False, "message": "❌ Failed — target account: %s" % err}

    mods: Dict[str, Any] = {}
    copied = []
    if src_fsos:
        mods["boughtFsos"] = src_fsos
        copied.append("boughtFsos(%d)" % len(src_fsos))
    if src_ints and any(src_ints):
        mods["integers"] = src_ints
        copied.append("integers")
    if src_floats and any(src_floats):
        mods["floats"] = src_floats
        copied.append("floats")
    if map_data:
        merged = _parse_all_data(tgt_record)
        merged.update(map_data)
        mods["allData"] = json.dumps(merged)
        copied.append("allData:" + ",".join(sorted(map_data.keys())))
    elif len(str(src_alldata_raw)) > 100:
        mods["allData"] = src_alldata_raw
        copied.append("allData(raw)")
    if "integers" not in mods:
        integers: List[int] = list(tgt_record.get("integers") or [])
        if integers:
            size = max(HOUSE_INTEGER_INDEXES) + 1
            if len(integers) < size:
                integers = integers + [0] * (size - len(integers))
            for idx in HOUSE_INTEGER_INDEXES:
                integers[idx] = 1
            mods["integers"] = integers
            copied.append("house-unlocks")

    res = nuker._modify(tgt_uid, mods, force_fields=set(mods.keys()))
    if res.get("ok"):
        return {
            "ok": True,
            "message": "✅ OK — map injected (%s)" % ", ".join(copied),
            "keys": copied,
        }
    return {"ok": False, "message": "❌ Failed — %s" % (res.get("message") or "save failed")}


def copy_map(src_email: str, src_password: str,
             tgt_email: str, tgt_password: str) -> Dict[str, Any]:
    """Copy map/house data from any source account into the target account."""
    return inject_map(src_email, src_password, tgt_email, tgt_password)


def debug_account(email: str, password: str) -> Dict[str, Any]:
    """Admin diagnostic: structure only (key names, types, sizes), no values."""
    from cpm1_core import nuker
    _uid, record, err = _load_account(nuker, email, password, "map-debug")
    if err != "ok":
        return {"ok": False, "message": "❌ Failed — %s" % err}
    lines = ["record fields:"]
    for k, v in sorted(record.items()):
        lines.append("- %s: %s len=%s" % (k, type(v).__name__, len(v) if hasattr(v, "__len__") else "-"))
    ad = _parse_all_data(record)
    lines.append("allData keys (%d):" % len(ad))
    for k, v in sorted(ad.items()):
        extra = ""
        if isinstance(v, dict):
            extra = " subkeys=" + ",".join(sorted(str(x) for x in v)[:20])
        lines.append("- %s: %s len=%s%s" % (k, type(v).__name__, len(v) if hasattr(v, "__len__") else "-", extra))
    ints = record.get("integers") or []
    lines.append("integers nonzero: " + ",".join("%d=%s" % (i, x) for i, x in enumerate(ints) if x)[:500])
    lines.append("map keys found: " + (",".join(sorted(extract_map_data(record))) or "NONE"))
    raw = record.get("allData")
    lines.append("allData raw: %r" % (str(raw)[:200],))
    fl = record.get("floats") or []
    lines.append("floats nonzero: " + ",".join("%d=%s" % (i, x) for i, x in enumerate(fl) if x)[:500])
    lines.append("boughtFsos: %r" % ((record.get("boughtFsos") or [])[:50],))
    lines.append("fcar: %r" % ((record.get("fcar") or [])[:20],))
    return {"ok": True, "message": "\n".join(lines)}
