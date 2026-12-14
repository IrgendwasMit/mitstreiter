#!/usr/bin/env python3
"""Mitstreiter: holt Tageswerte aus der Google-Health-API und legt sie als
mitstreiter-health.json in Google Drive ab. Nur Standardbibliothek.

Umgebungsvariablen (GitHub Secrets): GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET,
GOOGLE_REFRESH_TOKEN (nur Google-Health-Berechtigungen) und
GOOGLE_DRIVE_REFRESH_TOKEN (nur drive.file; Google erlaubt beide nicht in
einer Anmeldung). Optional: DAYS (Standard 35), TZ (Europe/Berlin),
DRY_RUN=1 (nur ausgeben, nichts hochladen).
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://health.googleapis.com/v4/users/me/dataTypes"
FILE_NAME = "mitstreiter-health.json"


def http(method, url, token=None, data=None, headers=None):
    h = dict(headers or {})
    if token:
        h["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"{method} {url.split('?')[0]} -> {e.code}: {msg}") from None


def access_token(var="GOOGLE_REFRESH_TOKEN"):
    data = urllib.parse.urlencode({
        "client_id": os.environ["GOOGLE_CLIENT_ID"].strip(),
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ[var].strip(),
        "grant_type": "refresh_token",
    }).encode()
    r = http("POST", "https://oauth2.googleapis.com/token", data=data,
             headers={"Content-Type": "application/x-www-form-urlencoded"})
    scopes = [x.rsplit("/", 1)[-1] for x in r.get("scope", "").split()]
    print(f"{var}: Berechtigungen = {', '.join(scopes) or '?'}")
    if "refresh_token_expires_in" in r:
        days = int(r["refresh_token_expires_in"]) / 86400
        print(f"WARNUNG: Refresh-Token läuft in {days:.1f} Tagen ab (App steht noch auf 'Testing').")
    return r["access_token"]


def list_points(token, dtype, flt, reconcile=False):
    out, page = [], None
    while True:
        q = {"filter": flt}
        if page:
            q["pageToken"] = page
        url = f"{API}/{dtype}/dataPoints{':reconcile' if reconcile else ''}?" + urllib.parse.urlencode(q)
        r = http("GET", url, token)
        out += r.get("dataPoints", [])
        page = r.get("nextPageToken")
        if not page:
            return out


def camel(s):
    a = s.split("-")
    return a[0] + "".join(x.title() for x in a[1:])


def ymd(d):
    return f"{d['year']:04d}-{d['month']:02d}-{d['day']:02d}"


def numbers(obj, prefix=""):
    """Alle Zahlenfelder eines Datenpunkts flach als {pfad: wert}."""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.update(numbers(v, f"{prefix}{k}."))
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        out[prefix[:-1]] = obj
    elif isinstance(obj, str) and re.fullmatch(r"-?\d+(\.\d+)?", obj):
        out[prefix[:-1]] = float(obj)
    return out


def pick(nums, patterns):
    for p in patterns:
        for k, v in nums.items():
            if re.search(p, k, re.I) and not re.search(r"date\.|year|month|day$", k):
                return v
    return None


# dataType -> (Feldname in unserer Datei, Suchmuster für das Wertfeld)
DAILY = {
    "daily-heart-rate-variability": ("hrv", [r"^averageHeartRateVariabilityMilliseconds$", r"rmssd", r"milli"]),
    "daily-resting-heart-rate": ("rhr", [r"^beatsPerMinute$", r"bpm"]),
    "daily-respiratory-rate": ("resp", [r"breathsPerMinute", r"rate"]),
    "daily-oxygen-saturation": ("spo2", [r"^averagePercentage$", r"average"]),
    "daily-vo2-max": ("vo2", [r"vo2", r"max"]),
}


def secs(v):
    """'657.524s' oder 657 -> Sekunden als float."""
    try:
        return float(str(v or 0).rstrip("s") or 0)
    except ValueError:
        return 0.0


def local_date(ts, offset):
    t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return (t + dt.timedelta(seconds=secs(offset))).date().isoformat()


def collect(token, start, end):
    days, raw, errors = {}, {}, []

    def day(d):
        return days.setdefault(d, {"date": d})

    for dtype, (key, pats) in DAILY.items():
        name = camel(dtype)
        try:
            fn = dtype.replace("-", "_")  # Filter: snake_case, Antwort: camelCase
            pts = list_points(token, dtype, f'{fn}.date >= "{start}" AND {fn}.date < "{end}"')
        except RuntimeError as e:
            errors.append(str(e)); continue
        if pts:
            raw[dtype] = pts[0]
        for p in pts:
            body = p.get(name) or next((v for k, v in p.items() if isinstance(v, dict) and "date" in v), None)
            if not body or "date" not in body:
                continue
            v = pick(numbers({k: v for k, v in body.items() if k != "date"}), pats)
            if v is not None:
                day(ymd(body["date"]))[key] = round(float(v), 2)
        if pts and not any(key in d for d in days.values()):
            errors.append(f"{dtype}: Werte nicht erkannt, Feldnamen im Debug-Log prüfen")

    try:  # Hauttemperatur: Abweichung zur eigenen Baseline
        pts = list_points(token, "daily-sleep-temperature-derivations",
                          f'daily_sleep_temperature_derivations.date >= "{start}" AND daily_sleep_temperature_derivations.date < "{end}"')
        if pts:
            raw["daily-sleep-temperature-derivations"] = pts[0]
        for p in pts:
            b = p.get("dailySleepTemperatureDerivations", {})
            if "nightlyTemperatureCelsius" in b and "baselineTemperatureCelsius" in b:
                day(ymd(b["date"]))["tmp"] = round(b["nightlyTemperatureCelsius"] - b["baselineTemperatureCelsius"], 2)
    except Exception as e:
        errors.append(f"{type(e).__name__}: {e}")

    try:  # Schlaf: Hauptschlaf, dem Aufwachtag zugeordnet
        pts = list_points(token, "sleep",
                          f'sleep.interval.civil_end_time >= "{start}" AND sleep.interval.civil_end_time < "{end}"',
                          reconcile=True)
        for p in pts:
            s = p.get("sleep", {})
            iv, summ = s.get("interval", {}), s.get("summary", {})
            if "endTime" not in iv or "minutesAsleep" not in summ:
                continue
            d = day(local_date(iv["endTime"], iv.get("endUtcOffset", "0s")))
            mins = int(float(summ["minutesAsleep"]))
            if mins > d.get("sleep", 0):
                d["sleep"] = mins
    except Exception as e:
        errors.append(f"{type(e).__name__}: {e}")

    try:  # Gewicht
        pts = list_points(token, "weight",
                          f'weight.sample_time.civil_time >= "{start}" AND weight.sample_time.civil_time < "{end}"')
        if pts:
            raw["weight"] = pts[0]
        for p in pts:
            w = p.get("weight", {})
            st = w.get("sampleTime", {})
            nums = numbers({k: v for k, v in w.items() if k != "sampleTime"})
            g = pick(nums, [r"gram"]); kg = pick(nums, [r"kilo", r"weight"])
            val = g / 1000 if g else kg
            if val and "physicalTime" in st:
                day(local_date(st["physicalTime"], st.get("utcOffset", "0s")))["w"] = round(val, 1)
    except Exception as e:
        errors.append(f"{type(e).__name__}: {e}")

    try:  # Workouts
        pts = list_points(token, "exercise",
                          f'exercise.interval.civil_start_time >= "{start}" AND exercise.interval.civil_start_time < "{end}"')
        for p in pts:
            x = p.get("exercise", {})
            iv, m = x.get("interval", {}), x.get("metricsSummary", {})
            if "startTime" not in iv:
                continue
            d = day(local_date(iv["startTime"], iv.get("startUtcOffset", "0s")))
            d.setdefault("workouts", []).append({
                "name": x.get("displayName") or x.get("exerciseType"),
                "min": round(secs(x.get("activeDuration")) / 60),
                "km": round(float(m.get("distanceMillimeters", 0)) / 1e6, 2) or None,
                "hr": round(float(m["averageHeartRateBeatsPerMinute"])) if "averageHeartRateBeatsPerMinute" in m else None,
                "kcal": m.get("caloriesKcal"),
            })
    except Exception as e:
        errors.append(f"{type(e).__name__}: {e}")

    return days, raw, errors


FOLDER = "application/vnd.google-apps.folder"
DRIVE = "https://www.googleapis.com/drive/v3/files"


def drive_find(token, q):
    qs = urllib.parse.urlencode({"q": q + " and trashed = false", "fields": "files(id,parents)"})
    return http("GET", f"{DRIVE}?{qs}", token).get("files", [])


def drive_folder(token, name, parent=None):
    """Ordner finden oder anlegen. Mit drive.file sieht das Skript nur selbst angelegte Ordner."""
    q = f"name = '{name}' and mimeType = '{FOLDER}'" + (f" and '{parent}' in parents" if parent else "")
    found = drive_find(token, q)
    if found:
        return found[0]["id"]
    meta = {"name": name, "mimeType": FOLDER, **({"parents": [parent]} if parent else {})}
    return http("POST", DRIVE + "?fields=id", token, data=json.dumps(meta).encode(),
                headers={"Content-Type": "application/json"})["id"]


def drive_upload(token, payload):
    """Legt die Datei unter Claude_Code/Mitstreiter ab. Ein vorhandener Mitstreiter-Ordner
    wird nicht wieder verschoben, auch wenn du ihn in Drive selbst umgehängt hast."""
    sub = drive_find(token, f"name = 'Mitstreiter' and mimeType = '{FOLDER}'")
    target = sub[0]["id"] if sub else drive_folder(token, "Mitstreiter", drive_folder(token, "Claude_Code"))
    found = drive_find(token, f"name = '{FILE_NAME}'")
    body = json.dumps(payload, ensure_ascii=False, indent=1).encode()
    if found:
        fid, parents = found[0]["id"], found[0].get("parents", [])
        move = ""
        if target not in parents:
            move = "&addParents=" + target + ("&removeParents=" + ",".join(parents) if parents else "")
        http("PATCH", f"https://www.googleapis.com/upload/drive/v3/files/{fid}?uploadType=media{move}", token,
             data=body, headers={"Content-Type": "application/json"})
        return fid
    boundary = "mitstreiter-boundary"
    meta = json.dumps({"name": FILE_NAME, "mimeType": "application/json", "parents": [target]})
    multipart = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
                 f"--{boundary}\r\nContent-Type: application/json\r\n\r\n").encode() + body + f"\r\n--{boundary}--".encode()
    r = http("POST", "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart", token,
             data=multipart, headers={"Content-Type": f"multipart/related; boundary={boundary}"})
    return r["id"]


def check_client_id():
    cid = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    if not cid.endswith(".apps.googleusercontent.com"):
        sys.exit(f"GOOGLE_CLIENT_ID sieht falsch aus ({len(cid)} Zeichen, Ende "
                 f"'...{cid[-12:]}'): erwartet wird die volle Client-ID, die auf "
                 "'.apps.googleusercontent.com' endet.")


def main():
    check_client_id()
    n = int(os.environ.get("DAYS", "35"))
    today = dt.date.today()
    start, end = (today - dt.timedelta(days=n)).isoformat(), (today + dt.timedelta(days=1)).isoformat()
    token = access_token()
    try:  # Ist das Google-Konto mit Google Health verknüpft?
        http("GET", "https://health.googleapis.com/v4/users/me/identity", token)
    except RuntimeError as e:
        if "ACCOUNT_NOT_LINKED" in str(e):
            sys.exit("Das Google-Konto ist nicht mit Google Health verknüpft: in der Google-Health-App "
                     "mit demselben Konto anmelden, mit dem der Refresh Token erstellt wurde.")
        raise
    days, raw, errors = collect(token, start, end)
    payload = {
        "updated": dt.datetime.now().astimezone().isoformat(timespec="minutes"),
        "source": "Google Health API",
        "days": [days[k] for k in sorted(days)],
        "errors": errors,
    }
    filled = sum(1 for d in payload["days"] if len(d) > 1)
    print(f"{filled} Tage mit Daten zwischen {start} und {today}.")
    for e in errors:
        print("FEHLER:", e)
    if os.environ.get("DEBUG"):
        # Nur Feldnamen und Struktur, um das Mapping zu prüfen
        print(json.dumps(raw, indent=1)[:12000])
    if os.environ.get("DRY_RUN"):
        print(json.dumps(payload, ensure_ascii=False, indent=1)[:3000])
        return
    if not os.environ.get("GOOGLE_DRIVE_REFRESH_TOKEN"):
        sys.exit("Secret GOOGLE_DRIVE_REFRESH_TOKEN fehlt: zweite Anmeldung nur mit drive.file anlegen.")
    fid = drive_upload(access_token("GOOGLE_DRIVE_REFRESH_TOKEN"), payload)
    print("Drive-Datei aktualisiert:", fid)
    if errors and not filled:
        sys.exit(1)


if __name__ == "__main__":
    main()
