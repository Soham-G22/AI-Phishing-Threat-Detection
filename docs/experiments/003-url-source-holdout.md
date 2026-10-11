
# Experiment 003: URL Source-Held-Out Evaluation

## Objective

Evaluate whether aggregate URL structural features generalize to an email
source excluded from model training.

## Dataset preparation

- Original URL feature rows: 63,853
- Conflicting-label rows removed: 1,674
- Cross-source URL-set rows removed: 798
- Repeated same-source rows retained: 24,405
- Rows used: 61,381
- Features: 50

## Evaluation method

Three Random Forest models were trained, each excluding one complete source
from training. A prior-probability DummyClassifier was used as a baseline.

## Results

| Held-out source | Accuracy | Phishing precision | Phishing recall | Phishing F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|
| TREC-5 | 0.7639 | 0.93 | 0.76 | 0.8383 | 0.7921 | 0.9269 |
| TREC-6 | 0.7069 | 0.64 | 0.91 | 0.7512 | 0.8502 | 0.8599 |
| TREC-7 | 0.8150 | 0.79 | 0.91 | 0.8421 | 0.9083 | 0.9251 |

## Interpretation

Performance varies by held-out source. TREC-5 has high phishing precision but
lower recall, while TREC-6 has higher recall and substantially more false
positives. TREC-7 produces the strongest accuracy and ROC-AUC of the three.

The dummy baseline can have high accuracy when phishing-labelled emails are
the majority class, but it cannot identify benign emails.

## Limitations

- Labels describe emails, not individually verified malicious URLs.
- Individual URLs may appear in different URL sets.
- Historical source-held-out evaluation does not establish modern
  real-world performance.
- Results depend on dataset composition and label quality.

## Next steps

1. Select classification thresholds using training data only.
2. Evaluate the selected thresholds on the untouched held-out source.
3. Compare the error profiles of the email and URL models.
4. Consider model fusion only after the individual components are evaluated.

