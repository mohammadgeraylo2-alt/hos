import os, time, json, urllib.request, urllib.error

TOKEN = os.environ["ALTARE_TOKEN"]
TEAM = os.environ["TEAM_ID"]
APP = os.environ["APP_ID"]
BOT = os.environ["BOT_TOKEN"]
CHAT = os.environ["CHAT_ID"]
EVERY = int(os.getenv("EVERY_SEC", "60"))

BASE = f"https://console.altare.gg/api/tenants/{TEAM}/servers/{APP}"
STATES = {"offline", "starting", "running", "stopping"}

def call(url, body=None, auth=True):
    headers = {"Content-Type": "application/json", "User-Agent": "serial-watcher/1.0"}
    if auth:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(body).encode() if body else None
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

def notify(text):
    try:
        res = call(f"https://botapi.rubika.ir/v3/{BOT}/sendMessage",
                   {"chat_id": CHAT, "text": text}, auth=False)
        print("notify", res[:200], flush=True)
    except Exception as e:
        print("notify error", type(e).__name__, flush=True)

was_down = False

while True:
    state = get_state()
    print("state", state, flush=True)

    if state == "offline":
        if not was_down:
            notify("🔴 سرور Altare خاموش شد. دارم روشنش می‌کنم...")
            was_down = True
        try:
            print("start", call(BASE + "/power", {"signal": "start"})[:200], flush=True)
        except Exception as e:
            print("start error", repr(e), flush=True)
    elif state == "running" and was_down:
        notify("🟢 سرور Altare دوباره روشن شد.")
        was_down = False

    time.sleep(EVERY)
