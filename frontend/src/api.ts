import type { CompareResponse, FiltersResponse, Perfume, SimilarMatch } from './types';

const API_BASE = '/api';

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    throw new Error(`API error ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

export async function getFilters(): Promise<FiltersResponse> {
  return fetchJson<FiltersResponse>(`${API_BASE}/filters`);
}

export async function searchPerfumes(params: {
  q?: string;
  family?: string;
  season?: string;
  time_of_day?: string;
  only_brazilian?: boolean;
  limit?: number;
  offset?: number;
}): Promise<{ total: number; items: Perfume[] }> {
  const qs = new URLSearchParams();
  if (params.q) qs.set('q', params.q);
  if (params.family) qs.set('family', params.family);
  if (params.season) qs.set('season', params.season);
  if (params.time_of_day) qs.set('time_of_day', params.time_of_day);
  if (params.only_brazilian) qs.set('only_brazilian', 'true');
  qs.set('limit', String(params.limit ?? 24));
  qs.set('offset', String(params.offset ?? 0));
  return fetchJson<{ total: number; items: Perfume[] }>(`${API_BASE}/perfumes?${qs.toString()}`);
}

export async function comparePerfumes(a: string, b: string): Promise<CompareResponse> {
  return fetchJson<CompareResponse>(
    `${API_BASE}/compare?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}`
  );
}

export async function getSimilarPerfumes(
  perfumeId: string,
  limit = 6
): Promise<{ similar: SimilarMatch[] }> {
  return fetchJson<{ similar: SimilarMatch[] }>(
    `${API_BASE}/perfumes/${encodeURIComponent(perfumeId)}/similar?limit=${limit}`
  );
}

export async function getPerfumesBatch(
  perfumeIds: string[]
): Promise<{ items: Perfume[] }> {
  return fetchJson<{ items: Perfume[] }>(`${API_BASE}/perfumes/batch`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ perfume_ids: perfumeIds }),
  });
}

export async function getShelfRecommendations(
  perfumeIds: string[],
  limit = 8
): Promise<{ recommendations: SimilarMatch[] }> {
  return fetchJson<{ recommendations: SimilarMatch[] }>(`${API_BASE}/recommendations/shelf`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ perfume_ids: perfumeIds, limit }),
  });
}
