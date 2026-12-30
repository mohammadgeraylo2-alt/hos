import os, time, urllib.request, urllib.error

TOKEN = os.environ["ALTARE_TOKEN"]
TEAM = os.environ["TEAM_ID"]
APP = os.environ["APP_ID"]
EVERY = int(os.getenv("EVERY_SEC", "300"))

URL = f"https://console.altare.gg/api/tenants/{TEAM}/servers/{APP}/power"

while True:
    req = urllib.request.Request(URL, data=b'{"signal":"start"}', method="POST", headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "serial-watcher/1.0",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(r.status, r.read().decode()[:200], flush=True)
    except urllib.error.HTTPError as e:
        print("error", e.code, e.read().decode()[:200], flush=True)
    except Exception as e:
        print("error", repr(e), flush=True)
    time.sleep(EVERY)
