import { fetchApi } from './client';
import type { ProjectItem } from '../types';


export async function createProject(project: Omit<ProjectItem, '_id'>): Promise<{ message: string; project_id: string }> {
  return fetchApi<{ message: string; project_id: string }>('/projects/', {
    method: 'POST',
    body: JSON.stringify(project),
  });
}
