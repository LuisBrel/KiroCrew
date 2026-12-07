import type { CatalogFood } from './types'

export type FoodCategory =
  | 'grains_tubers'
  | 'proteins'
  | 'legumes_dips'
  | 'vegetables'
  | 'fats_seeds'
  | 'supplements'

export interface NutrientProfile {
  kcal: number
  protein_g: number
  carbs_g: number
  fat_g: number
  sfa_g: number
  fiber_g: number
  soluble_fiber_g: number
  epa_dha_mg: number
  magnesium_mg: number
  potassium_mg: number
  iron_mg: number
  zinc_mg: number
  folate_mcg: number
  vitamin_b12_mcg: number
  choline_mg: number
  vitamin_c_mg: number
  vitamin_d_mcg: number
  calcium_mg: number
  selenium_mcg: number
}

export type FoodIconKey = 'potato' | 'rice_bowl' | 'oats' | 'quinoa' | 'chicken' | 'fish' | 'egg'
  | 'yogurt' | 'cheese' | 'hummus' | 'chickpeas' | 'lentils' | 'tomato' | 'broccoli' | 'spinach'
  | 'pepper' | 'olive_oil' | 'seeds' | 'nuts' | 'avocado' | 'whey' | 'omega_oil' | 'creatine'
  | 'electrolyte' | 'label_scan'

export interface FoodDbEntry extends NutrientProfile {
  iconKey?: FoodIconKey
  pickerName?: string
  badge?: string
  portions?: ReadonlyArray<{ label: string; value: number }>
  id: string
  name: string
  category: FoodCategory
  default_grams: number
  supports_cooked_dry: boolean
  dry_multiplier: number
  pair_id?: string
}

export interface ScaledFoodItem extends NutrientProfile {
  food_id: string
  name: string
  grams: number
  cooked_state: 'cooked' | 'dry' | 'na'
}

export const FOOD_DATABASE: FoodDbEntry[] = [
  {
    id: 'potato_oven_190c',
    iconKey: 'potato',
    pickerName: 'Oven-Baked Baby Potatoes',
    badge: 'Skin-on · 190°C',
    name: 'Oven-Baked Baby Potatoes (190°C, Skin-On)',
    category: 'grains_tubers',
    default_grams: 250,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 112, protein_g: 2.6, carbs_g: 25, fat_g: 0.1, sfa_g: 0.03, fiber_g: 2.5, soluble_fiber_g: 0.9, epa_dha_mg: 0,
    magnesium_mg: 28, potassium_mg: 535, iron_mg: 0.9, zinc_mg: 0.36, folate_mcg: 18, vitamin_b12_mcg: 0, choline_mg: 14, vitamin_c_mg: 14, vitamin_d_mcg: 0, calcium_mg: 13, selenium_mcg: 0.5,
  },
  {
    id: 'quinoa_cooked',
    iconKey: 'quinoa',
    name: 'Quinoa, Cooked',
    category: 'grains_tubers',
    default_grams: 200,
    supports_cooked_dry: true,
    dry_multiplier: 3.06,
    pair_id: 'quinoa_dry',
    kcal: 120, protein_g: 4.4, carbs_g: 21.3, fat_g: 1.9, sfa_g: 0.23, fiber_g: 2.8, soluble_fiber_g: 0.8, epa_dha_mg: 0,
    magnesium_mg: 64, potassium_mg: 172, iron_mg: 1.49, zinc_mg: 1.09, folate_mcg: 42, vitamin_b12_mcg: 0, choline_mg: 2.3, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 17, selenium_mcg: 2.8,
  },
  {
    id: 'quinoa_dry',
    iconKey: 'quinoa',
    name: 'Quinoa, Uncooked (Dry)',
    category: 'grains_tubers',
    default_grams: 65,
    supports_cooked_dry: true,
    dry_multiplier: 3.06,
    pair_id: 'quinoa_cooked',
    kcal: 368, protein_g: 14.1, carbs_g: 64.2, fat_g: 6.1, sfa_g: 0.71, fiber_g: 7.0, soluble_fiber_g: 1.5, epa_dha_mg: 0,
    magnesium_mg: 197, potassium_mg: 563, iron_mg: 4.57, zinc_mg: 3.1, folate_mcg: 184, vitamin_b12_mcg: 0, choline_mg: 70.2, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 47, selenium_mcg: 8.5,
  },
  {
    id: 'steel_cut_oats_cooked',
    iconKey: 'oats',
    name: 'Steel-Cut Oats, Cooked (Water)',
    category: 'grains_tubers',
    default_grams: 240,
    supports_cooked_dry: true,
    dry_multiplier: 5.34,
    pair_id: 'steel_cut_oats_dry',
    kcal: 71, protein_g: 2.5, carbs_g: 12.0, fat_g: 1.5, sfa_g: 0.27, fiber_g: 1.7, soluble_fiber_g: 0.85, epa_dha_mg: 0,
    magnesium_mg: 27, potassium_mg: 70, iron_mg: 0.9, zinc_mg: 0.6, folate_mcg: 6, vitamin_b12_mcg: 0, choline_mg: 7.4, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 9, selenium_mcg: 5.4,
  },
  {
    id: 'steel_cut_oats_dry',
    iconKey: 'oats',
    name: 'Steel-Cut Oats, Dry',
    category: 'grains_tubers',
    default_grams: 80,
    supports_cooked_dry: true,
    dry_multiplier: 5.34,
    pair_id: 'steel_cut_oats_cooked',
    kcal: 379, protein_g: 13.2, carbs_g: 67.7, fat_g: 6.5, sfa_g: 1.11, fiber_g: 10.1, soluble_fiber_g: 5.0, epa_dha_mg: 0,
    magnesium_mg: 138, potassium_mg: 362, iron_mg: 4.25, zinc_mg: 3.64, folate_mcg: 32, vitamin_b12_mcg: 0, choline_mg: 32, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 52, selenium_mcg: 28.9,
  },
  {
    id: 'brown_rice_cooked',
    iconKey: 'rice_bowl',
    name: 'Brown Rice, Cooked',
    category: 'grains_tubers',
    default_grams: 195,
    supports_cooked_dry: true,
    dry_multiplier: 3.28,
    pair_id: 'brown_rice_dry',
    kcal: 112, protein_g: 2.3, carbs_g: 23.5, fat_g: 0.8, sfa_g: 0.18, fiber_g: 1.8, soluble_fiber_g: 0.4, epa_dha_mg: 0,
    magnesium_mg: 43, potassium_mg: 79, iron_mg: 0.56, zinc_mg: 0.62, folate_mcg: 4, vitamin_b12_mcg: 0, choline_mg: 9.2, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 10, selenium_mcg: 9.8,
  },
  {
    id: 'brown_rice_dry',
    iconKey: 'rice_bowl',
    name: 'Brown Rice, Dry',
    category: 'grains_tubers',
    default_grams: 65,
    supports_cooked_dry: true,
    dry_multiplier: 3.28,
    pair_id: 'brown_rice_cooked',
    kcal: 367, protein_g: 7.5, carbs_g: 76.2, fat_g: 3.2, sfa_g: 0.64, fiber_g: 3.6, soluble_fiber_g: 0.8, epa_dha_mg: 0,
    magnesium_mg: 116, potassium_mg: 250, iron_mg: 1.29, zinc_mg: 2.13, folate_mcg: 23, vitamin_b12_mcg: 0, choline_mg: 24, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 9, selenium_mcg: 23.4,
  },
  {
    id: 'salmon_wild_cooked',
    iconKey: 'fish',
    name: 'Wild Salmon, Baked',
    category: 'proteins',
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 182, protein_g: 25.4, carbs_g: 0, fat_g: 8.1, sfa_g: 1.26, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 1840,
    magnesium_mg: 37, potassium_mg: 628, iron_mg: 1.03, zinc_mg: 0.82, folate_mcg: 29, vitamin_b12_mcg: 3.05, choline_mg: 90.6, vitamin_c_mg: 0, vitamin_d_mcg: 13.1, calcium_mg: 15, selenium_mcg: 46.8,
  },
  {
    id: 'chicken_breast_grilled',
    iconKey: 'chicken',
    name: 'Chicken Breast, Skinless, Grilled',
    category: 'proteins',
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 165, protein_g: 31.0, carbs_g: 0, fat_g: 3.6, sfa_g: 1.0, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 15,
    magnesium_mg: 29, potassium_mg: 256, iron_mg: 1.04, zinc_mg: 1.0, folate_mcg: 4, vitamin_b12_mcg: 0.34, choline_mg: 85.3, vitamin_c_mg: 0, vitamin_d_mcg: 0.1, calcium_mg: 15, selenium_mcg: 27.6,
  },
  {
    id: 'atlantic_cod_cooked',
    iconKey: 'fish',
    name: 'Atlantic Cod, Baked',
    category: 'proteins',
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 105, protein_g: 22.8, carbs_g: 0, fat_g: 0.9, sfa_g: 0.17, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 200,
    magnesium_mg: 42, potassium_mg: 244, iron_mg: 0.49, zinc_mg: 0.58, folate_mcg: 8, vitamin_b12_mcg: 1.05, choline_mg: 83.6, vitamin_c_mg: 1.0, vitamin_d_mcg: 1.1, calcium_mg: 14, selenium_mcg: 37.6,
  },
  {
    id: 'eggs_whole_cooked',
    iconKey: 'egg',
    pickerName: 'Whole Eggs',
    badge: 'Boiled / poached',
    portions: [{ label: '1 egg', value: 60 }, { label: '2 eggs', value: 120 }],
    name: 'Whole Eggs, Boiled/Poached',
    category: 'proteins',
    default_grams: 120,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 143, protein_g: 12.6, carbs_g: 0.7, fat_g: 9.5, sfa_g: 3.1, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 37,
    magnesium_mg: 12, potassium_mg: 138, iron_mg: 1.75, zinc_mg: 1.29, folate_mcg: 47, vitamin_b12_mcg: 0.89, choline_mg: 294, vitamin_c_mg: 0, vitamin_d_mcg: 2.2, calcium_mg: 56, selenium_mcg: 30.8,
  },
  {
    id: 'egg_whites_cooked',
    iconKey: 'egg',
    name: 'Egg Whites, Cooked',
    category: 'proteins',
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 52, protein_g: 10.9, carbs_g: 0.7, fat_g: 0.17, sfa_g: 0, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 0,
    magnesium_mg: 11, potassium_mg: 163, iron_mg: 0.08, zinc_mg: 0.03, folate_mcg: 4, vitamin_b12_mcg: 0.09, choline_mg: 1.1, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 7, selenium_mcg: 20.0,
  },
  {
    id: 'greek_yogurt_0pct',
    iconKey: 'yogurt',
    name: '0% Fat Greek Yogurt',
    category: 'proteins',
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 59, protein_g: 10.2, carbs_g: 3.6, fat_g: 0.39, sfa_g: 0.12, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 0,
    magnesium_mg: 11, potassium_mg: 141, iron_mg: 0.07, zinc_mg: 0.52, folate_mcg: 7, vitamin_b12_mcg: 0.75, choline_mg: 15.1, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 110, selenium_mcg: 9.7,
  },
  {
    id: 'cottage_cheese_lowfat',
    iconKey: 'cheese',
    name: 'Low-Fat Cottage Cheese (1%)',
    category: 'proteins',
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 72, protein_g: 12.4, carbs_g: 2.7, fat_g: 1.0, sfa_g: 0.65, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 0,
    magnesium_mg: 5, potassium_mg: 86, iron_mg: 0.14, zinc_mg: 0.38, folate_mcg: 12, vitamin_b12_mcg: 0.63, choline_mg: 18.4, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 61, selenium_mcg: 9.0,
  },
  {
    id: 'lidl_hummus_clasico',
    iconKey: 'hummus',
    pickerName: 'Chef Select Hummus Clásico',
    badge: 'Lidl',
    portions: [{ label: '2 tbsp', value: 30 }],
    name: 'Lidl Chef Select Hummus Clásico con Ajo',
    category: 'legumes_dips',
    default_grams: 80,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 273, protein_g: 5.2, carbs_g: 11.8, fat_g: 22.5, sfa_g: 1.9, fiber_g: 3.9, soluble_fiber_g: 1.9, epa_dha_mg: 0,
    magnesium_mg: 62, potassium_mg: 230, iron_mg: 2, zinc_mg: 1.6, folate_mcg: 72, vitamin_b12_mcg: 0, choline_mg: 38, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 45, selenium_mcg: 3.5,
  },
  {
    id: 'milbona_skyr_natural',
    iconKey: 'yogurt',
    pickerName: 'Milbona Skyr Natural',
    badge: 'Lidl · 150g pot',
    portions: [{ label: '1 pot', value: 150 }],
    name: 'Milbona Skyr Natural (Lidl, 150g pot = 16.5g P)',
    category: 'proteins',
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 62, protein_g: 11.0, carbs_g: 4.0, fat_g: 0.2, sfa_g: 0.1, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 0,
    magnesium_mg: 11, potassium_mg: 150, iron_mg: 0.1, zinc_mg: 0.5, folate_mcg: 8, vitamin_b12_mcg: 0.7, choline_mg: 16, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 110, selenium_mcg: 3,
  },
  {
    id: 'wellmix_clear_whey_peach',
    iconKey: 'whey',
    pickerName: 'WellMix Clear Whey Ice Tea Peach',
    badge: '30g scoop',
    portions: [{ label: '1 scoop', value: 30 }],
    name: 'WellMix Clear Whey Ice Tea Peach (30g = 24g P)',
    category: 'supplements',
    default_grams: 30,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 347, protein_g: 81.0, carbs_g: 3.4, fat_g: 0.1, sfa_g: 0.1, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 0,
    magnesium_mg: 45, potassium_mg: 320, iron_mg: 0.5, zinc_mg: 0.9, folate_mcg: 8, vitamin_b12_mcg: 1.2, choline_mg: 55, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 380, selenium_mcg: 24.0,
  },
  {
    id: 'altapharma_omega3_algenoel',
    iconKey: 'omega_oil',
    pickerName: 'Altapharma Omega-3 Algenöl 500',
    portions: [{ label: '1 cap', value: 0.67 }, { label: '2 caps', value: 1.34 }],
    name: 'Altapharma Omega-3 Algenöl 500 (1 cap = 0.67g / 255mg EPA+DHA)',
    category: 'supplements',
    default_grams: 0.67,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 774, protein_g: 0, carbs_g: 23.0, fat_g: 72.0, sfa_g: 17.0, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 38060,
    magnesium_mg: 0, potassium_mg: 0, iron_mg: 0, zinc_mg: 0, folate_mcg: 0, vitamin_b12_mcg: 0, choline_mg: 0, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 0, selenium_mcg: 0,
  },
  {
    id: 'black_beans_cooked',
    iconKey: 'chickpeas',
    name: 'Black Beans, Cooked',
    category: 'legumes_dips',
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 132, protein_g: 8.9, carbs_g: 23.7, fat_g: 0.54, sfa_g: 0.14, fiber_g: 8.7, soluble_fiber_g: 2.4, epa_dha_mg: 0,
    magnesium_mg: 70, potassium_mg: 355, iron_mg: 2.1, zinc_mg: 1.12, folate_mcg: 149, vitamin_b12_mcg: 0, choline_mg: 32.6, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 27, selenium_mcg: 1.2,
  },
  {
    id: 'lentils_cooked',
    iconKey: 'lentils',
    name: 'Lentils, Cooked',
    category: 'legumes_dips',
    default_grams: 180,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 116, protein_g: 9.0, carbs_g: 20.1, fat_g: 0.4, sfa_g: 0.05, fiber_g: 7.9, soluble_fiber_g: 1.6, epa_dha_mg: 0,
    magnesium_mg: 36, potassium_mg: 369, iron_mg: 3.33, zinc_mg: 1.27, folate_mcg: 181, vitamin_b12_mcg: 0, choline_mg: 32.7, vitamin_c_mg: 1.5, vitamin_d_mcg: 0, calcium_mg: 19, selenium_mcg: 2.8,
  },
  {
    id: 'chickpeas_cooked',
    iconKey: 'chickpeas',
    name: 'Chickpeas (Garbanzos), Cooked',
    category: 'legumes_dips',
    default_grams: 160,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 164, protein_g: 8.9, carbs_g: 27.4, fat_g: 2.6, sfa_g: 0.27, fiber_g: 7.6, soluble_fiber_g: 2.3, epa_dha_mg: 0,
    magnesium_mg: 48, potassium_mg: 291, iron_mg: 2.89, zinc_mg: 1.53, folate_mcg: 172, vitamin_b12_mcg: 0, choline_mg: 42.8, vitamin_c_mg: 1.3, vitamin_d_mcg: 0, calcium_mg: 49, selenium_mcg: 3.7,
  },
  {
    id: 'baby_tomatoes',
    iconKey: 'tomato',
    name: 'Baby / Cherry Tomatoes, Raw',
    category: 'vegetables',
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 18, protein_g: 0.9, carbs_g: 3.9, fat_g: 0.2, sfa_g: 0.03, fiber_g: 1.2, soluble_fiber_g: 0.4, epa_dha_mg: 0,
    magnesium_mg: 11, potassium_mg: 237, iron_mg: 0.27, zinc_mg: 0.17, folate_mcg: 15, vitamin_b12_mcg: 0, choline_mg: 6.7, vitamin_c_mg: 14, vitamin_d_mcg: 0, calcium_mg: 10, selenium_mcg: 0.1,
  },
  {
    id: 'broccoli_steamed',
    iconKey: 'broccoli',
    name: 'Broccoli, Steamed',
    category: 'vegetables',
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 35, protein_g: 2.4, carbs_g: 7.2, fat_g: 0.4, sfa_g: 0.08, fiber_g: 3.3, soluble_fiber_g: 1.3, epa_dha_mg: 0,
    magnesium_mg: 21, potassium_mg: 293, iron_mg: 0.67, zinc_mg: 0.45, folate_mcg: 108, vitamin_b12_mcg: 0, choline_mg: 40.1, vitamin_c_mg: 64.9, vitamin_d_mcg: 0, calcium_mg: 40, selenium_mcg: 1.6,
  },
  {
    id: 'brussels_sprouts_roasted',
    iconKey: 'broccoli',
    name: 'Brussels Sprouts, Roasted',
    category: 'vegetables',
    default_grams: 180,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 45, protein_g: 3.4, carbs_g: 9.0, fat_g: 0.5, sfa_g: 0.1, fiber_g: 3.8, soluble_fiber_g: 1.9, epa_dha_mg: 0,
    magnesium_mg: 23, potassium_mg: 389, iron_mg: 1.4, zinc_mg: 0.42, folate_mcg: 61, vitamin_b12_mcg: 0, choline_mg: 40.6, vitamin_c_mg: 62.0, vitamin_d_mcg: 0, calcium_mg: 42, selenium_mcg: 1.6,
  },
  {
    id: 'spinach_cooked',
    iconKey: 'spinach',
    name: 'Spinach, Steamed',
    category: 'vegetables',
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 23, protein_g: 3.0, carbs_g: 3.8, fat_g: 0.3, sfa_g: 0.04, fiber_g: 2.4, soluble_fiber_g: 0.6, epa_dha_mg: 0,
    magnesium_mg: 87, potassium_mg: 466, iron_mg: 3.57, zinc_mg: 0.76, folate_mcg: 146, vitamin_b12_mcg: 0, choline_mg: 22, vitamin_c_mg: 9.8, vitamin_d_mcg: 0, calcium_mg: 136, selenium_mcg: 1.5,
  },
  {
    id: 'avocado_raw',
    iconKey: 'avocado',
    name: 'Avocado (Hass), Raw',
    category: 'vegetables',
    default_grams: 80,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 160, protein_g: 2.0, carbs_g: 8.5, fat_g: 14.7, sfa_g: 2.13, fiber_g: 6.7, soluble_fiber_g: 2.0, epa_dha_mg: 0,
    magnesium_mg: 29, potassium_mg: 485, iron_mg: 0.55, zinc_mg: 0.64, folate_mcg: 81, vitamin_b12_mcg: 0, choline_mg: 14.2, vitamin_c_mg: 10.0, vitamin_d_mcg: 0, calcium_mg: 12, selenium_mcg: 0.4,
  },
  {
    id: 'evoo',
    iconKey: 'olive_oil',
    pickerName: 'Extra-Virgin Olive Oil',
    badge: 'Spain',
    portions: [{ label: '1 tbsp', value: 14 }],
    name: 'Extra-Virgin Olive Oil (Spain)',
    category: 'fats_seeds',
    default_grams: 10,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 884, protein_g: 0, carbs_g: 0, fat_g: 100, sfa_g: 13.8, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 0,
    magnesium_mg: 0, potassium_mg: 1, iron_mg: 0.56, zinc_mg: 0, folate_mcg: 0, vitamin_b12_mcg: 0, choline_mg: 0.3, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 1, selenium_mcg: 0,
  },
  {
    id: 'walnuts_raw',
    iconKey: 'nuts',
    name: 'Walnuts, Raw',
    category: 'fats_seeds',
    default_grams: 30,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 654, protein_g: 15.2, carbs_g: 13.7, fat_g: 65.2, sfa_g: 6.13, fiber_g: 6.7, soluble_fiber_g: 1.1, epa_dha_mg: 0,
    magnesium_mg: 158, potassium_mg: 441, iron_mg: 2.91, zinc_mg: 3.09, folate_mcg: 98, vitamin_b12_mcg: 0, choline_mg: 39.2, vitamin_c_mg: 1.3, vitamin_d_mcg: 0, calcium_mg: 98, selenium_mcg: 4.9,
  },
  {
    id: 'psyllium_husk',
    iconKey: 'seeds',
    name: 'Psyllium Husk Powder',
    category: 'supplements',
    default_grams: 10,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 180, protein_g: 2.0, carbs_g: 88.0, fat_g: 0, sfa_g: 0, fiber_g: 80.0, soluble_fiber_g: 70.0, epa_dha_mg: 0,
    magnesium_mg: 12, potassium_mg: 780, iron_mg: 18.0, zinc_mg: 0.5, folate_mcg: 0, vitamin_b12_mcg: 0, choline_mg: 0, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 160, selenium_mcg: 0,
  },
  {
    id: 'whey_protein_isolate',
    iconKey: 'whey',
    portions: [{ label: '1 scoop', value: 30 }],
    name: 'Whey Protein Isolate',
    category: 'supplements',
    default_grams: 40,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 372, protein_g: 88.0, carbs_g: 2.5, fat_g: 1.0, sfa_g: 0.5, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 0,
    magnesium_mg: 60, potassium_mg: 450, iron_mg: 0.8, zinc_mg: 1.2, folate_mcg: 10, vitamin_b12_mcg: 1.5, choline_mg: 70, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 400, selenium_mcg: 25.0,
  },
  {
    id: 'fish_oil_epa_dha',
    iconKey: 'omega_oil',
    name: 'Concentrated EPA/DHA Fish Oil (60% rTG)',
    category: 'supplements',
    default_grams: 3.4,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 900, protein_g: 0, carbs_g: 0, fat_g: 100, sfa_g: 6.0, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 60000,
    magnesium_mg: 0, potassium_mg: 0, iron_mg: 0, zinc_mg: 0, folate_mcg: 0, vitamin_b12_mcg: 0, choline_mg: 0, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 0, selenium_mcg: 0,
  },
  {
    id: 'mackerel_fillet_cooked',
    iconKey: 'fish',
    name: 'Mackerel / Caballa Fillet (Grilled / Canned)',
    category: 'proteins',
    default_grams: 120,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 205, protein_g: 19.3, carbs_g: 0, fat_g: 13.9, sfa_g: 3.3, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 2200,
    magnesium_mg: 76, potassium_mg: 314, iron_mg: 1.6, zinc_mg: 0.6, folate_mcg: 1, vitamin_b12_mcg: 8.7, choline_mg: 75, vitamin_c_mg: 0.4, vitamin_d_mcg: 16.1, calcium_mg: 12, selenium_mcg: 44.1,
  },
  {
    id: 'tuna_canned_natural',
    iconKey: 'fish',
    name: 'Canned Tuna / Atún al Natural',
    category: 'proteins',
    default_grams: 112,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 116, protein_g: 25.5, carbs_g: 0, fat_g: 0.8, sfa_g: 0.2, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 240,
    magnesium_mg: 30, potassium_mg: 237, iron_mg: 1.5, zinc_mg: 0.8, folate_mcg: 4, vitamin_b12_mcg: 2.9, choline_mg: 29, vitamin_c_mg: 0, vitamin_d_mcg: 1.7, calcium_mg: 11, selenium_mcg: 80.4,
  },
  {
    id: 'pumpkin_seeds',
    iconKey: 'seeds',
    name: 'Pumpkin Seeds / Pipas de Calabaza',
    category: 'fats_seeds',
    default_grams: 30,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 559, protein_g: 30.2, carbs_g: 10.7, fat_g: 49.0, sfa_g: 8.7, fiber_g: 6.0, soluble_fiber_g: 1.2, epa_dha_mg: 0,
    magnesium_mg: 592, potassium_mg: 809, iron_mg: 8.8, zinc_mg: 7.8, folate_mcg: 58, vitamin_b12_mcg: 0, choline_mg: 63, vitamin_c_mg: 1.9, vitamin_d_mcg: 0, calcium_mg: 46, selenium_mcg: 9.4,
  },
  {
    id: 'sunflower_seeds',
    iconKey: 'seeds',
    name: 'Sunflower Seeds / Pipas de Girasol',
    category: 'fats_seeds',
    default_grams: 30,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 584, protein_g: 20.8, carbs_g: 20.0, fat_g: 51.5, sfa_g: 4.5, fiber_g: 8.6, soluble_fiber_g: 2.0, epa_dha_mg: 0,
    magnesium_mg: 325, potassium_mg: 645, iron_mg: 5.2, zinc_mg: 5.0, folate_mcg: 227, vitamin_b12_mcg: 0, choline_mg: 55, vitamin_c_mg: 1.4, vitamin_d_mcg: 0, calcium_mg: 78, selenium_mcg: 53.0,
  },
  {
    id: 'red_bell_pepper',
    iconKey: 'pepper',
    name: 'Red Bell Pepper / Pimiento Rojo (Raw)',
    category: 'vegetables',
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 31, protein_g: 1.0, carbs_g: 6.0, fat_g: 0.3, sfa_g: 0.05, fiber_g: 2.1, soluble_fiber_g: 0.8, epa_dha_mg: 0,
    magnesium_mg: 12, potassium_mg: 211, iron_mg: 0.4, zinc_mg: 0.3, folate_mcg: 46, vitamin_b12_mcg: 0, choline_mg: 5.6, vitamin_c_mg: 127.7, vitamin_d_mcg: 0, calcium_mg: 7, selenium_mcg: 0.1,
  },
  {
    id: 'brazil_nuts',
    iconKey: 'nuts',
    pickerName: 'Brazil Nuts',
    portions: [{ label: '2 nuts', value: 10 }],
    name: 'Brazil Nuts / Nueces de Brasil (2 Nuts = 10g)',
    category: 'fats_seeds',
    default_grams: 10,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 659, protein_g: 14.3, carbs_g: 11.7, fat_g: 67.1, sfa_g: 16.1, fiber_g: 7.5, soluble_fiber_g: 1.5, epa_dha_mg: 0,
    magnesium_mg: 376, potassium_mg: 659, iron_mg: 2.4, zinc_mg: 4.1, folate_mcg: 22, vitamin_b12_mcg: 0, choline_mg: 28.8, vitamin_c_mg: 0.7, vitamin_d_mcg: 0, calcium_mg: 160, selenium_mcg: 1917.0,
  },
  {
    id: 'kefir_natural',
    iconKey: 'yogurt',
    name: 'Natural Kefir / Bebida Kéfir (Mercadona / Lidl)',
    category: 'proteins',
    default_grams: 200,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 44, protein_g: 3.4, carbs_g: 4.5, fat_g: 1.2, sfa_g: 0.8, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 0,
    magnesium_mg: 12, potassium_mg: 150, iron_mg: 0.1, zinc_mg: 0.4, folate_mcg: 12, vitamin_b12_mcg: 0.4, choline_mg: 15, vitamin_c_mg: 0.5, vitamin_d_mcg: 0, calcium_mg: 120, selenium_mcg: 3.0,
  },
  {
    id: 'tofu_firm',
    iconKey: 'cheese',
    name: 'Firm Tofu (Calcium-Set / Mercadona)',
    category: 'proteins',
    default_grams: 150,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 144, protein_g: 15.8, carbs_g: 2.8, fat_g: 8.7, sfa_g: 1.3, fiber_g: 2.3, soluble_fiber_g: 0.7, epa_dha_mg: 0,
    magnesium_mg: 58, potassium_mg: 237, iron_mg: 2.7, zinc_mg: 1.6, folate_mcg: 29, vitamin_b12_mcg: 0, choline_mg: 34, vitamin_c_mg: 0.2, vitamin_d_mcg: 0, calcium_mg: 350, selenium_mcg: 17.4,
  },
  {
    id: 'dark_chocolate_85',
    iconKey: 'nuts',
    name: 'Dark Chocolate 85% Cocoa (Mercadona / Lindt)',
    category: 'fats_seeds',
    default_grams: 20,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 598, protein_g: 7.8, carbs_g: 22.0, fat_g: 48.0, sfa_g: 28.0, fiber_g: 11.0, soluble_fiber_g: 2.2, epa_dha_mg: 0,
    magnesium_mg: 228, potassium_mg: 715, iron_mg: 11.9, zinc_mg: 3.3, folate_mcg: 11, vitamin_b12_mcg: 0, choline_mg: 12, vitamin_c_mg: 0, vitamin_d_mcg: 0, calcium_mg: 73, selenium_mcg: 6.8,
  },
  {
    id: 'vitamin_d3_2000iu',
    iconKey: 'omega_oil',
    name: 'Vitamin D3 2,000 IU Softgel / Drop (1 Cap)',
    category: 'supplements',
    default_grams: 0.25,
    supports_cooked_dry: false,
    dry_multiplier: 1,
    kcal: 200, protein_g: 0, carbs_g: 0, fat_g: 20, sfa_g: 4.0, fiber_g: 0, soluble_fiber_g: 0, epa_dha_mg: 0,
    magnesium_mg: 0, potassium_mg: 0, iron_mg: 0, zinc_mg: 0, folate_mcg: 0, vitamin_b12_mcg: 0, choline_mg: 0, vitamin_c_mg: 0, vitamin_d_mcg: 20000, calcium_mg: 0, selenium_mcg: 0,
  },
]

export function scaleFoodEntry(entry: FoodDbEntry, grams: number): ScaledFoodItem {
  const f = Math.max(0, grams) / 100
  const round1 = (n: number) => Number((n * f).toFixed(1))
  const round2 = (n: number) => Number((n * f).toFixed(2))
  return {
    food_id: entry.id,
    name: entry.name,
    grams,
    cooked_state: entry.supports_cooked_dry
      ? entry.id.endsWith('_dry')
        ? 'dry'
        : 'cooked'
      : 'na',
    kcal: Math.round(entry.kcal * f),
    protein_g: round1(entry.protein_g),
    carbs_g: round1(entry.carbs_g),
    fat_g: round1(entry.fat_g),
    sfa_g: round2(entry.sfa_g),
    fiber_g: round1(entry.fiber_g),
    soluble_fiber_g: round1(entry.soluble_fiber_g),
    epa_dha_mg: Math.round(entry.epa_dha_mg * f),
    magnesium_mg: round1(entry.magnesium_mg),
    potassium_mg: Math.round(entry.potassium_mg * f),
    iron_mg: round2(entry.iron_mg),
    zinc_mg: round2(entry.zinc_mg),
    folate_mcg: Math.round(entry.folate_mcg * f),
    vitamin_b12_mcg: round2(entry.vitamin_b12_mcg),
    choline_mg: round1(entry.choline_mg),
    vitamin_c_mg: round1(entry.vitamin_c_mg),
    vitamin_d_mcg: round2(entry.vitamin_d_mcg),
    calcium_mg: Math.round(entry.calcium_mg * f),
    selenium_mcg: round1(entry.selenium_mcg),
  }
}


export const CATALOG_CATEGORIES = {
  carb: 'grains_tubers', protein: 'proteins', legume: 'legumes_dips',
  veg: 'vegetables', fat: 'fats_seeds', supplement: 'supplements',
} as const

export function buildFoodDatabase(customFoods: CatalogFood[] = []): FoodDbEntry[] {
  const foods = new Map(FOOD_DATABASE.map((food) => [food.id, food]))
  for (const food of customFoods) {
    const previous = foods.get(food.id)
    const stock = Boolean(previous && food.source === 'catalog' && !food.label_override)
    const provenance = [food.brand, food.default_store].filter((item, i, values) => item && values.indexOf(item) === i).join(' · ')
    const m = food.micronutrients_per_100g ?? {}
    foods.set(food.id, {
      id: food.id, name: food.name, category: CATALOG_CATEGORIES[food.category] ?? 'proteins',
      iconKey: previous?.iconKey ?? 'label_scan', badge: stock ? previous?.badge : provenance || 'Saved label',
      pickerName: stock ? previous?.pickerName : undefined,
      default_grams: stock && previous ? previous.default_grams : food.default_pack_grams,
      portions: stock ? previous?.portions : [{ label: '1 pack / serving', value: food.default_pack_grams }],
      supports_cooked_dry: previous?.supports_cooked_dry ?? false, dry_multiplier: previous?.dry_multiplier ?? 1,
      pair_id: previous?.pair_id,
      kcal: food.kcal_per_100g, protein_g: food.protein_per_100g, carbs_g: food.carbs_per_100g,
      fat_g: food.fat_per_100g, sfa_g: food.sfa_per_100g, fiber_g: food.fiber_per_100g,
      soluble_fiber_g: food.soluble_fiber_per_100g, epa_dha_mg: food.epa_dha_mg_per_100g,
      magnesium_mg: m.magnesium_mg ?? 0, potassium_mg: m.potassium_mg ?? 0, iron_mg: m.iron_mg ?? 0,
      zinc_mg: m.zinc_mg ?? 0, folate_mcg: m.folate_mcg ?? 0, vitamin_b12_mcg: m.vitamin_b12_mcg ?? 0,
      choline_mg: m.choline_mg ?? 0, vitamin_c_mg: m.vitamin_c_mg ?? 0, vitamin_d_mcg: m.vitamin_d_mcg ?? 0,
      calcium_mg: m.calcium_mg ?? 0, selenium_mcg: m.selenium_mcg ?? 0,
    })
  }
  return [...foods.values()]
}
