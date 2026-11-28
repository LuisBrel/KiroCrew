"""Schema-validated Vision Analysis endpoint handler (placeholder model) for SOMATIC."""

from __future__ import annotations

import base64
import binascii
from datetime import date
from typing import Any

from plan_engine import validate_food_allowed

VALID_VISION_MODES = ("meal", "water", "label", "scale")
VALID_MIME_TYPES = ("image/jpeg", "image/png", "image/webp", "image/heic")
VALID_MEAL_SLOTS = ("meal_1", "meal_2", "meal_3", "snack")
ALLOWED_VISION_KEYS = {
    "mode",
    "image_base64",
    "mime_type",
    "hint",
    "caption",
    "meal_slot",
    "grams_override",
    "date",
    "mutation_id",
}
MAX_IMAGE_BYTES = 8 * 1024 * 1024

VISION_REQUEST_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["image_base64"],
    "additionalProperties": False,
    "properties": {
        "mode": {"type": "string", "enum": list(VALID_VISION_MODES)},
        "image_base64": {"type": "string", "minLength": 4},
        "mime_type": {"type": "string", "enum": list(VALID_MIME_TYPES)},
        "hint": {"type": "string", "maxLength": 500},
        "caption": {"type": "string", "maxLength": 500},
        "meal_slot": {"type": "string", "enum": list(VALID_MEAL_SLOTS)},
        "grams_override": {"type": "number", "minimum": 1.0, "maximum": 5000.0},
        "date": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
        "mutation_id": {"type": "string"},
    },
}


class VisionValidationError(ValueError):
    """Raised when a POST /vision/analyze JSON payload fails schema validation."""

    def __init__(self, code: str, message: str, *, field: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.field = field
        self.message = message

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "error": self.code,
            "message": self.message,
        }
        if self.field:
            payload["field"] = self.field
        return payload


def _decode_image_base64(raw: str) -> bytes:
    cleaned = raw.strip()
    if "," in cleaned and cleaned.lower().startswith("data:"):
        cleaned = cleaned.split(",", 1)[1].strip()
    if not cleaned:
        raise VisionValidationError("missing_image", "image_base64 must not be empty.", field="image_base64")
    try:
        decoded = base64.b64decode(cleaned, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise VisionValidationError("invalid_base64", "image_base64 is not valid base64 data.", field="image_base64") from exc
    if not decoded:
        raise VisionValidationError("empty_image", "Decoded image payload is empty.", field="image_base64")
    if len(decoded) > MAX_IMAGE_BYTES:
        raise VisionValidationError("image_exceeds_8mb", "Decoded image exceeds the 8 MiB maximum limit.", field="image_base64")
    return decoded


def validate_vision_request(data: object) -> dict[str, Any]:
    """Validate and normalize a POST /vision/analyze JSON request against VISION_REQUEST_SCHEMA."""
    if not isinstance(data, dict):
        raise VisionValidationError("invalid_json_object", "Request body must be a JSON object.")

    unknown_keys = sorted(set(data.keys()) - ALLOWED_VISION_KEYS)
    if unknown_keys:
        raise VisionValidationError(
            "unexpected_field",
            f"Unsupported field(s): {', '.join(unknown_keys)}",
            field=unknown_keys[0],
        )

    raw_image = data.get("image_base64")
    if not isinstance(raw_image, str) or not raw_image.strip():
        raise VisionValidationError("missing_image", "Field 'image_base64' is required and must be a non-empty string.", field="image_base64")
    decoded = _decode_image_base64(raw_image)

    raw_mode = data.get("mode", "meal")
    if not isinstance(raw_mode, str) or raw_mode not in VALID_VISION_MODES:
        raise VisionValidationError(
            "invalid_mode",
            f"Field 'mode' must be one of: {', '.join(VALID_VISION_MODES)}.",
            field="mode",
        )

    mime_type = data.get("mime_type", "image/jpeg")
    if not isinstance(mime_type, str) or mime_type not in VALID_MIME_TYPES:
        raise VisionValidationError(
            "invalid_mime_type",
            f"Field 'mime_type' must be one of: {', '.join(VALID_MIME_TYPES)}.",
            field="mime_type",
        )

    meal_slot = data.get("meal_slot", "meal_2")
    if not isinstance(meal_slot, str) or meal_slot not in VALID_MEAL_SLOTS:
        raise VisionValidationError(
            "invalid_meal_slot",
            f"Field 'meal_slot' must be one of: {', '.join(VALID_MEAL_SLOTS)}.",
            field="meal_slot",
        )

    hint_raw = data.get("hint") if data.get("hint") is not None else data.get("caption")
    hint = ""
    if hint_raw is not None:
        if not isinstance(hint_raw, str):
            raise VisionValidationError("invalid_hint", "Field 'hint' must be a string.", field="hint")
        if len(hint_raw) > 500:
            raise VisionValidationError("hint_too_long", "Field 'hint' must be <= 500 characters.", field="hint")
        hint = hint_raw.strip()

    grams_override: float | None = None
    if data.get("grams_override") is not None:
        raw_g = data["grams_override"]
        if isinstance(raw_g, bool):
            raise VisionValidationError("invalid_grams_override", "Field 'grams_override' must be a number.", field="grams_override")
        try:
            grams_override = float(raw_g)
        except (TypeError, ValueError) as exc:
            raise VisionValidationError("invalid_grams_override", "Field 'grams_override' must be a number.", field="grams_override") from exc
        if not (1.0 <= grams_override <= 5000.0):
            raise VisionValidationError("out_of_range_grams_override", "Field 'grams_override' must be between 1 and 5000.", field="grams_override")

    if data.get("mutation_id") is not None and not isinstance(data["mutation_id"], str):
        raise VisionValidationError("invalid_mutation_id", "Field 'mutation_id' must be a string.", field="mutation_id")

    req_date: str | None = None
    if data.get("date") is not None:
        raw_date = data["date"]
        if not isinstance(raw_date, str):
            raise VisionValidationError("invalid_date", "Field 'date' must be an ISO YYYY-MM-DD string.", field="date")
        try:
            date.fromisoformat(raw_date)
        except ValueError as exc:
            raise VisionValidationError("invalid_date", "Field 'date' must be a valid ISO YYYY-MM-DD date.", field="date") from exc
        req_date = raw_date

    return {
        "mode": raw_mode,
        "mime_type": mime_type,
        "image_bytes": len(decoded),
        "hint": hint,
        "meal_slot": meal_slot,
        "grams_override": grams_override,
        "date": req_date,
    }


def _scale_item(item: dict[str, Any], scale: float) -> dict[str, Any]:
    scaled = dict(item)
    for field in ("estimated_grams", "kcal", "protein_g", "carbs_g", "fat_g", "sfa_g", "fiber_g", "soluble_fiber_g"):
        if field in scaled and scaled[field] is not None:
            scaled[field] = round(float(scaled[field]) * scale, 1)
    if "estimated_grams" in scaled:
        scaled["portion_label"] = f"{scaled['estimated_grams']:g} g estimate"
    return scaled


def analyze_vision_payload(data: object) -> dict[str, Any]:
    """Validate POST /vision/analyze payload and return deterministic placeholder analysis."""
    req = validate_vision_request(data)
    mode = req["mode"]
    hint = req["hint"]
    hint_l = hint.lower()
    grams_override = req["grams_override"]

    if hint:
        ok, reason = validate_food_allowed(hint, hint)
        if not ok:
            raise VisionValidationError(
                "dietary_ban_violation",
                reason or "Input matches a Somatic dietary exclusion.",
                field="hint",
            )

    base_meta = {
        "ok": True,
        "is_placeholder": True,
        "provider": "somatic-vision-placeholder-v1",
        "schema_version": "1.0",
        "mode": mode,
        "date": req["date"],
        "meal_slot": req["meal_slot"],
        "image_bytes": req["image_bytes"],
        "mime_type": req["mime_type"],
        "water_estimate": None,
        "label_nutrition": None,
        "scale_reading": None,
    }

    zero_totals = {
        "kcal": 0.0,
        "protein_g": 0.0,
        "carbs_g": 0.0,
        "fat_g": 0.0,
        "sfa_g": 0.0,
        "fiber_g": 0.0,
        "soluble_fiber_g": 0.0,
    }

    if mode == "water":
        estimated_ml = round(grams_override) if grams_override else (750 if "bottle" in hint_l else 500)
        beverage = "green_tea" if "tea" in hint_l else "electrolytes" if "electrolyte" in hint_l else "water"
        container = "1.5 L Bottle (Placeholder)" if "bottle" in hint_l else "Glass / Bottle (Placeholder)"
        return {
            **base_meta,
            "detected_type": "water",
            "confidence": 0.91,
            "requires_cooked_dry_confirmation": False,
            "summary": f"Placeholder vision estimate: {estimated_ml} ml {beverage.replace('_', ' ')} detected.",
            "detected_items": [],
            "water_estimate": {
                "amount_ml": estimated_ml,
                "container_type": container,
                "beverage_type": beverage,
                "confidence": 0.91,
            },
            "totals": zero_totals,
            "warnings": ["Placeholder vision analyzer active — confirm hydration volume before logging."],
        }

    if mode == "scale":
        weight_kg = round(grams_override / 100.0, 1) if grams_override and grams_override >= 3000 else 101.4
        return {
            **base_meta,
            "detected_type": "scale",
            "confidence": 0.89,
            "requires_cooked_dry_confirmation": False,
            "summary": f"Placeholder body scale reading: {weight_kg:.1f} kg.",
            "detected_items": [],
            "scale_reading": {
                "weight_kg": weight_kg,
                "confidence": 0.89,
                "unit": "kg",
            },
            "totals": zero_totals,
            "warnings": ["Placeholder scale OCR — confirm weight in the Body tab before saving."],
        }

    if mode == "label":
        grams = round(grams_override, 1) if grams_override else 150.0
        scale = grams / 100.0
        label_name = hint or "Milbona Skyr Natural 0% (Label Scan Placeholder)"
        label_nutrition: dict[str, Any] = {
            "product_name": label_name,
            "serving_grams": grams,
            "kcal_per_100g": 59.0,
            "protein_per_100g": 10.3,
            "carbs_per_100g": 3.6,
            "fat_per_100g": 0.4,
            "sfa_per_100g": 0.1,
            "fiber_per_100g": 0.0,
            "soluble_fiber_per_100g": 0.0,
            "epa_dha_mg_per_100g": 0.0,
            "nova_group": 1,
            "additives": [],
            "confidence": 0.86,
        }
        totals = {
            "kcal": round(label_nutrition["kcal_per_100g"] * scale, 1),
            "protein_g": round(label_nutrition["protein_per_100g"] * scale, 1),
            "carbs_g": round(label_nutrition["carbs_per_100g"] * scale, 1),
            "fat_g": round(label_nutrition["fat_per_100g"] * scale, 1),
            "sfa_g": round(label_nutrition["sfa_per_100g"] * scale, 1),
            "fiber_g": 0.0,
            "soluble_fiber_g": 0.0,
        }
        return {
            **base_meta,
            "detected_type": "label",
            "confidence": 0.86,
            "requires_cooked_dry_confirmation": False,
            "summary": f"Placeholder label OCR: {label_name} ({grams:g} g -> {totals['kcal']} kcal).",
            "label_nutrition": label_nutrition,
            "detected_items": [
                {
                    "food_id": "milbona_skyr_natural",
                    "name": label_name,
                    "portion_label": f"{grams:g} g serving",
                    "estimated_grams": grams,
                    "kcal": totals["kcal"],
                    "protein_g": totals["protein_g"],
                    "carbs_g": totals["carbs_g"],
                    "fat_g": totals["fat_g"],
                    "sfa_g": totals["sfa_g"],
                    "fiber_g": totals["fiber_g"],
                    "soluble_fiber_g": totals["soluble_fiber_g"],
                    "confidence": 0.86,
                    "cooked_state_note": "ready-to-eat",
                }
            ],
            "totals": totals,
            "warnings": ["Placeholder OCR result — verify product label grams & ingredients before logging."],
        }

    # mode == "meal"
    protein_item = {
        "food_id": "salmon_wild" if "salmon" in hint_l else "chicken_breast",
        "name": "Wild Salmon Fillet (Cooked)" if "salmon" in hint_l else "Chicken Breast (Grilled)",
        "portion_label": "180 g cooked fillet",
        "estimated_grams": 180.0,
        "kcal": 328.0 if "salmon" in hint_l else 297.0,
        "protein_g": 36.7 if "salmon" in hint_l else 55.8,
        "carbs_g": 0.0,
        "fat_g": 18.7 if "salmon" in hint_l else 6.5,
        "sfa_g": 3.4 if "salmon" in hint_l else 1.8,
        "fiber_g": 0.0,
        "soluble_fiber_g": 0.0,
        "confidence": 0.87,
        "cooked_state_note": "cooked weight",
    }
    starch_item = {
        "food_id": "quinoa_cooked",
        "name": "Quinoa (Cooked)",
        "portion_label": "200 g cooked (~67 g dry)",
        "estimated_grams": 200.0,
        "kcal": 240.0,
        "protein_g": 8.8,
        "carbs_g": 42.6,
        "fat_g": 3.8,
        "sfa_g": 0.4,
        "fiber_g": 5.6,
        "soluble_fiber_g": 1.6,
        "confidence": 0.81,
        "cooked_state_note": "confirm cooked vs dry (3x water absorption)",
    }
    veg_item = {
        "food_id": "spinach_steamed",
        "name": "Spinach + Broccoli (Steamed)",
        "portion_label": "180 g steamed",
        "estimated_grams": 180.0,
        "kcal": 48.0,
        "protein_g": 5.1,
        "carbs_g": 6.8,
        "fat_g": 0.6,
        "sfa_g": 0.1,
        "fiber_g": 4.4,
        "soluble_fiber_g": 1.8,
        "confidence": 0.84,
        "cooked_state_note": "steamed",
    }

    items: list[dict[str, Any]] = [protein_item, starch_item, veg_item]
    if grams_override:
        base_total_g = sum(float(it["estimated_grams"]) for it in items)
        ratio = grams_override / base_total_g if base_total_g > 0 else 1.0
        items = [_scale_item(it, ratio) for it in items]

    totals = {
        key: round(sum(float(it.get(key, 0.0) or 0.0) for it in items), 1)
        for key in ("kcal", "protein_g", "carbs_g", "fat_g", "sfa_g", "fiber_g", "soluble_fiber_g")
    }
    return {
        **base_meta,
        "detected_type": "meal",
        "confidence": 0.84,
        "requires_cooked_dry_confirmation": True,
        "summary": (
            f"Placeholder plate scan: ~{round(totals['kcal'])} kcal · "
            f"{round(totals['protein_g'])}g P · SFA {totals['sfa_g']:.1f}g"
        ),
        "detected_items": items,
        "totals": totals,
        "warnings": [
            "Placeholder vision estimate — confirm cooked vs. dry quinoa weight before logging.",
        ],
    }
