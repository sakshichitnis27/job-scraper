# Oracle Cloud Deployment

This deploys the scraper as a normal Python command. It does not expose a web server, open ports, use Docker, or require a paid database.

## 1. Check Server OS and CPU

```bash
cat /etc/os-release
uname -m
python3 --version || true
systemctl --version
```

Common CPU values:

- `aarch64` means ARM64.
- `x86_64` means AMD/Intel 64-bit.

## 2. Install System Packages

Oracle Linux:

```bash
sudo dnf install -y git python3 python3-pip
```

Ubuntu:

```bash
sudo apt update
sudo apt install -y git python3 python3-venv python3-pip
```

## 3. Clone the Repository

Replace the Git URL and destination path with your own values.

```bash
mkdir -p "$HOME/apps"
cd "$HOME/apps"
git clone REPLACE_WITH_YOUR_GIT_REPOSITORY_URL job_scraper-main
cd job_scraper-main
```

## 4. Create the Python Virtual Environment

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

Optional Playwright/Chromium support is not required for the basic deployment. Most sources use plain HTTP.

## 5. Create `.env`

```bash
cp .env.example .env
chmod 600 .env
nano .env
```

Set these private values:

```bash
JOB_SCRAPER_TELEGRAM_ENABLED=true
TELEGRAM_BOT_TOKEN=REPLACE_WITH_YOUR_BOT_TOKEN
TELEGRAM_CHAT_ID=REPLACE_WITH_YOUR_CHAT_ID
JOB_SCRAPER_TELEGRAM_SEND_EMPTY=false
JOB_SCRAPER_NOTIFY_MATCHED_ONLY=true
```

Do not commit `.env`. It is ignored by Git.

## 6. Test Telegram Configuration

This only validates that credentials are present. It does not send real jobs.

```bash
set -a
source .env
set +a
.venv/bin/python -c 'from src.config import Settings; s=Settings.from_env(); s.validate(); print("configuration_ok")'
```

To test an actual Telegram send without running all scrapers:

```bash
set -a
source .env
set +a
.venv/bin/python - <<'PY'
from src.models import JobRecord
from src.notifications import build_telegram_message, send_telegram_message
import os

jobs = [JobRecord(company="test", job_id="telegram-test", title="Test Job", location="Remote", posted_at="2026-06-26", apply_url="https://example.com/job")]
message = build_telegram_message(jobs, max_age_days=1, matched_only=True, max_age_hours=26)
result = send_telegram_message(
    enabled=True,
    bot_token=os.environ["TELEGRAM_BOT_TOKEN"],
    chat_id=os.environ["TELEGRAM_CHAT_ID"],
    message=message,
    send_empty=False,
    jobs=jobs,
    timeout_seconds=30,
)
print(result)
raise SystemExit(0 if result.sent else 1)
PY
```

## 7. Run the Scraper Manually

```bash
./run.sh
```

Useful output files:

```bash
cat artifacts/run_reports/latest.md
ls -la data/matched
ls -la data/state
```

The persistent duplicate-notification state is stored at:

```text
data/state/notified_jobs.json
```

Do not delete this file unless you intentionally want previously sent jobs to be eligible for notification again.

## 8. Install the systemd Service and Timer

Get the absolute project path:

```bash
pwd
```

Copy the templates:

```bash
sudo cp deploy/systemd/job-scraper.service /etc/systemd/system/job-scraper.service
sudo cp deploy/systemd/job-scraper.timer /etc/systemd/system/job-scraper.timer
```

Edit the service and replace both `/REPLACE_WITH_ABSOLUTE_PROJECT_PATH` values with the absolute path from `pwd`:

```bash
sudo nano /etc/systemd/system/job-scraper.service
```

Recommended: uncomment `User=REPLACE_WITH_LINUX_USER` and replace it with the Linux user that owns the cloned repository. Do not use a placeholder value.

Reload systemd:

```bash
sudo systemctl daemon-reload
```

Run once through systemd:

```bash
sudo systemctl start job-scraper.service
sudo systemctl status job-scraper.service --no-pager
```

Enable the daily 8:00 AM Asia/Kolkata timer:

```bash
sudo systemctl enable --now job-scraper.timer
```

## 9. Check Scheduled Execution

```bash
systemctl list-timers job-scraper.timer --all
systemctl cat job-scraper.timer
```

The timer uses:

```text
OnCalendar=*-*-* 08:00:00 Asia/Kolkata
Persistent=true
```

`Persistent=true` means if the server was off at 8:00 AM, systemd runs the missed job after the server comes back.

## 10. Read Logs

Latest service run:

```bash
journalctl -u job-scraper.service -n 100 --no-pager
```

Follow logs during a manual run:

```bash
journalctl -u job-scraper.service -f
```

Inspect scraper report:

```bash
cat artifacts/run_reports/latest.md
```

## 11. Update Later

```bash
cd "$HOME/apps/job_scraper-main"
git pull
.venv/bin/python -m pip install -r requirements.txt
sudo systemctl daemon-reload
sudo systemctl restart job-scraper.service
```

The `.env` file and `data/state/notified_jobs.json` are local runtime files and should remain on the server between updates.
