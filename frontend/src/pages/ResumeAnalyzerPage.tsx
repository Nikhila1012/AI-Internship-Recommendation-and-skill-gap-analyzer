import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  UploadCloud,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  Brain,
  GraduationCap,
  FolderGit2,
  Save,
  User,
  ArrowRight,
  Briefcase
} from 'lucide-react';
import { analyzeResume, updateMyProfile } from '../api/students';
import { useProfile } from '../context/ProfileContext';
import { NavigationHeader } from '../components/NavigationHeader';
import type { StudentProfile, StudentProject } from '../types';

export const ResumeAnalyzerPage: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { activeProfile, refreshProfile } = useProfile();

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [analyzing, setAnalyzing] = useState<boolean>(false);
  const [extractedData, setExtractedData] = useState<Partial<StudentProfile> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null);
  const [saving, setSaving] = useState<boolean>(false);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      if (!file.name.toLowerCase().endsWith('.pdf')) {
        setError('Please select a valid PDF file.');
        return;
      }
      setSelectedFile(file);
      setError(null);
      setExtractedData(null);
    }
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    setAnalyzing(true);
    setError(null);
    setSaveSuccess(null);
    try {
      const res = await analyzeResume(selectedFile);
      setExtractedData(res.profile);
    } catch (err: any) {
      setError(err.message || 'Resume parsing failed.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSaveToProfile = async () => {
    if (!extractedData) return;
    setSaving(true);
    setSaveSuccess(null);
    setError(null);

    const existingProjects = (activeProfile?.projects || []).filter((p: StudentProject) => p.title && p.title.trim().length > 0);
    const existingTitles = new Set(existingProjects.map((p: StudentProject) => p.title.trim().toLowerCase()));
    const extractedValidProjects = (extractedData.projects || []).filter((p: StudentProject) => p.title && p.title.trim().length > 0);
    const newProjectsToAdd = extractedValidProjects.filter((p: StudentProject) => !existingTitles.has(p.title.trim().toLowerCase()));
    const finalProjects = [...existingProjects, ...newProjectsToAdd];

    const fullProfile: Omit<StudentProfile, '_id'> = {
      name: extractedData.name && extractedData.name !== 'Candidate Name' ? extractedData.name : (activeProfile?.name || 'Candidate Name'),
      email: extractedData.email || activeProfile?.email || 'candidate@example.com',
      phone: extractedData.phone || activeProfile?.phone || '9876543210',
      education: extractedData.education?.length ? extractedData.education : (activeProfile?.education?.length ? activeProfile.education : [
        {
          degree: 'B.Tech',
          branch: 'Computer Science',
          college: 'University',
          graduation_year: 2026,
        },
      ]),
      skills: Array.from(new Set([...(activeProfile?.skills || []), ...(extractedData.skills || [])])),
      projects: finalProjects.length > 0 ? finalProjects : (activeProfile?.projects || []),
      certifications: extractedData.certifications?.length ? extractedData.certifications : (activeProfile?.certifications || []),
      experience: extractedData.experience?.length ? extractedData.experience : (activeProfile?.experience || []),
    };

    try {
      const res = await updateMyProfile(fullProfile);
      setSaveSuccess(res.profile_completed ? 'Resume parsed & profile updated! All application features are now unlocked.' : 'Resume parsed & profile updated!');
      await refreshProfile();
    } catch (err: any) {
      setError(err.message || 'Failed to populate profile');
    } finally {
      setSaving(false);
    }
  };


  const originPath = location.state?.from || '/profile';
  const originLabel = location.state?.fromLabel || 'Profile';

  return (
    <div className="space-y-6 pb-16">
      {/* CONTEXT-AWARE NAVIGATION HEADER & BREADCRUMBS */}
      <NavigationHeader
        backTo={originPath}
        backLabel={`Back to ${originLabel}`}
        breadcrumbs={[
          { label: originLabel, to: originPath },
          { label: 'AI Resume Analyzer' }
        ]}
        actionRight={
          <button
            type="button"
            onClick={() => navigate('/profile')}
            className="px-3.5 py-1.5 rounded-xl text-xs font-semibold text-indigo-300 hover:text-white bg-indigo-500/10 hover:bg-indigo-500/20 border border-indigo-500/30 flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <User className="w-3.5 h-3.5 text-indigo-400" />
            <span>My Profile</span>
          </button>
        }
      />

      {/* HEADER */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 bg-gradient-to-r from-indigo-950/40 via-purple-950/30 to-slate-900">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-300 text-xs font-semibold mb-2 border border-indigo-500/20">
              <Brain className="w-3.5 h-3.5 text-indigo-400" />
              <span>Gemini 2.5 Flash AI Engine</span>
            </div>
            <h1 className="text-2xl md:text-3xl font-extrabold font-heading text-white tracking-tight">
              AI Resume Parser & Skill Extractor
            </h1>
            <p className="text-sm text-slate-400 mt-1 max-w-2xl">
              Upload your PDF resume to automatically extract skills, projects, and education history using Gemini AI.
            </p>
          </div>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-rose-500/10 border border-rose-500/20 text-rose-300 text-sm rounded-xl flex items-center gap-2">
          <AlertCircle className="w-5 h-5 text-rose-400" />
          <span>{error}</span>
        </div>
      )}

      {saveSuccess && (
        <div className="glass-card p-5 bg-emerald-950/30 border border-emerald-500/30 text-emerald-300 rounded-2xl space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
            <span>{saveSuccess}</span>
          </div>
          <div className="flex flex-wrap items-center gap-3 pt-1">
            <button
              type="button"
              onClick={() => navigate('/profile')}
              className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs rounded-xl shadow-md shadow-emerald-600/25 flex items-center gap-1.5 transition-all cursor-pointer"
            >
              <User className="w-3.5 h-3.5" />
              <span>View Updated Profile</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => navigate('/internships')}
              className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-slate-200 hover:text-white font-semibold text-xs rounded-xl border border-slate-700 flex items-center gap-1.5 transition-colors cursor-pointer"
            >
              <Briefcase className="w-3.5 h-3.5 text-indigo-400" />
              <span>Explore Matching Internships</span>
            </button>
            <button
              type="button"
              onClick={() => navigate('/dashboard')}
              className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-slate-200 hover:text-white font-semibold text-xs rounded-xl border border-slate-700 flex items-center gap-1.5 transition-colors cursor-pointer"
            >
              <span>Dashboard</span>
            </button>
          </div>
        </div>
      )}

      {/* DROPZONE / FILE UPLOAD AREA */}
      <div className="glass-card p-8 rounded-3xl border-2 border-dashed border-slate-800 hover:border-indigo-500/50 transition-colors text-center space-y-4">
        <div className="p-4 bg-indigo-500/10 border border-indigo-500/20 rounded-2xl w-fit mx-auto text-indigo-400">
          <UploadCloud className="w-8 h-8" />
        </div>

        <div>
          <h3 className="text-lg font-bold text-slate-100">Upload PDF Resume</h3>
          <p className="text-xs text-slate-400 mt-1">Select your resume in PDF format to parse competencies.</p>
        </div>

        <input
          type="file"
          id="resume-upload"
          accept=".pdf"
          onChange={handleFileChange}
          className="hidden"
        />

        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-2">
          <label
            htmlFor="resume-upload"
            className="px-6 py-3 bg-slate-900 hover:bg-slate-800 text-slate-200 font-semibold text-xs rounded-xl border border-slate-700 cursor-pointer transition-all"
          >
            {selectedFile ? selectedFile.name : 'Choose PDF File'}
          </label>

          <button
            onClick={handleAnalyze}
            disabled={!selectedFile || analyzing}
            className="px-6 py-3 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 disabled:opacity-50 text-white font-semibold text-xs rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center gap-2"
          >
            <Sparkles className="w-4 h-4" />
            <span>{analyzing ? 'Extracting with Gemini AI...' : 'Analyze Resume'}</span>
          </button>
        </div>
      </div>

      {/* EXTRACTED PROFILE PREVIEW */}
      {extractedData && (
        <motion.div
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6"
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-4">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider px-2.5 py-1 rounded bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
                Extraction Complete
              </span>
              <h2 className="text-xl font-bold font-heading text-white mt-2">
                Parsed Candidate Profile: {extractedData.name}
              </h2>
            </div>

            <button
              onClick={handleSaveToProfile}
              disabled={saving}
              className="px-6 py-3 bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-emerald-600/25 transition-all flex items-center gap-2"
            >
              <Save className="w-4 h-4" />
              <span>{saving ? 'Saving...' : 'Populate Active Student Profile'}</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="p-4 bg-slate-950 border border-slate-800 rounded-xl space-y-1">
              <span className="text-slate-500 block">Candidate Name</span>
              <strong className="text-slate-100 text-sm">{extractedData.name}</strong>
            </div>

            <div className="p-4 bg-slate-950 border border-slate-800 rounded-xl space-y-1">
              <span className="text-slate-500 block">Parsed Email</span>
              <strong className="text-slate-100 text-sm">{extractedData.email || 'N/A'}</strong>
            </div>

            <div className="p-4 bg-slate-950 border border-slate-800 rounded-xl space-y-1">
              <span className="text-slate-500 block">Parsed Phone</span>
              <strong className="text-slate-100 text-sm">{extractedData.phone || 'N/A'}</strong>
            </div>
          </div>

          {/* EXTRACTED SKILLS */}
          <div className="space-y-2">
            <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-amber-400" />
              Extracted Technical Skills ({extractedData.skills?.length || 0})
            </h3>
            <div className="flex flex-wrap gap-2">
              {extractedData.skills?.map((skill) => (
                <span
                  key={skill}
                  className="px-3 py-1 text-xs font-semibold bg-indigo-500/10 text-indigo-300 border border-indigo-500/30 rounded-xl"
                >
                  {skill}
                </span>
              ))}
            </div>
          </div>

          {/* EXTRACTED EDUCATION & PROJECTS */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-2">
            <div className="space-y-3">
              <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2">
                <GraduationCap className="w-4 h-4 text-purple-400" />
                Education History
              </h3>
              {extractedData.education?.map((edu, idx) => (
                <div key={idx} className="p-3 bg-slate-950 border border-slate-800 rounded-xl text-xs space-y-1">
                  <strong className="text-slate-200">{edu.degree} in {edu.branch}</strong>
                  <div className="text-slate-400">{edu.college} ({edu.graduation_year})</div>
                </div>
              ))}
            </div>

            <div className="space-y-3">
              <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2">
                <FolderGit2 className="w-4 h-4 text-emerald-400" />
                Extracted Projects ({extractedData.projects?.length || 0})
              </h3>
              {extractedData.projects?.map((proj, idx) => (
                <div key={idx} className="p-3 bg-slate-950 border border-slate-800 rounded-xl text-xs space-y-1">
                  <strong className="text-slate-200">{proj.title}</strong>
                  <div className="text-slate-400 line-clamp-2">{proj.description}</div>
                </div>
              ))}
            </div>
          </div>
        </motion.div>
      )}
    </div>
  );
};
