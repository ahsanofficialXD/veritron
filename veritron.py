#!/usr/bin/env python3
import json
import os
import re
import socket
import ssl
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

VERSION = "3.0"

G = "\033[92m"
R = "\033[91m"
Y = "\033[93m"
C = "\033[96m"
W = "\033[97m"
D = "\033[0m"
B = "\033[1m"

BANNER = r"""
__     __  _____  ____   ___  _____  ____    ___   _   _
\ \   / / | ____||  _ \ |_ _||_   _||  _ \  / _ \ | \ | |
 \ \ / /  |  _|  | |_) | | |   | |  | |_) || | | ||  \| |
  \ V /   | |___ |  _ <  | |   | |  |  _ < | |_| || |\  |
   \_/    |_____||_| \_\|___|  |_|  |_| \_\ \___/ |_| \_|
"""

RISKY_TLDS = {
    ".tk", ".ml", ".ga", ".cf", ".gq", ".xyz", ".top", ".buzz",
    ".work", ".click", ".link", ".online", ".site", ".fun", ".icu",
    ".cyou", ".shop", ".live", ".vip", ".cam", ".rest", ".bar",
}

KNOWN_BRANDS = {
    # --- Global: search, social, video, messaging ---
    "google": "google.com",
    "gmail": "gmail.com",
    "youtube": "youtube.com",
    "facebook": "facebook.com",
    "meta": "meta.com",
    "instagram": "instagram.com",
    "whatsapp": "whatsapp.com",
    "telegram": "telegram.org",
    "twitter": "twitter.com",
    "linkedin": "linkedin.com",
    "reddit": "reddit.com",
    "discord": "discord.com",
    "tiktok": "tiktok.com",
    "snapchat": "snapchat.com",
    "pinterest": "pinterest.com",
    "netflix": "netflix.com",
    "spotify": "spotify.com",
    # --- Global: shopping & services ---
    "amazon": "amazon.com",
    "ebay": "ebay.com",
    "aliexpress": "aliexpress.com",
    "shopee": "shopee.com",
    "lazada": "lazada.com",
    "walmart": "walmart.com",
    "ikea": "ikea.com",
    "airbnb": "airbnb.com",
    "booking": "booking.com",
    "uber": "uber.com",
    "steam": "steampowered.com",
    "roblox": "roblox.com",
    # --- Global: tech ---
    "apple": "apple.com",
    "icloud": "icloud.com",
    "microsoft": "microsoft.com",
    "outlook": "outlook.com",
    "adobe": "adobe.com",
    "dropbox": "dropbox.com",
    "zoom": "zoom.us",
    "samsung": "samsung.com",
    # --- Global: payments & banks ---
    "paypal": "paypal.com",
    "venmo": "venmo.com",
    "cashapp": "cash.app",
    "zelle": "zellepay.com",
    "wise": "wise.com",
    "revolut": "revolut.com",
    "stripe": "stripe.com",
    "skrill": "skrill.com",
    "westernunion": "westernunion.com",
    "moneygram": "moneygram.com",
    "visa": "visa.com",
    "mastercard": "mastercard.com",
    "chase": "chase.com",
    "hsbc": "hsbc.com",
    # --- Global: crypto ---
    "binance": "binance.com",
    "coinbase": "coinbase.com",
    "kraken": "kraken.com",
    "ledger": "ledger.com",
    "opensea": "opensea.io",
    # --- Global: delivery ---
    "dhl": "dhl.com",
    "fedex": "fedex.com",
    "ups": "ups.com",
    # --- Bangladesh ---
    "bkash": "bkash.com",
    "nagad": "nagad.com.bd",
    "rocket": "dutchbanglabank.com",
    "daraz": "daraz.com.bd",
    "grameenphone": "grameenphone.com",
    "robi": "robi.com.bd",
    "banglalink": "banglalink.net",
    # --- Regional: popular brands in other countries ---
    "flipkart": "flipkart.com",
    "paytm": "paytm.com",
    "phonepe": "phonepe.com",
    "gcash": "gcash.com",
    "maya": "maya.ph",
    "mercadolibre": "mercadolibre.com",
    "jumia": "jumia.com",
    "tokopedia": "tokopedia.com",
    "easypaisa": "easypaisa.com.pk",
    "jazzcash": "jazzcash.com.pk",
    "mpesa": "mpesa.com",
    "line": "line.me",
    "kakao": "kakao.com",
    "yandex": "yandex.com",
    "ozon": "ozon.ru",
    "wildberries": "wildberries.ru",
    "payu": "payu.com",
}

# Real domains owned by the brands above (CDNs, sister sites).
# Brand checks are skipped for these so legit sites are not flagged.
OFFICIAL_EXTRA = {
    "amazonaws.com", "googleapis.com", "gstatic.com",
    "googleusercontent.com", "fbcdn.net", "fb.com",
    "messenger.com", "microsoftonline.com", "live.com",
    "office.com", "sharepoint.com", "windows.net",
    "azure.com", "steamcommunity.com", "discordapp.com",
}

PHISH_WORDS = [
    "verify your account", "account suspended", "account will be closed",
    "claim your prize", "you have won", "urgent action required",
    "confirm your password", "update your payment", "limited time offer",
    "click here to claim", "your account has been locked",
]

PUBLIC_SUFFIX_2 = {
    "co.uk", "com.bd", "edu.bd", "ac.bd", "gov.bd", "org.bd", "net.bd",
    "co.in", "com.au", "ac.uk", "org.uk", "co.nz", "com.br", "co.za",
}

TRUSTED_APEX = {
    "google.com", "youtube.com", "facebook.com", "instagram.com",
    "microsoft.com", "apple.com", "amazon.com", "dropbox.com",
    "linkedin.com", "x.com", "whatsapp.com", "telegram.org",
    "drive.google.com", "docs.google.com",
}


def apex_domain(host):
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    suffix = ".".join(parts[-2:])
    if suffix in PUBLIC_SUFFIX_2 and len(parts) >= 3:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def looks_random_token(seg):
    if len(seg) < 12:
        return False
    has_upper = any(c.isupper() for c in seg)
    has_lower = any(c.islower() for c in seg)
    has_digit = any(c.isdigit() for c in seg)
    if not (has_upper and has_lower and has_digit):
        return False
    vowels = sum(1 for c in seg.lower() if c in "aeiou")
    return vowels / len(seg) < 0.3

REPORT = []


def say(text="", color=""):
    REPORT.append(text)
    print((color + text + D) if color else text)


def section(title):
    say()
    say("--- " + title + " ---", B)


def pause():
    try:
        input("\n" + W + "[Press Enter to continue] " + D)
    except (EOFError, KeyboardInterrupt):
        print()
        sys.exit(0)


def banner():
    print(C + B + BANNER + D)
    print(C + "              made by 4HS4N" + D)
    print(C + "          Veritron  v" + VERSION + "  |  Detect fake websites" + D)
    print(W + "  " + "=" * 52 + D)


def http_get(url, timeout=12, headers=None):
    req = urllib.request.Request(url, headers=headers or {
        "User-Agent": "Veritron/3.0",
        "Accept": "application/json, text/html",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers


def clean_domain(raw):
    raw = raw.strip()
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    try:
        host = urllib.parse.urlparse(raw).netloc or ""
    except Exception:
        host = ""
    host = host.split("@")[-1].split(":")[0].lower()
    if host.startswith("www."):
        host = host[4:]
    return host, raw.startswith("https://")


def rdap_info(domain):
    for target in (domain, apex_domain(domain)):
        try:
            data, _ = http_get("https://rdap.org/domain/" + target, timeout=15)
            info = json.loads(data)
        except Exception:
            continue
        if "errorCode" in info:
            continue
        out = {"registrar": None, "created": None, "expires": None, "ns": []}
        for e in info.get("entities", []):
            for role in e.get("roles", []):
                if role == "registrar":
                    for v in e.get("vcardArray", [None, []])[1]:
                        if v[0] == "fn":
                            out["registrar"] = v[3]
        for event in info.get("events", []):
            action = event.get("eventAction")
            if action in ("registration", "expiration"):
                try:
                    dt = datetime.fromisoformat(
                        event.get("eventDate", "").replace("Z", "+00:00"))
                except Exception:
                    continue
                if action == "registration":
                    out["created"] = (dt.date().isoformat(),
                                      (datetime.now(timezone.utc) - dt).days)
                else:
                    out["expires"] = dt.date().isoformat()
        for ns in info.get("nameservers", []):
            name = ns.get("ldhName")
            if name:
                out["ns"].append(name)
        return out
    return None


def ip_info(domain, ip=None):
    if ip is None:
        try:
            ip = socket.gethostbyname(domain)
        except Exception:
            return None, None
    try:
        data, _ = http_get("http://ip-api.com/json/" + ip +
                           "?fields=status,country,city,isp,org", timeout=10)
        geo = json.loads(data)
        if geo.get("status") != "success":
            return ip, None
        return ip, geo
    except Exception:
        return ip, None


def dns_records(domain):
    out = {}
    for rtype in ("A", "MX", "TXT", "NS"):
        try:
            data, _ = http_get(
                "https://dns.google/resolve?name=" + domain + "&type=" + rtype,
                timeout=10)
            res = json.loads(data)
            vals = []
            for a in res.get("Answer", []):
                vals.append(a.get("data", ""))
            out[rtype] = vals
        except Exception:
            out[rtype] = None
    return out


def wayback_info(url):
    try:
        data, _ = http_get(
            "http://archive.org/wayback/available?url=" + urllib.parse.quote(url),
            timeout=10)
        res = json.loads(data)
        snap = res.get("archived_snapshots", {}).get("closest", {})
        if snap.get("available"):
            ts = snap.get("timestamp", "")
            if len(ts) >= 8:
                return "%s-%s-%s" % (ts[0:4], ts[4:6], ts[6:8])
            return ts
        return "none"
    except Exception:
        return None


FEED_FILE = "openphish_feed.txt"
FEED_URL = "https://openphish.com/feed.txt"
FEED_MAX_AGE = 6 * 3600

URLHAUS_KEY_FILE = "urlhaus_key.txt"
URLHAUS_API = "https://urlhaus.abuse.ch/api/"


def urlhaus_check(url):
    # Since Oct 2026 URLhaus needs a free Auth-Key (get one at
    # https://auth.abuse.ch and save it in urlhaus_key.txt).
    # Without the key this check is skipped — OpenPhish still runs.
    if not os.path.exists(URLHAUS_KEY_FILE):
        return "no_key"
    try:
        with open(URLHAUS_KEY_FILE, encoding="utf-8") as f:
            key = f.read().strip()
    except Exception:
        return None
    if not key:
        return "no_key"
    try:
        body = urllib.parse.urlencode({"url": url}).encode()
        req = urllib.request.Request(URLHAUS_API, data=body, headers={
            "Auth-Key": key,
            "User-Agent": "Veritron/3.0",
        })
        with urllib.request.urlopen(req, timeout=15) as r:
            res = json.loads(r.read())
        status = res.get("query_status")
        if status == "ok":
            return "phishing"
        if status == "no_results":
            return "clean"
        return None
    except Exception:
        return None


def threat_check(url):
    import time
    use_cache = False
    if os.path.exists(FEED_FILE):
        age = time.time() - os.path.getmtime(FEED_FILE)
        use_cache = age < FEED_MAX_AGE
    if not use_cache:
        try:
            data, _ = http_get(FEED_URL, timeout=20)
            with open(FEED_FILE, "wb") as f:
                f.write(data)
        except Exception:
            if not os.path.exists(FEED_FILE):
                return None
    try:
        with open(FEED_FILE, encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip().lower()
                if not line:
                    continue
                if url.lower() == line or url.lower().rstrip("/") == line.rstrip("/"):
                    return "phishing"
        domain = clean_domain(url)[0]
        with open(FEED_FILE, encoding="utf-8", errors="ignore") as f:
            for line in f:
                if domain in line.lower():
                    return "phishing"
        return "clean"
    except Exception:
        return None


def ssl_details(domain, ip=None):
    ctx = ssl.create_default_context()
    target = ip or domain
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    try:
        if proxy:
            pu = urllib.parse.urlparse(proxy)
            raw = socket.create_connection((pu.hostname, pu.port or 3128),
                                           timeout=10)
            req = "CONNECT %s:443 HTTP/1.1\r\nHost: %s:443\r\n" % (target, target)
            if pu.username and pu.password:
                import base64
                cred = base64.b64encode(
                    ("%s:%s" % (urllib.parse.unquote(pu.username),
                                urllib.parse.unquote(pu.password))).encode()).decode()
                req += "Proxy-Authorization: Basic %s\r\n" % cred
            req += "\r\n"
            raw.sendall(req.encode())
            resp = b""
            while b"\r\n\r\n" not in resp:
                chunk = raw.recv(4096)
                if not chunk:
                    break
                resp += chunk
            if b" 200 " not in resp.split(b"\r\n")[0]:
                raw.close()
                return None
            sock = raw
        else:
            sock = socket.create_connection((target, 443), timeout=10)
        with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
            cert = ssock.getpeercert()
    except Exception:
        return None
    try:
        exp = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z")
        exp = exp.replace(tzinfo=timezone.utc)
        days = (exp - datetime.now(timezone.utc)).days
    except Exception:
        return None

    def name(parts):
        out = []
        for item in parts:
            if isinstance(item, tuple) and len(item) == 2 \
                    and isinstance(item[0], str):
                out.append("%s=%s" % item)
            elif isinstance(item, tuple):
                for sub in item:
                    if isinstance(sub, tuple) and len(sub) == 2:
                        out.append("%s=%s" % sub)
        return ", ".join(out)
    issuer = name(cert.get("issuer", []))
    subject = name(cert.get("subject", []))
    return {"issuer": issuer, "subject": subject,
            "expires": exp.date().isoformat(), "days_left": days}


def page_scan(url):
    chain = expand_link(url)
    final_url = chain[-1]
    final_host, _ = clean_domain(final_url)
    orig_host, _ = clean_domain(url)
    redirected_other = apex_domain(final_host) != apex_domain(orig_host)
    try:
        data, headers = http_get(final_url, timeout=12)
    except Exception:
        return {"error": True, "redirected_other": redirected_other,
                "final_url": final_url, "chain": chain}
    html_text = data[:200000].decode("utf-8", errors="ignore")
    title = re.search(r"<title[^>]*>(.*?)</title>", html_text,
                      re.IGNORECASE | re.DOTALL)
    has_login = bool(re.search(r'type\s*=\s*["\']password["\']',
                               html_text, re.IGNORECASE))
    lower = html_text.lower()
    hits = [w for w in PHISH_WORDS if w in lower]
    wallet_words = ["connect wallet", "seed phrase", "recovery phrase",
                    "enter your mnemonic", "import wallet",
                    "enter your private key", "verify your wallet"]
    wallet_trap = any(w in lower for w in wallet_words)
    ext_links = len(re.findall(r'href\s*=\s*["\']https?://', html_text))
    tech = []
    server = headers.get("Server", "")
    if server:
        tech.append("Server: " + server)
    if headers.get("X-Powered-By"):
        tech.append("Powered by: " + headers["X-Powered-By"])
    if headers.get("cf-ray"):
        tech.append("Cloudflare")
    if "wp-content" in html_text or "wordpress" in lower:
        tech.append("WordPress")
    if "shopify" in lower:
        tech.append("Shopify")
    if "react" in lower and "react-dom" in lower:
        tech.append("React")
    return {
        "title": (title.group(1).strip()[:80] if title else None),
        "has_login": has_login, "phish_words": hits,
        "wallet_trap": wallet_trap,
        "ext_links": ext_links, "tech": tech,
        "redirected_other": redirected_other,
        "final_url": final_url, "chain": chain,
    }


def expand_link(url):
    chain = [url]
    current = url
    for _ in range(5):
        try:
            req = urllib.request.Request(current, method="HEAD",
                                         headers={"User-Agent": "Veritron/3.0"})
            opener = urllib.request.build_opener(NoRedirectHandler())
            opener.open(req, timeout=10)
            break
        except urllib.error.HTTPError as e:
            loc = e.headers.get("Location")
            if loc and e.code in (301, 302, 303, 307, 308):
                current = urllib.parse.urljoin(current, loc)
                chain.append(current)
                continue
            break
        except Exception:
            break
    return chain


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def is_ip(host):
    return re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host) is not None


def _levenshtein(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def check_site(raw, interactive=True):
    global REPORT
    REPORT = []
    domain, is_https = clean_domain(raw)
    if not domain or "." not in domain:
        say("Give a valid link or domain (e.g. example.com).", R)
        return None
    full_url = raw.strip()
    if not full_url.startswith(("http://", "https://")):
        full_url = "https://" + full_url

    score = 100
    notes = []

    say()
    say("Checking: " + domain, B)

    section("Basic checks")
    if is_https:
        say("[+] Uses HTTPS — good.", G)
    else:
        say("[-] Not HTTPS! The link starts with http://", R)
        notes.append("Entering information on a non-HTTPS site is dangerous.")
        score -= 15

    if is_ip(domain):
        say("[-] Uses a raw IP address instead of a domain name!", R)
        notes.append("Real organizations never run their site on an IP address.")
        score -= 30

    if "xn--" in domain:
        say("[-] Domain contains punycode characters — it may look real but be a copy.", R)
        notes.append("Punycode domains are often copies of real sites.")
        score -= 20

    tld = "." + domain.rsplit(".", 1)[-1]
    if tld in RISKY_TLDS:
        say("[-] Domain ending (%s) is often seen on fake sites." % tld, R)
        score -= 10

    if domain.count("-") >= 3:
        say("[-] Domain has many hyphens (-) — a fake-site sign.", R)
        score -= 10
    if domain.count(".") >= 3:
        say("[-] Has many levels of subdomains — be careful with links like login.example.xyz.com", R)
        score -= 10

    labels = domain.split(".")
    if len(labels) >= 3:
        first = labels[0]
        if len(first) <= 3 and any(c.isdigit() for c in first) \
                and apex_domain(domain) not in TRUSTED_APEX:
            say("[-] Short random-looking subdomain ('%s') — often used by phishing links." % first, R)
            score -= 5

    path = urllib.parse.urlparse(full_url).path
    if apex_domain(domain) not in TRUSTED_APEX:
        for seg in path.split("/"):
            if looks_random_token(seg):
                say("[-] Link has a random-looking code in it (%s...) — typical of phishing links." % seg[:12], R)
                notes.append("Random codes in a link often hide the real destination.")
                score -= 10
                break

    apex = apex_domain(domain)
    if apex not in OFFICIAL_EXTRA:
        labels = domain.split(".")
        for brand, official in KNOWN_BRANDS.items():
            if domain == official or domain.endswith("." + official):
                continue
            hit = False
            for lab in labels:
                if lab == brand:
                    hit = True
                    break
                if lab.startswith(brand):
                    rest = lab[len(brand):]
                    if rest and rest[0] in "-_.":
                        hit = True
                        break
                    if rest and rest[0].isdigit():
                        hit = True
                        break
            if not hit and len(brand) >= 5 and brand in domain:
                hit = True
            if hit:
                say("[-] Contains '%s', but it is NOT the official domain (%s)!" % (brand, official), R)
                notes.append("The real %s address is: %s" % (brand, official))
                score -= 25
                break

    # Typosquat check: a domain that is one small change away from a
    # famous brand (paypa1, arnazon, goggle) but is not the real one.
    # Edit distance of 2 or less, same first letter, similar length.
    if apex not in OFFICIAL_EXTRA:
        base = apex.rsplit(".", 1)[0] if "." in apex else apex
        nosep = base.replace("-", "").replace("_", "")
        for brand, official in KNOWN_BRANDS.items():
            if len(brand) < 4:
                continue
            if domain == official or domain.endswith("." + official):
                continue
            if brand in domain:
                continue
            if not base or base[0] != brand[0]:
                continue
            if abs(len(base) - len(brand)) > 1:
                continue
            dist = min(_levenshtein(base, brand),
                       _levenshtein(nosep, brand))
            if dist <= 2:
                say("[-] This domain looks like a misspelling of '%s' (real: %s)!" % (brand, official), R)
                notes.append("Check the spelling carefully — %s is the real address." % official)
                score -= 25
                break

    section("Domain registration (WHOIS)")
    rdap = rdap_info(domain)
    age_days = None
    if rdap is None:
        say("[?] Registration info unknown (internet or RDAP problem).", Y)
        say("[-] Domain age could not be verified at all.", R)
        notes.append("Registration info could not be checked — decide from the other signals.")
        score -= 10
    else:
        if rdap["registrar"]:
            say("[i] Registrar: " + rdap["registrar"], C)
        if rdap["created"]:
            created, age_days = rdap["created"]
            say("[i] Domain created: %s (%d days ago)" % (created, age_days), C)
            if age_days < 30:
                say("[-] Domain is only %d days old — very suspicious!" % age_days, R)
                notes.append("Do not make payments on a domain less than a month old.")
                score -= 30
            elif age_days < 90:
                say("[-] Domain is only %d days old — be careful!" % age_days, R)
                notes.append("Most phishing sites are only a few weeks old.")
                score -= 20
            elif age_days < 180:
                say("[i] Domain is less than 6 months old — fairly new.", C)
                score -= 10
            elif age_days < 365:
                say("[i] Domain is less than a year old — fairly new.", C)
                score -= 5
            else:
                say("[+] Domain is %d days old — fine in terms of age." % age_days, G)
        else:
            say("[?] Creation date unknown.", Y)
        if rdap["expires"]:
            say("[i] Domain expires: " + rdap["expires"], C)
        if rdap["ns"]:
            say("[i] Nameservers: " + ", ".join(rdap["ns"][:4]), C)

    section("DNS records")
    apex = apex_domain(domain)
    dns = dns_records(domain)
    apex_dns = dns_records(apex) if apex != domain else dns
    for rtype in ("A", "MX", "TXT", "NS"):
        vals = dns.get(rtype)
        if vals is None:
            say("[?] %s records could not be checked." % rtype, Y)
        elif not vals:
            say("[i] No %s records." % rtype, C)
        else:
            shown = ", ".join(vals[:3])
            if len(vals) > 3:
                shown += " (+%d more)" % (len(vals) - 3)
            say("[i] %s: %s" % (rtype, shown), C)
    if apex_dns.get("MX") == [] and apex_dns.get("TXT") == [] \
            and apex_dns.get("NS") == []:
        say("[-] No mail, text or nameserver records at all — unusual for a real website.", R)
        score -= 5
    elif apex_dns.get("MX") == []:
        say("[i] No mail server — this domain cannot receive email.", C)
    a_ip = None
    if dns.get("A"):
        a_ip = dns["A"][0]

    section("Server and hosting")
    ip, geo = ip_info(domain, a_ip)
    if ip is None:
        say("[-] Domain not found in DNS — the site may not even run.", R)
        score -= 15
    else:
        say("[i] IP address: " + ip, C)
        if geo:
            say("[i] Server location: %s, %s" % (geo.get("city", "?"),
                                                geo.get("country", "?")), C)
            say("[i] Hosting provider: " + (geo.get("isp") or "?"), C)
            if geo.get("org") and geo.get("org") != geo.get("isp"):
                say("[i] Organization: " + geo["org"], C)
        else:
            say("[?] Server location unknown.", Y)

    section("Website history")
    wb = wayback_info(full_url)
    if wb is None:
        say("[?] History could not be checked.", Y)
    elif wb == "none":
        say("[-] No saved copy found in the Wayback Machine — the site may be brand new.", R)
        score -= 10
    else:
        say("[+] Latest saved copy: " + wb, G)

    section("Threat databases")
    threat = threat_check(full_url)
    if threat is None:
        say("[?] OpenPhish database could not be checked.", Y)
    elif threat == "clean":
        say("[+] Not listed in the OpenPhish phishing database.", G)
    else:
        say("[-] Listed as a %s threat in the OpenPhish database!" % threat, R)
        notes.append("This link is listed in a public phishing database.")
        score -= 40
    threat2 = urlhaus_check(full_url)
    if threat2 == "no_key":
        say("[i] URLhaus check skipped — needs a free Auth-Key (see Learn, option 4).", C)
    elif threat2 is None:
        say("[?] URLhaus database could not be checked.", Y)
    elif threat2 == "clean":
        say("[+] Not listed in the URLhaus malware URL database.", G)
    else:
        say("[-] Listed as a %s threat in the URLhaus database!" % threat2, R)
        notes.append("This link is listed in the URLhaus malware database.")
        score -= 40

    section("SSL certificate")
    if not is_https:
        say("[i] No HTTPS, so no SSL certificate to check.", C)
    else:
        cert = ssl_details(domain, a_ip)
        if cert is None:
            say("[?] SSL certificate could not be checked.", Y)
            say("[-] Certificate cannot be verified even though the site uses HTTPS.", R)
            score -= 5
        else:
            if cert["issuer"]:
                say("[i] Issued by: " + cert["issuer"], C)
            if cert["subject"]:
                say("[i] Issued to: " + cert["subject"], C)
            if cert["days_left"] < 0:
                say("[-] SSL certificate has expired!", R)
                score -= 20
            elif cert["days_left"] < 15:
                say("[-] SSL certificate expires in %d days." % cert["days_left"], R)
                score -= 5
            else:
                say("[+] SSL certificate is OK (expires: %s)." % cert["expires"], G)

    section("Page content")
    page = page_scan(full_url)
    if page.get("redirected_other"):
        final_apex = apex_domain(clean_domain(page["final_url"])[0])
        official_apexes = set(KNOWN_BRANDS.values()) | OFFICIAL_EXTRA
        if final_apex in official_apexes:
            say("[i] Redirects to the official site: %s" % page["final_url"], C)
        else:
            say("[-] This link REDIRECTS to a completely different website: %s" % page["final_url"], R)
            notes.append("A link that sends you to another website is a classic phishing trick.")
            score -= 30
    elif len(page.get("chain", [])) > 1:
        say("[i] Redirects within the same website (%d hops)." % (len(page["chain"]) - 1), C)
    if page.get("error"):
        say("[?] Page could not be loaded.", Y)
        say("[-] The page refuses to load or blocks the check.", R)
        score -= 10
    else:
        if page["title"]:
            say("[i] Page title: " + page["title"], C)
        if page["has_login"]:
            say("[!] This page has a login form (password field).", Y)
            if age_days is not None and age_days < 180:
                say("[-] Login form on a very new domain — extra caution!", R)
                score -= 10
        if page["phish_words"]:
            say("[-] Phishing-style words found: " + ", ".join(page["phish_words"]), R)
            score -= 10
        else:
            say("[+] No common phishing phrases found on the page.", G)
        if page.get("wallet_trap"):
            say("[-] This page asks you to connect a wallet or enter a seed phrase — a classic crypto drainer trap!", R)
            notes.append("Never enter a seed phrase on a website — no real wallet asks for it.")
            score -= 20
        say("[i] External links on page: %d" % page["ext_links"], C)
        if page["tech"]:
            say("[i] Technology: " + "; ".join(page["tech"]), C)
        else:
            say("[i] Technology: could not be identified.", C)

    score = max(0, min(100, score))
    section("Result")
    say("Score: %d / 100" % score, B)
    if score >= 80:
        say("Verdict: Looks fairly safe — but still remember where you got this link from.", G)
    elif score >= 50:
        say("Verdict: Suspicious! Before entering money, a password or an OTP here, check it further.", Y)
    else:
        say("Verdict: Looks very dangerous! Do not enter any information here — better not to visit it.", R)
    if notes:
        say()
        say("Remember:", B)
        for n in notes:
            say("  - " + n, Y)

    if interactive:
        try:
            ans = input("\nSave this report to a file? (y/n): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            ans = "n"
        if ans in ("y", "yes"):
            os.makedirs("reports", exist_ok=True)
            today = datetime.now().strftime("%Y-%m-%d")
            fname = os.path.join(
                "reports", "veritron_report_%s_%s.txt" % (
                    re.sub(r"[^A-Za-z0-9._-]", "_", domain), today))
            with open(fname, "w", encoding="utf-8") as f:
                f.write("\n".join(REPORT) + "\n")
            say("Report saved: " + fname, G)
    return score


def do_expand():
    try:
        raw = input("\nEnter the short link (e.g. bit.ly/abc123): ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if not raw:
        say("No link given.", R)
        return
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw
    chain = expand_link(raw)
    say()
    say("Redirect chain:", B)
    for i, step in enumerate(chain):
        say("  %d. %s" % (i + 1, step), C if i < len(chain) - 1 else G)
    if len(chain) == 1:
        say("No redirect found — this link goes directly to its destination.", Y)
    else:
        say()
        say("Final destination: " + chain[-1], G)
        say("Now check this final link with option 1 to see if it is safe.", C)


def do_bulk():
    try:
        path = input("\nEnter the file name with links (one per line): ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    try:
        with open(path, encoding="utf-8") as f:
            links = [ln.strip() for ln in f if ln.strip()]
    except Exception:
        say("Could not open file: " + path, R)
        return
    if not links:
        say("The file has no links.", R)
        return
    say()
    say("Checking %d links..." % len(links), B)
    results = []
    all_lines = []
    for link in links:
        score = check_site(link, interactive=False)
        all_lines.extend(REPORT)
        all_lines.append("-" * 52)
        results.append((link, score))
        say("-" * 52)
    all_lines.append("")
    all_lines.append("Summary:")
    for link, score in results:
        label = "SAFE" if (score or 0) >= 80 else ("SUSPICIOUS" if (score or 0) >= 50 else "DANGEROUS")
        all_lines.append("  [%s] %s — %s" % (score if score is not None else "?", link, label))
    os.makedirs("reports", exist_ok=True)
    fname = os.path.join(
        "reports", "veritron_bulk_report_%s.txt" % datetime.now().strftime("%Y-%m-%d"))
    with open(fname, "w", encoding="utf-8") as f:
        f.write("\n".join(all_lines) + "\n")
    say()
    say("Summary:", B)
    for link, score in results:
        label = "SAFE" if (score or 0) >= 80 else ("SUSPICIOUS" if (score or 0) >= 50 else "DANGEROUS")
        say("  [%s] %s — %s" % (score if score is not None else "?", link, label),
            G if label == "SAFE" else (Y if label == "SUSPICIOUS" else R))
    say("Full report saved: " + fname, G)


def view_reports():
    folder = "reports"
    if not os.path.isdir(folder):
        say("No saved reports yet — check a link first (option 1 or 3).", Y)
        return
    files = sorted(
        [f for f in os.listdir(folder) if f.endswith(".txt")],
        reverse=True)
    if not files:
        say("No saved reports yet — check a link first (option 1 or 3).", Y)
        return
    say()
    say("Saved reports:", B)
    for i, f in enumerate(files, 1):
        say("  %d. %s" % (i, f), C)
    say("  0. Back", C)
    try:
        choice = input("\nEnter a number to view it (0 to go back): ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if choice == "0" or not choice.isdigit():
        return
    idx = int(choice)
    if idx < 1 or idx > len(files):
        say("Invalid number.", R)
        return
    path = os.path.join(folder, files[idx - 1])
    say()
    say("--- " + files[idx - 1] + " ---", B)
    try:
        with open(path, encoding="utf-8") as f:
            print(f.read())
    except Exception:
        say("Could not open that file.", R)


def learn_section():
    say()
    say("--- Learn: how to spot a fake site ---", B)
    say()
    say("1. Domain age: real organizations have sites that are")
    say("   years old. A domain only a few days old means caution.")
    say()
    say("2. Check the spelling closely: paypal.com vs")
    say("   paypal-secure.com or paypa1.com — a small change")
    say("   means it is a copy. The same goes for amazon.com,")
    say("   google.com and netflix.com.")
    say()
    say("3. Greed and fear: 'You won $1000', 'Your account")
    say("   will be closed' — scaring you or tempting you into")
    say("   clicking is the main phishing trick.")
    say()
    say("4. HTTPS alone is not safety: fake sites also use HTTPS")
    say("   nowadays. Do not feel safe just from the lock icon.")
    say()
    say("5. Type it yourself: instead of clicking a link from a")
    say("   message, type the real address in the browser yourself.")
    say()
    say("6. Never share OTPs or passwords: no real organization")
    say("   asks for your OTP over phone or message.")
    say()
    say("7. Never enter a crypto seed phrase on a website:")
    say("   no real wallet ever asks for it — any page that")
    say("   does is trying to drain your wallet.")
    say()
    say("8. Second threat database (URLhaus): since Oct 2026")
    say("   it needs a free Auth-Key — get one at auth.abuse.ch")
    say("   and save it in a file named urlhaus_key.txt next")
    say("   to veritron.py. Without the key, the OpenPhish")
    say("   check still works.")


def main():
    banner()
    while True:
        say()
        say("What do you want to do?", B)
        say("  " + C + "1." + D + " Check a website (full report)")
        say("  " + C + "2." + D + " Expand a short link")
        say("  " + C + "3." + D + " Check many links from a file")
        say("  " + C + "4." + D + " Learn: how to spot a fake site")
        say("  " + C + "5." + D + " View saved reports")
        say("  " + C + "0." + D + " Exit")
        try:
            choice = input("\nEnter a number: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if choice == "1":
            try:
                raw = input("\nEnter a link or domain (e.g. example.com): ")
            except (EOFError, KeyboardInterrupt):
                print()
                continue
            check_site(raw)
            pause()
        elif choice == "2":
            do_expand()
            pause()
        elif choice == "3":
            do_bulk()
            pause()
        elif choice == "4":
            learn_section()
            pause()
        elif choice == "5":
            view_reports()
            pause()
        elif choice == "0":
            print("\n" + C + "Goodbye! Check a suspicious link before clicking it." + D)
            break
        else:
            print(R + "Enter a valid number (0-5)." + D)


if __name__ == "__main__":
    main()
