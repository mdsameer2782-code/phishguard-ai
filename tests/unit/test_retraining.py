import pytest

from scripts.retrain import load_public_feed, domain_key


def test_public_feed_valid_urls(tmp_path):
    feed = tmp_path / "feed.txt"

    feed.write_text(
        "https://phishing-test.example/login\n"
        "https://verification-test.example/account\n",
        encoding="utf-8",
    )

    records = load_public_feed(feed)

    assert len(records) == 2
    assert all(record["label"] == 1 for record in records)


def test_public_feed_invalid_urls(tmp_path):
    feed = tmp_path / "feed.txt"

    feed.write_text(
        "# Test comment\n"
        "\n"
        "not-a-url\n"
        "ftp://invalid.example/file\n"
        "https://valid-test.example/login\n",
        encoding="utf-8",
    )

    records = load_public_feed(feed)

    assert len(records) == 1
    assert records[0]["label"] == 1


def test_public_feed_empty(tmp_path):
    feed = tmp_path / "empty.txt"
    feed.write_text("", encoding="utf-8")

    assert load_public_feed(feed) == []


def test_domain_grouping():
    assert domain_key(
        "https://login.example.com/account"
    ) == domain_key(
        "https://www.example.com/search"
    )


def test_public_feed_rejects_credentials(tmp_path):
    feed = tmp_path / "feed.txt"

    feed.write_text(
        "https://user:password@example.com/login\n",
        encoding="utf-8",
    )

    assert load_public_feed(feed) == []
