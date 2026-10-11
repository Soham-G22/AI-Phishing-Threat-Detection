
# Experiment 001: Email Phishing Baseline and Source Holdout

## Objective

Evaluate a TF-IDF + Logistic Regression email classifier using both a random
train/test split and source-held-out evaluation.

## Dataset and preprocessing

- Dataset: MeAJOR cleaned and preprocessed email dataset
- Original records: 108,685
- Invalid-label records removed: 1
- Duplicate normalized email texts removed in the random-split experiment: 4,155
- Records used in the random-split experiment: 104,529
- Input features: email subject and body
- Labels: 0 = benign, 1 = phishing

## Random-split baseline

- Training records: 83,623
- Test records: 20,906
- Accuracy: 0.9840
- Phishing precision: approximately 0.99
- Phishing recall: approximately 0.98
- Phishing F1: approximately 0.98
- ROC-AUC: 0.9983
- PR-AUC (average precision): 0.9980

This is an initial benchmark, not evidence of production readiness.

## Source-held-out evaluation

| Held-out source | Accuracy | Phishing precision | Phishing recall | Phishing F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|
| TREC-5 | 0.8563 | 0.7567 | 0.9602 | 0.8464 | 0.9689 | 0.9621 |
| TREC-6 | 0.9431 | 0.8313 | 0.9555 | 0.8891 | 0.9864 | 0.9697 |
| TREC-7 | 0.8770 | 0.9158 | 0.8561 | 0.8850 | 0.9651 | 0.9718 |

## Interpretation

Performance is weaker and less consistent when the model is evaluated on
a source excluded from training. TREC-5 produces many false positives,
while TREC-7 has substantially more false negatives.

The results suggest a generalization gap between random-split and
source-held-out evaluation. They do not, by themselves, prove data leakage
or establish the cause of the performance differences.

## Limitations

- The dataset contains historical email collections.
- Source-held-out performance is not equivalent to evaluation on modern,
  independently collected phishing campaigns.
- Further investigation of data provenance, duplicate handling, label
  semantics and distribution shift is required.
- No production detection or automated blocking capability has been validated.

## Next steps

1. Inspect misclassified examples.
2. Preserve the current baseline without tuning against the held-out test results.
3. Develop a separate URL-feature detection component.
4. Evaluate component performance and false-positive/false-negative trade-offs.
5. Integrate components only after individual evaluations are documented.

