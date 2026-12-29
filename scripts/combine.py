"""Combine the monthly files into one compressed CSV per layout, for Power BI."""

import csv
import gzip
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEYS = [
    "reporting_period", "reporting_airport", "origin_destination_country",
    "origin_destination", "airline_name", "arrival_departure", "scheduled_charter",
    "number_flights_matched",
]
OUTPUTS = {
    "caa_1995_2017.csv.gz": ("1995-2017-old-layout", KEYS + [
        "early_to_15_mins_late_percent", "flts_16_to_30_mins_late_percent",
        "flts_31_to_60_mins_late_percent", "flts_61_to_180_mins_late_percent",
        "flts_181_to_360_mins_late_percent", "more_than_360_mins_late_percent",
        "average_delay_mins",
    ]),
    "caa_2018_onwards.csv.gz": ("2018-onwards-new-layout", KEYS + [
        "actual_flights_unmatched", "number_flights_cancelled",
        "flights_more_than_15_minutes_early_percent",
        "flights_15_minutes_early_to_1_minute_early_percent",
        "flights_0_to_15_minutes_late_percent",
        "flights_between_16_and_30_minutes_late_percent",
        "flights_between_31_and_60_minutes_late_percent",
        "flights_between_61_and_120_minutes_late_percent",
        "flights_between_121_and_180_minutes_late_percent",
        "flights_between_181_and_360_minutes_late_percent",
        "flights_more_than_360_minutes_late_percent", "average_delay_mins",
    ]),
}


def read_rows(path):
    content = path.read_bytes()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("cp1252")
    return csv.DictReader(io.StringIO(text), restval="")


def main():
    for name, (folder, columns) in OUTPUTS.items():
        text = io.StringIO()
        writer = csv.writer(text)
        writer.writerow(columns)
        count = 0
        for path in sorted((ROOT / "data" / folder).glob("*.csv")):
            for row in read_rows(path):
                writer.writerow([row[column] for column in columns])
                count += 1
        content = text.getvalue().encode("utf-8")
        output = ROOT / "combined" / name
        # Leave the file alone when the data is unchanged, so no commit is needed.
        if output.exists() and gzip.decompress(output.read_bytes()) == content:
            print(f"{name}: {count:,} rows, unchanged")
            continue
        output.parent.mkdir(exist_ok=True)
        output.write_bytes(gzip.compress(content, 9, mtime=0))
        print(f"{name}: {count:,} rows, updated")


if __name__ == "__main__":
    main()
