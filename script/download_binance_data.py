"""Download Binance USDS-M Futures monthly klines, verify checksums, and
extract the raw CSVs.

Source: https://data.binance.vision/?prefix=data/futures/um/monthly/klines/BTCUSDT/30m/

Usage:
    python script/download_binance_data.py
    python script/download_binance_data.py --symbol BTCUSDT --interval 30m
    python script/download_binance_data.py --start 2020-01 --end 2020-06
    python script/download_binance_data.py --force --keep-zip
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

import requests
from requests.adapters import HTTPAdapter
from tqdm import tqdm
from urllib3.util.retry import Retry

BASE_URL = "https://data.binance.vision"
LIST_URL = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
S3_NAMESPACE = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}

KLINE_COLUMNS = [
    "open_time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "close_time",
    "quote_volume",
    "count",
    "taker_buy_volume",
    "taker_buy_quote_volume",
    "ignore",
]

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("download_binance_data")


@dataclass(frozen=True)
class RemoteMonth:
    key: str
    year: int
    month: int

    @property
    def zip_url(self) -> str:
        return f"{BASE_URL}/{self.key}"

    @property
    def checksum_url(self) -> str:
        return f"{BASE_URL}/{self.key}.CHECKSUM"

    @property
    def filename(self) -> str:
        return Path(self.key).name


def build_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=5,
        backoff_factor=1.0,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def list_remote_months(session: requests.Session, symbol: str, interval: str) -> list[RemoteMonth]:
    prefix = f"data/futures/um/monthly/klines/{symbol}/{interval}/"
    pattern = re.compile(rf"^{re.escape(symbol)}-{re.escape(interval)}-(\d{{4}})-(\d{{2}})\.zip$")

    months: list[RemoteMonth] = []
    continuation_token = None
    while True:
        params = {"delimiter": "/", "prefix": prefix}
        if continuation_token:
            params["continuation-token"] = continuation_token
        resp = session.get(LIST_URL, params=params, timeout=30)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)

        for contents in root.findall("s3:Contents", S3_NAMESPACE):
            key = contents.find("s3:Key", S3_NAMESPACE).text
            match = pattern.match(Path(key).name)
            if match:
                year, month = int(match.group(1)), int(match.group(2))
                months.append(RemoteMonth(key=key, year=year, month=month))

        is_truncated = root.findtext("s3:IsTruncated", default="false", namespaces=S3_NAMESPACE)
        if is_truncated.lower() != "true":
            break
        continuation_token = root.findtext("s3:NextContinuationToken", namespaces=S3_NAMESPACE)
        if not continuation_token:
            break

    months.sort(key=lambda m: (m.year, m.month))
    return months


def download_file(session: requests.Session, url: str, dest: Path) -> None:
    with session.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        total = int(resp.headers.get("content-length", 0))
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp_dest = dest.with_suffix(dest.suffix + ".part")
        with open(tmp_dest, "wb") as f, tqdm(
            total=total, unit="B", unit_scale=True, desc=dest.name, leave=False
        ) as pbar:
            for chunk in resp.iter_content(chunk_size=256 * 1024):
                f.write(chunk)
                pbar.update(len(chunk))
        tmp_dest.replace(dest)


def sha256sum(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_checksum(zip_path: Path, checksum_path: Path) -> bool:
    expected = checksum_path.read_text().strip().split()[0].lower()
    actual = sha256sum(zip_path).lower()
    if expected != actual:
        log.error("Checksum mismatch for %s: expected %s, got %s", zip_path.name, expected, actual)
        return False
    return True


def extract_and_normalize_csv(zip_path: Path, dest_csv: Path) -> None:
    with zipfile.ZipFile(zip_path) as zf:
        csv_name = next(n for n in zf.namelist() if n.endswith(".csv"))
        with zf.open(csv_name) as src:
            lines = src.read().decode("utf-8").splitlines()

    if not lines:
        raise ValueError(f"{zip_path.name} extracted to an empty CSV")

    first_cell = lines[0].split(",")[0].strip()
    has_header = not first_cell.lstrip("-").isdigit()
    data_lines = lines[1:] if has_header else lines

    dest_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(dest_csv, "w", newline="") as f:
        f.write(",".join(KLINE_COLUMNS) + "\n")
        if data_lines:
            f.write("\n".join(data_lines) + "\n")


def parse_year_month(value: str) -> tuple[int, int]:
    year_str, month_str = value.split("-")
    return int(year_str), int(month_str)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--symbol", default="BTCUSDT", help="Trading pair symbol (default: BTCUSDT)")
    parser.add_argument("--interval", default="30m", help="Kline interval (default: 30m)")
    parser.add_argument("--start", default="2020-01", help="Start year-month, inclusive (default: 2020-01)")
    parser.add_argument("--end", default=None, help="End year-month, inclusive (default: latest available)")
    parser.add_argument(
        "--data-dir",
        default=None,
        help="Root output directory (default: data/<symbol lowercase base asset>, e.g. data/bitcoin)",
    )
    parser.add_argument("--force", action="store_true", help="Re-download and re-extract even if the CSV already exists")
    parser.add_argument("--keep-zip", action="store_true", help="Keep downloaded zip/checksum files instead of deleting them")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    start_year, start_month = parse_year_month(args.start)
    end_year, end_month = parse_year_month(args.end) if args.end else (9999, 12)

    data_dir = Path(args.data_dir) if args.data_dir else Path("data") / "bitcoin"
    raw_dir = data_dir / "raw"
    cache_dir = data_dir / "_cache"
    raw_dir.mkdir(parents=True, exist_ok=True)

    session = build_session()

    log.info("Listing available %s %s monthly files...", args.symbol, args.interval)
    months = list_remote_months(session, args.symbol, args.interval)
    months = [m for m in months if (start_year, start_month) <= (m.year, m.month) <= (end_year, end_month)]

    if not months:
        log.error("No remote monthly files found in range %s to %s", args.start, args.end or "latest")
        return 1

    log.info(
        "Found %d months to process: %s-%02d through %s-%02d",
        len(months),
        months[0].year,
        months[0].month,
        months[-1].year,
        months[-1].month,
    )

    downloaded, skipped, failed = 0, 0, []

    for m in months:
        dest_csv = raw_dir / f"{args.symbol}-{args.interval}-{m.year:04d}-{m.month:02d}.csv"
        if dest_csv.exists() and not args.force:
            skipped += 1
            continue

        zip_path = cache_dir / m.filename
        checksum_path = cache_dir / f"{m.filename}.CHECKSUM"

        try:
            log.info("Downloading %s", m.filename)
            download_file(session, m.zip_url, zip_path)
            download_file(session, m.checksum_url, checksum_path)

            if not verify_checksum(zip_path, checksum_path):
                failed.append(m.filename)
                continue

            extract_and_normalize_csv(zip_path, dest_csv)
            downloaded += 1
            log.info("Saved %s", dest_csv)
        except Exception as exc:
            log.error("Failed to process %s: %s", m.filename, exc)
            failed.append(m.filename)
        finally:
            if not args.keep_zip:
                zip_path.unlink(missing_ok=True)
                checksum_path.unlink(missing_ok=True)

    log.info("Done. Downloaded: %d, Skipped (already present): %d, Failed: %d", downloaded, skipped, len(failed))
    if failed:
        log.error("Failed files: %s", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
