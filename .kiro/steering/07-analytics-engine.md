---
inclusion: fileMatch
fileMatchPattern: "backend/apps/analytics_engine/**"
---

# Analytics engine — deterministic, tested, never approximated

This package is the **only** place statistics are computed (R-02).

## Service inventory (one file per service — do not merge)
| File | Owns |
|---|---|
| `spc_service.py` | X-bar/R, I-MR, p, np, c, u charts |
| `capability_service.py` | Cp, Cpk, Pp, Ppk |
| `msa_service.py` | Gage R&R, attribute agreement |
| `yield_service.py` | FPY, rolled throughput yield |
| `oee_service.py` | Availability × Performance × Quality |
| `pareto_service.py` | Defect frequency + cumulative % |
| `takt_service.py` | Takt vs cycle time |
| `bottleneck_service.py` | Throughput, station constraint |
| `fmea_service.py` | Severity / Occurrence / Detection / Action Priority |
| `capacity_service.py` | Available / required capacity, utilization, cushion, gap, throughput, labor and equipment capacity (ERD 9.3) |
| `forecast_service.py` | Naive, moving average and seasonal naive forecasts; MAPE and bias |
| `scenario_service.py` | Deterministic what-if recalculation through `capacity_service` (no random sampling) |
| `kpi_test_service.py` | Two-sample t-test, two-proportion test, control-chart shift test for KPI change |

| `multivariate_service.py` | PCA and PLS anomaly scoring, contributing-signal attribution, recipe-aware comparison (autoencoder: Phase 4) — spec 08 |
| `msa_health_service.py` | Gage R&R drift, calibration status, measurement variation trends — spec 08 |
| `virtual_metrology_service.py` | Prediction models, validation metrics, prediction confidence (Phase 4) — spec 08 |
| `golden_profile_service.py` | Best-run identification, stability check, proposed centerlines and limits — spec 09 |
| `pattern_detection_service.py` | Recurring issue, emerging risk and repeated root-cause detection with explanation — spec 05 |
| `effectiveness_service.py` | Wraps `kpi_test_service`; classifies meaningful change, temporary fluctuation or inconclusive — spec 05 |

Models trained with randomness store their seed, so retraining on the same data reproduces them (R-14).
Golden profile limits are proposals; control limits always come from `spc_service` (ADR-010).

Statistics not in this table need an ADR before they are built (R-17).

## Function contract (every service)
- Pure function. Input: list/array of values + params. Output: plain dict.
- No DB access inside the function. No LLM calls. No network calls.
- Raise `ValueError` with a specific message for invalid input
  (e.g., `< 2` measurements, non-finite values, `lower_spec >= upper_spec`,
  zero sigma).
- Return `sample_size`, `mean`, `std_dev`, and any spec-derived values
  **as floats**, plus the method name.
- Never silently drop NaN or outliers — either raise or return an explicit
  `"excluded_count"` field with a documented rule.
- Include the estimator used in the return dict (e.g., `sigma_estimator`).

## Capability rule (from the source docs)
`Cp`/`Cpk` are not meaningful on an unstable process. `capability_service`
must accept a `process_stable: bool` argument and return
`{"interpretable": false, "reason": "..."}` when false. Never return a
capability number labeled "capable" without this gate.

## Tests are mandatory and live next to the service
`test_<service>.py` must contain:
1. Known-answer test — expected value computed by hand and written in the test.
2. Edge-case tests — n=0, n=1, zero variance, NaN, bad spec limits.
3. Reproducibility test — same input twice → identical output.
4. A test that asserts the function raises on invalid input.

Do not ship a service without all four. (R-09, R-14)
