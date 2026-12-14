export interface Education {
  degree: string;
  branch: string;
  college: string;
  graduation_year: number;
}

export interface StudentProject {
  title: string;
  description: string;
  technologies: string[];
  project_url?: string;
}

export interface Certification {
  name: string;
  issuing_organization: string;
  year: number;
}

export interface Experience {
  role: string;
  company: string;
  duration: string;
  description: string;
  technologies: string[];
}

export interface StudentProfile {
  _id?: string;
  user_id?: string;
  name: string;
  email: string;
  phone: string;

  date_of_birth?: string;
  gender?: string;

  city?: string;
  state?: string;
  country?: string;

  linkedin_url?: string;
  github_url?: string;
  portfolio_url?: string;

  career_interests?: string[];
  preferred_domains?: string[];
  preferred_internship_type?: string;
  preferred_internship_location?: string;

  education: Education[];
  skills: string[];
  projects: StudentProject[];
  certifications: Certification[];
  experience: Experience[];
  profile_completed?: boolean;
}

export interface SourceMetadata {
  name: string;
  source_id?: string;
  source_url?: string;
}

export interface Internship {
  _id?: string;
  title: string;
  display_role_title?: string;
  company: string;
  location: string;
  internship_type: string;
  domain: string;
  required_skills: string[];
  preferred_skills?: string[];
  skill_categories?: {
    basic_computer_digital?: string[];
    technical?: string[];
    operational?: string[];
    domain_specific?: string[];
    soft_skills?: string[];
  };
  role_context?: {
    industry?: string;
    functional_area?: string;
    role_family?: string;
  };
  training_provided?: string[];
  eligibility_requirements?: string[];
  company_technologies?: string[];
  education: string;
  duration: string;
  description: string;

  application_url?: string;
  deadline?: string | null;
  raw_deadline?: string;
  deadline_display?: string;
  application_status?: 'open' | 'expired' | 'closed' | 'unknown';
  lifecycle_status?: string;
  posted_at?: string;
  source?: SourceMetadata;
  sources?: SourceMetadata[];
  source_type?: 'api' | 'manual' | 'excel' | 'demo' | string;
  internship_confidence?: number;
  domain_confidence?: number;
  is_active?: boolean;
  first_seen_at?: string;
  last_seen_at?: string;
  last_updated_at?: string;
  created_at?: string;
  updated_at?: string;
}

export interface SourceMetrics {
  total_fetched: number;
  total_inserted: number;
  total_updated: number;
  total_duplicates: number;
  total_rejected: number;
}

export interface SourceConfig {
  source_name: string;
  source_type: string;
  enabled: boolean;
  is_configured: boolean;
  status: string;
  last_sync_at?: string | null;
  error_message?: string | null;
  metrics: SourceMetrics;
}

export interface SyncLog {
  _id?: string;
  source: string;
  source_type: string;
  started_at: string;
  completed_at: string;
  duration_seconds: number;
  status: string;
  fetched: number;
  inserted: number;
  updated: number;
  duplicates: number;
  rejected: number;
  errors: string[];
}

export interface ProjectItem {
  _id?: string;
  title: string;
  description: string;
  skills: string[];
  domain: string;
  difficulty: string;
  technologies: string[];
  project_type: string;
  estimated_duration: string;
}

export interface InternshipRecommendation {
  internship_id: string;
  title: string;
  display_role_title?: string;
  company: string;
  location: string;
  domain: string;
  source?: string;
  application_url?: string;
  is_active?: boolean;
  application_status?: 'open' | 'expired' | 'closed' | 'unknown';
  deadline?: string | null;
  deadline_display?: string;
  posted_at?: string;
  readiness_score: number | string | null;
  matched_skills: string[];
  missing_skills: string[];
  partially_covered_skills?: string[];
  ranking_score?: number;
  domain_match_reason?: string;
}

export interface AllRecommendationsResponse {
  student_name: string;
  total_internships: number;
  sources_summary?: {
    total: number;
    adzuna: number;
    unstop: number;
  };
  recommendations: InternshipRecommendation[];
}

export interface LearningResourceItem {
  title: string;
  url: string;
  platform: string;
  type?: string;
}

export interface RecommendedSkillItem {
  skill: string;
  category: string;
  learning_source_allowed: boolean;
  learning_sources: LearningResourceItem[];
  project_eligible: boolean;
}

export interface SingleRecommendationResponse {
  student_name: string;
  internship_id?: string;
  internship_title: string;
  display_role_title?: string;
  company: string;
  readiness_score: number | string | null;
  total_required_skills?: number;
  requirements_status?: string;
  matched_skills: string[];
  partially_covered_skills?: string[];
  missing_skills: string[];
  recommended_skills?: RecommendedSkillItem[];
  project_addressable_missing_skills?: string[];
  soft_skills_to_improve?: string[];
  operational_skills_to_improve?: string[];
  eligibility_requirements?: string[];
}

export interface ClassifiedSkillItem {
  skill: string;
  canonical_skill: string;
  category: string;
  project_eligible: boolean;
  learning_source_allowed: boolean;
  recommended_skill: boolean;
  classification_confidence: number;
  classification_source: string;
  learning_sources?: LearningResourceItem[];
}

export interface CoverageBreakdownItem {
  requirement: string;
  raw_requirement?: string;
  status: 'FULL' | 'PARTIAL' | 'MISSING' | 'UNVERIFIED_MISSING' | string;
  coverage_score: number;
  reason: string;
  matched_by: string[];
  missing_subskills: string[];
  category?: string;
  project_eligible?: boolean;
  learning_source_allowed?: boolean;
}

export interface SkillGapResponse {
  student_name: string;
  internship_id?: string;
  internship_title: string;
  display_role_title?: string;
  company: string;
  readiness_score?: number | string | null;
  total_required_skills: number;
  matched_skills: number;
  matched_skills_list?: string[];
  partially_covered_skills?: string[];
  missing_skills: string[];
  recommended_skills?: RecommendedSkillItem[];
  classified_skills?: ClassifiedSkillItem[];
  project_addressable_missing_skills?: string[];
  soft_skills_to_improve?: string[];
  operational_skills_to_improve?: string[];
  eligibility_requirements?: string[];
  coverage_breakdown?: CoverageBreakdownItem[];
}

export interface ProjectRecommendationItem {
  project_id: string;
  title: string;
  description: string;
  problem_statement?: string;
  key_features?: string[];
  recommendation_reason?: string;
  skills?: string[];
  domain: string;
  difficulty: string;
  technologies: string[];
  project_type: string;
  estimated_duration: string;
  coverage_score: number;
  covered_skills: string[];
  final_score: number;
  domain_score: number;
  compatibility_score: number;
  difficulty_score: number;
}

export interface ProjectRecommendationsResponse {
  student_name: string;
  internship_id?: string;
  internship_title: string;
  display_role_title?: string;
  company: string;
  required_skills?: string[];
  matched_skills?: string[];
  missing_skills: string[];
  project_addressable_missing_skills?: string[];
  soft_skills_to_improve?: string[];
  operational_skills_to_improve?: string[];
  eligibility_requirements?: string[];
  recommended_projects: ProjectRecommendationItem[];
  overall_gap_coverage?: number;
  diversity_note?: string;
}

export interface WhatIfResult {
  student_name: string;
  internship_title: string;
  current_skills: string[];
  simulated_additional_skills: string[];
  current_readiness: number | string | null;
  simulated_readiness: number | string | null;
  improvement: number;
  newly_matched_skills: string[];
  remaining_missing_skills: string[];
}

export interface WhatIfProjectResult {
  student_name: string;
  internship_title: string;
  project_title: string;
  project_skills: string[];
  current_readiness: number | string | null;
  simulated_readiness: number | string | null;
  improvement: number;
  newly_matched_skills: string[];
  remaining_missing_skills: string[];
}

export interface ResumeAnalysisResponse {
  message: string;
  profile: Partial<StudentProfile>;
  projects_detected?: boolean;
  projects_count?: number;
}

export type ApplicationStatus =
  | 'Saved'
  | 'Applied'
  | 'Interview'
  | 'Offer Received'
  | 'Rejected'
  | 'Withdrawn';

export type StatusSource = 'UNSTOP_SYNC' | 'MANUAL';
export type SyncStatus = 'SYNCHRONIZED' | 'SYNCING' | 'PENDING' | 'VERIFICATION_UNAVAILABLE' | 'MANUAL' | 'FAILED';

export interface ApplicationStatusDetails {
  status: ApplicationStatus;
  status_source?: StatusSource;
  is_verified?: boolean;
  sync_status?: string;
  sync_message?: string;
  applied_at?: string | null;
  last_synced_at?: string | null;
  unstop_application_id?: string | null;
}

export interface ApplicationTrackerInternship {
  _id: string;
  title: string;
  display_role_title?: string;
  company: string;
  location: string;
  internship_type?: string;
  domain?: string;
  required_skills?: string[];
  application_url?: string;
  deadline?: string | null;
  deadline_display?: string;
  application_status?: 'open' | 'expired' | 'closed' | 'unknown';
  is_active?: boolean;
  duration?: string;
  source?: SourceMetadata;
  is_unstop?: boolean;
  unstop_opportunity_id?: string | null;
}

export interface ApplicationTrackerItem {
  id: string;
  user_id: string;
  internship_id: string;
  status: ApplicationStatus;
  status_source?: StatusSource;
  is_verified?: boolean;
  sync_status?: SyncStatus | string;
  sync_message?: string;
  applied_at?: string | null;
  last_synced_at?: string | null;
  unstop_application_id?: string | null;
  unstop_opportunity_id?: string | null;
  notes?: string;
  created_at: string;
  updated_at: string;
  internship: ApplicationTrackerInternship;
}

export interface ApplicationTrackerSummary {
  total: number;
  saved: number;
  applied: number;
  interview: number;
  offer_received: number;
  rejected: number;
  withdrawn: number;
  verified_count?: number;
  unverified_count?: number;
  unstop_count?: number;
}

export interface ApplicationTrackerResponse {
  items: ApplicationTrackerItem[];
  total: number;
  summary: ApplicationTrackerSummary;
}

export interface SingleApplicationStatusResponse {
  tracked: boolean;
  status: ApplicationStatus | null;
  is_verified?: boolean;
  is_unstop?: boolean;
  application: ApplicationTrackerItem | null;
}
