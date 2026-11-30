
# Experiment 005: MeAJOR Dataset Provenance and Label Audit

## 1. Objective

Audit the provenance, source metadata and binary label distribution of
the MeAJOR preprocessed email dataset used in the email phishing
classification experiments.

The purpose is to establish whether the local dataset supports the
claimed five-source evaluation and whether its labels can safely be
interpreted as phishing versus benign.

No model training or modification is performed in this experiment.

## 2. Dataset identification

- Dataset: MeAJOR (Merged email Assets from Joint Open-source Repositories)
- File: `meajor_cleaned_preprocessed.csv`
- Publisher: Zenodo
- DOI: https://doi.org/10.5281/zenodo.18471483
- Dataset version: 2.0
- Official record publication: February 2026
- Official record size: 108,685 records

### File integrity verification

Local MD5:

```text
aa8f59e96787cbd696c0b650e5400dc9


The MD5 matches the checksum published on the official Zenodo record.

Verification command:
md5sum ml/datasets/raw/meajor_cleaned_preprocessed.csv


This establishes that the local CSV matches the published artifact
identified by that checksum. It does not establish that the dataset's
labels or source metadata are semantically correct.
3. Published source composition
The official MeAJOR description identifies five source datasets:
1. TREC-05
2. TREC-06
3. TREC-07
4. Nazario Phishing Corpus
5. Nigerian Fraud
The published data specification describes the source field as
identifying the original dataset and lists these possible values:
- trec5
- trec6
- trec7
- nazario
- nigerian_fraud
The published description reports 108,685 preprocessed samples.
4. Actual source distribution in the downloaded CSV
Inspection of the local CSV found only three non-null source categories.
Raw source distribution
Source	Benign (0)	Phishing (1)	Total
trec5	29,929	19,654	49,583
trec6	11,208	3,797	15,005
trec7	19,513	24,583	44,096
Missing source	0	0	1
Total	60,650	48,034	108,685

The local source column has three unique non-null values:
trec5
trec6
trec7


No rows are separately identifiable through the source column
as nazario or nigerian_fraud.

This is a discrepancy between the published five-source description
and the source identifiers present in the downloaded CSV.

The available evidence does not establish whether the two additional
corpora were omitted from this CSV or whether their records were
assigned incorrect source identifiers.

No conclusion is made about the actual origin of individual records
without further provenance evidence.
5. Raw label distribution
The dataset documentation defines:
- 0 = benign
- 1 = phishing
The local CSV contains:
Label	Meaning in MeAJOR documentation	Records
0	Benign	60,650
1	Phishing	48,034
Missing	Not specified	1
Total		108,685

The CSV's labels are preserved as supplied. This audit does not
independently verify the classification of individual emails.
6. TREC label-semantics limitation
The TREC-05, TREC-06 and TREC-07 collections originate from the
TREC Spam Track.

NIST describes the TREC Spam Track as an email filtering task in
which messages are classified as:
- SPAM
- HAM (non-spam)
This is not inherently equivalent to the distinction:
- Phishing
- Benign
An unsolicited advertisement or newsletter can be spam without
being a phishing attempt. Similarly, a phishing email may be
classified as spam, but the categories are not interchangeable.

The MeAJOR documentation defines the final binary labels as
benign and phishing. However, the precise source-specific mapping
from the original TREC spam/ham labels to the final MeAJOR labels
has not been independently verified in this project.

Consequently, the TREC-derived label semantics require further
investigation before making strong claims about phishing-specific
detection performance.
7. Source-holdout preprocessing audit
The existing source-holdout evaluation loader performs the following
operations:
1. Removes records without valid binary labels.
2. Removes records without source identifiers.
3. Constructs text from the email subject and body.
4. Removes empty messages.
5. Excludes identical text with conflicting labels.
6. Excludes duplicate messages appearing across multiple sources.
7. Removes repeated messages within the same source.
The source-holdout evaluation script reported:
- Rows after cleaning: 104,528
- Cross-source duplicate rows excluded: 2
- Within-source duplicate rows removed: 4,154
Cleaned source distribution
Source	Benign (0)	Phishing (1)	Total
trec5	27,405	19,234	46,639
trec6	11,182	3,503	14,685
trec7	19,327	23,877	43,204
Total	57,914	46,614	104,528

These figures belong to the source-holdout preprocessing pipeline.
They should not be confused with the separate random-split
experiment, which used a different duplicate-handling procedure.
8. Impact on existing experiments
The existing source-holdout experiment evaluates generalization
between three identifiable source categories:
- Training sources: TREC-5 and TREC-6
- Held-out source: TREC-7
The email candidate selected a threshold of 0.45 using validation
data from TREC-5 and TREC-6.

Previously reported TREC-7 results at this threshold were:
Metric	Result
Accuracy	0.8828
Phishing precision	0.9058
Phishing recall	0.8794
Phishing F1	0.8924
False-positive rate	0.1130
False-negative rate	0.1206

These results remain valid as measurements against the dataset's
provided binary labels under the documented split and preprocessing.

However, they should not be presented as conclusive evidence of
general phishing detection performance.

The three-source evaluation is not a five-source evaluation.
A held-out TREC source also does not independently establish
performance on modern phishing campaigns.
9. Limitations and unresolved questions
The following questions remain open:
1. Why does the downloaded CSV contain only three identifiable
   source categories when the official documentation lists five?
2. Were Nazario and Nigerian Fraud records omitted, or were some
   records assigned incorrect source identifiers?
3. How were original spam/ham labels mapped to the final
   benign/phishing labels?
4. Can the original source identity of individual records be
   independently established?
5. Does the model distinguish phishing from legitimate email,
   or does it partly learn spam-versus-ham characteristics?
This audit does not establish the answers to these questions.
10. Recommended next steps
1. Inspect the official Parquet artifact and compare its source
   distribution with the CSV.
2. Review the original MeAJOR paper and preprocessing methodology
   for source-specific label mapping.
3. Seek clarification from the dataset authors if the mapping
   remains undocumented.
4. Build a separate evaluation set containing identifiable,
   independently labelled phishing and legitimate emails.
5. Keep spam detection and phishing detection as distinct
   evaluation objectives.
6. Avoid retraining or changing the production threshold until
   the label semantics and evaluation design are better established.
11. References
1. Cardoso et al., MeAJOR: Merged email Assets from Joint Open-source
   Repositories. Zenodo, Version 2.0.
   
   https://doi.org/10.5281/zenodo.18471483
2. Cardoso et al., MeAJOR: Merged email assets from joint open-source
   repositories. Data in Brief, Volume 65 (2026), Article 112595.
   
   https://doi.org/10.1016/j.dib.2026.112595
3. National Institute of Standards and Technology (NIST),
   Text REtrieval Conference (TREC), Spam Track.
   
   https://trec.nist.gov/data/spam.html
4. NIST, TREC 2005 Spam Track Overview.
   
   https://pages.nist.gov/trec-browser/trec14/spam/overview/
5. NIST, TREC 2007 Overview.
   
   https://pages.nist.gov/trec-browser/trec16/overview/
12. Audit conclusion
The local CSV is byte-for-byte consistent with the official Zenodo
file according to its published MD5 checksum.

However, the downloaded CSV exposes only three non-null source
identifiers, whereas the official MeAJOR documentation describes
five source datasets.

Additionally, the TREC sources originate from spam-filtering
collections, making the equivalence between their original labels
and phishing-specific labels an important unresolved issue.

The existing models and results are retained as experimental
benchmarks. Their interpretation is narrowed to classification
against the supplied dataset labels.

Further provenance investigation and independent phishing-specific
evaluation are required before claiming reliable phishing detection.

## 13. CSV and Parquet consistency investigation

Both official formats were inspected:

- `meajor_cleaned_preprocessed.csv`
- `meajor_cleaned_preprocessed.parquet.gzip`

Both contain 108,685 rows and 20 columns, with matching column names and order.

Their source and label distributions also match.

### Missing-value representation

An initial pandas comparison reported differences in the `sender`
and `receiver` columns.

Further inspection using `keep_default_na=False` established that
the CSV contains literal text values `"nan"` in these columns,
rather than empty strings.

| Column | CSV literal "nan" | Parquet literal "nan" |
|---|---:|---:|
| sender | 494 | 494 |
| receiver | 2,371 | 2,371 |

Pandas' default CSV parser interprets `"nan"` as a missing value,
whereas the Parquet reader preserves it as a string.

After normalizing this sentinel representation, both columns
matched with zero differences.

The earlier full-frame comparison had identified no other
mismatching columns. The normalized comparison therefore supports
equivalence of the two representations within the configured
numeric comparison tolerance.

### Interpretation

The observed differences are attributable to missing-value
interpretation during CSV parsing, not evidence of different
underlying sender or receiver values.

The CSV and Parquet files both expose the same three non-null
source identifiers: `trec5`, `trec6`, and `trec7`.

The discrepancy between the five sources described in the
published documentation and the three source identifiers present
in both downloaded formats remains unresolved.

## 14. Updated audit conclusion

The local CSV matches the published CSV checksum.

The CSV and Parquet formats have matching row counts, columns,
source distributions and label distributions. Their sender and
receiver fields also match after normalizing the literal `"nan"`
sentinel.

The source-composition discrepancy is therefore not explained
by a difference between the two file formats.

Further investigation of the original source mapping and
label-generation methodology is required.
