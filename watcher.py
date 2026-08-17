import time
import logging
import requests
from bs4 import BeautifulSoup
from database import SessionLocal
from models import WatchedPage, PageSnapshot
import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

EMAIL = os.getenv("EMAIL_ADDRESS")
APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD")
RECIPIENT = os.getenv("RECIPIENT_EMAIL")

def fetch_page(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; PriceWatcher/1.0)"}
    resp = requests.get(url, headers=headers, timeout=10)
    resp.raise_for_status()
    resp.encoding = "utf-8"
    return resp.text

def extract_value(html: str, css_selector: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    element = soup.select_one(css_selector)
    return element.get_text(strip=True) if element else None

def maybe_insert_snapshot(db, watched_page, new_value) -> bool:
    last = (
        db.query(PageSnapshot)
        .filter_by(watched_page_id=watched_page.id)
        .order_by(PageSnapshot.checked_at.desc())
        .first()
    )

    if last and last.value == new_value:
        logging.info(f"No change for {watched_page.label}")
        return False

    db.add(PageSnapshot(watched_page_id=watched_page.id, value=new_value))
    db.commit()
    logging.info(f"Change detected for {watched_page.label}: {new_value}")

    if last is not None:
        send_alert_email(watched_page.label, new_value)

    return True
def send_alert_email(label: str, new_value: str):
    subject = f"Price Watcher Alert: {label}"
    body = f"A change was detected for '{label}':\n\nNew value: {new_value}"

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = EMAIL
    msg["To"] = RECIPIENT

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL, APP_PASSWORD)
            server.sendmail(EMAIL, RECIPIENT, msg.as_string())
        logging.info(f"Alert email sent for {label}")
    except Exception as e:
        logging.error(f"Alert email failed for {label}: {e}")

def run_watcher():
    db = SessionLocal()
    try:
        pages = db.query(WatchedPage).all()
        for page in pages:
            try:
                html = fetch_page(page.url)
                value = extract_value(html, page.css_selector)

                if value is None:
                    logging.warning(
                        f"Selector returned no match for {page.label} "
                        f"({page.css_selector})"
                    )
                    continue

                maybe_insert_snapshot(db, page, value)

            except requests.RequestException as e:
                logging.error(f"Fetch failed for {page.label}: {e}")

            time.sleep(2)  # be a respectful, non-hammering scraper
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(
        filename="watcher.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s: %(message)s",
    )
    run_watcher()