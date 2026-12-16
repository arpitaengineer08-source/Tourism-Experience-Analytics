# Data Dictionary Navigation Guide

This guide helps readers move from the source dataset definitions to the cleaned analytical data and the SQLite schema. It is a navigation aid; the canonical field inventory remains in the root-level [DATA_DICTIONARY.md](../DATA_DICTIONARY.md).

## Where to start

| If you want to understand… | Open |
|---|---|
| The original Excel files, their row counts and source columns | [Raw files and source fields](../DATA_DICTIONARY.md#raw-files-data-raw-unmodified) |
| The cleaned attraction catalogue and location-resolution fields | [Cleaned attraction master](../DATA_DICTIONARY.md#cleaned-attraction-master-data-processedattractions_mastercsv) |
| The transaction-level analytical table and derived features | [Analytic dataset](../DATA_DICTIONARY.md#analytic-dataset-data-processedanalytic_datasetcsv-one-row-per-transaction) |
| Features created specifically at model-training time | [Model-time features](../DATA_DICTIONARY.md#model-time-features) |
| Physical SQLite table and column names | [SQL schema](../sql/schema.sql) |
| The project-wide data preparation and modelling flow | [Architecture](./ARCHITECTURE.md) |
| Data-quality decisions and validation approach | [Validation and reproducibility](./VALIDATION_AND_REPRODUCIBILITY.md) |

## How the data layers relate

1. **Raw source layer — `data/raw/`:** original Excel workbooks are retained as source inputs. Their fields are listed in the raw-files section of the data dictionary.
2. **Processed layer — `data/processed/`:** cleaning and feature engineering produce the attraction master and transaction-level analytic dataset. The data dictionary describes their columns and important derivations.
3. **Model-time layer:** history-derived features are generated within the modelling workflow. Treat these separately from descriptive aggregates computed over the full dataset; the dictionary explicitly distinguishes them.
4. **SQL layer — `sql/schema.sql`:** the relational database uses SQL-friendly table and column names. Use the schema as the authority for exact SQLite identifiers rather than assuming that CSV column names are identical.

## Important interpretation notes

- The attraction catalogue contains both rated attractions and catalogue-only entries. Do not interpret missing ratings for catalogue-only rows as zero ratings.
- The attraction location correction is documented through the original and corrected city identifiers and the `LocationCorrected` flag. Preserve that distinction when interpreting geography.
- Full-dataset descriptive aggregates are documented as descriptive fields, not model inputs. For leakage-sensitive modelling, consult the model-time feature description and the project architecture.
- The data dictionary is a descriptive reference, not a substitute for the cleaning log, SQL schema, model card or evaluation reports.

## Suggested reading order

For a quick technical review, read: **DATA_DICTIONARY.md → docs/ARCHITECTURE.md → sql/schema.sql → docs/VALIDATION_AND_REPRODUCIBILITY.md**.

For modelling interpretation, add the root-level [MODEL_CARD.md](../MODEL_CARD.md) and the results documented in the [project README](../README.md).

---

*Documentation only. This guide does not modify source code, datasets, trained models or application behaviour.*
