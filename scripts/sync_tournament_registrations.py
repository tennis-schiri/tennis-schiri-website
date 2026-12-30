#!/usr/bin/env python3
"""Read only active registration aggregates for every future website tournament.

Authenticated nuLiga reads use only the original login forms and tournament links
exposed to the account. No participant records, raw pages, cookies or credentials
are written or logged. A missing/ambiguous result is never interpreted as zero.
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, date, timezone
from pathlib import Path
from urllib.parse import urlparse, urljoin, parse_qs
from zoneinfo import ZoneInfo
from registration_capture import CaptureError, retained_record, validate_capture

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public/data/tournament-registrations.json"
PORTALS = {"tvbb.liga.nu"}
IDENTITY = "tende-id.liga.nu"
APP = "tende-apps.liga.nu"
APP_HOSTS = PORTALS | {IDENTITY, APP}
NK4 = "www.nk4tour.com"
DENY = re.compile(r"löschen|entfernen|kopieren|speichern|beantragen|anlegen|registrieren|absagen|freigeben|veröffentlichen|abmelden|stornieren|zurückziehen|importieren|senden", re.I)
ADMISSION = re.compile(r"^(?:[^\d\n]{0,40}\s+)?(\d{1,5})\s+Zulassungen?$", re.I)
ACTION = re.compile(r"^Meldungen\s*[/|·]?\s*Zulassungen$", re.I)
KIND = re.compile(r"^(Einzel|Doppel|Mixed)(?:\s+.*)?$", re.I)
CATEGORY_WORDS = re.compile(r"\b(?:Damen|Herren|Mixed|Senioren|Seniorinnen|Junioren|Juniorinnen|Jungen|Mädchen|männlich|weiblich|Aktive|offen|U\s?\d{1,2}|[MW]U\d{1,2}|\d{1,2})\b", re.I)

class ReadError(Exception):
    """Fixed diagnostic codes only; never raw request/driver messages."""

def access_denied(exc):
    return isinstance(exc, ReadError) and str(exc).startswith(("http_401_", "http_403_", "http_429_"))


def compact(value):
    return " ".join((value or "").split())

def norm(value):
    return compact(value).casefold().replace("–", "-").replace("—", "-")

def soup(response):
    return BeautifulSoup(response.text, "html.parser")

def safe(url, allowed):
    p = urlparse(url)
    return (p.scheme == "https" and p.hostname in allowed and not p.username
            and not p.password and not p.port)

def request(session, method, url, allowed, **kwargs):
    for _ in range(10):
        if not safe(url, allowed):
            raise ReadError("unexpected_host")
        response = session.request(method, url, allow_redirects=False, timeout=30, **kwargs)
        if response.status_code in (301, 302, 303, 307, 308):
            url = urljoin(response.url, response.headers["Location"])
            if method == "POST":
                if response.status_code in (307, 308):
                    raise ReadError("post_redirect_refused")
                method, kwargs = "GET", {}
            continue
        # Report only the approved host and numeric HTTP status, never URLs
        # (which may contain session identifiers), headers or response bodies.
        if response.status_code >= 400:
            raise ReadError("http_%d_%s" % (response.status_code, urlparse(url).hostname))
        return response
    raise ReadError("redirect_limit")

def form_data(form):
    data = {x["name"]: x.get("value", "") for x in form.select("input[type=hidden][name]")}
    submit = form.select_one("input[type=submit][name],button[type=submit][name]")
    if submit:
        data[submit["name"]] = submit.get("value", "")
    return data

def password_form(doc):
    return [f for f in doc.select("form") if f.select_one("input[type=password][name]")]

def login(portal, session):
    username = os.environ.get("NULIGA_USERNAME")
    password = os.environ.get("NULIGA_PASSWORD")
    if not username or not password:
        raise ReadError("credentials_missing")
    # Authentication is allowed only on the exact federation and central identity hosts.
    auth_hosts = {portal, IDENTITY}
    r = request(session, "GET", "https://" + portal + "/", auth_hosts)
    d = soup(r)
    forms = password_form(d)
    if not forms:
        first = [f for f in d.select("form") if f.get("method", "").lower() == "post"
                 and f.select_one("input[name=user]")
                 and urlparse(urljoin(r.url, f.get("action", ""))).path.endswith("/wa/login")]
        if len(first) != 1:
            raise ReadError("username_form")
        f = first[0]
        action = urljoin(r.url, f.get("action", ""))
        if not safe(action, {portal}):
            raise ReadError("username_action")
        data = form_data(f)
        data["user"] = username
        r = request(session, "POST", action, auth_hosts, data=data)
        d = soup(r)
        forms = password_form(d)
    if len(forms) != 1:
        raise ReadError("password_form")
    f = forms[0]
    action = urljoin(r.url, f.get("action") or r.url)
    pw = f.select("input[type=password][name]")
    users = [x for x in f.select("input[name]") if x.get("type", "text").casefold() in ("text", "email")
             or x.get("autocomplete") == "username"]
    users = list({x["name"]: x for x in users}.values())
    if not safe(action, auth_hosts) or f.get("method", "").lower() != "post" or len(pw) != 1 or len(users) > 1:
        raise ReadError("password_action")
    data = form_data(f)
    if users:
        data[users[0]["name"]] = username
    data[pw[0]["name"]] = password
    r = request(session, "POST", action, auth_hosts, data=data)
    d = soup(r)
    if urlparse(r.url).hostname != portal or password_form(d) or not re.search(r"abmelden|logout|ausloggen", d.get_text(" ", strip=True), re.I):
        raise ReadError("login_not_confirmed")
    return r, d

def link_label(a):
    return compact(" ".join([a.get_text(" ", strip=True), a.get("title", ""),
                             a.get("aria-label", "")] +
                            [x.get("alt", "") + " " + x.get("title", "") for x in a.select("img")]))

def choose(doc, response, portal, predicate):
    urls = []
    for a in doc.select("a[href]"):
        label = link_label(a)
        href = a["href"]
        url = urljoin(response.url, href)
        if (safe(url, {portal}) and not href.startswith(("#", "javascript:"))
                and not DENY.search(label) and predicate(label)):
            urls.append(url)
    urls = list(dict.fromkeys(urls))
    if len(urls) != 1:
        raise ReadError("navigation_not_unique")
    return urls[0]

def get_page(session, url, portal):
    response = request(session, "GET", url, {portal, IDENTITY})
    if urlparse(response.url).hostname != portal:
        raise ReadError("portal_return")
    return response, soup(response)

def club_alias(value):
    value = norm(value)
    if "saarow" in value: return "bad saarow"
    if "neuenhagen" in value: return "neuenhagen"
    if "rotation" in value or "friedrichsfelde" in value: return "rotation"
    if "ahlbeck" in value: return "ahlbeck"
    return value

def catalogue(today):
    # Reuse the canonical tournament catalogue, not a second hand-maintained list.
    from build_newsletter_events import tournament_rows
    config = json.loads((ROOT / "scripts/nuliga-events.json").read_text())["events"]
    cfg = {e["id"]: e for e in config}
    cards = tournament_rows((ROOT / "public/turniere/index.html").read_text(encoding="utf-8"))
    result = []
    for card in cards:
        event_id = card["id"]
        if not event_id.startswith("turnier-"):
            continue
        if not re.fullmatch(r"turnier-[a-z0-9-]+", event_id):
            raise ReadError("invalid_event_id")
        start = date.fromisoformat(card["date_start"])
        if start < today:
            continue
        title, venue = compact(card["title"]), compact(card["location"])
        if not title or not venue:
            raise ReadError("catalogue_metadata")
        c = cfg.get(event_id, {})
        url = card.get("url", "")
        if safe(url, {NK4}) and parse_qs(urlparse(url).query).get("turnier_id"):
            result.append(dict(id=event_id, date=start, source="nk4", url=url, title=title))
        else:
            club = club_alias(c.get("club_contains") or venue)
            portal = "tvbb.liga.nu"
            result.append(dict(id=event_id, date=start, source="nuliga", club=club, portal=portal,
                               titles=[norm(t) for t in (c.get("title_contains") or [title])], title=title))
    if len({x["id"] for x in result}) != len(result):
        raise ReadError("duplicate_catalogue")
    return result

def title_matches(event, value):
    return any(alias and alias in norm(value) for alias in event["titles"])

def row_links(doc, response, events):
    result = {}
    for event in events:
        expected = event["date"].strftime("%d.%m.%Y")
        candidates = []
        for tr in doc.select("tr"):
            cells = tr.find_all(["td", "th"], recursive=False)
            if not cells or expected not in cells[0].get_text(" ", strip=True):
                continue
            for a in tr.select("a[href]"):
                url = urljoin(response.url, a["href"])
                label = link_label(a)
                if safe(url, {APP}) and title_matches(event, label) and not DENY.search(label):
                    candidates.append(url)
        candidates = list(dict.fromkeys(candidates))
        if len(candidates) == 1:
            result[event["id"]] = candidates[0]
    return result

def find_group(session, portal, page, club, year, events):
    r, d = page
    # Return through the original personal-area link rather than stale session URLs.
    try:
        url = choose(d, r, portal, lambda l: bool(re.search(r"persönlich(?:er|en)\s+bereich", l, re.I)))
        r, d = get_page(session, url, portal)
    except ReadError:
        pass
    url = choose(d, r, portal, lambda l: club in norm(l))
    r, d = get_page(session, url, portal)
    url = choose(d, r, portal, lambda l: bool(re.match(r"^(?:Meine\s+)?Turniere\b|^Turnierverwaltung$", l, re.I)))
    r, d = get_page(session, url, portal)
    result = row_links(d, r, events)
    if len(result) != len(events):
        try:
            url = choose(d, r, portal, lambda l: set(re.findall(r"\b20\d{2}\b", l)) == {str(year)}
                         and not re.search(r"\d{1,2}\.\d{1,2}\.", l))
            r, d = get_page(session, url, portal)
            result.update(row_links(d, r, events))
        except ReadError:
            pass
    return (r, d), result

def category_name(value, kind):
    """Keep competition labels only; never serialize arbitrary UI text."""
    words = CATEGORY_WORDS.findall(value)
    if not any(re.search(r"Damen|Herren|Mixed|Jungen|Mädchen|Junior|männlich|weiblich|U\s?\d|[MW]U\d", w, re.I) for w in words):
        raise ReadError("unknown_category")
    label = compact(" ".join(words))
    if len(label) > 70:
        raise ReadError("category_length")
    label = re.sub(r"\s+offen\b", "", label, flags=re.I)
    label = re.sub(r"\bU\s+(\d+)", r"U\1", label, flags=re.I)
    if kind == "Doppel" and "mixed" not in label.casefold():
        label += " Doppel"
    return label

def parse_nuliga(text):
    """Parse explicit admission counts and pending badges on the competition cards.

    In the verified UI the competition title and type precede the admission label.
    The pending badge, when present, is a standalone integer immediately before
    the repeated 'Meldungen Zulassungen' actions. Missing cards/actions fail closed.
    """
    lines = [compact(x) for x in text.splitlines() if compact(x)]
    positions = [i for i, line in enumerate(lines) if ADMISSION.fullmatch(line)]
    if not positions:
        raise ReadError("admissions_missing")
    # Reject partial views rather than summing only the successfully loaded cards.
    card_headers = []
    for k in range(1, len(lines)):
        kind = KIND.fullmatch(lines[k])
        if not kind:
            continue
        try:
            category_name(lines[k-1],kind[1].capitalize())
        except ReadError:
            continue
        card_headers.append(k)
    if len(card_headers) != len(positions) or any(k+1 not in positions for k in card_headers):
        raise ReadError("incomplete_competition_view")
    rows = []
    for j, i in enumerate(positions):
        if i < 2:
            raise ReadError("card_shape")
        kind = KIND.fullmatch(lines[i-1])
        if not kind:
            raise ReadError("competition_type")
        kind = kind[1].capitalize()
        name = category_name(lines[i-2], kind)
        end = positions[j+1]-2 if j+1 < len(positions) else len(lines)
        segment = lines[i+1:min(end, i+7)]
        actions = [k for k, line in enumerate(segment) if ACTION.fullmatch(line)]
        if not actions:
            raise ReadError("registration_action_missing")
        prefix = segment[:actions[0]]
        if not prefix:
            pending = 0
        elif len(prefix) == 1 and re.fullmatch(r"\d{1,5}", prefix[0]):
            pending = int(prefix[0])
        else:
            raise ReadError("pending_badge_ambiguous")
        confirmed = int(ADMISSION.fullmatch(lines[i])[1])
        rows.append(dict(name=name, type="teams" if kind != "Einzel" else "singles",
                         count=confirmed+pending, confirmed=confirmed, pending=pending))
    # Every explicit admissions/action card must be represented exactly once.
    if len({(norm(x["name"]), x["type"]) for x in rows}) != len(rows):
        raise ReadError("duplicate_competitions")
    if len(rows) > 100 or sum(x["count"] for x in rows) > 10000:
        raise ReadError("count_range")
    return rows

def nk4_counts(event):
    with requests.Session() as s:
        r = request(s, "GET", event["url"], {NK4})
    d = soup(r)
    # Match the requested event, not a generic schedule/registration page.
    if "nk4" not in norm(d.get_text(" ", strip=True)) or "neuenhagen" not in norm(d.get_text(" ", strip=True)) and "neuenhagen" in norm(event["title"]):
        raise ReadError("nk4_event")
    candidates = []
    for table in d.select("table"):
        rows = [[compact(x.get_text(" ", strip=True)) for x in tr.find_all(["td", "th"], recursive=False)]
                for tr in table.select("tr")]
        headers = [i for i, row in enumerate(rows) if "Gemeldet" in row and "Klasse" in row]
        if len(headers) != 1:
            continue
        h = rows[headers[0]]
        k, v = h.index("Klasse"), h.index("Gemeldet")
        result = []
        for row in rows[headers[0]+1:]:
            if len(row) <= max(k,v) or not re.match(r"^(?:Damen|Herren|Mixed|Jungen|Mädchen|Junioren|Juniorinnen)", row[k], re.I):
                continue
            if not re.fullmatch(r"\d{1,5}", row[v]):
                raise ReadError("nk4_count")
            name = row[k]
            if not re.fullmatch(r"(?:Damen|Herren|Mixed|Jungen|Mädchen|Junioren|Juniorinnen)(?:\s+(?:U?\d{1,2}|Einzel|Doppel|Aktive))*", name, re.I):
                raise ReadError("nk4_category")
            kind = "teams" if re.search(r"Mixed|Doppel",name,re.I) else "singles"
            result.append(dict(name=name,type=kind,count=int(row[v])))
        if result:
            candidates.append(result)
    if len(candidates) != 1 or len({x["name"] for x in candidates[0]}) != len(candidates[0]):
        raise ReadError("nk4_table")
    # Existing Neuenhagen event has ten published categories. Reject incomplete responses.
    if event["id"] == "turnier-nk4-neuenhagen-2026-12-29" and len(candidates[0]) != 10:
        raise ReadError("nk4_incomplete")
    return candidates[0]

def browser():
    options = Options()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                "--window-size=1440,1080", "--lang=de-DE"):
        options.add_argument(arg)
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(40)
    return driver

def check_host(driver):
    host = urlparse(driver.current_url).hostname
    if host not in APP_HOSTS:
        raise ReadError("browser_host")
    return host

def add_domain_cookies(driver, session, host):
    if check_host(driver) != host:
        raise ReadError("cookie_domain")
    for c in session.cookies:
        if c.domain.lstrip(".") not in (host, "liga.nu"):
            continue
        value = {"name": c.name, "value": c.value, "path": c.path or "/", "secure": bool(c.secure)}
        if c.domain:
            value["domain"] = c.domain
        if c.expires and c.expires > time.time():
            value["expiry"] = int(c.expires)
        driver.add_cookie(value)

def app_counts(driver, session, event, url):
    # The exact application link was found in the authenticated club/date/title row.
    response = request(session, "GET", url, APP_HOSTS)
    if urlparse(response.url).hostname != APP:
        raise ReadError("app_return")
    # Usually the original app response is already rendered. Use the actual browser
    # view, because its competition counts can be split across DOM text nodes.
    driver.get("https://" + event["portal"] + "/")
    check_host(driver)
    driver.delete_all_cookies()
    add_domain_cookies(driver, session, event["portal"])
    driver.get(url)
    host = check_host(driver)
    if host in (IDENTITY, APP):
        add_domain_cookies(driver, session, host)
        driver.refresh()
        host = check_host(driver)
    if host == IDENTITY:
        pw = [x for x in driver.find_elements(By.CSS_SELECTOR, "input[type=password]") if x.is_displayed()]
        if len(pw) == 1:
            form = pw[0].find_element(By.XPATH, "ancestor::form[1]")
            action = urljoin(driver.current_url, form.get_attribute("action") or driver.current_url)
            users = [x for x in form.find_elements(By.CSS_SELECTOR, "input[type=text],input[type=email],input[autocomplete=username]") if x.is_displayed()]
            submits = [x for x in form.find_elements(By.CSS_SELECTOR, "button[type=submit],input[type=submit]") if x.is_displayed()]
            if safe(action, {IDENTITY}) and len(users) <= 1 and len(submits) == 1:
                if users:
                    users[0].clear()
                    users[0].send_keys(os.environ["NULIGA_USERNAME"])
                pw[0].clear()
                pw[0].send_keys(os.environ["NULIGA_PASSWORD"])
                submits[0].click()
                time.sleep(3)
    if check_host(driver) != APP:
        raise ReadError("app_auth")
    # The app renders asynchronously; the first admission badge may belong
    # to an incomplete view. Wait for identity, all cards and stable aggregates.
    deadline = time.monotonic() + 35
    previous = None
    last_reason = "admissions_missing"
    while time.monotonic() < deadline:
        if check_host(driver) != APP:
            raise ReadError("app_auth")
        text = driver.find_element(By.TAG_NAME, "body").text
        try:
            if not title_matches(event, text[:2000]) or "konkurrenzen" not in norm(text):
                raise ReadError("app_identity")
            rows = parse_nuliga(text)
            if event["id"] == "turnier-bad-saarow-2026-12-27" and len(rows) != 9:
                raise ReadError("incomplete_bad_saarow")
            if rows == previous:
                return rows
            previous = rows
            last_reason = "unstable_competition_view"
        except ReadError as exc:
            previous = None
            last_reason = str(exc)
        time.sleep(1.5)
    raise ReadError(last_reason)

def record(event, rows, timestamp):
    return dict(source=event["source"], date_start=event["date"].isoformat(), status="current",
                checked_at=timestamp, attempted_at=timestamp, competitions=rows,
                singles=sum(x["count"] for x in rows if x["type"]=="singles"),
                teams=sum(x["count"] for x in rows if x["type"]=="teams"))

def fail_record(event, previous, timestamp):
    if (previous and previous.get("source")==event["source"] and
            previous.get("date_start")==event["date"].isoformat() and previous.get("checked_at")
            and isinstance(previous.get("competitions"),list) and previous["competitions"]):
        return dict(previous, status="stale", attempted_at=timestamp)
    return dict(source=event["source"], date_start=event["date"].isoformat(),
                status="unavailable", attempted_at=timestamp)

def main():
    parser = argparse.ArgumentParser(description="Turniermeldungen lesen oder autorisierte Summen übernehmen")
    parser.add_argument("--mode", choices=("public", "capture", "authorized"), default="public")
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    stamp = now.isoformat(timespec="seconds")
    today = datetime.now(ZoneInfo("Europe/Berlin")).date()
    events = catalogue(today)
    old_feed = json.loads(OUT.read_text()) if OUT.exists() else {}
    old = old_feed.get("events", {})
    output = {e["id"]: retained_record(e, old.get(e["id"]), now) for e in events}
    if args.mode == "capture":
        try:
            captured = validate_capture(os.environ.get("REGISTRATION_CAPTURE", ""), events, old, now)
        except CaptureError as exc:
            print("CAPTURE_REJECTED", str(exc), flush=True)
            return 2
        output.update(captured)
        for event_id, item in captured.items():
            print("CAPTURE_OK", event_id, "singles", item["singles"], "teams", item["teams"], flush=True)
    else:
        for event in events:
            if event["source"] == "nk4" or args.mode == "authorized":
                output[event["id"]] = fail_record(event, old.get(event["id"]), stamp)
    failures = 0
    def success(event, rows):
        output[event["id"]] = record(event, rows, stamp)
        print("OK", event["id"], "singles", output[event["id"]]["singles"], "teams", output[event["id"]]["teams"], flush=True)
    def failed(event, exc):
        nonlocal failures
        failures += 1
        reason = str(exc) if isinstance(exc, ReadError) else type(exc).__name__
        print("UNAVAILABLE", event["id"], reason, flush=True)
    for event in events:
        if args.mode != "capture" and event["source"] == "nk4":
            try: success(event, nk4_counts(event))
            except Exception as exc: failed(event, exc)
    for portal in sorted({e["portal"] for e in events if args.mode == "authorized" and e["source"]=="nuliga"}):
        subset = [e for e in events if e["source"]=="nuliga" and e["portal"]==portal]
        with requests.Session() as s:
            s.headers["User-Agent"] = "Mozilla/5.0 (compatible; TennisSchiri-ReadOnly/1.0)"
            try:
                page = login(portal, s)
            except Exception as exc:
                for e in subset: failed(e,exc)
                continue
            links = {}
            denied = None
            for club, year in sorted({(e["club"],e["date"].year) for e in subset}):
                group = [e for e in subset if e["club"]==club and e["date"].year==year]
                try:
                    page, found = find_group(s,portal,page,club,year,group)
                    links.update(found)
                except Exception as exc:
                    reason = str(exc) if isinstance(exc, ReadError) else type(exc).__name__
                    for e in group: print("GROUP_UNAVAILABLE",e["id"],reason,flush=True)
                    if access_denied(exc):
                        denied = exc
                        break
                    # Refresh the personal portal before the next group without trying alternate credentials.
                    try:
                        page = get_page(s,"https://"+portal+"/",portal)
                    except Exception as refresh_exc:
                        if access_denied(refresh_exc):
                            denied = refresh_exc
                            break
            for event in subset:
                if denied:
                    failed(event, denied)
                    continue
                if event["id"] not in links:
                    failed(event,ReadError("tournament_not_available"));continue
                # Isolate application state between tournaments. On transient
                # rendering or navigation failures retry once in a new browser.
                for attempt in range(2):
                    driver = None
                    try:
                        driver = browser()
                        rows = app_counts(driver,s,event,links[event["id"]])
                        success(event,rows)
                        break
                    except Exception as exc:
                        if access_denied(exc):
                            denied = exc
                            failed(event,exc)
                            break
                        if attempt == 1:
                            failed(event,exc)
                        else:
                            reason = str(exc) if isinstance(exc, ReadError) else type(exc).__name__
                            print("RETRY",event["id"],reason,flush=True)
                    finally:
                        if driver:
                            driver.quit()
    if args.mode == "public":
        print("NULIGA_PAUSED: Kein automatischer Abruf; autorisierte Erfassung verwenden.", flush=True)
    result = {"version":1,"updated_at":stamp,"events":output}
    if old_feed.get("version") == 1 and output == old:
        result = old_feed
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(OUT)
    current = sum(item["status"] == "current" for item in output.values())
    print("SUMMARY", args.mode, len(events), "events", current, "current", len(events)-current, "unavailable_or_stale", failures, "failed_attempts", flush=True)
    # Failures do not erase earlier values; the published status explicitly marks them.
    return 0

if __name__ == "__main__":
    sys.exit(main())
