# Testing and Quality

## Run unit tests

```bash
python -m pytest
```

## Run analyzer-specific tests

```bash
python -m pytest analysis_service/test_analyzer.py
```

## Run dashboard verification helper

```bash
python dashboard/verify_dashboard_logic.py
```

## Run attack simulation

```bash
python attack_simulation.py
```

## Quality gates

```bash
black --check .
ruff check .
mypy analysis_service alerting_service dashboard sample_app attack_simulation.py generate_test_alert.py
bandit -r analysis_service alerting_service dashboard sample_app -ll
```

## CI

GitHub Actions workflow is in .github/workflows/quality.yml and runs all mandatory gates on push and pull requests.
