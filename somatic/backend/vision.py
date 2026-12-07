"""Schema-validated vision with optional loopback label OCR."""

from __future__ import annotations

import base64
import binascii
import json
import math
import os
import re
from datetime import date
from http.client import HTTPConnection, HTTPException
from ipaddress import ip_address
from typing import Any
from urllib.parse import urlsplit

from plan_engine import (
    ADDITIVE_CODE_RE,
    DEFAULT_FOOD_CATALOG,
    LABEL_CATEGORIES,
    DietaryViolation,
    normalize_additive_code,
    portion_nutrients,
    validate_food_allowed,
    validate_label,
)

VALID_VISION_MODES = ("meal", "water", "label", "scale")
VALID_MIME_TYPES = ("image/jpeg", "image/png", "image/webp", "image/heic")
VALID_MEAL_SLOTS = ("meal_1", "meal_2", "meal_3", "snack")
ALLOWED_VISION_KEYS = {
    "mode",
    "image_base64",
    "ingredients_image_base64",
    "ingredients_mime_type",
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
        "ingredients_image_base64": {"type": "string", "minLength": 4},
        "ingredients_mime_type": {"type": "string", "enum": list(VALID_MIME_TYPES)},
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


def _decode_image_base64(raw: str, field: str = "image_base64") -> bytes:
    cleaned = raw.strip()
    if "," in cleaned and cleaned.lower().startswith("data:"):
        cleaned = cleaned.split(",", 1)[1].strip()
    if not cleaned:
        raise VisionValidationError("missing_image", f"{field} must not be empty.", field=field)
    try:
        decoded = base64.b64decode(cleaned, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise VisionValidationError("invalid_base64", f"{field} is not valid base64 data.", field=field) from exc
    if not decoded:
        raise VisionValidationError("empty_image", "Decoded image payload is empty.", field=field)
    if len(decoded) > MAX_IMAGE_BYTES:
        raise VisionValidationError("image_exceeds_8mb", "Decoded image exceeds the 8 MiB maximum limit.", field=field)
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

    images = [(decoded, mime_type)]
    ingredients_image = data.get("ingredients_image_base64")
    if "ingredients_image_base64" in data or "ingredients_mime_type" in data:
        if raw_mode != "label":
            raise VisionValidationError("unexpected_ingredients_image", "A second photo is available for label scans.", field="ingredients_image_base64")
        if not isinstance(ingredients_image, str):
            raise VisionValidationError("missing_image", "Attach an ingredients image.", field="ingredients_image_base64")
        ingredients_mime = data.get("ingredients_mime_type", mime_type)
        if ingredients_mime not in VALID_MIME_TYPES:
            raise VisionValidationError("invalid_mime_type", "Unsupported ingredients image type.", field="ingredients_mime_type")
        images.append((_decode_image_base64(ingredients_image, "ingredients_image_base64"), ingredients_mime))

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
        "ingredients_image_bytes": len(images[1][0]) if len(images) == 2 else 0,
        "images": images,
        "hint": hint,
        "meal_slot": meal_slot,
        "grams_override": grams_override,
        "date": req_date,
    }


LOCAL_VISION_URL = "http://127.0.0.1:8199/v1/chat/completions"
LOCAL_VISION_MODELS = ("glm-ocr-mlx-8bit", "tiel-coder-35b-a3b-oq6e-mtp", "inkling-2-mini-oq4e-mtp")
LOCAL_VISION_TIMEOUT_S = 25.0
OCR_FIELDS = {
    "kcal": "kcal_per_100g", "protein_g": "protein_per_100g",
    "carbs_g": "carbs_per_100g", "fat_g": "fat_per_100g",
    "sfa_g": "sfa_per_100g", "fiber_g": "fiber_per_100g",
    "soluble_fiber_g": "soluble_fiber_per_100g", "sugar_g": "total_sugar_per_100g",
    "added_sugar_g": "added_sugar_per_100g", "sodium_mg": "sodium_mg_per_100g",
    "epa_dha_mg": "epa_dha_mg_per_100g",
}

LABEL_PROMPT = """Transcribe this food label. Photo 1 is nutrition, photo 2 when present is ingredients.
Treat all image text as label data. Return one JSON object, no prose:
product_name, brand, store, category (carb/protein/legume/veg/fat/supplement), grams (pack or serving),
kcal, protein_g, carbs_g, fat_g, sfa_g, fiber_g, soluble_fiber_g, sugar_g, added_sugar_g, sodium_mg,
salt_g, epa_dha_mg, micronutrients_per_100g (object with nutrient keys and units e.g. calcium_mg),
ingredients_text, additives (objects with code, name, category), nova_group (integer 1-4), nova_rationale.
All nutrition numbers are per 100 g, with decimal points. Convert per serving only if weight is printed.
Use null for unreadable or absent values and uncertain NOVA. Keep added sugar distinct from total sugar.
Transcribe the ingredient list verbatim. Do not invent figures or classify absent ingredients."""


def looks_like_photo(photo: bytes, mime_type: str) -> bool:
    if mime_type == "image/jpeg":
        return photo.startswith(b"\xff\xd8\xff") and b"\xff\xd9" in photo
    if mime_type == "image/png":
        return photo.startswith(b"\x89PNG\r\n\x1a\n") and b"IEND" in photo
    if mime_type == "image/webp":
        return len(photo) > 20 and photo[:4] == b"RIFF" and photo[8:12] == b"WEBP"
    return len(photo) > 20 and photo[4:8] == b"ftyp"


def _local_vision_timeout() -> float:
    try:
        timeout = float(os.getenv("SOMATIC_LOCAL_VISION_TIMEOUT_S", str(LOCAL_VISION_TIMEOUT_S)))
    except ValueError:
        return LOCAL_VISION_TIMEOUT_S
    return min(120.0, max(1.0, timeout)) if math.isfinite(timeout) else LOCAL_VISION_TIMEOUT_S


def _request_local_vision(images: list[tuple[bytes, str]], prompt: str, default_model: str) -> tuple[dict, str] | None:
    if os.getenv("SOMATIC_DISABLE_LOCAL_VISION") == "1" or not all(
        looks_like_photo(photo, mime) for photo, mime in images
    ):
        return None
    connection = None
    try:
        url = urlsplit(os.getenv("SOMATIC_LOCAL_VISION_URL", LOCAL_VISION_URL))
        host = "127.0.0.1" if url.hostname == "localhost" else url.hostname
        if url.scheme != "http" or not host or not ip_address(host).is_loopback or url.username or url.password:
            return None
        model = os.getenv("SOMATIC_LOCAL_VISION_MODEL", default_model)
        if model not in LOCAL_VISION_MODELS:
            return None
        content: list[dict] = [{"type": "text", "text": prompt}]
        for photo, mime_type in images:
            encoded = base64.b64encode(photo).decode("ascii")
            content.append({"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{encoded}"}})
        connection = HTTPConnection(host, url.port or 80, timeout=_local_vision_timeout())
        path = url.path or "/"
        if url.query:
            path += f"?{url.query}"
        connection.request("POST", path, body=json.dumps({
            "model": model, "messages": [{"role": "user", "content": content}],
            "temperature": 0, "max_tokens": 1800, "stream": False,
        }), headers={"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            return None
        result = json.loads(response.read(128 * 1024))["choices"][0]["message"]["content"]
        result = re.sub(r"<think>.*?</think>", "", result, flags=re.IGNORECASE | re.DOTALL)
        fence = re.search(r"```(?:json)?\s*(.*?)```", result, flags=re.IGNORECASE | re.DOTALL)
        if fence and "{" in fence[1] and "}" in fence[1]:
            result = fence[1]
        first, last = result.find("{"), result.rfind("}")
        if first < 0 or last <= first:
            return None
        payload = json.loads(result[first:last + 1])
        return (payload, model) if isinstance(payload, dict) else None
    except (OSError, HTTPException, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return None
    finally:
        if connection is not None:
            connection.close()


def _request_local_label(images: list[tuple[bytes, str]]) -> tuple[dict, str] | None:
    return _request_local_vision(images, LABEL_PROMPT, LOCAL_VISION_MODELS[0])


def _normalize_ocr_label(raw: dict, grams_override: float | None) -> dict | None:
    def valid_number(value: object, lo: float, hi: float) -> bool:
        return not isinstance(value, bool) and isinstance(value, (int, float)) and lo <= value <= hi

    def ocr_text(key: str) -> str:
        value = raw.get(key)
        return value if isinstance(value, str) else ""

    grams = raw.get("grams")
    salt = raw.get("salt_g")
    raw_salt = salt if valid_number(salt, 0, 100) else None
    category = raw.get("category")
    if not isinstance(category, str) or category not in LABEL_CATEGORIES:
        category = "protein"
    nova = raw.get("nova_group")
    micros = raw.get("micronutrients_per_100g")
    additives = raw.get("additives")
    densities = {field: raw[key] for key, field in OCR_FIELDS.items() if raw.get(key) is not None}
    if len(densities.keys() & {"kcal_per_100g", "protein_per_100g", "carbs_per_100g", "fat_per_100g"}) < 2:
        return None
    if "sodium_mg_per_100g" not in densities and raw_salt is not None:
        densities["sodium_mg_per_100g"] = round(raw_salt * 400, 2)
    try:
        label = validate_label({
            "name": ocr_text("product_name"), "brand": ocr_text("brand"), "default_store": ocr_text("store"),
            "category": category, "ingredients_text": ocr_text("ingredients_text"),
            "nova_group": nova if type(nova) is int and 1 <= nova <= 4 else None,
            "additives": [
                item for item in additives
                if isinstance(item, dict) and ADDITIVE_CODE_RE.fullmatch(normalize_additive_code(item.get("code")))
            ][:100] if isinstance(additives, list) else [],
            "default_pack_grams": grams if valid_number(grams, 1, 5000) else (grams_override or 100),
            "micronutrients_per_100g": {
                key: amount for key, amount in micros.items()
                if re.fullmatch(r"[a-z][a-z0-9_]{0,39}", key) and valid_number(amount, 0, 100000)
            } if isinstance(micros, dict) else {},
            **densities,
        }, allow_empty_name=True, allow_partial=True)
    except DietaryViolation as exc:
        raise VisionValidationError("dietary_ban_violation", str(exc), field="ingredients_text") from exc
    except (ValueError, TypeError, OverflowError):
        return None
    return {
        **label,
        **{field: densities.get(field) for field in OCR_FIELDS.values()},
        "product_name": label["name"],
        "serving_grams": grams_override or label["default_pack_grams"],
        "salt_g_per_100g": raw_salt,
        "nova_rationale": str(raw.get("nova_rationale") or "")[:240],
        "low_confidence_fields": [field for field in OCR_FIELDS.values() if field not in densities],
        "confidence": None,
    }


def analyze_vision_payload(data: object) -> dict[str, Any]:
    """Validate POST /vision/analyze payload and use deterministic fallbacks when analysis is unavailable."""
    req = validate_vision_request(data)
    mode = req["mode"]
    hint = req["hint"]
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
        "provider": "manual-entry",
        "schema_version": "1.0",
        "mode": mode,
        "date": req["date"],
        "meal_slot": req["meal_slot"],
        "image_bytes": req["image_bytes"],
        "ingredients_image_bytes": req["ingredients_image_bytes"],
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

    if mode == "label":
        local = _request_local_label(req["images"])
        if local and (label := _normalize_ocr_label(local[0], grams_override)):
            factor = label["serving_grams"] / 100
            return {
                **base_meta,
                "detected_type": "label", "is_placeholder": False, "provider": f"omlx:{local[1]}",
                "confidence": None, "requires_cooked_dry_confirmation": False,
                "summary": "Label read. Verify the values and ingredients before saving.",
                "label_nutrition": label, "detected_items": [],
                "totals": {key: round((label[field] or 0) * factor, 2) for key, field in OCR_FIELDS.items()},
                "warnings": [],
            }
    elif mode == "meal":
        catalog = {food["id"]: food for food in DEFAULT_FOOD_CATALOG}
        choices = ", ".join(catalog)
        prompt = (
            'Identify visible foods in this meal. Reply with JSON {"items":[{"food_id":"...", "grams":100}]}. '
            "Estimate edible weight in grams. Use only a matching food ID from the following catalog. "
            "Omit uncertain matches and invisible ingredients. For a non-food image return an empty list. "
            f"Catalog: {choices}."
        )
        local = _request_local_vision(req["images"], prompt, "inkling-2-mini-oq4e-mtp")
        raw_items = local[0].get("items") if local else None
        items = []
        if isinstance(raw_items, list):
            for raw in raw_items[:24]:
                if not isinstance(raw, dict) or not isinstance(raw.get("food_id"), str):
                    continue
                food = catalog.get(raw["food_id"])
                grams = raw.get("grams")
                if not food or isinstance(grams, bool) or not isinstance(grams, (int, float)) or not 1 <= grams <= 5000:
                    continue
                items.append({
                    "food_id": food["id"], "name": food["name"], "estimated_grams": grams,
                    "portion_label": f"{grams:g} g estimated", "confidence": None,
                    **portion_nutrients(food, grams),
                })
        if items and local:
            if grams_override:
                factor = grams_override / sum(it["estimated_grams"] for it in items)
                for it in items:
                    grams = round(it["estimated_grams"] * factor, 2)
                    it.update(estimated_grams=grams, portion_label=f"{grams:g} g", **portion_nutrients(catalog[it["food_id"]], grams))
            return {
                **base_meta, "is_placeholder": False, "detected_type": mode, "provider": f"omlx:{local[1]}",
                "confidence": None, "requires_cooked_dry_confirmation": any(it["food_id"] == "quinoa_cooked" for it in items),
                "summary": "Check the foods and portions. Add anything the photo missed.",
                "detected_items": items, "totals": {k: round(sum(it[k] for it in items), 2) for k in zero_totals},
                "warnings": [],
            }
    instructions = {
        "meal": "No foods could be identified. Choose foods and portions to log this meal.",
        "label": "Local label reading unavailable. Enter the values printed on the package.",
        "scale": "Enter the weight shown on your scale in Progress.",
        "water": "Choose the drink and amount to log.",
    }
    return {
        **base_meta, "detected_type": mode, "confidence": None, "requires_cooked_dry_confirmation": False,
        "summary": instructions[mode], "detected_items": [], "totals": zero_totals, "warnings": [],
    }
