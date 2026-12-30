
from pathlib import Path
from functools import lru_cache
from urllib.parse import urlsplit
import ipaddress
import json

import pandas as pd
import tldextract
from sklearn.model_selection import StratifiedGroupKFold


ROOT = Path(__file__).resolve().parents[1]

RAW_PATH = (
    ROOT / "data/raw/phiusiil/PhiUSIIL_Phishing_URL_Dataset.csv"
)

OUTPUT_DIR = ROOT / "data/processed"

RANDOM_STATE = 42

# Use the bundled suffix list without network requests.
extractor = tldextract.TLDExtract(
    suffix_list_urls=(),
    include_psl_private_domains=True,
)


@lru_cache(maxsize=300000)
def get_registered_domain(hostname):
    try:
        return str(ipaddress.ip_address(hostname))
    except ValueError:
        pass

    result = extractor(hostname)

    if result.domain and result.suffix:
        return f"{result.domain}.{result.suffix}"

    return hostname


def extract_domain(url):
    try:
        parsed = urlsplit(url)

        if parsed.scheme.lower() not in {"http", "https"}:
            return None

        hostname = parsed.hostname

        if not hostname:
            return None

        hostname = hostname.lower().rstrip(".")

        if not hostname or any(c.isspace() for c in hostname):
            return None

        hostname = hostname.encode("idna").decode("ascii")

        return get_registered_domain(hostname)

    except (ValueError, UnicodeError):
        return None


def load_and_clean():
    print("Loading PhiUSIIL dataset...")

    df = pd.read_csv(
        RAW_PATH,
        usecols=["URL", "label"],
    )

    original_rows = len(df)

    df = df.rename(columns={"URL": "url"})

    df = df.dropna(subset=["url", "label"]).copy()

    df["url"] = df["url"].astype(str).str.strip()

    df = df[df["url"] != ""].copy()

    if not df["label"].isin([0, 1]).all():
        raise ValueError("Unexpected dataset labels.")

    # Original: 1 = legitimate, 0 = phishing.
    # Application: 0 = benign, 1 = phishing.
    df["label"] = df["label"].map({1: 0, 0: 1})

    label_counts = df.groupby("url")["label"].nunique()

    conflicting_urls = label_counts[
        label_counts > 1
    ].index

    df = df[~df["url"].isin(conflicting_urls)].copy()

    before_deduplication = len(df)

    df = df.drop_duplicates(subset=["url"]).copy()

    duplicates_removed = before_deduplication - len(df)

    print("Extracting registered domains...")

    df["registered_domain"] = df["url"].map(
        extract_domain
    )

    invalid_urls = int(
        df["registered_domain"].isna().sum()
    )

    df = df.dropna(
        subset=["registered_domain"]
    ).copy()

    df["source"] = "phiusiil"

    df = df.reset_index(drop=True)

    stats = {
        "original_rows": original_rows,
        "conflicting_urls": len(conflicting_urls),
        "duplicates_removed": duplicates_removed,
        "invalid_urls_removed": invalid_urls,
        "cleaned_rows": len(df),
        "benign_urls": int((df["label"] == 0).sum()),
        "phishing_urls": int((df["label"] == 1).sum()),
        "unique_domains": int(
            df["registered_domain"].nunique()
        ),
    }

    return df, stats


def split_dataset(df):
    print("Creating domain-separated splits...")

    splitter = StratifiedGroupKFold(
        n_splits=7,
        shuffle=True,
        random_state=RANDOM_STATE,
    )

    folds = list(
        splitter.split(
            df,
            df["label"],
            groups=df["registered_domain"],
        )
    )

    test_indices = folds[0][1]
    validation_indices = folds[1][1]

    reserved_indices = set(test_indices) | set(
        validation_indices
    )

    train_indices = [
        i for i in range(len(df))
        if i not in reserved_indices
    ]

    train = df.iloc[train_indices].copy()
    validation = df.iloc[validation_indices].copy()
    test = df.iloc[test_indices].copy()

    return train, validation, test


def verify_splits(train, validation, test, total_rows):
    train_domains = set(train["registered_domain"])
    validation_domains = set(
        validation["registered_domain"]
    )
    test_domains = set(test["registered_domain"])

    assert train_domains.isdisjoint(validation_domains)
    assert train_domains.isdisjoint(test_domains)
    assert validation_domains.isdisjoint(test_domains)

    assert (
        len(train) + len(validation) + len(test)
        == total_rows
    )

    for name, dataset in [
        ("train", train),
        ("validation", validation),
        ("test", test),
    ]:
        assert not dataset["url"].duplicated().any()
        assert set(dataset["label"].unique()) == {0, 1}

        print(f"\n{name.upper()} SET")
        print("Rows:", len(dataset))
        print("Unique domains:",
              dataset["registered_domain"].nunique())
        print("Benign:", (dataset["label"] == 0).sum())
        print("Phishing:", (dataset["label"] == 1).sum())

    print("\nDomain leakage check: PASSED")
    print("Duplicate URL check: PASSED")
    print("Dataset integrity check: PASSED")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df, stats = load_and_clean()

    train, validation, test = split_dataset(df)

    verify_splits(train, validation, test, len(df))

    df.to_csv(
        OUTPUT_DIR / "cleaned_urls.csv",
        index=False,
    )

    train.to_csv(
        OUTPUT_DIR / "train.csv",
        index=False,
    )

    validation.to_csv(
        OUTPUT_DIR / "validation.csv",
        index=False,
    )

    test.to_csv(
        OUTPUT_DIR / "test.csv",
        index=False,
    )

    stats["random_state"] = RANDOM_STATE
    stats["train_rows"] = len(train)
    stats["validation_rows"] = len(validation)
    stats["test_rows"] = len(test)
    stats["domain_leakage"] = False

    with open(
        OUTPUT_DIR / "dataset_statistics.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(stats, file, indent=4)

    print("\n=== PREPROCESSING SUMMARY ===")
    print(json.dumps(stats, indent=4))

    print("\nPreprocessing completed successfully.")


if __name__ == "__main__":
    main()
