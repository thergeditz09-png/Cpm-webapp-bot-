"""Anti Flying + Remove Head for CPM1 accounts."""
from __future__ import annotations
import hashlib
from copy import deepcopy
from typing import Any, Dict


def _uid(email, tag):
    return int(hashlib.sha256((email + ":" + tag).encode()).hexdigest()[:8], 16) % (10 ** 9)


def anti_flying(email: str, password: str) -> Dict[str, Any]:
    """Normalize physics on every car so none fly/fling."""
    from cpm1_clone import (_save_modified_cars_to_account, cpm1_fetch_cars_v2,
                            cpm1_normalize_car_physics, nuker)
    lr = nuker.login(email, password)
    if not lr.get("ok"):
        return {"ok": False, "message": "❌ Failed — login failed"}
    fr = cpm1_fetch_cars_v2(lr["auth"])
    if not fr.get("success"):
        return {"ok": False, "message": "❌ Failed — cars fetch failed"}
    cars = fr.get("cars") or []
    if not cars:
        return {"ok": False, "message": "❌ Failed — no cars on account"}
    fixed = [cpm1_normalize_car_physics(deepcopy(c)) for c in cars]
    res = _save_modified_cars_to_account(email, password, fixed)
    ok, fail = int(res.get("ok_n") or 0), int(res.get("fail_n") or 0)
    return {"ok": ok > 0,
            "message": "🛡️ Anti Flying: %d car(s) fixed%s. Reopen game." % (ok, (", %d fail" % fail) if fail else "")}


HEAD_SLOTS = ["hair", "face", "beard", "cap", "mask", "glasses"]


def remove_head(email: str, password: str, gender: str = "male", restore: bool = False) -> Dict[str, Any]:
    from cpm1_core import nuker
    lr = nuker.login(email, password)
    if not lr.get("ok"):
        return {"ok": False, "message": "❌ Failed — login failed"}
    uid = _uid(email, "head")
    nuker.save_token(uid, lr["auth"], email, password, lr.get("refresh_token", ""), lr.get("firebase_uid", ""))
    if not nuker.load(uid, force=True):
        return {"ok": False, "message": "❌ Failed — could not load account"}
    data = deepcopy(nuker.get_record(uid, email) or {})
    if not data:
        return {"ok": False, "message": "❌ Failed — profile empty"}
    keys = []
    if gender in ("male", "both"):
        keys.append(("personEquipmentsMale", 0))
    if gender in ("female", "both"):
        keys.append(("personEquipmentsFemale", 1))
    slots = ["hair", "face", "beard", "cap", "mask", "top", "gloves", "bag", "pants", "shoes", "glasses"]
    for key, g in keys:
        cur = data.get(key) if isinstance(data.get(key), dict) else {}
        eq = nuker._normalize_equipment(cur, g)
        sel = list(eq.get("SelectedEquipments") or [])
        while len(sel) < 11:
            sel.append(-1)
        for slot in HEAD_SLOTS:
            i = slots.index(slot)
            if restore:
                if 0 not in eq.get(slot, []):
                    eq[slot] = sorted(set(eq.get(slot, [])) | {0})
                sel[i] = 0
            else:
                sel[i] = -1
        eq["SelectedEquipments"] = sel[:11]
        data[key] = eq
    res = nuker._save(uid, data, force_fields={k for k, _ in keys})
    if res.get("ok"):
        res["message"] = ("↩️ Head restored (%s). Reopen game." % gender) if restore else \
            ("👤 Head removed (%s). Reopen game." % gender)
    return res
