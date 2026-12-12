# Retrieval over Structured Data

<p align="center">
  <strong>Investigating how structured data corruption affects retrieval reliability and downstream question answering.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Project-Research-blue" />
  <img src="https://img.shields.io/badge/Domain-Information%20Retrieval-purple" />
  <img src="https://img.shields.io/badge/Focus-Structured%20Corruption-green" />
  <img src="https://img.shields.io/badge/Language-Python-yellow" />
</p>

---

## Overview

Retrieval-Augmented Generation (RAG) systems depend on retrieving relevant information from documents. However, retrieving the correct document does not necessarily guarantee that the information within it is correct.

This project investigates the effects of different forms of corruption on retrieval and answer reliability, focusing particularly on **structured corruption**, where values become associated with incorrect fields while the document structure remains intact.

The experiments use synthetic medical laboratory reports to study how these errors affect retrieval, numerical extraction, and answer validation.

## Research Question

> Can a retrieval system successfully retrieve the correct document while producing an incorrect answer because the association between a structured field and its value has been corrupted?

## Experimental Pipeline

```mermaid
flowchart TD
    A[Synthetic Medical Reports]
    B[Corruption Generation]
    C[Retrieval]
    D[Question Answering]
    E[Answer Evaluation]
    F[Numerical Validation]

    A --> B
    B --> C
    C --> D
    D --> E
    B --> F
    F --> E
```

## Types of Corruption

| Type | Description |
|---|---|
| Character corruption | Modification of individual characters |
| Numerical corruption | Alteration of numerical values |
| Structural corruption | Swapping values between fields while preserving document structure |

### Example: Structural Corruption

**Original**

| Test | Value |
|---|---:|
| WBC | 7,200 |
| Platelet Count | 250,000 |

**Corrupted**

| Test | Value |
|---|---:|
| WBC | 250,000 |
| Platelet Count | 7,200 |

The document remains structurally intact, but the field-value associations are incorrect.

## Experimental Results

### Baseline Retrieval and Answer Accuracy

| Condition | Recall@1 | Answer Accuracy |
|---|---:|---:|
| Clean | 93.32% | 98.58% |
| Character corruption | 86.93% | 90.34% |
| Numerical corruption | 93.32% | 96.73% |
| Structural corruption | 93.32% | 97.16% |

### Numerical Validation

A reference-range validation experiment evaluated the ability to identify suspicious numerical values.

| Metric | Result |
|---|---:|
| Precision | 100% |
| Recall | 90% |
| F1-score | 94.74% |
| Accuracy | 99.43% |

The validator detected 9 out of 10 structural swaps. One swap was missed because both values were within their applicable reference ranges.

### Weighted Retrieval

A subsequent retrieval configuration produced:

| Metric | Baseline | Weighted |
|---|---:|---:|
| Structural Recall@1 | 93.32% | 97.16% |
| Structural Answer Accuracy | 97.16% | 97.87% |

These results are from a separate experiment and are not combined with the baseline results.

## Key Findings

- Retrieval performance and answer reliability are not equivalent.
- Character corruption can affect both retrieval and answer accuracy.
- Structural corruption can preserve retrieval performance while introducing incorrect field-value associations.
- Numerical reference-range validation can identify some errors but cannot detect every plausible yet incorrectly associated value.

## Repository Structure

```text
retrieval_structured_data/
│
├── corruption/
│   └── Corruption generation scripts
│
├── retrieval/
│   └── Retrieval implementations
│
├── evaluation/
│   └── Evaluation scripts
│
├── evaluate_answer_conditions.py
│
└── README.md
```

## Limitations

- Experiments currently use synthetic medical reports.
- The dataset is relatively small.
- Controlled corruption does not fully reproduce real-world OCR errors.
- Reference-range validation cannot guarantee correct field-value associations.

## Future Work

- Evaluate OCR-induced structural corruption.
- Investigate table-aware retrieval.
- Develop field-value association validation.
- Compare text-based and structure-aware retrieval.
- Improve evidence traceability and answer reliability.

## Disclaimer

This project uses synthetic medical data for research purposes. It is not intended for clinical diagnosis or medical decision-making.

---

<p align="center">
  <i>Research into reliable information retrieval from structured documents.</i>
</p>
