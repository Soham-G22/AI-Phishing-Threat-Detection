# AI-Based Phishing and Cyber Threat Detection System

An experimental machine-learning system for detecting potentially
phishing emails and URLs.

## Features

- Email classification using TF-IDF and Logistic Regression.
- URL classification using Random Forest and engineered URL features.
- Phishing probability scores.
- Configurable email classification threshold.
- PostgreSQL-backed detection history.
- FastAPI REST API.
- Automated testing using SQLite.
- Model artifact distribution through GitHub Releases.

## Technology Stack

- Python 3.14
- FastAPI
- Scikit-learn
- Pandas and NumPy
- SQLAlchemy
- PostgreSQL
- Alembic
- Pytest

## Installation

### 1. Clone the repository

This repository is private. You need GitHub access.

```bash
git clone git@github.com:Soham-G22/AI-Phishing-Threat-Detection.git
cd AI-Phishing-Threat-Detection


2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate


3. Install dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt


4. Configure PostgreSQL
Ensure PostgreSQL is installed and running.

Open its shell:
sudo -u postgres psql


Create a database user and database:
CREATE ROLE phishing_app WITH LOGIN PASSWORD 'your-strong-password';
CREATE DATABASE phishing_detection OWNER phishing_app;


Exit PostgreSQL:
\q


Copy the environment template:
cp .env.example .env


Edit .env:
nano .env


Configure the database URL:
DATABASE_URL=postgresql+psycopg://phishing_app:YOUR_PASSWORD@localhost:5432/phishing_detection


Replace YOUR_PASSWORD with your PostgreSQL password.

Do not commit .env or share its credentials.
5. Authenticate with GitHub
The model artifacts are hosted in a private GitHub Release.
gh auth login


Your GitHub account must have access to this repository.
6. Download model artifacts
./scripts/download_models.sh


The script downloads the models from:

models-v0.2.0-candidate

It verifies SHA-256 checksums before installing the files.

The three model artifacts are:
Artifact	Purpose
email_tfidf_logreg.joblib	Original email classifier
email_tfidf_logreg_source_holdout_candidate.joblib	Candidate email classifier
url_random_forest.joblib	URL classifier

The candidate email model is preferred when available.
Otherwise, the original email model is used.

See docs/MODEL_ARTIFACTS.md for further details.
7. Apply database migrations
Run from the repository root:
alembic upgrade head


8. Start the API server
python -m uvicorn backend.app.main:app \
    --host 127.0.0.1 \
    --port 8000 \
    --reload


The API is available at:
- API root: http://127.0.0.1:8000
- Interactive documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health
## API Endpoints
Method	Endpoint	Description
GET	/	Project status
GET	/health	Health check
POST	/detections/	Analyze an email or URL
GET	/detections/	Retrieve detection history

### Email detection example
Request:
{
  "input_type": "email",
  "subject": "Urgent account verification",
  "content": "Please verify your account immediately."
}


Using curl:
curl -X POST http://127.0.0.1:8000/detections/ \
  -H "Content-Type: application/json" \
  -d '{
    "input_type": "email",
    "subject": "Urgent account verification",
    "content": "Please verify your account immediately."
  }'


### URL detection example
Request:
{
  "input_type": "url",
  "content": "http://example.com/login"
}


Using curl:
curl -X POST http://127.0.0.1:8000/detections/ \
  -H "Content-Type: application/json" \
  -d '{
    "input_type": "url",
    "content": "http://example.com/login"
  }'


### Detection history
curl http://127.0.0.1:8000/detections/


## Running Tests
Automated tests use an isolated SQLite database.
They do not require PostgreSQL.
python -m pytest -q


Check dependency consistency:
python -m pip check


## Machine Learning Experiments
Training scripts:
- ml/training/train_email_baseline.py
- ml/training/train_url_baseline.py
Evaluation documentation:
- docs/experiments/001-email-source-holdout.md
- docs/experiments/002-url-feature-baseline.md
- docs/experiments/003-url-source-holdout.md
- docs/experiments/004-email-threshold-selection.md
The email candidate uses a threshold of 0.45 selected using validation
data from TREC-5 and TREC-6. TREC-7 was reserved as the held-out source
for that experiment.

The candidate improved TREC-7 phishing F1 compared with the 0.50
threshold, at the cost of additional false positives.

The raw datasets are not distributed in this repository.
## Model Artifact Management
Model binaries are excluded from normal Git commits and distributed
through GitHub Releases.

Relevant files:
- docs/MODEL_ARTIFACTS.md
- scripts/download_models.sh
- ml/models/SHA256SUMS
The repository and release are private. Downloading models requires
GitHub repository access and authentication.
## Limitations
- The datasets contain historical email and URL examples.
- Source-held-out performance does not establish performance against
  all modern phishing campaigns.
- Probability scores have not been established as calibrated
  real-world risk estimates.
- Lowering the email threshold increases recall but also increases
  false positives.
- Production readiness and automated blocking performance have not
  been established.
This is an experimental cybersecurity detection system, not a
replacement for professional email security infrastructure.
