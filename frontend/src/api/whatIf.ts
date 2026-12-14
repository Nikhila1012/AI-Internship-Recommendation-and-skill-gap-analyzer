import { fetchApi } from './client';
import type { WhatIfResult, WhatIfProjectResult } from '../types';


export async function simulateWhatIfSkills(
  profileId: string,
  internshipId: string,
  additionalSkills: string[]
): Promise<WhatIfResult> {
  return fetchApi<WhatIfResult>(`/student-profiles/what-if/${profileId}/${internshipId}`, {
    method: 'POST',
    body: JSON.stringify(additionalSkills),
  });
}

export async function simulateWhatIfProject(
  profileId: string,
  internshipId: string,
  projectId: string
): Promise<WhatIfProjectResult> {
  return fetchApi<WhatIfProjectResult>(`/student-profiles/what-if-project/${profileId}/${internshipId}/${projectId}`, {
    method: 'POST',
  });
}
