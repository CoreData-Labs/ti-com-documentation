"""Store every TI.com PDF in PDFs/ and all scraper metadata in one SQLite database.

export MYTI_USERNAME="example@example.com"
export MYTI_PASSWORD="password"

PDFs/ is the only data shared between systems (commit it to Git).
The SQLite database is a local cache on each system: never commit or copy it.
It holds only metadata and file references (file name, path inside PDFs/ and
source URL), never PDF bytes or file sizes. Deleting it is safe; the next run
rebuilds it from PDFs/ and TI.com.

If myTI asks for an email verification code, the program pauses, asks for the
six-digit code in this terminal and continues in the same browser session.

Choose what to run:
  python3 main.py                     run both scrapers, one after the other
  python3 main.py technical-documents run only the techdoc scraper and downloader
  python3 main.py product-category    run only the product category scraper and downloader

Each run works in this order:
1. Reference every file in PDFs/ in the database.
2. Search the TI.com techdoc catalog and download only files PDFs/ does not have.
3. Collect PDFs from every TI product category. When both scrapers run, this
   starts only if step 2 had no failures.
Existing files in PDFs/ are never overwritten, changed or deleted.
To fetch a newer copy under the same name, remove the old file yourself.
Skipped links are saved in the database with a reason, and logged.

Pull before a run, and commit and push PDFs/ (including deletions) after it.
"""  # End of the description.

import argparse  # Command line arguments.
import getpass  # Reads the verification code without echoing it.
import html  # Decodes HTML entities.
import json  # Writes the browser preferences file.
import logging  # Console logging.
import mimetypes  # Guesses file types from names.
import os  # Environment variables and process control.
import re  # Pattern matching.
import signal  # Operating system stop signals.
import socket  # Network reachability test.
import sqlite3  # SQLite database.
import sys  # Console stream, arguments and exit code.
import tempfile  # Temporary download folders.
import threading  # Runs the stall watchdog beside the scraper.
import time  # Timestamps and pauses.
from concurrent.futures import (
    ThreadPoolExecutor,
)  # Parallel file checking during import.
from contextlib import contextmanager  # Builds the transaction helper.
from enum import IntEnum  # Named status numbers.
from pathlib import Path  # File system paths.
from urllib.parse import (
    parse_qsl,
    unquote,
    urlencode,
    urljoin,
    urlsplit,
    urlunsplit,
)  # Web address handling.

from playwright.sync_api import (
    Error as PlaywrightError,
)  # General browser automation error.
from playwright.sync_api import (
    TimeoutError as PlaywrightTimeoutError,
)  # Browser automation timeout error.
from playwright.sync_api import sync_playwright  # Starts Playwright.

SCRIPT_DIRECTORY = Path(__file__).resolve().parent  # Folder containing this script.
DATABASE_PATH = (
    SCRIPT_DIRECTORY / "ti_techdoc_catalog.sqlite3"
)  # The single database file.
LOCAL_PDF_DIRECTORY = SCRIPT_DIRECTORY / "PDFs"  # Folder of PDF files on disk.
PROFILE_DIRECTORY = (
    SCRIPT_DIRECTORY / "chromium_profile"
)  # Saved browser cookies and login session.

TI_HOME_URL = "https://www.ti.com/"  # TI home page.
START_PAGE_URL = (
    "https://www.ti.com/technical-documents/techdoc"  # Document search form.
)
RESULTS_URL_TEMPLATE = (  # Builds the results page address.
    START_PAGE_URL  # Common beginning of the address.
    + "/results?viewType=mostuseful&rootFamilyId={0}&familyId={2}&docCategoryId={1}&litCount=all"  # Query parameters that request every result.
)  # End of the address template.
STORED_URL_PREFIX = (
    "https://www.ti.com"  # Prefix removed from stored addresses to save space.
)
PRODUCT_INDEX_URL = (
    "https://www.ti.com/en-us/product-category"  # Product category index.
)
LOGIN_HOST = "login.ti.com"  # Host of the login portal.
LOGIN_LINK_SELECTOR = 'a.ti-login-link, a[href*="secure-link-forward"], a[href*="login.ti.com"]'  # Elements that lead to the login page.
GROUP_SELECTOR = "#productsList"  # Product group dropdown.
TYPE_SELECTOR = "#docCategoryIdList"  # Document type dropdown.
FAMILY_SELECTOR = '#familyIdList, select[name="familyId"], #familyId'  # Possible sub-family dropdowns.
OTP_FIELD_SELECTOR = '#passcode, input[name="otp"]'  # The verification code field.
OTP_FORM_SELECTOR = "#form"  # The email authentication form.
OTP_VERIFY_SELECTOR = "#verifybutton"  # The custom Continue button (Shadow DOM).
OTP_RESEND_SELECTOR = "#resendbutton"  # The custom Resend code button (Shadow DOM).
OTP_RESEND_TEXT_SELECTOR = "#resendDesc"  # Expiry and remaining-attempt text.
OTP_ERROR_SELECTOR = '.error, .u-error, .error-message, .u-text-error, .ti-error, [role="alert"]'  # Possible error messages.
PDF_URL_PATH_PREFIXES = tuple(  # Path beginnings that may point to a PDF.
    f"/lit/{part}/"
    for part in "pdf gpn ds ug an sl sp sw wp ss ml sy".split()  # One prefix for each literature category.
)  # End of the prefixes.

MYTI_USERNAME = os.environ.get(
    "MYTI_USERNAME", ""
)  # Account email, read from the environment.
MYTI_PASSWORD = os.environ.get(
    "MYTI_PASSWORD", ""
)  # Account password, read from the environment.

RUN_HEADLESS = False  # A visible browser is needed to enter a 2FA code.
MAXIMUM_TIMEOUT_SECONDS = 180  # Longest single wait.
PAGE_TIMEOUT_MILLISECONDS = (
    MAXIMUM_TIMEOUT_SECONDS * 1000
)  # The same limit in milliseconds.
OPTIONAL_DROPDOWN_TIMEOUT_MILLISECONDS = (
    20_000  # Short wait for a dropdown that may not exist.
)
FIRST_RESULT_TIMEOUT_MILLISECONDS = 30_000  # Wait for the first result link.
DOWNLOAD_START_TIMEOUT_SECONDS = 90  # Wait for a download to begin.
TWO_FA_TIMEOUT_SECONDS = 300  # Time allowed for the redirect after the 2FA code.
OTP_LENGTH = 6  # Digits in a verification code.
OTP_DEFAULT_ATTEMPTS = 5  # Attempts assumed when the page does not state them.
OTP_RESULT_TIMEOUT_SECONDS = 30  # Wait for the website to answer a submitted code.
LIKELY_RESULT_CAP = 1000  # TI cuts result lists at about this size.
REFRESH_AFTER_DAYS = 28  # Age at which searches are repeated.
EMPTY_REFRESH_AFTER_DAYS = 1  # Empty results are rechecked sooner.
MAXIMUM_ATTEMPTS = 3  # Tries per operation.
MAXIMUM_CONSECUTIVE_FAILURES = 15  # Stop when this many failures happen in a row.
MAXIMUM_NETWORK_WAITS = 12  # Network checks before giving up.
MAXIMUM_ERROR_LENGTH = 200  # Longest stored error message.
IMPORT_WORKERS = (
    os.cpu_count() * 2
)  # Two import threads per logical CPU, since they wait on disk reads; scraping uses one.
IMPORT_BATCH_SIZE = IMPORT_WORKERS * 4  # Files per commit, scaled with the CPU count.
PROGRESS_INTERVAL = 500  # Log progress this often, so the stall watchdog sees activity.
PAUSE_BETWEEN_DOCUMENTS_SECONDS = 1  # Delay between requests to the website.
STALL_LIMIT_SECONDS = 600  # Silence that means the program is frozen.
MAXIMUM_PROCESS_RESTARTS = 5  # Limit on automatic restarts.
RESTART_COUNT_VARIABLE = (
    "TI_SCRAPER_RESTART_COUNT"  # Environment variable that counts restarts.
)

LOCAL_INDEX: dict[str, Path] = {}  # Name key to a file that exists in PDFs/.
DATABASE_INDEX: dict[str, int] = {}  # Name key to the database row referencing the PDF.
ACTIVITY_HANDLER = None  # Console handler, shared so the watchdog can be paused.
LITERATURE_REVISION = re.compile(
    r"(s[a-z]{2}[a-z0-9]{3}\d|am[a-z]{2}\d{3})([a-z]{1,2})?(?:_\d+)?"
)  # Splits a TI literature number from its revision.
OBSOLETE_DOCUMENT_COLUMNS = {
    "pdf_data",
    "file_size_bytes",
    "sha256_checksum",
}  # Columns removed from the documents table.

logger = logging.getLogger("ti_catalog_scraper")  # Application logger.


class DownloadStatus(IntEnum):  # State of one document link.
    DISCOVERED = 0  # Found but not processed.
    DOWNLOADED = 1  # PDF saved in PDFs/ and referenced in the database.
    SKIPPED_NON_PDF = 2  # The link is not a PDF.
    SKIPPED_DUPLICATE = 3  # Another link already saved this PDF.
    FAILED = 4  # Failed and must be retried.
    SKIPPED_UNAVAILABLE = 5  # Restricted or removed.


class CombinationStatus(IntEnum):  # State of one product group and document type.
    IN_PROGRESS = 1  # Links recorded but not all processed.
    COMPLETED = 2  # Everything processed.
    EMPTY = 3  # The search returned nothing.
    FAILED = 4  # Something must be retried.


SKIP_REASONS = {  # Default reason for each skip state.
    DownloadStatus.SKIPPED_NON_PDF: "not a PDF",  # The link leads to something else.
    DownloadStatus.SKIPPED_DUPLICATE: "duplicate of a stored PDF",  # The PDF is already saved.
    DownloadStatus.SKIPPED_UNAVAILABLE: "restricted or removed",  # The PDF cannot be had.
}  # End of the reasons.


class StopScraping(Exception):  # Error that ends the whole run.
    """The run cannot usefully continue."""  # Describes the error.


class LocalFileExists(
    Exception
):  # A request turned out to match a file already on this system.
    def __init__(self, final_url, path):  # Keep the details for the caller.
        super().__init__(f"{path.name} already exists locally")  # Readable message.
        self.final_url, self.path = (
            final_url,
            path,
        )  # Resolved address and existing file.


class SkipDocument(Exception):  # Error that skips one document.
    """A link that must be skipped, not retried."""  # Describes the error.


def documents_table_sql(
    name="documents",
):  # One definition for the table and its migration copy.
    return f"""CREATE TABLE IF NOT EXISTS {name} (  -- One row per document link.
        document_id INTEGER PRIMARY KEY, extracted_url TEXT NOT NULL UNIQUE,  -- Row number and original link.
        resolved_pdf_url TEXT, normalized_filename TEXT UNIQUE, file_path TEXT, content_type TEXT,  -- Final address, file name, path inside PDFs/ and type.
        download_status INTEGER NOT NULL CHECK (download_status BETWEEN 0 AND 5),  -- Current document state.
        error_message TEXT, updated_at INTEGER NOT NULL)"""  # Skip or failure reason and time of last change.


RESOLVED_URL_INDEX = "CREATE INDEX IF NOT EXISTS documents_by_resolved_url ON documents(resolved_pdf_url) WHERE resolved_pdf_url IS NOT NULL"  # Speeds up duplicate lookups.

TABLE_STATEMENTS = [  # Database layout, created only when missing.
    "CREATE TABLE IF NOT EXISTS product_groups (root_family_id INTEGER PRIMARY KEY, product_group_name TEXT NOT NULL)",  # Product group names.
    "CREATE TABLE IF NOT EXISTS document_types (doc_category_id INTEGER PRIMARY KEY, document_type_name TEXT NOT NULL)",  # Document type names.
    """CREATE TABLE IF NOT EXISTS catalog_options (  -- Cached dropdown choices.
        parent_id INTEGER NOT NULL, option_id INTEGER NOT NULL, option_name TEXT NOT NULL,  -- Parent group, choice number and visible text.
        position INTEGER NOT NULL, discovered_at INTEGER NOT NULL,  -- Dropdown order and time of reading.
        PRIMARY KEY (parent_id, option_id)) WITHOUT ROWID""",  # One row per choice.
    """CREATE TABLE IF NOT EXISTS combination_runs (  -- Progress of each search.
        root_family_id INTEGER NOT NULL REFERENCES product_groups,  -- Product group searched.
        doc_category_id INTEGER NOT NULL REFERENCES document_types,  -- Document type searched.
        status INTEGER NOT NULL CHECK (status BETWEEN 1 AND 4),  -- Current search state.
        total_links_found INTEGER NOT NULL DEFAULT 0,  -- Number of links found.
        last_updated_at INTEGER NOT NULL,  -- Time of the search.
        PRIMARY KEY (root_family_id, doc_category_id)) WITHOUT ROWID""",  # One row per group and type pair.
    documents_table_sql(),  # Metadata and file references, never PDF bytes.
    """CREATE TABLE IF NOT EXISTS document_categories_map (  -- Records where each link appeared.
        document_id INTEGER NOT NULL REFERENCES documents ON DELETE CASCADE,  -- The document.
        root_family_id INTEGER NOT NULL REFERENCES product_groups,  -- Its product group.
        doc_category_id INTEGER NOT NULL REFERENCES document_types,  -- Its document type.
        PRIMARY KEY (document_id, root_family_id, doc_category_id)) WITHOUT ROWID""",  # Prevents repeated entries.
    "CREATE TABLE IF NOT EXISTS product_categories (category_url TEXT PRIMARY KEY, category_name TEXT NOT NULL, pages_done INTEGER NOT NULL DEFAULT 0, total_pages INTEGER, total_records INTEGER, completed_at INTEGER)",  # Category and page progress.
    "CREATE TABLE IF NOT EXISTS product_pdf_urls (pdf_url TEXT PRIMARY KEY, category_url TEXT NOT NULL, page_number INTEGER NOT NULL, origin TEXT NOT NULL)",  # Unique catalog addresses.
]  # End of the database layout.


# ----------------------------------------------------------------------------
# Logging and process recovery
# ----------------------------------------------------------------------------
class RedactingFormatter(logging.Formatter):  # Hides secrets in console output.
    def format(self, record):  # Formats one log record.
        text = super().format(record)  # Apply the normal format first.
        text = re.sub(
            r"(login\.ti\.com[^\s'\"?#]*)[?#][^\s'\"]*", r"\1?[redacted]", text
        )  # Hide the query of login addresses.
        text = re.sub(
            r"""(?i)\b(fill|press_sequentially|type)\((['"])[0-9]{4,8}\2""",
            r"\1(\2[redacted]\2",
            text,
        )  # Hide verification codes that browser errors may echo.
        text = re.sub(
            r"(?i)\b(otp|passcode|csrftoken|state\.token|selected\.device\.id)(=|:\s*)[^&\s'\"]+",
            r"\1\2[redacted]",
            text,
        )  # Hide verification and authentication fields.
        return re.sub(  # Hide secret query parameters.
            r"(?i)([?&#](?:access_token|id_token|token|code|state|session\w*|ticket|saml\w*|auth\w*|sig\w*)=)[^&\s'\"]+",  # Names of parameters that hold secrets.
            r"\1[redacted]",  # Keep the name and replace the value.
            text,  # Text to search.
        )  # End of the replacement.


class ActivityHandler(
    logging.StreamHandler
):  # Console handler that remembers its last message.
    def __init__(self):  # Sets up the handler.
        super().__init__(sys.stdout)  # Write to standard output.
        self.last_activity = time.monotonic()  # Start the inactivity clock.
        self.paused = False  # True while the program waits for the person.

    def emit(self, record):  # Runs for every log message.
        self.last_activity = time.monotonic()  # A message shows the program is alive.
        super().emit(record)  # Print the message.


@contextmanager  # Allows use in a with statement.
def watchdog_paused():  # Waiting for terminal input must not look like a frozen program.
    handler = ACTIVITY_HANDLER  # The shared console handler.
    if handler is not None:  # Is there a handler?
        handler.paused = True  # Stop the stall check.
    try:  # The wait may be interrupted.
        yield  # Run the caller's wait.
    finally:  # Always resume.
        if handler is not None:  # Is there a handler?
            handler.last_activity = time.monotonic()  # Restart the inactivity clock.
            handler.paused = False  # Resume the stall check.


def restart_process(
    reason,
):  # Restarting is the only way out of a frozen Playwright call.
    restart_count = (
        int(os.environ.get(RESTART_COUNT_VARIABLE, "0")) + 1
    )  # Count this restart.
    logger.error(
        "Restarting the program (restart %d of %d). Reason: %s",
        restart_count,
        MAXIMUM_PROCESS_RESTARTS,
        reason,
    )  # Report the restart.
    if restart_count > MAXIMUM_PROCESS_RESTARTS:  # Check the restart limit.
        logger.error(
            "Stopping after %d restarts; run the script again later. Last reason: %s",
            MAXIMUM_PROCESS_RESTARTS,
            reason,
        )  # Explain why.
        os._exit(1)  # Exit even if a call is frozen.
    os.environ[RESTART_COUNT_VARIABLE] = str(
        restart_count
    )  # Pass the count to the new process.
    os.execv(sys.executable, [sys.executable, *sys.argv])  # Start the program again.


def watch_for_stall(
    handler,
):  # Runs in a background thread, because the main thread may be stuck.
    while True:  # Run for the life of the program.
        time.sleep(5)  # Check every five seconds.
        if (
            not handler.paused
            and time.monotonic() - handler.last_activity > STALL_LIMIT_SECONDS
        ):  # Has nothing been logged for too long (and nobody is typing a code)?
            restart_process(
                "no progress; a browser call is frozen"
            )  # Restart to recover.


# ----------------------------------------------------------------------------
# Browser
# ----------------------------------------------------------------------------
class BrowserSession:  # Owns the browser and its single tab.
    """One Chromium, one tab, started and logged in only when first needed."""  # Describes the class.

    def __init__(self):  # Nothing is started yet.
        self.playwright = self.context = self.page = None  # No driver, browser or tab.
        self.is_alive = False  # The browser is not running.
        self.logged_in = False  # Login has not happened.

    def launch(self):  # Starts Chromium.
        preferences = (
            PROFILE_DIRECTORY / "Default" / "Preferences"
        )  # Location of the preferences file.
        preferences.parent.mkdir(
            parents=True, exist_ok=True
        )  # Create its folder if needed.
        preferences.write_text(  # Write the preferences.
            json.dumps(
                {"plugins": {"always_open_pdf_externally": True}}
            ),  # Download PDFs instead of displaying them.
            encoding="utf-8",  # Text encoding.
        )  # End of the write.
        logger.info(
            "Launching Chromium (headless=%s, profile=%s, timeout=%d s)",
            RUN_HEADLESS,
            PROFILE_DIRECTORY,
            MAXIMUM_TIMEOUT_SECONDS,
        )  # Report the launch.
        self.playwright = sync_playwright().start()  # Start the automation driver.
        self.context = self.playwright.chromium.launch_persistent_context(  # Open a browser that keeps its profile.
            str(PROFILE_DIRECTORY),  # Profile folder.
            headless=RUN_HEADLESS,  # Show or hide the window.
            accept_downloads=True,  # Allow file downloads.
            timeout=PAGE_TIMEOUT_MILLISECONDS,  # Launch time limit.
            args=[
                "--blink-settings=imagesEnabled=false",
                "--disable-remote-fonts",
                "--log-level=3",
            ],  # Skip images and fonts, and reduce browser logging.
        )  # End of the launch.
        self.context.set_default_timeout(
            PAGE_TIMEOUT_MILLISECONDS
        )  # Time limit for element operations.
        self.context.set_default_navigation_timeout(
            PAGE_TIMEOUT_MILLISECONDS
        )  # Time limit for page loads.
        self.context.on(
            "close", lambda _: setattr(self, "is_alive", False)
        )  # Note when the browser closes.
        self.context.on("page", self._close_popup)  # Handle newly opened tabs.
        self.is_alive = True  # The browser is ready.
        logger.info(
            "Chromium started successfully with profile %s", PROFILE_DIRECTORY
        )  # Report success.

    def _close_popup(self, opened):  # Closes unwanted popup tabs.
        if (
            self.page is not None and opened is not self.page
        ):  # Is this a different tab from the working one?
            try:  # The popup may already be gone.
                opened.close()  # Close it.
            except PlaywrightError:  # Closing failed.
                logger.debug(
                    "Popup tab was already closed", exc_info=True
                )  # Record the detail.

    def get_page(
        self,
    ):  # Starts and signs in lazily, so runs with nothing to fetch never open a browser.
        if self.context is not None and not self.is_alive:  # Did the browser die?
            self.close()  # Release the dead browser.
        if self.context is None:  # Is there no browser?
            self.launch()  # Start one.
        if self.page is None or self.page.is_closed():  # Is there no usable tab?
            open_pages = [
                tab for tab in self.context.pages if not tab.is_closed()
            ]  # List tabs that are still open.
            self.page = (
                open_pages[0] if open_pages else self.context.new_page()
            )  # Reuse a tab or create one.
        for extra in list(self.context.pages):  # Look at every tab.
            if extra is not self.page:  # Is it an extra tab?
                extra.close()  # Close it.
        if not self.logged_in:  # Is login still needed?
            self.logged_in = True  # login_to_ti calls get_page itself.
            try:  # Attempt the login.
                login_to_ti(self)  # Sign in to TI.
            except BaseException:  # The login failed or was interrupted.
                self.logged_in = False  # Allow another attempt later.
                raise  # Pass the error on.
            return self.get_page()  # Fetch the tab again after login.
        return self.page  # Give the tab to the caller.

    def discard_page(
        self, reason
    ):  # A fresh tab clears most page errors without signing in again.
        logger.warning(
            "Replacing the browser tab because of %s", reason
        )  # Report the reason.
        bad_page, self.page = self.page, None  # Forget the broken tab.
        try:  # Replacement can fail.
            if (
                self.context is not None and self.is_alive
            ):  # Is the browser still running?
                self.page = self.context.new_page()  # Open a new tab.
            if (
                bad_page is not None and not bad_page.is_closed()
            ):  # Is the old tab still open?
                bad_page.close()  # Close it.
        except PlaywrightError:  # The browser is not usable.
            logger.warning(
                "Could not replace the tab after %s; closing Chromium so it can restart",
                reason,
                exc_info=True,
            )  # Report it.
            self.close()  # Shut down so it can restart later.

    def close(self):  # Releases the browser and driver.
        for item, method in (
            (self.context, "close"),
            (self.playwright, "stop"),
        ):  # Handle the browser, then the driver.
            if item is not None:  # Skip anything never started.
                try:  # It may already be dead.
                    getattr(item, method)()  # Call its shutdown method.
                except Exception:  # Shutdown failed.
                    logger.warning(
                        "Browser shutdown step %r failed; continuing",
                        method,
                        exc_info=True,
                    )  # Report it.
        self.playwright = self.context = self.page = None  # Forget all objects.
        self.is_alive = False  # The browser is not running.


def wait_for_network():  # Waits for the network to return.
    host = urlsplit(START_PAGE_URL).hostname  # Server to test.
    for number in range(1, MAXIMUM_NETWORK_WAITS + 1):  # Limited number of checks.
        try:  # The connection may fail.
            socket.create_connection(
                (host, 443), timeout=10
            ).close()  # Open and close a bare connection.
            return  # The network works.
        except OSError as error:  # The server is unreachable.
            pause = min(15 * number, MAXIMUM_TIMEOUT_SECONDS)  # Wait longer each time.
            logger.warning(
                "Network check %d of %d to %s:443 failed: %s. Waiting %d seconds",
                number,
                MAXIMUM_NETWORK_WAITS,
                host,
                error,
                pause,
            )  # Report the wait.
            time.sleep(pause)  # Pause.
    raise StopScraping("The network stayed unavailable")  # Give up; progress is saved.


def recover(
    session, attempt_number, error
):  # Chooses the smallest repair that fits the error.
    message = str(error)  # Error text.
    logger.warning(
        "Attempt %d of %d failed: %s: %s",
        attempt_number,
        MAXIMUM_ATTEMPTS,
        type(error).__name__,
        message,
    )  # Report the failure.
    if "Connection closed" in message:  # Is the automation driver dead?
        restart_process("lost the Playwright driver")  # Only a new process can recover.
    if "HTTP 429" in message:  # Is the site limiting requests?
        time.sleep(MAXIMUM_TIMEOUT_SECONDS)  # Wait before continuing.
    if re.search(
        r"ERR_(INTERNET|NAME_NOT|NETWORK|CONNECTION|TIMED_OUT|ADDRESS)", message
    ):  # Is it a network error?
        wait_for_network()  # Wait for the network.
    if attempt_number >= MAXIMUM_ATTEMPTS:  # Was this the last attempt?
        return  # Nothing else to prepare.
    if (
        re.search("has been closed", message) and not session.is_alive
    ):  # Did the browser itself close?
        session.close()  # Release it so it restarts.
    else:  # Otherwise the tab is the problem.
        session.discard_page(type(error).__name__)  # Replace the tab.
    time.sleep(2 * attempt_number)  # Short pause before retrying.


# ----------------------------------------------------------------------------
# Email two-factor authentication (code typed in the terminal)
# ----------------------------------------------------------------------------
def read_remaining_attempts(
    page,
):  # Reads "N attempt(s) remaining" from the page, if shown.
    try:  # The text may be hidden or the page may be changing.
        text = (
            page.locator(OTP_RESEND_TEXT_SELECTOR).first.text_content(timeout=2_000)
            or ""
        )  # Hidden text is still readable.
    except PlaywrightError:  # The element is missing.
        return None  # Unknown.
    match = re.search(r"(\d+)\s*attempt", text, re.IGNORECASE)  # Find the number.
    return int(match.group(1)) if match else None  # Number or unknown.


def click_ti_button(page, host_selector):  # Clicks a ti-button through its Shadow DOM.
    host = page.locator(host_selector).first  # The custom element.
    inner = host.locator("button").first  # Locators pierce open shadow roots.
    try:  # Prefer the real button inside the component.
        inner.click(timeout=10_000)  # Click it.
    except PlaywrightError as error:  # The inner button could not be clicked.
        logger.warning(
            "Clicking the inner button of %s failed (%s); clicking the custom element instead",
            host_selector,
            type(error).__name__,
        )  # Report the fallback.
        host.click(timeout=10_000)  # Click the outer element.


def wait_until_verify_enabled(
    page, timeout_milliseconds
):  # The site enables Continue only for a valid code.
    try:  # The button may stay disabled.
        page.wait_for_function(  # Check host and shadow button.
            "selector => { const host = document.querySelector(selector); if (!host) return false; "  # Find the component.
            "const inner = host.shadowRoot && host.shadowRoot.querySelector('button'); "  # Its inner button.
            "return !host.hasAttribute('disabled') && !(inner && inner.disabled); }",  # Both must be enabled.
            arg=OTP_VERIFY_SELECTOR,  # Selector passed to the page.
            timeout=timeout_milliseconds,  # Time limit.
        )  # End of the wait.
        return True  # Enabled.
    except PlaywrightTimeoutError:  # Still disabled.
        return False  # Not enabled.


def submit_otp(
    page, code
):  # Types the code and presses Continue; returns False if Continue never enabled.
    field = page.locator(OTP_FIELD_SELECTOR).first  # The code field.
    field.fill(code)  # Enter the code.
    if not wait_until_verify_enabled(page, 5_000):  # Did the form not react?
        logger.warning(
            "The Continue button stayed disabled after filling the code; typing it key by key"
        )  # Report the fallback.
        field.fill("")  # Clear the field.
        field.press_sequentially(code, delay=60)  # Real key events.
        if not wait_until_verify_enabled(page, 5_000):  # Still disabled?
            return False  # The website did not accept the input.
    click_ti_button(page, OTP_VERIFY_SELECTOR)  # Submit.
    return True  # Submitted.


def wait_for_otp_outcome(page):  # Returns ("accepted" | "rejected", detail).
    time.sleep(2)  # Let an earlier message disappear or a new one appear.
    deadline = time.monotonic() + OTP_RESULT_TIMEOUT_SECONDS  # Latest time to wait.
    while time.monotonic() < deadline:  # Poll for a result.
        host = (urlsplit(page.url).hostname or "").lower()  # Current host.
        if host.endswith("ti.com") and host != LOGIN_HOST:  # Back on TI?
            return "accepted", ""  # Authentication succeeded.
        try:  # The page may be navigating.
            errors = page.locator(OTP_ERROR_SELECTOR)  # Possible messages.
            for index in range(min(errors.count(), 5)):  # Check a few.
                item = errors.nth(index)  # One candidate.
                if item.is_visible():  # Is it shown?
                    text = " ".join(
                        (item.inner_text(timeout=1_000) or "").split()
                    )  # Its text.
                    if text:  # Not empty?
                        return "rejected", text[:150]  # The website refused the code.
        except PlaywrightError:  # Page changed; look again.
            logger.debug("Error message check interrupted", exc_info=True)  # Record it.
        page.wait_for_timeout(500)  # Short pause.
    return "rejected", "no confirmation from the website"  # Nothing happened.


def prompt_for_otp(
    remaining, notice
):  # Reads the code, or None when a new one is wanted.
    if not sys.stdin.isatty():  # Nobody can type.
        raise StopScraping(
            "Email 2FA is required but no interactive terminal is available"
        )  # Explain it.
    with watchdog_paused():  # Do not restart while waiting for the person.
        print()  # Blank line.
        print("=" * 50)  # Banner.
        print("EMAIL TWO-FACTOR AUTHENTICATION REQUIRED")  # Banner.
        print("=" * 50)  # Banner.
        print("A verification code has been sent to your email.")  # Instructions.
        print("Please enter the six-digit verification code below.")  # Instructions.
        print("Type 'resend' for a new code or 'quit' to stop.")  # Extra choices.
        print(f"Attempts remaining: {remaining}")  # Limit.
        if notice:  # Is there a message from the last try?
            print(notice)  # Show it.
        print()  # Blank line.
        while True:  # Until the input is usable.
            entry = getpass.getpass(
                "Verification code: "
            ).strip()  # Not echoed or logged.
            if entry.lower() in ("r", "resend"):  # New code wanted?
                return None  # Signal a resend.
            if entry.lower() in ("q", "quit"):  # Stop wanted?
                raise StopScraping("Stopped by the user during email 2FA")  # Stop.
            if re.fullmatch(rf"[0-9]{{{OTP_LENGTH}}}", entry):  # Exactly six digits?
                return entry  # Usable code.
            print(
                f"Invalid code: it must be exactly {OTP_LENGTH} digits (0-9). Try again."
            )  # Ask again without using up an attempt.


def request_new_code(page):  # Presses Resend code.
    logger.info("Requesting a new email verification code")  # Report it.
    click_ti_button(page, OTP_RESEND_SELECTOR)  # Press the button.
    try:  # The confirmation text becomes visible.
        page.locator(OTP_RESEND_TEXT_SELECTOR).first.wait_for(
            state="visible", timeout=10_000
        )  # Wait for it.
        logger.info(
            "A new verification code was requested; attempts remaining according to the page: %s",
            read_remaining_attempts(page),
        )  # Report it.
    except PlaywrightTimeoutError:  # No confirmation.
        logger.warning(
            "The resend confirmation text did not appear; the code may still have been sent"
        )  # Explain it.


def complete_email_two_factor(
    page,
):  # Handles the email verification page in the live browser session.
    try:  # The heading is only informative.
        heading = (
            page.locator("h2").first.inner_text(timeout=2_000) or ""
        ).strip()  # Page heading.
    except PlaywrightError:  # No heading.
        heading = ""  # Unknown.
    logger.info(
        "Authentication state detected: email verification page (heading=%r, form present=%s)",
        heading,
        page.locator(OTP_FORM_SELECTOR).count() > 0,
    )  # Report the state.
    remaining = read_remaining_attempts(page)  # Attempts the website allows.
    if remaining is None:  # Not stated.
        remaining = OTP_DEFAULT_ATTEMPTS  # Assume the usual limit.
    notice = ""  # Message shown at the next prompt.
    while True:  # One pass per code.
        if remaining <= 0:  # No tries left.
            raise StopScraping(
                "No email verification attempts remain; wait and run the script again"
            )  # Stop.
        code = prompt_for_otp(remaining, notice)  # Ask the person.
        if code is None:  # Resend requested.
            request_new_code(page)  # Ask the website.
            remaining = read_remaining_attempts(page) or remaining  # Refresh the limit.
            notice = (
                "A new code was requested. Use the newest email."  # Tell the person.
            )
            continue  # Ask again.
        logger.info(
            "Submitting a verification code (%d attempt(s) remaining before this try)",
            remaining,
        )  # Never includes the code.
        try:  # Browser errors can echo the typed text.
            submitted = submit_otp(page, code)  # Enter and submit.
        except PlaywrightError as error:  # Remove the code from the message.
            raise PlaywrightError(
                str(error).replace(code, "[redacted]")
            ) from None  # Safe error.
        finally:  # Do not keep the code.
            code = None  # Forget it.
        if submitted:  # Was it sent?
            outcome, detail = wait_for_otp_outcome(page)  # Wait for the answer.
        else:  # Continue never enabled.
            outcome, detail = (
                "rejected",
                "the form did not accept the code",
            )  # Treat as refused.
        if outcome == "accepted":  # Success.
            logger.info("Email two-factor authentication succeeded")  # Report it.
            return  # Continue the workflow.
        shown = read_remaining_attempts(page)  # What the page says now.
        remaining = (
            min(shown, remaining - 1) if shown is not None else remaining - 1
        )  # One try used.
        logger.warning(
            "Verification code was not accepted (%s); %d attempt(s) remaining",
            detail,
            remaining,
        )  # Report it.
        hint = (
            " It may have expired; type 'resend' for a new code."
            if re.search("expire|invalid|incorrect|not accepted", detail, re.IGNORECASE)
            else ""
        )  # Helpful suggestion.
        notice = (
            f"The code was not accepted ({detail}).{hint}"  # Shown at the next prompt.
        )


def login_to_ti(session):  # Signs in to the myTI account.
    for attempt_number in range(1, MAXIMUM_ATTEMPTS + 1):  # Limited number of attempts.
        try:  # A step may fail.
            logger.info(
                "Signing in to myTI, attempt %d of %d, starting at %s",
                attempt_number,
                MAXIMUM_ATTEMPTS,
                TI_HOME_URL,
            )  # Report the attempt.
            page = session.get_page()  # Get the working tab.
            page.goto(
                TI_HOME_URL, wait_until="domcontentloaded"
            )  # Open the TI home page.
            page.wait_for_load_state("load")  # Let the page finish loading.
            if (
                urlsplit(page.url).hostname != LOGIN_HOST
            ):  # Are we outside the login portal?
                link = page.locator(LOGIN_LINK_SELECTOR).first  # Find the login link.
                try:  # It may not exist.
                    link.wait_for(
                        state="visible", timeout=10_000
                    )  # Wait for the link to show.
                except PlaywrightTimeoutError:  # No link appeared.
                    logger.info(
                        "No login link on %s; using the saved myTI session", page.url
                    )  # Still signed in.
                    return  # No login needed.
                link.click()  # Open the login page.
            page.wait_for_url(
                f"**/{LOGIN_HOST}/**", timeout=45_000
            )  # Wait to reach the login portal.
            if not (MYTI_USERNAME and MYTI_PASSWORD):  # Are the credentials missing?
                raise StopScraping(
                    "Set MYTI_USERNAME and MYTI_PASSWORD"
                )  # Stop with instructions.

            username = page.locator(
                '#username, input[name="pf.username"]'
            ).first  # Find the email field.
            if username.count() and username.is_visible():  # Is the email screen shown?
                username.fill(MYTI_USERNAME)  # Type the email.
                page.locator(
                    '#nextbutton, button[name="nextbutton"]'
                ).first.click()  # Go to the password screen.

            try:  # The password screen may not appear.
                password = page.locator(
                    '#password-input, input[name="password"]'
                ).first  # Find the password field.
                password.wait_for(
                    state="visible", timeout=15_000
                )  # Wait until it shows.
                password.fill(MYTI_PASSWORD)  # Type the password.
                page.locator(
                    '#loginbutton, button[name="loginbutton"]'
                ).first.click()  # Submit the form.
            except PlaywrightTimeoutError:  # No password screen.
                logger.info(
                    "Password field did not appear on the login page; checking for 2FA or a redirect"
                )  # Continue.

            try:  # A 2FA code may be requested.
                page.locator(OTP_FIELD_SELECTOR).first.wait_for(
                    state="visible", timeout=12_000
                )  # Wait for the code field.
            except PlaywrightTimeoutError:  # No code was requested.
                logger.info(
                    "No 2FA prompt appeared; waiting for the redirect back to ti.com"
                )  # Continue waiting.
            else:  # The email verification page is showing.
                complete_email_two_factor(page)  # Ask for the code in the terminal.

            page.wait_for_function(  # Wait until the browser is back on TI.
                "loginHost => location.hostname.endsWith('ti.com') && location.hostname !== loginHost",  # Condition checked inside the page.
                arg=LOGIN_HOST,  # Login host passed to that condition.
                timeout=TWO_FA_TIMEOUT_SECONDS * 1000,  # Allow time for the redirect.
            )  # End of the wait.
            page.wait_for_load_state("load")  # Let the page finish loading.
            logger.info(
                "myTI login completed successfully on attempt %d", attempt_number
            )  # Report success.
            return  # Done.
        except StopScraping:  # Deliberate stop.
            raise  # Do not retry it.
        except Exception as error:  # Any other failure.
            if attempt_number >= MAXIMUM_ATTEMPTS:  # Was this the last attempt?
                logger.error(
                    "myTI login failed after %d attempts: %s: %s",
                    MAXIMUM_ATTEMPTS,
                    type(error).__name__,
                    error,
                )  # Explain it.
                raise  # Pass the error on.
            recover(session, attempt_number, error)  # Repair and try again.


# ----------------------------------------------------------------------------
# Database
# ----------------------------------------------------------------------------
@contextmanager  # Allows use in a with statement.
def transaction(connection):  # All writes succeed together or none do, even on Ctrl+C.
    connection.execute("BEGIN IMMEDIATE")  # Lock the database for writing.
    try:  # The writes may fail.
        yield  # Run the caller's writes.
    except BaseException:  # Includes keyboard interruption.
        connection.execute("ROLLBACK")  # Undo the writes.
        logger.warning(
            "Database transaction on %s was rolled back", DATABASE_PATH, exc_info=True
        )  # Report it.
        raise  # Pass the error on.
    connection.execute("COMMIT")  # Save the writes.


def export_legacy_pdfs(
    connection,
):  # Makes sure every PDF held in the old column exists in PDFs/ first.
    LOCAL_PDF_DIRECTORY.mkdir(
        parents=True, exist_ok=True
    )  # Create the folder if needed.
    LOCAL_INDEX.clear()  # Rebuild the list of existing files.
    for path in find_local_pdfs():  # Every local PDF.
        index_local_file(path)  # Remember it.
    rows = connection.execute(
        "SELECT document_id, normalized_filename FROM documents WHERE pdf_data IS NOT NULL AND normalized_filename IS NOT NULL"
    ).fetchall()  # Names only; bytes are read one row at a time.
    logger.info(
        "Migration: checking %d database-stored PDFs against %s",
        len(rows),
        LOCAL_PDF_DIRECTORY,
    )  # Report the job.
    exported = already = unusable = 0  # Counters.
    for number, (document_id, name) in enumerate(rows, start=1):  # Each stored PDF.
        if local_file_for([name]) is not None or has_newer_revision(
            name
        ):  # On disk already?
            already += 1  # Nothing to do.
        else:  # Only the database has it.
            data = connection.execute(
                "SELECT pdf_data FROM documents WHERE document_id = ?", (document_id,)
            ).fetchone()[
                0
            ]  # Load just this PDF.
            if not is_valid_pdf_bytes(data):  # Damaged?
                unusable += 1  # It will be downloaded again.
                logger.warning(
                    "Migration: database copy of %s (record %d) is damaged; it will be downloaded again",
                    name,
                    document_id,
                )  # Report it.
            else:  # Good bytes.
                write_local_copy(name, data)  # Never overwrites.
                if local_file_for([name]) is None and not has_newer_revision(
                    name
                ):  # Still missing?
                    raise StopScraping(
                        f"Migration aborted: could not write {name} to {LOCAL_PDF_DIRECTORY}; nothing was changed"
                    )  # Protect the data.
                exported += 1  # Written.
        if number % PROGRESS_INTERVAL == 0:  # Time to report?
            logger.info(
                "Migration progress: %d of %d stored PDFs checked", number, len(rows)
            )  # Keeps the watchdog satisfied.
    logger.info(
        "Migration: %d PDFs written to PDFs/, %d were already there, %d unusable",
        exported,
        already,
        unusable,
    )  # Report the result.


def migrate_documents_table(
    connection,
):  # Removes PDF bytes, sizes and checksums; safe to repeat.
    columns = {
        row["name"] for row in connection.execute("PRAGMA table_info(documents)")
    }  # Current layout.
    obsolete = columns & OBSOLETE_DOCUMENT_COLUMNS  # Columns to drop.
    if not obsolete and "file_path" in columns:  # Already current.
        return  # Nothing to do.
    logger.info(
        "Migrating table documents in %s: removing columns %s, adding file_path",
        DATABASE_PATH,
        sorted(obsolete) or "none",
    )  # Report it.
    size_before = DATABASE_PATH.stat().st_size  # Size before.
    if "pdf_data" in columns:  # Old bytes exist.
        export_legacy_pdfs(connection)  # Secure them on disk first.
    path_source = (
        "file_path" if "file_path" in columns else "NULL"
    )  # Filled in by the folder import.
    connection.execute(
        "PRAGMA foreign_keys = OFF"
    )  # Dropping the table must not cascade into other tables.
    try:  # Always switch the setting back on.
        with transaction(connection):  # Copy, check and swap as one change.
            connection.execute(
                "DROP TABLE IF EXISTS documents_new"
            )  # Leftover of an interrupted run.
            connection.execute(documents_table_sql("documents_new"))  # New layout.
            connection.execute(
                "INSERT INTO documents_new (document_id, extracted_url, resolved_pdf_url, normalized_filename, "
                "file_path, content_type, download_status, error_message, updated_at) "
                f"SELECT document_id, extracted_url, resolved_pdf_url, normalized_filename, {path_source}, "
                "content_type, download_status, error_message, updated_at FROM documents"
            )  # Keep every record and its identifier, so relationships stay valid.
            old_count = connection.execute("SELECT COUNT(*) FROM documents").fetchone()[
                0
            ]  # Rows before.
            new_count = connection.execute(
                "SELECT COUNT(*) FROM documents_new"
            ).fetchone()[
                0
            ]  # Rows after.
            if old_count != new_count:  # Anything lost?
                raise StopScraping(
                    f"Migration aborted: copied {new_count} of {old_count} document rows"
                )  # Roll back.
            connection.execute("DROP TABLE documents")  # Remove the old table.
            connection.execute(
                "ALTER TABLE documents_new RENAME TO documents"
            )  # Use the new one.
            connection.execute(RESOLVED_URL_INDEX)  # Recreate the lookup index.
            if connection.execute(
                "PRAGMA foreign_key_check"
            ).fetchall():  # Broken relationships?
                raise StopScraping(
                    "Migration aborted: foreign key check failed"
                )  # Roll back.
    finally:  # Restore the setting.
        connection.execute("PRAGMA foreign_keys = ON")  # Enforce links again.
    connection.execute("VACUUM")  # Give the freed space back to the file system.
    logger.info(
        "Migration finished: %d document rows preserved, database size %d -> %d bytes",
        new_count,
        size_before,
        DATABASE_PATH.stat().st_size,
    )  # Report the result.


def create_safeguards(
    connection,
):  # Database-level protection against duplicate downloads.
    with transaction(connection):  # One change.
        demoted = connection.execute(  # Keep the oldest of any repeated stored copies.
            "UPDATE documents SET download_status = ?, normalized_filename = NULL, file_path = NULL, "
            "error_message = 'duplicate of another stored copy' "
            "WHERE download_status = ? AND resolved_pdf_url IS NOT NULL AND document_id NOT IN "
            "(SELECT MIN(document_id) FROM documents WHERE download_status = ? AND resolved_pdf_url IS NOT NULL "
            "GROUP BY resolved_pdf_url)",
            (
                DownloadStatus.SKIPPED_DUPLICATE,
                DownloadStatus.DOWNLOADED,
                DownloadStatus.DOWNLOADED,
            ),
        ).rowcount  # Rows changed.
        connection.execute(  # At most one downloaded row per final address.
            "CREATE UNIQUE INDEX IF NOT EXISTS documents_one_download_per_url ON documents(resolved_pdf_url) "
            f"WHERE download_status = {int(DownloadStatus.DOWNLOADED)} AND resolved_pdf_url IS NOT NULL"
        )  # Unique index.
    if demoted:  # Did anything need fixing?
        logger.warning(
            "Recorded %d repeated downloaded rows as duplicates; no PDF file was touched",
            demoted,
        )  # Report it.


def open_database():  # The exclusive lock stops two runs sharing one local database.
    connection = sqlite3.connect(
        DATABASE_PATH, isolation_level=None, timeout=5
    )  # Connect with manual transaction control.
    try:  # The file may be locked or damaged.
        connection.row_factory = sqlite3.Row  # Read columns by name.
        for pragma in (  # Settings to apply.
            "locking_mode = EXCLUSIVE",  # Only one copy may use the file.
            "journal_mode = DELETE",  # Journaling mode.
            "synchronous = FULL",  # Favor durability.
            "foreign_keys = ON",  # Enforce links between tables.
        ):  # End of the settings.
            connection.execute(f"PRAGMA {pragma}")  # Apply one setting.
        with transaction(connection):  # Create tables as one change.
            for statement in TABLE_STATEMENTS:  # Each layout statement.
                connection.execute(statement)  # Run it.
        migrate_documents_table(connection)  # Older databases hold PDF bytes and sizes.
        with transaction(connection):  # Index creation as one change.
            connection.execute(RESOLVED_URL_INDEX)  # Lookup index.
        create_safeguards(connection)  # Unique constraints that block duplicates.
    except sqlite3.Error as error:  # The database cannot be used.
        connection.close()  # Release the file.
        logger.error(
            "Could not open database %s: %s: %s",
            DATABASE_PATH,
            type(error).__name__,
            error,
        )  # Explain it.
        raise StopScraping(
            f"Cannot use {DATABASE_PATH.name}: {error}. Is another copy running?"
        ) from error  # Stop with the likely cause.
    except StopScraping:  # Migration problem.
        connection.close()  # Release the file.
        raise  # Pass it on.
    logger.info("Opened database %s", DATABASE_PATH)  # Report success.
    return connection  # Return the open database.


def compact_url(url):  # Drops the common prefix to keep the database small.
    return (
        url.removeprefix(STORED_URL_PREFIX) if url else None
    )  # Remove the common prefix.


def expand_url(url):  # Restores a full address.
    return (
        STORED_URL_PREFIX + url if url.startswith("/") else url
    )  # Add the prefix to relative addresses.


def is_older_than(timestamp, days):  # Tests the age of a timestamp.
    return (
        timestamp <= time.time() - days * 86_400
    )  # There are 86,400 seconds in a day.


def find_document(connection, column, value):  # Finds one document row.
    return connection.execute(
        f"SELECT * FROM documents WHERE {column} = ?", (value,)
    ).fetchone()  # The column name is always fixed by the caller.


def log_recorded_skip(row):  # Logs a skip saved by an earlier check.
    status = row["download_status"]  # The stored state.
    if status in SKIP_REASONS:  # Is it a skip state?
        logger.info(
            "Skipping %s: recorded earlier as %s (%s)",
            expand_url(row["extracted_url"]),
            DownloadStatus(status).name,
            row["error_message"],
        )  # Report it.


def save_document(  # The single insert or update path, so every skip gets logged.
    connection,  # Open database.
    document_url,  # Original link.
    status,  # Document state.
    resolved_pdf_url=None,  # Final address.
    normalized_filename=None,  # Saved file name.
    content_type=None,  # File type.
    error_message=None,  # Skip or failure reason.
    file_path=None,  # Path of the PDF inside PDFs/.
):  # End of the parameters.
    if status in SKIP_REASONS:  # Is this link being skipped?
        if not error_message:  # Was no reason given?
            error_message = SKIP_REASONS[status]  # Use the default reason.
            if content_type:  # Is the file type known?
                error_message += f" ({content_type})"  # Add it to the reason.
        logger.info(
            "Skipping %s, recording %s: %s", document_url, status.name, error_message
        )  # Log every new skip.
    changed = connection.execute(  # Run one statement.
        "INSERT INTO documents (extracted_url, resolved_pdf_url, normalized_filename, file_path, "  # Columns for address, name and path.
        "content_type, download_status, error_message, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "  # Remaining columns and placeholders.
        "ON CONFLICT(extracted_url) DO UPDATE SET "  # Update a known link.
        "resolved_pdf_url = excluded.resolved_pdf_url, "  # New final address.
        "normalized_filename = excluded.normalized_filename, file_path = excluded.file_path, "  # New file name and path.
        "content_type = excluded.content_type, "  # New type.
        "download_status = excluded.download_status, "  # New state.
        "error_message = excluded.error_message, updated_at = excluded.updated_at "  # New reason and time.
        "WHERE documents.resolved_pdf_url IS NOT excluded.resolved_pdf_url "  # Only rewrite a row that really differs.
        "OR documents.normalized_filename IS NOT excluded.normalized_filename "
        "OR documents.file_path IS NOT excluded.file_path "
        "OR documents.content_type IS NOT excluded.content_type "
        "OR documents.download_status IS NOT excluded.download_status "
        "OR documents.error_message IS NOT excluded.error_message "
        f"OR excluded.download_status IN ({int(DownloadStatus.FAILED)}, {int(DownloadStatus.SKIPPED_UNAVAILABLE)})",  # Failures and unavailable links restart their retry clock.
        (  # Values in column order.
            compact_url(document_url),  # Shortened original link.
            compact_url(resolved_pdf_url),  # Shortened final address.
            normalized_filename,  # File name.
            file_path,  # Path inside PDFs/.
            content_type,  # File type.
            status,  # State.
            (error_message or "")[:MAXIMUM_ERROR_LENGTH] or None,  # Shortened reason.
            int(time.time()),  # Current time.
        ),  # End of the values.
    ).rowcount  # Zero when an identical record already exists.
    logger.debug(
        "Document record for %s (%s): %s",
        document_url,
        DownloadStatus(status).name,
        "saved" if changed else "unchanged, existing record kept",
    )  # Record the outcome.


def save_combination(
    connection, root_family_id, document_category_id, status, total, searched_at
):  # Records the progress of a search.
    connection.execute(  # Run one statement.
        "INSERT INTO combination_runs VALUES (?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET "  # Insert or update.
        "status = excluded.status, total_links_found = excluded.total_links_found, "  # New state and count.
        "last_updated_at = excluded.last_updated_at",  # Update the search time.
        (
            root_family_id,
            document_category_id,
            status,
            total,
            searched_at,
        ),  # Values to write.
    )  # End of the statement.
    logger.debug(
        "Saved checkpoint for group %s, type %s: %s, %d links",
        root_family_id,
        document_category_id,
        status.name,
        total,
    )  # Record it.


# ----------------------------------------------------------------------------
# Files and indexes
# ----------------------------------------------------------------------------
def is_valid_pdf_bytes(data):  # Checks that bytes form a complete PDF.
    return bool(
        data and data.startswith(b"%PDF-") and b"%%EOF" in data[-65_536:]
    )  # Requires the header and end marker.


def stored_file_for(
    row,
):  # The file in PDFs/ that a database row refers to, if it exists.
    if row is None or not row["normalized_filename"]:  # No file recorded.
        return None  # Nothing to find.
    candidates = []  # Places to look.
    if row["file_path"]:  # Is a path recorded?
        candidates.append(LOCAL_PDF_DIRECTORY / row["file_path"])  # Try it first.
    candidates.append(
        local_file_for([row["normalized_filename"]])
    )  # Then search by name.
    for path in candidates:  # Each candidate.
        try:  # The file system may fail.
            if (
                path is not None and path.is_file() and path.stat().st_size > 0
            ):  # Usable?
                return path  # Found.
        except OSError:  # Unreadable.
            logger.debug("Could not inspect %s", path, exc_info=True)  # Record it.
    return None  # Missing.


def has_stored_file(row):  # Guards against references to files that are gone.
    return stored_file_for(row) is not None  # True when the file exists.


def build_normalized_filename(
    url,
):  # The same address gives the same name on every system.
    name = unquote(
        urlsplit(url).path.rstrip("/").split("/")[-1]
    ).lower()  # Last part of the path, in lower case.
    stem = re.sub(r"[^a-z0-9]+", "_", name.removesuffix(".pdf")).strip(
        "_"
    )  # Replace unsafe characters.
    return f"{stem[:150].rstrip('_') or 'document'}.pdf"  # Limit the length and add the extension.


def name_stem(name):  # File name without its extension.
    return build_normalized_filename(name).removesuffix(
        ".pdf"
    )  # Normalize, then remove the extension.


def index_keys(filename):  # Lists the names a file can be found by.
    stem = name_stem(filename)  # Exact name.
    match = LITERATURE_REVISION.fullmatch(stem)  # Is it a TI literature number?
    return (
        {stem, match.group(1)} if match else {stem}
    )  # Also include the number without revision.


def revision_rank(path):  # TI revisions run a, b, ... z, aa, so compare length first.
    match = LITERATURE_REVISION.fullmatch(name_stem(path.name))  # Split the name.
    revision = (match.group(2) or "") if match else ""  # Revision letters, if any.
    return len(revision), revision  # Longer and later letters are newer.


def build_indexes(connection):  # Maps file names to the rows referencing them.
    logger.info(
        "Building the filename index from %s", DATABASE_PATH
    )  # Report the start.
    DATABASE_INDEX.clear()  # Empty the index.
    for row in connection.execute(  # Each saved document.
        "SELECT document_id, normalized_filename FROM documents WHERE download_status = ? "  # Downloaded rows.
        "AND normalized_filename IS NOT NULL",  # Only rows that name a file.
        (DownloadStatus.DOWNLOADED,),  # Downloaded state.
    ):  # Start of the loop body.
        for key in index_keys(
            row["normalized_filename"]
        ):  # Each name for the document.
            DATABASE_INDEX[key] = row["document_id"]  # Remember which row has it.
    logger.info(
        "Filename index ready: %d database names, %d local names",
        len(DATABASE_INDEX),
        len(LOCAL_INDEX),
    )  # Report sizes.


def candidate_keys(document_url, row=None):  # Lists the names to search for a link.
    names = []  # Start with an empty list.
    if (
        row is not None and row["normalized_filename"]
    ):  # Is a file name already recorded?
        names.append(row["normalized_filename"])  # Try it first.
    if row is not None and row["resolved_pdf_url"]:  # Is the final address known?
        names.append(expand_url(row["resolved_pdf_url"]))  # Try its name.
    names.append(document_url)  # Try the name from the link.
    return list(
        dict.fromkeys(name_stem(name) for name in names)
    )  # Normalize and remove repeats.


def has_newer_revision(
    filename,
):  # True if PDFs/ already holds a later revision, perhaps pulled from another system.
    match = LITERATURE_REVISION.fullmatch(
        name_stem(filename)
    )  # Only literature numbers carry revisions.
    if not match:  # Other names have a single version.
        return False  # Nothing can supersede it.
    rank = revision_rank(Path(filename))  # Revision being considered.
    for path in set(LOCAL_INDEX.values()):  # Compare with each known local file.
        other = LITERATURE_REVISION.fullmatch(name_stem(path.name))  # Split its name.
        if (
            other and other.group(1) == match.group(1) and revision_rank(path) > rank
        ):  # Same document, later revision.
            return True  # The given file is outdated.
    return False  # This is the newest one.


def local_copy_exists_for_url(
    url,
):  # True if PDFs/ holds this address's file or a newer revision.
    name = build_normalized_filename(url)  # Its file name.
    return local_file_for([name]) is not None or has_newer_revision(
        name
    )  # Present or superseded.


def find_local_pdfs():  # All local PDFs live in PDFs/, so nothing else is searched.
    return sorted(
        path
        for path in LOCAL_PDF_DIRECTORY.rglob("*")
        if path.is_file() and path.suffix.lower() == ".pdf"
    )  # Any letter case.


def index_local_file(path):  # Remembers that a file exists.
    for key in index_keys(
        path.name
    ):  # Exact name, plus the number without its revision.
        LOCAL_INDEX.setdefault(key, path)  # The first match is enough.


def local_file_for(
    names,
):  # Finds an existing file for any of these names or addresses, without network access.
    for name in names:  # Each candidate.
        stem = name_stem(name)  # Normalized name.
        for path in (
            LOCAL_PDF_DIRECTORY / f"{stem}.pdf",
            LOCAL_INDEX.get(stem),
        ):  # Exact file, then indexed alias.
            if (
                path is not None and path.is_file()
            ):  # Check the disk, not just the index.
                return path  # It exists.
    return None  # Nothing local.


def write_local_copy(
    filename, data
):  # Creates a missing file; never overwrites an existing one.
    target = LOCAL_PDF_DIRECTORY / filename  # Final file.
    existing = local_file_for([filename])  # Same name, in any folder.
    if target.exists() or (
        existing is not None and existing.is_file()
    ):  # Is it already on this system?
        logger.info(
            "Not writing %s: it already exists locally as %s, which remains unchanged",
            filename,
            existing or target,
        )  # Report it.
        return False  # Nothing written.
    if has_newer_revision(filename):  # A later revision is already present.
        logger.info(
            "Not writing %s: PDFs/ already holds a newer revision", filename
        )  # Report it.
        return False  # Nothing written.
    partial = None  # Temporary file path.
    try:  # Writing may fail.
        LOCAL_PDF_DIRECTORY.mkdir(
            parents=True, exist_ok=True
        )  # Create the folder on a new system.
        handle, temporary = tempfile.mkstemp(
            dir=LOCAL_PDF_DIRECTORY, suffix=".part"
        )  # A unique name cannot clash with a real file.
        partial = Path(temporary)  # Remember it for cleanup.
        with os.fdopen(handle, "wb") as stream:  # Open the temporary file.
            stream.write(data)  # Write the whole PDF first.
        partial.chmod(0o644)  # Normal file permissions.
        try:  # Publish without ever replacing a file.
            os.link(partial, target)  # Fails if the target appeared meanwhile.
        except FileExistsError:  # Another process created it.
            logger.warning(
                "Not writing %s: it appeared during the download and remains unchanged",
                target,
            )  # Report it.
            return False  # Keep theirs.
        except OSError:  # This file system has no hard links.
            if target.exists():  # Check again before renaming.
                return False  # Keep the existing file.
            os.rename(partial, target)  # Move it into place.
        index_local_file(target)  # Later links can see it.
        logger.info(
            "Stored PDF %s (%d bytes) at %s", filename, len(data), target
        )  # Report success.
        return True  # Written.
    except OSError as error:  # For example, a full disk.
        logger.error(
            "Failed to save PDF %s to %s: %s: %s",
            filename,
            target,
            type(error).__name__,
            error,
        )  # Explain the failure.
        return False  # Nothing was written.
    finally:  # Also runs after an interruption.
        if partial is not None:  # Was a temporary file made?
            partial.unlink(missing_ok=True)  # Remove it.


def store_pdf(
    connection, document_url, resolved_url, data
):  # Saves a downloaded PDF to PDFs/ and records only a reference in the database.
    filename = build_normalized_filename(
        resolved_url
    )  # Depends only on the address, so every system agrees.
    logger.info(
        "Saving PDF %s (%d bytes) from %s to %s",
        filename,
        len(data),
        resolved_url,
        LOCAL_PDF_DIRECTORY,
    )  # Report the attempt.
    write_local_copy(
        filename, data
    )  # Creates the file unless it exists; never overwrites.
    existing = local_file_for([filename])  # The file now on disk.
    if existing is None:  # Not written and not present.
        if has_newer_revision(filename):  # A later revision replaces it.
            with transaction(connection):  # Record the link.
                save_document(
                    connection,
                    document_url,
                    DownloadStatus.SKIPPED_DUPLICATE,
                    resolved_url,
                    error_message=f"newer revision of {filename} already in PDFs/",
                )  # Save and log it.
            return DownloadStatus.SKIPPED_DUPLICATE  # Nothing stored.
        raise OSError(
            f"{filename} could not be written to {LOCAL_PDF_DIRECTORY}"
        )  # The download will be retried.
    try:  # The reference is relative to PDFs/, so the database can move.
        relative = existing.relative_to(
            LOCAL_PDF_DIRECTORY
        ).as_posix()  # Path inside PDFs/.
    except ValueError:  # Unexpected location.
        relative = existing.name  # Fall back to the name.
    with transaction(connection):  # Save as one change.
        connection.execute(  # Drop an unverified import of the same file.
            "DELETE FROM documents WHERE extracted_url LIKE 'local:%' AND extracted_url != ? "  # Import rows only.
            "AND normalized_filename = ?",  # Same name.
            (compact_url(document_url), filename),  # Values.
        )  # End of the delete.
        demoted = connection.execute(  # Another link for the same file is a duplicate.
            "UPDATE documents SET download_status = ?, resolved_pdf_url = ?, normalized_filename = NULL, "  # Turn it into a duplicate.
            "file_path = NULL, error_message = ? "  # Keep one reference to the file.
            "WHERE (normalized_filename = ? OR (resolved_pdf_url = ? AND download_status = ?)) "  # Same name or address.
            "AND extracted_url != ?",  # Not this link.
            (
                DownloadStatus.SKIPPED_DUPLICATE,
                compact_url(resolved_url),
                f"duplicate of {filename}",
                filename,
                compact_url(resolved_url),
                DownloadStatus.DOWNLOADED,
                compact_url(document_url),
            ),  # Values.
        ).rowcount  # Rows changed.
        if demoted:  # Report duplicate handling.
            logger.info(
                "Duplicate detection: %d other record(s) for %s recorded as duplicates",
                demoted,
                filename,
            )  # Report it.
        save_document(  # Write the document row.
            connection,
            document_url,
            DownloadStatus.DOWNLOADED,
            resolved_url,  # Link, state and address.
            filename,
            "application/pdf",
            file_path=relative,  # File details and reference.
        )  # End of the write.
    row = find_document(
        connection, "extracted_url", compact_url(document_url)
    )  # Read the saved row back.
    for key in index_keys(filename):  # Each name for the file.
        DATABASE_INDEX[key] = row["document_id"]  # Later links can match it.
    logger.info(
        "Recorded %s in the database as record %d (file %s, source %s)",
        filename,
        row["document_id"],
        relative,
        resolved_url,
    )  # Report success.
    return DownloadStatus.DOWNLOADED  # Saved.


def check_local_pdf(
    path,
):  # Runs in a worker thread, so it must not touch the database.
    try:  # Reading may fail.
        with path.open("rb") as stream:  # Only the ends of the file are needed.
            head = stream.read(5)  # Header.
            size = stream.seek(0, os.SEEK_END)  # File size.
            stream.seek(max(0, size - 65_536))  # Near the end.
            tail = stream.read()  # End marker area.
    except OSError as error:  # Read error.
        return path, f"cannot read: {error}"  # Report it to the main thread.
    if not (head.startswith(b"%PDF-") and b"%%EOF" in tail):  # Is the file broken?
        return path, "invalid PDF"  # Report it to the main thread.
    return path, None  # Usable.


def reset_rows_with_missing_files(
    connection,
):  # Database references to vanished files are repaired.
    rows = connection.execute(
        "SELECT * FROM documents WHERE download_status = ?",
        (DownloadStatus.DOWNLOADED,),
    ).fetchall()  # Downloaded rows.
    missing = []  # Rows whose file is gone.
    for number, row in enumerate(rows, start=1):  # Check each reference.
        if not has_stored_file(row):  # File missing?
            missing.append(row)  # Remember it.
        if number % PROGRESS_INTERVAL == 0:  # Thousands of rows take a while.
            logger.info(
                "Reference check in progress: %d database records verified", number
            )  # Keeps the watchdog satisfied.
    with transaction(connection):  # Repair as one change.
        for row in missing:  # Each broken reference.
            logger.warning(
                "File %s for database record %d (%s) is missing from %s; it will be downloaded again",
                row["normalized_filename"],
                row["document_id"],
                expand_url(row["extracted_url"]),
                LOCAL_PDF_DIRECTORY,
            )  # Report it.
            connection.execute(  # Reopen the searches that listed it.
                "UPDATE combination_runs SET status = ? WHERE (root_family_id, doc_category_id) IN "  # Mark searches.
                "(SELECT root_family_id, doc_category_id FROM document_categories_map WHERE document_id = ? "  # For this document.
                "OR document_id IN (SELECT document_id FROM documents WHERE download_status = ? AND resolved_pdf_url = ?))",  # And its duplicates.
                (
                    CombinationStatus.FAILED,
                    row["document_id"],
                    DownloadStatus.SKIPPED_DUPLICATE,
                    row["resolved_pdf_url"],
                ),  # The values.
            )  # End of the update.
            if row["extracted_url"].startswith(
                "local:"
            ):  # An import marker has nothing to download.
                connection.execute(
                    "DELETE FROM documents WHERE document_id = ?", (row["document_id"],)
                )  # Remove it.
            else:  # A real link.
                connection.execute(
                    "UPDATE documents SET download_status = ?, normalized_filename = NULL, file_path = NULL, "
                    "error_message = ?, updated_at = ? WHERE document_id = ?",
                    (
                        DownloadStatus.DISCOVERED,
                        "local file missing; will be downloaded again",
                        int(time.time()),
                        row["document_id"],
                    ),
                )  # Make it downloadable again.
    logger.info(
        "Reference check finished: %d of %d database records point to missing files",
        len(missing),
        len(rows),
    )  # Report the count.


def sync_local_folder(
    connection, run_state
):  # References PDFs/ first, because it carries the other systems' work.
    LOCAL_INDEX.clear()  # Rebuild the list of existing files.
    paths = find_local_pdfs()  # Every local PDF, in any folder.
    for path in paths:  # Index before anything can request a download.
        index_local_file(
            path
        )  # Invalid files count too, because they must not be replaced.
    known = {
        row["normalized_filename"]: (row["document_id"], row["file_path"])
        for row in connection.execute(
            "SELECT document_id, normalized_filename, file_path FROM documents WHERE normalized_filename IS NOT NULL"
        )
    }  # Loaded once, so no per-file table scan.
    claimed = set()  # File names handled during this import.
    logger.info(
        "Starting import of %d files from %s with %d workers",
        len(paths),
        LOCAL_PDF_DIRECTORY,
        IMPORT_WORKERS,
    )  # Report the size of the job.
    with ThreadPoolExecutor(
        max_workers=IMPORT_WORKERS
    ) as pool:  # All workers finish before scraping starts.
        for start in range(0, len(paths), IMPORT_BATCH_SIZE):  # One batch at a time.
            results = list(
                pool.map(check_local_pdf, paths[start : start + IMPORT_BATCH_SIZE])
            )  # Check files in parallel.
            with transaction(
                connection
            ):  # One commit per batch is far faster than one per file.
                for number, (path, problem) in enumerate(
                    results, start=start + 1
                ):  # Write one at a time.
                    logger.info(
                        "Checking local file %d/%d: %s", number, len(paths), path.name
                    )  # Show progress.
                    if problem:  # Unusable file?
                        logger.warning(
                            "Not imported: %s (%s). File left unchanged; delete it yourself to download it again",
                            path,
                            problem,
                        )  # Explain the fix.
                        continue  # Next file.
                    name = build_normalized_filename(path.name)  # Its database name.
                    relative = path.relative_to(
                        LOCAL_PDF_DIRECTORY
                    ).as_posix()  # Path inside PDFs/.
                    if name in claimed:  # Same name in another folder?
                        outcome = "ignored: another file with the same name was already handled"  # Keep one reference.
                    elif name in known:  # Already referenced?
                        document_id, saved_path = known[name]  # Its record.
                        if saved_path != relative:  # Reference outdated?
                            connection.execute(
                                "UPDATE documents SET file_path = ? WHERE document_id = ?",
                                (relative, document_id),
                            )  # Only the path changes.
                            outcome = "already in the database; file path reference updated"  # Report it.
                        else:  # Nothing to change.
                            outcome = "already in the database"  # Report it.
                    else:  # New file.
                        try:  # The write may fail.
                            save_document(
                                connection,
                                f"local:{path.name}",
                                DownloadStatus.DOWNLOADED,
                                None,
                                name,
                                "application/pdf",
                                file_path=relative,
                            )  # Reference it.
                        except sqlite3.Error as error:  # Database problem.
                            logger.error(
                                "Failed to record %s in %s: %s: %s",
                                path,
                                DATABASE_PATH,
                                type(error).__name__,
                                error,
                            )  # Explain it.
                            raise  # The batch is rolled back.
                        run_state["local_hits"] += 1  # Count the import.
                        outcome = "imported into the database"  # New result.
                    claimed.add(name)  # Handled.
                    logger.info(
                        "Skipping download: %s already exists locally (%s). Existing file remains unchanged",
                        path.name,
                        outcome,
                    )  # Report it.
            done = start + len(results)  # Files handled so far.
            if done % PROGRESS_INTERVAL == 0 or done == len(paths):  # Time to report?
                logger.info(
                    "Import progress: %d of %d files processed, %d newly imported",
                    done,
                    len(paths),
                    run_state["local_hits"],
                )  # Show progress.
    reset_rows_with_missing_files(
        connection
    )  # Repair references to files that are gone.


def link_to_stored_copy(
    connection, document_url, keys, resolved_url=None
):  # Avoids storing one PDF twice.
    """Record a duplicate if the database already references this PDF under another link."""  # Describes the function.
    owners = []  # Possible stored copies.
    if resolved_url:  # Is the final address known?
        owners += connection.execute(  # Search by that address.
            "SELECT * FROM documents WHERE resolved_pdf_url = ? AND download_status = ?",  # Only downloaded rows.
            (
                compact_url(resolved_url),
                DownloadStatus.DOWNLOADED,
            ),  # Values for the query.
        ).fetchall()  # Take every match.
    owners += [
        find_document(connection, "document_id", DATABASE_INDEX[key])
        for key in keys
        if key in DATABASE_INDEX
    ]  # Also search by name.
    for owner in owners:  # Check each candidate.
        if (  # Is this candidate unusable?
            owner is None  # Nothing found.
            or owner["extracted_url"] == compact_url(document_url)  # This same link.
            or not owner["resolved_pdf_url"]  # Missing address.
            or not has_stored_file(owner)  # The referenced file is gone.
        ):  # End of the test.
            continue  # Try the next one.
        logger.info(
            "Duplicate detected: %s matches record %d (%s)",
            document_url,
            owner["document_id"],
            owner["normalized_filename"],
        )  # Report it.
        save_document(  # Record this link as a duplicate, which also logs it.
            connection,  # Open database.
            document_url,  # Skipped link.
            DownloadStatus.SKIPPED_DUPLICATE,  # Duplicate state.
            expand_url(owner["resolved_pdf_url"]),  # Point to the stored copy.
            error_message=f"duplicate of {owner['normalized_filename']}",  # Name the stored copy.
        )  # End of the write.
        return True  # A copy exists.
    return False  # No copy exists.


def classify_non_pdf_url(url):  # Rejects obvious non-PDF links without a request.
    path = urlsplit(url).path.lower()  # Path in lower case.
    last = path.rstrip("/").split("/")[-1]  # Last part of the path.
    if "." in last and not last.endswith(".pdf"):  # Does it have another extension?
        return (
            mimetypes.guess_type(last)[0] or f"extension:{last.rsplit('.', 1)[-1]}"
        )  # Report the file type.
    if not (
        path.startswith(PDF_URL_PATH_PREFIXES) or path.endswith(".pdf")
    ):  # Is the path outside the PDF locations?
        return mimetypes.guess_type(path)[0] or "non-pdf-path"  # Report that.
    return None  # It may be a PDF.


# ----------------------------------------------------------------------------
# Downloads
# ----------------------------------------------------------------------------
def check_status(status, url):  # Turns bad web status codes into errors.
    if status >= 400:  # Any error code.
        logger.warning(
            "PDF download returned HTTP %d for URL: %s", status, url
        )  # Report it.
    if status == 401:  # Login required?
        raise SkipDocument("authentication required (HTTP 401)")  # Skip the document.
    if status in (404, 410):  # Removed?
        raise SkipDocument(f"removed (HTTP {status})")  # Skip the document.
    if status >= 400:  # Other error?
        raise PlaywrightError(f"HTTP {status} for {url}")  # Retry later.


def start_pdf_download(
    page, document_url
):  # Watches for a download, or a redirect that demands login.
    downloads, login_requests = [], []  # Collected downloads and login redirects.

    def watch_download(download):  # Receives download events.
        downloads.append(download)  # Remember the download.

    def watch_request(request):  # Receives request events.
        if (  # Is this a redirect to login?
            request.is_navigation_request()  # Is it a navigation?
            and request.frame.parent_frame is None  # Is it the main page?
            and urlsplit(request.url).hostname
            == LOGIN_HOST  # Is it going to the login portal?
        ):  # End of the test.
            login_requests.append(request.url)  # Remember it.

    page.on("download", watch_download)  # Listen for downloads.
    page.on("request", watch_request)  # Listen for requests.
    try:  # Listeners are always removed afterwards.
        logger.info(
            "Initiating PDF download: %s (start timeout %d seconds)",
            document_url,
            DOWNLOAD_START_TIMEOUT_SECONDS,
        )  # Report the request.
        response = None  # No response yet.
        try:  # A download makes navigation raise an error.
            response = page.goto(document_url, wait_until="commit")  # Open the link.
        except PlaywrightError as error:  # Navigation error.
            if not login_requests and not re.search(
                "Download is starting|interrupted by another", str(error)
            ):  # Is it unexpected?
                raise  # Pass it on.
        if response is not None and not login_requests:  # Did a normal response arrive?
            check_status(response.status, document_url)  # Check its status.
            content_type = (
                response.headers.get("content-type") or ""
            ).lower()  # Read its content type.
            if "text/html" in content_type:  # Is it a web page?
                raise SkipDocument(
                    f"not a PDF (content-type: {content_type})"
                )  # Skip it.
        deadline = (
            time.monotonic() + DOWNLOAD_START_TIMEOUT_SECONDS
        )  # Latest time to wait.
        while (
            not downloads and not login_requests
        ):  # Wait for a download or login redirect.
            if time.monotonic() > deadline:  # Too long?
                raise PlaywrightTimeoutError(
                    f"No download from {document_url}"
                )  # Raise a timeout.
            page.wait_for_timeout(200)  # Let events arrive.
        if login_requests:  # Was login demanded?
            raise SkipDocument(
                "authentication required (redirected to login.ti.com)"
            )  # Skip the document.
        return downloads[0]  # Return the download.
    finally:  # Always clean up.
        page.remove_listener(
            "download", watch_download
        )  # Stop listening for downloads.
        page.remove_listener("request", watch_request)  # Stop listening for requests.


def strip_query(url):  # Removes query and fragment from an address.
    parts = urlsplit(url)  # Split the address.
    return urlunsplit(
        (parts.scheme, parts.netloc, parts.path, "", "")
    )  # Rebuild it without them.


def check_redirect_target(
    page, document_url
):  # Follows redirects without fetching the file, so a known target is never downloaded.
    current = document_url  # Address being examined.
    for _ in range(5):  # A short redirect chain at most.
        try:  # This is only a saving, so failures are not fatal.
            response = page.context.request.head(
                current, max_redirects=0, timeout=OPTIONAL_DROPDOWN_TIMEOUT_MILLISECONDS
            )  # Headers only.
            location = (
                response.headers.get("location")
                if 300 <= response.status < 400
                else None
            )  # Next address.
            response.dispose()  # Free the response.
        except PlaywrightError as error:  # The check is not supported or failed.
            logger.debug(
                "Redirect check failed for %s: %s", current, error
            )  # Record it.
            return  # Download normally.
        if not location:  # End of the chain.
            return  # Nothing matched.
        current = urljoin(current, location)  # Follow it.
        path = urlsplit(current).path.lower()  # Where it points.
        if path.endswith(".pdf") or path.startswith(
            PDF_URL_PATH_PREFIXES
        ):  # A document address?
            existing = local_file_for([current])  # Is it already here?
            if existing is not None:  # Yes.
                raise LocalFileExists(
                    strip_query(current), existing
                )  # Skip the download.


def download_pdf(
    page, document_url
):  # Downloads one address and returns its final address and bytes.
    if (
        urlsplit(page.url).path != urlsplit(START_PAGE_URL).path
    ):  # Is it away from the search page?
        page.goto(START_PAGE_URL, wait_until="domcontentloaded")  # Go back to it.
    check_redirect_target(
        page, document_url
    )  # Stop early if it leads to a file already here.
    try:  # The browser may not start a download.
        download = start_pdf_download(page, document_url)  # Try the normal download.
    except PlaywrightTimeoutError as error:  # No download appeared.
        logger.warning(
            "No browser download for %s (%s); trying a direct request",
            document_url,
            error,
        )  # Report the fallback.
        response = page.context.request.get(
            document_url, timeout=PAGE_TIMEOUT_MILLISECONDS, max_redirects=20
        )  # Direct request.
        try:  # Always free the response.
            check_status(response.status, document_url)  # Check the status.
            if (
                urlsplit(response.url).hostname == LOGIN_HOST
            ):  # Did it reach the login portal?
                raise SkipDocument(
                    "authentication required (redirected to login.ti.com)"
                )  # Skip it.
            final_url = strip_query(response.url)  # Final address.
            existing = local_file_for([final_url])  # Is the target already on disk?
            if existing is not None:  # Do not read the body.
                raise LocalFileExists(final_url, existing)  # Skip the download.
            data = response.body()  # Read the bytes.
        finally:  # Always clean up.
            response.dispose()  # Free the memory.
    else:  # A download started.
        try:  # The temporary copy is always removed.
            suggested = (
                download.suggested_filename or ""
            ).lower()  # File name offered by the server.
            if suggested and not suggested.endswith(".pdf"):  # Is it another file type?
                raise SkipDocument(f"not a PDF ({suggested})")  # Skip it.
            final_url = strip_query(download.url)  # Final address.
            existing = local_file_for([final_url])  # Is the target already on disk?
            if existing is not None:  # Cancel instead of saving.
                raise LocalFileExists(final_url, existing)  # Skip the download.
            with tempfile.TemporaryDirectory(
                prefix="ti_pdf_"
            ) as directory:  # Create a temporary folder.
                path = Path(directory) / "download.pdf"  # Temporary file.
                download.save_as(path)  # Save the download.
                data = path.read_bytes()  # Read its bytes.
        finally:  # Always clean up.
            try:  # Cleanup may fail.
                download.cancel()  # Cancel the download.
                download.delete()  # Delete the temporary file.
            except Exception:  # Cleanup failed.
                logger.debug(
                    "Could not remove the temporary download for %s",
                    document_url,
                    exc_info=True,
                )  # Record it only.
    if not data:  # Is it empty?
        raise PlaywrightError(f"Empty response for {document_url}")  # Retry later.
    if not data.startswith(b"%PDF-"):  # Is it something else?
        raise SkipDocument("not a PDF (unexpected content)")  # Skip it.
    if not is_valid_pdf_bytes(data):  # Is it incomplete?
        raise PlaywrightError(f"Truncated PDF for {document_url}")  # Retry.
    logger.info(
        "PDF download successful: %s (%d bytes) from %s",
        build_normalized_filename(final_url),
        len(data),
        final_url,
    )  # Report success.
    return final_url, data  # Good PDF.


def fetch_document(
    connection, page, document_url
):  # Makes one download attempt for a catalog link.
    final_url, data = download_pdf(page, document_url)  # Get the newest copy.
    if link_to_stored_copy(
        connection, document_url, [name_stem(final_url)], final_url
    ):  # Already referenced by another link?
        return DownloadStatus.SKIPPED_DUPLICATE  # Recorded as duplicate.
    return store_pdf(connection, document_url, final_url, data)  # New, so save it.


def is_already_handled(
    connection, row
):  # Decides from local data whether to skip a link.
    if row is None:  # Unknown link?
        return False  # Process it.
    status = row["download_status"]  # Its stored state.
    if status == DownloadStatus.SKIPPED_NON_PDF:  # Recorded as not a PDF?
        return True  # No need to check it again.
    if status == DownloadStatus.SKIPPED_UNAVAILABLE:  # Restricted or removed?
        return not is_older_than(
            row["updated_at"], REFRESH_AFTER_DAYS
        )  # Retry only after the refresh period.
    if status == DownloadStatus.DOWNLOADED:  # Downloaded?
        return has_stored_file(row)  # The referenced file must exist.
    if status == DownloadStatus.SKIPPED_DUPLICATE:  # Duplicate?
        if row["resolved_pdf_url"] and local_copy_exists_for_url(
            expand_url(row["resolved_pdf_url"])
        ):  # The file (or a newer revision) is in PDFs/.
            return True  # Nothing to fetch.
        owners = connection.execute(  # Find the original.
            "SELECT * FROM documents WHERE resolved_pdf_url = ? AND download_status = ?",  # Rows with the same address.
            (
                row["resolved_pdf_url"],
                DownloadStatus.DOWNLOADED,
            ),  # Only downloaded ones.
        ).fetchall()  # Take every match.
        return any(
            has_stored_file(owner) for owner in owners
        )  # The original's file must still exist.
    return False  # Otherwise process it.


def process_document(
    session, connection, document_url, run_state
):  # Handles one link, using local data first.
    row = find_document(
        connection, "extracted_url", compact_url(document_url)
    )  # Existing record.
    if classify_non_pdf_url(document_url) is None:  # Could it be a PDF?
        existing = local_file_for(
            candidate_keys(document_url, row)
        )  # Look on disk before anything else.
        if existing is not None:  # Already there?
            logger.info(
                "Skipping download: %s already exists locally for %s. Existing file remains unchanged",
                existing.name,
                document_url,
            )  # Report it.
            run_state["local_skips"] += 1  # Count it.
            return DownloadStatus.DOWNLOADED  # No request and no database update.
    handled = is_already_handled(connection, row)  # Is it finished?
    if (
        handled and row["download_status"] != DownloadStatus.SKIPPED_UNAVAILABLE
    ):  # Unavailable links may now be on disk.
        log_recorded_skip(row)  # Log it if it was a skip.
        return DownloadStatus(row["download_status"])  # Return the stored state.

    non_pdf_type = classify_non_pdf_url(document_url)  # Check the address type.
    if non_pdf_type is not None:  # Not a PDF?
        save_document(
            connection,
            document_url,
            DownloadStatus.SKIPPED_NON_PDF,
            content_type=non_pdf_type,
        )  # Record and log it.
        return DownloadStatus.SKIPPED_NON_PDF  # Skipped without a request.

    keys = candidate_keys(document_url, row)  # Names to search for.
    if link_to_stored_copy(connection, document_url, keys):  # Is it in the database?
        run_state["consecutive_failures"] = 0  # Reset the failure streak.
        return DownloadStatus.SKIPPED_DUPLICATE  # Duplicate.
    if handled:  # Unavailable and no stored copy?
        log_recorded_skip(row)  # Log the earlier skip.
        return DownloadStatus(row["download_status"])  # Keep the stored state.
    if document_url in run_state["failed_urls"]:  # Already failed during this run?
        return DownloadStatus.FAILED  # Do not request it again.

    logger.info(
        "Local file missing: %s.pdf. Preparing to download from %s",
        name_stem(document_url),
        document_url,
    )  # Report it.
    error_message = ""  # Last error text.
    for attempt_number in range(1, MAXIMUM_ATTEMPTS + 1):  # Limited number of attempts.
        try:  # An attempt may fail.
            time.sleep(PAUSE_BETWEEN_DOCUMENTS_SECONDS)  # Be gentle with the website.
            page = session.get_page()  # Get the working tab.
            status = fetch_document(
                connection, page, document_url
            )  # Download the document.
            run_state["consecutive_failures"] = 0  # The website is working.
            if status == DownloadStatus.DOWNLOADED:  # Was a PDF saved?
                run_state["network_downloads"] += 1  # Count it.
            return status  # Done.
        except LocalFileExists as found:  # The redirect led to a file already on disk.
            logger.info(
                "Skipping download: %s resolves to %s, which already exists locally. Existing file remains unchanged",
                document_url,
                found.path.name,
            )  # Report it.
            if not has_stored_file(
                row
            ):  # Remember the target so the next run makes no request.
                save_document(
                    connection,
                    document_url,
                    DownloadStatus.SKIPPED_DUPLICATE,
                    found.final_url,
                )  # Record the link.
            run_state["local_skips"] += 1  # Count it.
            run_state["consecutive_failures"] = 0  # The website is working.
            return DownloadStatus.SKIPPED_DUPLICATE  # Nothing downloaded.
        except sqlite3.Error as error:  # Retrying a download cannot fix the database.
            logger.error(
                "Database error while processing %s in %s: %s: %s",
                document_url,
                DATABASE_PATH,
                type(error).__name__,
                error,
            )  # Explain it.
            raise StopScraping(
                "The database could not be written"
            ) from error  # Stop safely.
        except SkipDocument as reason:  # The document cannot be had.
            status = (
                DownloadStatus.SKIPPED_NON_PDF
                if "not a PDF" in str(reason)
                else DownloadStatus.SKIPPED_UNAVAILABLE
            )  # Choose the skip state.
            if has_stored_file(row):  # Is a good copy already stored?
                logger.warning(
                    "Keeping the stored copy of %s; the new request failed: %s",
                    document_url,
                    reason,
                )  # Do not overwrite it.
                return DownloadStatus.DOWNLOADED  # Still saved.
            save_document(
                connection, document_url, status, error_message=str(reason)
            )  # Record and log it.
            run_state["consecutive_failures"] = 0  # Not counted as a failure.
            return status  # Done.
        except StopScraping:  # Deliberate stop.
            raise  # Do not retry.
        except Exception as error:  # Any other failure.
            error_message = str(error)  # Keep its text.
            recover(session, attempt_number, error)  # Repair and retry.

    run_state["failed_urls"].add(document_url)  # Remember the failed link.
    run_state["failures"] += 1  # Count the failure.
    run_state["consecutive_failures"] += 1  # Extend the failure streak.
    if not has_stored_file(row):  # Never overwrite a good stored copy.
        save_document(
            connection, document_url, DownloadStatus.FAILED, error_message=error_message
        )  # Record the failure.
    logger.error(
        "Download failed after %d attempts for %s: %s",
        MAXIMUM_ATTEMPTS,
        document_url,
        error_message,
    )  # Report it.
    if (
        run_state["consecutive_failures"] >= MAXIMUM_CONSECUTIVE_FAILURES
    ):  # Too many in a row?
        raise StopScraping(
            f"{MAXIMUM_CONSECUTIVE_FAILURES} documents failed in a row"
        )  # Stop the run.
    return DownloadStatus.FAILED  # Failed.


# ----------------------------------------------------------------------------
# Catalog
# ----------------------------------------------------------------------------
def read_options(
    page, selector, timeout=PAGE_TIMEOUT_MILLISECONDS
):  # Reads the choices of a dropdown.
    page.wait_for_function(  # Wait for real choices.
        "selector => { const list = document.querySelector(selector); "  # Find the dropdown in the page.
        "return list && !list.disabled && list.options.length > 1; }",  # It must be enabled and filled.
        arg=selector,  # Selector passed to the page.
        timeout=timeout,  # Time limit.
    )  # End of the wait.
    options = page.evaluate(  # Collect the choices.
        "selector => [...document.querySelector(selector).options].filter(option => !option.disabled)"  # Enabled choices.
        ".map(option => [option.value, option.textContent.trim()])",  # Take each value and label.
        selector,  # Selector passed to the page.
    )  # End of the collection.
    return [
        (value, name) for value, name in options if value.isdigit()
    ]  # Keep numeric choices only.


def choose_option(page, selector, value):  # Selects a dropdown value.
    dropdown = page.locator(selector).first  # Find the dropdown.
    if dropdown.is_visible():  # Is it visible?
        dropdown.select_option(value=value)  # Select normally.
    else:  # It is hidden.
        dropdown.evaluate(  # Set it with page code.
            "(list, value) => { list.value = value; list.dispatchEvent(new Event('change', {bubbles: true})); }",  # Set the value and announce the change.
            value,  # Value to set.
        )  # End of the call.
    try:  # Dependent lists may still load.
        page.wait_for_load_state(
            "networkidle", timeout=10_000
        )  # Wait for the network to be quiet.
    except PlaywrightTimeoutError:  # It stayed busy.
        logger.debug(
            "Page still busy after choosing %s in %s; continuing", value, selector
        )  # Continue anyway.


def read_dropdown(
    session, root_family_id, selector=TYPE_SELECTOR, document_category_id=None
):  # Reads a dropdown from the website.
    for attempt_number in range(1, MAXIMUM_ATTEMPTS + 1):  # Limited number of attempts.
        try:  # An attempt may fail.
            page = session.get_page()  # Get the working tab.
            if (
                urlsplit(page.url).path != urlsplit(START_PAGE_URL).path
            ):  # Is it away from the search page?
                page.goto(START_PAGE_URL, wait_until="domcontentloaded")  # Go there.
            if root_family_id is None:  # Are product groups wanted?
                return read_options(page, GROUP_SELECTOR)  # Return them.
            read_options(page, GROUP_SELECTOR)  # Wait for the form.
            choose_option(page, GROUP_SELECTOR, root_family_id)  # Choose the group.
            if selector == TYPE_SELECTOR:  # Are document types wanted?
                return read_options(page, selector)  # Return them.
            try:  # Sub-families may not exist.
                if document_category_id is not None:  # Is a document type known?
                    read_options(
                        page, TYPE_SELECTOR, OPTIONAL_DROPDOWN_TIMEOUT_MILLISECONDS
                    )  # Wait for the type list.
                    choose_option(
                        page, TYPE_SELECTOR, document_category_id
                    )  # Choose the type.
                return read_options(
                    page, selector, OPTIONAL_DROPDOWN_TIMEOUT_MILLISECONDS
                )  # Return the sub-families.
            except PlaywrightTimeoutError:  # No list appeared.
                logger.warning(
                    "No sub-family dropdown appeared for product group %s",
                    root_family_id,
                )  # Report it.
                return []  # Return nothing.
        except StopScraping:  # Deliberate stop.
            raise  # Do not retry.
        except Exception as error:  # Any other failure.
            recover(session, attempt_number, error)  # Repair and retry.
    return []  # Every attempt failed.


def discover_options(
    session, connection, root_family_id
):  # Gets dropdown choices, using the cache first.
    parent_id = int(root_family_id or 0)  # Zero means the group list.
    cached = connection.execute(
        "SELECT * FROM catalog_options WHERE parent_id = ? ORDER BY position",
        (parent_id,),
    ).fetchall()  # Read the cache.
    old = [
        (str(row["option_id"]), row["option_name"]) for row in cached
    ]  # Cached choices as pairs.
    if cached and not is_older_than(
        cached[0]["discovered_at"], REFRESH_AFTER_DAYS
    ):  # Is the cache recent?
        return old  # Use it without a request.
    logger.info(
        "Reading dropdown choices from TI for parent %d", parent_id
    )  # Report the request.
    options = read_dropdown(session, root_family_id)  # Ask the website.
    if not options:  # Did that fail?
        logger.warning(
            "Could not read choices for parent %d; using %d cached choices",
            parent_id,
            len(old),
        )  # Report it.
        return old  # Old choices are better than none.
    table = (
        "product_groups" if root_family_id is None else "document_types"
    )  # Table that stores the names.
    with transaction(connection):  # Replace the cache as one change.
        connection.execute(
            "DELETE FROM catalog_options WHERE parent_id = ?", (parent_id,)
        )  # Remove the old choices.
        for position, (value, name) in enumerate(options):  # Each new choice.
            connection.execute(  # Add it to the cache.
                "INSERT INTO catalog_options VALUES (?, ?, ?, ?, ?)",  # Insert statement.
                (parent_id, value, name, position, int(time.time())),  # Its values.
            )  # End of the insert.
            connection.execute(  # Save its name.
                f"INSERT INTO {table} VALUES (?, ?) ON CONFLICT DO UPDATE SET "  # Insert or update.
                f"{table[:-1]}_name = excluded.{table[:-1]}_name",  # Name column to update.
                (value, name),  # Its values.
            )  # End of the statement.
    return options  # Return the new choices.


def ensure_literature_count_all(url):  # Makes an address request all results.
    parts = urlsplit(url)  # Split the address.
    pairs = parse_qsl(parts.query, keep_blank_values=True)  # Read the parameters.
    query = [
        (key, value) for key, value in pairs if key.lower() != "litcount"
    ]  # Drop any old count setting.
    query.append(("litCount", "all"))  # Ask for all results.
    return urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment)
    )  # Rebuild the address.


def open_results(page, url):  # Opens and validates a results page.
    response = page.goto(url, wait_until="domcontentloaded")  # Load it.
    if response is not None and response.status >= 400:  # Was there a web error?
        raise PlaywrightError(f"HTTP {response.status} for results page")  # Raise it.
    page.wait_for_load_state("load")  # Finish loading.
    if (
        "/results" not in page.url or "access denied" in page.title().lower()
    ):  # Is this the wrong page?
        raise PlaywrightError(f"Unexpected results page: {page.url}")  # Raise an error.


def load_results(
    session, connection, root_family_id, family_id, document_category_id
):  # Waits until the list stops growing before reading it.
    page = session.get_page()  # Get the working tab.
    url = RESULTS_URL_TEMPLATE.format(
        root_family_id, document_category_id, family_id
    )  # Build the search address.
    logger.info(
        "Searching group %s, family %s, type %s: %s",
        root_family_id,
        family_id,
        document_category_id,
        url,
    )  # Report it.
    open_results(page, url)  # Open it.

    view_all = page.locator(
        'a[href*="viewAllResults"]'
    ).first  # Find the View All link.
    if view_all.count():  # Does it exist?
        match = re.search(  # Extract the address from its script.
            r"""viewAllResults\(\s*(['"])(.*?)\1\s*\)""",  # Pattern for the call.
            view_all.get_attribute("href") or "",  # Text of the link.
            re.IGNORECASE | re.DOTALL,  # Ignore case and span lines.
        )  # End of the search.
        if match:  # Was an address found?
            full = ensure_literature_count_all(
                urljoin(page.url, html.unescape(match.group(2)).strip())
            )  # Make it complete.
            if full != page.url:  # Is it a different page?
                open_results(page, full)  # Open it.

    links = page.locator('a[href*="/lit/"]')  # Document links on the page.
    try:  # Links appear after loading.
        links.first.wait_for(
            state="attached", timeout=FIRST_RESULT_TIMEOUT_MILLISECONDS
        )  # Wait for the first one.
    except PlaywrightTimeoutError:  # None appeared.
        logger.info(
            "No document links after %d ms on %s; checking the result counter",
            FIRST_RESULT_TIMEOUT_MILLISECONDS,
            page.url,
        )  # Report it.
    deadline = time.monotonic() + MAXIMUM_TIMEOUT_SECONDS  # Latest time to wait.
    previous, unchanged = -1, 0  # Previous count and stable checks.
    while unchanged < 3:  # Wait for three unchanged checks.
        if time.monotonic() > deadline:  # Too long?
            raise PlaywrightTimeoutError(
                "Results list never stopped changing"
            )  # Raise a timeout.
        current = links.count()  # Count the links.
        unchanged = unchanged + 1 if current == previous else 0  # Count stable checks.
        previous = current  # Remember the count.
        page.wait_for_timeout(1_000)  # Wait one second.

    targets = links.evaluate_all(
        "items => items.map(item => item.getAttribute('href'))"
    )  # Read every link target.
    counts = re.search(
        r"Showing\s+([\d,]+)\s+of\s+([\d,]+)\s+results",
        page.locator("body").inner_text(),
        re.IGNORECASE,
    )  # Find TI's result counter.
    total = (
        int(counts.group(2).replace(",", "")) if counts else len(targets)
    )  # Total according to TI.

    urls = {}  # Ordered set of addresses.
    for target in filter(None, targets):  # Each non-empty target.
        try:  # A link may be malformed.
            full_url = urljoin(page.url, target.strip())  # Make it absolute.
            address = urlsplit(full_url)  # Split it.
            host = (address.hostname or "").lower()  # Its host name.
        except ValueError:  # Invalid address.
            save_document(
                connection,
                target,
                DownloadStatus.SKIPPED_NON_PDF,
                error_message="malformed link",
            )  # Record and log it.
            continue  # Skip it.
        if not (
            (host == "ti.com" or host.endswith(".ti.com"))
            and address.path.startswith("/lit/")
        ):  # Not a TI literature link?
            save_document(
                connection,
                full_url,
                DownloadStatus.SKIPPED_NON_PDF,
                error_message="not a TI /lit/ link",
            )  # Record and log it.
            continue  # Skip it.
        path = address.path.lower()  # Path in lower case.
        is_pdf = path.startswith("/lit/pdf/") or path.endswith(
            ".pdf"
        )  # Is it a direct PDF path?
        query = "" if is_pdf else address.query  # Drop the query for direct PDFs.
        urls[urlunsplit(("https", address.netloc, address.path, query, ""))] = (
            None  # Store a clean address.
        )

    missing = max(0, total - len(urls))  # Results not collected.
    if not counts and len(urls) >= LIKELY_RESULT_CAP:  # No counter but a full page?
        missing = 1  # Assume some are missing.
    logger.info(
        "Search of group %s, type %s found %d links (TI reports %d)",
        root_family_id,
        document_category_id,
        len(urls),
        total,
    )  # Report the numbers.
    return list(urls), len(urls) + missing  # Return links and the adjusted total.


def collect_links(
    session, connection, root_family_id, document_category_id, run_state
):  # TI caps long lists, so split by sub-family when results are missing.
    urls, total = load_results(
        session, connection, root_family_id, root_family_id, document_category_id
    )  # Search the whole group.
    if total <= len(urls):  # Is the list complete?
        return urls  # Done.
    found = dict.fromkeys(urls)  # Keep unique links in order.
    families = read_dropdown(
        session, root_family_id, FAMILY_SELECTOR, document_category_id
    )  # List the sub-families.
    for family_id, family_name in families:  # Search each sub-family.
        if family_id == root_family_id:  # Is this the group itself?
            continue  # Already searched.
        try:  # One failure must not stop the others.
            more = load_results(
                session, connection, root_family_id, family_id, document_category_id
            )[
                0
            ]  # Links from this sub-family.
            found.update(dict.fromkeys(more))  # Add new links.
        except StopScraping:  # Deliberate stop.
            raise  # Pass it on.
        except Exception as error:  # Any other failure.
            logger.warning(
                "Search of sub-family %s (%s) in group %s, type %s failed: %s: %s",
                family_name,
                family_id,
                root_family_id,
                document_category_id,
                type(error).__name__,
                error,
            )  # Report it.
            run_state["incomplete"].append(
                f"group {root_family_id}, type {document_category_id}: sub-family {family_name} failed"
            )  # Remember the gap.
    if len(found) < total:  # Are results still missing?
        run_state["incomplete"].append(
            f"group {root_family_id}, type {document_category_id}: found {len(found)} of {total}"
        )  # Remember that.
    return list(found)  # Return all links.


def process_combination(
    session, connection, root_family_id, document_category_id, run_state
):  # Checkpoints the link list so an interrupted run resumes.
    previous = connection.execute(  # Read its progress.
        "SELECT * FROM combination_runs WHERE root_family_id = ? AND doc_category_id = ?",  # Query for the pair.
        (root_family_id, document_category_id),  # Values for the query.
    ).fetchone()  # Take the row.
    empty = (
        previous is not None and previous["status"] == CombinationStatus.EMPTY
    )  # Was it empty last time?
    days = (
        EMPTY_REFRESH_AFTER_DAYS if empty else REFRESH_AFTER_DAYS
    )  # Empty results expire sooner.
    recent = previous is not None and not is_older_than(
        previous["last_updated_at"], days
    )  # Is the search recent?
    if recent and previous["status"] in (
        CombinationStatus.COMPLETED,
        CombinationStatus.EMPTY,
    ):  # Is it recent and finished?
        logger.info(
            "Skipping group %s, type %s: searched recently with status %s",
            root_family_id,
            document_category_id,
            CombinationStatus(previous["status"]).name,
        )  # Report it.
        return  # Nothing to do.

    incomplete = False  # Assume the search is complete.
    if recent and previous["total_links_found"]:  # Can stored links be resumed?
        rows = connection.execute(  # Load them.
            "SELECT extracted_url FROM documents JOIN document_categories_map USING (document_id) "  # Join links to searches.
            "WHERE root_family_id = ? AND doc_category_id = ? ORDER BY document_id",  # Filter by this pair.
            (root_family_id, document_category_id),  # Values for the query.
        )  # End of the query.
        urls = [
            expand_url(row["extracted_url"]) for row in rows
        ]  # Restore full addresses.
        searched_at = previous["last_updated_at"]  # Keep the original search time.
    else:  # A new search is needed.
        before = len(run_state["incomplete"])  # Count of earlier gaps.
        for attempt_number in range(
            1, MAXIMUM_ATTEMPTS + 1
        ):  # Limited number of attempts.
            try:  # Searching may fail.
                urls = collect_links(
                    session, connection, root_family_id, document_category_id, run_state
                )  # Collect the links.
                break  # Success.
            except StopScraping:  # Deliberate stop.
                raise  # Pass it on.
            except Exception as error:  # Any other failure.
                recover(session, attempt_number, error)  # Repair and retry.
        else:  # Every attempt failed.
            run_state["failures"] += 1  # Count the failure.
            run_state["consecutive_failures"] += 1  # Extend the streak.
            logger.error(
                "Search failed after %d attempts for group %s, type %s; it will be retried next run",
                MAXIMUM_ATTEMPTS,
                root_family_id,
                document_category_id,
            )  # Explain it.
            if (
                run_state["consecutive_failures"] >= MAXIMUM_CONSECUTIVE_FAILURES
            ):  # Too many in a row?
                raise StopScraping(
                    "Searches and downloads keep failing"
                )  # Stop the run.
            return  # Try this pair next run.
        searched_at = int(time.time())  # Time of this search.
        incomplete = (
            len(run_state["incomplete"]) > before
        )  # Did this search leave gaps?
        with transaction(connection):  # Save the list as one change.
            for url in urls:  # Each link.
                connection.execute(  # Add it if new.
                    "INSERT OR IGNORE INTO documents (extracted_url, download_status, updated_at) VALUES (?, ?, ?)",  # Insert statement.
                    (
                        compact_url(url),
                        DownloadStatus.DISCOVERED,
                        searched_at,
                    ),  # Its values.
                )  # End of the insert.
                connection.execute(  # Record where it appeared.
                    "INSERT OR IGNORE INTO document_categories_map "  # Add the mapping once.
                    "SELECT document_id, ?, ? FROM documents WHERE extracted_url = ?",  # Find its row number.
                    (
                        root_family_id,
                        document_category_id,
                        compact_url(url),
                    ),  # Its values.
                )  # End of the insert.
            save_combination(
                connection,
                root_family_id,
                document_category_id,
                CombinationStatus.IN_PROGRESS,
                len(urls),
                searched_at,
            )  # Save a checkpoint.

    failed = False  # No failures yet.
    for number, url in enumerate(urls, start=1):  # Each link with its number.
        logger.info(
            "Group %s, type %s: processing document %d of %d: %s",
            root_family_id,
            document_category_id,
            number,
            len(urls),
            url,
        )  # Report progress.
        if (
            process_document(session, connection, url, run_state)
            == DownloadStatus.FAILED
        ):  # Did it fail?
            failed = True  # Remember that.
    if failed or incomplete:  # Is anything unfinished?
        status = CombinationStatus.FAILED  # Mark for retry.
    else:  # Otherwise it is finished.
        status = (
            CombinationStatus.COMPLETED if urls else CombinationStatus.EMPTY
        )  # Completed or empty.
    saved_at = (
        0 if incomplete else searched_at
    )  # An incomplete search is repeated next run.
    save_combination(
        connection, root_family_id, document_category_id, status, len(urls), saved_at
    )  # Record the result.
    logger.info(
        "Finished group %s, type %s with status %s (%d links)",
        root_family_id,
        document_category_id,
        status.name,
        len(urls),
    )  # Report it.


def run_catalog(session, connection, run_state):  # Walks every group and type.
    groups = discover_options(session, connection, None)  # Get product groups.
    if not groups:  # None available?
        raise StopScraping("Could not read the product group list")  # Stop the run.
    for number, (root_family_id, group_name) in enumerate(
        groups, start=1
    ):  # Each group.
        logger.info(
            "Starting product group %d of %d: %s (id %s)",
            number,
            len(groups),
            group_name,
            root_family_id,
        )  # Report progress.
        types = discover_options(
            session, connection, root_family_id
        )  # Get its document types.
        if not types:  # None available?
            logger.error(
                "No document types could be read for group %s (id %s)",
                group_name,
                root_family_id,
            )  # Explain it.
            run_state["failures"] += 1  # Count a failure.
        for document_category_id, type_name in types:  # Each type.
            logger.info(
                "Starting document type %s (id %s) in group %s",
                type_name,
                document_category_id,
                group_name,
            )  # Report it.
            try:  # One pair must not stop the rest.
                process_combination(
                    session, connection, root_family_id, document_category_id, run_state
                )  # Process the pair.
            except StopScraping:  # Deliberate stop.
                raise  # Pass it on.
            except Exception:  # Unexpected error.
                logger.exception(
                    "Unexpected failure in group %s (%s), type %s (%s)",
                    group_name,
                    root_family_id,
                    type_name,
                    document_category_id,
                )  # Log the details.
                run_state["failures"] += 1  # Count a failure.


# ----------------------------------------------------------------------------
# Product catalog phase (runs after the techdoc search has finished)
# ----------------------------------------------------------------------------
# Reads the whole grid page in the browser: AG Grid only renders visible rows and columns, so it must be scrolled.
HARVEST_GRID_SCRIPT = """async grid => {
    const pause = () => new Promise(done => setTimeout(done, 120));  // Let AG Grid render after a scroll.
    const rows = new Map();  // Row index -> links found in that row (pinned and scrolling parts merged).
    const anchors = node => {  // Every link below a node, including open shadow roots.
        const found = [...node.querySelectorAll('a[href]')];
        for (const child of node.querySelectorAll('*')) if (child.shadowRoot) found.push(...anchors(child.shadowRoot));
        return found;
    };
    const harvest = () => {  // Record what is rendered now.
        for (const row of grid.querySelectorAll('.ag-row[row-index]')) {
            const key = row.getAttribute('row-index');
            if (!rows.has(key)) rows.set(key, new Set());
            for (const link of anchors(row)) rows.get(key).add(link.href);
        }
    };
    const vertical = grid.querySelector('.ag-body-viewport');
    const horizontal = grid.querySelector('.ag-body-horizontal-scroll-viewport') || grid.querySelector('.ag-center-cols-viewport');
    const sweep = async () => {  // All columns for the rows currently rendered.
        const step = Math.max(200, horizontal ? horizontal.clientWidth * 0.8 : 200);
        const width = horizontal ? horizontal.scrollWidth : 0;
        for (let x = 0; x <= width; x += step) {
            if (horizontal) horizontal.scrollLeft = x;
            await pause();
            harvest();
        }
    };
    if (vertical) vertical.scrollTop = 0;
    let previous = -1, unchanged = 0;
    for (let turn = 0; turn < 500 && unchanged < 3; turn++) {  // Stop after three scrolls with no new rows.
        await sweep();
        unchanged = rows.size === previous ? unchanged + 1 : 0;
        previous = rows.size;
        if (vertical) vertical.scrollTop += Math.max(200, vertical.clientHeight * 0.8);
        const rendered = [...grid.querySelectorAll('.ag-row[row-index]')]
            .sort((a, b) => Number(a.getAttribute('row-index')) - Number(b.getAttribute('row-index')));
        if (rendered.length) rendered[rendered.length - 1].scrollIntoView({block: 'end'});  // Grids that grow with the page.
        await pause();
    }
    return [...rows.values()].map(links => [...links]);
}"""  # End of the harvesting script.

# Reads the paging panel. Generated IDs change, so only their stable endings are used.
PAGING_STATE_SCRIPT = """grid => {
    const number = suffix => {
        const node = grid.querySelector(`.ag-paging-panel [id$="${suffix}"]`);
        const digits = node ? node.textContent.replace(/[^0-9]/g, '') : '';
        return digits ? Number(digits) : null;
    };
    return {page: number('-start-page-number'), pages: number('-of-page-number'),
            first: number('-first-row'), last: number('-last-row'), records: number('-row-count')};
}"""  # End of the paging script.


def discover_product_categories(
    page, connection
):  # Reads the "Browse by category" list and saves it.
    logger.info(
        "Opening the product category index: %s", PRODUCT_INDEX_URL
    )  # Report it.
    page.goto(PRODUCT_INDEX_URL, wait_until="domcontentloaded")  # Open the index.
    links = page.locator(
        '.trackingCtaLinkList a[href*="/product-category/"]'
    )  # The category list from TI's markup.
    links.first.wait_for(
        state="attached", timeout=PAGE_TIMEOUT_MILLISECONDS
    )  # Wait until it is rendered.
    found = links.evaluate_all(
        "items => items.map(item => [item.href, item.textContent.replace(/\\s+/g, ' ').trim()])"
    )  # Address and name.
    categories = {}  # Unique categories in page order.
    for href, name in found:  # Each link.
        url = strip_query(href).rstrip("/")  # Canonical address.
        if re.search(r"/product-category/[^/]+$", url) and not url.endswith(
            "/new-products"
        ):  # A top-level category?
            categories.setdefault(url, name)  # Ignore repeats.
    if not categories:  # Did the page change?
        raise PlaywrightError(
            f"No product categories found on {PRODUCT_INDEX_URL}"
        )  # Retry or stop.
    with transaction(connection):  # Save together.
        for url, name in categories.items():  # Each category.
            logger.info("Discovered category: %s (%s)", name, url)  # Report it.
            connection.execute(
                "INSERT OR IGNORE INTO product_categories (category_url, category_name) VALUES (?, ?)",
                (url, name),
            )  # Keep progress of known ones.
    return list(categories.items())  # Address and name pairs.


def find_products_url(
    page, category_url
):  # Gets the real "View all products" destination from the category page.
    page.goto(category_url, wait_until="domcontentloaded")  # Open the category.
    button = page.locator(
        'tif-button:has-text("View all products") a, a:has-text("View all products")'
    ).first  # Includes shadow DOM.
    try:  # The button may render late or differently.
        button.wait_for(
            state="attached", timeout=FIRST_RESULT_TIMEOUT_MILLISECONDS
        )  # Wait for it.
        href = button.get_attribute("href")  # Its destination.
    except PlaywrightTimeoutError:  # No button anchor.
        fallback = page.locator(
            f'a[href$="{urlsplit(category_url).path}/products"]'
        ).first  # The navigation menu link.
        if not fallback.count():  # No link at all.
            raise PlaywrightError(
                f"No View all products link on {category_url}"
            )  # Report a failed category.
        href = fallback.get_attribute("href")  # Its destination.
        logger.warning(
            "View all products button not found on %s; using the menu link %s",
            category_url,
            href,
        )  # Report it.
    return urljoin(page.url, href)  # Absolute address.


def read_grid_page(
    page, grid
):  # Extracts the current grid page and checks that every row was seen.
    state = grid.evaluate(PAGING_STATE_SCRIPT)  # Page and row numbers.
    rows = grid.evaluate(HARVEST_GRID_SCRIPT)  # Links per row.
    if not rows:  # Nothing rendered.
        raise PlaywrightError(
            f"Product grid has no rows on {page.url}"
        )  # Incomplete load.
    if (
        state["first"]
        and state["last"]
        and len(rows) < state["last"] - state["first"] + 1
    ):  # Rows missing?
        raise PlaywrightError(
            f"Read only {len(rows)} of {state['last'] - state['first'] + 1} rows on {page.url}"
        )  # Retry the page.
    found = []  # Pairs of address and origin.
    for links in rows:  # Each product row.
        documents, parts = [], []  # Real documents and part pages.
        for link in links:  # Each address in the row.
            parts_of_url = urlsplit(link)  # Split it.
            host = (parts_of_url.hostname or "").lower()  # Host name.
            if host != "ti.com" and not host.endswith(".ti.com"):  # Only TI documents.
                continue  # Skip other sites.
            path = parts_of_url.path  # Path of the link.
            if path.lower().endswith(".pdf") or path.lower().startswith(
                PDF_URL_PATH_PREFIXES
            ):  # A document link?
                documents.append(
                    link.split("#")[0]
                )  # Keep the original, without the fragment.
            part = re.fullmatch(
                r"(?:/[a-z]{2}-[a-z]{2})?/product/([A-Za-z0-9_.-]+)/?", path
            )  # A product page?
            if part:  # Remember the part number.
                parts.append(part.group(1))  # Part name.
        if documents:  # The grid offers documents.
            found.extend((url, "grid") for url in documents)  # Keep them.
        elif parts:  # No document link in this row.
            found.append(
                (f"{STORED_URL_PREFIX}/lit/gpn/{parts[0].lower()}", "derived")
            )  # TI's datasheet address for the part.
    return state, len(rows), found  # Paging, row count and links.


def go_to_next_page(
    page, grid, current
):  # Clicks Next and waits until the grid shows the following page.
    button = grid.locator(
        '.ag-paging-button[aria-label="Next Page"]'
    )  # Stable selector.
    if not button.count() or "ag-disabled" in (
        button.get_attribute("class") or ""
    ):  # Cannot continue.
        raise PlaywrightError(
            f"Next Page is unavailable after page {current} on {page.url}"
        )  # Incomplete category.
    logger.info(
        "Navigating from page %d to page %d", current, current + 1
    )  # Report it.
    button.click()  # Next page.
    page.wait_for_function(  # Wait on the grid's state rather than a fixed delay.
        "([grid, wanted]) => { const label = grid.querySelector('.ag-paging-panel [id$=\"-start-page-number\"]'); "  # Page label.
        "const loading = grid.querySelector('.ag-overlay-loading-center'); "  # Loading overlay.
        "return label && Number(label.textContent.replace(/[^0-9]/g, '')) === wanted "  # The number changed.
        "&& !(loading && loading.offsetParent) && !grid.querySelector('.ag-row .ag-loading') "  # Nothing still loading.
        "&& grid.querySelector('.ag-row'); }",  # Rows are present.
        arg=[grid.element_handle(), current + 1],  # Grid and expected page.
    )  # End of the wait.


def scrape_category(
    session, connection, category_url, name, run_state
):  # Collects every page of one category, resuming where it stopped.
    record = connection.execute(
        "SELECT * FROM product_categories WHERE category_url = ?", (category_url,)
    ).fetchone()  # Saved progress.
    page = session.get_page()  # Single browser tab.
    products_url = find_products_url(page, category_url)  # Real listing address.
    logger.info(
        "Opening View all products for %s: %s", name, products_url
    )  # Report it.
    page.goto(products_url, wait_until="domcontentloaded")  # Open the listing.
    grid = page.locator(".ag-root-wrapper").first  # The product grid.
    grid.locator(".ag-row").first.wait_for(
        state="attached", timeout=PAGE_TIMEOUT_MILLISECONDS
    )  # Wait for rows.
    state = grid.evaluate(PAGING_STATE_SCRIPT)  # Paging information.
    total_pages = state["pages"] or 1  # One page if there is no panel.
    if state["pages"] is None:  # Cannot prove completeness.
        logger.warning(
            "No pagination controls for %s at %s; reading one page and marking the category incomplete",
            name,
            products_url,
        )  # Report it.
    done = (
        record["pages_done"]
        if record["total_records"] == state["records"]
        and record["pages_done"] < total_pages
        else 0
    )  # Resume only an unchanged list.
    current = state["page"] or 1  # Page now shown.
    logger.info(
        "Category %s: %s records on %d pages; resuming after page %d",
        name,
        state["records"],
        total_pages,
        done,
    )  # Report it.
    while True:  # One pass per page.
        if current > done:  # Not yet saved.
            state, row_count, found = read_grid_page(page, grid)  # Extract and verify.
            new = 0  # New unique addresses.
            with transaction(connection):  # Save URLs and progress together.
                for url, origin in found:  # Each address.
                    new += connection.execute(
                        "INSERT OR IGNORE INTO product_pdf_urls (pdf_url, category_url, page_number, origin) VALUES (?, ?, ?, ?)",
                        (url, category_url, current, origin),
                    ).rowcount  # Unique by address.
                connection.execute(
                    "UPDATE product_categories SET pages_done = ?, total_pages = ?, total_records = ? WHERE category_url = ?",
                    (current, total_pages, state["records"], category_url),
                )  # Checkpoint.
            run_state["catalog_pages"] += 1  # Count the page.
            run_state["catalog_duplicates"] += len(found) - new  # Count repeats.
            total = connection.execute(
                "SELECT COUNT(*) FROM product_pdf_urls"
            ).fetchone()[
                0
            ]  # All unique addresses.
            logger.info(
                "Category: %s | Page %d/%d | %d products | %d PDF URLs (%d derived from part numbers) | %d new | %d duplicates ignored | %d unique in total",
                name,
                current,
                total_pages,
                row_count,
                len(found),
                sum(origin == "derived" for _, origin in found),
                new,
                len(found) - new,
                total,
            )  # Page summary.
        if current >= total_pages:  # Last page handled.
            break  # Finished.
        go_to_next_page(page, grid, current)  # Next page.
        current += 1  # Confirmed by the wait.
    if state["pages"] is None:  # Unverified.
        raise PlaywrightError(
            f"Pagination controls missing for {name}"
        )  # Report as incomplete.
    connection.execute(
        "UPDATE product_categories SET completed_at = ? WHERE category_url = ?",
        (int(time.time()), category_url),
    )  # Mark complete.
    logger.info(
        "Category completed: %s, all %d pages processed", name, total_pages
    )  # Report it.


def run_product_catalog(
    session, connection, run_state
):  # Phase 3: collect URLs from every category, then download what is missing.
    logger.info("Starting Texas Instruments product catalog scraping")  # Report it.
    for attempt_number in range(1, MAXIMUM_ATTEMPTS + 1):  # Retry the index.
        try:  # May fail.
            categories = discover_product_categories(
                session.get_page(), connection
            )  # Current list.
            break  # Success.
        except sqlite3.Error:  # Database problems are not retried.
            raise  # Stop.
        except Exception as error:  # Browser or page problem.
            if attempt_number == MAXIMUM_ATTEMPTS:  # Out of attempts.
                logger.error(
                    "Product catalog skipped; category index failed: %s: %s",
                    type(error).__name__,
                    error,
                )  # Explain it.
                run_state["failures"] += 1  # Count it.
                return  # Nothing else to do.
            recover(session, attempt_number, error)  # Repair.
    failed = []  # Categories that did not finish.
    for number, (category_url, name) in enumerate(categories, start=1):  # Sequentially.
        completed = connection.execute(
            "SELECT completed_at FROM product_categories WHERE category_url = ?",
            (category_url,),
        ).fetchone()[
            0
        ]  # Last completion.
        if completed and not is_older_than(
            completed, REFRESH_AFTER_DAYS
        ):  # Still fresh.
            logger.info(
                "Category %d/%d %s: completed recently; not repeating it",
                number,
                len(categories),
                name,
            )  # Report it.
            continue  # Next.
        if completed:  # Old results are refreshed from page one.
            connection.execute(
                "UPDATE product_categories SET completed_at = NULL, pages_done = 0 WHERE category_url = ?",
                (category_url,),
            )  # Reset.
        for attempt_number in range(
            1, MAXIMUM_ATTEMPTS + 1
        ):  # Each retry resumes after the last saved page.
            try:  # May fail.
                logger.info(
                    "Category %d/%d: %s (%s), attempt %d",
                    number,
                    len(categories),
                    name,
                    category_url,
                    attempt_number,
                )  # Report it.
                scrape_category(
                    session, connection, category_url, name, run_state
                )  # All pages.
                break  # Success.
            except sqlite3.Error:  # Database problems are not retried.
                raise  # Stop.
            except StopScraping:  # Deliberate stop.
                raise  # Stop.
            except Exception as error:  # Page or network problem.
                logger.warning(
                    "Category %s failed on attempt %d of %d: %s: %s",
                    name,
                    attempt_number,
                    MAXIMUM_ATTEMPTS,
                    type(error).__name__,
                    error,
                )  # Explain it.
                recover(session, attempt_number, error)  # Repair.
        else:  # All attempts failed.
            failed.append(name)  # Remember it.
            run_state["failures"] += 1  # Count it.
    urls = [
        row[0]
        for row in connection.execute(
            "SELECT pdf_url FROM product_pdf_urls ORDER BY rowid"
        )
    ]  # Everything collected, including earlier runs.
    failed_downloads = 0  # Documents that did not download.
    for number, url in enumerate(
        urls, start=1
    ):  # Local files are checked before any request.
        logger.info(
            "Catalog document %d of %d: %s", number, len(urls), url
        )  # Report progress.
        failed_downloads += (
            process_document(session, connection, url, run_state)
            == DownloadStatus.FAILED
        )  # Download if missing.
    complete = connection.execute(
        "SELECT COUNT(*) FROM product_categories WHERE completed_at IS NOT NULL"
    ).fetchone()[
        0
    ]  # Finished categories.
    logger.info(  # Final summary.
        "Product catalog summary: %d categories discovered, %d complete, %d pages processed this run, %d unique PDF URLs, "  # Counts.
        "%d duplicates ignored, failed categories: %s, failed downloads: %d, results saved in %s (table product_pdf_urls) and %s",  # Outcome.
        len(categories),
        complete,
        run_state["catalog_pages"],
        len(urls),
        run_state["catalog_duplicates"],  # Values.
        ", ".join(failed) or "none",
        failed_downloads,
        DATABASE_PATH,
        LOCAL_PDF_DIRECTORY,  # Values.
    )  # End of the summary.


def request_stop(signal_number, frame):  # Handles a terminate signal.
    raise KeyboardInterrupt  # Treat it like Ctrl+C.


def read_arguments():  # Reads which scraper to run.
    parser = argparse.ArgumentParser(
        description="Download TI.com documentation into PDFs/ and SQLite."
    )  # Help text.
    parser.add_argument(  # The optional scraper name.
        "scraper",
        nargs="?",
        default=None,
        choices=["technical-documents", "product-category"],  # Valid names.
        help="technical-documents runs the techdoc scraper only; product-category runs the product category scraper only; no name runs both",  # Usage text.
    )  # End of the argument.
    return parser.parse_args().scraper or "all"  # Name, or "all" when none is given.


def main():  # Program entry point.
    global ACTIVITY_HANDLER  # Shared with the watchdog helpers.
    scraper = read_arguments()  # Check the arguments before starting anything.
    handler = ActivityHandler()  # Create the console handler.
    ACTIVITY_HANDLER = handler  # Let the 2FA prompt pause the stall watchdog.
    handler.setFormatter(
        RedactingFormatter("%(asctime)s - %(levelname)s - %(funcName)s - %(message)s")
    )  # Attach the redacting formatter.
    logging.basicConfig(
        level=logging.INFO, handlers=[handler], force=True
    )  # Turn on logging.
    logger.info(
        "Starting run: %s", "both scrapers" if scraper == "all" else scraper
    )  # Report what was chosen.
    signal.signal(signal.SIGTERM, request_stop)  # Stop cleanly when terminated.
    threading.Thread(
        target=watch_for_stall, args=(handler,), daemon=True
    ).start()  # Start the stall watchdog.

    run_state = {  # Counters for this run.
        "failures": 0,  # Total failures.
        "consecutive_failures": 0,  # Current failure streak.
        "failed_urls": set(),  # Links that failed.
        "incomplete": [],  # Gaps in search results.
        "local_hits": 0,  # PDFs newly referenced from disk.
        "catalog_pages": 0,  # Product grid pages read.
        "catalog_duplicates": 0,  # Repeated catalog addresses.
        "local_skips": 0,  # Downloads avoided because the file exists.
        "network_downloads": 0,  # PDFs downloaded.
    }  # End of the counters.
    session, connection, exit_code = (
        BrowserSession(),
        None,
        1,
    )  # Browser, database and default exit code.
    try:  # Cleanup is guaranteed.
        connection = open_database()  # Open (and if needed migrate) the database.
        sync_local_folder(
            connection, run_state
        )  # Step 1: bring the local cache in line with PDFs/.
        build_indexes(connection)  # Index the referenced files.
        if scraper in (
            "all",
            "technical-documents",
        ):  # Was the techdoc scraper requested?
            run_catalog(
                session, connection, run_state
            )  # Step 2: search and download missing files.
        if scraper == "product-category":  # Requested on its own.
            run_product_catalog(
                session, connection, run_state
            )  # Step 3: product categories.
        elif scraper == "all":  # Run after the techdoc scraper.
            if run_state["failures"]:  # The first workflow did not fully succeed.
                logger.warning(
                    "Product category scraper not started: the techdoc scraper had %d failures; run again to retry them",
                    run_state["failures"],
                )  # Explain it.
            else:  # Everything before it succeeded.
                run_product_catalog(
                    session, connection, run_state
                )  # Step 3: product categories.
        exit_code = 1 if run_state["failures"] else 0  # Exit code reflects failures.
    except KeyboardInterrupt:  # Stopped by the person or system.
        logger.warning(
            "Run interrupted by the user or system; run the script again to resume"
        )  # Report it.
        exit_code = 130  # Standard interrupt code.
    except StopScraping as error:  # Deliberate stop.
        logger.error("Run stopped: %s", error)  # Report the reason.
    except Exception:  # Unforeseen error.
        logger.exception("Run ended by an unexpected error")  # Log the details.
    finally:  # Always clean up.
        session.close()  # Close the browser.
        if connection is not None:  # Was the database opened?
            connection.close()  # Close it.
        for message in run_state["incomplete"]:  # Each gap in the results.
            logger.warning(
                "Incomplete search results: %s", message
            )  # Remind the person.
        logger.info(  # Print the summary.
            "Run finished: %d failures, %d files newly referenced, %d skipped as already local, %d downloaded, exit code %d",  # Summary layout.
            run_state["failures"],  # Failure count.
            run_state["local_hits"],  # Import count.
            run_state["local_skips"],  # Existing files not downloaded.
            run_state["network_downloads"],  # Download count.
            exit_code,  # Exit code.
        )  # End of the summary.
    sys.exit(exit_code)  # Exit the program.


if __name__ == "__main__":  # Was the file run directly?
    main()  # Start.
