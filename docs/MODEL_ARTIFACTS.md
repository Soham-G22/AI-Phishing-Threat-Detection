# Model Artifacts

The trained model binaries are distributed through GitHub Releases.
They are intentionally excluded from ordinary Git commits.

## Current artifact release

Release tag: models-v0.2.0-candidate

| Artifact | Purpose |
|---|---|
| email_tfidf_logreg.joblib | Original email baseline |
| email_tfidf_logreg_source_holdout_candidate.joblib | Source-holdout email candidate |
| url_random_forest.joblib | URL detection model |
| SHA256SUMS | Artifact integrity manifest |

## Requirements

- Git
- GitHub CLI (`gh`)
- Access to the private GitHub repository
- Successful GitHub CLI authentication

Authenticate using:

    gh auth login

## Download

From the project root:

    ./scripts/download_models.sh

To select another artifact release:

    MODEL_RELEASE_TAG=another-tag ./scripts/download_models.sh

The script downloads artifacts into a temporary directory, verifies
their SHA-256 checksums against ml/models/SHA256SUMS, and installs
them into ml/models/.

The script overwrites existing local model files after successful
checksum verification.

## Training and evaluation

The baseline training scripts are located in ml/training/.

The email threshold candidate is generated using:

    python ml/evaluation/evaluate_email_thresholds.py

Regenerating models changes their checksums. A new artifact release
and updated SHA256SUMS manifest are required when artifact versions
change.

## Access limitations

The repository is private. Users must have repository access and
authenticate with GitHub CLI to download these artifacts.

No training datasets are distributed through this release.
