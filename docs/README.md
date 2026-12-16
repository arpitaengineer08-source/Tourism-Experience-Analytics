# Documentation Index

Welcome to the documentation for **Tourism Experience Analytics**. This index helps readers find the project's dataset definitions, architecture, modelling methodology, validation steps, and analytical evidence.

## Start here

| If you want to… | Read |
|---|---|
| Understand the project, setup, dashboards, and headline results | [Root README](../README.md) |
| Look up dataset tables, columns, and field meanings | [Data Dictionary](../DATA_DICTIONARY.md) |
| Understand model purpose, intended use, evaluation, and limitations | [Model Card](../MODEL_CARD.md) |
| Review the end-to-end project report | [Project Report](../PROJECT_REPORT.md) |

## Technical documentation

| Topic | Resource |
|---|---|
| System layers, data flow, leakage controls, and inference consistency | [Architecture](ARCHITECTURE.md) |
| Understand regression, classification, and recommender metrics | [Model Evaluation Guide](MODEL_EVALUATION_GUIDE.md) |
| Running tests and validating committed artifacts | [Validation and Reproducibility](VALIDATION_AND_REPRODUCIBILITY.md) |
| Relational schema and business-query explanations | [SQL Documentation](../sql/SQL_DOCUMENTATION.md) |
| Contribution workflow and analytics standards | [Contributing Guidelines](../CONTRIBUTING.md) |

## Evidence and generated outputs

- **Data quality:** [Data Quality Report](../reports/data_quality_report.md) and [Cleaning Log](../reports/cleaning_log.csv).
- **Model metrics:** `reports/metrics/` contains regression, classification, and recommendation evaluation results.
- **Results overview:** [Results Summary](../reports/results_summary.md).
- **SQL outputs:** `reports/sql_results/` contains the exported results for the documented business queries.
- **Visual evidence:** `reports/figures/` contains EDA and model-evaluation figures.

## Reading model results responsibly

Always read reported metrics alongside their evaluation method, sample size, and baseline. The project documents meaningful limitations: predictive performance is modest for some tasks, and observational patterns should not be interpreted as causal effects. See the [Model Card](../MODEL_CARD.md), [Model Evaluation Guide](MODEL_EVALUATION_GUIDE.md), and [Results Summary](../reports/results_summary.md) before reusing results in presentations or reports.

## Scope of this index

This page is a navigation aid only. It does not change application behaviour, datasets, trained models, SQL logic, or generated analytical results.
