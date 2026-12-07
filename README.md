**Language:** English | [Português (Brasil)](README.pt-BR.md)

# EntityMatch Lab

### Text Similarity, Entity Resolution and Computational Optimization

**Author:** Iuri Locatelli Vieira  
**Language:** Python 3.13  
**Approach:** Deterministic algorithms and experimental benchmarking  
**Year:** 2026

## 1. Project Overview

An experimental software and data engineering project evaluating text similarity, fuzzy matching, normalization, threshold calibration, deterministic ensembles and inverted-index blocking for entity resolution. Potential applications include MDM, data quality, deduplication, record linkage, integration, governance, identity matching, enterprise search and public sector systems. No predictive machine learning models are trained.

## 2. Key Experimental Results

| Metric | Result |
| --- | ---: |
| Algorithms | 10 |
| Synthetic pairs (including homonyms) | 1,050 |
| Main scenarios | 14 |
| Separate homonym pairs | 50 |
| Individual threshold configurations | 1,820 |
| Ensemble weight combinations | 286 |
| Ensemble grid configurations | 28,886 |
| Best individual F1 | 95.58% |
| Blocking reference records | 10,000 |
| Search queries | 350 |
| Maximum comparison reduction | 99.85% |
| Observed maximum search speedup | 106.74x |
| OR baseline recall | 100.00% |
| AND2 baseline recall | 98.67% |


## 3. Project Architecture

```text
Synthetic data generation
    |
    v
Dataset integrity validation
    |
    v
Text normalization
    |
    v
Similarity scoring
    |
    v
Threshold calibration
    |
    v
Individual evaluation
    |
    v
Ensemble evaluation
    |
    v
Inverted-index construction
    |
    v
Blocking and candidate selection
    |
    v
Similarity matching
    |
    v
Performance and quality evaluation
    |
    v
CSV reports and charts
```

Optional PostgreSQL integration is available; synthetic benchmarks do not require a database.

## 4. Similarity Algorithms

| Algorithm | Approach |
| --- | ---: |
| Levenshtein | Character edit distance |
| Damerau-Levenshtein | Edit distance with transpositions |
| Jaro | Character matching and transpositions |
| Jaro-Winkler | Prefix-weighted similarity |
| Jaccard | Token intersection and union |
| Token Sort Ratio | Sorted token similarity |
| Token Set Ratio | Token-set fuzzy similarity |
| Soundex | Binary phonetic matching |
| Cosine Similarity | Character n-gram vectors |
| Weighted Ratio | Combined fuzzy heuristics |
Cosine uses character n-grams, not semantic embeddings.

## 5. Synthetic Dataset Design

Faker, Brazilian Portuguese locale, random seed 42.

| Dataset | Positive | Negative | Total |
| --- | ---: | ---: | ---: |
| Validation | 150 | 150 | 300 |
| Test | 350 | 350 | 700 |
| Homonyms | 0 | 50 | 50 |
| Total | 500 | 550 | 1050 |

Positive scenarios: deletion, insertion, substitution, transposition, word reordering, abbreviation, additional name, accents, case/whitespace and multiple variations. Negative scenarios: different names, same first name, same last name and highly similar names. Integrity checks cover sizes, balance, duplicates, contradictory labels, unexpected identical negatives and normalized name overlap. No overlap was detected between splits. The datasets contain no intentionally collected personal records.

## 6. Data Normalization

Unicode NFKD, removal of combining accents, lowercase and whitespace standardization. Raw inputs bypass explicit normalization; Normalized inputs use this pipeline. Individual algorithms may perform internal preprocessing. Nine of ten algorithms improved their F1 after normalization.
![02_normalization_impact](charts/02_normalization_impact.png)


## 7. Threshold Calibration

Thresholds 0–100 in integer steps for nine continuous scores; Soundex uses binary matching at 1. Two modalities yield 1,820 configurations. Selection on 300 validation pairs maximizes F1, then precision, recall and threshold. The selected thresholds are applied to 700 test pairs.

## 8. Individual Algorithm Results

| Algorithm | Threshold | Accuracy % | Precision % | Recall % | F1 % | Raw F1 % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Token Set Ratio | 87 | 95.57 | 95.44 | 95.71 | 95.58 | 89.76 |
| Weighted Ratio | 87 | 95.00 | 96.74 | 93.14 | 94.91 | 89.09 |
| Cosine Similarity | 72 | 93.29 | 91.97 | 94.86 | 93.39 | 92.98 |
| Token Sort Ratio | 75 | 91.43 | 89.19 | 94.29 | 91.67 | 85.63 |
| Jaccard | 42 | 87.57 | 82.96 | 94.57 | 88.38 | 82.42 |
| Jaro | 79 | 86.86 | 86.24 | 87.71 | 86.97 | 81.55 |
| Jaro-Winkler | 88 | 86.86 | 88.62 | 84.57 | 86.55 | 80.83 |
| Levenshtein | 66 | 84.43 | 83.38 | 86.00 | 84.67 | 78.70 |
| Damerau-Levenshtein | 66 | 84.43 | 83.38 | 86.00 | 84.67 | 78.70 |
| Soundex | 1 | 74.00 | 100.00 | 48.00 | 64.86 | 64.86 |

![01_algorithm_ranking](charts/01_algorithm_ranking.png)


## 9. Scenario Analysis

Token Set Ratio achieved 100% accuracy in 12 of 14 scenarios. Multiple variations produced 15 false negatives (20/35 correct); highly similar names produced 16 false positives (54/70 correct).
![03_scenario_accuracy](charts/03_scenario_accuracy.png)


## 10. Deterministic Ensembles

Weighted sums of normalized similarity scores were calibrated on validation data. A grid of weights from 0 to 1 in steps of 0.1, summing to 1 across Token Set, Jaro, WRatio and Cosine, yields 286 combinations and 28,886 threshold configurations.

| Strategy | Weights | Threshold | F1 % |
| --- | ---: | ---: | ---: |
| Baseline | Token Set 100% | 87 | 95.58 |
| E01 | Token Set 40%, Jaro-Winkler 30%, Token Sort 30% | 85 | 95.05 |
| E02 | Token Set 40%, Jaro 30%, WRatio 30% | 85 | 95.18 |
| E03 | Token Set 40%, WRatio 30%, Cosine 30% | 82 | 95.17 |
| E04 | Token Set 10%, Cosine 90% | 72 | 93.43 |
The individual baseline outperformed all tested ensembles. Ensemble design was informed by earlier test analysis, so these comparisons are exploratory.
![04_ensemble_comparison](charts/04_ensemble_comparison.png)


## 11. Blocking Strategies

An inverted index maps normalized tokens to record identifiers, excluding common Portuguese particles (de, da, do, das, dos, e). OR selects candidates sharing at least one token; AND2 requires at least two, or one for a single-token query. Exhaustive search is the reference.

## 12. Blocking Benchmark

10,000 synthetic reference records, 350 positive test queries, Token Set Ratio threshold 87. One comparison per candidate.

| Strategy | Comparisons | Reduction % | Baseline recall % | Expected recall % | Search time (s) | Speedup |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Exhaustive | 3500000 | 0 | 100 | 95.7143 | 7.9164 | 1x |
| OR | 163235 | 95.3361 | 100 | 95.7143 | 0.4239 | 18.6731x |
| AND2 | 5203 | 99.8513 | 98.6726 | 95.4286 | 0.0742 | 106.7378x |
Baseline recall measures retained exhaustive hits, not identity truth. Expected recall measures retrieval of the designated record (335, 335 and 334 of 350 respectively). Index construction took 0.010743 s and is excluded from search speedup. Timings are from one run.
![05_blocking_reduction](charts/05_blocking_reduction.png)

![06_blocking_speedup](charts/06_blocking_speedup.png)


## 13. Homonyms

All ten algorithms classified all 50 identical-name negative pairs as matches. Name similarity alone cannot distinguish different entities with identical names; additional independent attributes are required.

## 14. Technology Stack

Python 3.13, RapidFuzz, Jellyfish, Pandas, NumPy, Scikit-learn, Faker, Matplotlib, PostgreSQL, Psycopg.

## 15. Repository Structure

```text
EntityMatch-Lab/
├── 01_levenshtein.py ... 11_compare_algorithms.py
├── 12_dataprev_search.py
├── 13_ensemble_matching.py
├── 14_blocking_matching.py
├── 15_generate_dataset.py
├── 16_threshold_benchmark.py
├── 17_ensemble_benchmark.py
├── 18_blocking_benchmark.py
├── 19_generate_charts.py
├── datasets/
├── results/
├── charts/
├── requirements.txt
├── README.md
└── README.pt-BR.md
```

## 16. Installation and Reproduction

Run from the repository root (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python 15_generate_dataset.py
python 16_threshold_benchmark.py
python 17_ensemble_benchmark.py
python 18_blocking_benchmark.py
python 19_generate_charts.py
```

Scripts 01–11 include legacy experiments; their original input CSV is not distributed. Scripts 12–14 include optional local PostgreSQL experiments; the original database is not distributed. The synthetic pipeline above is independent of these private inputs.

## 17. Limitations

Synthetic data and balanced classes do not represent every production distribution. Thresholds are dataset-specific. Ensemble and blocking analyses reuse the test data and are exploratory. Timings depend on hardware, implementation and data distribution; index construction is reported separately. Name-only matching cannot resolve homonyms.

## 18. Conclusions

Normalization, threshold calibration and candidate selection are important engineering choices. A simple individual algorithm can outperform more elaborate ensembles. Blocking substantially reduced comparisons in this experiment, with a measurable recall trade-off for AND2.

## 19. Author

**Iuri Locatelli Vieira**

Data engineering, software engineering and applied artificial intelligence.
