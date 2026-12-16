# Contribution Guidelines

Thank you for considering a contribution to Tourism Intelligence — Tourism Experience Analytics.

This repository is an analytics and machine-learning portfolio project. Contributions should preserve reproducibility, transparent evaluation, and honest communication of data limitations.

## Getting started

1. Fork the repository and create a focused branch from `main`.
2. Set up Python using the versions documented in the README.
3. Install dependencies with `python -m pip install -r requirements.txt`.
4. Run the existing test suite before making changes:

   ```bash
   python -m pytest -q
   ```

5. Make one logically scoped change and add or update tests where appropriate.

## Analytics and modelling standards

- Keep raw source files immutable. Put transformations in the documented pipeline.
- Validate keys, ranges, missing values, and referential integrity before analysis.
- Prevent target leakage: fit preprocessing only on training data and do not use information unavailable at prediction time.
- Compare models with simple, clearly stated baselines and use held-out evaluation data.
- Report the metric, split strategy, sample size, and relevant limitations together.
- Do not describe association as causation or weak predictive performance as production-ready.
- Do not fabricate dataset rows, model results, screenshots, or business findings.

## Code and documentation

- Prefer small, readable functions with clear names and explicit assumptions.
- Keep paths configurable and relative to the project rather than machine-specific.
- Update the README or relevant documentation when commands, outputs, schemas, or model behaviour change.
- Add deterministic tests for data cleaning, feature engineering, SQL, and recommendation behaviour where practical.
- Keep generated datasets, credentials, local environments, and machine-specific files out of commits.

## Pull requests

A useful pull request includes:

- A concise description of the problem and proposed change.
- The files or pipeline stages affected.
- Tests and commands run, with their results.
- Any change to metrics, assumptions, or known limitations.
- Screenshots for user-visible dashboard changes, when available.

Please keep pull requests focused and be open to review feedback. Contributions should improve correctness, reproducibility, usability, or the clarity of the project's evidence.
