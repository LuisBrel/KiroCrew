from __future__ import annotations
import itertools, json

matrix = {
    "appearance": ["light", "dark"],
    "content_size": ["default", "accessibility_large"],
    "direction": ["ltr", "rtl"],
    "device": ["small_iphone", "large_iphone", "ipad_split", "mac"],
    "state": ["loading", "empty", "populated", "partial", "disabled", "failed"],
}
keys = list(matrix)
full = [dict(zip(keys, values, strict=True)) for values in itertools.product(*(matrix[key] for key in keys))]
print(json.dumps({"case_count": len(full), "cases": full}, indent=2))
