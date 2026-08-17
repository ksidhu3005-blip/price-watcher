# Price Watcher

Watches a public webpage for changes and logs them to a database - built to prove out a genuinely important pattern: idempotent, scheduled data collection.

## Why This Exists

Scraping-plus-scheduling-plus-idempotency is a very commonly requested freelance and junior-automation task. This project demonstrates the core discipline: running the same check twice with no real-world change should never create duplicate data.

## What It Does

Every day at 9:00 AM:
1. Fetches the target page
2. Extracts a value using a configurable CSS selector
3. Compares it against the most recent stored snapshot
4. Only inserts a new row if the value actually changed
5. Sends an email alert on genuine changes (skips the very first snapshot, to avoid a noisy day-one alert)
6. Logs every outcome - change, no change, or a broken selector - without ever crashing the run

## The Idempotency Guarantee (Verified)

This is the property most worth proving, not just claiming. Tested directly:

Run 1 (real check): value changed -> 1 new row inserted
Run 2 (moments later, no real-world change): 0 new rows inserted

Confirmed via direct row count before and after a second run with no underlying change.

## Graceful Failure Handling (Verified)

Websites change their HTML over time, which will eventually break a CSS selector that used to work. Tested by intentionally pointing the selector at a non-existent element:

Result: a WARNING was logged for that specific page, and the script completed normally with no crash - exactly the intended behavior for watching multiple pages where one broken selector shouldn't take down the whole run.

## Tech Stack

- Python
- requests (fetching)
- BeautifulSoup4 (HTML parsing)
- PostgreSQL + SQLAlchemy (storage)
- smtplib + email.mime (change alerts, UTF-8 safe)
- Windows Task Scheduler (daily trigger)

## Database Design

Two tables, deliberately separated:

watched_pages   - configuration: what am I watching, and with what selector
page_snapshots  - history: what have I actually observed over time

This split means adding or changing what's being watched never touches historical data.

## Run It Locally

python -m venv venv
venv\Scripts\activate
pip install requests beautifulsoup4 sqlalchemy psycopg2-binary python-dotenv

Create a .env file:

DATABASE_URL=postgresql://user:password@localhost/watcher
EMAIL_ADDRESS=your_gmail@gmail.com
EMAIL_APP_PASSWORD=your_16_char_app_password
RECIPIENT_EMAIL=your_gmail@gmail.com

Create the tables:

python -c "from database import engine, Base; from models import WatchedPage, PageSnapshot; Base.metadata.create_all(bind=engine)"

Add a page to watch:

python -c "
from database import SessionLocal
from models import WatchedPage
db = SessionLocal()
db.add(WatchedPage(url='https://example.com', css_selector='p.price', label='Example price'))
db.commit()
"

Run it:

python watcher.py

## Scheduling

Runs daily via Windows Task Scheduler at 9:00 AM, executing the venv's python.exe against watcher.py.

## Ethics Note

Before watching any page, check its robots.txt and terms of service. This project was built and tested against books.toscrape.com, a site explicitly created for scraping practice, to avoid any ethical or legal gray area during development.

## What's Next

- Support watching multiple pages with different selectors simultaneously (the schema already supports this - just needs more rows in watched_pages)
- A small dashboard to visualize price history over time

## Author

Sandeep Kaur
[GitHub](https://github.com/ksidhu3005-blip)
