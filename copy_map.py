#!/usr/bin/env python3
"""copy_map.py — Copy Map independiente (sin bot).

Uso:
    python copy_map.py

Te pide cuenta origen y cuenta destino, y copia la casa/mapa
del origen al destino. Solo necesita cpm1_core.py en la misma carpeta.
También se puede importar:  from copy_map import copy_map
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Tuple

# Keys inside allData that can hold custom house/map data.
MAP_KEY_RE = re.compile(
    r"(map|house|home|mansion|villa|building|property|garage|room|interior|furniture|object)",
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
    return found


def _load_account(nuker, email: str, password: str, tag: str) -> Tuple[int, Dict[str, Any], str]:
    lr = nuker.login(email, password)
    if not lr.get("ok"):
        return 0, {}, lr.get("message") or "login failed"
    uid = abs(hash(email + ":" + tag)) % (10**9)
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

    map_data = extract_map_data(src_record)
    if not map_data:
        return {
            "ok": False,
            "message": "❌ Failed — no map/house data found in source account",
        }

    tgt_uid, tgt_record, err = _load_account(nuker, tgt_email, tgt_password, "map-tgt")
    if err != "ok":
        return {"ok": False, "message": "❌ Failed — target account: %s" % err}

    merged = _parse_all_data(tgt_record)
    merged.update(map_data)

    mods: Dict[str, Any] = {"allData": json.dumps(merged)}
    integers: List[int] = list(tgt_record.get("integers") or [])
    if integers:
        size = max(HOUSE_INTEGER_INDEXES) + 1
        if len(integers) < size:
            integers = integers + [0] * (size - len(integers))
        for idx in HOUSE_INTEGER_INDEXES:
            integers[idx] = 1
        mods["integers"] = integers

    res = nuker._modify(tgt_uid, mods, force_fields=set(mods.keys()))
    if res.get("ok"):
        return {
            "ok": True,
            "message": "✅ OK — map injected (%s)" % ", ".join(sorted(map_data.keys())),
            "keys": sorted(map_data.keys()),
        }
    return {"ok": False, "message": "❌ Failed — %s" % (res.get("message") or "save failed")}


def copy_map(src_email: str, src_password: str,
             tgt_email: str, tgt_password: str) -> Dict[str, Any]:
    """Copy map/house data from any source account into the target account."""
    return inject_map(src_email, src_password, tgt_email, tgt_password)


# ============================================================
# Standalone Copy Map — run:  python copy_map.py
# Needs cpm1_core.py in the same folder.
# ============================================================
def _ask_account(label):
    import getpass
    print("\n%s" % label)
    email = input("Correo: ").strip()
    password = getpass.getpass("Contraseña: ")
    return email, password


def main():
    print("🗺️ COPY MAP")
    print("Copia la casa/mapa de una cuenta a otra.")
    print("⚠️ Cierra sesión de la cuenta destino en el juego primero.")
    src_email, src_password = _ask_account("1) Cuenta ORIGEN (la que tiene el mapa)")
    tgt_email, tgt_password = _ask_account("2) Cuenta DESTINO (donde va el mapa)")
    if not all([src_email, src_password, tgt_email, tgt_password]):
        print("❌ Faltan datos.")
        return 1
    ok = input("\n¿Copiar mapa %s → %s? (s/n): " % (src_email, tgt_email)).strip().lower()
    if ok not in ("s", "si", "sí", "y", "yes"):
        print("Cancelado.")
        return 0
    print("⏳ Copiando…")
    res = copy_map(src_email, src_password, tgt_email, tgt_password)
    print(res.get("message") or ("✅ OK" if res.get("ok") else "❌ Failed"))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
