#!/usr/bin/env bash
set -Eeuo pipefail

REPO="Soham-G22/AI-Phishing-Threat-Detection"
RELEASE_TAG="${MODEL_RELEASE_TAG:-models-v0.2.0-candidate}"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODEL_DIR="$ROOT_DIR/ml/models"
MANIFEST="$MODEL_DIR/SHA256SUMS"

FILES=(
    "email_tfidf_logreg.joblib"
    "email_tfidf_logreg_source_holdout_candidate.joblib"
    "url_random_forest.joblib"
)

for command in gh sha256sum install; do
    if ! command -v "$command" >/dev/null 2>&1; then
        echo "Error: required command not found: $command"
        exit 1
    fi
done

if ! gh auth status >/dev/null 2>&1; then
    echo "Error: authenticate with GitHub CLI first."
    echo "Run: gh auth login"
    exit 1
fi

if [[ ! -f "$MANIFEST" ]]; then
    echo "Error: model checksum manifest not found: $MANIFEST"
    exit 1
fi

TEMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TEMP_DIR"' EXIT

echo "Downloading model artifacts: $RELEASE_TAG"

gh release download "$RELEASE_TAG" \
    --repo "$REPO" \
    --dir "$TEMP_DIR" \
    --clobber \
    --pattern "email_tfidf_logreg.joblib" \
    --pattern "email_tfidf_logreg_source_holdout_candidate.joblib" \
    --pattern "url_random_forest.joblib"

for file in "${FILES[@]}"; do
    if [[ ! -f "$TEMP_DIR/$file" ]]; then
        echo "Error: release is missing $file"
        exit 1
    fi
done

echo "Verifying SHA-256 checksums..."

(
    cd "$TEMP_DIR"
    sha256sum --check "$MANIFEST"
)

echo "Installing verified model artifacts..."

install -d "$MODEL_DIR"

for file in "${FILES[@]}"; do
    install -m 0644 "$TEMP_DIR/$file" "$MODEL_DIR/$file"
done

echo "All model artifacts installed successfully."
