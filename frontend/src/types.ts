export type Language = 'en' | 'hi' | 'mr';
export type Crop = 'tomato' | 'onion' | 'potato';
export type QuantityUnit = 'quintal' | 'kg' | 'tonne';

export interface CropInfo {
  en: string;
  hi: string;
  mr: string;
  color: string;
}

export interface VillageInfo {
  id: string;
  name: string;
  name_hi: string;
  name_mr: string;
  district?: string;
}

export interface MetaResponse {
  crops: Record<Crop, CropInfo>;
  languages: { code: Language; speech_code: string }[];
  villages: VillageInfo[];
  mandis: { id: string; name: string; name_hi: string; name_mr: string; district: string }[];
  mandi_count?: number;
  coverage?: string;
  defaults: { transport_rate: number; quantity_unit: QuantityUnit };
  price_date: string;
  price_date_label: string;
  data_source: string;
  live: boolean;
  fetched_at?: string | null;
}

export interface ParseResponse {
  crop: Crop | null;
  quantity_quintals: number | null;
  quantity_original: number | null;
  unit: QuantityUnit | null;
  village: string | null;
  village_raw: string | null;
  village_resolved: boolean;
  matched_village: { id: string; name: string; district: string } | null;
  missing: string[];
}

export interface Ranking {
  rank: number;
  mandi_id: string;
  mandi_name: string;
  mandi_name_hi: string;
  mandi_name_mr: string;
  district: string;
  district_hi: string;
  district_mr: string;
  distance_km: number;
  travel_hours: number;
  price_modal_per_q: number;
  price_min_per_q: number;
  price_max_per_q: number;
  price_date: string;
  spoilage_pct: number;
  board_value_per_q: number;
  sale_value_per_q: number;
  spoilage_loss_per_q: number;
  transport_per_q: number;
  commission_per_q: number;
  flat_charge_per_q: number;
  charges_per_q: number;
  net_per_q: number;
  net_total: number;
  sale_value_total: number;
  spoilage_loss_total: number;
  transport_total: number;
  charges_total: number;
  quantity_quintals: number;
  commission_rate: number;
}

export interface Insight {
  is_listed_price_trap: boolean;
  highest_listed_mandi: string;
  highest_listed_price_per_q: number;
  best_mandi: string;
  delta_per_q: number;
  delta_total: number;
  text: string;
}

export interface AdviceResponse {
  request: {
    crop: Crop;
    crop_label: string;
    quantity_quintals: number;
    quantity_label: string;
    village: VillageInfo & { district: string };
    transport_rate: number;
    language: Language;
    language_code: string;
  };
  price_date: string;
  price_date_label: string;
  data_source: string;
  live: boolean;
  assumptions: {
    transport_rate_per_q_km: number;
    road_factor: number;
    average_speed_kmh: number;
    formula: string;
    search_radius_km?: number | null;
    note: string;
  };
  best: Ranking;
  rankings: Ranking[];
  others: Ranking[];
  insight: Insight;
  speech_text: string;
  generated_at: string;
}

export interface ApiError {
  detail:
    | string
    | {
        detail: string;
        suggestions?: string[];
      };
  suggestions?: string[];
}
