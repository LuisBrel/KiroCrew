#!/usr/bin/env python3
"""Run the imported regression suite; an empty or skipped suite is not a pass."""
from __future__ import annotations
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]


def evaluate(suite: unittest.TestSuite, stream=None) -> dict:
    discovered=suite.countTestCases()
    if discovered<1:
        raise ValueError('The app-kit regression suite is empty')
    result=unittest.TextTestRunner(stream=stream or sys.stderr,verbosity=1).run(suite)
    passed=result.wasSuccessful() and result.testsRun==discovered and not result.skipped
    return {'status':'PASS' if passed else 'FAIL','discovered':discovered,'executed':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped)}


def main() -> int:
    scripts=ROOT/'app-kit/scripts'
    sys.path.insert(0,str(scripts))
    try:
        suite=unittest.defaultTestLoader.discover(str(scripts),pattern='test_*.py')
        result=evaluate(suite)
    except Exception as error:
        print(json.dumps({'status':'FAIL','error':str(error)}));return 1
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS' else 1

if __name__=='__main__':raise SystemExit(main())
