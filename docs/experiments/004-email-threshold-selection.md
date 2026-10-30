# Experiment 004: Email Threshold Selection and API Integration

## Objective

Evaluate a separate email phishing model using source-held-out testing,
select a classification threshold using validation data, and integrate
the resulting candidate into the FastAPI inference service.

## Dataset and split

- Dataset: MeAJOR cleaned and preprocessed email dataset
- Rows after cleaning: 104,528
- Cross-source duplicate rows excluded: 2
- Within-source duplicate rows removed: 4,154
- Labels: 0 = benign, 1 = phishing
- Training sources: TREC-5 and TREC-6
- Final held-out test source: TREC-7
- Random state: 42

| Partition | Rows |
|---|---:|
| Training | 49,059 |
| Validation | 12,265 |
| Final test (TREC-7) | 43,204 |

The validation partition was stratified by source and label.
TREC-7 was excluded from training and threshold selection.

## Threshold selection

The threshold was selected by maximizing phishing F1 on validation data.
The search examined thresholds from 0.01 to 0.99 in increments of 0.01.

Selected threshold: **0.45**

### Validation results

| Metric | Threshold 0.50 | Threshold 0.45 |
|---|---:|---:|
| Accuracy | 0.9817 | 0.9832 |
| Phishing precision | 0.9837 | 0.9784 |
| Phishing recall | 0.9668 | 0.9763 |
| Phishing F1 | 0.9752 | 0.9773 |
| False-positive rate | 0.0095 | 0.0127 |
| False-negative rate | 0.0332 | 0.0237 |

### Final source-held-out results: TREC-7

| Metric | Threshold 0.50 | Threshold 0.45 |
|---|---:|---:|
| Accuracy | 0.8755 | 0.8828 |
| Phishing precision | 0.9124 | 0.9058 |
| Phishing recall | 0.8570 | 0.8794 |
| Phishing F1 | 0.8838 | 0.8924 |
| False-positive rate | 0.1016 | 0.1130 |
| False-negative rate | 0.1430 | 0.1206 |
| ROC-AUC | 0.9630 | 0.9630 |
| PR-AUC | 0.9699 | 0.9699 |

### Confusion matrices

Rows represent actual labels; columns represent predicted labels.
Label order: benign, phishing.

Threshold 0.50:

```text
[[17363, 1964],
 [ 3415, 20462]]


Threshold 0.45:
[[17143, 2184],
 [ 2880, 20997]]
