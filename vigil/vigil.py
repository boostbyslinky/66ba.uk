#!/usr/bin/env python3
"""Vigil 0.1.9 — local, read-only HA energy instrument."""
import argparse
import datetime as dt
import getpass
import json
import logging
import math
import os
from pathlib import Path
import re
import ssl
import subprocess
import time
import urllib.parse
import urllib.request
import urllib.error
import uuid

VERSION = "0.1.9"
CONFIG = Path("/etc/vigil/config.json")
FACES = Path(__file__).resolve().parent / "faces"
LOG = logging.getLogger("vigil")
# role: title, units, minimum, maximum, nominal colour (0–100 RGB)
ROLES = {
    "solar": ("SOLAR GEN", "kW", 0, 5, (22, 16, 8)),
    "home": ("HOUSE DEMAND", "kW", 0, 10, (10, 16, 23)),
    "battery": ("BATTERY SOC", "%", 0, 100, (9, 20, 13)),
    "grid": ("GRID FLOW", "kW", -10, 10, (19, 17, 22)),
}
FAULT = (38, 0, 0)
OVER = (38, 20, 0)

class Fault(Exception):
    pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def request_json(url, *, headers=None, data=None, method="GET", ca=None):
    """Don't forward credentials to redirects or print URLs containing keys."""
    try:
        context = ssl.create_default_context(cafile=ca)
        opener = urllib.request.build_opener(NoRedirect(), urllib.request.ProxyHandler({}),
                                            urllib.request.HTTPSHandler(context=context))
        req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
        with opener.open(req, timeout=4) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        raise Fault(f"HTTP {e.code}") from None
    except (OSError, ValueError, urllib.error.URLError):
        raise Fault("connection, TLS or JSON error") from None

def validate_ha_url(url, allow_http=False):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path.rstrip("/"):
        raise Fault("HA URL must be an http(s) origin without credentials or path")
    if parsed.scheme == "http" and not allow_http:
        raise Fault("HTTP requires explicit acknowledgement; prefer verified HTTPS")
    return url.rstrip("/")

class HA:
    def __init__(self, config):
        self.base = validate_ha_url(config["ha_url"], config.get("allow_http", False))
        self.token = config["ha_token"]
        self.ca = config.get("ha_ca_file") or None
    def get(self, path):
        return request_json(self.base + path, headers={"Authorization": "Bearer " + self.token}, ca=self.ca)
    def states(self):
        return self.get("/api/states")
    def state(self, entity):
        if not re.fullmatch(r"sensor\.[a-z0-9_]+", entity):
            raise Fault("invalid sensor entity ID")
        return self.get("/api/states/" + entity)

class VU:
    base = "http://127.0.0.1:5340/api/v0"
    def __init__(self, key):
        self.key = key
    def call(self, path, params=None, data=None, headers=None):
        url = self.base + path + "?" + urllib.parse.urlencode({"key": self.key, **(params or {})})
        result = request_json(url, headers=headers, data=data, method="POST" if data is not None else "GET")
        if not isinstance(result, dict) or result.get("status") != "ok":
            raise Fault("VU server rejected request")
        return result.get("data")
    def list(self):
        result = self.call("/dial/list")
        if not isinstance(result, list):
            raise Fault("invalid dial list")
        return result
    def dial(self, uid, route, **kwargs):
        if not re.fullmatch(r"[A-Fa-f0-9]+", uid):
            raise Fault("invalid dial UID")
        return self.call(f"/dial/{uid}/{route}", **kwargs)
    def value(self, uid, value):
        self.dial(uid, "set", params={"value": value})
    def colour(self, uid, rgb):
        self.dial(uid, "backlight", params=dict(zip(("red","green","blue"), rgb)))
    def face(self, uid, path):
        boundary = uuid.uuid4().hex
        body = (f'--{boundary}\r\nContent-Disposition: form-data; name="imgfile"; filename="face.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
                + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode())
        self.dial(uid, "image/set", data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})

def report_age(state, now=None):
    reported = state.get("last_reported")
    if not reported:
        return None
    try:
        stamp = dt.datetime.fromisoformat(reported.replace("Z", "+00:00"))
        return ((now or dt.datetime.now(dt.timezone.utc)) - stamp).total_seconds()
    except (ValueError, TypeError, AttributeError):
        raise Fault("invalid report timestamp") from None

def reading(state, role, sign=1, max_age=300, now=None, shared_fresh=False):
    try:
        value = float(state["state"])
        unit = state["attributes"]["unit_of_measurement"]
        if not math.isfinite(value):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise Fault("unavailable, non-numeric or missing unit") from None
    age = report_age(state, now)
    if age is not None and (age < -30 or (age > max_age and not shared_fresh)):
        raise Fault("stale or future-dated source")
    if role == "battery":
        if unit != "%" or not 0 <= value <= 100:
            raise Fault("invalid battery percentage")
    else:
        if unit == "W":
            value /= 1000
        elif unit != "kW":
            raise Fault("unexpected power unit")
        value *= sign
        if role != "grid" and value < -0.02:
            raise Fault("unexpected negative generation/demand")
        if role != "grid":
            value = max(0, value)
    return value

# Only the verified four entities of the same Powerwall installation may
# share freshness evidence. An unrelated entity cannot keep a dial alive.
POWERWALL_ENTITIES = {
    "solar": "solar_power", "home": "load_power",
    "battery": "charge", "grid": "site_power",
}
POWERWALL_PREFIX = "sensor.front_garden_powerwall_192_168_0_247_"

def snapshot(ha, cfg):
    states, results = {}, {}
    for role, d in cfg["dials"].items():
        try:
            states[role] = ha.state(d["entity"])
        except Fault as e:
            results[role] = e
    now = dt.datetime.now(dt.timezone.utc)
    max_age = cfg.get("max_age_seconds", 300)
    same_gateway = all(cfg["dials"][r]["entity"] == POWERWALL_PREFIX + suffix
                       for r, suffix in POWERWALL_ENTITIES.items())
    fresh = set()
    for role, state in states.items():
        try:
            v = reading(state, role, cfg["dials"][role]["sign"], max_age, now)
            age = report_age(state, now)
            if age is not None:
                fresh.add(role)
            if same_gateway and age is None:
                raise Fault("missing report timestamp")
            results[role] = (v, False)
        except Fault as e:
            results[role] = e
    if same_gateway and fresh:
        for role, state in states.items():
            if not isinstance(results[role], Fault):
                continue
            try:
                age = report_age(state, now)
                if age is None or age <= max_age or not (fresh - {role}):
                    continue
                v = reading(state, role, cfg["dials"][role]["sign"], max_age, now,
                            shared_fresh=True)
                results[role] = (v, True)
            except Fault:
                pass
    return results

# Verified HA NetZero integration entities for the same installation.
# NetZero reports the Tesla cloud sampling time in a dedicated diagnostic entity.
NETZERO_PREFIX = "sensor.front_garden_tesla_powerwall_"
NETZERO_ENTITIES = {
    "solar": NETZERO_PREFIX+"solar_power",
    "home": NETZERO_PREFIX+"home_load",
    "battery": NETZERO_PREFIX+"battery",
    "grid": NETZERO_PREFIX+"grid_power",
}
NETZERO_TIMESTAMP = NETZERO_PREFIX+"last_update"
NETZERO_MAX_AGE = 180

class StateView:
    """Read only the needed entities from one HA /api/states response."""
    def __init__(self, states, wanted):
        if not isinstance(states, list):
            raise Fault("invalid HA states response")
        self.items = {s["entity_id"]: s for s in states
                      if isinstance(s, dict) and s.get("entity_id") in wanted}
    def state(self, entity):
        if entity not in self.items:
            raise Fault("HA entity absent")
        return self.items[entity]

def netzero_snapshot(view, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        stamp = dt.datetime.fromisoformat(view.state(NETZERO_TIMESTAMP)["state"].replace("Z", "+00:00"))
        age = (now-stamp).total_seconds()
    except (ValueError, TypeError, KeyError, AttributeError):
        raise Fault("NetZero sampling timestamp invalid or unavailable") from None
    if age > NETZERO_MAX_AGE or age < -30:
        raise Fault("NetZero sampling timestamp stale or future-dated")
    values = {}
    for role, entity in NETZERO_ENTITIES.items():
        # Validity and unit checks still apply. Sampling freshness comes from
        # the explicit source timestamp, not a steady sensor's state-change time.
        # NetZero grid_power is positive importing, negative exporting.
        values[role] = (reading(view.state(entity), role, 1, NETZERO_MAX_AGE,
                                now, shared_fresh=True), False)
    return values, age

def source_snapshot(ha, cfg):
    """Select a complete coherent source, never mix local and cloud values."""
    primary = {r: cfg["dials"][r]["entity"] for r in ROLES}
    known = all(primary[r] == POWERWALL_PREFIX + suffix
                for r,suffix in POWERWALL_ENTITIES.items())
    wanted = set(primary.values())
    if known:
        wanted.update(NETZERO_ENTITIES.values())
        wanted.add(NETZERO_TIMESTAMP)
    try:
        view = StateView(ha.states(), wanted)
    except Fault as e:
        return "fault", {r: Fault(str(e)) for r in ROLES}, "HA connection unavailable"
    if known:
        try:
            cloud, age = netzero_snapshot(view)
            return "netzero", cloud, f"preferred NetZero sample age {age:.0f}s"
        except Fault as e:
            cloud_detail = str(e)
    else:
        cloud_detail = "no verified NetZero mappings"
    local = snapshot(view,cfg)
    if all(not isinstance(local[r],Fault) for r in ROLES):
        return "local", local, f"{cloud_detail}; all local readings valid"
    failed = ", ".join(r for r in ROLES if isinstance(local[r],Fault))
    detail = f"{cloud_detail}; local invalid ({failed})"
    return "fault", {r:Fault(detail) for r in ROLES}, detail

# Shared by the runtime and the generated artwork. The house scale allocates
# equal physical travel to 0–2 kW and 2–10 kW, with a continuous midpoint.
SOLAR_SCALE_BREAK_KW = 1.5
SOLAR_MAJOR_TICKS = (0, .5, 1, 1.5, 2, 3, 4, 5)
SOLAR_MINOR_TICKS = (.25, .75, 1.25, 1.75, 2.5, 3.5, 4.5)
HOME_SCALE_BREAK_KW = 2.0
HOME_MAJOR_TICKS = (0, .5, 1, 1.5, 2, 4, 6, 8, 10)
HOME_MINOR_TICKS = (.25, .75, 1.25, 1.75, 3, 5, 7, 9)

def scale_fraction(value, role):
    _, _, low, high, _ = ROLES[role]
    value = max(low, min(high, value))
    if role == "grid":
        magnitude = abs(value)
        side = .5*magnitude if magnitude <= 1 else .5+.5*(magnitude-1)/9
        return .5 + math.copysign(.5*side,value)
    if role == "solar":
        if value <= SOLAR_SCALE_BREAK_KW:
            return 0.5 * value / SOLAR_SCALE_BREAK_KW
        return 0.5 + 0.5 * (value-SOLAR_SCALE_BREAK_KW)/(high-SOLAR_SCALE_BREAK_KW)
    if role == "home":
        if value <= HOME_SCALE_BREAK_KW:
            return 0.5 * value / HOME_SCALE_BREAK_KW
        return 0.5 + 0.5 * (value-HOME_SCALE_BREAK_KW)/(high-HOME_SCALE_BREAK_KW)
    return (value-low)/(high-low)

def scale(value, role):
    _, _, low, high, _ = ROLES[role]
    return round(100 * scale_fraction(value, role)), not low <= value <= high

def load(path):
    with open(path) as f:
        cfg = json.load(f)
    if set(cfg["dials"]) != set(ROLES):
        raise Fault("exactly four role mappings required")
    uids = [d["uid"].lower() for d in cfg["dials"].values()]
    entities = [d["entity"] for d in cfg["dials"].values()]
    if len(set(uids)) != 4 or len(set(entities)) != 4:
        raise Fault("dial UIDs and sensor entities must be unique")
    if any(d.get("sign", 1) not in (-1,1) for d in cfg["dials"].values()):
        raise Fault("invalid sign")
    if cfg["dials"]["grid"].get("sign") not in (-1,1):
        raise Fault("explicit grid sign is required")
    if not 3 <= cfg.get("poll_seconds", 5) <= 60:
        raise Fault("poll_seconds must be 3–60")
    return cfg

def configure(path):
    if path.exists():
        raise Fault("configuration already exists; edit it explicitly or use a different file")
    base = input("Home Assistant origin (e.g. https://your-local-ha:8123): ").strip()
    allow_http = False
    if base.startswith("http://"):
        allow_http = input("HTTP transmits the HA token in cleartext. Type ACCEPT only on a trusted network: ") == "ACCEPT"
    validate_ha_url(base, allow_http)
    ca = input("Custom CA PEM path (blank for system trust): ").strip() or None
    config = {"ha_url": base, "allow_http": allow_http, "ha_ca_file": ca,
              "ha_token": getpass.getpass("HA dedicated user's long-lived token: "),
              "vu_key": getpass.getpass("VU dedicated application key: "),
              "poll_seconds": 5, "max_age_seconds": 300, "dials": {}}
    ha, vu = HA(config), VU(config["vu_key"])
    candidates = [s for s in ha.states() if s.get("entity_id","").startswith("sensor.")
                  and s.get("attributes",{}).get("unit_of_measurement") in ("W","kW","%")]
    dials = vu.list()
    if len(dials) < 4:
        raise Fault("fewer than four dials visible to the scoped VU key")
    print("\nAvailable dials:")
    for i,d in enumerate(dials,1):
        print(f'{i:2}  {d.get("dial_name","")}  {d["uid"]}')
    used = set()
    for role, (title, unit, *_rest) in ROLES.items():
        print(f"\n{title} — select physical dial by UID (compare label or VU Web UI):")
        i = int(input("Dial number: ")) - 1
        if not 0 <= i < len(dials) or i in used:
            raise Fault("invalid or duplicate dial")
        used.add(i)
        options = [s for s in candidates if (s["attributes"]["unit_of_measurement"] == "%") == (unit == "%")]
        for j,s in enumerate(options,1):
            print(f'{j:3} {s["entity_id"]} | {s["state"]} {s["attributes"]["unit_of_measurement"]}')
        j = int(input("Actual HA sensor number (NOT energy counters): ")) - 1
        if not 0 <= j < len(options):
            raise Fault("invalid sensor selection")
        entity = options[j]["entity_id"]
        if any(d["entity"] == entity for d in config["dials"].values()):
            raise Fault("duplicate sensor")
        sign = 1
        if role == "grid":
            sign = int(input("Grid polarity after checking against Tesla/HA: +1 if positive=import; -1 if positive=export: "))
            if sign not in (-1,1):
                raise Fault("grid polarity must be +1 or -1")
        reading(ha.state(entity),role,sign,config["max_age_seconds"])
        config["dials"][role] = {"uid": dials[i]["uid"], "entity": entity,"sign":sign}
    path.parent.mkdir(parents=True,exist_ok=True)
    fd = os.open(path, os.O_CREAT|os.O_EXCL|os.O_WRONLY, 0o600)
    with os.fdopen(fd,"w") as f:
        json.dump(config,f,indent=2)
        f.write("\n")
    print("Saved configuration. Keys were not displayed.")

def check(cfg):
    ha, vu = HA(cfg), VU(cfg["vu_key"])
    visible = {x["uid"].lower() for x in vu.list()}
    good = True
    source, readings, detail = source_snapshot(ha, cfg)
    print(f"Source: {source.upper()} — {detail}")
    for role,d in cfg["dials"].items():
        try:
            if d["uid"].lower() not in visible:
                raise Fault("UID not returned by VU server")
            result = readings[role]
            if isinstance(result, Fault):
                raise result
            v, shared = result
            p, over = scale(v,role)
            entity = NETZERO_ENTITIES[role] if source=="netzero" else d["entity"]
            print(f"{role}: {entity} = {v:.2f} {ROLES[role][1]} -> {p}% travel" + (" OUT OF RANGE" if over else "") + (" (gateway peer freshness)" if shared else ""))
        except Fault as e:
            print(f"{role}: FAIL: {e}")
            good = False
    return good

def run(cfg, once=False):
    ha, vu = HA(cfg), VU(cfg["vu_key"])
    modes = {}
    values = {}
    last_success = {}
    previous_source = None
    while True:
        start = time.monotonic()
        try:
            visible = {d["uid"].lower() for d in vu.list()}
        except Fault as e:
            LOG.warning("VU unavailable: %s", e)
            visible = set()
        source, readings, detail = source_snapshot(ha, cfg)
        if source != previous_source:
            LOG.info("Telemetry source: %s — %s", source, detail)
            previous_source = source
        for role, d in cfg["dials"].items():
            uid = d["uid"]
            if uid.lower() not in visible:
                modes.pop(role,None)
                values.pop(role,None)
                LOG.warning("%s: dial not listed; cannot signal fault",role)
                continue
            try:
                result = readings[role]
                if isinstance(result, Fault):
                    raise result
                v, shared = result
                p, over = scale(v,role)
                mode = "over" if over else "ok"
                rgb = OVER if over else ROLES[role][4]
            except Fault as e:
                mode, rgb = "fault", FAULT
                LOG.warning("%s: %s; holding previous needle",role,e)
            try:
                refresh = start - last_success.get(role, -1000) >= 60
                if modes.get(role) != mode or refresh:
                    vu.face(uid,FACES / ("fault.png" if mode == "fault" else f"{role}.png"))
                    vu.colour(uid,rgb)
                if mode != "fault" and (values.get(role) != p or modes.get(role) != mode or refresh):
                    vu.value(uid,p)
                    values[role] = p
                if modes.get(role) != mode or refresh:
                    last_success[role] = start
                if modes.get(role) != mode:
                    LOG.info("%s: %s", role,mode)
                modes[role] = mode
            except Fault as e:
                modes.pop(role,None)
                values.pop(role,None)
                LOG.warning("%s: VU write failed: %s",role,e)
        if once:
            return all(modes.get(r) in ("ok","over") for r in ROLES)
        time.sleep(max(0.5, cfg.get("poll_seconds",5)-(time.monotonic()-start)))

def bench(cfg):
    """Explicit, operator-only display test; not a telemetry operating mode."""
    if subprocess.run(["systemctl", "is-active", "--quiet", "vigil.service"]).returncode == 0:
        raise Fault("stop vigil.service before bench testing")
    vu = VU(cfg["vu_key"])
    visible = {d["uid"].lower() for d in vu.list()}
    if not all(d["uid"].lower() in visible for d in cfg["dials"].values()):
        raise Fault("all four dials must be visible for bench test")
    try:
        for position in (0, 50, 100):
            for d in cfg["dials"].values():
                uid = d["uid"]
                vu.face(uid, FACES / f"bench-{position}.png")
                vu.colour(uid, (20,18,15))
                vu.value(uid, position)
            print(f"BENCH TEST — {position}% travel, not live data.", flush=True)
            time.sleep(3)
            input("Photograph all four dials straight on, then press Enter: ")
    finally:
        print("Restoring actual HA readings.", flush=True)
        restored = run(cfg, once=True)
        if not restored:
            LOG.warning("Live readings could not all be restored; check dial fault indications")
    return restored

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,default=CONFIG)
    parser.add_argument("command",choices=["configure","check","run","once","version","bench"])
    args=parser.parse_args()
    logging.basicConfig(level=logging.INFO,format="%(levelname)s %(message)s")
    try:
        if args.command == "version":
            print(VERSION); return 0
        if args.command == "configure":
            configure(args.config); return 0
        cfg=load(args.config)
        if args.command == "bench":
            return 0 if bench(cfg) else 1
        if args.command=="check":
            return 0 if check(cfg) else 1
        return 0 if run(cfg,once=args.command=="once") else 1
    except (Fault, OSError, ValueError, KeyError, TypeError, EOFError) as e:
        # exceptions that may include a credential or local path are intentionally generic
        LOG.error("%s", str(e) if isinstance(e,Fault) else "configuration or local file error")
        return 1
    except KeyboardInterrupt:
        return 130

if __name__ == "__main__":
    raise SystemExit(main())
