import { fetchApi } from './client';

export interface User {
  id: string;
  name: string;
  email: string;
  phone?: string;
  role: 'student' | 'admin';
  profile_id: string;
  profile_completed: boolean;
}

export interface RegisterPayload {
  name: string;
  email: string;
  phone: string;
  password: string;
  confirm_password: string;
  security_question?: string;
  security_answer?: string;
}

export interface RegisterResponse {
  message: string;
  access_token: string;
  token_type: string;
  user: User;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface CurrentUserResponse {
  user: User;
}

export async function registerUser(payload: RegisterPayload): Promise<RegisterResponse> {
  return fetchApi<RegisterResponse>('/auth/register', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function loginUser(payload: LoginPayload): Promise<LoginResponse> {
  return fetchApi<LoginResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function getCurrentUser(): Promise<CurrentUserResponse> {
  return fetchApi<CurrentUserResponse>('/auth/me', {
    method: 'GET',
  });
}

export async function logoutUser(): Promise<{ message: string }> {
  return fetchApi<{ message: string }>('/auth/logout', {
    method: 'POST',
  });
}

export interface DeleteAccountResponse {
  success: boolean;
  message: string;
}

export async function deleteAccount(confirmation: string = 'DELETE'): Promise<DeleteAccountResponse> {
  return fetchApi<DeleteAccountResponse>('/auth/delete-account', {
    method: 'DELETE',
    body: JSON.stringify({ confirmation }),
  });
}

export interface SecurityQuestionsResponse {
  questions: string[];
}

export interface LookupSecurityQuestionResponse {
  success: boolean;
  identifier: string;
  user_name: string;
  question: string;
}

export interface VerifySecurityAnswerResponse {
  success: boolean;
  reset_token: string;
  message: string;
}

export interface ResetPasswordPayload {
  token: string;
  password: string;
  confirm_password: string;
}

export interface ResetPasswordResponse {
  success: boolean;
  message: string;
}

export interface UpdateSecurityQuestionPayload {
  question: string;
  answer: string;
}

export interface UpdateSecurityQuestionResponse {
  success: boolean;
  message: string;
}

export async function getSecurityQuestions(): Promise<SecurityQuestionsResponse> {
  return fetchApi<SecurityQuestionsResponse>('/auth/security-questions', {
    method: 'GET',
  });
}

export async function lookupSecurityQuestion(identifier: string): Promise<LookupSecurityQuestionResponse> {
  return fetchApi<LookupSecurityQuestionResponse>('/auth/security-question/lookup', {
    method: 'POST',
    body: JSON.stringify({ identifier }),
  });
}

export async function verifySecurityAnswer(identifier: string, answer: string): Promise<VerifySecurityAnswerResponse> {
  return fetchApi<VerifySecurityAnswerResponse>('/auth/security-question/verify', {
    method: 'POST',
    body: JSON.stringify({ identifier, answer }),
  });
}

export async function resetPassword(payload: ResetPasswordPayload): Promise<ResetPasswordResponse> {
  return fetchApi<ResetPasswordResponse>('/auth/reset-password', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function updateSecurityQuestion(payload: UpdateSecurityQuestionPayload): Promise<UpdateSecurityQuestionResponse> {
  return fetchApi<UpdateSecurityQuestionResponse>('/auth/security-question', {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}


