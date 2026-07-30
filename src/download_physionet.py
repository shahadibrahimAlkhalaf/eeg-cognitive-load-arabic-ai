from __future__ import annotations

import argparse
from pathlib import Path
import requests
from tqdm import tqdm

BASE_URL = "https://physionet.org/files/eegmat/1.0.0"
DEFAULT_SUBJECTS = 36


def download_file(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 0:
        print(f"Exists: {destination.name}")
        return

    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        total = int(response.headers.get("content-length", 0))
        with destination.open("wb") as output, tqdm(
            total=total,
            unit="B",
            unit_scale=True,
            desc=destination.name,
        ) as progress:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    output.write(chunk)
                    progress.update(len(chunk))


def main() -> None:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--subjects", type=int, default=10)
    group.add_argument("--all", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("data/raw"))
    args = parser.parse_args()

    count = DEFAULT_SUBJECTS if args.all else args.subjects
    if not 1 <= count <= DEFAULT_SUBJECTS:
        raise SystemExit(f"--subjects must be between 1 and {DEFAULT_SUBJECTS}")

    # Dataset naming convention: Subject00_1.edf ... Subject35_2.edf
    for subject_index in range(count):
        subject = f"Subject{subject_index:02d}"
        for condition in (1, 2):
            filename = f"{subject}_{condition}.edf"
            download_file(
                f"{BASE_URL}/{filename}",
                args.output / filename,
            )

    print(f"\nDownloaded/verified {count * 2} EDF files in {args.output}")


if __name__ == "__main__":
    main()
