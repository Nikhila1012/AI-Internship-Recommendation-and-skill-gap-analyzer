import React, { useEffect, useState } from 'react';
import { useSearchParams, useNavigate, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Sparkles,
  TrendingUp,
  FolderGit2,
  CheckCircle2,
  XCircle,
  Plus,
  Zap,
  RotateCcw,
  Target,
  ExternalLink,
  ArrowRight
} from 'lucide-react';
import { useProfile } from '../context/ProfileContext';
import { simulateWhatIfSkills, simulateWhatIfProject } from '../api/whatIf';
import { getInternships } from '../api/internships';
import { getProjectRecommendations } from '../api/students';
import { NavigationHeader } from '../components/NavigationHeader';
import type {
  WhatIfResult,
  WhatIfProjectResult,
  Internship,
  ProjectRecommendationItem
} from '../types';

export const WhatIfSimulatorPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { activeProfileId } = useProfile();

  const [internships, setInternships] = useState<Internship[]>([]);
  const [selectedInternshipId, setSelectedInternshipId] = useState<string>(
    searchParams.get('internship_id') || location.state?.internshipId || ''
  );

  // SECTION A STATES (SKILLS SIMULATOR)
  const [skillInput, setSkillInput] = useState<string>('');
  const [selectedSkills, setSelectedSkills] = useState<string[]>([]);
  const [skillsResult, setSkillsResult] = useState<WhatIfResult | null>(null);
  const [simulatingSkills, setSimulatingSkills] = useState<boolean>(false);

  // SECTION B STATES (PROJECT SIMULATOR)
  const [projects, setProjects] = useState<ProjectRecommendationItem[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>(
    searchParams.get('project_id') || location.state?.projectId || ''
  );
  const [projectResult, setProjectResult] = useState<WhatIfProjectResult | null>(null);
  const [simulatingProject, setSimulatingProject] = useState<boolean>(false);

  const [error, setError] = useState<string | null>(null);

  // Sync selectedId when searchParams changes
  useEffect(() => {
    const paramId = searchParams.get('internship_id');
    if (paramId && paramId !== selectedInternshipId) {
      setSelectedInternshipId(paramId);
    }
    const projId = searchParams.get('project_id');
    if (projId && projId !== selectedProjectId) {
      setSelectedProjectId(projId);
    }
  }, [searchParams]);

  // Fetch internships list on mount
  useEffect(() => {
    async function fetchList() {
      try {
        const list = await getInternships();
        setInternships(list);
        if (!selectedInternshipId && list.length > 0) {
          const initId = list[0]._id || '';
          setSelectedInternshipId(initId);
          setSearchParams(
            (prev) => {
              const next = new URLSearchParams(prev);
              next.set('internship_id', initId);
              return next;
            },
            { replace: true }
          );
        }
      } catch (err) {
        console.warn('Error loading internships:', err);
      }
    }
    fetchList();
  }, []);

  // Fetch project recommendations for Section B when internship changes
  useEffect(() => {
    async function fetchProjList() {
      if (!activeProfileId || !selectedInternshipId) return;
      try {
        const res = await getProjectRecommendations(activeProfileId, selectedInternshipId);
        setProjects(res.recommended_projects);
        if (res.recommended_projects.length > 0 && !selectedProjectId) {
          const initProjId = res.recommended_projects[0].project_id;
          setSelectedProjectId(initProjId);
        }
      } catch (err) {
        console.warn('Error fetching project recommendations:', err);
      }
    }
    fetchProjList();
  }, [activeProfileId, selectedInternshipId]);

  // Execute Section A Simulation
  const handleSimulateSkills = async () => {
    if (!activeProfileId || !selectedInternshipId || selectedSkills.length === 0) return;
    setSimulatingSkills(true);
    setError(null);
    try {
      const res = await simulateWhatIfSkills(activeProfileId, selectedInternshipId, selectedSkills);
      setSkillsResult(res);
    } catch (err: any) {
      setError(err.message || 'Skills simulation failed');
    } finally {
      setSimulatingSkills(false);
    }
  };

  // Add skill to chips
  const handleAddSkill = (skill: string) => {
    const trimmed = skill.trim();
    if (trimmed && !selectedSkills.includes(trimmed)) {
      const updated = [...selectedSkills, trimmed];
      setSelectedSkills(updated);
      setSkillInput('');
    }
  };

  // Execute Section B Simulation
  const handleSimulateProject = async () => {
    if (!activeProfileId || !selectedInternshipId || !selectedProjectId) return;
    setSimulatingProject(true);
    setError(null);
    try {
      const res = await simulateWhatIfProject(activeProfileId, selectedInternshipId, selectedProjectId);
      setProjectResult(res);
    } catch (err: any) {
      setError(err.message || 'Project simulation failed');
    } finally {
      setSimulatingProject(false);
    }
  };

  const originPath = location.state?.from;
  const originLabel = location.state?.fromLabel;

  const defaultBackTo = selectedProjectId || originLabel === 'Projects'
    ? `/projects?internship_id=${selectedInternshipId}`
    : selectedInternshipId
    ? `/internships/${selectedInternshipId}`
    : '/dashboard';

  const defaultBackLabel = selectedProjectId || originLabel === 'Projects'
    ? 'Back to Projects'
    : selectedInternshipId
    ? 'Back to Internship'
    : 'Back to Dashboard';

  const selectedInternshipObj = internships.find((i) => i._id === selectedInternshipId);
  const internshipName = selectedInternshipObj?.display_role_title || selectedInternshipObj?.title || 'Internship';

  const breadcrumbs = originLabel === 'Projects' || selectedProjectId
    ? [
        { label: 'Projects', to: `/projects?internship_id=${selectedInternshipId}` },
        { label: 'What-If Simulator' }
      ]
    : originLabel === 'Skill Gap Report'
    ? [
        { label: 'Skill Gap Report', to: originPath || (selectedInternshipId ? `/skill-gap?internship_id=${selectedInternshipId}` : undefined) },
        { label: 'What-If Simulator' }
      ]
    : [
        { label: 'Internships', to: '/internships' },
        {
          label: internshipName,
          to: selectedInternshipId ? `/internships/${selectedInternshipId}` : undefined
        },
        { label: 'What-If Simulator' }
      ];

  const headerActions = selectedInternshipId ? (
    <div className="flex items-center gap-2">
      <button
        type="button"
        onClick={() =>
          navigate(`/projects?internship_id=${selectedInternshipId}`, {
            state: {
              from: `/what-if?internship_id=${selectedInternshipId}`,
              fromLabel: 'What-If Simulator',
              internshipId: selectedInternshipId
            }
          })
        }
        className="px-3 py-1.5 rounded-xl text-xs font-semibold text-purple-300 hover:text-white bg-purple-500/10 hover:bg-purple-500/20 border border-purple-500/30 flex items-center gap-1.5 transition-colors cursor-pointer"
        title="View Recommended Projects for this internship"
      >
        <FolderGit2 className="w-3.5 h-3.5 text-purple-400" />
        <span className="hidden sm:inline">Projects</span>
      </button>
      <button
        type="button"
        onClick={() =>
          navigate(`/skill-gap?internship_id=${selectedInternshipId}`, {
            state: {
              from: `/what-if?internship_id=${selectedInternshipId}`,
              fromLabel: 'What-If Simulator',
              internshipId: selectedInternshipId
            }
          })
        }
        className="px-3 py-1.5 rounded-xl text-xs font-semibold text-amber-300 hover:text-white bg-amber-500/10 hover:bg-amber-500/20 border border-amber-500/30 flex items-center gap-1.5 transition-colors cursor-pointer"
        title="View Skill Gap Report for this internship"
      >
        <Target className="w-3.5 h-3.5 text-amber-400" />
        <span className="hidden sm:inline">Skill Gap</span>
      </button>
      <button
        type="button"
        onClick={() =>
          navigate(`/internships/${selectedInternshipId}`, {
            state: {
              from: `/what-if?internship_id=${selectedInternshipId}`,
              fromLabel: 'What-If Simulator'
            }
          })
        }
        className="px-3 py-1.5 rounded-xl text-xs font-semibold text-slate-300 hover:text-white bg-slate-900 hover:bg-slate-800 border border-slate-800 flex items-center gap-1.5 transition-colors cursor-pointer"
        title="View full internship details"
      >
        <span className="hidden sm:inline">Internship Details</span>
        <ExternalLink className="w-3.5 h-3.5" />
      </button>
    </div>
  ) : null;

  return (
    <div className="space-y-6 pb-16">
      {/* CONTEXT-AWARE NAVIGATION HEADER & BREADCRUMBS */}
      <NavigationHeader
        backTo={defaultBackTo}
        backLabel={defaultBackLabel}
        breadcrumbs={breadcrumbs}
        actionRight={headerActions}
      />

      {/* PAGE HEADER */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 bg-gradient-to-r from-purple-950/40 via-indigo-950/40 to-slate-900">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-purple-500/10 text-purple-300 text-xs font-semibold mb-2 border border-purple-500/20">
              <Sparkles className="w-3.5 h-3.5 text-purple-400" />
              <span>Interactive Readiness Impact Simulator</span>
            </div>
            <h1 className="text-2xl md:text-3xl font-extrabold font-heading text-white tracking-tight">
              What-If Readiness Simulator
            </h1>
            <p className="text-sm text-slate-400 mt-1 max-w-2xl">
              Simulate potential readiness score jumps before investing time in learning skills or completing portfolio projects.
            </p>
          </div>

          {/* TARGET INTERNSHIP SELECTOR */}
          <div className="w-full md:w-80">
            <label className="block text-[11px] font-semibold text-slate-400 mb-1">
              Select Target Internship Role
            </label>
            <select
              value={selectedInternshipId}
              onChange={(e) => {
                const newId = e.target.value;
                setSelectedInternshipId(newId);
                setSearchParams({ internship_id: newId }, { replace: true });
                setProjects([]);
                setSelectedProjectId('');
                setSkillsResult(null);
                setProjectResult(null);
              }}
              className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-sm text-slate-100 focus:outline-none focus:border-purple-500 font-medium cursor-pointer"
            >
              {internships.map((item) => (
                <option key={item._id} value={item._id}>
                  {item.display_role_title || item.title} — {item.company}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-rose-500/10 border border-rose-500/20 text-rose-300 text-sm rounded-xl">
          {error}
        </div>
      )}

      {/* ========================================================================= */}
      {/* SECTION A: "WHAT IF I LEARN THESE SKILLS?" */}
      {/* ========================================================================= */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6">
        <div className="flex items-center gap-3 border-b border-slate-800/80 pb-4">
          <div className="p-2.5 bg-purple-500/10 border border-purple-500/20 rounded-xl text-purple-400">
            <Zap className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold font-heading text-white">
              Section A: What if I learn these skills?
            </h2>
            <p className="text-xs text-slate-400">
              Add hypothetical skills to calculate your instant simulated readiness boost.
            </p>
          </div>
        </div>

        {/* SKILL INPUT FIELD & ADD BUTTON */}
        <div className="space-y-3">
          <label className="block text-xs font-semibold text-slate-300">
            Select or Type Additional Skills to Learn
          </label>

          <div className="flex gap-2">
            <input
              type="text"
              value={skillInput}
              onChange={(e) => setSkillInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  handleAddSkill(skillInput);
                }
              }}
              placeholder="e.g. PyTorch, Docker, Kubernetes, AWS (Press Enter or Add)"
              className="flex-1 px-4 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500"
            />
            <button
              type="button"
              onClick={() => handleAddSkill(skillInput)}
              className="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold rounded-xl border border-slate-700 flex items-center gap-1.5"
            >
              <Plus className="w-4 h-4 text-purple-400" />
              <span>Add Skill</span>
            </button>
          </div>

          {/* CHIPS OF SELECTED SIMULATION SKILLS */}
          <div className="flex flex-wrap items-center gap-2 pt-1">
            <span className="text-[11px] text-slate-400 font-medium mr-1">Skills to Simulate:</span>
            {selectedSkills.length === 0 ? (
              <span className="text-xs text-slate-500 italic">No additional skills added yet.</span>
            ) : (
              selectedSkills.map((skill) => (
                <span
                  key={skill}
                  className="px-3 py-1 text-xs font-semibold bg-purple-500/10 text-purple-300 border border-purple-500/30 rounded-xl flex items-center gap-2"
                >
                  <span>{skill}</span>
                  <button
                    type="button"
                    onClick={() => setSelectedSkills(selectedSkills.filter((s) => s !== skill))}
                    className="hover:text-rose-400 text-slate-400 text-sm font-bold"
                  >
                    ×
                  </button>
                </span>
              ))
            )}
          </div>
        </div>

        {/* RUN SECTION A SIMULATION BUTTON */}
        <div className="flex justify-end gap-3 pt-2">
          {selectedSkills.length > 0 && (
            <button
              onClick={() => {
                setSelectedSkills([]);
                setSkillsResult(null);
              }}
              className="px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-400 text-xs font-medium rounded-xl border border-slate-800 flex items-center gap-1.5"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Reset</span>
            </button>
          )}

          <button
            onClick={handleSimulateSkills}
            disabled={selectedSkills.length === 0 || simulatingSkills}
            className="px-6 py-3 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 disabled:opacity-50 text-white font-semibold text-sm rounded-xl shadow-lg shadow-purple-600/25 transition-all flex items-center gap-2"
          >
            <Sparkles className="w-4 h-4" />
            <span>{simulatingSkills ? 'Calculating Simulation...' : 'Calculate Skill Simulation'}</span>
          </button>
        </div>

        {/* SECTION A RESULTS DISPLAY */}
        <AnimatePresence>
          {skillsResult && (
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -12 }}
              className="p-6 bg-slate-950/80 border border-purple-500/30 rounded-2xl space-y-6"
            >
              <h3 className="text-base font-bold font-heading text-slate-100 flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-emerald-400" />
                Simulated Outcome for {skillsResult.internship_title}
              </h3>

              {/* READINESS SCORE GAUGES */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-center">
                <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
                  <span className="text-xs text-slate-400 font-medium block">Current Readiness</span>
                  <div className="text-2xl font-black font-heading text-slate-300 mt-1">
                    {typeof skillsResult.current_readiness === 'number' ? `${skillsResult.current_readiness}%` : 'N/A'}
                  </div>
                </div>

                <div className="p-4 bg-purple-500/10 border border-purple-500/30 rounded-xl">
                  <span className="text-xs text-purple-300 font-semibold block">Simulated Readiness</span>
                  <div className="text-3xl font-black font-heading text-purple-300 mt-1">
                    {typeof skillsResult.simulated_readiness === 'number' ? `${skillsResult.simulated_readiness}%` : 'N/A'}
                  </div>
                </div>

                <div className="p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-xl">
                  <span className="text-xs text-emerald-300 font-semibold block">Net Improvement</span>
                  <div className="text-3xl font-black font-heading text-emerald-400 mt-1">
                    +{skillsResult.improvement}%
                  </div>
                </div>
              </div>

              {/* NEWLY MATCHED & REMAINING SKILLS */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl space-y-2">
                  <span className="text-xs font-semibold text-emerald-400 flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4" />
                    Newly Matched Required Skills ({skillsResult.newly_matched_skills.length}):
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {skillsResult.newly_matched_skills.length > 0 ? (
                      skillsResult.newly_matched_skills.map((s) => (
                        <span key={s} className="px-2 py-0.5 text-xs font-semibold bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 rounded-md">
                          {s}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-slate-500 italic">None of the added skills matched required missing skills.</span>
                    )}
                  </div>
                </div>

                <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl space-y-2">
                  <span className="text-xs font-semibold text-rose-400 flex items-center gap-1.5">
                    <XCircle className="w-4 h-4" />
                    Remaining Missing Skills ({skillsResult.remaining_missing_skills.length}):
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {skillsResult.remaining_missing_skills.length > 0 ? (
                      skillsResult.remaining_missing_skills.map((s) => (
                        <span key={s} className="px-2 py-0.5 text-xs font-semibold bg-rose-500/10 text-rose-300 border border-rose-500/20 rounded-md">
                          {s}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-emerald-400 font-bold">0 Remaining Gaps! 100% Readiness Achieved!</span>
                    )}
                  </div>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* ========================================================================= */}
      {/* SECTION B: "WHAT IF I COMPLETE THIS PROJECT?" */}
      {/* ========================================================================= */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6">
        <div className="flex items-center gap-3 border-b border-slate-800/80 pb-4">
          <div className="p-2.5 bg-indigo-500/10 border border-indigo-500/20 rounded-xl text-indigo-400">
            <FolderGit2 className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold font-heading text-white">
              Section B: What if I complete this project?
            </h2>
            <p className="text-xs text-slate-400">
              Select a recommended project to simulate complete skill acquisition upon project submission.
            </p>
          </div>
        </div>

        {/* SELECT PROJECT DROPDOWN & CATALOG LINK */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <label className="block text-xs font-semibold text-slate-300">
              Select Practical Project from Recommendation Catalog
            </label>
            <button
              type="button"
              onClick={() =>
                navigate(`/projects?internship_id=${selectedInternshipId}`, {
                  state: {
                    from: `/what-if?internship_id=${selectedInternshipId}${selectedProjectId ? `&project_id=${selectedProjectId}` : ''}`,
                    fromLabel: 'What-If Simulator',
                    internshipId: selectedInternshipId
                  }
                })
              }
              className="text-xs font-semibold text-purple-400 hover:text-purple-300 flex items-center gap-1 transition-colors cursor-pointer"
            >
              <span>Explore All Recommendations</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <select
            value={selectedProjectId}
            onChange={(e) => {
              const newProjId = e.target.value;
              setSelectedProjectId(newProjId);
              setSearchParams(
                (prev) => {
                  const next = new URLSearchParams(prev);
                  next.set('project_id', newProjId);
                  return next;
                },
                { replace: true }
              );
            }}
            className="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-sm text-slate-100 focus:outline-none focus:border-indigo-500 font-medium cursor-pointer"
          >
            {projects.map((p) => (
              <option key={p.project_id} value={p.project_id}>
                {p.title} ({p.difficulty}) — Fills: {p.covered_skills.join(', ')}
              </option>
            ))}
          </select>
        </div>

        {/* RUN SECTION B SIMULATION BUTTON */}
        <div className="flex justify-end pt-2">
          <button
            onClick={handleSimulateProject}
            disabled={!selectedProjectId || simulatingProject}
            className="px-6 py-3 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 disabled:opacity-50 text-white font-semibold text-sm rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center gap-2"
          >
            <FolderGit2 className="w-4 h-4" />
            <span>{simulatingProject ? 'Simulating Project...' : 'Simulate Project Completion'}</span>
          </button>
        </div>

        {/* SECTION B RESULTS DISPLAY */}
        <AnimatePresence>
          {projectResult && (
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -12 }}
              className="p-6 bg-slate-950/80 border border-indigo-500/30 rounded-2xl space-y-6"
            >
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <h3 className="text-base font-bold font-heading text-slate-100 flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-indigo-400" />
                  Project Outcome: {projectResult.project_title}
                </h3>
                <span className="text-xs font-semibold px-2 py-0.5 bg-indigo-500/10 text-indigo-300 border border-indigo-500/20 rounded">
                  Portfolio Enhancement
                </span>
              </div>

              {/* READINESS COMPARISON GAUGES */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-center">
                <div className="p-4 bg-slate-900 border border-slate-800 rounded-xl">
                  <span className="text-xs text-slate-400 font-medium block">Current Readiness</span>
                  <div className="text-2xl font-black font-heading text-slate-300 mt-1">
                    {typeof projectResult.current_readiness === 'number' ? `${projectResult.current_readiness}%` : 'N/A'}
                  </div>
                </div>

                <div className="p-4 bg-indigo-500/10 border border-indigo-500/30 rounded-xl">
                  <span className="text-xs text-indigo-300 font-semibold block">Potential Readiness</span>
                  <div className="text-3xl font-black font-heading text-indigo-300 mt-1">
                    {typeof projectResult.simulated_readiness === 'number' ? `${projectResult.simulated_readiness}%` : 'N/A'}
                  </div>
                </div>

                <div className="p-4 bg-emerald-500/10 border border-emerald-500/30 rounded-xl">
                  <span className="text-xs text-emerald-300 font-semibold block">Potential Improvement</span>
                  <div className="text-3xl font-black font-heading text-emerald-400 mt-1">
                    +{projectResult.improvement}%
                  </div>
                </div>
              </div>

              {/* PROJECT SKILLS & NEW MATCHES */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl space-y-2">
                  <span className="text-xs font-semibold text-emerald-400 flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4" />
                    Newly Gained Required Skills ({projectResult.newly_matched_skills.length}):
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {projectResult.newly_matched_skills.map((s) => (
                      <span key={s} className="px-2 py-0.5 text-xs font-semibold bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 rounded-md">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="p-4 bg-slate-900/60 border border-slate-800 rounded-xl space-y-2">
                  <span className="text-xs font-semibold text-rose-400 flex items-center gap-1.5">
                    <XCircle className="w-4 h-4" />
                    Remaining Gaps After Project ({projectResult.remaining_missing_skills.length}):
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {projectResult.remaining_missing_skills.length > 0 ? (
                      projectResult.remaining_missing_skills.map((s) => (
                        <span key={s} className="px-2 py-0.5 text-xs font-semibold bg-rose-500/10 text-rose-300 border border-rose-500/20 rounded-md">
                          {s}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-emerald-400 font-bold">Zero missing gaps! Ready for application!</span>
                    )}
                  </div>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* BOTTOM WORKFLOW RETURN ACTIONS */}
      <div className="glass-card p-6 rounded-2xl border border-slate-800 flex flex-col sm:flex-row items-center justify-between gap-4">
        <div>
          <h4 className="text-sm font-bold text-slate-100">Related Learning & Project Workflows</h4>
          <p className="text-xs text-slate-400">
            Review your dynamic project portfolio recommendations or return to the skill gap breakdown for this role.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 w-full sm:w-auto">
          <button
            type="button"
            onClick={() =>
              navigate(`/projects?internship_id=${selectedInternshipId}`, {
                state: {
                  from: `/what-if?internship_id=${selectedInternshipId}`,
                  fromLabel: 'What-If Simulator',
                  internshipId: selectedInternshipId
                }
              })
            }
            className="flex-1 sm:flex-initial px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-indigo-600/20 flex items-center justify-center gap-2 transition-all cursor-pointer"
          >
            <FolderGit2 className="w-4 h-4" />
            <span>Recommended Projects</span>
          </button>
          <button
            type="button"
            onClick={() =>
              navigate(`/skill-gap?internship_id=${selectedInternshipId}`, {
                state: {
                  from: `/what-if?internship_id=${selectedInternshipId}`,
                  fromLabel: 'What-If Simulator',
                  internshipId: selectedInternshipId
                }
              })
            }
            className="flex-1 sm:flex-initial px-4 py-2.5 bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 font-semibold text-xs rounded-xl border border-amber-500/30 flex items-center justify-center gap-2 transition-all cursor-pointer"
          >
            <Target className="w-4 h-4 text-amber-400" />
            <span>Skill Gap Report</span>
          </button>
          <button
            type="button"
            onClick={() =>
              navigate(`/internships/${selectedInternshipId}`, {
                state: {
                  from: `/what-if?internship_id=${selectedInternshipId}`,
                  fromLabel: 'What-If Simulator'
                }
              })
            }
            className="flex-1 sm:flex-initial px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-200 text-xs font-semibold rounded-xl border border-slate-800 flex items-center justify-center gap-2 transition-colors cursor-pointer"
          >
            <span>Internship Details</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
};
