"""Validate photo review, local recognition and confirmed nutrition."""

from __future__ import annotations

import base64
import json

import pytest
import vision
from conftest import API_PREFIX, SomaticClient
from vision import MAX_IMAGE_BYTES

VISION = f"{API_PREFIX}/vision/analyze"
IMAGE = base64.b64encode(b"\xff\xd8somatic-jpeg").decode()


@pytest.mark.parametrize("mode", ["meal", "water", "label", "scale"])
def test_unrecognized_photo_has_no_savable_values(api: SomaticClient, mode: str) -> None:
    result = api.request("POST", VISION, {"mode": mode, "image_base64": IMAGE}).json()
    assert result["provider"] == "manual-entry"
    assert result["is_placeholder"] and result["confidence"] is None
    assert not result["detected_items"] and result["totals"]["kcal"] == 0
    assert all(result[field] is None for field in ("water_estimate", "label_nutrition", "scale_reading"))


def test_photo_review_and_confirmed_catalog_portions(api: SomaticClient, monkeypatch: pytest.MonkeyPatch) -> None:
    food_id = "eggs_whole_cooked"
    mock_items = [{"food_id": food_id, "grams": 100}, {"food_id": "unrecognized", "grams": 50}]
    monkeypatch.setattr(vision, "_request_local_vision", lambda *args: ({"items": mock_items}, "test-local"))
    result = api.request("POST", VISION, {"mode": "meal", "image_base64": PHOTO}).json()
    assert result["provider"] == "omlx:test-local"
    assert [row["food_id"] for row in result["detected_items"]] == [food_id]
    assert not api.request("GET", f"{API_PREFIX}/state").json()["food_today"]
    payload: dict = {"source": "vision", "meal_slot": "meal_1", "mutation_id": "photo-portions",
               "catalog_portions": [{"food_id": food_id, "grams": 120}], "total_kcal": 999,
               "meal_photo": {"image_base64": PHOTO, "mime_type": "image/jpeg"}}
    food_url = f"{API_PREFIX}/food"
    invalid = {**payload, "catalog_portions": [*payload["catalog_portions"], {"food_id": "missing", "grams": 1}]}
    assert api.request("POST", food_url, invalid).status == 400
    assert api.request("POST", food_url, payload).status == 200
    assert api.request("POST", food_url, payload).status == 200
    saved, = api.request("GET", f"{API_PREFIX}/state").json()["food_today"]
    assert saved["total_kcal"] == pytest.approx(143 * 1.2)
    assert saved["total_protein_g"] == pytest.approx(12.6 * 1.2)
    assert saved["total_sodium_mg"] > 0
    assert saved["micronutrients"]["choline_mg"] > 0
    assert saved["items"][0]["grams"] == 120
    assert api.request("GET", saved["photo_uri"]).body == base64.b64decode(PHOTO)
    assert api.request("POST", f"{food_url}/delete", {"id": saved["id"]}).status == 200
    assert api.request("GET", saved["photo_uri"]).status == 404


@pytest.mark.parametrize(
    ("patch", "error"),
    [({"extra": True}, "unexpected_field"), ({"image_base64": "%%%"}, "invalid_base64"), ({"mode": "other"}, "invalid_mode")],
)
def test_invalid_vision_request(api: SomaticClient, patch: dict, error: str) -> None:
    response = api.request("POST", VISION, {"mode": "meal", "image_base64": IMAGE, **patch})
    assert response.status == 422
    assert response.json()["error"] == error


def test_vision_image_limit(api: SomaticClient) -> None:
    encoded = base64.b64encode(bytes(MAX_IMAGE_BYTES + 1)).decode()
    response = api.request("POST", VISION, {"mode": "meal", "image_base64": encoded})
    assert response.status == 422
    assert response.json()["error"] == "image_exceeds_8mb"


@pytest.mark.parametrize("food", ["turkey", "sardines", "trout", "white beans", "edamame", "chia", "flaxseed", "blueberries", "apple", "kiwi", "orange", "banana"])
def test_all_twelve_exclusions_apply_to_vision_hints(api: SomaticClient, food: str) -> None:
    response = api.request("POST", VISION, {"mode": "meal", "image_base64": IMAGE, "hint": food})
    assert response.status == 422
    assert response.json()["error"] == "dietary_ban_violation"


def test_dual_photo_payload_validates_independently(api: SomaticClient) -> None:
    secondary = base64.b64encode(b"ingredients").decode()
    result = api.request("POST", VISION, {
        "mode": "label", "image_base64": IMAGE, "ingredients_image_base64": secondary, "ingredients_mime_type": "image/png",
    }).json()
    assert result["ingredients_image_bytes"] == len(b"ingredients")
    assert result["is_placeholder"] is True
    invalid = api.request("POST", VISION, {
        "mode": "label", "image_base64": IMAGE, "ingredients_image_base64": "%%%",
    })
    assert invalid.status == 422
    assert invalid.json()["field"] == "ingredients_image_base64"
    water = api.request("POST", VISION, {"mode": "water", "image_base64": IMAGE, "ingredients_image_base64": secondary})
    assert water.status == 422
    assert water.json()["error"] == "unexpected_ingredients_image"


PHOTO = base64.b64encode(b"\xff\xd8\xffphoto\xff\xd9").decode()


@pytest.mark.parametrize(("mime", "photo"), [
    ("image/jpeg", b"\xff\xd8\xff" + b"nutrition table" + b"\xff\xd9MPF\x00\x00"),
    ("image/png", b"\x89PNG\r\n\x1a\n" + b"nutrition table" + b"IEND\xaeB\x60\x82\x00"),
])
def test_photo_with_trailing_bytes_uses_manual_fallback(
    api: SomaticClient, monkeypatch: pytest.MonkeyPatch, mime: str, photo: bytes,
) -> None:
    monkeypatch.setenv("SOMATIC_DISABLE_LOCAL_VISION", "1")
    result = api.request("POST", VISION, {
        "mode": "label", "image_base64": base64.b64encode(photo).decode(), "mime_type": mime,
    })
    assert result.status == 200
    assert result.json()["label_nutrition"] is None
    assert result.json()["detected_items"] == []
    assert "unavailable" in result.json()["summary"].lower()


def test_local_ocr_extracts_both_images_and_converts_eu_salt(api: SomaticClient, monkeypatch: pytest.MonkeyPatch) -> None:
    request: dict = {}
    label = {
        "product_name": "Garlic Hummus", "store": "Local shop", "brand": "House", "category": "legume",
        "grams": 200, "kcal": 245, "protein_g": 8.5, "carbs_g": 18, "fat_g": 15, "sfa_g": 1,
        "fiber_g": 5, "soluble_fiber_g": 2, "sugar_g": 1, "added_sugar_g": None, "salt_g": 0.8,
        "ingredients_text": "Chickpeas, sorbato potásico (E202)", "additives": [], "nova_group": 3,
        "micronutrients_per_100g": {"calcium_mg": 52},
    }

    class LocalConnection:
        status = 200

        def __init__(self, host: str, port: int, timeout: float) -> None:
            request.update(host=host, port=port, timeout=timeout)

        def request(self, method: str, path: str, body: str, headers: dict) -> None:
            request.update(method=method, path=path, body=json.loads(body), headers=headers)

        def getresponse(self) -> LocalConnection:
            return self

        def read(self, size: int) -> bytes:
            return json.dumps({"choices": [{"message": {"content": json.dumps(label)}}]}).encode()

        def close(self) -> None:
            pass

    monkeypatch.setattr(vision, "HTTPConnection", LocalConnection)
    monkeypatch.delenv("SOMATIC_DISABLE_LOCAL_VISION", raising=False)
    monkeypatch.delenv("SOMATIC_LOCAL_VISION_TIMEOUT_S", raising=False)
    monkeypatch.setenv("SOMATIC_LOCAL_VISION_URL", vision.LOCAL_VISION_URL)
    monkeypatch.setenv("SOMATIC_LOCAL_VISION_MODEL", "tiel-coder-35b-a3b-oq6e-mtp")
    payload = {"mode": "label", "image_base64": PHOTO, "ingredients_image_base64": PHOTO}
    result = api.request("POST", VISION, payload)
    assert result.status == 200
    body = result.json()
    assert body["provider"] == "omlx:tiel-coder-35b-a3b-oq6e-mtp"
    assert body["is_placeholder"] is False
    parsed = body["label_nutrition"]
    assert parsed["product_name"] == "Garlic Hummus"
    assert parsed["serving_grams"] == 200
    assert parsed["default_store"] == "Local shop"
    assert parsed["nova_group"] == 3
    assert parsed["sodium_mg_per_100g"] == 320
    assert parsed["micronutrients_per_100g"] == {"calcium_mg": 52}
    assert parsed["additives"][0]["category"] == "preservative"
    assert parsed["added_sugar_per_100g"] is None
    assert "added_sugar_per_100g" in parsed["low_confidence_fields"]
    assert len(request["body"]["messages"][0]["content"]) == 3
    assert (request["host"], request["port"], request["timeout"], request["path"]) == ("127.0.0.1", 8199, 25.0, "/v1/chat/completions")

    label["ingredients_text"] = "Chickpeas, chia"
    assert api.request("POST", VISION, payload).json()["error"] == "dietary_ban_violation"


@pytest.mark.parametrize(("fence", "configured_timeout", "expected_timeout", "grams_override"), [
    ("```", "42.5", 42.5, 175),
    ("```JSON", "300", 120.0, None),
    ("", "0", 1.0, None),
    ("", "invalid", 25.0, None),
    ("", "NaN", 25.0, None),
])
def test_local_ocr_accepts_wrapped_partial_label_with_no_name(
    api: SomaticClient, monkeypatch: pytest.MonkeyPatch, fence: str,
    configured_timeout: str, expected_timeout: float, grams_override: int | None,
) -> None:
    raw = {
        "product_name": None, "category": "dairy", "grams": "unreadable",
        "kcal": 68, "protein_g": 9, "sfa_g": 0.3, "added_sugar_g": 0.1, "salt_g": 0.29,
        "ingredients_text": "Milk, lecitina, ácido ascórbico",
        "additives": [{"code": "lecithin"}, "unreadable", {"name": "Ascorbic acid"}],
        "micronutrients_per_100g": {"calcium_mg": 116, "iron_mg": None, "zinc_mg": "unreadable"},
    }
    content = f"<think>\nIgnore this {{draft}}\n</think>\nHere is the label.\n{fence}\n{json.dumps(raw)}\n"
    if fence:
        content += "```\n"
    content += "End of label."

    class LocalConnection:
        status = 200

        def __init__(self, host: str, port: int, *, timeout: float) -> None:
            assert timeout == expected_timeout

        def request(self, method: str, path: str, body: str, headers: dict) -> None:
            assert json.loads(body)["messages"][0]["content"][1]["image_url"]["url"].endswith(photo)

        def getresponse(self) -> LocalConnection:
            return self

        def read(self, size: int) -> bytes:
            return json.dumps({"choices": [{"message": {"content": content}}]}).encode()

        def close(self) -> None:
            pass

    photo = base64.b64encode(base64.b64decode(PHOTO) + b"MPF\x00").decode()
    monkeypatch.setattr(vision, "HTTPConnection", LocalConnection)
    monkeypatch.delenv("SOMATIC_DISABLE_LOCAL_VISION", raising=False)
    monkeypatch.setenv("SOMATIC_LOCAL_VISION_URL", vision.LOCAL_VISION_URL)
    monkeypatch.setenv("SOMATIC_LOCAL_VISION_MODEL", vision.LOCAL_VISION_MODELS[0])
    monkeypatch.setenv("SOMATIC_LOCAL_VISION_TIMEOUT_S", configured_timeout)
    result = api.request("POST", VISION, {
        "mode": "label", "image_base64": photo, "grams_override": grams_override,
    })
    assert result.status == 200
    assert result.json()["is_placeholder"] is False
    label = result.json()["label_nutrition"]
    assert label["product_name"] == ""
    assert label["category"] == "protein"
    assert label["default_pack_grams"] == label["serving_grams"] == (grams_override or 100)
    assert label["sodium_mg_per_100g"] == 116.0
    assert label["sfa_per_100g"] == 0.3
    assert label["fat_per_100g"] is None
    assert label["added_sugar_per_100g"] == 0.1
    assert label["total_sugar_per_100g"] is None
    assert label["micronutrients_per_100g"] == {"calcium_mg": 116}
    assert {item["code"]: item["category"] for item in label["additives"]} == {
        "E300": "antioxidant", "E322": "emulsifier",
    }


@pytest.mark.parametrize("flags", [
    {"SOMATIC_DISABLE_LOCAL_VISION": "1"},
    {"SOMATIC_LOCAL_VISION_URL": "http://192.0.2.2/v1/chat/completions"},
])
def test_local_ocr_disabled_or_external_url_uses_manual_fallback(
    api: SomaticClient, monkeypatch: pytest.MonkeyPatch, flags: dict[str, str],
) -> None:
    def unavailable(*args: object, **kwargs: object) -> None:
        pytest.fail("No HTTP connection should be attempted")

    monkeypatch.setattr(vision, "HTTPConnection", unavailable)
    for key, value in flags.items():
        monkeypatch.setenv(key, value)
    response = api.request("POST", VISION, {"mode": "label", "image_base64": PHOTO})
    assert response.status == 200
    assert response.json()["is_placeholder"] is True
    assert response.json()["label_nutrition"] is None


def test_invalid_ocr_shape_returns_deterministic_manual_fallback(api: SomaticClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(vision, "_request_local_label", lambda images: ({"kcal": "unreadable"}, "glm-ocr-mlx-8bit"))
    payload = {"mode": "label", "image_base64": PHOTO}
    response = api.request("POST", VISION, payload)
    assert response.status == 200
    assert response.json()["label_nutrition"] is None
    assert response.json() == api.request("POST", VISION, payload).json()
