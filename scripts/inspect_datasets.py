
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

PHIUSIIL_PATH = (
    ROOT / "data/raw/phiusiil/PhiUSIIL_Phishing_URL_Dataset.csv"
)

TRANCO_PATH = ROOT / "data/raw/tranco/top-1m.csv"


def inspect_phiusiil():
    print("\n=== PHIUSIIL DATASET ===")

    df = pd.read_csv(PHIUSIIL_PATH, low_memory=False)

    print("Total rows:", len(df))
    print("Total columns:", len(df.columns))

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nLabel distribution:")
    print(df["label"].value_counts(dropna=False))

    print("\nMissing URL values:")
    print(df["URL"].isna().sum())

    print("\nMissing label values:")
    print(df["label"].isna().sum())

    print("\nDuplicate URLs:")
    print(df["URL"].duplicated().sum())

    print("\nDuplicate rows:")
    print(df.duplicated().sum())


def inspect_tranco():
    print("\n=== TRANCO DATASET ===")

    df = pd.read_csv(
        TRANCO_PATH,
        header=None,
        names=["rank", "domain"],
    )

    print("Total rows:", len(df))

    print("\nMissing values:")
    print(df.isna().sum())

    print("\nDuplicate domains:")
    print(df["domain"].duplicated().sum())


if __name__ == "__main__":
    inspect_phiusiil()
    inspect_tranco()

    print("\nDataset inspection completed successfully.")
