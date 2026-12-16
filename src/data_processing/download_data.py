"""Download and extract the AI4I 2020 Predictive Maintenance Dataset.

Official UCI Machine Learning Repository source:
https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset

Licence: CC BY 4.0 (Creative Commons Attribution 4.0 International)
Note: This is a synthetic benchmark dataset, not real factory telemetry.
"""

from pathlib import Path
import urllib.request
import zipfile


DATASET_URL = (
    "https://archive.ics.uci.edu/static/public/601/"
    "ai4i+2020+predictive+maintenance+dataset.zip"
)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
ZIP_PATH = RAW_DATA_DIR / "ai4i_2020.zip"
EXPECTED_CSV = RAW_DATA_DIR / "ai4i2020.csv"


def download_ai4i_dataset(force: bool = False) -> Path:
    """Download and extract ai4i2020.csv into data/raw/."""
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    if EXPECTED_CSV.exists() and not force:
        print(f"Dataset already exists at: {EXPECTED_CSV}")
        return EXPECTED_CSV

    print(f"Downloading AI4I 2020 dataset from:\n  {DATASET_URL}")
    urllib.request.urlretrieve(DATASET_URL, ZIP_PATH)
    print(f"Saved ZIP archive to: {ZIP_PATH} ({ZIP_PATH.stat().st_size:,} bytes)")

    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        members = zf.namelist()
        print(f"Archive contents: {members}")
        zf.extractall(RAW_DATA_DIR)

    # Remove the temporary ZIP after successful extraction
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()

    if not EXPECTED_CSV.exists():
        csv_files = list(RAW_DATA_DIR.glob("*.csv"))
        raise FileNotFoundError(
            f"Expected {EXPECTED_CSV.name} after extraction, found: {csv_files}"
        )

    print(
        f"Verified extracted CSV: {EXPECTED_CSV} "
        f"({EXPECTED_CSV.stat().st_size:,} bytes)"
    )
    return EXPECTED_CSV


if __name__ == "__main__":
    download_ai4i_dataset()
