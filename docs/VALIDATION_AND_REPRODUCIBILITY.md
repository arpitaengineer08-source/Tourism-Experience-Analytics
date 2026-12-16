# Validation and Reproducibility Guide

This guide documents how to validate the existing Tourism Experience Analytics project without changing its application code, datasets, trained models, or analysis outputs.

## Scope

The checks below are intended for contributors and reviewers who want to confirm that the committed project artifacts are present and that core data, model, SQL, and application contracts remain intact.

## Environment

Use the Python version and installation instructions in the root [README](../README.md). From the repository root, install the pinned project dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run the automated tests

Run the full suite:

```bash
python -m pytest -q
```

The test suite is organised by responsibility:

| Test module | Validation focus |
|---|---|
| `tests/test_data_pipeline.py` | Data preparation and transformation behaviour |
| `tests/test_models.py` | Model and recommendation-related contracts |
| `tests/test_sql.py` | SQL schema, query outputs, and database behaviour |
| `tests/test_artifacts.py` | Required generated artifacts and metadata |
| `tests/test_app.py` | Application-level behaviour |

Run one module when investigating a focused failure, for example:

```bash
python -m pytest -q tests/test_sql.py
```

## Validate committed artifacts

The repository includes a dedicated artifact validator:

```bash
python -m scripts.validate_artifacts
```

Use the project setup/orchestration instructions in the README when a full rebuild is intended. A rebuild can regenerate processed data, metrics, figures, database files, and model artifacts; do not run it merely as a lightweight documentation check.

## Review model evidence

Before interpreting model performance, inspect the metric files together with the methodology and limitations documented in:

- [Model card](../MODEL_CARD.md)
- [Results summary](../reports/results_summary.md)
- `reports/metrics/regression_metrics.json`
- `reports/metrics/classification_metrics.json`
- `reports/metrics/recommendation_metrics.json`

Always report the evaluation split, sample size, baseline, and metric together. In particular, do not present weak predictive performance as production-ready capability or treat observational associations as causal effects.

## Review data and SQL evidence

- [Data dictionary](../DATA_DICTIONARY.md) describes the dataset fields.
- [Data quality report](../reports/data_quality_report.md) records cleaning decisions and known source-data limitations.
- [SQL documentation](../sql/SQL_DOCUMENTATION.md) explains the relational schema and business queries.
- `reports/sql_results/` contains the committed query result extracts.

## Pull request checklist

- [ ] The change is limited to its stated scope.
- [ ] Raw source data and existing generated artifacts are unchanged unless the task explicitly requires regeneration.
- [ ] Relevant tests were run and their exact result is included in the PR.
- [ ] Any changed metric is accompanied by its evaluation method and baseline.
- [ ] Documentation reflects the actual behaviour of the repository.
- [ ] No credentials, local environment folders, or machine-specific paths were added.

## Documentation-only changes

For a documentation-only pull request, state explicitly that application source, tests, datasets, model files, and generated analytical outputs were not modified. Avoid claiming that tests passed unless they were actually run.
