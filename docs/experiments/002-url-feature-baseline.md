
# Experiment 002: URL-Feature Classification Baseline

## Objective

Evaluate whether structural URL features can help distinguish phishing-labelled
emails from benign-labelled emails.

## Feature extraction

- Original dataset: MeAJOR cleaned email dataset
- Emails with populated URL fields: 64,052
- Emails with at least one extracted URL: 63,853
- Emails with URL sets associated with conflicting labels excluded: 1,674
- Rows used for training and evaluation: 62,179
- Features: 50 aggregate URL features
- Input features include URL length, path characteristics, hostname structure,
  character entropy, HTTPS usage, and selected lexical indicators.

## Evaluation setup

- GroupShuffleSplit: 80% training / 20% testing
- Grouping key: exact URL-set signature
- Random state: 42
- Training records: 50,048
- Test records: 12,131

## Results

| Metric | Dummy baseline | Random Forest |
|---|---:|---:|
| Accuracy | 64.56% | 92.71% |
| ROC-AUC | 0.5000 | 0.9798 |
| PR-AUC (average precision) | 0.6456 | 0.9889 |

Random Forest phishing-class results:

- Precision: 93%
- Recall: 96%
- F1-score: 94%

Confusion matrix, with actual rows and predicted columns:

| Actual class | Predicted benign | Predicted phishing |
|---|---:|---:|
| Benign | 3,728 | 571 |
| Phishing | 313 | 7,519 |

## Interpretation

The Random Forest substantially outperforms the dummy baseline on this
grouped random split. It identifies most phishing-labelled emails in the
test set, but it also flags 571 benign emails and misses 313 phishing emails.

The leading feature importances include path length, path depth, hostname
entropy, and hostname digit count.

## Limitations

- Labels apply to emails, not individually verified malicious URLs.
- Exact URL-set grouping does not prevent individual URLs from appearing
  in different sets.
- The experiment is not a source-held-out evaluation.
- Historical dataset performance does not establish performance against
  modern phishing campaigns.
- Feature importance does not demonstrate causality.

## Next steps

1. Evaluate performance on a source excluded from training.
2. Investigate individual URL overlap and source-specific patterns.
3. Compare results with the email-text classifier.
4. Integrate the components only after their independent evaluation.

