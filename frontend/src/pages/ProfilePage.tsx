import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  User,
  GraduationCap,
  Sparkles,
  Plus,
  Trash2,
  CheckCircle2,
  AlertCircle,
  FolderGit2,
  Briefcase,
  ArrowRight,
  ArrowLeft,
  Check,
  Lock,
  Upload,
  Edit3,
  X,
  Globe,
  ExternalLink,
  FileText,
  MapPin,
  Building2,
  Calendar,
  Mail,
  Phone,
  Compass,
  Search,
  ChevronDown,
  AlertTriangle,
  Loader2
} from 'lucide-react';
import { useProfile } from '../context/ProfileContext';
import { useAuth } from '../context/AuthContext';
import { updateMyProfile, analyzeResume } from '../api/students';
import { deleteAccount, updateSecurityQuestion, getSecurityQuestions } from '../api/auth';
import { getTaxonomy } from '../api/internships';
import { NavigationHeader } from '../components/NavigationHeader';
import type { StudentProfile } from '../types';

interface DomainOption {
  id: string;
  name: string;
  display_name?: string;
  category?: string;
  parent_domain?: string;
}

// Suggested Skills List for Step 3
const SUGGESTED_SKILLS = [
  'Python', 'Java', 'C', 'C++', 'JavaScript', 'React', 'Node.js',
  'SQL', 'MongoDB', 'Machine Learning', 'Deep Learning',
  'TensorFlow', 'PyTorch', 'Data Science', 'HTML', 'CSS'
];

export const ProfilePage: React.FC = () => {
  const navigate = useNavigate();
  const { activeProfile, refreshProfile } = useProfile();
  const { user, updateProfileCompletedState, profileCompleted, logout } = useAuth();

  const [currentStep, setCurrentStep] = useState<number>(1);
  const [isEditMode, setIsEditMode] = useState<boolean>(false);
  const [isFormDirty, setIsFormDirty] = useState<boolean>(false);

  const [formData, setFormData] = useState<StudentProfile>({
    name: user?.name || '',
    email: user?.email || '',
    phone: user?.phone || '',

    date_of_birth: '',
    gender: '',
    city: '',
    state: '',
    country: 'India',

    linkedin_url: '',
    github_url: '',
    portfolio_url: '',

    career_interests: ['Software Development'],
    preferred_domains: [],
    preferred_internship_type: 'Hybrid',
    preferred_internship_location: '',

    education: [
      {
        degree: 'B.Tech',
        branch: 'Computer Science and Engineering',
        college: '',
        graduation_year: 2026,
      },
    ],
    skills: [],
    projects: [],
    certifications: [],
    experience: [],
  });

  const [newSkill, setNewSkill] = useState<string>('');
  const [saving, setSaving] = useState<boolean>(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [stepError, setStepError] = useState<string | null>(null);

  // Danger Zone & Permanent Account Deletion states
  const [deleteModalOpen, setDeleteModalOpen] = useState<boolean>(false);
  const [deleteConfirmationInput, setDeleteConfirmationInput] = useState<string>('');
  const [deletingAccount, setDeletingAccount] = useState<boolean>(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const handleOpenDeleteModal = () => {
    setDeleteConfirmationInput('');
    setDeleteError(null);
    setDeleteModalOpen(true);
  };

  const handleCloseDeleteModal = () => {
    if (deletingAccount) return;
    setDeleteModalOpen(false);
    setDeleteConfirmationInput('');
    setDeleteError(null);
  };

  const handleConfirmPermanentDelete = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (deleteConfirmationInput.trim() !== 'DELETE') {
      setDeleteError("Please type 'DELETE' to confirm permanent deletion.");
      return;
    }

    setDeletingAccount(true);
    setDeleteError(null);

    try {
      const res = await deleteAccount('DELETE');
      if (res && res.success) {
        logout();
        navigate('/login', {
          replace: true,
          state: {
            message: 'Your account and all associated personal data have been permanently deleted.'
          }
        });
      } else {
        setDeleteError(res?.message || 'Failed to delete account. Please try again.');
      }
    } catch (err: any) {
      setDeleteError(err.message || 'An error occurred while deleting your account. Please try again.');
    } finally {
      setDeletingAccount(false);
    }
  };

  // Security Question Management State
  const [securityQuestionsList, setSecurityQuestionsList] = useState<string[]>([
    "What is your primary field of study?",
    "What was the name of your first school?",
    "What is the name of your favorite teacher or mentor?",
    "What city were you born in?",
    "What was your childhood nickname?",
    "What was your favorite subject in high school?"
  ]);
  const [selectedSecurityQuestion, setSelectedSecurityQuestion] = useState<string>("What is your primary field of study?");
  const [securityAnswer, setSecurityAnswer] = useState<string>("");
  const [savingSecurityQuestion, setSavingSecurityQuestion] = useState<boolean>(false);
  const [securitySuccessMessage, setSecuritySuccessMessage] = useState<string | null>(null);
  const [securityErrorMessage, setSecurityErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    getSecurityQuestions()
      .then((res) => {
        if (res && res.questions && res.questions.length > 0) {
          setSecurityQuestionsList(res.questions);
        }
      })
      .catch(() => {});
  }, []);

  const handleSaveSecurityQuestion = async (e: React.FormEvent) => {
    e.preventDefault();
    setSecuritySuccessMessage(null);
    setSecurityErrorMessage(null);

    if (!selectedSecurityQuestion) {
      setSecurityErrorMessage("Please select a security question.");
      return;
    }

    if (!securityAnswer.trim() || securityAnswer.trim().length < 2) {
      setSecurityErrorMessage("Secret answer must be at least 2 characters long.");
      return;
    }

    setSavingSecurityQuestion(true);
    try {
      const res = await updateSecurityQuestion({
        question: selectedSecurityQuestion,
        answer: securityAnswer.trim()
      });
      setSecuritySuccessMessage(res.message || "Security question updated successfully!");
      setSecurityAnswer("");
    } catch (err: any) {
      setSecurityErrorMessage(err.message || "Failed to update security question.");
    } finally {
      setSavingSecurityQuestion(false);
    }
  };

  // Resume Upload states
  const [resumeUploading, setResumeUploading] = useState<boolean>(false);
  const [resumeSuccess, setResumeSuccess] = useState<string | null>(null);
  const [resumeError, setResumeError] = useState<string | null>(null);

  const [availableDomains, setAvailableDomains] = useState<DomainOption[]>([]);
  const [domainSearch, setDomainSearch] = useState<string>('');
  const [domainDropdownOpen, setDomainDropdownOpen] = useState<boolean>(false);

  // Load centralized taxonomy domains dynamically on mount
  useEffect(() => {
    let isMounted = true;
    async function loadTaxonomyDomains() {
      try {
        const tax = await getTaxonomy();
        if (tax) {
          if (Array.isArray(tax.domain_options) && tax.domain_options.length > 0) {
            if (isMounted) setAvailableDomains(tax.domain_options);
          } else if (Array.isArray(tax.domains)) {
            const opts: DomainOption[] = [];
            tax.domains.forEach((d: any) => {
              (d.subdomains || []).forEach((s: any) => {
                (s.role_families || []).forEach((rf: any) => {
                  opts.push({
                    id: rf.name.toLowerCase().replace(/[^a-z0-9]+/g, '-'),
                    name: rf.name,
                    display_name: rf.name,
                    category: s.name,
                    parent_domain: d.name
                  });
                });
              });
            });
            if (isMounted) setAvailableDomains(opts);
          }
        }
      } catch (err) {
        console.warn('Failed to load taxonomy domains dynamically:', err);
      }
    }
    loadTaxonomyDomains();
    return () => { isMounted = false; };
  }, []);

  const toggleDomain = (domainName: string) => {
    setFormData((prev) => {
      const current = prev.preferred_domains || [];
      if (current.includes(domainName)) {
        return {
          ...prev,
          preferred_domains: current.filter((d) => d !== domainName)
        };
      } else {
        return {
          ...prev,
          preferred_domains: [...current, domainName]
        };
      }
    });
  };

  const removeDomain = (domainName: string) => {
    setFormData((prev) => ({
      ...prev,
      preferred_domains: (prev.preferred_domains || []).filter((d) => d !== domainName)
    }));
  };

  const clearAllDomains = () => {
    setFormData((prev) => ({
      ...prev,
      preferred_domains: []
    }));
  };

  const [profileLoaded, setProfileLoaded] = useState<boolean>(false);

  useEffect(() => {
    if (activeProfile && !profileLoaded) {
      setFormData((prev) => ({
        ...prev,
        ...activeProfile,
        name: activeProfile.name || user?.name || '',
        email: activeProfile.email || user?.email || '',
        phone: activeProfile.phone || user?.phone || '',
        city: activeProfile.city || '',
        state: activeProfile.state || '',
        country: activeProfile.country || 'India',
        education: activeProfile.education?.length
          ? activeProfile.education
          : [
              {
                degree: 'B.Tech',
                branch: 'Computer Science and Engineering',
                college: '',
                graduation_year: 2026,
              },
            ],
        skills: activeProfile.skills || [],
        preferred_domains: activeProfile.preferred_domains || [],
        projects: activeProfile.projects || [],
        experience: activeProfile.experience || [],
      }));
      setProfileLoaded(true);

      // Default to View Mode if profile is already complete, else Edit Mode
      setIsEditMode(!activeProfile.profile_completed);

      // Auto-determine step if returning incomplete user
      if (!activeProfile.city || !activeProfile.state) {
        setCurrentStep(1);
      } else if (!activeProfile.education?.length || !activeProfile.education[0]?.college) {
        setCurrentStep(2);
      } else if (!activeProfile.skills?.length) {
        setCurrentStep(3);
      }
    }
  }, [activeProfile, user, profileLoaded]);

  // Validation Checkers based on REAL data
  const isStep1Valid = () => {
    return (
      !!formData.name?.trim() &&
      !!formData.email?.trim() &&
      !!formData.phone?.trim() &&
      !!formData.city?.trim() &&
      !!formData.state?.trim() &&
      !!formData.country?.trim()
    );
  };

  const isStep2Valid = () => {
    if (!formData.education || formData.education.length === 0) return false;
    const edu = formData.education[0];
    return !!(edu.degree?.trim() && edu.branch?.trim() && edu.college?.trim() && edu.graduation_year);
  };

  const isStep3Valid = () => {
    return formData.skills && formData.skills.length > 0;
  };

  // Controlled Step Indicator Click Handler
  const handleStepClick = (targetStep: number) => {
    setStepError(null);

    if (targetStep === 1) {
      setCurrentStep(1);
      return;
    }

    if (targetStep === 2) {
      if (!isStep1Valid()) {
        setStepError('Please complete the required Personal Information before continuing to Education.');
        setCurrentStep(1);
        return;
      }
      setCurrentStep(2);
      return;
    }

    if (targetStep === 3) {
      if (!isStep1Valid()) {
        setStepError('Please complete Personal Information first.');
        setCurrentStep(1);
        return;
      }
      if (!isStep2Valid()) {
        setStepError('Please complete the required Education Background first.');
        setCurrentStep(2);
        return;
      }
      setCurrentStep(3);
      return;
    }

    if (targetStep === 4 || targetStep === 5) {
      if (!isStep1Valid()) {
        setStepError('Please complete Personal Information first.');
        setCurrentStep(1);
        return;
      }
      if (!isStep2Valid()) {
        setStepError('Please complete Education Background first.');
        setCurrentStep(2);
        return;
      }
      if (!isStep3Valid()) {
        setStepError('Please add at least one Technical Skill first.');
        setCurrentStep(3);
        return;
      }
      setCurrentStep(targetStep);
      return;
    }
  };

  // Resume Upload Handler (Extracts info & pre-fills SAME profile)
  const handleResumeUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setResumeUploading(true);
    setResumeSuccess(null);
    setResumeError(null);

    try {
      const res = await analyzeResume(file);
      const extracted = res.profile || {};

      setFormData((prev) => {
        const newEdu = extracted.education?.length ? extracted.education : prev.education;
        const newSkills = Array.from(new Set([...prev.skills, ...(extracted.skills || [])]));

        // Retain existing manually entered non-empty projects
        const existingNonEmptyProjects = (prev.projects || []).filter(
          (p) => p.title && p.title.trim().length > 0
        );
        const existingTitles = new Set(
          existingNonEmptyProjects.map((p) => p.title.trim().toLowerCase())
        );

        const extractedValidProjects = (extracted.projects || []).filter(
          (p) => p.title && p.title.trim().length > 0
        );

        // Deduplicate extracted projects against existing projects by normalized title
        const newProjectsToAdd = extractedValidProjects.filter(
          (p) => !existingTitles.has(p.title.trim().toLowerCase())
        );

        const combinedProjects = [...existingNonEmptyProjects, ...newProjectsToAdd];
        const finalProjects = combinedProjects.length > 0 ? combinedProjects : prev.projects;

        const newExp = [...(prev.experience || []), ...(extracted.experience || [])];
        const newCerts = [...(prev.certifications || []), ...(extracted.certifications || [])];

        return {
          ...prev,
          name: extracted.name && extracted.name !== 'Candidate Name' ? extracted.name : prev.name,
          email: extracted.email || prev.email,
          phone: extracted.phone || prev.phone,
          education: newEdu,
          skills: newSkills,
          projects: finalProjects,
          certifications: newCerts,
          experience: newExp,
        };
      });

      const skillCount = extracted.skills?.length || 0;
      const projectCount = extracted.projects?.length || 0;
      const projectsDetected = res.projects_detected ?? (projectCount > 0);

      let msg = res.message;
      if (!msg || msg === 'Resume analyzed successfully') {
        if (projectCount > 0) {
          msg = `Resume analyzed successfully! Extracted education, ${skillCount} skills, and ${projectCount} projects.`;
        } else if (projectsDetected) {
          msg = `Resume analyzed, but projects could not be extracted reliably. Please review the Projects section or enter your projects manually.`;
        } else {
          msg = `Resume analyzed successfully. No projects were identified in the uploaded resume.`;
        }
      }

      setResumeSuccess(msg);
    } catch (err: any) {
      setResumeError(err.message || 'Failed to analyze resume file.');
    } finally {
      setResumeUploading(false);
    }
  };

  // Completion percentage calculation
  let completedSectionsCount = 0;
  if (isStep1Valid()) completedSectionsCount++;
  if (isStep2Valid()) completedSectionsCount++;
  if (isStep3Valid()) completedSectionsCount++;
  const completionPercentage = Math.min(100, Math.round((completedSectionsCount / 3) * 100));

  // Save Progress to Backend (UPDATE same profile)
  const saveCurrentProgress = async (nextStep?: number, markComplete: boolean = false) => {
    setSaving(true);
    setError(null);
    setMessage(null);
    setStepError(null);

    const payload: Omit<StudentProfile, '_id'> = {
      name: formData.name.trim(),
      email: formData.email.trim(),
      phone: formData.phone.trim(),

      date_of_birth: formData.date_of_birth || '',
      gender: formData.gender || '',

      city: formData.city?.trim() || '',
      state: formData.state?.trim() || '',
      country: formData.country?.trim() || '',

      linkedin_url: formData.linkedin_url || '',
      github_url: formData.github_url || '',
      portfolio_url: formData.portfolio_url || '',

      career_interests: formData.career_interests || [],
      preferred_domains: formData.preferred_domains || [],
      preferred_internship_type: formData.preferred_internship_type || 'Hybrid',
      preferred_internship_location: formData.preferred_internship_location || '',

      education: formData.education,
      skills: formData.skills,
      projects: formData.projects,
      certifications: formData.certifications || [],
      experience: formData.experience,
    };

    try {
      const res = await updateMyProfile(payload);
      updateProfileCompletedState(res.profile_completed);
      await refreshProfile();

      if (markComplete || res.profile_completed || !nextStep) {
        setMessage('Your student profile has been saved successfully!');
        setIsFormDirty(false);
        setIsEditMode(false);
        if (markComplete) {
          navigate('/dashboard');
        }
      } else if (nextStep) {
        setIsFormDirty(false);
        setCurrentStep(nextStep);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to save profile progress.');
    } finally {
      setSaving(false);
    }
  };

  // Step 1 Submit Handler
  const handleStep1Submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!isStep1Valid()) {
      setStepError('Please fill in all required personal fields (Name, Email, Phone, City, State, Country).');
      return;
    }
    saveCurrentProgress(profileCompleted ? undefined : 2);
  };

  // Step 2 Submit Handler
  const handleStep2Submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!isStep2Valid()) {
      setStepError('Please provide complete details for at least one Education entry.');
      return;
    }
    saveCurrentProgress(profileCompleted ? undefined : 3);
  };

  // Step 3 Submit Handler
  const handleStep3Submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!isStep3Valid()) {
      setStepError('Please add at least one technical or professional skill.');
      return;
    }
    saveCurrentProgress(profileCompleted ? undefined : 4);
  };

  // Skill Handlers
  const addSkill = (skillToAdd: string) => {
    const trimmed = skillToAdd.trim();
    if (trimmed && !formData.skills.includes(trimmed)) {
      setFormData((prev) => ({
        ...prev,
        skills: [...prev.skills, trimmed],
      }));
      setNewSkill('');
    }
  };

  const removeSkill = (skillToRemove: string) => {
    setFormData((prev) => ({
      ...prev,
      skills: prev.skills.filter((s) => s !== skillToRemove),
    }));
  };

  const handleCancelEdit = () => {
    if (isFormDirty) {
      const discard = window.confirm(
        'You have unsaved changes in your profile. Are you sure you want to discard them and return to Profile Overview?'
      );
      if (!discard) return;
    }
    if (activeProfile) {
      setFormData((prev) => ({
        ...prev,
        ...activeProfile,
        preferred_domains: activeProfile.preferred_domains || [],
      }));
    }
    setIsFormDirty(false);
    setIsEditMode(false);
    setMessage(null);
    setError(null);
    setStepError(null);
  };

  return (
    <div className="space-y-6 pb-16">
      {/* CONTEXT-AWARE NAVIGATION HEADER & BREADCRUMBS */}
      {isEditMode ? (
        <NavigationHeader
          backTo="/dashboard"
          backLabel="Return to Profile Overview"
          onBack={handleCancelEdit}
          breadcrumbs={[
            { label: 'My Profile', to: undefined },
            { label: `Edit Wizard (Step ${currentStep} of 5)` }
          ]}
          actionRight={
            profileCompleted ? (
              <button
                type="button"
                onClick={handleCancelEdit}
                className="px-3.5 py-1.5 rounded-xl text-xs font-semibold text-slate-300 hover:text-white bg-slate-900 hover:bg-slate-800 border border-slate-800 hover:border-slate-700 flex items-center gap-1.5 transition-colors cursor-pointer"
              >
                <X className="w-3.5 h-3.5" />
                <span>Return to Overview</span>
              </button>
            ) : undefined
          }
        />
      ) : (
        <NavigationHeader
          backTo="/dashboard"
          backLabel="Back to Dashboard"
          breadcrumbs={[
            { label: 'Dashboard', to: '/dashboard' },
            { label: 'My Profile' }
          ]}
          actionRight={
            <button
              type="button"
              onClick={() => navigate('/resume-analyzer', { state: { from: '/profile', fromLabel: 'Profile' } })}
              className="px-3.5 py-1.5 rounded-xl text-xs font-semibold text-indigo-300 hover:text-white bg-indigo-500/10 hover:bg-indigo-500/20 border border-indigo-500/30 flex items-center gap-1.5 transition-colors cursor-pointer"
              title="Extract skills and projects using Gemini AI"
            >
              <FileText className="w-3.5 h-3.5 text-indigo-400" />
              <span className="hidden sm:inline">AI Resume Analyzer</span>
            </button>
          }
        />
      )}

      {/* HEADER & TOP BAR */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-indigo-500/10 text-indigo-300 text-xs font-semibold mb-2 border border-indigo-500/20">
              <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
              <span>Student Profile Portal</span>
            </div>
            <h1 className="text-2xl md:text-3xl font-extrabold font-heading text-white tracking-tight flex items-center gap-2">
              {isEditMode ? 'Edit Student Profile Wizard' : 'Student Profile Overview'}
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              Manage your academic background, skills, projects, and career preferences for AI matching.
            </p>
          </div>

          <div className="flex items-center gap-4">
            {/* EDIT PROFILE / CANCEL BUTTON */}
            {!isEditMode && profileCompleted && (
              <button
                onClick={() => setIsEditMode(true)}
                className="px-5 py-2.5 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center gap-2"
              >
                <Edit3 className="w-4 h-4" />
                <span>Edit Profile</span>
              </button>
            )}

            {isEditMode && profileCompleted && (
              <button
                onClick={handleCancelEdit}
                className="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 font-semibold text-xs rounded-xl border border-slate-700 transition-all flex items-center gap-1.5"
              >
                <X className="w-4 h-4" />
                <span>Cancel</span>
              </button>
            )}

            <div className="flex items-center gap-4 bg-slate-950 px-4 py-3 rounded-2xl border border-slate-800">
              <div>
                <span className="text-[10px] text-slate-400 font-semibold block uppercase tracking-wider">Overall Progress</span>
                <span className="text-lg font-black font-heading text-indigo-400">{completionPercentage}%</span>
              </div>
              <div className="w-24 h-2.5 bg-slate-900 rounded-full overflow-hidden border border-slate-800">
                <div
                  className="h-full bg-gradient-to-r from-indigo-500 via-purple-500 to-emerald-400 transition-all duration-500"
                  style={{ width: `${completionPercentage}%` }}
                />
              </div>
            </div>
          </div>
        </div>

        {/* STEP PROGRESS INDICATOR (ONLY IN EDIT WIZARD MODE) */}
        {isEditMode && (
          <div className="grid grid-cols-5 gap-2 pt-4 border-t border-slate-800/80">
            {[
              { step: 1, title: 'Personal', icon: User, valid: isStep1Valid(), locked: false },
              { step: 2, title: 'Education', icon: GraduationCap, valid: isStep2Valid(), locked: !isStep1Valid() },
              { step: 3, title: 'Skills', icon: Sparkles, valid: isStep3Valid(), locked: !isStep1Valid() || !isStep2Valid() },
              { step: 4, title: 'Projects', icon: FolderGit2, valid: formData.projects.length > 0, locked: !isStep1Valid() || !isStep2Valid() || !isStep3Valid() },
              { step: 5, title: 'Experience', icon: Briefcase, valid: formData.experience.length > 0, locked: !isStep1Valid() || !isStep2Valid() || !isStep3Valid() },
            ].map((item) => {
              const isActive = currentStep === item.step;
              const Icon = item.icon;

              return (
                <button
                  key={item.step}
                  type="button"
                  onClick={() => handleStepClick(item.step)}
                  className={`p-3 rounded-2xl border text-left transition-all flex flex-col justify-between ${
                    isActive
                      ? 'bg-indigo-600/20 border-indigo-500 text-white shadow-lg shadow-indigo-600/10'
                      : item.valid
                      ? 'bg-slate-900/80 border-emerald-500/40 text-slate-300 hover:border-emerald-400'
                      : item.locked
                      ? 'bg-slate-950/40 border-slate-900 text-slate-600 cursor-not-allowed opacity-60'
                      : 'bg-slate-950/80 border-slate-800 text-slate-400 hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className={`w-5 h-5 rounded-full flex items-center justify-center font-bold text-[10px] ${
                      isActive
                        ? 'bg-indigo-600 text-white'
                        : item.valid
                        ? 'bg-emerald-500/20 text-emerald-400'
                        : item.locked
                        ? 'bg-slate-900 text-slate-600'
                        : 'bg-slate-800 text-slate-500'
                    }`}>
                      {item.valid ? <Check className="w-3 h-3 text-emerald-400" /> : item.locked ? <Lock className="w-3 h-3 text-slate-600" /> : item.step}
                    </span>
                    <Icon className={`w-4 h-4 hidden sm:block ${isActive ? 'text-indigo-400' : item.valid ? 'text-emerald-400' : 'text-slate-600'}`} />
                  </div>
                  <span className="text-xs font-semibold truncate">{item.title}</span>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* MESSAGES & NOTICES */}
      {stepError && (
        <div className="p-4 bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs md:text-sm rounded-2xl flex items-center gap-2 animate-pulse">
          <AlertCircle className="w-5 h-5 text-amber-400 flex-shrink-0" />
          <span>{stepError}</span>
        </div>
      )}

      {error && (
        <div className="p-4 bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs md:text-sm rounded-2xl flex items-center gap-2">
          <AlertCircle className="w-5 h-5 text-rose-400 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {message && (
        <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 text-xs md:text-sm rounded-2xl flex items-center gap-2">
          <CheckCircle2 className="w-5 h-5 text-emerald-400 flex-shrink-0" />
          <span>{message}</span>
        </div>
      )}

      {/* ========================================================================= */}
      {/* VIEW MODE OVERVIEW (When Profile Complete & Edit Mode Inactive) */}
      {/* ========================================================================= */}
      {!isEditMode && profileCompleted && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-6"
        >
          {/* PERSONAL INFO CARD */}
          <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <h2 className="text-lg font-bold font-heading text-white flex items-center gap-2">
                <User className="w-5 h-5 text-indigo-400" />
                Personal Information
              </h2>
              <button
                onClick={() => {
                  setIsEditMode(true);
                  setCurrentStep(1);
                }}
                className="text-xs font-semibold text-indigo-400 hover:text-indigo-300 flex items-center gap-1"
              >
                <Edit3 className="w-3.5 h-3.5" />
                <span>Edit Details</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-xs">
              <div className="space-y-1">
                <span className="text-slate-500 flex items-center gap-1"><User className="w-3.5 h-3.5" /> Full Name</span>
                <p className="text-sm font-semibold text-white">{formData.name}</p>
              </div>

              <div className="space-y-1">
                <span className="text-slate-500 flex items-center gap-1"><Mail className="w-3.5 h-3.5" /> Email Address</span>
                <p className="text-sm font-semibold text-white">{formData.email}</p>
              </div>

              <div className="space-y-1">
                <span className="text-slate-500 flex items-center gap-1"><Phone className="w-3.5 h-3.5" /> Phone Number</span>
                <p className="text-sm font-semibold text-white">{formData.phone}</p>
              </div>

              <div className="space-y-1">
                <span className="text-slate-500 flex items-center gap-1"><MapPin className="w-3.5 h-3.5" /> Location</span>
                <p className="text-sm font-semibold text-white">{formData.city}, {formData.state}, {formData.country}</p>
              </div>

              <div className="space-y-1">
                <span className="text-slate-500 flex items-center gap-1"><Calendar className="w-3.5 h-3.5" /> Date of Birth</span>
                <p className="text-sm font-semibold text-white">{formData.date_of_birth || 'Not specified'}</p>
              </div>

              <div className="space-y-1">
                <span className="text-slate-500 flex items-center gap-1"><User className="w-3.5 h-3.5" /> Gender</span>
                <p className="text-sm font-semibold text-white">{formData.gender || 'Not specified'}</p>
              </div>
            </div>

            {/* PREFERRED CAREER DOMAINS SUMMARY */}
            <div className="pt-4 border-t border-slate-800/80 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                  <Compass className="w-3.5 h-3.5 text-indigo-400" />
                  Target Career Domains
                </span>
                <button
                  onClick={() => {
                    setIsEditMode(true);
                    setCurrentStep(1);
                  }}
                  className="text-[11px] text-indigo-400 hover:text-indigo-300 font-semibold flex items-center gap-1"
                >
                  <Edit3 className="w-3 h-3" />
                  <span>Update Domains</span>
                </button>
              </div>

              {formData.preferred_domains && formData.preferred_domains.length > 0 ? (
                <div className="flex flex-wrap gap-2 pt-1">
                  {formData.preferred_domains.map((dom) => (
                    <span
                      key={dom}
                      className="px-3 py-1 text-xs font-semibold bg-indigo-500/15 text-indigo-300 border border-indigo-500/30 rounded-xl flex items-center gap-1.5 shadow-sm"
                    >
                      <Sparkles className="w-3 h-3 text-indigo-400" />
                      <span>{dom}</span>
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500 italic">
                  No domain preferences selected. Recommendations active across all career domains (General Discovery).
                </p>
              )}
            </div>

            {/* LINKS & PREFERENCES */}
            <div className="pt-4 border-t border-slate-800/80 flex flex-wrap gap-4 text-xs">
              {formData.linkedin_url && (
                <a href={formData.linkedin_url} target="_blank" rel="noopener noreferrer" className="px-3 py-1.5 bg-slate-900 border border-slate-800 rounded-xl text-slate-300 hover:text-indigo-400 flex items-center gap-1.5">
                  <ExternalLink className="w-3.5 h-3.5 text-indigo-400" />
                  <span>LinkedIn Profile</span>
                </a>
              )}
              {formData.github_url && (
                <a href={formData.github_url} target="_blank" rel="noopener noreferrer" className="px-3 py-1.5 bg-slate-900 border border-slate-800 rounded-xl text-slate-300 hover:text-indigo-400 flex items-center gap-1.5">
                  <ExternalLink className="w-3.5 h-3.5 text-indigo-400" />
                  <span>GitHub Profile</span>
                </a>
              )}
              {formData.portfolio_url && (
                <a href={formData.portfolio_url} target="_blank" rel="noopener noreferrer" className="px-3 py-1.5 bg-slate-900 border border-slate-800 rounded-xl text-slate-300 hover:text-indigo-400 flex items-center gap-1.5">
                  <Globe className="w-3.5 h-3.5 text-indigo-400" />
                  <span>Portfolio Website</span>
                </a>
              )}
            </div>
          </div>

          {/* EDUCATION SUMMARY CARD */}
          <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <h2 className="text-lg font-bold font-heading text-white flex items-center gap-2">
                <GraduationCap className="w-5 h-5 text-purple-400" />
                Education Background
              </h2>
              <button
                onClick={() => {
                  setIsEditMode(true);
                  setCurrentStep(2);
                }}
                className="text-xs font-semibold text-purple-400 hover:text-purple-300 flex items-center gap-1"
              >
                <Edit3 className="w-3.5 h-3.5" />
                <span>Edit Education</span>
              </button>
            </div>

            <div className="space-y-3">
              {formData.education.map((edu, i) => (
                <div key={i} className="p-4 bg-slate-950/80 border border-slate-800 rounded-2xl flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-bold text-white">{edu.degree} in {edu.branch}</h3>
                    <p className="text-xs text-slate-400 flex items-center gap-1 mt-0.5">
                      <Building2 className="w-3.5 h-3.5 text-slate-500" />
                      {edu.college}
                    </p>
                  </div>
                  <span className="px-3 py-1 bg-purple-500/10 text-purple-300 border border-purple-500/20 text-xs rounded-xl w-fit font-semibold">
                    Class of {edu.graduation_year}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* TECHNICAL SKILLS SUMMARY CARD */}
          <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <h2 className="text-lg font-bold font-heading text-white flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-amber-400" />
                Technical & Professional Skills ({formData.skills.length})
              </h2>
              <button
                onClick={() => {
                  setIsEditMode(true);
                  setCurrentStep(3);
                }}
                className="text-xs font-semibold text-amber-400 hover:text-amber-300 flex items-center gap-1"
              >
                <Edit3 className="w-3.5 h-3.5" />
                <span>Edit Skills</span>
              </button>
            </div>

            <div className="flex flex-wrap gap-2">
              {formData.skills.map((skill) => (
                <span
                  key={skill}
                  className="px-3.5 py-1.5 text-xs font-semibold bg-indigo-500/10 text-indigo-300 border border-indigo-500/30 rounded-xl"
                >
                  {skill}
                </span>
              ))}
            </div>
          </div>

          {/* PROJECTS & EXPERIENCE SUMMARY CARD */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* PROJECTS */}
            <div className="glass-card p-6 rounded-3xl border border-slate-800 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <FolderGit2 className="w-4 h-4 text-emerald-400" />
                  Projects ({formData.projects.length})
                </h3>
                <button
                  onClick={() => {
                    setIsEditMode(true);
                    setCurrentStep(4);
                  }}
                  className="text-xs text-emerald-400 hover:text-emerald-300 font-semibold"
                >
                  Edit
                </button>
              </div>

              {formData.projects.length === 0 ? (
                <p className="text-xs text-slate-500 italic">No projects listed yet.</p>
              ) : (
                <div className="space-y-3">
                  {formData.projects.map((proj, i) => (
                    <div key={i} className="p-3 bg-slate-950/80 border border-slate-800 rounded-xl space-y-1 text-xs">
                      <strong className="text-slate-200 block text-sm">{proj.title}</strong>
                      <p className="text-slate-400">{proj.description}</p>
                      <div className="flex flex-wrap gap-1 pt-1">
                        {proj.technologies?.map((tech) => (
                          <span key={tech} className="px-2 py-0.5 text-[10px] bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 rounded">
                            {tech}
                          </span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* EXPERIENCE */}
            <div className="glass-card p-6 rounded-3xl border border-slate-800 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <Briefcase className="w-4 h-4 text-indigo-400" />
                  Experience ({formData.experience.length})
                </h3>
                <button
                  onClick={() => {
                    setIsEditMode(true);
                    setCurrentStep(5);
                  }}
                  className="text-xs text-indigo-400 hover:text-indigo-300 font-semibold"
                >
                  Edit
                </button>
              </div>

              {formData.experience.length === 0 ? (
                <p className="text-xs text-slate-500 italic">No work/internship experience listed yet.</p>
              ) : (
                <div className="space-y-3">
                  {formData.experience.map((exp, i) => (
                    <div key={i} className="p-3 bg-slate-950/80 border border-slate-800 rounded-xl space-y-1 text-xs">
                      <strong className="text-slate-200 block text-sm">{exp.role} @ {exp.company}</strong>
                      <span className="text-[10px] text-slate-500 block">{exp.duration}</span>
                      <p className="text-slate-400">{exp.description}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </motion.div>
      )}

      {/* ========================================================================= */}
      {/* EDIT MODE WIZARD (Active when profile incomplete OR Edit Profile clicked) */}
      {/* ========================================================================= */}
      {isEditMode && (
        <>
          {/* STEP 1: PERSONAL INFORMATION */}
          {currentStep === 1 && (
            <motion.form
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              onSubmit={handleStep1Submit}
              className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6"
            >
              <div className="border-b border-slate-800 pb-4">
                <h2 className="text-lg font-bold font-heading text-white flex items-center gap-2">
                  <User className="w-5 h-5 text-indigo-400" />
                  Step 1: Personal Information (Required)
                </h2>
                <p className="text-xs text-slate-400 mt-1">
                  Verify your contact details and location to compute localized internship recommendations.
                </p>
              </div>

              <div className="space-y-4">
                <span className="text-xs font-bold text-indigo-400 uppercase tracking-wider block">
                  Required Personal Details
                </span>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Full Name *</label>
                    <input
                      type="text"
                      value={formData.name || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, name: e.target.value }))}
                      required
                      placeholder="Rahul Sharma"
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Email Address *</label>
                    <input
                      type="email"
                      value={formData.email || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, email: e.target.value }))}
                      required
                      placeholder="rahul@example.com"
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Phone Number *</label>
                    <input
                      type="text"
                      value={formData.phone || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, phone: e.target.value }))}
                      required
                      placeholder="9876543210"
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">City *</label>
                    <input
                      type="text"
                      value={formData.city || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, city: e.target.value }))}
                      required
                      placeholder="Bengaluru"
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">State *</label>
                    <input
                      type="text"
                      value={formData.state || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, state: e.target.value }))}
                      required
                      placeholder="Karnataka"
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Country *</label>
                    <input
                      type="text"
                      value={formData.country || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, country: e.target.value }))}
                      required
                      placeholder="India"
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                </div>
              </div>

              {/* OPTIONAL DETAILS & SOCIAL PROFILES */}
              <div className="space-y-4 pt-4 border-t border-slate-800">
                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">
                  Optional Demographics & Online Profiles
                </span>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Date of Birth (Optional)</label>
                    <input
                      type="date"
                      value={formData.date_of_birth || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, date_of_birth: e.target.value }))}
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Gender (Optional)</label>
                    <select
                      value={formData.gender || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, gender: e.target.value }))}
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    >
                      <option value="">Select Gender</option>
                      <option value="Male">Male</option>
                      <option value="Female">Female</option>
                      <option value="Other">Other</option>
                      <option value="Prefer not to say">Prefer not to say</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">LinkedIn URL (Optional)</label>
                    <input
                      type="url"
                      value={formData.linkedin_url || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, linkedin_url: e.target.value }))}
                      placeholder="https://linkedin.com/in/username"
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">GitHub URL (Optional)</label>
                    <input
                      type="url"
                      value={formData.github_url || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, github_url: e.target.value }))}
                      placeholder="https://github.com/username"
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Portfolio Website (Optional)</label>
                    <input
                      type="url"
                      value={formData.portfolio_url || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, portfolio_url: e.target.value }))}
                      placeholder="https://myportfolio.dev"
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Preferred Internship Mode (Optional)</label>
                    <select
                      value={formData.preferred_internship_type || 'Hybrid'}
                      onChange={(e) => setFormData((prev) => ({ ...prev, preferred_internship_type: e.target.value }))}
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    >
                      <option value="Hybrid">Hybrid</option>
                      <option value="Remote">Remote</option>
                      <option value="On-site">On-site</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Preferred Internship City (Optional)</label>
                    <input
                      type="text"
                      value={formData.preferred_internship_location || ''}
                      onChange={(e) => setFormData((prev) => ({ ...prev, preferred_internship_location: e.target.value }))}
                      placeholder="e.g. Bengaluru, Hyderabad, Remote"
                      className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                </div>

                {/* TARGET CAREER DOMAIN MULTI-SELECT CONTROL */}
                <div className="space-y-3 pt-4 border-t border-slate-800">
                  <div className="flex items-center justify-between">
                    <div>
                      <label className="text-xs font-bold text-indigo-400 uppercase tracking-wider flex items-center gap-1.5">
                        <Compass className="w-4 h-4 text-indigo-400" />
                        <span>Preferred Career Domain(s)</span>
                      </label>
                      <p className="text-[11px] text-slate-400 mt-0.5">
                        Select one or multiple career domains to personalize your internship recommendations and matching algorithms.
                      </p>
                    </div>
                    {formData.preferred_domains && formData.preferred_domains.length > 0 && (
                      <button
                        type="button"
                        onClick={clearAllDomains}
                        className="text-[11px] text-slate-500 hover:text-rose-400 font-semibold"
                      >
                        Clear All
                      </button>
                    )}
                  </div>

                  {/* ACTIVE SELECTED DOMAINS CHIPS */}
                  <div className="space-y-1.5">
                    <span className="text-[11px] font-semibold text-slate-400 block">Selected Domains ({formData.preferred_domains?.length || 0}):</span>
                    {formData.preferred_domains && formData.preferred_domains.length > 0 ? (
                      <div className="flex flex-wrap gap-2">
                        {formData.preferred_domains.map((dom) => (
                          <span
                            key={dom}
                            className="px-3 py-1.5 text-xs font-semibold bg-indigo-500/20 text-indigo-200 border border-indigo-500/40 rounded-xl flex items-center gap-2 shadow-sm"
                          >
                            <span>{dom}</span>
                            <button
                              type="button"
                              onClick={() => removeDomain(dom)}
                              className="text-indigo-400 hover:text-rose-400 font-bold text-sm leading-none"
                              aria-label={`Remove ${dom}`}
                            >
                              ×
                            </button>
                          </span>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-500 italic bg-slate-950/60 p-2.5 rounded-xl border border-slate-800/80">
                        No domains selected. Recommendations will be broad across all categories (General Discovery).
                      </p>
                    )}
                  </div>

                  {/* SEARCHABLE MULTI-SELECT DROPDOWN */}
                  <div className="relative space-y-2">
                    <div className="flex gap-2">
                      <div className="relative flex-1">
                        <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
                        <input
                          type="text"
                          value={domainSearch}
                          onChange={(e) => {
                            setDomainSearch(e.target.value);
                            if (!domainDropdownOpen) setDomainDropdownOpen(true);
                          }}
                          onFocus={() => setDomainDropdownOpen(true)}
                          placeholder="Search career domains (e.g. Web Development, AI/ML, Cloud, Data Science)..."
                          className="w-full pl-10 pr-4 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
                        />
                      </div>
                      <button
                        type="button"
                        onClick={() => setDomainDropdownOpen((prev) => !prev)}
                        className="px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-300 text-xs font-semibold rounded-xl border border-slate-700 flex items-center gap-1.5"
                      >
                        <span>Browse</span>
                        <ChevronDown className={`w-3.5 h-3.5 transition-transform ${domainDropdownOpen ? 'rotate-180' : ''}`} />
                      </button>
                    </div>

                    {/* DROPDOWN MENU */}
                    {domainDropdownOpen && (
                      <div className="p-3 bg-slate-950/95 backdrop-blur-md border border-slate-700 rounded-2xl shadow-2xl max-h-60 overflow-y-auto space-y-1.5 z-20">
                        {(() => {
                          const query = domainSearch.toLowerCase().trim();
                          const filtered = availableDomains.filter(
                            (opt) =>
                              opt.name.toLowerCase().includes(query) ||
                              (opt.display_name && opt.display_name.toLowerCase().includes(query)) ||
                              (opt.category && opt.category.toLowerCase().includes(query)) ||
                              (opt.parent_domain && opt.parent_domain.toLowerCase().includes(query))
                          );

                          if (filtered.length === 0) {
                            return (
                              <p className="text-xs text-slate-500 p-2 text-center">
                                No matching domains found for "{domainSearch}".
                              </p>
                            );
                          }

                          return filtered.map((opt) => {
                            const isSelected = formData.preferred_domains?.includes(opt.name);
                            return (
                              <button
                                key={opt.id}
                                type="button"
                                onClick={() => toggleDomain(opt.name)}
                                className={`w-full px-3 py-2 rounded-xl text-left text-xs transition-all flex items-center justify-between ${
                                  isSelected
                                    ? 'bg-indigo-600/25 border border-indigo-500/50 text-white font-semibold'
                                    : 'hover:bg-slate-900 text-slate-300 border border-transparent'
                                }`}
                              >
                                <div className="flex flex-col">
                                  <span className="font-semibold text-slate-100">{opt.display_name || opt.name}</span>
                                  {opt.category && (
                                    <span className="text-[10px] text-slate-400">
                                      {opt.category} {opt.parent_domain ? `• ${opt.parent_domain}` : ''}
                                    </span>
                                  )}
                                </div>
                                <span className={`text-xs px-2 py-0.5 rounded-lg font-bold ${
                                  isSelected ? 'bg-indigo-600 text-white' : 'text-slate-500 bg-slate-900'
                                }`}>
                                  {isSelected ? '✓ Added' : '+ Add'}
                                </span>
                              </button>
                            );
                          });
                        })()}
                      </div>
                    )}
                  </div>

                  {/* POPULAR TAXONOMY DOMAIN SUGGESTIONS */}
                  {availableDomains.length > 0 && (
                    <div className="space-y-1.5 pt-1">
                      <span className="text-[10px] uppercase tracking-wider font-semibold text-slate-500 block">
                        Quick Suggestions (Click to toggle):
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {availableDomains.slice(0, 10).map((opt) => {
                          const isSelected = formData.preferred_domains?.includes(opt.name);
                          return (
                            <button
                              key={opt.id}
                              type="button"
                              onClick={() => toggleDomain(opt.name)}
                              className={`px-2.5 py-1 text-[11px] rounded-lg transition-all border ${
                                isSelected
                                  ? 'bg-indigo-600 text-white border-indigo-500 font-semibold shadow-sm'
                                  : 'bg-slate-900/80 hover:bg-slate-800 text-slate-300 border-slate-700 hover:text-indigo-300'
                              }`}
                            >
                              {isSelected ? '✓ ' : '+ '}
                              {opt.name}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* ACTION BUTTON */}
              <div className="flex items-center justify-between pt-4 border-t border-slate-800">
                {profileCompleted && (
                  <button
                    type="button"
                    onClick={handleCancelEdit}
                    className="px-6 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-300 font-semibold text-xs rounded-xl border border-slate-800 transition-all flex items-center gap-1.5"
                  >
                    <X className="w-4 h-4" />
                    <span>Cancel</span>
                  </button>
                )}

                <button
                  type="submit"
                  disabled={saving}
                  className="ml-auto px-8 py-3 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center gap-2"
                >
                  <Check className="w-4 h-4" />
                  <span>{saving ? 'Saving...' : (profileCompleted ? 'Save Details' : 'Continue to Education')}</span>
                </button>
              </div>
            </motion.form>
          )}

          {/* STEP 2: EDUCATION & RESUME UPLOAD */}
          {currentStep === 2 && (
            <motion.form
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              onSubmit={handleStep2Submit}
              className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6"
            >
              <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                <div>
                  <h2 className="text-lg font-bold font-heading text-white flex items-center gap-2">
                    <GraduationCap className="w-5 h-5 text-purple-400" />
                    Step 2: Education Background (Required)
                  </h2>
                  <p className="text-xs text-slate-400 mt-1">
                    Add your degree, college, and graduation year details, or upload your resume to pre-fill automatically.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() =>
                    setFormData((prev) => ({
                      ...prev,
                      education: [
                        ...prev.education,
                        { degree: 'B.Tech', branch: 'Computer Science and Engineering', college: '', graduation_year: 2026 },
                      ],
                    }))
                  }
                  className="px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-xl border border-slate-700 flex items-center gap-1.5"
                >
                  <Plus className="w-4 h-4 text-purple-400" />
                  <span>Add Education</span>
                </button>
              </div>

              {/* RESUME UPLOAD AUTO-FILL CARD */}
              <div className="p-5 bg-gradient-to-r from-purple-950/30 via-slate-900 to-indigo-950/30 border border-purple-500/30 rounded-2xl space-y-3">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <h3 className="text-xs font-bold text-purple-300 uppercase tracking-wider flex items-center gap-1.5">
                      <FileText className="w-4 h-4 text-purple-400" />
                      <span>Resume / CV Auto-Fill (Optional)</span>
                    </h3>
                    <p className="text-xs text-slate-400 mt-1">
                      Upload your resume to automatically extract education, skills, projects, and experience into your profile.
                    </p>
                  </div>
                  <label className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold rounded-xl cursor-pointer shadow-lg shadow-purple-600/20 transition-all flex items-center gap-1.5 whitespace-nowrap">
                    <Upload className="w-4 h-4" />
                    <span>{resumeUploading ? 'Parsing Resume...' : 'Choose Resume'}</span>
                    <input
                      type="file"
                      accept=".pdf,.docx"
                      onChange={handleResumeUpload}
                      disabled={resumeUploading}
                      className="hidden"
                    />
                  </label>
                </div>

                {resumeSuccess && (
                  <p className="text-xs text-emerald-400 flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>{resumeSuccess}</span>
                  </p>
                )}

                {resumeError && (
                  <p className="text-xs text-rose-400 flex items-center gap-1">
                    <AlertCircle className="w-3.5 h-3.5" />
                    <span>{resumeError}</span>
                  </p>
                )}
              </div>

              {/* EDUCATION ENTRIES LIST */}
              <div className="space-y-4">
                {formData.education.map((edu, idx) => (
                  <div key={idx} className="p-4 bg-slate-950/80 border border-slate-800 rounded-2xl space-y-4 relative">
                    {formData.education.length > 1 && (
                      <button
                        type="button"
                        onClick={() =>
                          setFormData((prev) => ({
                            ...prev,
                            education: prev.education.filter((_, i) => i !== idx),
                          }))
                        }
                        className="absolute top-4 right-4 text-slate-500 hover:text-rose-400"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}

                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                      <div>
                        <label className="block text-xs font-semibold text-slate-300 mb-1">Degree *</label>
                        <input
                          type="text"
                          value={edu.degree || ''}
                          onChange={(e) => {
                            const val = e.target.value;
                            setFormData((prev) => ({
                              ...prev,
                              education: prev.education.map((item, i) =>
                                i === idx ? { ...item, degree: val } : item
                              ),
                            }));
                          }}
                          required
                          placeholder="e.g. B.Tech"
                          className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-purple-500"
                        />
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-slate-300 mb-1">Branch / Major *</label>
                        <input
                          type="text"
                          value={edu.branch || ''}
                          onChange={(e) => {
                            const val = e.target.value;
                            setFormData((prev) => ({
                              ...prev,
                              education: prev.education.map((item, i) =>
                                i === idx ? { ...item, branch: val } : item
                              ),
                            }));
                          }}
                          required
                          placeholder="e.g. Computer Science and Engineering"
                          className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-purple-500"
                        />
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-slate-300 mb-1">College / University *</label>
                        <input
                          type="text"
                          value={edu.college || ''}
                          onChange={(e) => {
                            const val = e.target.value;
                            setFormData((prev) => ({
                              ...prev,
                              education: prev.education.map((item, i) =>
                                i === idx ? { ...item, college: val } : item
                              ),
                            }));
                          }}
                          required
                          placeholder="e.g. GMR Institute of Technology"
                          className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-purple-500"
                        />
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-slate-300 mb-1">Graduation Year *</label>
                        <input
                          type="number"
                          value={edu.graduation_year || 2026}
                          onChange={(e) => {
                            const val = parseInt(e.target.value) || 2026;
                            setFormData((prev) => ({
                              ...prev,
                              education: prev.education.map((item, i) =>
                                i === idx ? { ...item, graduation_year: val } : item
                              ),
                            }));
                          }}
                          required
                          className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-purple-500"
                        />
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              {/* BUTTONS */}
              <div className="flex items-center justify-between pt-4 border-t border-slate-800">
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => handleStepClick(1)}
                    className="px-5 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-300 font-semibold text-xs rounded-xl border border-slate-800 flex items-center gap-2 cursor-pointer"
                  >
                    <ArrowLeft className="w-4 h-4" />
                    <span>Back</span>
                  </button>
                  {profileCompleted && (
                    <button
                      type="button"
                      onClick={handleCancelEdit}
                      className="px-4 py-2.5 bg-slate-800/80 hover:bg-slate-800 text-slate-400 hover:text-slate-200 font-semibold text-xs rounded-xl border border-slate-700/60 flex items-center gap-1.5 cursor-pointer"
                    >
                      <X className="w-3.5 h-3.5" />
                      <span>Cancel</span>
                    </button>
                  )}
                </div>

                <button
                  type="submit"
                  disabled={saving}
                  className="px-8 py-3 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-purple-600/25 transition-all flex items-center gap-2"
                >
                  {profileCompleted ? <Check className="w-4 h-4" /> : <ArrowRight className="w-4 h-4" />}
                  <span>{saving ? 'Saving...' : (profileCompleted ? 'Save Details' : 'Continue to Skills')}</span>
                </button>
              </div>
            </motion.form>
          )}

          {/* STEP 3: TECHNICAL & PROFESSIONAL SKILLS */}
          {currentStep === 3 && (
            <motion.form
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              onSubmit={handleStep3Submit}
              className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6"
            >
              <div className="border-b border-slate-800 pb-4">
                <h2 className="text-lg font-bold font-heading text-white flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-amber-400" />
                  Step 3: Technical & Professional Skills (Required)
                </h2>
                <p className="text-xs text-slate-400 mt-1">
                  Add your technical skills and competencies. At least one skill is required for algorithmic readiness calculations.
                </p>
              </div>

              {/* SKILL ENTRY FIELD */}
              <div className="space-y-3">
                <label className="block text-xs font-semibold text-slate-300">
                  Enter Custom Skill Name
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={newSkill}
                    onChange={(e) => setNewSkill(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault();
                        addSkill(newSkill);
                      }
                    }}
                    placeholder="Enter a skill (e.g. Python, TensorFlow, SQL)..."
                    className="flex-1 px-4 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-amber-500"
                  />
                  <button
                    type="button"
                    onClick={() => addSkill(newSkill)}
                    className="px-5 py-2.5 bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold rounded-xl flex items-center gap-1 shadow-lg shadow-amber-600/20"
                  >
                    <Plus className="w-4 h-4" />
                    <span>Add Skill</span>
                  </button>
                </div>
              </div>

              {/* SUGGESTED COMMON SKILLS */}
              <div className="space-y-2 pt-2">
                <span className="text-[11px] font-semibold text-slate-400 block">Suggested Popular Skills (Click to add):</span>
                <div className="flex flex-wrap gap-1.5">
                  {SUGGESTED_SKILLS.map((s) => {
                    const added = formData.skills.includes(s);
                    return (
                      <button
                        key={s}
                        type="button"
                        onClick={() => addSkill(s)}
                        disabled={added}
                        className={`px-2.5 py-1 text-xs rounded-lg transition-all border ${
                          added
                            ? 'bg-slate-900 border-slate-800 text-slate-600 cursor-not-allowed'
                            : 'bg-slate-900/80 hover:bg-slate-800 text-slate-300 border-slate-700 hover:text-amber-300'
                        }`}
                      >
                        + {s}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* ACTIVE SKILLS CHIPS DISPLAY */}
              <div className="space-y-2 pt-4 border-t border-slate-800">
                <span className="text-xs font-bold text-slate-300 block">Your Added Skills ({formData.skills.length}):</span>
                {formData.skills.length === 0 ? (
                  <p className="text-xs text-slate-500 italic">No skills added yet. Click suggestions above or type custom skills.</p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {formData.skills.map((skill) => (
                      <span
                        key={skill}
                        className="px-3 py-1.5 text-xs font-semibold bg-indigo-500/10 text-indigo-300 border border-indigo-500/30 rounded-xl flex items-center gap-2"
                      >
                        <span>{skill}</span>
                        <button
                          type="button"
                          onClick={() => removeSkill(skill)}
                          className="hover:text-rose-400 text-slate-400 font-bold"
                        >
                          ×
                        </button>
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* BUTTONS */}
              <div className="flex items-center justify-between pt-4 border-t border-slate-800">
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => handleStepClick(2)}
                    className="px-5 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-300 font-semibold text-xs rounded-xl border border-slate-800 flex items-center gap-2 cursor-pointer"
                  >
                    <ArrowLeft className="w-4 h-4" />
                    <span>Back</span>
                  </button>
                  {profileCompleted && (
                    <button
                      type="button"
                      onClick={handleCancelEdit}
                      className="px-4 py-2.5 bg-slate-800/80 hover:bg-slate-800 text-slate-400 hover:text-slate-200 font-semibold text-xs rounded-xl border border-slate-700/60 flex items-center gap-1.5 cursor-pointer"
                    >
                      <X className="w-3.5 h-3.5" />
                      <span>Cancel</span>
                    </button>
                  )}
                </div>

                <button
                  type="submit"
                  disabled={saving}
                  className="px-8 py-3 bg-gradient-to-r from-amber-600 to-indigo-600 hover:from-amber-500 hover:to-indigo-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-amber-600/20 transition-all flex items-center gap-2"
                >
                  {profileCompleted ? <Check className="w-4 h-4" /> : <ArrowRight className="w-4 h-4" />}
                  <span>{saving ? 'Saving...' : (profileCompleted ? 'Save Details' : 'Continue to Projects')}</span>
                </button>
              </div>
            </motion.form>
          )}

          {/* STEP 4: PROJECTS (OPTIONAL) */}
          {currentStep === 4 && (
            <motion.div
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6"
            >
              <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                <div>
                  <h2 className="text-lg font-bold font-heading text-white flex items-center gap-2">
                    <FolderGit2 className="w-5 h-5 text-emerald-400" />
                    Step 4: Completed Projects (Optional)
                  </h2>
                  <p className="text-xs text-slate-400 mt-1">
                    Add hands-on academic or personal projects. This step is optional and can be skipped.
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() =>
                    setFormData((prev) => ({
                      ...prev,
                      projects: [
                        ...prev.projects,
                        { title: '', description: '', technologies: ['Python'], project_url: '' },
                      ],
                    }))
                  }
                  className="px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-xl border border-slate-700 flex items-center gap-1.5"
                >
                  <Plus className="w-4 h-4 text-emerald-400" />
                  <span>Add Project</span>
                </button>
              </div>

              {/* PROJECTS LIST */}
              <div className="space-y-4">
                {formData.projects.length === 0 ? (
                  <div className="p-6 bg-slate-950/60 border border-slate-800 rounded-2xl text-center text-xs text-slate-500">
                    No projects added yet. Click "+ Add Project" or click Continue to skip.
                  </div>
                ) : (
                  formData.projects.map((proj, idx) => (
                    <div key={idx} className="p-4 bg-slate-950/80 border border-slate-800 rounded-2xl space-y-4 relative">
                      <button
                        type="button"
                        onClick={() =>
                          setFormData((prev) => ({
                            ...prev,
                            projects: prev.projects.filter((_, i) => i !== idx),
                          }))
                        }
                        className="absolute top-4 right-4 text-slate-500 hover:text-rose-400"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>

                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <label className="block text-xs font-semibold text-slate-300 mb-1">Project Title</label>
                          <input
                            type="text"
                            value={proj.title || ''}
                            onChange={(e) => {
                              const val = e.target.value;
                              setFormData((prev) => ({
                                ...prev,
                                projects: prev.projects.map((item, i) =>
                                  i === idx ? { ...item, title: val } : item
                                ),
                              }));
                            }}
                            placeholder="e.g. AI Image Classifier"
                            className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-emerald-500"
                          />
                        </div>

                        <div>
                          <label className="block text-xs font-semibold text-slate-300 mb-1">Technologies Used (comma separated)</label>
                          <input
                            type="text"
                            value={proj.technologies ? proj.technologies.join(', ') : ''}
                            onChange={(e) => {
                              const valList = e.target.value.split(',').map((s) => s.trim()).filter(Boolean);
                              setFormData((prev) => ({
                                ...prev,
                                projects: prev.projects.map((item, i) =>
                                  i === idx ? { ...item, technologies: valList } : item
                                ),
                              }));
                            }}
                            placeholder="Python, TensorFlow, OpenCV"
                            className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-emerald-500"
                          />
                        </div>
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-slate-300 mb-1">Description</label>
                        <textarea
                          rows={2}
                          value={proj.description || ''}
                          onChange={(e) => {
                            const val = e.target.value;
                            setFormData((prev) => ({
                              ...prev,
                              projects: prev.projects.map((item, i) =>
                                i === idx ? { ...item, description: val } : item
                              ),
                            }));
                          }}
                          placeholder="Brief summary of work done and results achieved..."
                          className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-emerald-500"
                        />
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-slate-300 mb-1">Project / GitHub URL (Optional)</label>
                        <input
                          type="url"
                          value={proj.project_url || ''}
                          onChange={(e) => {
                            const val = e.target.value;
                            setFormData((prev) => ({
                              ...prev,
                              projects: prev.projects.map((item, i) =>
                                i === idx ? { ...item, project_url: val } : item
                              ),
                            }));
                          }}
                          placeholder="https://github.com/username/project"
                          className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-emerald-500"
                        />
                      </div>
                    </div>
                  ))
                )}
              </div>

              {/* BUTTONS */}
              <div className="flex items-center justify-between pt-4 border-t border-slate-800">
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => handleStepClick(3)}
                    className="px-5 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-300 font-semibold text-xs rounded-xl border border-slate-800 flex items-center gap-2 cursor-pointer"
                  >
                    <ArrowLeft className="w-4 h-4" />
                    <span>Back</span>
                  </button>
                  {profileCompleted && (
                    <button
                      type="button"
                      onClick={handleCancelEdit}
                      className="px-4 py-2.5 bg-slate-800/80 hover:bg-slate-800 text-slate-400 hover:text-slate-200 font-semibold text-xs rounded-xl border border-slate-700/60 flex items-center gap-1.5 cursor-pointer"
                    >
                      <X className="w-3.5 h-3.5" />
                      <span>Cancel</span>
                    </button>
                  )}
                </div>

                <button
                  type="button"
                  onClick={() => saveCurrentProgress(profileCompleted ? undefined : 5)}
                  disabled={saving}
                  className="px-8 py-3 bg-gradient-to-r from-emerald-600 to-indigo-600 hover:from-emerald-500 hover:to-indigo-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-emerald-600/20 transition-all flex items-center gap-2"
                >
                  {profileCompleted ? <Check className="w-4 h-4" /> : <ArrowRight className="w-4 h-4" />}
                  <span>{saving ? 'Saving...' : (profileCompleted ? 'Save Details' : 'Continue to Experience')}</span>
                </button>
              </div>
            </motion.div>
          )}

          {/* STEP 5: EXPERIENCE & SUMMARY COMPLETION */}
          {currentStep === 5 && (
            <motion.div
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6"
            >
              <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                <div>
                  <h2 className="text-lg font-bold font-heading text-white flex items-center gap-2">
                    <Briefcase className="w-5 h-5 text-indigo-400" />
                    Step 5: Work & Internship Experience (Optional)
                  </h2>
                  <p className="text-xs text-slate-400 mt-1">
                    Add prior internship or work experience if any. This step is optional.
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() =>
                    setFormData((prev) => ({
                      ...prev,
                      experience: [
                        ...prev.experience,
                        { role: '', company: '', duration: '2 months', description: '', technologies: ['Python'] },
                      ],
                    }))
                  }
                  className="px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 rounded-xl border border-slate-700 flex items-center gap-1.5"
                >
                  <Plus className="w-4 h-4 text-indigo-400" />
                  <span>Add Experience</span>
                </button>
              </div>

              {/* EXPERIENCE LIST */}
              <div className="space-y-4">
                {formData.experience.length === 0 ? (
                  <div className="p-6 bg-slate-950/60 border border-slate-800 rounded-2xl text-center text-xs text-slate-500">
                    No experience added yet. Click "+ Add Experience" or review summary below to complete profile.
                  </div>
                ) : (
                  formData.experience.map((exp, idx) => (
                    <div key={idx} className="p-4 bg-slate-950/80 border border-slate-800 rounded-2xl space-y-4 relative">
                      <button
                        type="button"
                        onClick={() =>
                          setFormData((prev) => ({
                            ...prev,
                            experience: prev.experience.filter((_, i) => i !== idx),
                          }))
                        }
                        className="absolute top-4 right-4 text-slate-500 hover:text-rose-400"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>

                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                        <div>
                          <label className="block text-xs font-semibold text-slate-300 mb-1">Role Title</label>
                          <input
                            type="text"
                            value={exp.role || ''}
                            onChange={(e) => {
                              const val = e.target.value;
                              setFormData((prev) => ({
                                ...prev,
                                experience: prev.experience.map((item, i) =>
                                  i === idx ? { ...item, role: val } : item
                                ),
                              }));
                            }}
                            placeholder="e.g. Software Intern"
                            className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                          />
                        </div>

                        <div>
                          <label className="block text-xs font-semibold text-slate-300 mb-1">Company / Organization</label>
                          <input
                            type="text"
                            value={exp.company || ''}
                            onChange={(e) => {
                              const val = e.target.value;
                              setFormData((prev) => ({
                                ...prev,
                                experience: prev.experience.map((item, i) =>
                                  i === idx ? { ...item, company: val } : item
                                ),
                              }));
                            }}
                            placeholder="e.g. ABC Technologies"
                            className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                          />
                        </div>

                        <div>
                          <label className="block text-xs font-semibold text-slate-300 mb-1">Duration</label>
                          <input
                            type="text"
                            value={exp.duration || ''}
                            onChange={(e) => {
                              const val = e.target.value;
                              setFormData((prev) => ({
                                ...prev,
                                experience: prev.experience.map((item, i) =>
                                  i === idx ? { ...item, duration: val } : item
                                ),
                              }));
                            }}
                            placeholder="e.g. 3 months"
                            className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                          />
                        </div>
                      </div>

                      <div>
                        <label className="block text-xs font-semibold text-slate-300 mb-1">Responsibilities & Work Summary</label>
                        <textarea
                          rows={2}
                          value={exp.description || ''}
                          onChange={(e) => {
                            const val = e.target.value;
                            setFormData((prev) => ({
                              ...prev,
                              experience: prev.experience.map((item, i) =>
                                i === idx ? { ...item, description: val } : item
                              ),
                            }));
                          }}
                          className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
                        />
                      </div>
                    </div>
                  ))
                )}
              </div>

              {/* PROFILE SUMMARY REVIEW PANEL */}
              <div className="p-6 bg-slate-950 border border-indigo-500/30 rounded-2xl space-y-4">
                <h3 className="text-sm font-bold font-heading text-white flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  Final Profile Readiness Checklist
                </h3>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
                  <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl flex items-center justify-between">
                    <span>Personal Information</span>
                    <span className={isStep1Valid() ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                      {isStep1Valid() ? '✓ Complete' : 'Incomplete'}
                    </span>
                  </div>

                  <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl flex items-center justify-between">
                    <span>Education Background</span>
                    <span className={isStep2Valid() ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                      {isStep2Valid() ? '✓ Complete' : 'Incomplete'}
                    </span>
                  </div>

                  <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl flex items-center justify-between">
                    <span>Technical Skills ({formData.skills.length})</span>
                    <span className={isStep3Valid() ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                      {isStep3Valid() ? '✓ Complete' : 'Incomplete'}
                    </span>
                  </div>

                  <div className="p-3 bg-slate-900 border border-slate-800 rounded-xl flex items-center justify-between">
                    <span>Projects & Experience</span>
                    <span className="text-indigo-400 font-semibold">Optional</span>
                  </div>
                </div>
              </div>

              {/* BUTTONS */}
              <div className="flex items-center justify-between pt-4 border-t border-slate-800">
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => handleStepClick(4)}
                    className="px-5 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-300 font-semibold text-xs rounded-xl border border-slate-800 flex items-center gap-2 cursor-pointer"
                  >
                    <ArrowLeft className="w-4 h-4" />
                    <span>Back</span>
                  </button>
                  {profileCompleted && (
                    <button
                      type="button"
                      onClick={handleCancelEdit}
                      className="px-4 py-2.5 bg-slate-800/80 hover:bg-slate-800 text-slate-400 hover:text-slate-200 font-semibold text-xs rounded-xl border border-slate-700/60 flex items-center gap-1.5 cursor-pointer"
                    >
                      <X className="w-3.5 h-3.5" />
                      <span>Cancel</span>
                    </button>
                  )}
                </div>

                <button
                  type="button"
                  onClick={() => saveCurrentProgress(undefined, profileCompleted ? false : true)}
                  disabled={saving || !isStep1Valid() || !isStep2Valid() || !isStep3Valid()}
                  className="px-8 py-3.5 bg-gradient-to-r from-emerald-600 via-indigo-600 to-purple-600 hover:from-emerald-500 hover:to-purple-500 disabled:opacity-50 text-white font-semibold text-xs rounded-xl shadow-xl shadow-indigo-600/30 transition-all flex items-center gap-2"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  <span>{saving ? 'Saving...' : (profileCompleted ? 'Save Details' : 'Complete Profile & Open Dashboard')}</span>
                </button>
              </div>
            </motion.div>
          )}
        </>
      )}

      {/* ========================================================================= */}
      {/* ACCOUNT SECURITY & PASSWORD RECOVERY QUESTIONS                            */}
      {/* ========================================================================= */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-indigo-500/20 bg-gradient-to-b from-slate-950 via-indigo-950/10 to-slate-950 space-y-5 shadow-xl shadow-indigo-950/20">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-xs font-semibold">
              <Lock className="w-3.5 h-3.5 text-indigo-400" />
              <span>Password Recovery</span>
            </div>
            <h2 className="text-lg font-bold font-heading text-white flex items-center gap-2">
              Security Question Configuration
            </h2>
            <p className="text-xs text-slate-400 max-w-2xl leading-relaxed">
              If you ever forget your password, you can instantly recover your account by answering this secret question directly in your browser. No email or phone number required.
            </p>
          </div>
        </div>

        {securitySuccessMessage && (
          <div className="p-3.5 bg-emerald-500/10 border border-emerald-500/25 text-emerald-300 rounded-xl text-xs flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 flex-shrink-0 text-emerald-400" />
            <span>{securitySuccessMessage}</span>
          </div>
        )}

        {securityErrorMessage && (
          <div className="p-3.5 bg-rose-500/10 border border-rose-500/25 text-rose-300 rounded-xl text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-400" />
            <span>{securityErrorMessage}</span>
          </div>
        )}

        <form onSubmit={handleSaveSecurityQuestion} className="space-y-4 text-xs">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block font-semibold text-slate-300 mb-1.5">
                Select Your Security Question
              </label>
              <select
                value={selectedSecurityQuestion}
                onChange={(e) => setSelectedSecurityQuestion(e.target.value)}
                className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-slate-100 text-xs focus:outline-none focus:border-indigo-500 transition-colors"
              >
                {securityQuestionsList.map((q) => (
                  <option key={q} value={q} className="bg-slate-900 text-slate-100">
                    {q}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block font-semibold text-slate-300 mb-1.5">
                Secret Answer
              </label>
              <input
                type="text"
                value={securityAnswer}
                onChange={(e) => setSecurityAnswer(e.target.value)}
                placeholder="Type your new secret answer..."
                className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-slate-100 text-xs placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-colors"
              />
              <p className="text-[11px] text-slate-500 mt-1">
                Answers are case-insensitive and hashed securely with bcrypt.
              </p>
            </div>
          </div>

          <div className="flex justify-end pt-1">
            <button
              type="submit"
              disabled={savingSecurityQuestion || !securityAnswer.trim()}
              className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold text-xs rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center gap-2"
            >
              {savingSecurityQuestion ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin text-white" />
                  <span>Saving...</span>
                </>
              ) : (
                <>
                  <Check className="w-4 h-4 text-white" />
                  <span>Update Security Question</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>

      {/* ========================================================================= */}
      {/* DANGER ZONE: PERMANENT ACCOUNT DELETION                                   */}
      {/* ========================================================================= */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-rose-500/20 bg-gradient-to-b from-slate-950 via-rose-950/10 to-slate-950 space-y-4 shadow-xl shadow-rose-950/20">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs font-semibold">
              <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />
              <span>Danger Zone</span>
            </div>
            <h2 className="text-lg font-bold font-heading text-white flex items-center gap-2">
              Delete Account Permanently
            </h2>
            <p className="text-xs text-slate-400 max-w-2xl leading-relaxed">
              Once you delete your account, there is no going back. All of your personal profile details, resume analysis data, skills, career preferences, tracked internship applications, and simulation history will be permanently erased from our database.
            </p>
          </div>

          <div className="flex-shrink-0">
            <button
              type="button"
              id="open-delete-account-modal-btn"
              onClick={handleOpenDeleteModal}
              className="w-full sm:w-auto px-5 py-2.5 bg-rose-600/15 hover:bg-rose-600 text-rose-300 hover:text-white font-semibold text-xs rounded-xl border border-rose-500/40 hover:border-rose-500 transition-all flex items-center justify-center gap-2 shadow-lg shadow-rose-600/10"
            >
              <Trash2 className="w-4 h-4" />
              <span>Delete Account Permanently</span>
            </button>
          </div>
        </div>
      </div>

      {/* ========================================================================= */}
      {/* CONFIRMATION MODAL: PERMANENT DELETION                                    */}
      {/* ========================================================================= */}
      {deleteModalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-account-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md overflow-y-auto"
          onClick={(e) => {
            if (e.target === e.currentTarget) handleCloseDeleteModal();
          }}
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 10 }}
            className="w-full max-w-lg bg-slate-900 border border-rose-500/30 rounded-3xl shadow-2xl shadow-rose-950/40 overflow-hidden relative"
          >
            {/* MODAL HEADER */}
            <div className="p-6 border-b border-slate-800 flex items-start justify-between bg-gradient-to-r from-rose-950/30 to-slate-900">
              <div className="flex items-center gap-3">
                <div className="p-2.5 rounded-2xl bg-rose-500/10 border border-rose-500/30 text-rose-400">
                  <AlertTriangle className="w-6 h-6" />
                </div>
                <div>
                  <h3
                    id="delete-account-modal-title"
                    className="text-lg font-bold font-heading text-white"
                  >
                    Delete Account Permanently?
                  </h3>
                  <p className="text-xs text-rose-300/80 mt-0.5">
                    This action is permanent and cannot be undone.
                  </p>
                </div>
              </div>

              <button
                type="button"
                id="close-delete-modal-btn"
                onClick={handleCloseDeleteModal}
                disabled={deletingAccount}
                className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800 transition-colors disabled:opacity-50"
                aria-label="Close dialog"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* MODAL BODY */}
            <form onSubmit={handleConfirmPermanentDelete}>
              <div className="p-6 space-y-4 text-xs">
                <p className="text-slate-300 leading-relaxed">
                  You are about to permanently delete your account (<strong className="text-white">{user?.email || formData.email}</strong>). All of your associated personal records will be completely removed from the database:
                </p>

                <div className="p-4 bg-slate-950/70 border border-slate-800 rounded-2xl space-y-2 text-slate-300">
                  <div className="flex items-center gap-2 text-rose-400 font-semibold text-[11px] uppercase tracking-wider">
                    <AlertCircle className="w-3.5 h-3.5" />
                    <span>Data that will be permanently deleted:</span>
                  </div>
                  <ul className="list-disc list-inside space-y-1 text-slate-400 text-[11px] pl-1">
                    <li>Profile information, contact details, and location</li>
                    <li>Extracted resume data, skills, and academic qualifications</li>
                    <li>Saved internships and tracked application pipeline records</li>
                    <li>Skill-gap analyses and personalized recommendations history</li>
                    <li>What-If readiness simulations and custom learning mappings</li>
                    <li>Active authentication sessions and account login credentials</li>
                  </ul>
                </div>

                <div className="p-3 bg-amber-500/10 border border-amber-500/20 text-amber-300 rounded-xl text-[11px] flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 flex-shrink-0 text-amber-400" />
                  <span>Shared catalog listings (internships, open projects) will not be deleted, but your personal connection to them will be lost forever.</span>
                </div>

                {deleteError && (
                  <div className="p-3 bg-rose-500/15 border border-rose-500/30 text-rose-300 rounded-xl text-xs flex items-center gap-2">
                    <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-400" />
                    <span>{deleteError}</span>
                  </div>
                )}

                {/* CONFIRMATION INPUT */}
                <div className="space-y-2 pt-2">
                  <label className="block font-semibold text-slate-200">
                    Please type <span className="font-mono text-rose-400 font-bold bg-rose-500/10 px-1.5 py-0.5 rounded border border-rose-500/30">DELETE</span> to confirm:
                  </label>
                  <input
                    type="text"
                    id="delete-account-confirmation-input"
                    value={deleteConfirmationInput}
                    onChange={(e) => {
                      setDeleteConfirmationInput(e.target.value);
                      if (deleteError) setDeleteError(null);
                    }}
                    disabled={deletingAccount}
                    placeholder="Type DELETE to confirm"
                    autoFocus
                    className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-xs text-white placeholder-slate-500 focus:outline-none focus:border-rose-500 focus:ring-1 focus:ring-rose-500 transition-all font-mono"
                  />
                </div>
              </div>

              {/* MODAL ACTIONS */}
              <div className="p-6 border-t border-slate-800 bg-slate-950/60 flex items-center justify-end gap-3">
                <button
                  type="button"
                  id="cancel-delete-account-btn"
                  onClick={handleCloseDeleteModal}
                  disabled={deletingAccount}
                  className="px-5 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-300 font-semibold text-xs rounded-xl border border-slate-700 transition-colors disabled:opacity-50"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  id="confirm-delete-account-btn"
                  disabled={deletingAccount || deleteConfirmationInput.trim() !== 'DELETE'}
                  className="px-5 py-2.5 bg-rose-600 hover:bg-rose-500 disabled:bg-rose-950/60 disabled:text-rose-400/40 disabled:border-rose-900/30 disabled:cursor-not-allowed text-white font-semibold text-xs rounded-xl border border-rose-500 shadow-lg shadow-rose-600/25 transition-all flex items-center gap-2"
                >
                  {deletingAccount ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin text-white" />
                      <span>Permanently Deleting...</span>
                    </>
                  ) : (
                    <>
                      <Trash2 className="w-4 h-4 text-white" />
                      <span>Permanently Delete Account</span>
                    </>
                  )}
                </button>
              </div>
            </form>
          </motion.div>
        </div>
      )}
    </div>
  );
};
