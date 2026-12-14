import { fetchApi } from './client';
import type {
  StudentProfile,
  SingleRecommendationResponse,
  AllRecommendationsResponse,
  SkillGapResponse,
  ProjectRecommendationsResponse,
  ResumeAnalysisResponse
} from '../types';


export async function getMyProfile(): Promise<StudentProfile> {
  return fetchApi<StudentProfile>('/student-profiles/me');
}

export async function updateMyProfile(profile: Omit<StudentProfile, '_id'>): Promise<{ message: string; profile_id: string; profile_completed: boolean }> {
  return fetchApi<{ message: string; profile_id: string; profile_completed: boolean }>('/student-profiles/me', {
    method: 'PUT',
    body: JSON.stringify(profile),
  });
}

export async function createStudentProfile(profile: Omit<StudentProfile, '_id'>): Promise<{ message: string; profile_id: string }> {
  return fetchApi<{ message: string; profile_id: string }>('/student-profiles/', {
    method: 'POST',
    body: JSON.stringify(profile),
  });
}

export async function getStudentProfile(profileId: string): Promise<StudentProfile> {
  return fetchApi<StudentProfile>(`/student-profiles/${profileId}`);
}

export async function updateStudentProfile(profileId: string, profile: Omit<StudentProfile, '_id'>): Promise<{ message: string; profile_id: string; profile_completed?: boolean }> {
  return fetchApi<{ message: string; profile_id: string; profile_completed?: boolean }>(`/student-profiles/${profileId}`, {
    method: 'PUT',
    body: JSON.stringify(profile),
  });
}

export async function deleteStudentProfile(profileId: string): Promise<{ message: string; profile_id: string }> {
  return fetchApi<{ message: string; profile_id: string }>(`/student-profiles/${profileId}`, {
    method: 'DELETE',
  });
}

export async function getSingleRecommendation(profileId: string, internshipId: string): Promise<SingleRecommendationResponse> {
  return fetchApi<SingleRecommendationResponse>(`/student-profiles/recommendation/${profileId}/${internshipId}`);
}

export async function getAllRecommendations(profileId: string): Promise<AllRecommendationsResponse> {
  return fetchApi<AllRecommendationsResponse>(`/student-profiles/recommendations/${profileId}`);
}

export async function getSkillGap(profileId: string, internshipId: string): Promise<SkillGapResponse> {
  return fetchApi<SkillGapResponse>(`/student-profiles/skill-gap/${profileId}/${internshipId}`);
}

export async function getProjectRecommendations(profileId: string, internshipId: string): Promise<ProjectRecommendationsResponse> {
  return fetchApi<ProjectRecommendationsResponse>(`/student-profiles/project-recommendations/${profileId}/${internshipId}`);
}

export async function analyzeResume(file: File): Promise<ResumeAnalysisResponse> {
  const formData = new FormData();
  formData.append('file', file);
  return fetchApi<ResumeAnalysisResponse>('/student-profiles/analyze-resume', {
    method: 'POST',
    body: formData,
  });
}
