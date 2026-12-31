#!/usr/bin/env python3
"""copy_bodykit.py — Copy Bodykit independiente (sin bot).

Uso:
    python copy_bodykit.py

Te pide cuenta origen, cuenta destino y el Car ID (o ALL para todos
los carros que existan en las dos cuentas). Copia el bodykit del
origen al destino: piezas instaladas (typeToInstall: bumpers,
spoiler y demás partes) y piezas compradas (BoughtParts).
No toca vinyl, motor/física ni el ID del carro destino.

Necesita cpm1_clone.py y cpm1_core.py en la misma carpeta.
También se puede importar:  from copy_bodykit import copy_bodykit
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Optional


def _bodykit_fields(src_car: Dict[str, Any], tgt_car: Dict[str, Any]) -> Dict[str, Any]:
    """Target car shell with the source car's bodykit (installed + bought parts)."""
    from cpm1_clone import cpm1_decode_car_field

    out = copy.deepcopy(tgt_car) if isinstance(tgt_car, dict) else {}
    for key in ("typeToInstall", "BoughtParts"):
        if isinstance(src_car, dict) and src_car.get(key) is not None:
            try:
                out[key] = list(cpm1_decode_car_field(src_car, key))
            except Exception:
                out[key] = copy.deepcopy(src_car[key])
    # Keep target identity.
    for key in ("CarID", "carGeneratedID", "UniqueID", "uniqueId"):
        if isinstance(tgt_car, dict) and key in tgt_car:
            out[key] = tgt_car[key]
    return out


def copy_bodykit(src_email: str, src_password: str,
                 tgt_email: str, tgt_password: str,
                 car_id: Optional[int] = None) -> Dict[str, Any]:
    """Copy bodykit source -> target. car_id=None copies every matching car."""
    from cpm1_clone import (
        _cars_by_id, _save_modified_cars_to_account,
        cpm1_fetch_cars_v2, load_source_profile, nuker,
    )

    src, msg = load_source_profile(src_email, src_password)
    if not src:
        return {"ok": False, "message": "❌ Failed — source: %s" % msg}
    tgt_lr = nuker.login(tgt_email, tgt_password)
    if not tgt_lr.get("ok"):
        return {"ok": False, "message": "❌ Failed — target login failed"}
    fr = cpm1_fetch_cars_v2(tgt_lr["auth"])
    if not fr.get("success"):
        return {"ok": False, "message": "❌ Failed — target cars fetch failed"}

    src_map = _cars_by_id(src["cars"])
    tgt_map = _cars_by_id(fr.get("cars") or [])
    if car_id is not None:
        try:
            car_id = int(car_id)
        except Exception:
            return {"ok": False, "message": "❌ Failed — invalid Car ID"}
        if car_id not in src_map:
            return {"ok": False, "message": "❌ Failed — source does not have car ID %s" % car_id}
        if car_id not in tgt_map:
            return {"ok": False,
                    "message": "❌ Failed — target does not have car ID %s, unlock/clone it first" % car_id}
        targets = [car_id]
    else:
        targets = sorted(set(src_map) & set(tgt_map))
        if not targets:
            return {"ok": False, "message": "❌ Failed — no matching car IDs on both accounts"}

    merged_cars = [_bodykit_fields(src_map[cid], tgt_map[cid]) for cid in targets]
    res = _save_modified_cars_to_account(tgt_email, tgt_password, merged_cars)
    ok, fail = int(res.get("ok_n") or 0), int(res.get("fail_n") or 0)
    if ok and not fail:
        return {"ok": True,
                "message": "✅ OK — bodykit copied on %d car(s), reopen the game" % ok,
                "ok_n": ok, "fail_n": fail}
    return {"ok": ok > 0,
            "message": "%s Bodykit: %s" % ("✅" if ok else "❌", res.get("message") or ("%d ok, %d fail" % (ok, fail))),
            "ok_n": ok, "fail_n": fail}


def _ask_account(label: str):
    import getpass
    print("\n%s" % label)
    email = input("Correo: ").strip()
    password = getpass.getpass("Contraseña: ")
    return email, password


def main() -> int:
    print("🚗 COPY BODYKIT")
    print("Copia el bodykit (bumpers, spoiler, piezas) de una cuenta a otra.")
    print("⚠️ Cierra sesión de la cuenta destino en el juego primero.")
    src_email, src_password = _ask_account("1) Cuenta ORIGEN (la que tiene el bodykit)")
    tgt_email, tgt_password = _ask_account("2) Cuenta DESTINO (donde va el bodykit)")
    if not all([src_email, src_password, tgt_email, tgt_password]):
        print("❌ Faltan datos.")
        return 1
    raw = input("\nCar ID (o ALL para todos los carros iguales): ").strip()
    car_id = None
    if raw.upper() != "ALL":
        try:
            car_id = int(raw)
        except Exception:
            print("❌ Car ID inválido. Escribe un número o ALL.")
            return 1
    label = "ALL" if car_id is None else str(car_id)
    ok = input("¿Copiar bodykit del carro %s, %s → %s? (s/n): "
               % (label, src_email, tgt_email)).strip().lower()
    if ok not in ("s", "si", "sí", "y", "yes"):
        print("Cancelado.")
        return 0
    print("⏳ Copiando…")
    res = copy_bodykit(src_email, src_password, tgt_email, tgt_password, car_id=car_id)
    print(res.get("message") or ("✅ OK" if res.get("ok") else "❌ Failed"))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
