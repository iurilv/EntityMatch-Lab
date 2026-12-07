\# EntityMatch Lab



\### Text Similarity, Entity Resolution and Computational Optimization



\*\*Author:\*\* Iuri Locatelli Vieira  

\*\*Language:\*\* Python 3.13  

\*\*Approach:\*\* Deterministic Algorithms and Experimental Benchmarking  

\*\*Year:\*\* 2026



\---



\## 1. Project Overview



EntityMatch Lab is an experimental software engineering and data engineering project focused on evaluating text similarity algorithms, fuzzy matching techniques and computational optimization strategies for entity resolution.



The project investigates how textual variations, data normalization, threshold calibration, deterministic ensemble strategies and inverted-index blocking affect the accuracy and computational performance of name matching.



Potential applications include:



\- Master Data Management (MDM)

\- Data Quality Management

\- Customer Record Deduplication

\- Record Linkage

\- Data Integration

\- Data Governance

\- Identity Matching

\- Enterprise Search

\- Public Sector Information Systems



The project focuses on deterministic techniques without training machine learning models.



\---



\## 2. Key Experimental Results



| Metric | Result |

|---|---:|

| Similarity algorithms evaluated | 10 |

| Synthetic name pairs | 1,050 |

| Main experimental scenarios | 14 |

| Additional homonym test pairs | 50 |

| Individual threshold configurations | 1,820 |

| Ensemble weight combinations | 286 |

| Ensemble grid search configurations | 28,886 |

| Best individual F1-score | \*\*95.58%\*\* |

| Blocking reference records | 10,000 |

| Blocking search queries | 350 |

| Maximum comparison reduction | \*\*99.85%\*\* |

| Maximum observed search speedup | \*\*106.74x\*\* |

| Blocking OR baseline recall | \*\*100.00%\*\* |

| Blocking AND-2 baseline recall | \*\*98.67%\*\* |



The results demonstrate that data preparation and candidate selection can be as important as the choice of similarity algorithm.



\---



\## 3. Project Architecture



```text

Synthetic Data Generation

&#x20;          |

&#x20;          v

Dataset Integrity Validation

&#x20;          |

&#x20;          v

Text Normalization

&#x20;          |

&#x20;          v

Similarity Score Calculation

&#x20;          |

&#x20;          v

Threshold Calibration

&#x20;          |

&#x20;          v

Individual Algorithm Evaluation

&#x20;          |

&#x20;          v

Deterministic Ensemble Evaluation

&#x20;          |

&#x20;          v

Inverted-Index Construction

&#x20;          |

&#x20;          v

Blocking and Candidate Selection

&#x20;          |

&#x20;          v

Similarity Matching

&#x20;          |

&#x20;          v

Performance and Quality Evaluation

&#x20;          |

&#x20;          v

CSV Reports and Visualizations

```



The project also includes optional PostgreSQL integration scripts for database-oriented matching experiments.



The synthetic benchmark pipeline can be executed independently of a database server.



\---



\## 4. Similarity Algorithms



Ten similarity approaches were evaluated.



| Algorithm | Approach |

|---|---|

| Levenshtein | Character edit distance |

| Damerau-Levenshtein | Edit distance with transpositions |

| Jaro | Character matching and transpositions |

| Jaro-Winkler | Prefix-weighted character similarity |

| Jaccard | Token-set intersection and union |

| Token Sort Ratio | Order-independent token similarity |

| Token Set Ratio | Token-set-based fuzzy similarity |

| Soundex | Phonetic encoding |

| Cosine Similarity | Character n-gram vector similarity |

| Weighted Ratio | Combined fuzzy similarity heuristics |



Cosine similarity uses character n-grams rather than semantic embeddings or trained language models.



Soundex is evaluated using a binary phonetic matching criterion.



\---



\## 5. Synthetic Dataset Design



The experimental datasets were generated using Faker with Brazilian Portuguese localization and a fixed random seed.



\*\*Random seed:\*\* 42



| Dataset | Positive pairs | Negative pairs | Total |

|---|---:|---:|---:|

| Validation | 150 | 150 | 300 |

| Test | 350 | 350 | 700 |

| Homonyms | 0 | 50 | 50 |

| \*\*Total\*\* | \*\*500\*\* | \*\*550\*\* | \*\*1,050\*\* |



The validation and test datasets contain balanced positive and negative classes.



The homonym dataset is evaluated separately to investigate the limitations of name-only entity matching.



\### Positive scenarios



\- Character deletion

\- Character insertion

\- Character substitution

\- Character transposition

\- Word reordering

\- Abbreviation

\- Additional name

\- Accent variation

\- Case and whitespace variation

\- Multiple textual variations



\### Negative scenarios



\- Different names

\- Same first name

\- Same last name

\- Highly similar names



\### Dataset integrity



The benchmark validates:



\- Expected dataset sizes

\- Class distribution

\- Duplicate name pairs

\- Contradictory labels

\- Unexpected identical negative pairs

\- Normalized name overlap between datasets



No normalized name overlap was detected between the three generated datasets in the reported experiment.



The published benchmark datasets are synthetic and do not contain intentionally collected personal records.



\---



\## 6. Data Normalization



The normalization pipeline includes:



1\. Unicode NFKD normalization.

2\. Removal of combining accent characters.

3\. Lowercase conversion.

4\. Whitespace standardization.



Two experimental modalities were evaluated:



\- \*\*Raw:\*\* Input strings without the project's explicit normalization pipeline.

\- \*\*Normalized:\*\* Input strings processed by

