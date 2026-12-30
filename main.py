import os, time, json, urllib.request, urllib.error

TOKEN = os.environ["ALTARE_TOKEN"]
TEAM = os.environ["TEAM_ID"]
APP = os.environ["APP_ID"]
BOT = os.environ["BOT_TOKEN"]
CHAT = os.getenv("CHAT_ID", "").strip()
if not CHAT.startswith(("b0", "u0", "g0", "c0")):
    CHAT = ""
EVERY = int(os.getenv("EVERY_SEC", "60"))
CONNECT_TEXT = os.getenv("CONNECT_TEXT", "/connect")

BASE = f"https://console.altare.gg/api/tenants/{TEAM}/servers/{APP}"
RUBIKA = f"https://botapi.rubika.ir/v3/{BOT}/"
STATES = {"offline", "starting", "running", "stopping"}
offset = None


def call(url, body=None, auth=True):
    headers = {"Content-Type": "application/json", "User-Agent": "serial-watcher/1.0"}
    if auth:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()


def find_state(obj):
    if isinstance(obj, dict):
        for k in ("current_state", "currentState", "state", "status", "power"):
            v = obj.get(k)
            if isinstance(v, str) and v.lower() in STATES:
                return v.lower()
        obj = list(obj.values())
    if isinstance(obj, list):
        for v in obj:
            s = find_state(v)
            if s:
                return s
    return None


def probe():
    for p in ("", "/status", "/power", "/utilization", "/stats", "/resources", "/details"):
        try:
            raw = call(BASE + p)
            low = raw.lower()
            hits = [raw[max(0, i - 60):i + 80]
                    for w in ("running", "offline", "starting", "stopping")
                    for i in [low.find(w)] if i >= 0]
            print("PROBE", repr(p), 200, len(raw), hits or raw[:200], flush=True)
        except urllib.error.HTTPError as e:
            print("PROBE", repr(p), e.code, flush=True)
        except Exception as e:
            print("PROBE", repr(p), type(e).__name__, flush=True)


def get_state():
    for path in ("/resources", "/details"):
        try:
            raw = call(BASE + path)
            state = find_state(json.loads(raw))
            if state:
                return state
            print("unknown", path, raw[:500], flush=True)
        except urllib.error.HTTPError as e:
            print("error", path, e.code, flush=True)
        except Exception as e:
            print("error", path, repr(e), flush=True)
    return None


def find_chat_id():
    global CHAT, offset
    try:
        body = {"limit": 100}
        if offset:
            body["offset_id"] = offset
        res = json.loads(call(RUBIKA + "getUpdates", body, auth=False))
        data = res.get("data") or {}
        for u in data.get("updates") or []:
            msg = u.get("new_message") or {}
            if (msg.get("text") or "").strip() == CONNECT_TEXT and u.get("chat_id"):
                CHAT = u["chat_id"]
                print("CHAT_ID =", CHAT, flush=True)
                notify("✅ وصل شد. چت آیدی شما:\n" + CHAT)
                return
        offset = data.get("next_offset_id") or offset
        print(f"chat_id not found, send {CONNECT_TEXT} to the bot",
              res.get("status"), flush=True)
    except Exception as e:
        print("getUpdates error", type(e).__name__, flush=True)


def notify(text, pin=False):
    if not CHAT:
        print("notify skipped: no chat_id", flush=True)
        return
    try:
        res = call(RUBIKA + "sendMessage",
                   {"chat_id": CHAT, "text": text}, auth=False)
        print("notify", res[:200], flush=True)
        if pin:
            mid = json.loads(res)["data"]["message_id"]
            out = call(RUBIKA + "pinChatMessage",
                       {"chat_id": CHAT, "message_id": mid}, auth=False)
            print("pin", out[:200], flush=True)
    except Exception as e:
        print("notify error", type(e).__name__, flush=True)


probe()
was_down = False

while True:
    if not CHAT:
        find_chat_id()

    state = get_state()
    print("state", state, flush=True)

    if state == "offline":
        if not was_down:
            notify("🔴 سرور Altare خاموش شد. دارم روشنش می‌کنم...")
            was_down = True
        try:
            print("start", call(BASE + "/power", {"signal": "start"})[:200], flush=True)
        except urllib.error.HTTPError as e:
            print("start error", e.code, e.read()[:500], flush=True)
        except Exception as e:
            print("start error", repr(e), flush=True)
    elif state == "running" and was_down:
        notify("🟢 سرور Altare دوباره روشن شد.", pin=True)
        was_down = False

    time.sleep(EVERY)
