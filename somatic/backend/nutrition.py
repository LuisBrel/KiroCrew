"""Micronutrient targets, organ-deficit rules, and exercise-to-muscle activation mapping."""

from __future__ import annotations

ALL_MUSCLE_ZONES = (
    "chest", "front_delts", "side_delts", "rear_delts", "biceps", "triceps",
    "forearms", "abs_rectus", "obliques", "tva_core", "quads", "tibialis",
    "traps", "lats", "rhomboids", "lower_back", "glutes", "hamstrings", "calves",
)

MICRONUTRIENT_KEYS = (
    "magnesium_mg", "potassium_mg", "iron_mg", "zinc_mg", "folate_mcg",
    "vitamin_b12_mcg", "choline_mg", "vitamin_c_mg", "vitamin_d_mcg",
    "calcium_mg", "selenium_mcg",
)

DAILY_MICRONUTRIENT_TARGETS = {
    "epa_dha_mg": {
        "target": 2000.0, "unit": "mg", "label": "EPA/DHA Omega-3", "cluster": "brain",
        "swap": "150g wild salmon, 120g mackerel, or Altapharma Algenöl 500 + rTG fish oil",
        "alternatives": [
            {"food_id": "salmon_wild_cooked", "label": "Wild Salmon (150g)", "grams": 150, "yield_text": "2,760 mg EPA/DHA · 19.7 mcg Vit D", "tag": "Best Whole Food", "prep_time": "12m pan", "cost_tier": "€€", "spain_price_eur": "~€2.85", "pct_target": 138, "source_type": "Whole Food"},
            {"food_id": "mackerel_fillet_cooked", "label": "Mackerel / Caballa (120g)", "grams": 120, "yield_text": "2,640 mg EPA/DHA · 19.3 mcg Vit D", "tag": "Budget Fish", "prep_time": "6m / tin", "cost_tier": "€", "spain_price_eur": "~€1.35", "pct_target": 132, "source_type": "Budget"},
            {"food_id": "trout_rainbow_cooked", "label": "Rainbow Trout / Trucha (150g)", "grams": 150, "yield_text": "1,725 mg EPA/DHA · 28.5 mcg Vit D", "tag": "Spain Staple", "prep_time": "12m oven", "cost_tier": "€€", "spain_price_eur": "~€1.95", "pct_target": 86, "source_type": "Whole Food"},
            {"food_id": "altapharma_omega3_algenoel", "label": "Algenöl 500 (2 caps)", "grams": 1.34, "yield_text": "510 mg EPA/DHA (base maintenance)", "tag": "Fridge", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.36", "pct_target": 26, "source_type": "Fridge"},
            {"food_id": "fish_oil_epa_dha", "label": "60% rTG Fish Oil (3.4g / 3 caps)", "grams": 3.4, "yield_text": "2,040 mg EPA/DHA · 31 kcal", "tag": "Fast Dose", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 102, "source_type": "Fast"},
            {"food_id": "tuna_canned_natural", "label": "Tuna al Natural (112g / 2 tins)", "grams": 112, "yield_text": "269 mg EPA/DHA · 28.6g P", "tag": "Fast Protein", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€1.50", "pct_target": 13, "source_type": "Fast"},
        ],
    },
    "choline_mg": {
        "target": 550.0, "unit": "mg", "label": "Choline", "cluster": "brain",
        "swap": "2 whole eggs, 200g Atlantic cod, or 150g edamame",
        "alternatives": [
            {"food_id": "eggs_whole_cooked", "label": "2 Whole Eggs (120g)", "grams": 120, "yield_text": "353 mg Choline · 15.1g P", "tag": "Fridge", "prep_time": "4 min", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 64, "source_type": "Fridge"},
            {"food_id": "atlantic_cod_cooked", "label": "Atlantic Cod / Bacalao (200g)", "grams": 200, "yield_text": "167 mg Choline · 0.3g SFA", "tag": "Ultra-Lean", "prep_time": "10m pan", "cost_tier": "€€", "spain_price_eur": "~€2.60", "pct_target": 30, "source_type": "Whole Food"},
            {"food_id": "chicken_breast_grilled", "label": "Chicken Breast (200g)", "grams": 200, "yield_text": "171 mg Choline · 62g P", "tag": "High Protein", "prep_time": "10m pan", "cost_tier": "€", "spain_price_eur": "~€1.60", "pct_target": 31, "source_type": "Budget"},
            {"food_id": "salmon_wild_cooked", "label": "Wild Salmon (150g)", "grams": 150, "yield_text": "136 mg Choline · 2,760mg EPA/DHA", "tag": "Brain Dual", "prep_time": "12m pan", "cost_tier": "€€", "spain_price_eur": "~€2.85", "pct_target": 25, "source_type": "Whole Food"},
            {"food_id": "edamame_cooked", "label": "Steamed Edamame (150g)", "grams": 150, "yield_text": "84 mg Choline · 467 mcg Folate", "tag": "Plant Fast", "prep_time": "4m micro", "cost_tier": "€", "spain_price_eur": "~€0.90", "pct_target": 15, "source_type": "Fast"},
        ],
    },
    "magnesium_mg": {
        "target": 420.0, "unit": "mg", "label": "Magnesium", "cluster": "brain",
        "swap": "30g pumpkin seeds, 150g steamed spinach, or 200g quinoa",
        "alternatives": [
            {"food_id": "pumpkin_seeds", "label": "Pumpkin Seeds / Pipas (30g)", "grams": 30, "yield_text": "178 mg Mg · 9.1g P · 2.3mg Zn", "tag": "Fastest Dense", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.42", "pct_target": 42, "source_type": "Fast"},
            {"food_id": "spinach_cooked", "label": "Steamed Spinach (150g)", "grams": 150, "yield_text": "131 mg Mg · 35 kcal", "tag": "Best Whole Food", "prep_time": "3 min", "cost_tier": "€", "spain_price_eur": "~€0.65", "pct_target": 31, "source_type": "Fast"},
            {"food_id": "quinoa_cooked", "label": "Cooked Quinoa (200g)", "grams": 200, "yield_text": "128 mg Mg · 5.6g Fiber", "tag": "Staple Carb", "prep_time": "15m boil", "cost_tier": "€", "spain_price_eur": "~€0.55", "pct_target": 30, "source_type": "Budget"},
            {"food_id": "white_beans_cooked", "label": "White Beans / Alubias Jar (200g)", "grams": 200, "yield_text": "126 mg Mg · 908mg K", "tag": "Budget Jar", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 30, "source_type": "Budget"},
            {"food_id": "lidl_hummus_clasico", "label": "Lidl Hummus Clásico (80g)", "grams": 80, "yield_text": "50 mg Mg · 3.1g Fiber", "tag": "Fridge", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.44", "pct_target": 12, "source_type": "Fridge"},
            {"food_id": "dark_chocolate_85", "label": "Dark Chocolate 85% (20g)", "grams": 20, "yield_text": "46 mg Mg · 2.4mg Iron", "tag": "Treat", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.35", "pct_target": 11, "source_type": "Fast"},
        ],
    },
    "folate_mcg": {
        "target": 400.0, "unit": "mcg", "label": "Folate (B9)", "cluster": "brain",
        "swap": "150g edamame, 180g lentils, or 200g broccoli",
        "alternatives": [
            {"food_id": "edamame_cooked", "label": "Steamed Edamame (150g)", "grams": 150, "yield_text": "467 mcg Folate · 17.9g P", "tag": "Top Source", "prep_time": "4m micro", "cost_tier": "€", "spain_price_eur": "~€0.90", "pct_target": 117, "source_type": "Fast"},
            {"food_id": "lentils_cooked", "label": "Cooked Lentils (180g)", "grams": 180, "yield_text": "326 mcg Folate · 14.2g Fiber", "tag": "Best Budget", "prep_time": "2m micro", "cost_tier": "€", "spain_price_eur": "~€0.40", "pct_target": 82, "source_type": "Budget"},
            {"food_id": "broccoli_steamed", "label": "Steamed Broccoli (200g)", "grams": 200, "yield_text": "216 mcg Folate · 130mg Vit C", "tag": "Low Calorie", "prep_time": "5m steam", "cost_tier": "€", "spain_price_eur": "~€0.70", "pct_target": 54, "source_type": "Fast"},
            {"food_id": "spinach_cooked", "label": "Steamed Spinach (150g)", "grams": 150, "yield_text": "219 mcg Folate · 131mg Mg", "tag": "Ultra-Lean", "prep_time": "3 min", "cost_tier": "€", "spain_price_eur": "~€0.65", "pct_target": 55, "source_type": "Fast"},
            {"food_id": "white_beans_cooked", "label": "White Beans / Alubias Jar (200g)", "grams": 200, "yield_text": "162 mcg Folate · 14.6g P", "tag": "Zero-Cook", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 41, "source_type": "Budget"},
            {"food_id": "lidl_hummus_clasico", "label": "Lidl Hummus Clásico (80g)", "grams": 80, "yield_text": "58 mcg Folate · 218 kcal", "tag": "Fridge", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.44", "pct_target": 15, "source_type": "Fridge"},
        ],
    },
    "vitamin_b12_mcg": {
        "target": 2.4, "unit": "mcg", "label": "Vitamin B12", "cluster": "brain",
        "swap": "120g mackerel, 150g trout/salmon, 112g tuna, or Milbona Skyr",
        "alternatives": [
            {"food_id": "mackerel_fillet_cooked", "label": "Mackerel / Caballa (120g)", "grams": 120, "yield_text": "10.4 mcg B12 · 2,640mg EPA/DHA", "tag": "Top Budget", "prep_time": "6m / tin", "cost_tier": "€", "spain_price_eur": "~€1.35", "pct_target": 433, "source_type": "Budget"},
            {"food_id": "trout_rainbow_cooked", "label": "Rainbow Trout / Trucha (150g)", "grams": 150, "yield_text": "8.1 mcg B12 · 1,725mg EPA/DHA", "tag": "Spain Staple", "prep_time": "12m oven", "cost_tier": "€€", "spain_price_eur": "~€1.95", "pct_target": 338, "source_type": "Whole Food"},
            {"food_id": "salmon_wild_cooked", "label": "Wild Salmon (150g)", "grams": 150, "yield_text": "4.6 mcg B12 · 2,760mg EPA/DHA", "tag": "Dual Target", "prep_time": "12m pan", "cost_tier": "€€", "spain_price_eur": "~€2.85", "pct_target": 192, "source_type": "Whole Food"},
            {"food_id": "tuna_canned_natural", "label": "Tuna al Natural (112g / 2 tins)", "grams": 112, "yield_text": "3.2 mcg B12 · 28.6g P", "tag": "Zero-Cook", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€1.50", "pct_target": 133, "source_type": "Fast"},
            {"food_id": "eggs_whole_cooked", "label": "2 Whole Eggs (120g)", "grams": 120, "yield_text": "1.3 mcg B12 · 353mg Choline", "tag": "Fridge", "prep_time": "4 min", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 54, "source_type": "Fridge"},
            {"food_id": "milbona_skyr_natural", "label": "Milbona Skyr (150g)", "grams": 150, "yield_text": "1.1 mcg B12 · 16.5g P", "tag": "Fridge", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.55", "pct_target": 46, "source_type": "Fridge"},
        ],
    },
    "potassium_mg": {
        "target": 3500.0, "unit": "mg", "label": "Potassium", "cluster": "electrolytes",
        "swap": "250g oven-baked baby potatoes, 200g white beans, or 150g spinach",
        "alternatives": [
            {"food_id": "potato_oven_190c", "label": "Oven Baby Potatoes (250g)", "grams": 250, "yield_text": "1,338 mg K · 280 kcal", "tag": "Fridge", "prep_time": "18m oven", "cost_tier": "€", "spain_price_eur": "~€0.50", "pct_target": 38, "source_type": "Fridge"},
            {"food_id": "white_beans_cooked", "label": "White Beans / Alubias Jar (200g)", "grams": 200, "yield_text": "908 mg K · 14.6g P", "tag": "Budget Jar", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 26, "source_type": "Budget"},
            {"food_id": "spinach_cooked", "label": "Steamed Spinach (150g)", "grams": 150, "yield_text": "699 mg K · 35 kcal", "tag": "Low Calorie", "prep_time": "3 min", "cost_tier": "€", "spain_price_eur": "~€0.65", "pct_target": 20, "source_type": "Fast"},
            {"food_id": "edamame_cooked", "label": "Steamed Edamame (150g)", "grams": 150, "yield_text": "654 mg K · 17.9g P", "tag": "Fast Protein", "prep_time": "4m micro", "cost_tier": "€", "spain_price_eur": "~€0.90", "pct_target": 19, "source_type": "Fast"},
            {"food_id": "banana_raw", "label": "Plátano de Canarias (120g)", "grams": 120, "yield_text": "430 mg K · 107 kcal", "tag": "Zero-Cook", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.30", "pct_target": 12, "source_type": "Fast"},
            {"food_id": "baby_tomatoes", "label": "Baby Tomatoes (150g)", "grams": 150, "yield_text": "356 mg K · 27 kcal", "tag": "Fridge", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.75", "pct_target": 10, "source_type": "Fridge"},
        ],
    },
    "calcium_mg": {
        "target": 1000.0, "unit": "mg", "label": "Calcium", "cluster": "electrolytes",
        "swap": "150g calcium-set tofu, 200g kefir, Milbona Skyr, or chia seeds",
        "alternatives": [
            {"food_id": "tofu_firm", "label": "Firm Tofu Calcium-Set (150g)", "grams": 150, "yield_text": "525 mg Ca · 23.7g P", "tag": "Top Dense", "prep_time": "6m pan", "cost_tier": "€", "spain_price_eur": "~€0.85", "pct_target": 53, "source_type": "Budget"},
            {"food_id": "kefir_natural", "label": "Natural Kefir (200g)", "grams": 200, "yield_text": "240 mg Ca · 6.8g P · Probiotic", "tag": "Zero-Cook", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.55", "pct_target": 24, "source_type": "Fast"},
            {"food_id": "milbona_skyr_natural", "label": "Milbona Skyr (150g)", "grams": 150, "yield_text": "165 mg Ca · 16.5g P", "tag": "Fridge", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.55", "pct_target": 17, "source_type": "Fridge"},
            {"food_id": "white_beans_cooked", "label": "White Beans / Alubias Jar (200g)", "grams": 200, "yield_text": "146 mg Ca · 12.6g Fiber", "tag": "Budget Jar", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 15, "source_type": "Budget"},
            {"food_id": "chia_seeds", "label": "Chia Seeds (20g)", "grams": 20, "yield_text": "126 mg Ca · 6.9g Fiber", "tag": "Add to Skyr", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.20", "pct_target": 13, "source_type": "Fast"},
            {"food_id": "wellmix_clear_whey_peach", "label": "WellMix Clear Whey (30g)", "grams": 30, "yield_text": "114 mg Ca · 24.3g P", "tag": "Fridge", "prep_time": "30s shake", "cost_tier": "€", "spain_price_eur": "~€0.95", "pct_target": 11, "source_type": "Fridge"},
        ],
    },
    "iron_mg": {
        "target": 11.0, "unit": "mg", "label": "Iron", "cluster": "muscle",
        "swap": "180g lentils, 200g white beans, 150g spinach, or 30g pumpkin seeds",
        "alternatives": [
            {"food_id": "lentils_cooked", "label": "Cooked Lentils (180g)", "grams": 180, "yield_text": "6.0 mg Iron · 16.2g P", "tag": "Best Budget", "prep_time": "2m micro", "cost_tier": "€", "spain_price_eur": "~€0.40", "pct_target": 55, "source_type": "Budget"},
            {"food_id": "white_beans_cooked", "label": "White Beans / Alubias Jar (200g)", "grams": 200, "yield_text": "5.8 mg Iron · 14.6g P", "tag": "Zero-Cook", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 53, "source_type": "Budget"},
            {"food_id": "spinach_cooked", "label": "Steamed Spinach (150g)", "grams": 150, "yield_text": "5.4 mg Iron · 131mg Mg", "tag": "Low Calorie", "prep_time": "3 min", "cost_tier": "€", "spain_price_eur": "~€0.65", "pct_target": 49, "source_type": "Fast"},
            {"food_id": "tofu_firm", "label": "Firm Tofu (150g)", "grams": 150, "yield_text": "4.1 mg Iron · 23.7g P", "tag": "Plant Protein", "prep_time": "6m pan", "cost_tier": "€", "spain_price_eur": "~€0.85", "pct_target": 37, "source_type": "Budget"},
            {"food_id": "pumpkin_seeds", "label": "Pumpkin Seeds (30g)", "grams": 30, "yield_text": "2.6 mg Iron · 178mg Mg", "tag": "Zero-Cook", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.42", "pct_target": 24, "source_type": "Fast"},
            {"food_id": "potato_oven_190c", "label": "Oven Baby Potatoes (250g)", "grams": 250, "yield_text": "2.25 mg Iron · 1,338mg K", "tag": "Fridge", "prep_time": "18m oven", "cost_tier": "€", "spain_price_eur": "~€0.50", "pct_target": 20, "source_type": "Fridge"},
        ],
    },
    "zinc_mg": {
        "target": 11.0, "unit": "mg", "label": "Zinc", "cluster": "muscle",
        "swap": "200g turkey breast, 30g pumpkin seeds, 150g tofu, or chickpeas",
        "alternatives": [
            {"food_id": "turkey_breast_grilled", "label": "Turkey Breast (200g)", "grams": 200, "yield_text": "3.4 mg Zinc · 60.2g P", "tag": "High Protein", "prep_time": "10m pan", "cost_tier": "€", "spain_price_eur": "~€1.75", "pct_target": 31, "source_type": "Whole Food"},
            {"food_id": "pumpkin_seeds", "label": "Pumpkin Seeds / Pipas (30g)", "grams": 30, "yield_text": "2.3 mg Zinc · 178mg Mg", "tag": "Fastest Snack", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.42", "pct_target": 21, "source_type": "Fast"},
            {"food_id": "tofu_firm", "label": "Firm Tofu (150g)", "grams": 150, "yield_text": "2.4 mg Zinc · 525mg Ca", "tag": "Plant Dual", "prep_time": "6m pan", "cost_tier": "€", "spain_price_eur": "~€0.85", "pct_target": 22, "source_type": "Budget"},
            {"food_id": "chickpeas_cooked", "label": "Cooked Chickpeas (160g)", "grams": 160, "yield_text": "2.4 mg Zinc · 3.7g Sol. Fiber", "tag": "Budget Jar", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.35", "pct_target": 22, "source_type": "Budget"},
            {"food_id": "edamame_cooked", "label": "Steamed Edamame (150g)", "grams": 150, "yield_text": "2.1 mg Zinc · 17.9g P", "tag": "Fast Snack", "prep_time": "4m micro", "cost_tier": "€", "spain_price_eur": "~€0.90", "pct_target": 19, "source_type": "Fast"},
            {"food_id": "lidl_hummus_clasico", "label": "Lidl Hummus Clásico (80g)", "grams": 80, "yield_text": "1.3 mg Zinc · 50mg Mg", "tag": "Fridge", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.44", "pct_target": 12, "source_type": "Fridge"},
        ],
    },
    "vitamin_c_mg": {
        "target": 90.0, "unit": "mg", "label": "Vitamin C", "cluster": "muscle",
        "swap": "150g red bell pepper, 2 green kiwis, 1 orange, or 150g broccoli",
        "alternatives": [
            {"food_id": "red_bell_pepper", "label": "Red Bell Pepper / Pimiento (150g)", "grams": 150, "yield_text": "191 mg Vit C · 47 kcal", "tag": "Top Raw", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 212, "source_type": "Fast"},
            {"food_id": "kiwi_green", "label": "2 Green Kiwis (150g)", "grams": 150, "yield_text": "139 mg Vit C · 468mg K", "tag": "Zero-Cook", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.75", "pct_target": 154, "source_type": "Fast"},
            {"food_id": "broccoli_steamed", "label": "Steamed Broccoli (150g)", "grams": 150, "yield_text": "97 mg Vit C · 53 kcal", "tag": "Best Veg", "prep_time": "5m steam", "cost_tier": "€", "spain_price_eur": "~€0.55", "pct_target": 108, "source_type": "Fast"},
            {"food_id": "orange_fresh", "label": "Fresh Orange / Naranja (180g)", "grams": 180, "yield_text": "96 mg Vit C · 85 kcal", "tag": "Spain Cheap", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.35", "pct_target": 107, "source_type": "Budget"},
            {"food_id": "potato_oven_190c", "label": "Oven Baby Potatoes (250g)", "grams": 250, "yield_text": "35 mg Vit C · 1,338mg K", "tag": "Fridge", "prep_time": "18m oven", "cost_tier": "€", "spain_price_eur": "~€0.50", "pct_target": 39, "source_type": "Fridge"},
            {"food_id": "baby_tomatoes", "label": "Baby Tomatoes (150g)", "grams": 150, "yield_text": "21 mg Vit C · 356mg K", "tag": "Fridge", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.75", "pct_target": 23, "source_type": "Fridge"},
        ],
    },
    "vitamin_d_mcg": {
        "target": 15.0, "unit": "mcg", "label": "Vitamin D", "cluster": "muscle",
        "swap": "Vitamin D3 2,000 IU cap, 150g trout/salmon, or 120g mackerel",
        "alternatives": [
            {"food_id": "vitamin_d3_2000iu", "label": "Vitamin D3 2,000 IU (1 cap)", "grams": 0.25, "yield_text": "50.0 mcg Vit D · 333% Target", "tag": "Cheapest Daily", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.06", "pct_target": 333, "source_type": "Fast"},
            {"food_id": "trout_rainbow_cooked", "label": "Rainbow Trout / Trucha (150g)", "grams": 150, "yield_text": "28.5 mcg Vit D · 1,725mg EPA/DHA", "tag": "Spain Staple", "prep_time": "12m oven", "cost_tier": "€€", "spain_price_eur": "~€1.95", "pct_target": 190, "source_type": "Whole Food"},
            {"food_id": "salmon_wild_cooked", "label": "Wild Salmon (150g)", "grams": 150, "yield_text": "19.7 mcg Vit D · 2,760mg EPA/DHA", "tag": "Best Whole Food", "prep_time": "12m pan", "cost_tier": "€€", "spain_price_eur": "~€2.85", "pct_target": 131, "source_type": "Whole Food"},
            {"food_id": "mackerel_fillet_cooked", "label": "Mackerel / Caballa (120g)", "grams": 120, "yield_text": "19.3 mcg Vit D · 2,640mg EPA/DHA", "tag": "Budget Fish", "prep_time": "6m / tin", "cost_tier": "€", "spain_price_eur": "~€1.35", "pct_target": 129, "source_type": "Budget"},
            {"food_id": "eggs_whole_cooked", "label": "2 Whole Eggs (120g)", "grams": 120, "yield_text": "2.6 mcg Vit D · 353mg Choline", "tag": "Fridge", "prep_time": "4 min", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 17, "source_type": "Fridge"},
        ],
    },
    "selenium_mcg": {
        "target": 55.0, "unit": "mcg", "label": "Selenium", "cluster": "hepatic",
        "swap": "2 Brazil nuts (10g), 112g tuna, 150g salmon, or 2 whole eggs",
        "alternatives": [
            {"food_id": "brazil_nuts", "label": "2 Brazil Nuts (10g)", "grams": 10, "yield_text": "191.7 mcg Se · 349% Target", "tag": "2-Nut Fix", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.20", "pct_target": 349, "source_type": "Fast"},
            {"food_id": "tuna_canned_natural", "label": "Tuna al Natural (112g / 2 tins)", "grams": 112, "yield_text": "90.0 mcg Se · 28.6g P", "tag": "Zero-Cook", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€1.50", "pct_target": 164, "source_type": "Fast"},
            {"food_id": "salmon_wild_cooked", "label": "Wild Salmon (150g)", "grams": 150, "yield_text": "70.2 mcg Se · 2,760mg EPA/DHA", "tag": "Best Whole Food", "prep_time": "12m pan", "cost_tier": "€€", "spain_price_eur": "~€2.85", "pct_target": 128, "source_type": "Whole Food"},
            {"food_id": "mackerel_fillet_cooked", "label": "Mackerel / Caballa (120g)", "grams": 120, "yield_text": "52.9 mcg Se · 2,640mg EPA/DHA", "tag": "Budget Fish", "prep_time": "6m / tin", "cost_tier": "€", "spain_price_eur": "~€1.35", "pct_target": 96, "source_type": "Budget"},
            {"food_id": "eggs_whole_cooked", "label": "2 Whole Eggs (120g)", "grams": 120, "yield_text": "37.0 mcg Se · 353mg Choline", "tag": "Fridge", "prep_time": "4 min", "cost_tier": "€", "spain_price_eur": "~€0.45", "pct_target": 67, "source_type": "Fridge"},
            {"food_id": "sunflower_seeds", "label": "Sunflower Seeds / Pipas (30g)", "grams": 30, "yield_text": "15.9 mcg Se · 98mg Mg", "tag": "Budget Snack", "prep_time": "No-cook", "cost_tier": "€", "spain_price_eur": "~€0.18", "pct_target": 29, "source_type": "Budget"},
        ],
    },
}

MODALITY_DEFAULT_MUSCLES: dict[str, tuple[str, ...]] = {
    "rt_a": ("quads", "glutes", "chest", "front_delts", "triceps", "hamstrings", "lower_back", "lats", "biceps"),
    "rt_b": ("hamstrings", "glutes", "lower_back", "quads", "front_delts", "side_delts", "triceps", "rhomboids", "lats", "rear_delts", "biceps"),
    "rt_c": ("chest", "quads", "glutes", "lats", "rhomboids", "calves", "abs_rectus"),
    "day_1": ("chest", "lats", "rhomboids", "hamstrings", "glutes", "front_delts", "side_delts", "biceps", "triceps", "forearms"),
    "day_2": ("quads", "glutes", "rhomboids", "lats", "chest", "side_delts", "biceps", "forearms", "calves", "tibialis"),
    "day_3": ("chest", "quads", "glutes", "rear_delts", "hamstrings", "biceps", "forearms", "tva_core", "abs_rectus"),
    "zone2_mict": ("calves", "glutes", "tibialis", "hamstrings"),
    "outdoor_zone2": ("calves", "glutes", "tibialis", "quads"),
    "mobility_recovery": ("tva_core", "obliques", "lower_back"),
    "tva_vacuum": ("tva_core", "obliques", "abs_rectus"),
}

EXERCISE_MUSCLES: dict[str, tuple[str, ...]] = {
    "bench_press": ("chest", "front_delts", "triceps", "side_delts"),
    "single_arm_db_row": ("lats", "rhomboids", "rear_delts", "biceps", "forearms"),
    "db_rdl": ("hamstrings", "glutes", "lower_back", "forearms", "traps"),
    "db_overhead_press": ("front_delts", "side_delts", "triceps", "traps", "tva_core"),
    "db_bicep_curl": ("biceps", "forearms"),
    "db_tricep_extension": ("triceps", "front_delts"),
    "bulgarian_split_squat": ("quads", "glutes", "hamstrings", "obliques", "calves"),
    "chest_supported_db_row": ("rhomboids", "lats", "rear_delts", "biceps", "traps", "forearms"),
    "db_bench_press": ("chest", "front_delts", "triceps", "side_delts"),
    "db_lateral_raise": ("side_delts", "front_delts", "traps"),
    "db_hammer_curl": ("forearms", "biceps"),
    "calf_raise": ("calves", "tibialis"),
    "db_goblet_squat": ("quads", "glutes", "tva_core", "abs_rectus"),
    "db_rear_delt_fly": ("rear_delts", "rhomboids", "traps"),
    "db_hip_thrust": ("glutes", "hamstrings", "lower_back"),
    "weighted_plank": ("tva_core", "abs_rectus", "obliques", "front_delts"),
    "squat": ("quads", "glutes", "lower_back", "tva_core", "abs_rectus"),
    "rdl": ("hamstrings", "glutes", "lower_back", "forearms", "traps"),
    "trap_deadlift": ("hamstrings", "glutes", "lower_back", "quads", "traps", "forearms", "lats"),
    "lat_pulldown": ("lats", "biceps", "rhomboids", "rear_delts", "forearms"),
    "cable_row": ("rhomboids", "lats", "rear_delts", "biceps", "traps", "forearms"),
    "overhead_press": ("front_delts", "side_delts", "triceps", "traps", "tva_core"),
    "tva_vacuum": ("tva_core", "obliques", "abs_rectus"),
    "zone2_incline": ("calves", "glutes", "tibialis", "hamstrings", "quads"),
    "soccer_football": ("quads", "hamstrings", "calves", "glutes", "tibialis", "obliques", "tva_core"),
    "padel_tennis": ("forearms", "side_delts", "calves", "quads", "obliques", "rear_delts", "glutes"),
    "swimming": ("lats", "front_delts", "triceps", "abs_rectus", "chest", "rear_delts", "quads", "calves"),
}


def sum_micronutrients(food_rows: list[dict]) -> dict[str, float]:
    """Aggregate micronutrients across food logs (from micronutrients dict or items)."""
    totals = {k: 0.0 for k in MICRONUTRIENT_KEYS}
    for row in food_rows:
        micro = row.get("micronutrients") or {}
        if micro:
            for k in MICRONUTRIENT_KEYS:
                totals[k] += float(micro.get(k, 0.0) or 0.0)
        else:
            for item in row.get("items") or []:
                for k in MICRONUTRIENT_KEYS:
                    totals[k] += float(item.get(k, 0.0) or 0.0)
    return {k: round(v, 2) for k, v in totals.items()}


def compute_muscle_activation_map(workouts_14d: list[dict], today_str: str) -> dict[str, str]:
    """Map every 19 muscle zone to worked_today | worked_week | unworked."""
    worked_today: set[str] = set()
    worked_week: set[str] = set()

    for w in workouts_14d:
        if not w.get("completed", 1):
            continue
        zones: list[str] = []
        if w.get("target_muscles"):
            zones.extend(w["target_muscles"])
        elif w.get("exercise_id") and w["exercise_id"] in EXERCISE_MUSCLES:
            zones.extend(EXERCISE_MUSCLES[w["exercise_id"]])
        elif w.get("modality") in MODALITY_DEFAULT_MUSCLES:
            zones.extend(MODALITY_DEFAULT_MUSCLES[w["modality"]])

        for ex in w.get("exercises") or []:
            if isinstance(ex, dict) and ex.get("id") in EXERCISE_MUSCLES:
                zones.extend(EXERCISE_MUSCLES[ex["id"]])

        if w.get("date") == today_str:
            worked_today.update(zones)
        else:
            worked_week.update(zones)

    status: dict[str, str] = {}
    for zone in ALL_MUSCLE_ZONES:
        if zone in worked_today:
            status[zone] = "worked_today"
        elif zone in worked_week:
            status[zone] = "worked_week"
        else:
            status[zone] = "unworked"
    return status
