-- Kirocrew // SOMATIC SQLite Schema (v1)

CREATE TABLE IF NOT EXISTS user_profile (
    id TEXT PRIMARY KEY,
    age INTEGER NOT NULL,
    sex TEXT NOT NULL,
    height_cm REAL NOT NULL,
    baseline_weight_kg REAL NOT NULL,
    target_weight_min_kg REAL NOT NULL,
    target_weight_max_kg REAL NOT NULL,
    baseline_waist_cm REAL NOT NULL,
    clinical_waist_threshold_cm REAL NOT NULL,
    goal_waist_cm REAL NOT NULL,
    bmr_floor_kcal INTEGER NOT NULL,
    eating_window_start TEXT NOT NULL,
    eating_window_end TEXT NOT NULL,
    caffeine_cutoff TEXT NOT NULL,
    screen_off_time TEXT NOT NULL,
    sleep_target_start TEXT NOT NULL,
    sleep_target_end TEXT NOT NULL,
    diet_start_date TEXT NOT NULL,
    protocol_week INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS body_measurements (
    id TEXT PRIMARY KEY,
    date TEXT NOT NULL,
    weight_kg REAL NOT NULL,
    waist_cm REAL NOT NULL,
    whtr REAL NOT NULL,
    neck_cm REAL,
    chest_cm REAL,
    hip_cm REAL,
    navy_bf_pct REAL,
    peritoneal_tension_score INTEGER,
    belt_notch INTEGER,
    is_fasted INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS water_logs (
    id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    date TEXT NOT NULL,
    amount_ml INTEGER NOT NULL,
    beverage_type TEXT NOT NULL,
    source TEXT NOT NULL,
    photo_uri TEXT,
    vision_confidence REAL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS food_logs (
    id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    date TEXT NOT NULL,
    meal_slot TEXT NOT NULL,
    items_json TEXT NOT NULL,
    total_kcal REAL NOT NULL,
    total_protein_g REAL NOT NULL,
    total_carbs_g REAL NOT NULL,
    total_fat_g REAL NOT NULL,
    total_sfa_g REAL NOT NULL,
    total_fiber_g REAL NOT NULL,
    total_soluble_fiber_g REAL NOT NULL,
    total_epa_dha_mg REAL NOT NULL,
    total_sugar_g REAL NOT NULL DEFAULT 0,
    total_added_sugar_g REAL NOT NULL DEFAULT 0,
    total_sodium_mg REAL NOT NULL DEFAULT 0,
    nova_group INTEGER NOT NULL DEFAULT 1,
    additives_json TEXT NOT NULL DEFAULT '[]',
    meal_entry_id INTEGER,
    micronutrients_json TEXT NOT NULL DEFAULT '{}',
    source TEXT NOT NULL,
    photo_uri TEXT,
    confirmed_by_user INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meal_photos (
    food_id TEXT PRIMARY KEY REFERENCES food_logs(id) ON DELETE CASCADE,
    mime_type TEXT NOT NULL,
    image BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS workout_sessions (
    id TEXT PRIMARY KEY,
    date TEXT NOT NULL,
    modality TEXT NOT NULL,
    exercise_id TEXT,
    target_muscles_json TEXT,
    duration_min INTEGER NOT NULL,
    met_value REAL NOT NULL,
    met_minutes REAL NOT NULL,
    steps INTEGER,
    exercises_json TEXT,
    tva_sets_completed INTEGER,
    tva_hold_seconds INTEGER,
    rpe INTEGER,
    completed INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS strength_set_logs (
    id TEXT PRIMARY KEY,
    workout_id TEXT,
    date TEXT NOT NULL,
    workout_day TEXT NOT NULL,
    exercise_id TEXT NOT NULL,
    exercise_name TEXT NOT NULL,
    sets_completed INTEGER NOT NULL,
    reps INTEGER NOT NULL,
    weight_kg REAL NOT NULL,
    rpe REAL NOT NULL,
    set_details_json TEXT NOT NULL DEFAULT '[]',
    notes TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (workout_id) REFERENCES workout_sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS habit_logs (
    date TEXT PRIMARY KEY,
    day_mode TEXT NOT NULL,
    sleep_hours REAL NOT NULL DEFAULT 7.5,
    steps_count INTEGER NOT NULL DEFAULT 0,
    tva_vacuums_done INTEGER NOT NULL DEFAULT 0,
    etre_168_adhered INTEGER NOT NULL DEFAULT 0,
    caffeine_before_1400 INTEGER NOT NULL DEFAULT 1,
    kitchen_closed_1930 INTEGER NOT NULL DEFAULT 0,
    screens_off_2130 INTEGER NOT NULL DEFAULT 0,
    epa_dha_2000mg INTEGER NOT NULL DEFAULT 0,
    morning_stretch_done INTEGER NOT NULL DEFAULT 0,
    stretch_steps_json TEXT NOT NULL DEFAULT '[]',
    commute_to_work INTEGER NOT NULL DEFAULT 0,
    commute_to_home INTEGER NOT NULL DEFAULT 0,
    reading_20_pages INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pending_label_photos (
    id TEXT PRIMARY KEY,
    date TEXT NOT NULL,
    food_name TEXT NOT NULL,
    grams REAL,
    filename TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending_review',
    notes TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS mood_checkins (
    id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    date TEXT NOT NULL,
    period TEXT NOT NULL,
    mood TEXT NOT NULL,
    context_tags_json TEXT NOT NULL,
    note TEXT,
    guided_prompt TEXT,
    voice_filename TEXT,
    voice_duration_sec REAL,
    transcript TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS clinical_labs (
    id TEXT PRIMARY KEY,
    date TEXT NOT NULL,
    phase TEXT NOT NULL,
    alt_u_l REAL,
    fasting_triglycerides_mg_dl REAL,
    fasting_glucose_mg_dl REAL,
    fasting_insulin_uiu_ml REAL,
    homa_ir REAL,
    hba1c_pct REAL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sync_applied_mutations (
    mutation_id TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS food_catalog (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    brand TEXT,
    category TEXT NOT NULL,
    default_store TEXT NOT NULL DEFAULT 'Lidl',
    kcal_per_100g REAL NOT NULL,
    protein_per_100g REAL NOT NULL,
    carbs_per_100g REAL NOT NULL,
    fat_per_100g REAL NOT NULL,
    sfa_per_100g REAL NOT NULL DEFAULT 0,
    total_sugar_per_100g REAL NOT NULL DEFAULT 0,
    added_sugar_per_100g REAL NOT NULL DEFAULT 0,
    natural_sugar_note TEXT,
    sodium_mg_per_100g REAL NOT NULL DEFAULT 0,
    fiber_per_100g REAL NOT NULL DEFAULT 0,
    soluble_fiber_per_100g REAL NOT NULL DEFAULT 0,
    epa_dha_mg_per_100g REAL NOT NULL DEFAULT 0,
    micronutrients_per_100g_json TEXT NOT NULL DEFAULT '{}',
    ingredients_text TEXT NOT NULL DEFAULT '',
    additives_json TEXT NOT NULL DEFAULT '[]',
    nova_group INTEGER NOT NULL DEFAULT 1 CHECK (nova_group BETWEEN 1 AND 4),
    default_pack_grams REAL NOT NULL DEFAULT 500,
    approx_pack_price_eur REAL NOT NULL DEFAULT 2.50,
    source TEXT NOT NULL DEFAULT 'catalog',
    nova_verified INTEGER NOT NULL DEFAULT 1,
    label_override INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pantry_inventory (
    food_id TEXT PRIMARY KEY REFERENCES food_catalog(id) ON DELETE CASCADE,
    stock_grams REAL NOT NULL DEFAULT 0 CHECK (stock_grams >= 0),
    min_buffer_grams REAL NOT NULL DEFAULT 0,
    last_store TEXT,
    last_price_eur REAL,
    last_pack_grams REAL,
    last_restocked_at TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pantry_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    food_id TEXT NOT NULL REFERENCES food_catalog(id) ON DELETE CASCADE,
    delta_grams REAL NOT NULL,
    shortfall_grams REAL NOT NULL DEFAULT 0,
    reason TEXT NOT NULL CHECK (reason IN ('meal_log','meal_unlog','restock_api','manual_edit')),
    ref_id TEXT,
    idempotency_key TEXT UNIQUE,
    store TEXT,
    price_eur REAL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS meal_plan_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week_number INTEGER NOT NULL CHECK (week_number BETWEEN 1 AND 24),
    day_of_week INTEGER NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    meal_slot TEXT NOT NULL,
    title TEXT NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS meal_plan_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meal_entry_id INTEGER NOT NULL REFERENCES meal_plan_entries(id) ON DELETE CASCADE,
    food_id TEXT NOT NULL REFERENCES food_catalog(id) ON DELETE CASCADE,
    planned_grams REAL NOT NULL CHECK (planned_grams > 0)
);

CREATE INDEX IF NOT EXISTS idx_water_date ON water_logs(date);
CREATE INDEX IF NOT EXISTS idx_food_date ON food_logs(date);
CREATE INDEX IF NOT EXISTS idx_workout_date ON workout_sessions(date);
CREATE INDEX IF NOT EXISTS idx_mood_date ON mood_checkins(date);
CREATE INDEX IF NOT EXISTS idx_measurements_date ON body_measurements(date);
CREATE INDEX IF NOT EXISTS idx_meal_plan_week_day ON meal_plan_entries(week_number, day_of_week);
CREATE INDEX IF NOT EXISTS idx_pantry_ledger_food ON pantry_ledger(food_id, created_at);
CREATE INDEX IF NOT EXISTS idx_strength_exercise_date ON strength_set_logs(exercise_id, date DESC, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_strength_workout_id ON strength_set_logs(workout_id);
