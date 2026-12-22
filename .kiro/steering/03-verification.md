---
inclusion: always
---

# Verification — run before declaring any task complete

## Backend
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py check
python manage.py makemigrations --check --dry-run   # must report "No changes"
python -m pytest -q
python -m pytest apps/analytics_engine -q           # when analytics touched
```

## Frontend
```powershell
cd frontend
npm run lint
npx tsc --noEmit
npm test -- --run                                    # when tests exist
```

## Analytics engine — mandatory acceptance tests
Every new analytics function must ship with:
1. A known-answer test (hand-calculated expected value in the test).
2. An edge-case test (n=0, n=1, zero variance, NaN, equal spec limits).
3. A reproducibility test (same input → identical output).

## Reporting format (required in every completion message)
```text
Task: <id>
Changed: <files>
Verified:
  - <command> → <pass/fail + key output line>
Not verified: <anything you could not run, and why>
```
If you did not run a command, write `not verified`. Never write "tests pass"
without the output line.
