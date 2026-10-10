#!/usr/bin/env python3
"""Compatibility entry point; all checks are maintained in check_kit.py."""
import json
from check_kit import validate
from kitlib import KIT_ROOT
if __name__=='__main__':
    e,c=validate(KIT_ROOT);print(json.dumps({'kit_integrity':'FAIL' if e else 'PASS','stats':c,'errors':e},indent=2));raise SystemExit(1 if e else 0)
