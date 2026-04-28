#!/usr/bin/env python3
"""
NOA Dance Academy class availability monitor.
Checks for open reservation slots and sends notifications.

Usage:
    python3 monitor.py              # Monitor and notify only
    python3 monitor.py --auto-book  # Monitor and auto-book on first available slot
"""

import argparse
import asyncio
import smtplib
import subprocess
from datetime import datetime
from email.mime.text import MIMEText

import requests
from playwright.async_api import async_playwright, Page, TimeoutError as PlaywrightTimeout

import config


# ── Notification ─────────────────────────────────────────────────────────────

def notify(title: str, message: str) -> None:
    """Send notifications via all configured channels."""
    print(f"[{_now()}] NOTIFY: {title} — {message}")

    if config.NOTIFY_MACOS:
        _notify_macos(title, message)

    if config.NOTIFY_LINE and config.LINE_TOKEN:
        _notify_line(title, message)

    if config.NOTIFY_EMAIL and config.SMTP_USER:
        _notify_email(title, message)


def _notify_macos(title: str, message: str) -> None:
    script = f'display notification "{message}" with title "{title}" sound name "Glass"'
    subprocess.run(["osascript", "-e", script], check=False)


def _notify_line(title: str, message: str) -> None:
    try:
        requests.post(
            "https://notify-api.line.me/api/notify",
            headers={"Authorization": f"Bearer {config.LINE_TOKEN}"},
            data={"message": f"\n{title}\n{message}"},
            timeout=10,
        )
    except Exception as e:
        print(f"  LINE notify failed: {e}")


def _notify_email(title: str, message: str) -> None:
    try:
        msg = MIMEText(message)
        msg["Subject"] = title
        msg["From"] = config.SMTP_USER
        msg["To"] = config.NOTIFY_TO_EMAIL
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as s:
            s.starttls()
            s.login(config.SMTP_USER, config.SMTP_PASS)
            s.send_message(msg)
    except Exception as e:
        print(f"  Email notify failed: {e}")


# ── Browser helpers ───────────────────────────────────────────────────────────

async def login(page: Page) -> bool:
    """Log in to noaonline.jp. Returns True on success."""
    print(f"[{_now()}] Logging in...")
    await page.goto(config.LOGIN_URL, wait_until="networkidle")

    try:
        await page.fill('input[type="email"], input[name="email"]', config.NOA_EMAIL)
        await page.fill('input[type="password"], input[name="password"]', config.NOA_PASSWORD)
        await page.click('input[type="submit"], button[type="submit"]')
        # Wait for redirect away from login page
        await page.wait_for_url(lambda u: "login" not in u, timeout=15_000)
        print(f"[{_now()}] Login successful.")
        return True
    except PlaywrightTimeout:
        print(f"[{_now()}] Login failed (timeout or wrong credentials).")
        return False


async def get_available_slots(page: Page) -> list[dict]:
    """
    Navigate to the reservation page and return all available lesson slots.
    A slot is available when RESERVE_FLG == '1' and KYUKOU_FLG == '0'.
    """
    await page.goto(config.CLASS_URL, wait_until="networkidle")

    # Wait for Vue to render the lesson tiles
    try:
        await page.wait_for_selector(".radio-tile", timeout=20_000)
    except PlaywrightTimeout:
        print(f"[{_now()}] Lesson tiles did not load (session expired?)")
        return []

    # Pull data directly from the Vue instance via the DOM
    items = await page.evaluate("""() => {
        const vue = document.querySelector('#lesson_reserve').__vue__;
        return vue ? vue.items : [];
    }""")

    available = [
        item for item in items
        if item.get("RESERVE_FLG") == "1"
        and item.get("KYUKOU_FLG") == "0"
    ]
    return available


async def book_slot(page: Page, slot: dict) -> bool:
    """Select a slot and submit the reservation. Returns True on success."""
    seq = str(slot["SEQ"])
    date_label = f"{slot.get('HIDUKE_MD', '?')}({slot.get('YOUBI', '?')})"
    print(f"[{_now()}] Booking slot: {date_label} (SEQ={seq})")

    try:
        # Step 1: select the date radio — triggers Vue onChange() which enables the confirm button
        await page.click(f'input.radio-button[value="{seq}"]')

        # Step 2: wait for confirm button to become enabled, then click
        confirm_btn = page.locator('input.primary-btn[value="確認する"]')
        await page.wait_for_function(
            "!document.querySelector('input.primary-btn[value=\"確認する\"]').disabled",
            timeout=8_000,
        )
        await confirm_btn.click()

        # Step 3: wait for the confirmation modal to appear
        await page.wait_for_selector("div.js-modal.modal-confirm", state="visible", timeout=8_000)

        # Step 4: submit the reservation
        await page.click('input.secondary-btn[value="予約する"]')

        # Step 5: wait for success redirect
        await page.wait_for_url(lambda u: "complete" in u, timeout=20_000)

        print(f"[{_now()}] Booking confirmed: {date_label}")
        return True

    except PlaywrightTimeout as e:
        print(f"[{_now()}] Booking timed out at step: {e}")
        return False
    except Exception as e:
        print(f"[{_now()}] Booking failed: {e}")
        return False


# ── Main loop ─────────────────────────────────────────────────────────────────

async def run(auto_book: bool) -> None:
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        )
        page = await context.new_page()

        logged_in = await login(page)
        if not logged_in:
            print("Exiting: could not log in.")
            await browser.close()
            return

        booked = False
        check_count = 0

        while True:
            check_count += 1
            print(f"[{_now()}] Check #{check_count} — looking for available slots...")

            slots = await get_available_slots(page)

            if slots:
                dates = [f"{s.get('HIDUKE_MD', '?')}({s.get('YOUBI', '?')})" for s in slots]
                msg = "Available: " + ", ".join(dates)
                notify("NOA Dance — 空き発見!", msg)

                if auto_book and not booked:
                    booked = await book_slot(page, slots[0])
                    if booked:
                        notify("NOA Dance — 予約完了!", f"Booked: {dates[0]}")
                        break
            else:
                print(f"[{_now()}] No available slots.")

            # Re-login if session likely expired (every 50 checks ≈ 4 hrs at 5 min)
            if check_count % 50 == 0:
                logged_in = await login(page)
                if not logged_in:
                    notify("NOA Monitor Error", "Session expired — please restart")
                    break

            await asyncio.sleep(config.CHECK_INTERVAL)

        await browser.close()


def _now() -> str:
    return datetime.now().strftime("%H:%M:%S")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="NOA Dance class availability monitor")
    parser.add_argument("--auto-book", action="store_true", help="Auto-book first available slot")
    args = parser.parse_args()

    print(f"NOA Dance Monitor starting — checking every {config.CHECK_INTERVAL}s")
    print(f"Target: {config.CLASS_URL}")
    print(f"Auto-book: {args.auto_book}")
    print("Press Ctrl+C to stop.\n")

    try:
        asyncio.run(run(args.auto_book))
    except KeyboardInterrupt:
        print("\nMonitor stopped.")
