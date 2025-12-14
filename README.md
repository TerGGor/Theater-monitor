# Theater Website Change Monitor

This project is a small **website change detection and alert system**.

It was originally inspired by a real freelance request:
> “We manually visit ~480 theater websites to see if new shows were posted.  
> We want to automate this: just detect that *something meaningful* on the site has changed and send an alert.”

This project does exactly that (MVP-style) for a list of theater websites.

---

## What the script does

1. Loads a list of theater URLs from `theaters.json`
2. Fetches each website HTML with `requests`
3. Cleans the HTML with **BeautifulSoup**:
   - removes scripts, styles, iframes, header, footer, nav
   - removes elements related to ads / cookies / popups / banners etc.
4. Extracts the **meaningful text content**
5. Computes a hash of this cleaned content
6. Compares the hash with the previous run (stored in `site_state.json`)
7. Logs results to `changes_log.csv`
8. Sends an **email notification** (via Gmail API) if any sites have changed.

---

## Tech stack

- Python 3
- `requests` for HTTP
- `beautifulsoup4` for HTML parsing and cleaning
- `hashlib` for content hashing
- `csv` + `json` for logging and state
- `google-api-python-client` + `google-auth-oauthlib` for Gmail API

---

## Project structure

```text
TheaterMonitor/
├── main.py                # entry point of the app
├── site_checker.py        # site loading, cleaning, hashing, logging
├── mailer.py              # sending email notifications via Gmail API
├── theaters.json          # list of theater websites to monitor
├── changes_log.csv        # log of checks (timestamp, url, status, hash)
├── site_state.json        # last known hash per URL
├── requirements.txt
├── .gitignore
└── venv/                  # local virtual environment (ignored in git)

How to run

1. Clone the repo

git clone https://github.com/YOUR_GITHUB_USERNAME/theater-monitor.git
cd theater-monitor

2. Create virtual environment (optional, but recommended)

python3 -m venv venv
source venv/bin/activate   # macOS / Linux

# On Windows:
# venv\Scripts\activate

3. Install dependencies

pip install -r requirements.txt

4. Configure theaters.json

File format is flexible. It supports:

Simple list:

[
  "https://www.broadway.com/",
  "https://www.playbill.com/",
  "https://www.lct.org/"
]

or:

Object with key theaters:

{
  "theaters": [
    "https://www.broadway.com/",
    { "url": "https://www.playbill.com/" }
  ]
}

Add your own URLs as needed (up to 480+).

Gmail API setup (for email alerts)

To enable email notifications:
	1.	Go to Google Cloud Console → create a project
	2.	Enable Gmail API
	3.	Create OAuth client ID (Desktop app)
	4.	Download client_secret.json and put it into the project root:

TheaterMonitor/
  client_secret.json
  main.py
  ...

 	5.	On first run, the script will open a browser window:
	•	log in with the Gmail account you want to send emails from
	•	grant permission to send emails
	•	token.json will be created and reused for future runs.

⚠️ client_secret.json and token.json are in .gitignore
They must not be committed to GitHub.  

Running the monitor

# from project root, with venv activated
python main.py

Example console output:

=== Theater monitor started ===

Checking: https://www.broadway.com/
  ✅ No change

Checking: https://www.playbill.com/
  ⚠ Site changed since last check!

Checking: https://www.lct.org/
  ✅ No change

=== Summary ===
Checked sites: 3
Changed sites: 1

Changes detected:
  - https://www.playbill.com/
✅ Email notification sent!

If there are no changes:

No changes detected. No email sent.

How “smart diff” works

Instead of hashing raw HTML (which changes very often because of ads, tracking scripts, etc.),
the script:
	1.	Parses HTML with BeautifulSoup
	2.	Drops noisy tags:
	•	<script>, <style>, <iframe>, <header>, <footer>, <nav>, etc.
	3.	Drops elements with “noisy” classes/ids, e.g.:
	•	cookie, banner, popup, modal, ads, ad, promo, newsletter
	4.	Extracts the remaining visible text
	5.	Normalizes whitespace
	6.	Computes a SHA-256 hash of this cleaned text

As a result, the system is much more stable and focuses on meaningful content changes
(e.g. new shows, changed descriptions), not on dynamic ads or cookie banners.
