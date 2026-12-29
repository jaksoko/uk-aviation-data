"""Download monthly UK flight punctuality files from the Civil Aviation Authority.

Usage: python scripts/download.py [new | all | YYYYMM]

new     Months not yet saved, plus any corrections to the latest 12 months (default).
all     Any month since January 1995 that is missing.
YYYYMM  A single month, new or corrected.
"""

import csv
import io
import re
import sys
import time
from datetime import date
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

YEAR_PAGE = (
    "https://www.caa.co.uk/data-and-analysis/uk-aviation-market/"
    "flight-punctuality/uk-flight-punctuality-statistics/{year}/"
)
FIRST_YEAR = 1995
LAYOUT_CHANGE = 201801      # first month published in the 26-column layout
RECHECK_MONTHS = 12         # latest months to compare with the published version
MIN_ROW_RATIO = 0.8         # reject a corrected file that loses more rows than this

DATA = Path(__file__).resolve().parent.parent / "data"
OLD_FOLDER = DATA / "1995-2017-old-layout"
NEW_FOLDER = DATA / "2018-onwards-new-layout"
HEADERS = {"User-Agent": "uk-aviation-data (github.com/jaksoko/uk-aviation-data)"}


def layout(month):
    """Return the folder and expected column count for a month."""
    return (OLD_FOLDER, 21) if int(month) < LAYOUT_CHANGE else (NEW_FOLDER, 26)


def saved_file(month):
    """Return the saved file for a month, or None."""
    return next(layout(month)[0].glob(f"{month}*.csv"), None)


def find_months(year):
    """Return {month: (file name, url)} for the arrivals/departures files of a year."""
    page_url = YEAR_PAGE.format(year=year)
    page = requests.get(page_url, headers=HEADERS, timeout=60)
    if page.status_code == 404:
        return {}
    page.raise_for_status()

    months = {}
    for link in BeautifulSoup(page.text, "html.parser").find_all("a", href=True):
        # File names vary by year, e.g. "199501 Full Analysis Arr Dep",
        # "201301FullAnalysisArrDep", "... Full Analysis Arrival Departure".
        text = link.get_text(" ").split("(")[0]
        key = re.sub(r"[^a-z0-9]", "", text.lower())
        match = re.match(r"(\d{6}).*fullanalysis(arrdep|arrivaldeparture)", key)
        if match:
            name = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")
            name = re.sub(r"_csv$", "", name, flags=re.I) + ".csv"
            months[match.group(1)] = (name, urljoin(page_url, link["href"]))
    return months


def count_rows(content, month, columns):
    """Validate a file and return its number of data rows."""
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("cp1252")

    rows = [row for row in csv.reader(io.StringIO(text)) if row]
    if len(rows) < 2:
        raise ValueError("no data")
    header, data = rows[0], rows[1:]
    if len(header) != columns:
        raise ValueError(f"expected {columns} columns, found {len(header)}")
    if any(len(row) != columns for row in data):
        raise ValueError("incomplete rows, the file may be cut off")
    if "reporting_period" not in header:
        raise ValueError("reporting_period column is missing")
    position = header.index("reporting_period")
    periods = {row[position].strip() for row in data}
    if periods != {month}:
        raise ValueError(f"unexpected periods {sorted(periods)[:5]}")
    return len(data)


def download(month, name, url):
    """Download and save one month. Return 'new', 'corrected' or 'unchanged'."""
    folder, columns = layout(month)
    response = requests.get(url, headers=HEADERS, timeout=120)
    response.raise_for_status()
    rows = count_rows(response.content, month, columns)

    existing = saved_file(month)
    if existing is None:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(response.content)
        print(f"New: {name} ({rows:,} rows)")
        return "new"

    current = existing.read_bytes()
    if response.content == current:
        return "unchanged"

    current_rows = count_rows(current, month, columns)
    if rows < current_rows * MIN_ROW_RATIO:
        raise ValueError(f"corrected file has {rows:,} rows, saved file has {current_rows:,}")
    existing.write_bytes(response.content)
    print(f"Corrected: {existing.name} ({current_rows:,} to {rows:,} rows)")
    return "corrected"


def main(choice):
    this_year = date.today().year
    if choice == "new":
        years = [this_year - 1, this_year]
    elif choice == "all":
        years = range(FIRST_YEAR, this_year + 1)
    elif re.fullmatch(r"(19|20)\d{2}(0[1-9]|1[0-2])", choice):
        years = [int(choice[:4])]
    else:
        sys.exit(__doc__)

    available, problems = {}, []
    for year in years:
        try:
            months = find_months(year)
        except requests.RequestException as error:
            problems.append(f"{year}: {error}")
            continue
        if not months and year < this_year:
            problems.append(f"{year}: no files found on the page")
        available.update(months)

    if choice == "new":
        recheck = sorted(available)[-RECHECK_MONTHS:]
    elif choice == "all":
        recheck = []
    else:
        available = {month: value for month, value in available.items() if month == choice}
        recheck = [choice]
        if not available and not problems:
            problems.append(f"{choice}: not published")

    results = {"new": 0, "corrected": 0, "unchanged": 0}
    for month, (name, url) in sorted(available.items()):
        if saved_file(month) and month not in recheck:
            continue
        try:
            results[download(month, name, url)] += 1
        except (requests.RequestException, ValueError) as error:
            problems.append(f"{month}: {error}")
        time.sleep(1)

    print(", ".join(f"{count} {result}" for result, count in results.items()))
    if problems:
        sys.exit("\n".join(["Problems:", *problems]))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "new")
