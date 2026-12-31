"""cpm2_core.py — CPM2 (Car Parking Multiplayer 2) API client.

Endpoints: europe-west1-cpm-2-7cea1.cloudfunctions.net (callable format).
Login needs the CPM2 Firebase API key in env CPM2_FIREBASE_API_KEY
(it is inside the CPM2 app / CPM2 tool code, not in the endpoint list).
"""
import os
import requests

BASE = "https://europe-west1-cpm-2-7cea1.cloudfunctions.net"
API_KEY = os.environ.get("CPM2_FIREBASE_API_KEY", "").strip()

ENDPOINTS = [
    "AreCarsDesynchronized26_1", "AwardReward26_1", "BuyCar26_1",
    "ChangeEmailAndPassword26_1", "CheckAccount26_1", "CheckGarage26_1",
    "CheckOfferVersion26_1", "ClaimEventReward26_1", "DeleteAccount26_1",
    "ExchangeCarForMoney26_1", "GetAllCars26_1", "GetAllCurrentEvents26_1",
    "GetCarPrice26_1", "GetCoins26_1", "GetDailyTaskCall26_1",
    "GetMoney26_1", "GetOfferByOfferId26_1", "GetOffersForPlayer26_1",
    "GetRewards26_1", "GetSlotsCollection26_1", "GetUserRatingCall26_1",
    "HasPurchaseHistory26_1", "IsEmailInUse26_1", "MigrateAnonymous26_1",
    "Ping26_1", "PurchaseInAppItem26_1", "RemoveCarFromDatabase26_1",
    "RestorePurchase26_1", "SaveCar26_1", "SaveEngineInventory26_1",
    "SaveFriends26_1", "SavePartsInventory26_1", "SavePlateVinyls26_1",
    "SavePlayerRecords26_1", "SaveSlotsCollection26_1", "SaveWalletData26_1",
    "SellGarage26_1", "SpendCoins26_1", "SubmitEventRecord26_1",
    "ValidateRank26_1", "AwardReward26_2", "BuyCar26_2",
    "ClaimEventReward26_2", "CreateNewAccount26_2", "GetAllCars26_2",
    "MasterMainStartup26_2", "PurchaseInAppItem26_2", "RestorePurchase26_2",
    "SaveFavoriteFriends26_2", "SaveFriends26_2",
]

HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "UnityPlayer/2022.3.62f2 (UnityWebRequest/1.0, libcurl/8.10.1-DEV)",
    "X-Unity-Version": "2022.3.62f2",
}

_s = requests.Session()


def login(email, password):
    if not API_KEY:
        return {"ok": False, "message": "CPM2 login not configured yet (missing Firebase API key)"}
    try:
        r = _s.post(
            "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=" + API_KEY,
            json={"email": email, "password": password, "returnSecureToken": True,
                  "clientType": "CLIENT_TYPE_ANDROID"},
            headers=HEADERS, timeout=20)
        j = r.json()
    except Exception:
        return {"ok": False, "message": "Connection failed"}
    if j.get("idToken"):
        return {"ok": True, "auth": j["idToken"], "refresh_token": j.get("refreshToken", ""),
                "firebase_uid": j.get("localId", "")}
    err = (j.get("error") or {}).get("message", "INVALID_CREDENTIALS")
    return {"ok": False, "message": str(err)[:80]}


def register(email, password):
    if not API_KEY:
        return {"ok": False, "message": "CPM2 register not configured yet (missing Firebase API key)"}
    try:
        r = _s.post(
            "https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=" + API_KEY,
            json={"email": email, "password": password, "returnSecureToken": True,
                  "clientType": "CLIENT_TYPE_ANDROID"},
            headers=HEADERS, timeout=20)
        j = r.json()
    except Exception:
        return {"ok": False, "message": "Connection failed"}
    if j.get("idToken"):
        return {"ok": True, "auth": j["idToken"], "refresh_token": j.get("refreshToken", ""),
                "firebase_uid": j.get("localId", "")}
    err = (j.get("error") or {}).get("message", "FAILED")
    return {"ok": False, "message": str(err)[:80]}


def call(name, auth, data=None):
    """Call a CPM2 cloud function (callable format {"data": ...})."""
    if name not in ENDPOINTS:
        return {"ok": False, "message": "unknown endpoint"}
    headers = dict(HEADERS)
    if auth:
        headers["Authorization"] = "Bearer " + auth
    try:
        r = _s.post(BASE + "/" + name, json={"data": data}, headers=headers, timeout=30)
        j = r.json()
    except Exception as e:
        return {"ok": False, "message": "Connection failed: %s" % str(e)[:60]}
    return {"ok": True, "result": j.get("result", j)}


READ_ACTIONS = {
    "money": "GetMoney26_1",
    "coins": "GetCoins26_1",
    "cars": "GetAllCars26_2",
    "rewards": "GetRewards26_1",
    "events": "GetAllCurrentEvents26_1",
    "rating": "GetUserRatingCall26_1",
    "garage": "CheckGarage26_1",
    "slots": "GetSlotsCollection26_1",
    "offers": "GetOffersForPlayer26_1",
    "account": "CheckAccount26_1",
    "daily": "GetDailyTaskCall26_1",
}


def _candidate_keys(uid="", password="", email=""):
    import hashlib
    def md5(t): return hashlib.md5(str(t).encode()).digest()
    def sha1(t): return hashlib.sha1(str(t).encode()).digest()[:16]
    seeds = ["olzhas_carparking", "olzhas_carparking2", "carparking2",
             "cpm2", "olzhas", "car_parking_multiplayer_2"]
    keys = []
    for s in seeds:
        keys += [md5(s), sha1(s)]
    for v in (password, uid, email):
        if v:
            keys += [md5(v), sha1(v)]
    return keys


def _xor_key(uid):
    chars = list(str(uid or ""))
    if len(chars) >= 9:
        chars[1], chars[8] = chars[8], chars[1]
    if len(chars) >= 3:
        chars.pop(2)
    if len(chars) >= 5:
        chars.append(chars[4])
    return "".join(chars).encode() or b"0"


def decrypt_value(data_b64, uid="", password="", email=""):
    """Try known CPM1-style keys on an encrypted CPM2 value.
    Returns readable value (int/str/dict) or None."""
    import base64, json, struct
    try:
        buf = base64.b64decode(data_b64)
    except Exception:
        return None
    variants = [buf]
    if uid:
        k = _xor_key(uid)
        variants.append(bytes(buf[i] ^ k[i % len(k)] for i in range(len(buf))))
    plains = list(variants)
    try:
        from Crypto.Cipher import AES
        from Crypto.Util.Padding import unpad
        for v in variants:
            if len(v) % 16:
                continue
            for key in _candidate_keys(uid, password, email):
                for mode in (AES.MODE_CBC, AES.MODE_ECB):
                    try:
                        c = AES.new(key[:16], mode, b"\x00" * 16) if mode == AES.MODE_CBC else AES.new(key[:16], mode)
                        p = c.decrypt(v)
                        try:
                            plains.append(unpad(p, 16))
                        except Exception:
                            plains.append(p)
                    except Exception:
                        pass
    except Exception:
        pass
    for p in plains:
        if not p:
            continue
        # JSON / text
        try:
            t = p.decode("utf-8").strip("\x00").strip()
            if t and all(32 <= ord(ch) < 127 or ch in "\n\r\t" for ch in t):
                try:
                    return json.loads(t)
                except Exception:
                    if t.isdigit() or (len(t) >= 2 and t[0] in "{[\""):
                        return t
        except Exception:
            pass
        # int32/int64 with zero padding around
        for fmt in ("<q", "<i", ">q", ">i"):
            n = struct.calcsize(fmt)
            if len(p) >= n:
                v = struct.unpack(fmt, p[:n])[0]
                rest = p[n:]
                if 0 <= v <= 2_000_000_000 and all(b == 0 for b in rest):
                    return v
    return None
