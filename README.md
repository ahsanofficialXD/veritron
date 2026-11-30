<div align="center">

# Veritron

![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-Termux%20%7C%20Android%20%7C%20Linux-orange)
![Version](https://img.shields.io/badge/version-3.0-brightgreen)

**Detect fake & phishing websites from Termux — before you click.
Worldwide Edition.**

```
 __     __  _____  ____   ___  _____  ____    ___   _   _
 \ \   / / | ____||  _ \ |_ _||_   _||  _ \  / _ \ | \ | |
  \ \ / /  |  _|  | |_) | | |   | |  | |_) || | | ||  \| |
   \ V /   | |___ |  _ <  | |   | |  |  _ < | |_| || |\  |
    \_/    |_____||_| \_\|___|  |_|  |_| \_\ \___/ |_| \_|
              made by 4HS4N
```

Give Veritron any link — it checks domain registration, DNS records,
server location, website history, threat databases, redirects and page
content, then gives a **score out of 100** so you know instantly
whether a link is safe or a trap. Works anywhere in the world:
about 75 famous brands are checked, from PayPal and Amazon to
bKash and GCash.

[Features](#-features) • [Screenshots](#-see-it-in-action) • [Installation](#-installation) • [Usage](#-usage) • [Example](#-example-output) • [How it works](#-how-it-works) • [License](#-license)

</div>

---

## ✨ Features

| Feature | What it does |
|---------|--------------|
| 🔍 **Full website check** | 30+ signals in one report |
| 🌍 **Worldwide brands** | ~75 brands: PayPal, Amazon, Google, Netflix, Binance, Visa, DHL, Steam, Flipkart, GCash, bKash, Nagad… |
| 🔤 **Typosquat detection** | Catches paypa1.com, arnazon.com, goggle — one small change away from a real brand |
| 👛 **Wallet-trap detection** | Warns when a page asks for a seed phrase or wallet connection |
| 🔗 **Short-link expander** | Reveals the real destination of bit.ly & co. |
| 📂 **Bulk check** | Check many links from a file, save a full report |
| 🛡️ **Redirect trap detection** | Catches links that send you to a different website |
| 🎓 **Learn mode** | Teaches you how to spot a fake site yourself |
| 💾 **Save & view reports** | Reports saved by website name + date, viewable inside the tool |
| 📱 **Termux ready** | Pure Python, no extra packages needed |

---

## 📸 See it in action

Running live in Pydroid 3 on Android — the real tool, the real results.

<p align="center">
  <img src="screenshots/01-menu.jpg" width="540" alt="Veritron main menu in Pydroid 3">
</p>

<p align="center"><i>The main menu — check a link, expand a short link, bulk check, learn, or view saved reports.</i></p>

<p align="center">
  <img src="screenshots/02-phishing-check.jpg" width="540" alt="Veritron catching a phishing link">
</p>

<p align="center"><i>A real phishing link caught red-handed — <b>40/100, DANGEROUS</b>. The tool spotted the short random subdomain, the random code in the link, no website history, and the redirect to a casino site.</i></p>

<p align="center">
  <img src="screenshots/03-saved-reports.jpg" width="540" alt="Veritron saved reports viewer">
</p>

<p align="center"><i>Saved reports, listed by website name + date — open any of them again from inside the tool.</i></p>

---

## 📦 Installation

```bash
pkg install python
git clone https://github.com/<your-username>/veritron.git
cd veritron
python veritron.py
```

> No `pip install` needed — Veritron uses only the Python standard library.
> Internet is required for the online checks.

## 🚀 Usage

```
What do you want to do?
  1. Check a website (full report)
  2. Expand a short link
  3. Check many links from a file
  4. Learn: how to spot a fake site
  5. View saved reports
  0. Exit
```

**Check one link:**

```
Enter a link or domain (e.g. example.com): paypal-secure-login.xyz
```

**Check many links at once** — put one link per line in a file:

```text
google.com
bkash-offer-free.xyz
bit.ly/3abc123
```

then choose option `3` and enter the file name. The full report is
saved to `reports/veritron_bulk_report_<date>.txt`.

**View a saved report** — choose option `5`, pick a report by
website name + date, and read it right inside the tool.

## 📊 Example output

```text
Checking: bkash-offer-free.xyz

--- Basic checks ---
[-] Domain ending (.xyz) is often seen on fake sites.
[-] Contains 'bkash', but it is NOT the official domain (bkash.com)!

--- Domain registration (WHOIS) ---
[i] Domain created: 2026-03-14 (261 days ago)
[-] Domain is less than a year old — fairly new.

--- Website history ---
[-] No saved copy found in the Wayback Machine.

--- Page content ---
[-] This link REDIRECTS to a completely different website:
    https://h5.cashpulse7.com?AgentID=53142

----------------------------------------------------
Score: 35 / 100
Verdict: Looks very dangerous! Do not enter any
         information here — better not to visit it.
```

### Score guide

| Score | Verdict | Meaning |
|-------|---------|---------|
| **80 – 100** | 🟢 Safe | Looks fairly safe |
| **50 – 79** | 🟡 Suspicious | Check further before entering info |
| **0 – 49** | 🔴 Dangerous | Do not enter any information |

## 🔬 How it works

Veritron checks a link against all of these signals:

- **Basic checks** — HTTPS, IP instead of a domain, punycode,
  risky domain endings (`.tk`, `.xyz`…), too many hyphens or
  subdomains, brand-name copies, misspellings of famous brands
  (typosquat), random subdomains (`p4.`),
  random-looking codes in links (`/s/15l3sVMZTRcRv4TgB`)
- **WHOIS** — registrar, creation date & age, expiry date,
  nameservers (checked on the main domain, so subdomains work too).
  Domains under 90 days old lose more points.
- **DNS records** — A, MX, TXT, NS
- **Server & hosting** — IP address, server country/city,
  hosting provider
- **Website history** — latest Wayback Machine snapshot
- **Threat databases** — OpenPhish phishing list (free, no API key;
  cached for 6 hours) and URLhaus (optional — needs a free
  Auth-Key from https://auth.abuse.ch saved in `urlhaus_key.txt`)
- **SSL certificate** — issuer, subject, expiry date
- **Redirect check** — follows the link and warns if it lands on
  a completely different website (a redirect to the brand's own
  official site is fine)
- **Page content** — login forms, phishing-style words,
  crypto wallet / seed-phrase traps, external links,
  detected technology

## 🗂️ Project structure

```text
veritron/
├── veritron.py          # the tool — just run it
├── README.md            # this file
├── LICENSE              # MIT License
├── .gitignore
├── screenshots/         # screenshots used in this README
│   ├── 01-menu.jpg
│   ├── 02-phishing-check.jpg
│   └── 03-saved-reports.jpg
└── reports/             # saved reports (created on first save)
```

## 🤝 Contributing

Found a bug or have an idea? Open an issue or a pull request —
contributions are welcome.

1. Fork the repo
2. Create your branch (`git checkout -b feature/amazing`)
3. Commit your changes (`git commit -m "Add amazing feature"`)
4. Push and open a Pull Request

## ⚠️ Disclaimer

No tool can give 100% certainty — the score is only a guide.
If in doubt, do not click the link; type the real address in the
browser yourself, and never share OTPs or passwords.

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

**Made with ❤️ by 4HS4N**

If Veritron saved you from a scam link, give it a ⭐!

</div>
