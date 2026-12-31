
"""Inject plates.json into CPM1 account (sync, uses cpm1_core.nuker)."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent
DEFAULT_PLATES = ROOT / "plates.json"


def normalize_plate(p: dict) -> dict:
    if not isinstance(p, dict):
        return {"plateId": 0, "frontCarId": 0, "rearCarId": 0, "vinyls": []}
    vinyls = []
    for v in p.get("vinyls") or []:
        if not isinstance(v, dict):
            continue
        vinyls.append({
            "vectors": v.get("vectors") or [],
            "v": v.get("v") or [],
            "floats": v.get("floats") or [],
            "text": str(v.get("text") or ""),
        })
    return {
        "plateId": int(p.get("plateId") or 0),
        "frontCarId": int(p.get("frontCarId") or 0),
        "rearCarId": int(p.get("rearCarId") or 0),
        "vinyls": vinyls,
    }


def load_plates(path: Path = None) -> Dict[str, Any]:
    path = path or DEFAULT_PLATES
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {"allPlates": [normalize_plate(p) for p in data]}
    if isinstance(data, dict) and "allPlates" in data:
        return {"allPlates": [normalize_plate(p) for p in data["allPlates"]]}
    return {"allPlates": []}


def inject_plates(email: str, password: str, merge: bool = True, plates_path: Path = None) -> Dict[str, Any]:
    from cpm1_core import nuker
    plates_data = load_plates(plates_path)
    incoming = plates_data.get("allPlates") or []
    if not incoming:
        return {"ok": False, "message": "No plates in plates.json"}
    lr = nuker.login(email, password)
    if not lr.get("ok"):
        return {"ok": False, "message": lr.get("message", "login failed")}
    uid = abs(hash(email + ":plates")) % (10**9)
    nuker.save_token(uid, lr["auth"], email, password, lr.get("refresh_token", ""), lr.get("firebase_uid", ""))
    if not nuker.load(uid, force=True):
        return {"ok": False, "message": "Could not load account"}
    record = nuker.get_record(uid, email) or {}
    current = record.get("platesData") if isinstance(record.get("platesData"), dict) else {"allPlates": []}
    if merge:
        by_id = {}
        for p in current.get("allPlates") or []:
            if isinstance(p, dict):
                by_id[int(p.get("plateId") or 0)] = normalize_plate(p)
        for p in incoming:
            by_id[int(p.get("plateId") or 0)] = p
        final = {"allPlates": list(by_id.values())}
    else:
        final = {"allPlates": incoming}
    res = nuker._modify(uid, {"platesData": final}, force_fields={"platesData"})
    if res.get("ok"):
        res["message"] = "OK — %d plate(s) injected" % len(incoming)
        res["injected"] = len(incoming)
        res["total_on_account"] = len(final["allPlates"])
    return res


def create_photo_plate(email: str, password: str, pixels, width: int, height: int) -> Dict[str, Any]:
    """Pixelate image into 6 custom plates (3x2 tiles, each 14x7 pixels).
    Replaces plates 1-6 on the account, like other CPM tools."""
    from cpm1_core import nuker
    if not pixels or width <= 0 or height <= 0:
        return {"ok": False, "message": "No photo pixels"}
    lr = nuker.login(email, password)
    if not lr.get("ok"):
        return {"ok": False, "message": lr.get("message", "login failed")}
    import hashlib
    uid = int(hashlib.sha256((email + ":platephoto").encode()).hexdigest()[:8], 16) % (10 ** 9)
    nuker.save_token(uid, lr["auth"], email, password, lr.get("refresh_token", ""), lr.get("firebase_uid", ""))
    if not nuker.load(uid, force=True):
        return {"ok": False, "message": "Could not load account"}
    record = nuker.get_record(uid, email) or {}
    current = record.get("platesData") if isinstance(record.get("platesData"), dict) else {"allPlates": []}
    old = [normalize_plate(p) for p in (current.get("allPlates") or []) if isinstance(p, dict)]
    front = old[0]["frontCarId"] if old else 0
    rear = old[0]["rearCarId"] if old else 0
    keep = [p for p in old if p["plateId"] > 6]

    def px(col, row):
        i = row * width + col
        if i >= len(pixels):
            return (1.0, 1.0, 1.0)
        try:
            return tuple(max(0, min(255, int(c))) / 255.0 for c in pixels[i][:3])
        except Exception:
            return (1.0, 1.0, 1.0)

    tile_w, tile_h = width // 3, height // 2
    plates = []
    for t in range(6):
        tc, tr = t % 3, t // 3
        vinyls = [{
            "vectors": [
                {"x": 0.0, "y": -0.36, "z": 0.0}, {"x": 0.0, "y": 0.0035, "z": 0.0},
                {"x": 90.0, "y": 0.0, "z": 0.0}, {"x": 0.0, "y": 0.0, "z": 0.0},
                {"x": 30.0, "y": 12.0, "z": 1.0}, {"x": 1.0, "y": 1.0, "z": 1.0}],
            "v": [], "floats": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 2.0, 0.0], "text": "",
        }]
        idx = 1
        for row in range(tile_h):
            for col in range(tile_w):
                r, g, b = px(tc * tile_w + col, tr * tile_h + row)
                x = -0.44 + 0.88 * (col / max(1, tile_w - 1))
                y = -0.24 - 0.24 * (row / max(1, tile_h - 1))
                vinyls.append({
                    "vectors": [
                        {"x": x, "y": y, "z": -0.01 * (idx % 50)},
                        {"x": x / 3.0, "y": 0.0035, "z": 0.0},
                        {"x": 90.0, "y": 0.0, "z": 0.0}, {"x": 0.0, "y": 0.0, "z": 0.0},
                        {"x": 4.5, "y": 4.5, "z": 1.0}, {"x": r, "y": g, "z": b}],
                    "v": [], "floats": [float(idx), 0.0, 0.0, 1.0, 1.0, 1.0, 0.0, 1.0, 2.0, 0.0],
                    "text": "█",
                })
                idx += 1
        plates.append({"plateId": t + 1, "frontCarId": front, "rearCarId": rear, "vinyls": vinyls})
    res = nuker._modify(uid, {"platesData": {"allPlates": plates + keep}}, force_fields={"platesData"})
    if res.get("ok"):
        res["message"] = "✅ 6 plates created from photo (plates 1-6 replaced). Reopen game."
    return res
