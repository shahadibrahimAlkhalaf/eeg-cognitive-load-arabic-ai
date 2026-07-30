from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import re
from pathlib import Path

import requests
from tqdm import tqdm

BASE_URL = "https://physionet.org/files/eegmat/1.0.0"
RECORDS_URL = f"{BASE_URL}/RECORDS"
DEFAULT_SUBJECTS = 36
EDF_PATTERN = re.compile(r"^Subject(?P<index>\d{2})_(?P<condition>[12])\.edf$")


def parse_edf_filename(filename: str) -> tuple[str, int]:
    """Return participant ID and experimental label from an official EDF name."""
    match = EDF_PATTERN.fullmatch(Path(filename).name)
    if not match:
        raise ValueError(f"Invalid PhysioNet EEGMAT EDF filename: {filename}")
    index = int(match.group("index"))
    if not 0 <= index < DEFAULT_SUBJECTS:
        raise ValueError(f"Subject index outside 00..35: {filename}")
    return f"Subject{index:02d}", 0 if match.group("condition") == "1" else 1


def fetch_manifest(session: requests.Session) -> set[str]:
    response = session.get(RECORDS_URL, timeout=30)
    response.raise_for_status()
    records = {Path(line.strip()).name for line in response.text.splitlines() if line.strip()}
    edfs = {name for name in records if EDF_PATTERN.fullmatch(name)}
    expected = DEFAULT_SUBJECTS * 2
    if len(edfs) != expected:
        raise RuntimeError(f"Expected {expected} EDF files in RECORDS, found {len(edfs)}")
    return edfs


def download_file(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 0:
        print(f"Verified existing: {destination.name}")
        return

    partial = destination.with_suffix(destination.suffix + ".part")
    try:
        with requests.get(
            url,
            stream=True,
            timeout=(15, 120),
            headers={"User-Agent": "eeg-cognitive-load-research/1.0"},
        ) as response:
            response.raise_for_status()
            total = int(response.headers.get("content-length", 0))
            with partial.open("wb") as output, tqdm(
                total=total, unit="B", unit_scale=True, desc=destination.name, leave=False
            ) as progress:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        output.write(chunk)
                        progress.update(len(chunk))
        if partial.stat().st_size == 0:
            raise RuntimeError(f"Downloaded empty file: {url}")
        partial.replace(destination)
    except Exception:
        partial.unlink(missing_ok=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Download and verify PhysioNet EEGMAT EDFs.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--subjects", type=int, default=10)
    group.add_argument("--all", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("data/raw"))
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    count = DEFAULT_SUBJECTS if args.all else args.subjects
    if not 1 <= count <= DEFAULT_SUBJECTS:
        parser.error(f"--subjects must be between 1 and {DEFAULT_SUBJECTS}")
    if not 1 <= args.workers <= 8:
        parser.error("--workers must be between 1 and 8")

    with requests.Session() as session:
        session.headers["User-Agent"] = "eeg-cognitive-load-research/1.0"
        print(f"Validating official manifest: {RECORDS_URL}")
        manifest = fetch_manifest(session)
        filenames = [
            f"Subject{index:02d}_{condition}.edf"
            for index in range(count)
            for condition in (1, 2)
        ]
        missing = sorted(set(filenames) - manifest)
        if missing:
            raise RuntimeError(f"Requested files absent from PhysioNet RECORDS: {missing}")
        futures = {}
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for filename in filenames:
                future = pool.submit(download_file, f"{BASE_URL}/{filename}", args.output / filename)
                futures[future] = filename
            for index, future in enumerate(as_completed(futures), 1):
                filename = futures[future]
                future.result()
                print(f"[{index}/{len(filenames)}] Ready: {filename}")

    print(f"Downloaded/verified {len(filenames)} EDF files in {args.output}")


if __name__ == "__main__":
    main()
