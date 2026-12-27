export interface PerfumeVisual {
  liquid: string;
  accent: string;
  metal: string;
  shape: 'rectangular' | 'cylindrical' | 'rounded';
}

export interface Perfume {
  id: string;
  name: string;
  house_id: string;
  house: string;
  origin?: string;
  is_brazilian?: boolean;
  gender_pt?: string | null;
  year: number | null;
  perfumers: string[];
  concentration: string | null;
  concentration_short: string;
  concentration_label: string;
  family: string;
  family_pt: string;
  secondary_family: string | null;
  secondary_family_pt: string | null;
  character: string[];
  character_pt: string[];
  seasons: string[];
  seasons_pt: string[];
  times_of_day: string[];
  times_of_day_pt: string[];
  has_pyramid: boolean;
  top_notes: string[];
  heart_notes: string[];
  base_notes: string[];
  notes: string[];
  top_notes_pt?: string[];
  heart_notes_pt?: string[];
  base_notes_pt?: string[];
  notes_pt?: string[];
  description: string;
  popularity_rank: number | null;
  url: string;
  image_url?: string | null;
  model_url?: string | null;
  model_style?: string | null;
  model_fidelity?: number | null;
  price_avg_brl?: number;
  price_min_brl?: number;
  price_max_brl?: number;
  price_tier?: string;
  visual: PerfumeVisual;
}

export interface CompareResponse {
  a: Perfume;
  b: Perfume;
  similarity: number;
  shared_notes: string[];
  only_a_notes: string[];
  only_b_notes: string[];
  shared_characters: string[];
  price_diff_brl: number;
  cheaper_name: string | null;
}

export interface SimilarMatch {
  perfume: Perfume;
  similarity: number;
  shared_notes: string[];
  shared_characters: string[];
  reason: string;
  closest_in_shelf?: {
    id: string;
    name: string;
  };
}

export interface FiltersResponse {
  families: string[];
  characters: string[];
  houses: string[];
  seasons: string[];
  times_of_day?: string[];
}
