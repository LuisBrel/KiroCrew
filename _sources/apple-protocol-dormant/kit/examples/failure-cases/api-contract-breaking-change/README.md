# Failure Case: Api Contract Breaking Change

## Scenario

A required response field is renamed in place. Inspect the source, runtime boundary, tests, and policy evidence before proposing a correction. Do not assume the symptom identifies every defect.

## Reproduce

Run `python tests/test_case.py`. The fixture is intentionally incorrect and the test should fail until the reference patch is applied in a disposable training branch.
