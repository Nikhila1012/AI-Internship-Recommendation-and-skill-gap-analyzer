import { fetchApi } from './client';
import type { Internship, SourceConfig, SyncLog } from '../types';

export interface InternshipQueryParams {
  search?: string;
  domain?: string;
  internship_type?: string;
  location?: string;
  source_type?: string;
  active_only?: boolean;
  page?: number;
  limit?: number;
  unpaginated?: boolean;
}

export interface PaginatedInternshipsResponse {
  items: Internship[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export async function getInternships(params?: InternshipQueryParams): Promise<Internship[]> {
  const searchParams = new URLSearchParams();
  if (params?.search) searchParams.append('search', params.search);
  if (params?.domain) searchParams.append('domain', params.domain);
  if (params?.internship_type) searchParams.append('internship_type', params.internship_type);
  if (params?.location) searchParams.append('location', params.location);
  if (params?.source_type) searchParams.append('source_type', params.source_type);
  if (params?.active_only !== undefined) searchParams.append('active_only', String(params.active_only));
  if (params?.page) searchParams.append('page', String(params.page));
  if (params?.limit !== undefined) searchParams.append('limit', String(params.limit));
  if (params?.unpaginated) searchParams.append('unpaginated', 'true');

  const query = searchParams.toString();
  const res = await fetchApi<any>(`/internships/${query ? `?${query}` : ''}`);
  if (Array.isArray(res)) return res;
  return res.items || [];
}

export async function getPaginatedInternships(params?: InternshipQueryParams): Promise<PaginatedInternshipsResponse> {
  const searchParams = new URLSearchParams();
  if (params?.search) searchParams.append('search', params.search);
  if (params?.domain) searchParams.append('domain', params.domain);
  if (params?.internship_type) searchParams.append('internship_type', params.internship_type);
  if (params?.location) searchParams.append('location', params.location);
  if (params?.source_type) searchParams.append('source_type', params.source_type);
  if (params?.active_only !== undefined) searchParams.append('active_only', String(params.active_only));
  if (params?.page) searchParams.append('page', String(params.page));
  if (params?.limit !== undefined) searchParams.append('limit', String(params.limit));

  const query = searchParams.toString();
  const res = await fetchApi<any>(`/internships/${query ? `?${query}` : ''}`);
  if (Array.isArray(res)) {
    return { items: res, total: res.length, page: 1, limit: res.length, pages: 1 };
  }
  return res;
}

export async function getTaxonomy(): Promise<any> {
  return fetchApi<any>('/internships/taxonomy');
}

export async function getInternshipById(id: string): Promise<Internship> {
  return fetchApi<Internship>(`/internships/${id}`);
}

export async function createInternship(internship: Omit<Internship, '_id'>): Promise<{ message: string; internship_id: string }> {
  return fetchApi<{ message: string; internship_id: string }>('/internships/', {
    method: 'POST',
    body: JSON.stringify(internship),
  });
}

export async function updateInternship(id: string, internship: Omit<Internship, '_id'>): Promise<{ message: string; internship_id: string }> {
  return fetchApi<{ message: string; internship_id: string }>(`/internships/${id}`, {
    method: 'PUT',
    body: JSON.stringify(internship),
  });
}

export async function deleteInternship(id: string): Promise<{ message: string; internship_id: string }> {
  return fetchApi<{ message: string; internship_id: string }>(`/internships/${id}`, {
    method: 'DELETE',
  });
}

// -------------------------------------------------------------
// ADMIN MULTI-SOURCE INGESTION & MONITORING API METHODS
// -------------------------------------------------------------

export async function getSourcesStatus(): Promise<SourceConfig[]> {
  return fetchApi<SourceConfig[]>('/internships/admin/sources');
}

export async function toggleSource(sourceName: string, enabled: boolean): Promise<{ message: string; enabled: boolean }> {
  return fetchApi<{ message: string; enabled: boolean }>(`/internships/admin/sources/${sourceName}/toggle?enabled=${enabled}`, {
    method: 'POST',
  });
}

export async function syncAllSources(): Promise<any> {
  return fetchApi<any>('/internships/admin/sync', {
    method: 'POST',
  });
}

export async function syncSingleSource(sourceName: string): Promise<any> {
  return fetchApi<any>(`/internships/admin/sync/${sourceName}`, {
    method: 'POST',
  });
}

export async function getSyncHistory(limit: number = 20): Promise<SyncLog[]> {
  return fetchApi<SyncLog[]>(`/internships/admin/sync-history?limit=${limit}`);
}
