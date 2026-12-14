import { fetchApi } from './client';
import type {
  ApplicationStatus,
  ApplicationStatusDetails,
  ApplicationTrackerItem,
  ApplicationTrackerResponse,
  SingleApplicationStatusResponse
} from '../types';

export interface ApplicationQueryParams {
  status?: string;
  search?: string;
}

/**
 * Retrieves student's tracked applications with status summary counts.
 */
export async function getTrackedApplications(params?: ApplicationQueryParams): Promise<ApplicationTrackerResponse> {
  const searchParams = new URLSearchParams();
  if (params?.status && params.status !== 'All') {
    searchParams.append('status', params.status);
  }
  if (params?.search && params.search.trim()) {
    searchParams.append('search', params.search.trim());
  }

  const query = searchParams.toString();
  return fetchApi<ApplicationTrackerResponse>(`/applications/${query ? `?${query}` : ''}`);
}

/**
 * Retrieves a lightweight lookup map of internship_id -> status for all tracked internships.
 */
export async function getApplicationStatusMap(): Promise<Record<string, ApplicationStatus>> {
  const res = await fetchApi<{ status_map: Record<string, ApplicationStatus> }>('/applications/status-map');
  return res.status_map || {};
}

/**
 * Retrieves rich status details map including Unstop verification metadata.
 */
export async function getApplicationStatusDetailsMap(): Promise<{
  status_map: Record<string, ApplicationStatus>;
  details_map: Record<string, ApplicationStatusDetails>;
}> {
  const res = await fetchApi<{
    status_map: Record<string, ApplicationStatus>;
    details_map: Record<string, ApplicationStatusDetails>;
  }>('/applications/status-map');
  return {
    status_map: res.status_map || {},
    details_map: res.details_map || {}
  };
}

/**
 * Gets tracking status for a specific internship for the current student.
 */
export async function getSingleApplicationStatus(internshipId: string): Promise<SingleApplicationStatusResponse> {
  return fetchApi<SingleApplicationStatusResponse>(`/applications/${internshipId}`);
}

/**
 * Saves or updates tracking record for an internship.
 */
export async function trackApplication(
  internshipId: string,
  status: ApplicationStatus = 'Saved',
  notes: string = '',
  appliedAt?: string
): Promise<{ message: string; application: ApplicationTrackerItem }> {
  return fetchApi<{ message: string; application: ApplicationTrackerItem }>('/applications/', {
    method: 'POST',
    body: JSON.stringify({
      internship_id: internshipId,
      status,
      notes,
      applied_at: appliedAt
    })
  });
}

/**
 * Updates application status for a specific internship.
 */
export async function updateApplicationStatus(
  internshipId: string,
  status: ApplicationStatus,
  notes?: string,
  appliedAt?: string
): Promise<{ message: string; application: ApplicationTrackerItem }> {
  return fetchApi<{ message: string; application: ApplicationTrackerItem }>(`/applications/${internshipId}/status`, {
    method: 'PATCH',
    body: JSON.stringify({
      status,
      notes,
      applied_at: appliedAt
    })
  });
}

/**
 * Synchronizes application status with Unstop on demand for a specific internship.
 */
export async function syncUnstopApplication(
  internshipId: string
): Promise<{
  success: boolean;
  sync_result: any;
  application: ApplicationTrackerItem | null;
  message: string;
}> {
  return fetchApi<{
    success: boolean;
    sync_result: any;
    application: ApplicationTrackerItem | null;
    message: string;
  }>(`/applications/${internshipId}/sync-unstop`, {
    method: 'POST'
  });
}

/**
 * Bulk-synchronizes all tracked Unstop applications for the current student.
 */
export async function syncAllUnstopApplications(): Promise<{
  message: string;
  summary: {
    total_checked: number;
    synced_count: number;
    unverified_count: number;
    results: any[];
  };
}> {
  return fetchApi<{
    message: string;
    summary: {
      total_checked: number;
      synced_count: number;
      unverified_count: number;
      results: any[];
    };
  }>('/applications/sync-all-unstop', {
    method: 'POST'
  });
}

/**
 * Helper to simulate an Unstop status update (for testing & verification).
 */
export async function simulateUnstopStatusUpdate(
  internshipId: string,
  status: ApplicationStatus,
  stageTitle?: string
): Promise<{ message: string; application: ApplicationTrackerItem }> {
  return fetchApi<{ message: string; application: ApplicationTrackerItem }>('/applications/unstop/simulate-status', {
    method: 'POST',
    body: JSON.stringify({
      internship_id: internshipId,
      status,
      stage_title: stageTitle
    })
  });
}

/**
 * Removes an internship from student's application tracker.
 */
export async function untrackApplication(internshipId: string): Promise<{ message: string; internship_id: string }> {
  return fetchApi<{ message: string; internship_id: string }>(`/applications/${internshipId}`, {
    method: 'DELETE'
  });
}

/**
 * Verifies and links a genuine Unstop application using the student's Unstop Application ID.
 */
export async function verifyUnstopApplicationId(
  internshipId: string,
  applicationId: string
): Promise<{ success: boolean; message: string; application: ApplicationTrackerItem }> {
  return fetchApi<{ success: boolean; message: string; application: ApplicationTrackerItem }>(
    `/applications/${internshipId}/verify-unstop-id`,
    {
      method: 'POST',
      body: JSON.stringify({ application_id: applicationId })
    }
  );
}

