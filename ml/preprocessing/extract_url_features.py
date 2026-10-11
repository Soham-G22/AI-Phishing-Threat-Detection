import hashlib
import ipaddress
import math
import re
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit, urlunsplit

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    PROJECT_ROOT
    / "ml"
    / "datasets"
    / "raw"
    / "meajor_cleaned_preprocessed.csv"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "ml"
    / "datasets"
    / "processed"
    / "url_email_features.csv"
)

# Match URLs with an HTTP(S) scheme or a www. prefix.
URL_PATTERN = re.compile(
    r"""(?i)(?:https?://|www\.)[^\s<>"'`]+"""
)

TRAILING_PUNCTUATION = ".,;:!?)]}"

SUSPICIOUS_KEYWORDS = (
    "login",
    "signin",
    "verify",
    "account",
    "password",
    "secure",
    "update",
    "confirm",
    "banking",
    "wallet",
    "credential",
    "payment",
    "authenticate",
    "webscr",
)

URL_FEATURE_NAMES = [
    "url_length",
    "host_length",
    "hostname_label_count",
    "subdomain_label_count",
    "hostname_dot_count",
    "hostname_hyphen_count",
    "hostname_digit_count",
    "url_digit_ratio",
    "query_param_count",
    "query_length",
    "path_length",
    "path_depth",
    "hostname_entropy",
    "url_entropy",
    "uses_https",
    "host_is_ip",
    "has_punycode",
    "has_userinfo",
    "has_fragment",
    "has_suspicious_keyword",
    "suspicious_keyword_count",
    "has_at_symbol_in_authority",
    "percent_sign_count",
    "has_non_ascii",
]


def calculate_entropy(value: str) -> float:
    """Calculate Shannon character entropy."""
    if not value:
        return 0.0

    counts = Counter(value)
    length = len(value)

    return -sum(
        (count / length) * math.log2(count / length)
        for count in counts.values()
    )


def extract_urls(value: object) -> list[str]:
    """Extract, lightly clean and deduplicate URLs from one email."""
    if pd.isna(value):
        return []

    candidates = URL_PATTERN.findall(str(value))
    cleaned_urls = []
    seen = set()

    for candidate in candidates:
        candidate = candidate.strip().rstrip(TRAILING_PUNCTUATION)

        if candidate.lower().startswith("www."):
            candidate = "http://" + candidate

        try:
            parsed = urlsplit(candidate)
            hostname = parsed.hostname
        except ValueError:
            continue

        if not hostname:
            continue

        # Normalize the scheme and authority for deduplication.
        normalized = urlunsplit(
            (
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                parsed.path,
                parsed.query,
                parsed.fragment,
            )
        )

        if normalized not in seen:
            seen.add(normalized)
            cleaned_urls.append(normalized)

    return cleaned_urls


def extract_single_url_features(url: str) -> dict[str, float]:
    """Extract lexical and structural features from one URL."""
    parsed = urlsplit(url)

    hostname = (parsed.hostname or "").lower()
    hostname_labels = [
        part for part in hostname.strip(".").split(".") if part
    ]

    try:
        ipaddress.ip_address(hostname)
        host_is_ip = 1.0
    except ValueError:
        host_is_ip = 0.0

    lower_url = url.lower()

    keyword_count = sum(
        keyword in lower_url
        for keyword in SUSPICIOUS_KEYWORDS
    )

    try:
        query_param_count = len(
            parse_qsl(parsed.query, keep_blank_values=True)
        )
    except ValueError:
        query_param_count = 0

    path_segments = [
        segment for segment in parsed.path.split("/") if segment
    ]

    url_length = len(url)
    hostname_length = len(hostname)

    return {
        "url_length": float(url_length),
        "host_length": float(hostname_length),
        "hostname_label_count": float(len(hostname_labels)),

        # Approximation only: this does not use a public suffix list.
        "subdomain_label_count": float(
            max(0, len(hostname_labels) - 2)
        ),

        "hostname_dot_count": float(hostname.count(".")),
        "hostname_hyphen_count": float(hostname.count("-")),
        "hostname_digit_count": float(
            sum(character.isdigit() for character in hostname)
        ),

        "url_digit_ratio": (
            sum(character.isdigit() for character in url)
            / max(url_length, 1)
        ),

        "query_param_count": float(query_param_count),
        "query_length": float(len(parsed.query)),
        "path_length": float(len(parsed.path)),
        "path_depth": float(len(path_segments)),
        "hostname_entropy": calculate_entropy(hostname),
        "url_entropy": calculate_entropy(url),

        "uses_https": float(parsed.scheme.lower() == "https"),
        "host_is_ip": host_is_ip,
        "has_punycode": float("xn--" in hostname),
        "has_userinfo": float(parsed.username is not None),
        "has_fragment": float(bool(parsed.fragment)),
        "has_suspicious_keyword": float(keyword_count > 0),
        "suspicious_keyword_count": float(keyword_count),
        "has_at_symbol_in_authority": float("@" in parsed.netloc),
        "percent_sign_count": float(url.count("%")),
        "has_non_ascii": float(any(ord(char) > 127 for char in url)),
    }


def main() -> None:
    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_PATH}")

    print("Loading URL fields and labels...")

    df = pd.read_csv(
        INPUT_PATH,
        usecols=["urls", "url_count", "label", "source"],
        low_memory=False,
    )

    df["label"] = pd.to_numeric(df["label"], errors="coerce")
    df = df[df["label"].isin([0, 1])].copy()
    df["label"] = df["label"].astype(int)

    records = []

    rows_with_url_text = 0
    rows_with_parsed_urls = 0
    rows_with_reported_urls_but_none_parsed = 0
    total_extracted_urls = 0

    print(f"Valid labelled emails: {len(df):,}")

    for row in df.itertuples(index=False):
        raw_urls = row.urls

        if pd.notna(raw_urls) and str(raw_urls).strip():
            rows_with_url_text += 1

        urls = extract_urls(raw_urls)
        reported_count = float(row.url_count)

        if reported_count > 0 and not urls:
            rows_with_reported_urls_but_none_parsed += 1

        if not urls:
            continue

        rows_with_parsed_urls += 1
        total_extracted_urls += len(urls)

        per_url_features = [
            extract_single_url_features(url)
            for url in urls
        ]

        # A stable signature helps us identify duplicate URL sets later.
        signature_input = "\n".join(sorted(urls))
        url_signature = hashlib.sha256(
            signature_input.encode("utf-8")
        ).hexdigest()

        record = {
            "source": (
                str(row.source)
                if pd.notna(row.source)
                else "<MISSING>"
            ),
            "label": int(row.label),
            "url_signature": url_signature,
            "url_count_extracted": len(urls),
            "reported_url_count": reported_count,
            "unique_hostname_count": len(
                {
                    urlsplit(url).hostname
                    for url in urls
                    if urlsplit(url).hostname
                }
            ),
        }

        for feature_name in URL_FEATURE_NAMES:
            values = [
                features[feature_name]
                for features in per_url_features
            ]

            record[f"{feature_name}_mean"] = sum(values) / len(values)
            record[f"{feature_name}_max"] = max(values)

        records.append(record)

    result = pd.DataFrame(records)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT_PATH, index=False)

    print("\nExtraction summary")
    print(f"Valid labelled emails: {len(df):,}")
    print(f"Emails with URL text: {rows_with_url_text:,}")
    print(f"Emails with parsed URLs: {rows_with_parsed_urls:,}")
    print(
        "Emails reporting URLs but with none parsed: "
        f"{rows_with_reported_urls_but_none_parsed:,}"
    )
    print(f"Unique URLs counted across emails: {total_extracted_urls:,}")
    print(f"Output feature rows: {len(result):,}")

    print("\nClass counts in extracted dataset")
    print(
        result["label"]
        .value_counts()
        .sort_index()
        .rename(index={0: "benign", 1: "phishing"})
        .to_string()
    )

    print("\nMean URL count by class")
    print(
        result.groupby("label")["url_count_extracted"]
        .mean()
        .rename(index={0: "benign", 1: "phishing"})
        .to_string()
    )

    print("\nExtracted feature columns")
    print(len(URL_FEATURE_NAMES) * 2)
    print(f"\nSaved features to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
