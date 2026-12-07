"""Plan, Pantry Inventory, Shopping List, and Ingredient/NOVA Audit engine for SOMATIC."""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import unicodedata
import uuid
from datetime import date, timedelta
from typing import Any

from db import utc_now_iso

BANNED_FOOD_TERMS = (
    "fruit", "fruta", "apple", "manzana", "banana", "plátano", "platano",
    "kiwi", "orange", "naranja", "berry", "berries", "sardine", "sardina",
    "trucha", "trout", "white bean", "alubia", "judía", "judia",
    "edamame", "chia", "chía", "flax", "lino", "turkey", "pavo",
)


COMPOUND_BANNED_PATTERNS = (
    ("berry", r"(?:blue|straw|rasp|black|cran)?berr(?:y|ies)\b"),
    ("flax", r"\bflax(?:seed)?s?\b"),
    ("fruit", r"(?:grape|passion|jack|star)?fruits?\b"),
    ("apple", r"(?:pine)?apples?\b"),
)


class DietaryViolation(ValueError):
    """Raised when a payload contains an excluded food or a disallowed modality."""


def validate_food_allowed(name: str, ingredients_text: str = "") -> tuple[bool, str | None]:
    """Reject foods matching user dietary exclusions."""
    haystack = f"{name} {ingredients_text}".lower()
    for label, pat in COMPOUND_BANNED_PATTERNS:
        if re.search(pat, haystack):
            return False, f"Excluded food term '{label}' detected in '{name}'."
    for term in BANNED_FOOD_TERMS:
        if re.search(rf"\b{re.escape(term)}(?:e?s)?\b", haystack):
            return False, f"Excluded food term '{term}' detected in '{name}'."
    return True, None


ADDITIVE_DETAILS = {
    "E202": ("Potassium sorbate", "preservative"),
    "E300": ("Ascorbic acid", "antioxidant"),
    "E304": ("Ascorbyl palmitate", "antioxidant"),
    "E306": ("Tocopherols", "antioxidant"),
    "E322": ("Soy lecithin", "emulsifier"),
    "E330": ("Citric acid", "acidity regulator"),
    "E392": ("Rosemary extract", "antioxidant"),
    "E407": ("Carrageenan", "gum"),
    "E414": ("Gum arabic", "gum"),
    "E415": ("Xanthan gum", "gum"),
    "E422": ("Glycerin", "humectant"),
    "E471": ("Mono- and diglycerides", "emulsifier"),
    "E500": ("Sodium carbonate", "acidity regulator"),
    "E516": ("Calcium sulfate", "firming agent"),
    "E900": ("Dimethylpolysiloxane", "antifoaming agent"),
    "E950": ("Acesulfame K", "sweetener"),
    "E955": ("Sucralose", "sweetener"),
}


ADDITIVE_ALIASES = {
    "E202": ("sorbato potasico", "sorbato de potasio"),
    "E300": ("acido ascorbico",),
    "E322": ("lecithin", "lecitina"),
    "E330": ("acido citrico",),
    "E407": ("carragenano", "carragenina"),
    "E415": ("goma xantana",),
    "E950": ("acesulfamo k",),
    "E955": ("sucralosa",),
}

ADDITIVE_CODE_RE = re.compile(r"E[0-9]{3,4}[A-Z]?")


def normalize_additive_code(code: object) -> str:
    return str(code).upper().replace(" ", "").replace("-", "")


def normalize_additives(additives: object, ingredients: str = "") -> list[dict]:
    if not isinstance(additives, list) or len(additives) > 100:
        raise ValueError("invalid_additives")
    known: dict[str, dict] = {}
    for item in additives:
        if not isinstance(item, dict):
            raise TypeError("invalid_additive")
        code = normalize_additive_code(item.get("code", ""))
        if not ADDITIVE_CODE_RE.fullmatch(code):
            raise ValueError("invalid_additive_code")
        name, category = ADDITIVE_DETAILS.get(code, (code, "other"))
        known[code] = {
            "code": code,
            "name": str(item.get("name") if item.get("name") not in (None, "", code) else name)[:120],
            "category": str(item.get("category") or category).lower()[:60],
            "risk": str(item.get("risk") or "")[:60],
        }
    normalized = unicodedata.normalize("NFKD", ingredients).encode("ascii", "ignore").decode().lower()
    codes = dict.fromkeys(f"E{match.upper()}" for match in re.findall(r"\bE[ -]?([0-9]{3,4}[A-Z]?)\b", ingredients, re.IGNORECASE))
    for code, (name, _) in ADDITIVE_DETAILS.items():
        if any(re.search(rf"\b{re.escape(term)}\b", normalized) for term in (name.lower(), *ADDITIVE_ALIASES.get(code, ()))):
            codes[code] = None
    for code in codes:
        name, category = ADDITIVE_DETAILS.get(code, (code, "other"))
        known.setdefault(code, {"code": code, "name": name, "category": category, "risk": ""})
    return list(known.values())


def _cat(
    id: str,
    name: str,
    category: str,
    default_store: str,
    kcal: float,
    p: float,
    c: float,
    f: float,
    sfa: float,
    sugar: float,
    added_sugar: float,
    sugar_note: str,
    sodium_mg: float,
    fiber: float,
    sol_fiber: float,
    epa_dha: float,
    micros: dict,
    ingredients: str,
    additives: list[dict],
    nova: int,
    pack_g: float,
    pack_eur: float,
    brand: str = "",
) -> dict:
    return {
        "id": id,
        "name": name,
        "brand": brand,
        "category": category,
        "default_store": default_store,
        "kcal_per_100g": kcal,
        "protein_per_100g": p,
        "carbs_per_100g": c,
        "fat_per_100g": f,
        "sfa_per_100g": sfa,
        "total_sugar_per_100g": sugar,
        "added_sugar_per_100g": added_sugar,
        "natural_sugar_note": sugar_note,
        "sodium_mg_per_100g": sodium_mg,
        "fiber_per_100g": fiber,
        "soluble_fiber_per_100g": sol_fiber,
        "epa_dha_mg_per_100g": epa_dha,
        "micronutrients_per_100g": micros,
        "ingredients_text": ingredients,
        "additives": normalize_additives(additives, ingredients),
        "nova_group": nova,
        "default_pack_grams": pack_g,
        "approx_pack_price_eur": pack_eur,
    }


DEFAULT_FOOD_CATALOG: list[dict] = [
    _cat(
        "eggs_whole_cooked", "Whole Eggs (Large, 60g/egg)", "protein", "Mercadona",
        143, 12.6, 0.7, 9.5, 3.1, 0.4, 0.0, "0.4g natural", 142, 0.0, 0.0, 37,
        {"magnesium_mg": 12, "potassium_mg": 138, "iron_mg": 1.75, "zinc_mg": 1.29, "folate_mcg": 47, "vitamin_b12_mcg": 0.89, "choline_mg": 294, "vitamin_c_mg": 0, "vitamin_d_mcg": 2.2, "calcium_mg": 56, "selenium_mcg": 30.8},
        "100% fresh chicken eggs (class A)", [], 1, 720, 2.50, "Hacendado / Lidl",
    ),
    _cat(
        "potato_oven_190c", "Baby Potatoes (Oven Skin-On 190°C)", "carb", "Lidl",
        112, 2.6, 25.0, 0.1, 0.03, 1.1, 0.0, "1.1g natural starch sugar", 10, 2.5, 0.9, 0,
        {"magnesium_mg": 28, "potassium_mg": 535, "iron_mg": 0.90, "zinc_mg": 0.36, "folate_mcg": 18, "vitamin_b12_mcg": 0, "choline_mg": 14, "vitamin_c_mg": 14.0, "vitamin_d_mcg": 0, "calcium_mg": 13, "selenium_mcg": 0.5},
        "100% baby potatoes with skin", [], 1, 1000, 1.60, "Patatas Guarnición",
    ),
    _cat(
        "baby_tomatoes", "Baby / Cherry Tomatoes", "veg", "Lidl",
        18, 0.9, 3.9, 0.2, 0.03, 2.6, 0.0, "2.6g natural tomato sugars", 5, 1.2, 0.4, 0,
        {"magnesium_mg": 11, "potassium_mg": 237, "iron_mg": 0.27, "zinc_mg": 0.17, "folate_mcg": 15, "vitamin_b12_mcg": 0, "choline_mg": 6.7, "vitamin_c_mg": 14.0, "vitamin_d_mcg": 0, "calcium_mg": 10, "selenium_mcg": 0.1},
        "100% fresh cherry/baby tomatoes", [], 1, 500, 1.85, "Lidl",
    ),
    _cat(
        "lidl_hummus_clasico", "Chef Select Hummus Clásico con Ajo", "legume", "Lidl",
        273, 5.2, 11.8, 22.5, 1.9, 1.2, 0.0, "1.2g natural chickpea sugar", 400, 3.9, 1.9, 0,
        {"magnesium_mg": 62, "potassium_mg": 230, "iron_mg": 2.0, "zinc_mg": 1.6, "folate_mcg": 72, "vitamin_b12_mcg": 0, "choline_mg": 38, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 45, "selenium_mcg": 3.5},
        "Cooked chickpeas (59%), rapeseed oil, sesame tahini (15%), water, garlic, salt, citric acid (E330), potassium sorbate (E202).",
        [{"code": "E330", "name": "Citric Acid", "risk": "low"}, {"code": "E202", "name": "Potassium Sorbate", "risk": "moderate"}],
        3, 200, 1.10, "Chef Select",
    ),
    _cat(
        "milbona_skyr_natural", "Milbona Skyr Natural", "dairy", "Lidl",
        62, 11.0, 4.0, 0.2, 0.1, 4.0, 0.0, "4.0g natural milk lactose (0g added sugar)", 52, 0.0, 0.0, 0,
        {"magnesium_mg": 11, "potassium_mg": 150, "iron_mg": 0.1, "zinc_mg": 0.5, "folate_mcg": 8, "vitamin_b12_mcg": 0.7, "choline_mg": 16, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 110, "selenium_mcg": 3.0},
        "Pasteurized skimmed cow's milk, lactic acid cultures.", [], 1, 150, 0.55, "Milbona",
    ),
    _cat(
        "wellmix_clear_whey_peach", "WellMix Clear Whey Ice Tea Peach", "supplement", "Rossmann",
        347, 81.0, 3.4, 0.1, 0.1, 1.8, 0.0, "1.8g trace lactose + zero-cal sweeteners", 160, 0.0, 0.0, 0,
        {"magnesium_mg": 45, "potassium_mg": 320, "iron_mg": 0.5, "zinc_mg": 0.9, "folate_mcg": 8, "vitamin_b12_mcg": 1.2, "choline_mg": 55, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 380, "selenium_mcg": 24.0},
        "Whey protein isolate (93%), citric acid (E330), peach tea flavoring, sucralose (E955), acesulfame-K (E950), silicon/dimethylpolysiloxane antifoam (E900).",
        [
            {"code": "E955", "name": "Sucralose", "risk": "moderate"},
            {"code": "E950", "name": "Acesulfame-K", "risk": "moderate"},
            {"code": "E330", "name": "Citric Acid", "risk": "low"},
            {"code": "E900", "name": "Dimethylpolysiloxane Antifoam", "risk": "low"},
        ],
        4, 600, 18.99, "WellMix",
    ),
    _cat(
        "altapharma_omega3_algenoel", "Altapharma Omega-3 Algenöl 500 (0.67g/cap)", "supplement", "Rossmann",
        774, 0.0, 23.0, 72.0, 17.0, 0.0, 0.0, "0g sugar", 0, 0.0, 0.0, 38060,
        {"magnesium_mg": 0, "potassium_mg": 0, "iron_mg": 0, "zinc_mg": 0, "folate_mcg": 0, "vitamin_b12_mcg": 0, "choline_mg": 0, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 0, "selenium_mcg": 0},
        "Schizochytrium sp. microalgae oil (70%), modified starch, glycerin (E422), sunflower oil, carrageenan (E407), tocopherol (E306), ascorbyl palmitate (E304), rosemary extract (E392), sodium carbonate (E500).",
        [
            {"code": "E407", "name": "Carrageenan", "risk": "moderate"},
            {"code": "E422", "name": "Glycerin", "risk": "low"},
            {"code": "E306", "name": "Tocopherol", "risk": "low"},
            {"code": "E304", "name": "Ascorbyl Palmitate", "risk": "low"},
            {"code": "E392", "name": "Rosemary Extract", "risk": "low"},
            {"code": "E500", "name": "Sodium Carbonate", "risk": "low"},
        ],
        4, 20.0, 5.40, "Altapharma",
    ),
    _cat(
        "chicken_breast_grilled", "Chicken Breast (Skinless)", "protein", "Mercadona",
        165, 31.0, 0.0, 3.6, 1.0, 0.0, 0.0, "0g sugar", 74, 0.0, 0.0, 15,
        {"magnesium_mg": 29, "potassium_mg": 256, "iron_mg": 1.04, "zinc_mg": 1.0, "folate_mcg": 4, "vitamin_b12_mcg": 0.34, "choline_mg": 85.3, "vitamin_c_mg": 0, "vitamin_d_mcg": 0.1, "calcium_mg": 15, "selenium_mcg": 27.6},
        "100% fresh chicken breast fillet", [], 1, 1000, 7.50, "Mercadona",
    ),
    _cat(
        "salmon_wild_cooked", "Salmon Fillet (Oven Baked)", "protein", "Mercadona",
        182, 25.4, 0.0, 8.1, 1.26, 0.0, 0.0, "0g sugar", 56, 0.0, 0.0, 1840,
        {"magnesium_mg": 37, "potassium_mg": 628, "iron_mg": 1.03, "zinc_mg": 0.82, "folate_mcg": 29, "vitamin_b12_mcg": 3.05, "choline_mg": 90.6, "vitamin_c_mg": 0, "vitamin_d_mcg": 13.1, "calcium_mg": 15, "selenium_mcg": 46.8},
        "100% fresh Atlantic/wild salmon fillet", [], 1, 350, 6.50, "Mercadona / Lidl",
    ),
    _cat(
        "lentils_cooked", "Cooked Brown Lentils (Jar Drained)", "legume", "Mercadona",
        116, 9.0, 20.1, 0.4, 0.05, 1.8, 0.0, "1.8g natural lentil sugar", 210, 7.9, 1.6, 0,
        {"magnesium_mg": 36, "potassium_mg": 369, "iron_mg": 3.33, "zinc_mg": 1.27, "folate_mcg": 181, "vitamin_b12_mcg": 0, "choline_mg": 32.7, "vitamin_c_mg": 1.5, "vitamin_d_mcg": 0, "calcium_mg": 19, "selenium_mcg": 2.8},
        "Cooked lentils, water, salt, ascorbic acid antioxidant (E300).",
        [{"code": "E300", "name": "Ascorbic Acid", "risk": "low"}],
        2, 400, 0.85, "Hacendado",
    ),
    _cat(
        "chickpeas_cooked", "Cooked Chickpeas (Jar Drained)", "legume", "Mercadona",
        164, 8.9, 27.4, 2.6, 0.27, 4.8, 0.0, "4.8g natural oligosaccharide sugars", 205, 7.6, 2.3, 0,
        {"magnesium_mg": 48, "potassium_mg": 291, "iron_mg": 2.89, "zinc_mg": 1.53, "folate_mcg": 172, "vitamin_b12_mcg": 0, "choline_mg": 42.8, "vitamin_c_mg": 1.3, "vitamin_d_mcg": 0, "calcium_mg": 49, "selenium_mcg": 3.7},
        "Cooked chickpeas, water, salt, ascorbic acid (E300).",
        [{"code": "E300", "name": "Ascorbic Acid", "risk": "low"}],
        2, 400, 0.85, "Hacendado",
    ),
    _cat(
        "spinach_cooked", "Spinach (Steamed / Microwave Bag)", "veg", "Mercadona",
        23, 3.0, 3.8, 0.3, 0.04, 0.4, 0.0, "0.4g natural", 70, 2.4, 0.6, 0,
        {"magnesium_mg": 87, "potassium_mg": 466, "iron_mg": 3.57, "zinc_mg": 0.76, "folate_mcg": 146, "vitamin_b12_mcg": 0, "choline_mg": 22, "vitamin_c_mg": 9.8, "vitamin_d_mcg": 0, "calcium_mg": 136, "selenium_mcg": 1.5},
        "100% fresh spinach leaves", [], 1, 300, 1.30, "Mercadona",
    ),
    _cat(
        "broccoli_steamed", "Broccoli Florets (Steam Bag)", "veg", "Mercadona",
        35, 2.4, 7.2, 0.4, 0.08, 1.4, 0.0, "1.4g natural", 41, 3.3, 1.3, 0,
        {"magnesium_mg": 21, "potassium_mg": 293, "iron_mg": 0.67, "zinc_mg": 0.45, "folate_mcg": 108, "vitamin_b12_mcg": 0, "choline_mg": 40.1, "vitamin_c_mg": 64.9, "vitamin_d_mcg": 0, "calcium_mg": 40, "selenium_mcg": 1.6},
        "100% fresh broccoli florets", [], 1, 400, 1.30, "Mercadona",
    ),
    _cat(
        "red_bell_pepper", "Red Bell Pepper (Raw / Roasted)", "veg", "Lidl",
        31, 1.0, 6.0, 0.3, 0.05, 4.2, 0.0, "4.2g natural pepper sugars", 4, 2.1, 0.8, 0,
        {"magnesium_mg": 12, "potassium_mg": 211, "iron_mg": 0.4, "zinc_mg": 0.3, "folate_mcg": 46, "vitamin_b12_mcg": 0, "choline_mg": 5.6, "vitamin_c_mg": 127.7, "vitamin_d_mcg": 0, "calcium_mg": 7, "selenium_mcg": 0.1},
        "100% fresh red bell pepper", [], 1, 400, 1.20, "Lidl",
    ),
    _cat(
        "pumpkin_seeds", "Pumpkin Seeds (Pipas de Calabaza)", "fat", "Mercadona",
        559, 30.2, 10.7, 49.0, 8.7, 1.4, 0.0, "1.4g natural", 7, 6.0, 1.2, 0,
        {"magnesium_mg": 592, "potassium_mg": 809, "iron_mg": 8.8, "zinc_mg": 7.8, "folate_mcg": 58, "vitamin_b12_mcg": 0, "choline_mg": 63, "vitamin_c_mg": 1.9, "vitamin_d_mcg": 0, "calcium_mg": 46, "selenium_mcg": 9.4},
        "100% raw shelled pumpkin seeds", [], 1, 200, 2.60, "Hacendado",
    ),
    _cat(
        "brazil_nuts", "Brazil Nuts (Nueces de Brasil)", "fat", "Mercadona",
        659, 14.3, 11.7, 67.1, 16.1, 2.3, 0.0, "2.3g natural", 3, 7.5, 1.5, 0,
        {"magnesium_mg": 376, "potassium_mg": 659, "iron_mg": 2.4, "zinc_mg": 4.1, "folate_mcg": 22, "vitamin_b12_mcg": 0, "choline_mg": 28.8, "vitamin_c_mg": 0.7, "vitamin_d_mcg": 0, "calcium_mg": 160, "selenium_mcg": 1917.0},
        "100% raw Brazil nuts", [], 1, 100, 2.50, "Mercadona",
    ),
    _cat(
        "quinoa_cooked", "Cooked Quinoa (Microwave Cup)", "carb", "Mercadona",
        120, 4.4, 21.3, 1.9, 0.23, 0.9, 0.0, "0.9g natural", 95, 2.8, 0.8, 0,
        {"magnesium_mg": 64, "potassium_mg": 172, "iron_mg": 1.49, "zinc_mg": 1.09, "folate_mcg": 42, "vitamin_b12_mcg": 0, "choline_mg": 2.3, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 17, "selenium_mcg": 2.8},
        "Cooked white & red quinoa (98%), water, sunflower oil, salt.", [], 2, 250, 1.80, "Hacendado",
    ),
    _cat(
        "vitamin_d3_2000iu", "Vitamin D3 2,000 IU Cap (0.25g)", "supplement", "Rossmann",
        200, 0.0, 0.0, 20.0, 4.0, 0.0, 0.0, "0g sugar", 0, 0.0, 0.0, 0,
        {"magnesium_mg": 0, "potassium_mg": 0, "iron_mg": 0, "zinc_mg": 0, "folate_mcg": 0, "vitamin_b12_mcg": 0, "choline_mg": 0, "vitamin_c_mg": 0, "vitamin_d_mcg": 20000, "calcium_mg": 0, "selenium_mcg": 0},
        "Extra virgin olive/MCT carrier oil, cholecalciferol (Vitamin D3), gelatin softgel.",
        [], 3, 37.5, 9.00, "Rossmann / Amazon ES",
    ),
    _cat(
        "mackerel_fillet_cooked", "Mackerel / Caballa Fillet", "protein", "Mercadona",
        205, 19.3, 0.0, 13.9, 3.3, 0.0, 0.0, "0g sugar", 90, 0.0, 0.0, 2200,
        {"magnesium_mg": 76, "potassium_mg": 314, "iron_mg": 1.6, "zinc_mg": 0.6, "folate_mcg": 1, "vitamin_b12_mcg": 8.7, "choline_mg": 75, "vitamin_c_mg": 0.4, "vitamin_d_mcg": 16.1, "calcium_mg": 12, "selenium_mcg": 44.1},
        "100% Atlantic mackerel fillet", [], 1, 240, 2.70, "Mercadona",
    ),
    _cat(
        "tuna_canned_natural", "Canned Tuna al Natural", "protein", "Mercadona",
        116, 25.5, 0.0, 0.8, 0.2, 0.0, 0.0, "0g sugar", 290, 0.0, 0.0, 240,
        {"magnesium_mg": 30, "potassium_mg": 237, "iron_mg": 1.5, "zinc_mg": 0.8, "folate_mcg": 4, "vitamin_b12_mcg": 2.9, "choline_mg": 29, "vitamin_c_mg": 0, "vitamin_d_mcg": 1.7, "calcium_mg": 11, "selenium_mcg": 80.4},
        "Skipjack tuna, water, salt.", [], 2, 168, 2.25, "Hacendado",
    ),
    _cat(
        "atlantic_cod_cooked", "Atlantic Cod / Bacalao", "protein", "Mercadona",
        105, 22.8, 0.0, 0.9, 0.17, 0.0, 0.0, "0g sugar", 78, 0.0, 0.0, 200,
        {"magnesium_mg": 42, "potassium_mg": 244, "iron_mg": 0.49, "zinc_mg": 0.58, "folate_mcg": 8, "vitamin_b12_mcg": 1.05, "choline_mg": 83.6, "vitamin_c_mg": 1.0, "vitamin_d_mcg": 1.1, "calcium_mg": 14, "selenium_mcg": 37.6},
        "100% Atlantic cod loin", [], 1, 400, 5.20, "Mercadona",
    ),
    _cat(
        "kefir_natural", "Natural Kefir Drink", "dairy", "Lidl",
        44, 3.4, 4.5, 1.2, 0.8, 4.5, 0.0, "4.5g natural fermented lactose", 45, 0.0, 0.0, 0,
        {"magnesium_mg": 12, "potassium_mg": 150, "iron_mg": 0.1, "zinc_mg": 0.4, "folate_mcg": 12, "vitamin_b12_mcg": 0.4, "choline_mg": 15, "vitamin_c_mg": 0.5, "vitamin_d_mcg": 0, "calcium_mg": 120, "selenium_mcg": 3.0},
        "Pasteurized milk, kefir cultures.", [], 1, 500, 1.35, "Lidl / Mercadona",
    ),
    _cat(
        "tofu_firm", "Firm Tofu (Calcium-Set)", "protein", "Mercadona",
        144, 15.8, 2.8, 8.7, 1.3, 0.6, 0.0, "0.6g natural", 14, 2.3, 0.7, 0,
        {"magnesium_mg": 58, "potassium_mg": 237, "iron_mg": 2.7, "zinc_mg": 1.6, "folate_mcg": 29, "vitamin_b12_mcg": 0, "choline_mg": 34, "vitamin_c_mg": 0.2, "vitamin_d_mcg": 0, "calcium_mg": 350, "selenium_mcg": 17.4},
        "Water, soybeans, calcium sulfate firming agent (E516).",
        [{"code": "E516", "name": "Calcium Sulfate", "risk": "low"}], 2, 400, 2.10, "Mercadona",
    ),
    _cat(
        "sunflower_seeds", "Sunflower Seeds (Pipas de Girasol)", "fat", "Mercadona",
        584, 20.8, 20.0, 51.5, 4.5, 2.6, 0.0, "2.6g natural", 9, 8.6, 2.0, 0,
        {"magnesium_mg": 325, "potassium_mg": 645, "iron_mg": 5.2, "zinc_mg": 5.0, "folate_mcg": 227, "vitamin_b12_mcg": 0, "choline_mg": 55, "vitamin_c_mg": 1.4, "vitamin_d_mcg": 0, "calcium_mg": 78, "selenium_mcg": 53.0},
        "100% shelled sunflower seeds", [], 1, 250, 1.45, "Hacendado",
    ),
    _cat(
        "dark_chocolate_85", "Dark Chocolate 85% Cocoa", "fat", "Mercadona",
        598, 7.8, 22.0, 48.0, 28.0, 14.0, 14.0, "14g added cane sugar per 100g (2.8g per 20g square)", 18, 11.0, 2.2, 0,
        {"magnesium_mg": 228, "potassium_mg": 715, "iron_mg": 11.9, "zinc_mg": 3.3, "folate_mcg": 11, "vitamin_b12_mcg": 0, "choline_mg": 12, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 73, "selenium_mcg": 6.8},
        "Cocoa mass, cocoa butter, sugar, defatted cocoa powder, soy lecithin (E322), natural vanilla.",
        [{"code": "E322", "name": "Soy Lecithin", "category": "emulsifier", "risk": "low"}], 3, 100, 1.75, "Hacendado",
    ),
    _cat(
        "evoo", "Extra Virgin Olive Oil", "fat", "Mercadona",
        884, 0.0, 0.0, 100.0, 13.8, 0.0, 0.0, "0g sugar", 2, 0.0, 0.0, 0,
        {"magnesium_mg": 0, "potassium_mg": 1, "iron_mg": 0.56, "zinc_mg": 0, "folate_mcg": 0, "vitamin_b12_mcg": 0, "choline_mg": 0.3, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 1, "selenium_mcg": 0},
        "100% cold-pressed extra virgin olive oil", [], 2, 1000, 8.90, "Hacendado",
    ),
    _cat(
        "brussels_sprouts_roasted", "Brussels Sprouts (Roasted)", "veg", "Lidl",
        45, 3.4, 9.0, 0.5, 0.1, 2.2, 0.0, "2.2g natural", 25, 3.8, 1.9, 0,
        {"magnesium_mg": 23, "potassium_mg": 389, "iron_mg": 1.4, "zinc_mg": 0.42, "folate_mcg": 61, "vitamin_b12_mcg": 0, "choline_mg": 40.6, "vitamin_c_mg": 62.0, "vitamin_d_mcg": 0, "calcium_mg": 42, "selenium_mcg": 1.6},
        "100% fresh Brussels sprouts", [], 1, 500, 1.49, "Lidl Fresh",
    ),
    _cat(
        "quinoa_dry", "Quinoa (Dry Raw)", "carb", "Mercadona",
        368, 14.1, 64.2, 6.1, 0.71, 0.0, 0.0, "0g sugar", 5, 7.0, 1.5, 0,
        {"magnesium_mg": 197, "potassium_mg": 563, "iron_mg": 4.57, "zinc_mg": 3.1, "folate_mcg": 184, "vitamin_b12_mcg": 0, "choline_mg": 70.2, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 47, "selenium_mcg": 8.5},
        "100% dry white quinoa", [], 1, 500, 1.85, "Hacendado",
    ),
    _cat(
        "steel_cut_oats_cooked", "Steel-Cut / Rolled Oats (Cooked)", "carb", "Mercadona",
        71, 2.5, 12.0, 1.5, 0.27, 0.3, 0.0, "0.3g natural", 2, 1.7, 0.85, 0,
        {"magnesium_mg": 27, "potassium_mg": 70, "iron_mg": 0.9, "zinc_mg": 0.6, "folate_mcg": 6, "vitamin_b12_mcg": 0, "choline_mg": 7.4, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 9, "selenium_mcg": 5.4},
        "100% whole grain oats", [], 1, 500, 0.95, "Hacendado",
    ),
    _cat(
        "steel_cut_oats_dry", "Steel-Cut / Rolled Oats (Dry)", "carb", "Mercadona",
        379, 13.2, 67.7, 6.5, 1.11, 1.0, 0.0, "1.0g natural", 6, 10.1, 5.0, 0,
        {"magnesium_mg": 138, "potassium_mg": 362, "iron_mg": 4.25, "zinc_mg": 3.64, "folate_mcg": 32, "vitamin_b12_mcg": 0, "choline_mg": 32.0, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 52, "selenium_mcg": 28.9},
        "100% whole grain oats", [], 1, 500, 0.95, "Hacendado",
    ),
    _cat(
        "brown_rice_cooked", "Brown Rice (Cooked)", "carb", "Mercadona",
        112, 2.3, 23.5, 0.8, 0.18, 0.2, 0.0, "0.2g natural", 4, 1.8, 0.4, 0,
        {"magnesium_mg": 43, "potassium_mg": 79, "iron_mg": 0.56, "zinc_mg": 0.62, "folate_mcg": 4, "vitamin_b12_mcg": 0, "choline_mg": 9.2, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 10, "selenium_mcg": 9.8},
        "100% brown rice", [], 1, 1000, 1.65, "Hacendado",
    ),
    _cat(
        "brown_rice_dry", "Brown Rice (Dry Raw)", "carb", "Mercadona",
        367, 7.5, 76.2, 3.2, 0.64, 0.7, 0.0, "0.7g natural", 5, 3.6, 0.8, 0,
        {"magnesium_mg": 116, "potassium_mg": 250, "iron_mg": 1.29, "zinc_mg": 2.13, "folate_mcg": 23, "vitamin_b12_mcg": 0, "choline_mg": 24.0, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 9, "selenium_mcg": 23.4},
        "100% dry brown rice", [], 1, 1000, 1.65, "Hacendado",
    ),
    _cat(
        "egg_whites_cooked", "Egg Whites (Cooked)", "protein", "Mercadona",
        52, 10.9, 0.7, 0.17, 0.0, 0.7, 0.0, "0.7g natural", 166, 0.0, 0.0, 0,
        {"magnesium_mg": 11, "potassium_mg": 163, "iron_mg": 0.08, "zinc_mg": 0.03, "folate_mcg": 4, "vitamin_b12_mcg": 0.09, "choline_mg": 1.1, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 7, "selenium_mcg": 20.0},
        "100% pasteurized egg whites", [], 1, 1000, 2.20, "Hacendado",
    ),
    _cat(
        "greek_yogurt_0pct", "0% Fat Greek Yogurt", "protein", "Lidl",
        59, 10.2, 3.6, 0.39, 0.12, 3.6, 0.0, "3.6g natural lactose", 36, 0.0, 0.0, 0,
        {"magnesium_mg": 11, "potassium_mg": 141, "iron_mg": 0.07, "zinc_mg": 0.52, "folate_mcg": 7, "vitamin_b12_mcg": 0.75, "choline_mg": 15.1, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 110, "selenium_mcg": 9.7},
        "Skimmed pasteurized milk, lactic cultures", [], 1, 1000, 2.15, "Milbona",
    ),
    _cat(
        "cottage_cheese_lowfat", "Low-Fat Cottage Cheese (1%)", "protein", "Lidl",
        72, 12.4, 2.7, 1.0, 0.65, 2.7, 0.0, "2.7g natural lactose", 330, 0.0, 0.0, 0,
        {"magnesium_mg": 5, "potassium_mg": 86, "iron_mg": 0.14, "zinc_mg": 0.38, "folate_mcg": 12, "vitamin_b12_mcg": 0.63, "choline_mg": 18.4, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 61, "selenium_mcg": 9.0},
        "Skimmed milk, cream, salt, microbial rennet, lactic cultures", [], 2, 200, 1.15, "Milbona",
    ),
    _cat(
        "black_beans_cooked", "Black Beans (Cooked)", "carb", "Mercadona",
        132, 8.9, 23.7, 0.54, 0.14, 0.3, 0.0, "0.3g natural", 180, 8.7, 2.4, 0,
        {"magnesium_mg": 70, "potassium_mg": 355, "iron_mg": 2.1, "zinc_mg": 1.12, "folate_mcg": 149, "vitamin_b12_mcg": 0, "choline_mg": 32.6, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 27, "selenium_mcg": 1.2},
        "Cooked black beans, water, salt", [], 1, 400, 0.85, "Hacendado",
    ),
    _cat(
        "avocado_raw", "Avocado (Hass, Raw)", "fat", "Mercadona",
        160, 2.0, 8.5, 14.7, 2.13, 0.7, 0.0, "0.7g natural", 7, 6.7, 2.0, 0,
        {"magnesium_mg": 29, "potassium_mg": 485, "iron_mg": 0.55, "zinc_mg": 0.64, "folate_mcg": 81, "vitamin_b12_mcg": 0, "choline_mg": 14.2, "vitamin_c_mg": 10.0, "vitamin_d_mcg": 0, "calcium_mg": 12, "selenium_mcg": 0.4},
        "100% fresh Hass avocado", [], 1, 400, 2.10, "Fresh Produce",
    ),
    _cat(
        "walnuts_raw", "Walnuts (Raw)", "fat", "Mercadona",
        654, 15.2, 13.7, 65.2, 6.13, 2.6, 0.0, "2.6g natural", 2, 6.7, 1.1, 0,
        {"magnesium_mg": 158, "potassium_mg": 441, "iron_mg": 2.91, "zinc_mg": 3.09, "folate_mcg": 98, "vitamin_b12_mcg": 0, "choline_mg": 39.2, "vitamin_c_mg": 1.3, "vitamin_d_mcg": 0, "calcium_mg": 98, "selenium_mcg": 4.9},
        "100% raw shelled walnuts", [], 1, 200, 2.25, "Hacendado",
    ),
    _cat(
        "psyllium_husk", "Psyllium Husk Powder", "supplement", "Amazon ES",
        180, 2.0, 88.0, 0.0, 0.0, 0.0, 0.0, "0g sugar", 40, 80.0, 70.0, 0,
        {"magnesium_mg": 12, "potassium_mg": 780, "iron_mg": 18.0, "zinc_mg": 0.5, "folate_mcg": 0, "vitamin_b12_mcg": 0, "choline_mg": 0, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 160, "selenium_mcg": 0},
        "100% pure Plantago ovata psyllium husk", [], 2, 500, 12.90, "Pure Husk",
    ),
    _cat(
        "whey_protein_isolate", "Whey Protein Isolate", "supplement", "Amazon ES",
        372, 88.0, 2.5, 1.0, 0.5, 1.5, 0.0, "1.5g natural", 180, 0.0, 0.0, 0,
        {"magnesium_mg": 60, "potassium_mg": 450, "iron_mg": 0.8, "zinc_mg": 1.2, "folate_mcg": 10, "vitamin_b12_mcg": 1.5, "choline_mg": 70, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 400, "selenium_mcg": 25.0},
        "Whey protein isolate (milk), soy lecithin (E322)",
        [{"code": "E322", "name": "Soy Lecithin", "category": "emulsifier", "risk": "low"}], 3, 1000, 29.00, "Isolate",
    ),
    _cat(
        "fish_oil_epa_dha", "Concentrated EPA/DHA Fish Oil (60% rTG)", "supplement", "Amazon ES",
        900, 0.0, 0.0, 100.0, 6.0, 0.0, 0.0, "0g sugar", 0, 0.0, 0.0, 60000,
        {"magnesium_mg": 0, "potassium_mg": 0, "iron_mg": 0, "zinc_mg": 0, "folate_mcg": 0, "vitamin_b12_mcg": 0, "choline_mg": 0, "vitamin_c_mg": 0, "vitamin_d_mcg": 0, "calcium_mg": 0, "selenium_mcg": 0},
        "Purified marine fish oil (60% EPA/DHA rTG), gelatin softgel, mixed tocopherols (E306).",
        [{"code": "E306", "name": "Tocopherols", "risk": "low"}], 3, 170, 22.00, "rTG Omega-3",
    ),
]

STARTER_PANTRY_STOCK: dict[str, float] = {
    "eggs_whole_cooked": 720.0,       # 12 eggs
    "potato_oven_190c": 1000.0,       # 1 kg baby potatoes
    "baby_tomatoes": 500.0,           # 1 pack
    "lidl_hummus_clasico": 200.0,     # 1 tub
    "milbona_skyr_natural": 600.0,    # 4 cups
    "wellmix_clear_whey_peach": 450.0,
    "altapharma_omega3_algenoel": 16.0,
    "vitamin_d3_2000iu": 15.0,
    "chicken_breast_grilled": 400.0,  # intentionally partial so Shopping List highlights deficit!
    "salmon_wild_cooked": 0.0,
    "pumpkin_seeds": 100.0,
    "brazil_nuts": 50.0,
    "spinach_cooked": 150.0,
    "broccoli_steamed": 0.0,
    "red_bell_pepper": 200.0,
    "lentils_cooked": 400.0,
    "chickpeas_cooked": 0.0,
    "quinoa_cooked": 250.0,
}


def seed_plan_defaults(conn: sqlite3.Connection) -> None:
    """Idempotently seed food_catalog, starter pantry_inventory, and 24-week Mon-Sun meal plans."""
    now = utc_now_iso()
    for item in DEFAULT_FOOD_CATALOG:
        conn.execute(
            """
            INSERT INTO food_catalog (
                id, name, brand, category, default_store,
                kcal_per_100g, protein_per_100g, carbs_per_100g, fat_per_100g, sfa_per_100g,
                total_sugar_per_100g, added_sugar_per_100g, natural_sugar_note,
                sodium_mg_per_100g, fiber_per_100g, soluble_fiber_per_100g, epa_dha_mg_per_100g,
                micronutrients_per_100g_json, ingredients_text, additives_json, nova_group,
                default_pack_grams, approx_pack_price_eur, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name=excluded.name,
                brand=excluded.brand,
                category=excluded.category,
                default_store=excluded.default_store,
                total_sugar_per_100g=excluded.total_sugar_per_100g,
                added_sugar_per_100g=excluded.added_sugar_per_100g,
                natural_sugar_note=excluded.natural_sugar_note,
                sodium_mg_per_100g=excluded.sodium_mg_per_100g,
                ingredients_text=excluded.ingredients_text,
                additives_json=excluded.additives_json,
                nova_group=excluded.nova_group,
                default_pack_grams=excluded.default_pack_grams,
                approx_pack_price_eur=excluded.approx_pack_price_eur,
                updated_at=excluded.updated_at
            WHERE food_catalog.source = 'catalog' AND food_catalog.label_override = 0
            """,
            (
                item["id"], item["name"], item["brand"], item["category"], item["default_store"],
                item["kcal_per_100g"], item["protein_per_100g"], item["carbs_per_100g"], item["fat_per_100g"], item["sfa_per_100g"],
                item["total_sugar_per_100g"], item["added_sugar_per_100g"], item["natural_sugar_note"],
                item["sodium_mg_per_100g"], item["fiber_per_100g"], item["soluble_fiber_per_100g"], item["epa_dha_mg_per_100g"],
                json.dumps(item["micronutrients_per_100g"]), item["ingredients_text"], json.dumps(item["additives"]), item["nova_group"],
                item["default_pack_grams"], item["approx_pack_price_eur"], now,
            ),
        )
        starter = STARTER_PANTRY_STOCK.get(item["id"], 0.0)
        conn.execute(
            """
            INSERT OR IGNORE INTO pantry_inventory (food_id, stock_grams, min_buffer_grams, last_store, updated_at)
            VALUES (?, ?, 0.0, ?, ?)
            """,
            (item["id"], starter, item["default_store"], now),
        )

    existing_plans = conn.execute("SELECT COUNT(*) FROM meal_plan_entries").fetchone()[0]
    if existing_plans == 0:
        for wk in range(1, 25):
            for dow in range(1, 8):
                is_fish_day = dow in (2, 4)
                is_weekend = dow in (6, 7)

                # Lunch / Meal 1 (11:30)
                if dow in (1, 3, 5):
                    lunch_title = "4-Egg Core Blueprint + Clear Whey"
                    lunch_items = [
                        ("eggs_whole_cooked", 240.0),
                        ("potato_oven_190c", 250.0),
                        ("baby_tomatoes", 150.0),
                        ("lidl_hummus_clasico", 60.0),
                        ("wellmix_clear_whey_peach", 30.0),
                        ("altapharma_omega3_algenoel", 1.34),
                        ("vitamin_d3_2000iu", 0.25),
                    ]
                else:
                    lunch_title = "3-Egg Core Blueprint + Clear Whey"
                    lunch_items = [
                        ("eggs_whole_cooked", 180.0),
                        ("potato_oven_190c", 250.0),
                        ("baby_tomatoes", 150.0),
                        ("lidl_hummus_clasico", 60.0),
                        ("wellmix_clear_whey_peach", 30.0),
                        ("vitamin_d3_2000iu", 0.25),
                    ]
                    if is_weekend:
                        lunch_items.append(("altapharma_omega3_algenoel", 1.34))

                # Afternoon Snack (15:30)
                snack_title = "Milbona Skyr + Pumpkin Seeds + Clear Whey"
                snack_items = [
                    ("milbona_skyr_natural", 200.0),
                    ("pumpkin_seeds", 30.0),
                    ("wellmix_clear_whey_peach", 30.0),
                ]
                if is_fish_day or is_weekend:
                    snack_items.append(("brazil_nuts", 5.0))

                # Dinner (18:30)
                if dow == 1:
                    dinner_title = "Chicken Breast + Baby Potatoes + Lentils + Spinach"
                    dinner_items = [("chicken_breast_grilled", 200.0), ("potato_oven_190c", 250.0), ("lentils_cooked", 200.0), ("spinach_cooked", 150.0)]
                elif dow == 2:
                    dinner_title = "Oven Salmon + Baby Potatoes + Broccoli + Red Pepper"
                    dinner_items = [("salmon_wild_cooked", 160.0), ("potato_oven_190c", 250.0), ("broccoli_steamed", 200.0), ("red_bell_pepper", 100.0)]
                elif dow == 3:
                    dinner_title = "Chicken Breast + Baby Potatoes + Chickpeas + Spinach"
                    dinner_items = [("chicken_breast_grilled", 200.0), ("potato_oven_190c", 250.0), ("chickpeas_cooked", 180.0), ("spinach_cooked", 150.0), ("red_bell_pepper", 100.0)]
                elif dow == 4:
                    dinner_title = "Oven Salmon + Lentils + Broccoli"
                    dinner_items = [("salmon_wild_cooked", 160.0), ("lentils_cooked", 200.0), ("broccoli_steamed", 200.0)]
                elif dow == 5:
                    dinner_title = "Chicken Breast + Baby Potatoes + Quinoa + Spinach"
                    dinner_items = [("chicken_breast_grilled", 200.0), ("potato_oven_190c", 250.0), ("quinoa_cooked", 125.0), ("spinach_cooked", 150.0), ("red_bell_pepper", 100.0)]
                elif dow == 6:
                    dinner_title = "Weekend Chicken + Baby Potatoes + Broccoli"
                    dinner_items = [("chicken_breast_grilled", 200.0), ("potato_oven_190c", 250.0), ("broccoli_steamed", 200.0), ("red_bell_pepper", 100.0)]
                else:
                    dinner_title = "Sunday Recovery: Chicken + Chickpeas + Spinach"
                    dinner_items = [("chicken_breast_grilled", 200.0), ("potato_oven_190c", 200.0), ("chickpeas_cooked", 180.0), ("spinach_cooked", 150.0)]

                for sort_idx, (slot, title, items_list) in enumerate([
                    ("lunch", lunch_title, lunch_items),
                    ("snack", snack_title, snack_items),
                    ("dinner", dinner_title, dinner_items),
                ]):
                    cur = conn.execute(
                        """
                        INSERT INTO meal_plan_entries (week_number, day_of_week, meal_slot, title, sort_order, is_active)
                        VALUES (?, ?, ?, ?, ?, 1)
                        """,
                        (wk, dow, slot, title, sort_idx),
                    )
                    entry_id = cur.lastrowid
                    for fid, g in items_list:
                        conn.execute(
                            "INSERT INTO meal_plan_items (meal_entry_id, food_id, planned_grams) VALUES (?, ?, ?)",
                            (entry_id, fid, g),
                        )
    conn.commit()


def _catalog_map(conn: sqlite3.Connection) -> dict[str, dict]:
    rows = conn.execute("SELECT * FROM food_catalog").fetchall()
    out: dict[str, dict] = {}
    for r in rows:
        d = dict(r)
        d["micronutrients_per_100g"] = json.loads(d.pop("micronutrients_per_100g_json", "{}") or "{}")
        d["additives"] = json.loads(d.pop("additives_json", "[]") or "[]")
        out[d["id"]] = d
    return out


LABEL_DENSITIES = {
    "kcal_per_100g": 1000,
    "protein_per_100g": 100,
    "carbs_per_100g": 100,
    "fat_per_100g": 100,
    "sfa_per_100g": 100,
    "fiber_per_100g": 100,
    "soluble_fiber_per_100g": 100,
    "total_sugar_per_100g": 100,
    "added_sugar_per_100g": 100,
    "sodium_mg_per_100g": 40000,
    "epa_dha_mg_per_100g": 100000,
}
LABEL_CATEGORIES = {"carb", "protein", "legume", "veg", "fat", "supplement"}


def fetch_food_catalog(conn: sqlite3.Connection) -> list[dict]:
    rows = sorted(_catalog_map(conn).values(), key=lambda row: row["name"].casefold())
    return [{**row, "nova_group": row["nova_group"] if row.get("nova_verified", 1) else None} for row in rows]


def custom_catalog_entries(catalog: list[dict]) -> list[dict]:
    default_ids = {item["id"] for item in DEFAULT_FOOD_CATALOG}
    return [row for row in catalog if row["id"] not in default_ids or row["source"] != "catalog" or row["label_override"]]


def fetch_custom_foods(conn: sqlite3.Connection) -> list[dict]:
    return custom_catalog_entries(fetch_food_catalog(conn))


def _label_number(value: Any, field: str, lo: float, hi: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"invalid_{field}")
    if not lo <= value <= hi:
        raise ValueError(f"out_of_range_{field}")
    return float(value)


def validate_label(data: dict, *, allow_empty_name: bool = False, allow_partial: bool = False) -> dict:
    """Normalize verified per-100g values shared by catalog saves and one-off logs."""
    def label_text(field: str, maximum: int) -> str:
        value = data.get(field, "")
        if not isinstance(value, str) or len(value) > maximum:
            raise ValueError(f"invalid_{field}")
        return value.strip()

    name = label_text("name", 160)
    brand = label_text("brand", 120)
    store = label_text("default_store", 120)
    ingredients = label_text("ingredients_text", 8000)
    category = data.get("category", "protein")
    if (not name and not allow_empty_name) or not isinstance(category, str) or category not in LABEL_CATEGORIES:
        raise ValueError("invalid_name_or_category")
    allowed, reason = validate_food_allowed(name, ingredients)
    if not allowed:
        raise DietaryViolation(reason or "excluded_food")
    densities = {
        field: _label_number(data.get(field, 0), field, 0, maximum)
        for field, maximum in LABEL_DENSITIES.items()
    }
    for part, whole in (
        ("sfa_per_100g", "fat_per_100g"),
        ("soluble_fiber_per_100g", "fiber_per_100g"),
        ("added_sugar_per_100g", "total_sugar_per_100g"),
        ("total_sugar_per_100g", "carbs_per_100g"),
    ):
        if densities[part] > densities[whole] and (not allow_partial or whole in data):
            raise ValueError(f"inconsistent_{part}")
    micros = data.get("micronutrients_per_100g", {})
    if not isinstance(micros, dict) or len(micros) > 40:
        raise ValueError("invalid_micronutrients")
    micronutrients = {
        key: _label_number(value, key, 0, 100000)
        for key, value in micros.items() if re.fullmatch(r"[a-z][a-z0-9_]{0,39}", key)
    }
    if len(micronutrients) != len(micros):
        raise ValueError("invalid_micronutrient_key")
    nova = data.get("nova_group")
    if nova is not None and (type(nova) is not int or nova not in range(1, 5)):
        raise ValueError("invalid_nova_group")
    return {
        "name": name, "brand": brand, "default_store": store, "category": category,
        "ingredients_text": ingredients, "micronutrients_per_100g": micronutrients,
        "additives": normalize_additives(data.get("additives", []), ingredients),
        "nova_group": nova,
        "default_pack_grams": _label_number(data.get("default_pack_grams", 100), "default_pack_grams", 1, 5000),
        **densities,
    }


def save_label_catalog(conn: sqlite3.Connection, label: dict, source: str, existing_id: str | None) -> str:
    """Upsert a verified catalog item and carry its merged nutrients into the current log."""
    micros = label["micronutrients_per_100g"]
    if existing_id is not None:
        existing = conn.execute(
            "SELECT micronutrients_per_100g_json, source FROM food_catalog WHERE id = ?", (existing_id,),
        ).fetchone()
        if existing is None:
            raise ValueError("unknown_food_id")
        micros = {**json.loads(existing["micronutrients_per_100g_json"] or "{}"), **micros}
        if existing["source"] == "catalog":
            source = "catalog"
    food_id = existing_id or f"label_{uuid.uuid4().hex}"
    values = {
        "name": label["name"], "brand": label["brand"], "default_store": label["default_store"],
        "category": label["category"], "ingredients_text": label["ingredients_text"],
        "micronutrients_per_100g_json": json.dumps(micros),
        "additives_json": json.dumps(label["additives"]),
        # The existing SQLite constraint requires a group. Track unknown separately by source metadata.
        "nova_group": label["nova_group"] or 1,
        "nova_verified": int(label["nova_group"] is not None),
        "default_pack_grams": label["default_pack_grams"], "source": source,
        "label_override": 1,
        "updated_at": utc_now_iso(), "natural_sugar_note": "",
        **{field: label[field] for field in LABEL_DENSITIES},
    }
    columns = ", ".join(values)
    updates = ", ".join(f"{field} = excluded.{field}" for field in values)
    conn.execute(
        f"INSERT INTO food_catalog (id, {columns}) VALUES (?, {', '.join('?' for _ in values)}) "
        f"ON CONFLICT(id) DO UPDATE SET {updates}",
        (food_id, *values.values()),
    )
    label["micronutrients_per_100g"] = micros
    return food_id


def catalog_item_snapshot(cat: dict, grams: float) -> dict:
    factor = grams / 100
    return {
        "name": cat["name"], "category": cat["category"], "grams": grams,
        "kcal": round(cat["kcal_per_100g"] * factor, 2),
        "sugar_g": round(cat["total_sugar_per_100g"] * factor, 3),
        "added_sugar_g": round(cat["added_sugar_per_100g"] * factor, 3),
        "sodium_mg": round(cat["sodium_mg_per_100g"] * factor, 3),
        "natural_sugar_note": cat.get("natural_sugar_note") or "",
        "nova_group": cat["nova_group"] if cat.get("nova_verified", 1) else None,
        "ingredients_text": cat["ingredients_text"], "additives": cat["additives"],
    }


def label_food_payload(label: dict, grams: float, source: str, food_id: str | None) -> dict:
    # The stable one-off ID gives repeat uses of the same label a frequency entry.
    identity = f'{label["name"].casefold()}|{label["brand"].casefold()}'
    item = {
        "food_id": food_id or f"once_{hashlib.sha256(identity.encode()).hexdigest()[:24]}",
        **catalog_item_snapshot(label, grams),
    }
    nutrients = portion_nutrients(label, grams)
    return {
        "source": source, "items": [item],
        "micronutrients": {key: value * grams / 100 for key, value in label["micronutrients_per_100g"].items()},
        **{f"total_{key}": amount for key, amount in nutrients.items()},
    }


def portion_nutrients(food: dict, grams: float) -> dict[str, float]:
    fields = {
        "kcal": "kcal", "protein_g": "protein", "carbs_g": "carbs", "fat_g": "fat",
        "sfa_g": "sfa", "fiber_g": "fiber", "soluble_fiber_g": "soluble_fiber", "epa_dha_mg": "epa_dha_mg",
    }
    return {key: round(food[f"{field}_per_100g"] * grams / 100, 4) for key, field in fields.items()}


def resolve_catalog_plate(conn: sqlite3.Connection, portions: object) -> dict:
    if not isinstance(portions, list) or not 1 <= len(portions) <= 100:
        raise ValueError("Choose between 1 and 100 foods.")
    catalog = _catalog_map(conn)
    items = []
    totals: dict[str, float] = {}
    micros: dict[str, float] = {}
    for portion in portions:
        if not isinstance(portion, dict) or not isinstance(portion.get("food_id"), str):
            raise TypeError("Choose a food from the catalog.")
        food = catalog.get(portion["food_id"])
        if food is None:
            raise ValueError("A selected food is no longer in the catalog.")
        grams = _label_number(portion.get("grams"), "grams", 0.01, 5000)
        nutrients = portion_nutrients(food, grams)
        items.append({"food_id": food["id"], **catalog_item_snapshot(food, grams), **nutrients})
        for key, value in nutrients.items():
            totals[key] = totals.get(key, 0) + value
        for key, density in food["micronutrients_per_100g"].items():
            micros[key] = micros.get(key, 0) + density * grams / 100
    return {"items": items, "micronutrients": micros, **{f"total_{k}": round(v, 3) for k, v in totals.items()}}


def deduct_pantry_for_items(
    conn: sqlite3.Connection,
    items: list[dict],
    ref_id: str,
    idempotency_prefix: str | None = None,
) -> list[dict]:
    """Deduct logged food grams from pantry_inventory (clamping at 0.0 and recording shortfalls)."""
    now = utc_now_iso()
    shortfalls: list[dict] = []
    for idx, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        fid = it.get("food_id")
        grams = float(it.get("grams") or 0)
        if not fid or grams <= 0:
            continue
        inv = conn.execute("SELECT stock_grams FROM pantry_inventory WHERE food_id = ?", (fid,)).fetchone()
        if inv is None:
            continue
        current = float(inv["stock_grams"])
        deduct = min(current, grams)
        shortfall = max(0.0, grams - current)
        new_stock = round(max(0.0, current - deduct), 2)
        conn.execute(
            "UPDATE pantry_inventory SET stock_grams = ?, updated_at = ? WHERE food_id = ?",
            (new_stock, now, fid),
        )
        idem = f"{idempotency_prefix}_{idx}_{fid}" if idempotency_prefix else None
        conn.execute(
            """
            INSERT OR IGNORE INTO pantry_ledger (
                food_id, delta_grams, shortfall_grams, reason, ref_id, idempotency_key, created_at
            ) VALUES (?, ?, ?, 'meal_log', ?, ?, ?)
            """,
            (fid, round(-deduct, 2), round(shortfall, 2), ref_id, idem, now),
        )
        if shortfall > 0.1:
            cat_row = conn.execute("SELECT name FROM food_catalog WHERE id = ?", (fid,)).fetchone()
            shortfalls.append({
                "food_id": fid,
                "name": cat_row["name"] if cat_row else fid,
                "shortfall_grams": round(shortfall, 1),
            })
    return shortfalls


def restore_pantry_for_ref(conn: sqlite3.Connection, ref_id: str) -> None:
    """Restore exact deducted_grams back into pantry_inventory when a meal is deleted."""
    now = utc_now_iso()
    rows = conn.execute(
        "SELECT food_id, delta_grams FROM pantry_ledger WHERE ref_id = ? AND reason = 'meal_log'",
        (ref_id,),
    ).fetchall()
    for r in rows:
        restore_g = abs(float(r["delta_grams"]))
        if restore_g <= 0:
            continue
        conn.execute(
            "UPDATE pantry_inventory SET stock_grams = ROUND(stock_grams + ?, 2), updated_at = ? WHERE food_id = ?",
            (restore_g, now, r["food_id"]),
        )
        conn.execute(
            """
            INSERT INTO pantry_ledger (food_id, delta_grams, shortfall_grams, reason, ref_id, created_at)
            VALUES (?, ?, 0, 'meal_unlog', ?, ?)
            """,
            (r["food_id"], round(restore_g, 2), ref_id, now),
        )


def enrich_food_payload_from_catalog(conn: sqlite3.Connection, data: dict) -> dict:
    """Compute sugar, added_sugar, sodium_mg, max nova_group, and deduplicated additives from items."""
    catalog = _catalog_map(conn)
    items = data.get("items") or []
    sugar_sum = float(data.get("total_sugar_g") or 0)
    added_sugar_sum = float(data.get("total_added_sugar_g") or 0)
    sodium_sum = float(data.get("total_sodium_mg") or 0)
    max_nova = int(data.get("nova_group") or 1)
    additives_seen = {a["code"]: a for a in normalize_additives(data.get("additives") or [])}
    snapshots = []
    for item in items:
        if not isinstance(item, dict):
            continue
        food_id = item.get("food_id")
        cat = catalog.get(food_id) if isinstance(food_id, str) else None
        grams = float(item.get("grams") or 0)
        snapshot = dict(item)
        if cat and grams > 0:
            snapshot.update(catalog_item_snapshot(cat, grams))
            if item.get("kcal") is not None:
                snapshot["kcal"] = item["kcal"]
        else:
            snapshot["additives"] = normalize_additives(
                item.get("additives") or [], str(item.get("ingredients_text") or ""),
            )
            if len(items) == 1 and not snapshot["additives"]:
                snapshot["additives"] = list(additives_seen.values())
            if "nova_group" not in snapshot:
                snapshot["nova_group"] = data.get("nova_group") if len(items) == 1 else None
        snapshots.append(snapshot)
        max_nova = max(max_nova, int(snapshot.get("nova_group") or 1))
        additives_seen.update({a["code"]: a for a in snapshot["additives"]})

    return {
        "total_sugar_g": round(sugar_sum or sum(float(it.get("sugar_g") or 0) for it in snapshots), 3),
        "total_added_sugar_g": round(added_sugar_sum or sum(float(it.get("added_sugar_g") or 0) for it in snapshots), 3),
        "total_sodium_mg": round(sodium_sum or sum(float(it.get("sodium_mg") or 0) for it in snapshots), 3),
        "nova_group": max(1, min(4, max_nova)),
        "additives_json": json.dumps(list(additives_seen.values())),
        "items_json": json.dumps(snapshots),
    }


def log_planned_meal(
    conn: sqlite3.Connection,
    meal_entry_id: int,
    log_date: str,
    idempotency_key: str | None = None,
) -> dict:
    """Snapshot planned meal macros/micros/NOVA/additives into food_logs and deduct pantry stock."""
    entry = conn.execute("SELECT * FROM meal_plan_entries WHERE id = ?", (meal_entry_id,)).fetchone()
    if entry is None:
        raise ValueError(f"meal_entry_id {meal_entry_id} not found")
    existing = conn.execute(
        "SELECT id FROM food_logs WHERE date = ? AND meal_entry_id = ? ORDER BY created_at LIMIT 1",
        (log_date, meal_entry_id),
    ).fetchone()
    if existing:
        return {"food_log_id": existing["id"], "shortfalls": [], "already_logged": True}
    plan_items = conn.execute(
        "SELECT food_id, planned_grams FROM meal_plan_items WHERE meal_entry_id = ?",
        (meal_entry_id,),
    ).fetchall()
    catalog = _catalog_map(conn)

    tot_kcal = tot_p = tot_c = tot_f = tot_sfa = tot_fib = tot_sol = tot_epa = 0.0
    tot_sug = tot_add_sug = tot_na = 0.0
    max_nova = 1
    micros_sum: dict[str, float] = {}
    additives_map: dict[str, dict] = {}
    snapshot_items: list[dict] = []

    for row in plan_items:
        fid = row["food_id"]
        g = float(row["planned_grams"])
        cat = catalog.get(fid)
        if not cat:
            continue
        fac = g / 100.0
        tot_kcal += cat["kcal_per_100g"] * fac
        tot_p += cat["protein_per_100g"] * fac
        tot_c += cat["carbs_per_100g"] * fac
        tot_f += cat["fat_per_100g"] * fac
        tot_sfa += cat["sfa_per_100g"] * fac
        tot_fib += cat["fiber_per_100g"] * fac
        tot_sol += cat["soluble_fiber_per_100g"] * fac
        tot_epa += cat["epa_dha_mg_per_100g"] * fac
        tot_sug += cat["total_sugar_per_100g"] * fac
        tot_add_sug += cat["added_sugar_per_100g"] * fac
        tot_na += cat["sodium_mg_per_100g"] * fac
        max_nova = max(max_nova, int(cat["nova_group"]))
        for a in cat["additives"]:
            additives_map[a["code"]] = a
        for mk, mv in cat["micronutrients_per_100g"].items():
            micros_sum[mk] = micros_sum.get(mk, 0.0) + float(mv or 0) * fac
        snapshot_items.append({
            "food_id": fid,
            **catalog_item_snapshot(cat, g),
        })

    food_log_id = f"food_{uuid.uuid4().hex[:10]}"
    now = utc_now_iso()
    slot_map = {"breakfast": "meal_1", "lunch": "meal_2", "snack": "snack", "dinner": "meal_3", "supplement": "snack"}
    meal_slot = slot_map.get(entry["meal_slot"], "meal_2")
    conn.execute(
        """
        INSERT INTO food_logs (
            id, timestamp, date, meal_slot, items_json,
            total_kcal, total_protein_g, total_carbs_g, total_fat_g,
            total_sfa_g, total_fiber_g, total_soluble_fiber_g, total_epa_dha_mg,
            total_sugar_g, total_added_sugar_g, total_sodium_mg, nova_group, additives_json, meal_entry_id,
            micronutrients_json, source, confirmed_by_user, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'planned_meal', 1, ?)
        """,
        (
            food_log_id, now, log_date, meal_slot, json.dumps(snapshot_items),
            round(tot_kcal), round(tot_p, 1), round(tot_c, 1), round(tot_f, 1),
            round(tot_sfa, 2), round(tot_fib, 1), round(tot_sol, 1), round(tot_epa),
            round(tot_sug, 1), round(tot_add_sug, 1), round(tot_na, 1), max_nova,
            json.dumps(list(additives_map.values())), meal_entry_id,
            json.dumps({k: round(v, 2) for k, v in micros_sum.items()}), now,
        ),
    )
    shortfalls = deduct_pantry_for_items(conn, snapshot_items, ref_id=food_log_id, idempotency_prefix=idempotency_key)
    return {"food_log_id": food_log_id, "shortfalls": shortfalls}


def update_meal_plan_entry(
    conn: sqlite3.Connection,
    entry_id: int,
    items: list[dict],
    title: str | None = None,
    apply_to_future_weeks: bool = False,
) -> dict:
    """Replace items in a planned meal after checking dietary exclusion rules."""
    entry = conn.execute("SELECT * FROM meal_plan_entries WHERE id = ?", (entry_id,)).fetchone()
    if entry is None:
        raise ValueError("Meal entry not found")
    catalog = _catalog_map(conn)

    clean_items: list[tuple[str, float]] = []
    for it in items:
        fid = str(it.get("food_id") or "")
        grams = float(it.get("planned_grams") or it.get("grams") or 0)
        if not math.isfinite(grams) or grams < 0:
            raise ValueError("invalid_planned_grams")
        if grams == 0:
            continue
        cat = catalog.get(fid)
        if not cat:
            raise ValueError(f"Unknown food_id '{fid}'")
        ok, reason = validate_food_allowed(cat["name"], cat["ingredients_text"])
        if not ok:
            raise ValueError(reason or "Food excluded")
        clean_items.append((fid, grams))

    if not clean_items:
        raise ValueError("meal_requires_positive_grams")

    target_ids = [entry_id]
    if apply_to_future_weeks:
        future_rows = conn.execute(
            """
            SELECT id FROM meal_plan_entries
            WHERE week_number > ? AND day_of_week = ? AND meal_slot = ?
            """,
            (entry["week_number"], entry["day_of_week"], entry["meal_slot"]),
        ).fetchall()
        target_ids.extend(r["id"] for r in future_rows)

    for tid in target_ids:
        if title:
            conn.execute("UPDATE meal_plan_entries SET title = ? WHERE id = ?", (title, tid))
        conn.execute("DELETE FROM meal_plan_items WHERE meal_entry_id = ?", (tid,))
        for fid, g in clean_items:
            conn.execute(
                "INSERT INTO meal_plan_items (meal_entry_id, food_id, planned_grams) VALUES (?, ?, ?)",
                (tid, fid, g),
            )
    return {"updated_entries": len(target_ids)}


def batch_restock_pantry(
    conn: sqlite3.Connection,
    items: list[dict],
    mode: str = "add",
    idempotency_key: str | None = None,
) -> dict:
    """Batch restock or set pantry stock; supports upserting new custom foods via API/CLI."""
    if idempotency_key:
        existing = conn.execute(
            "SELECT 1 FROM pantry_ledger WHERE idempotency_key = ?", (idempotency_key,)
        ).fetchone()
        if existing:
            return {"deduplicated": True, "updated": 0}

    now = utc_now_iso()
    for it in items:
        fid = str(it.get("food_id") or "").strip()
        name = str(it.get("name") or fid or "Custom Grocery").strip()
        ingredients = str(it.get("ingredients_text") or "")
        if not it.get("force_override"):
            ok, reason = validate_food_allowed(name, ingredients)
            if not ok:
                raise ValueError(reason or "Excluded food")

    updated = 0
    for idx, it in enumerate(items):
        fid = str(it.get("food_id") or "").strip()
        name = str(it.get("name") or fid or "Custom Grocery").strip()
        ingredients = str(it.get("ingredients_text") or "")

        if not fid:
            fid = "custom_" + "".join(ch if ch.isalnum() else "_" for ch in name.lower()).strip("_")[:32]

        cat_exists = conn.execute("SELECT id FROM food_catalog WHERE id = ?", (fid,)).fetchone()
        if cat_exists is None or it.get("kcal_per_100g") is not None:
            conn.execute(
                """
                INSERT INTO food_catalog (
                    id, name, brand, category, default_store,
                    kcal_per_100g, protein_per_100g, carbs_per_100g, fat_per_100g, sfa_per_100g,
                    total_sugar_per_100g, added_sugar_per_100g, natural_sugar_note,
                    sodium_mg_per_100g, fiber_per_100g, soluble_fiber_per_100g, epa_dha_mg_per_100g,
                    micronutrients_per_100g_json, ingredients_text, additives_json, nova_group,
                    default_pack_grams, approx_pack_price_eur, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    default_store=excluded.default_store,
                    kcal_per_100g=excluded.kcal_per_100g,
                    protein_per_100g=excluded.protein_per_100g,
                    carbs_per_100g=excluded.carbs_per_100g,
                    fat_per_100g=excluded.fat_per_100g,
                    sfa_per_100g=excluded.sfa_per_100g,
                    total_sugar_per_100g=excluded.total_sugar_per_100g,
                    added_sugar_per_100g=excluded.added_sugar_per_100g,
                    sodium_mg_per_100g=excluded.sodium_mg_per_100g,
                    ingredients_text=excluded.ingredients_text,
                    additives_json=excluded.additives_json,
                    nova_group=excluded.nova_group,
                    approx_pack_price_eur=excluded.approx_pack_price_eur,
                    updated_at=excluded.updated_at
                """,
                (
                    fid, name, it.get("brand", ""), it.get("category", "protein"), it.get("store", "Mercadona"),
                    float(it.get("kcal_per_100g", 120)), float(it.get("protein_per_100g", 10)),
                    float(it.get("carbs_per_100g", 10)), float(it.get("fat_per_100g", 3)),
                    float(it.get("sfa_per_100g", 0.5)), float(it.get("total_sugar_per_100g", 0)),
                    float(it.get("added_sugar_per_100g", 0)), it.get("natural_sugar_note", ""),
                    float(it.get("sodium_mg_per_100g", 50)), float(it.get("fiber_per_100g", 0)),
                    float(it.get("soluble_fiber_per_100g", 0)), float(it.get("epa_dha_mg_per_100g", 0)),
                    json.dumps(it.get("micronutrients_per_100g", {})), ingredients,
                    json.dumps(it.get("additives", [])), int(it.get("nova_group", 1)),
                    float(it.get("pack_grams", it.get("grams", 500))),
                    float(it.get("price_eur", 2.50)), now,
                ),
            )

        grams = float(it.get("grams") or 0)
        inv = conn.execute("SELECT stock_grams FROM pantry_inventory WHERE food_id = ?", (fid,)).fetchone()
        cur_stock = float(inv["stock_grams"]) if inv else 0.0
        if mode == "set":
            new_stock = max(0.0, grams)
            delta = new_stock - cur_stock
            reason = "manual_edit"
        else:
            new_stock = max(0.0, cur_stock + grams)
            delta = grams
            reason = "restock_api"

        conn.execute(
            """
            INSERT INTO pantry_inventory (
                food_id, stock_grams, min_buffer_grams, last_store, last_price_eur, last_pack_grams, last_restocked_at, updated_at
            ) VALUES (?, ?, 0, ?, ?, ?, ?, ?)
            ON CONFLICT(food_id) DO UPDATE SET
                stock_grams=excluded.stock_grams,
                last_store=COALESCE(excluded.last_store, pantry_inventory.last_store),
                last_price_eur=COALESCE(excluded.last_price_eur, pantry_inventory.last_price_eur),
                last_pack_grams=COALESCE(excluded.last_pack_grams, pantry_inventory.last_pack_grams),
                last_restocked_at=excluded.last_restocked_at,
                updated_at=excluded.updated_at
            """,
            (fid, round(new_stock, 2), it.get("store"), it.get("price_eur"), grams, now, now),
        )
        idem = f"{idempotency_key}_{idx}" if idempotency_key and idx > 0 else idempotency_key
        conn.execute(
            """
            INSERT OR IGNORE INTO pantry_ledger (
                food_id, delta_grams, shortfall_grams, reason, idempotency_key, store, price_eur, created_at
            ) VALUES (?, ?, 0, ?, ?, ?, ?, ?)
            """,
            (fid, round(delta, 2), reason, idem, it.get("store"), it.get("price_eur"), now),
        )
        updated += 1
    return {"deduplicated": False, "updated": updated}


def _logged_items(row: sqlite3.Row, catalog: dict[str, dict]) -> list[dict]:
    """Read immutable nutrition snapshots, with a catalog fallback for older logs."""
    items = [item for item in json.loads(row["items_json"] or "[]") if isinstance(item, dict)]
    resolved = []
    for item in items:
        food_id = item.get("food_id")
        cat = catalog.get(food_id) if isinstance(food_id, str) else None
        if cat and "additives" not in item:
            snapshot = catalog_item_snapshot(cat, float(item.get("grams") or 0))
            item = {**snapshot, **item}
        if "nova_group" not in item and not cat:
            item["nova_group"] = row["nova_group"] if len(items) == 1 else None
        resolved.append(item)
    return resolved


def _logged_additives(additives: object) -> dict[str, dict]:
    """Read legacy additive snapshots keyed by canonical E-code."""
    normalized = {}
    if isinstance(additives, list):
        for additive in additives:
            if isinstance(additive, dict) and additive.get("code"):
                code = normalize_additive_code(additive["code"])
                if code:
                    normalized[code] = {**additive, "code": code}
    return normalized


def compute_exposure_and_frequency(conn: sqlite3.Connection, today_str: str) -> dict:
    today = date.fromisoformat(today_str)
    week_start = (today - timedelta(days=6)).isoformat()
    month_start = (today - timedelta(days=29)).isoformat()
    catalog = _catalog_map(conn)
    rows = conn.execute(
        "SELECT * FROM food_logs WHERE date BETWEEN ? AND ? ORDER BY date, timestamp",
        (month_start, today_str),
    )
    foods: dict[str, dict] = {}
    additives: dict[str, dict] = {}
    nova_kcal = dict.fromkeys(range(1, 5), 0.0)
    kcal_7d = 0.0
    logged_days_30d: set[str] = set()
    additive_days_30d: set[str] = set()

    for row in rows:
        day = row["date"]
        in_week = day >= week_start
        row_additives = _logged_additives(json.loads(row["additives_json"] or "[]"))
        attributed: set[str] = set()
        unclassified_kcal = 0.0
        classified_kcal = 0.0
        logged_days_30d.add(day)
        items = _logged_items(row, catalog)
        has_unknown_item = any(item.get("nova_group") is None and "additives" in item for item in items)
        for item in items:
            name = item.get("name") or item.get("food_id") or "Unspecified food"
            food_id = item.get("food_id") or f"manual:{name.casefold()}"
            grams = float(item.get("grams") or 0)
            frequency = foods.setdefault(food_id, {
                "food_id": food_id, "name": name, "category": item.get("category") or "other",
                "count_7d": 0, "count_30d": 0, "days_7d": set(), "days_30d": set(),
                "total_grams_7d": 0.0, "total_grams_30d": 0.0, "last_date": day,
            })
            frequency["name"] = name
            frequency["last_date"] = day
            frequency["count_30d"] += 1
            frequency["days_30d"].add(day)
            frequency["total_grams_30d"] += grams
            if in_week:
                frequency["count_7d"] += 1
                frequency["days_7d"].add(day)
                frequency["total_grams_7d"] += grams
                kcal = float(item.get("kcal") or 0)
                group = item.get("nova_group")
                if group in nova_kcal:
                    nova_kcal[group] += kcal
                    classified_kcal += kcal
                else:
                    unclassified_kcal += kcal
            item_additives = _logged_additives(item["additives"]) if "additives" in item else (
                row_additives if len(items) == 1 else {}
            )
            for code, additive in item_additives.items():
                attributed.add(code)
                _record_additive(additives, additive, day, in_week, name)
        for code, additive in row_additives.items():
            if code not in attributed:
                _record_additive(additives, additive, day, in_week, None)
        if in_week:
            item_kcal = classified_kcal + unclassified_kcal
            residual = max(0.0, float(row["total_kcal"] or 0) - item_kcal)
            if residual > 0 and not has_unknown_item and row["nova_group"] in nova_kcal:
                nova_kcal[row["nova_group"]] += residual
            kcal_7d += item_kcal + residual
        if attributed or row_additives:
            additive_days_30d.add(day)

    for food in foods.values():
        for days in (7, 30):
            food[f"days_{days}d"] = len(food[f"days_{days}d"])
            grams_key = f"total_grams_{days}d"
            food[grams_key] = round(food[grams_key], 2)
    for additive in additives.values():
        additive["source_foods"] = sorted(additive["sources_30d"])
    logged_days_7d = {day for day in logged_days_30d if day >= week_start}
    streak = 0
    cursor = today_str if today_str in logged_days_30d else (today - timedelta(days=1)).isoformat()
    while cursor in logged_days_30d and cursor not in additive_days_30d:
        streak += 1
        cursor = (date.fromisoformat(cursor) - timedelta(days=1)).isoformat()
    return {
        "food_frequency": {
            "diversity_7d": sum(food["count_7d"] > 0 for food in foods.values()),
            "diversity_30d": len(foods),
            "top_foods": sorted(foods.values(), key=lambda food: (-food["count_7d"], -food["count_30d"], food["name"])),
        },
        "chemical_exposure": {
            "additives": sorted(additives.values(), key=lambda item: (-item["count_7d"], -item["count_30d"], item["code"])),
            "nova_7d_kcal_pct": {f"nova_{key}": round(kcal / kcal_7d * 100, 2) if kcal_7d else 0.0 for key, kcal in nova_kcal.items()},
            "unclassified_7d_kcal_pct": round(max(0.0, kcal_7d - sum(nova_kcal.values())) / kcal_7d * 100, 2) if kcal_7d else 0.0,
            "additive_free_days_7d": len(logged_days_7d - additive_days_30d),
            "additive_free_streak": streak,
            "logged_days_7d": len(logged_days_7d),
        },
    }


def _record_additive(ledger: dict[str, dict], additive: dict, day: str, in_week: bool, source: str | None) -> None:
    code = additive["code"]
    name, category = ADDITIVE_DETAILS.get(code, (code, "other"))
    record = ledger.setdefault(code, {
        "code": code, "name": additive.get("name") or name, "category": additive.get("category") or category,
        "count_7d": 0, "count_30d": 0, "sources_7d": {}, "sources_30d": {}, "last_date": day,
    })
    record["count_30d"] += 1
    record["count_7d"] += int(in_week)
    record["last_date"] = day
    if source:
        for days in (30, 7) if in_week else (30,):
            counts = record[f"sources_{days}d"]
            counts[source] = counts.get(source, 0) + 1


def compute_daily_intake_and_audit(conn: sqlite3.Connection, target_date: str, diag_targets: dict) -> dict:
    """Return 9 daily % intake bars plus NOVA/sugar/sodium/E-number audit of today's food."""
    catalog = _catalog_map(conn)
    rows = conn.execute("SELECT * FROM food_logs WHERE date = ? ORDER BY timestamp DESC", (target_date,)).fetchall()

    tot = {
        "kcal": 0.0, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 0.0, "sfa_g": 0.0,
        "total_sugar_g": 0.0, "added_sugar_g": 0.0, "sodium_mg": 0.0, "soluble_fiber_g": 0.0,
    }
    nova_kcal = {"1": 0.0, "2": 0.0, "3": 0.0, "4": 0.0}
    additives_tally: dict[str, dict] = {}
    entries_audit: list[dict] = []

    for r in rows:
        tot["kcal"] += float(r["total_kcal"] or 0)
        tot["protein_g"] += float(r["total_protein_g"] or 0)
        tot["carbs_g"] += float(r["total_carbs_g"] or 0)
        tot["fat_g"] += float(r["total_fat_g"] or 0)
        tot["sfa_g"] += float(r["total_sfa_g"] or 0)
        tot["soluble_fiber_g"] += float(r["total_soluble_fiber_g"] or 0)

        items = _logged_items(r, catalog)
        row_additives = _logged_additives(json.loads(r["additives_json"] or "[]"))
        row_nova = str(r["nova_group"] or 1)
        accounted_kcal = 0.0
        has_unitemized_kcal = not items
        counted_codes: set[str] = set()
        sugar_fields = {
            "total_sugar_g": ("total_sugar_g", "sugar_g"),
            "added_sugar_g": ("total_added_sugar_g", "added_sugar_g"),
            "sodium_mg": ("total_sodium_mg", "sodium_mg"),
        }
        for total, (row_key, item_key) in sugar_fields.items():
            tot[total] += float(r[row_key] or 0) or sum(float(item.get(item_key) or 0) for item in items)

        for item in items:
            name = item.get("name") or r["meal_slot"]
            kcal = float(item.get("kcal") or 0)
            nova_group = item.get("nova_group") or r["nova_group"] or 1
            unknown = item.get("nova_group") is None and "additives" in item
            nova_key = "unknown" if unknown else str(nova_group)
            nova_kcal[nova_key] = nova_kcal.get(nova_key, 0.0) + kcal
            accounted_kcal += kcal
            has_unitemized_kcal |= item.get("kcal") is None
            item_additives = _logged_additives(item["additives"]) if "additives" in item else (
                row_additives if len(items) == 1 else {}
            )
            for code, a in item_additives.items():
                counted_codes.add(code)
                count = additives_tally.setdefault(code, {**a, "count": 0, "sources": []})
                count["count"] += 1
                if name not in count["sources"]:
                    count["sources"].append(name)
            entries_audit.append({
                "food_name": name,
                "grams": float(item.get("grams") or 0),
                "kcal": round(kcal),
                **{
                    item_key: float(item.get(item_key, r[row_key] if len(items) == 1 else 0) or 0)
                    for row_key, item_key in sugar_fields.values()
                },
                "natural_sugar_note": item.get("natural_sugar_note", ""),
                "nova_group": None if unknown else nova_group,
                "ingredients_text": item.get("ingredients_text") or "",
                "additives": list(item_additives.values()),
            })

        for code, a in row_additives.items():
            if code not in counted_codes:
                additives_tally.setdefault(code, {**a, "count": 0, "sources": []})["count"] += 1
        if has_unitemized_kcal:
            nova_kcal[row_nova] = nova_kcal.get(row_nova, 0.0) + max(0.0, float(r["total_kcal"] or 0) - accounted_kcal)

    specs = [
        ("kcal", "Calories", diag_targets.get("kcal", 2450), "kcal", "target"),
        ("protein_g", "Protein", diag_targets.get("protein_g", 205), "g", "min"),
        ("carbs_g", "Carbs", diag_targets.get("carbs_g", 236), "g", "target"),
        ("fat_g", "Fat", diag_targets.get("fat_g", 70), "g", "target"),
        ("sfa_g", "Saturated Fat (LIPOGAIN Cap)", diag_targets.get("sfa_cap_g", 15.0), "g", "max"),
        ("total_sugar_g", "Total Sugar (Incl. Lactose)", 35.0, "g", "max"),
        ("added_sugar_g", "Added Sugar", 15.0, "g", "max"),
        ("sodium_mg", "Sodium", 2300.0, "mg", "max"),
        ("soluble_fiber_g", "Soluble Fiber (IRAS Floor)", diag_targets.get("soluble_fiber_g", 12.0), "g", "min"),
    ]
    intake_bars = []
    for key, label, target, unit, bound in specs:
        eaten = round(tot[key], 1)
        t_val = float(target or 1)
        pct = round((eaten / t_val) * 100.0, 1)
        delta = round(eaten - t_val, 1)
        if bound == "max":
            status = "over" if eaten > t_val else "warn" if pct >= 80 else "ok"
        elif bound == "min":
            status = "ok" if eaten >= t_val else "under"
        else:
            status = "over" if pct > 110 else "ok" if pct >= 85 else "under"
        intake_bars.append({
            "key": key, "label": label, "eaten": eaten, "target": t_val, "unit": unit,
            "pct": pct, "delta": delta, "bound": bound, "status": status,
        })

    kcal_total_nova = sum(nova_kcal.values())
    nova_pct = {
        k: round((v / kcal_total_nova) * 100.0) if kcal_total_nova > 0 else 0
        for k, v in nova_kcal.items()
    }

    return {
        "intake_bars": intake_bars,
        "audit": {
            "nova_kcal_pct": nova_pct,
            "additives_tally": sorted(additives_tally.values(), key=lambda x: (-x["count"], x["code"])),
            "food_entries_audit": entries_audit,
        },
    }


def compute_week_plan_and_shopping(
    conn: sqlite3.Connection,
    week_number: int,
    target_date: str,
) -> dict:
    """Return Week 1..24 Mon-Sun meal plan, live pantry stock, and store-grouped shopping list."""
    catalog = _catalog_map(conn)
    inv_rows = {
        r["food_id"]: dict(r)
        for r in conn.execute("SELECT * FROM pantry_inventory").fetchall()
    }
    logged_entry_ids = {
        int(r["meal_entry_id"])
        for r in conn.execute(
            "SELECT DISTINCT meal_entry_id FROM food_logs WHERE date = ? AND meal_entry_id IS NOT NULL",
            (target_date,),
        ).fetchall()
    }
    target_dt = date.fromisoformat(target_date)
    iso_week_start = (target_dt - timedelta(days=target_dt.weekday())).isoformat()
    iso_week_end = (target_dt + timedelta(days=6 - target_dt.weekday())).isoformat()
    logged_week_entry_ids = {
        int(r["meal_entry_id"])
        for r in conn.execute(
            "SELECT DISTINCT meal_entry_id FROM food_logs WHERE date >= ? AND date <= ? AND meal_entry_id IS NOT NULL",
            (iso_week_start, iso_week_end),
        ).fetchall()
    }

    entries = conn.execute(
        """
        SELECT * FROM meal_plan_entries
        WHERE week_number = ? AND is_active = 1
        ORDER BY day_of_week ASC, sort_order ASC, id ASC
        """,
        (week_number,),
    ).fetchall()

    days_map: dict[int, list[dict]] = {d: [] for d in range(1, 8)}
    weekly_need: dict[str, float] = {}

    for e in entries:
        m_items = conn.execute(
            "SELECT food_id, planned_grams FROM meal_plan_items WHERE meal_entry_id = ?",
            (e["id"],),
        ).fetchall()
        items_out = []
        m_kcal = m_p = m_sfa = 0.0
        is_logged_week = int(e["id"]) in logged_week_entry_ids
        for mi in m_items:
            fid = mi["food_id"]
            g = float(mi["planned_grams"])
            if not is_logged_week:
                weekly_need[fid] = weekly_need.get(fid, 0.0) + g
            cat = catalog.get(fid)
            stock_g = float(inv_rows.get(fid, {}).get("stock_grams", 0.0))
            if cat:
                fac = g / 100.0
                m_kcal += cat["kcal_per_100g"] * fac
                m_p += cat["protein_per_100g"] * fac
                m_sfa += cat["sfa_per_100g"] * fac
            items_out.append({
                "food_id": fid,
                "name": cat["name"] if cat else fid,
                "planned_grams": g,
                "stock_grams": round(stock_g, 1),
                "in_stock": stock_g >= g,
            })
        days_map[int(e["day_of_week"])].append({
            "id": e["id"],
            "week_number": e["week_number"],
            "day_of_week": e["day_of_week"],
            "meal_slot": e["meal_slot"],
            "title": e["title"],
            "kcal": round(m_kcal),
            "protein_g": round(m_p, 1),
            "sfa_g": round(m_sfa, 1),
            "logged_today": int(e["id"]) in logged_entry_ids,
            "items": items_out,
        })

    pantry_list = []
    for fid, cat in sorted(catalog.items(), key=lambda x: (x[1]["category"], x[1]["name"])):
        inv = inv_rows.get(fid, {})
        stock_g = float(inv.get("stock_grams", 0.0))
        need_g = round(weekly_need.get(fid, 0.0), 1)
        pantry_list.append({
            "food_id": fid,
            "name": cat["name"],
            "category": cat["category"],
            "default_store": inv.get("last_store") or cat["default_store"],
            "stock_grams": round(stock_g, 1),
            "weekly_need_grams": need_g,
            "default_pack_grams": cat["default_pack_grams"],
            "approx_pack_price_eur": inv.get("last_price_eur") or cat["approx_pack_price_eur"],
            "nova_group": cat["nova_group"],
        })

    shopping_items = []
    total_eur = 0.0
    for fid, need_g in sorted(weekly_need.items()):
        cat = catalog.get(fid)
        if not cat:
            continue
        inv = inv_rows.get(fid, {})
        stock_g = float(inv.get("stock_grams", 0.0))
        buf_g = float(inv.get("min_buffer_grams", 0.0))
        deficit_g = max(0.0, need_g + buf_g - stock_g)
        if deficit_g <= 0.1:
            continue
        pack_g = max(1.0, float(cat["default_pack_grams"] or 500.0))
        packs = math.ceil(deficit_g / pack_g)
        pack_price = float(inv.get("last_price_eur") or cat["approx_pack_price_eur"] or 2.50)
        est_cost = round(packs * pack_price, 2)
        total_eur += est_cost
        store = inv.get("last_store") or cat["default_store"]
        reminder_text = f"{cat['name']} — {round(deficit_g)}g ({packs} pack · ~€{est_cost:.2f} · {store})"
        shopping_items.append({
            "food_id": fid,
            "name": cat["name"],
            "store": store,
            "category": cat["category"],
            "weekly_need_grams": round(need_g),
            "stock_grams": round(stock_g),
            "deficit_grams": round(deficit_g),
            "packs_to_buy": packs,
            "est_cost_eur": est_cost,
            "reminder_text": reminder_text,
        })

    shopping_items.sort(key=lambda x: (x["store"], x["category"], x["name"]))
    return {
        "week_number": week_number,
        "days": [{"day_of_week": d, "meals": days_map[d]} for d in range(1, 8)],
        "pantry": pantry_list,
        "shopping_list": {
            "total_est_eur": round(total_eur, 2),
            "items_count": len(shopping_items),
            "items": shopping_items,
        },
    }
