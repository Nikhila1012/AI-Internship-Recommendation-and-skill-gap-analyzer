import React, { useEffect, useState } from 'react';
import { useSearchParams, useNavigate, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  FolderGit2,
  Sparkles,
  Clock,
  CheckCircle2,
  Brain,
  ShieldCheck,
  AlertCircle,
  Target,
  Layers,
  Wrench,
  ExternalLink
} from 'lucide-react';
import { useProfile } from '../context/ProfileContext';
import { getProjectRecommendations } from '../api/students';
import { getInternships } from '../api/internships';
import { NavigationHeader } from '../components/NavigationHeader';
import type { ProjectRecommendationsResponse, Internship } from '../types';

export const ProjectRecommendationsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { activeProfileId } = useProfile();

  const [internships, setInternships] = useState<Internship[]>([]);
  const [selectedInternshipId, setSelectedInternshipId] = useState<string>(
    searchParams.get('internship_id') || location.state?.internshipId || ''
  );

  const [data, setData] = useState<ProjectRecommendationsResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Sync selectedId when searchParams changes
  useEffect(() => {
    const paramId = searchParams.get('internship_id');
    if (paramId && paramId !== selectedInternshipId) {
      setSelectedInternshipId(paramId);
    }
  }, [searchParams]);

  // Load internships list
  useEffect(() => {
    async function fetchList() {
      try {
        const list = await getInternships();
        setInternships(list);
        if (!selectedInternshipId && list.length > 0) {
          const initId = list[0]._id || '';
          setSelectedInternshipId(initId);
          setSearchParams({ internship_id: initId }, { replace: true });
        }
      } catch (err) {
        console.warn('Could not load internships list:', err);
      }
    }
    fetchList();
  }, []);

  // Load project recommendations
  useEffect(() => {
    async function loadProjects() {
      if (!activeProfileId || !selectedInternshipId) return;
      // Single source of truth: clear previous internship state immediately
      setData(null);
      setLoading(true);
      setError(null);
      try {
        const res = await getProjectRecommendations(activeProfileId, selectedInternshipId);
        setData(res);
      } catch (err: any) {
        setError(err.message || 'Failed to fetch project recommendations');
      } finally {
        setLoading(false);
      }
    }
    loadProjects();
  }, [activeProfileId, selectedInternshipId]);

  const originPath = location.state?.from;
  const originLabel = location.state?.fromLabel;

  const defaultBackTo = selectedInternshipId ? `/internships/${selectedInternshipId}` : '/internships';
  const defaultBackLabel = selectedInternshipId ? 'Back to Internship' : 'Back to Internships';

  const selectedInternshipObj = internships.find((i) => i._id === selectedInternshipId);
  const internshipName = selectedInternshipObj?.display_role_title || selectedInternshipObj?.title || data?.display_role_title || data?.internship_title || 'Internship';

  const breadcrumbs = originLabel === 'Skill Gap Report'
    ? [
        { label: 'Skill Gap Report', to: originPath || (selectedInternshipId ? `/skill-gap?internship_id=${selectedInternshipId}` : undefined) },
        { label: `${internshipName} Projects` }
      ]
    : [
        { label: 'Internships', to: '/internships' },
        {
          label: internshipName,
          to: selectedInternshipId ? `/internships/${selectedInternshipId}` : undefined
        },
        { label: 'Project Recommendations' }
      ];

  const headerActions = selectedInternshipId ? (
    <div className="flex items-center gap-2">
      <button
        type="button"
        onClick={() =>
          navigate(`/skill-gap?internship_id=${selectedInternshipId}`, {
            state: {
              from: `/projects?internship_id=${selectedInternshipId}`,
              fromLabel: 'Projects',
              internshipId: selectedInternshipId
            }
          })
        }
        className="px-3 py-1.5 rounded-xl text-xs font-semibold text-amber-300 hover:text-white bg-amber-500/10 hover:bg-amber-500/20 border border-amber-500/30 flex items-center gap-1.5 transition-colors cursor-pointer"
        title="View Skill Gap Report for this internship"
      >
        <Target className="w-3.5 h-3.5 text-amber-400" />
        <span className="hidden sm:inline">Skill Gap Report</span>
      </button>
      <button
        type="button"
        onClick={() =>
          navigate(`/internships/${selectedInternshipId}`, {
            state: {
              from: `/projects?internship_id=${selectedInternshipId}`,
              fromLabel: 'Projects'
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
    <div className="space-y-6 pb-12">
      {/* CONTEXT-AWARE NAVIGATION HEADER & BREADCRUMBS */}
      <NavigationHeader
        backTo={defaultBackTo}
        backLabel={defaultBackLabel}
        breadcrumbs={breadcrumbs}
        actionRight={headerActions}
      />

      {/* HEADER & SELECTOR */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold font-heading text-white tracking-tight flex items-center gap-2">
            <FolderGit2 className="w-6 h-6 text-purple-400" />
            Dynamic Project Recommendations
          </h1>
          <p className="text-sm text-slate-400">
            Multi-factor algorithm ranks projects to address your exact technical and domain skill gaps.
          </p>
        </div>

        {/* SELECT INTERNSHIP DROPDOWN */}
        <div className="w-full md:w-80">
          <label className="block text-[11px] font-semibold text-slate-400 mb-1">
            Target Internship Role
          </label>
          <select
            value={selectedInternshipId}
            onChange={(e) => {
              const newId = e.target.value;
              setSelectedInternshipId(newId);
              setSearchParams({ internship_id: newId }, { replace: true });
              setData(null);
            }}
            className="w-full px-3.5 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-sm text-slate-100 focus:outline-none focus:border-indigo-500 font-medium cursor-pointer"
          >
            {internships.map((item) => (
              <option key={item._id} value={item._id}>
                {item.display_role_title || item.title} — {item.company}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <div className="space-y-6 animate-pulse">
          <div className="h-28 bg-slate-900/60 rounded-2xl border border-slate-800" />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-80 bg-slate-900/60 rounded-2xl border border-slate-800" />
            ))}
          </div>
        </div>
      ) : error ? (
        <div className="glass-card p-8 rounded-2xl text-center text-rose-300 border border-rose-500/20">
          {error}
        </div>
      ) : !data ? (
        <div className="glass-card p-8 rounded-2xl text-center text-slate-400">
          Select an internship above to view recommended projects.
        </div>
      ) : (
        <>
          {/* SUMMARY HEADER CARD */}
          <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider px-2.5 py-1 rounded-md bg-purple-500/10 text-purple-300 border border-purple-500/20">
                Target Role: {data.display_role_title || data.internship_title}
              </span>
              {data.display_role_title && data.display_role_title !== data.internship_title && (
                <span className="ml-2 text-xs text-slate-400 font-mono">
                  (Source Title: {data.internship_title})
                </span>
              )}
              <h2 className="text-xl font-bold font-heading text-white mt-2">
                Recommended Projects for {data.student_name}
              </h2>
              <p className="text-xs text-slate-400 mt-1">
                Project-Addressable Skill Gaps ({(data.project_addressable_missing_skills || []).length}):{' '}
                <strong className="text-purple-300">
                  {(data.project_addressable_missing_skills || []).join(', ') || 'None'}
                </strong>
              </p>
            </div>

            <div className="p-4 bg-slate-900/90 border border-slate-800 rounded-2xl text-center min-w-[160px]">
              <div className="text-2xl font-black font-heading text-purple-400">
                {data.recommended_projects.length}
              </div>
              <span className="text-[11px] text-slate-400 font-medium">Projects Matched</span>
            </div>
          </div>

          {/* DIVERSITY / RECOMMENDATION NOTE IF FEWER DISTINCT AVAILABLE */}
          {data.diversity_note && (
            <div className="p-4 bg-indigo-950/40 border border-indigo-500/30 rounded-2xl flex items-center gap-3 text-xs text-indigo-200">
              <Sparkles className="w-4 h-4 text-indigo-400 shrink-0" />
              <span>{data.diversity_note}</span>
            </div>
          )}

          {/* NO PROJECT RECOMMENDATIONS REQUIRED CASE */}
          {(!data.project_addressable_missing_skills || data.project_addressable_missing_skills.length === 0) ? (
            <div className="glass-card p-10 rounded-3xl text-center text-slate-300 border border-slate-800 space-y-4">
              <CheckCircle2 className="w-12 h-12 text-emerald-400 mx-auto" />
              <h3 className="text-lg font-bold font-heading text-slate-100">
                No project-based recommendations are needed for the current skill gaps.
              </h3>
              <p className="text-xs text-slate-400 max-w-xl mx-auto leading-relaxed">
                You already possess all technical and domain competencies required for this role. Practical programming projects are recommended exclusively for technical and domain skill gaps.
              </p>
            </div>
          ) : data.recommended_projects.length === 0 ? (
            <div className="glass-card p-10 rounded-3xl text-center text-slate-400 border border-slate-800 space-y-3">
              <AlertCircle className="w-10 h-10 text-amber-400 mx-auto" />
              <h3 className="text-base font-semibold text-slate-200">
                No matching projects currently available.
              </h3>
              <p className="text-xs text-slate-500">Please check back later or consult your career advisor.</p>
            </div>
          ) : (
            /* PROJECTS CARDS GRID */
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {data.recommended_projects.map((proj, index) => (
                <motion.div
                  key={proj.project_id}
                  whileHover={{ y: -3 }}
                  className="glass-card glass-card-hover p-6 rounded-2xl border border-slate-800 flex flex-col justify-between space-y-6"
                >
                  <div className="space-y-4">
                    {/* TOP RANK BADGE & SCORES */}
                    <div className="flex items-start justify-between gap-4">
                      <div className="space-y-1.5 flex-1 min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-indigo-600 text-white font-mono">
                            Rank #{index + 1}
                          </span>
                          <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                            {proj.difficulty}
                          </span>
                          <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-slate-800 text-purple-300 border border-slate-700">
                            {proj.domain}
                          </span>
                          {proj.project_type === 'ai_generated' ? (
                            <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 border border-purple-500/30 flex items-center gap-1">
                              <Sparkles className="w-3 h-3 text-purple-400" />
                              <span>AI Blueprint</span>
                            </span>
                          ) : (
                            <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 border border-blue-500/30">
                              Curated Benchmark
                            </span>
                          )}
                        </div>
                        <h3 className="text-base md:text-lg font-bold text-slate-100 leading-snug break-words">
                          {proj.title}
                        </h3>
                      </div>

                      {/* FINAL OVERALL SCORE BADGE */}
                      <div className="p-3 bg-purple-500/10 border border-purple-500/20 rounded-2xl text-center min-w-[90px] shrink-0">
                        <span className="text-[10px] text-slate-400 block font-semibold">Final Score</span>
                        <div className="text-xl font-black font-heading text-purple-400">
                          {proj.final_score}%
                        </div>
                      </div>
                    </div>

                    {/* REAL-WORLD PROBLEM STATEMENT */}
                    {proj.problem_statement && (
                      <div className="p-3.5 bg-slate-900/90 border border-slate-800/90 rounded-xl space-y-1">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-amber-400 flex items-center gap-1.5">
                          <Target className="w-3.5 h-3.5 text-amber-400" />
                          Real-World Problem:
                        </span>
                        <p className="text-xs text-slate-300 leading-relaxed font-normal">
                          {proj.problem_statement}
                        </p>
                      </div>
                    )}

                    {/* ARCHITECTURE & DESCRIPTION */}
                    <div className="space-y-1">
                      <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block">
                        Architecture & Overview:
                      </span>
                      <p className="text-xs text-slate-300 leading-relaxed">
                        {proj.description}
                      </p>
                    </div>

                    {/* KEY DELIVERABLES / FEATURES CHECKLIST */}
                    {proj.key_features && proj.key_features.length > 0 && (
                      <div className="p-3 bg-slate-950/60 border border-slate-800/80 rounded-xl space-y-1.5">
                        <span className="text-[11px] font-semibold text-indigo-300 flex items-center gap-1.5">
                          <Layers className="w-3.5 h-3.5 text-indigo-400" />
                          Key Deliverables & Features:
                        </span>
                        <ul className="space-y-1 pl-1">
                          {proj.key_features.map((feat, idx) => (
                            <li key={idx} className="text-xs text-slate-300 flex items-start gap-1.5">
                              <span className="text-indigo-400 text-xs font-bold leading-none mt-0.5">•</span>
                              <span>{feat}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* WHY RECOMMENDED CALLOUT */}
                    {proj.recommendation_reason && (
                      <div className="p-3 bg-purple-500/10 border border-purple-500/20 rounded-xl text-xs flex items-start gap-2">
                        <Sparkles className="w-3.5 h-3.5 text-purple-400 shrink-0 mt-0.5" />
                        <div>
                          <span className="font-semibold text-purple-300 block mb-0.5">Why Recommended:</span>
                          <span className="text-slate-300">{proj.recommendation_reason}</span>
                        </div>
                      </div>
                    )}

                    {/* DETAILED SCORE BREAKDOWN GRID */}
                    <div className="grid grid-cols-4 gap-2 text-center p-3 bg-slate-950/80 border border-slate-800/80 rounded-xl text-[11px]">
                      <div>
                        <span className="text-slate-400 text-[10px] block">Coverage</span>
                        <span className="font-bold text-emerald-400">{proj.coverage_score}%</span>
                      </div>
                      <div>
                        <span className="text-slate-400 text-[10px] block">Domain</span>
                        <span className="font-bold text-indigo-400">{proj.domain_score}%</span>
                      </div>
                      <div>
                        <span className="text-slate-400 text-[10px] block">Compat.</span>
                        <span className="font-bold text-amber-400">{proj.compatibility_score}%</span>
                      </div>
                      <div>
                        <span className="text-slate-400 text-[10px] block">Difficulty</span>
                        <span className="font-bold text-slate-300">{proj.difficulty_score}%</span>
                      </div>
                    </div>

                    {/* COVERED SKILLS LIST */}
                    <div>
                      <span className="text-[11px] font-semibold text-slate-300 block mb-1.5 flex items-center gap-1">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                        <span>Fills Missing Technical Gaps:</span>
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {proj.covered_skills.map((skill) => (
                          <span
                            key={skill}
                            className="px-2 py-0.5 text-[11px] font-semibold bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 rounded-md"
                          >
                            {skill}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* TECHNOLOGIES & TOOLS */}
                    {proj.technologies && proj.technologies.length > 0 && (
                      <div>
                        <span className="text-[11px] font-semibold text-slate-400 block mb-1.5 flex items-center gap-1">
                          <Wrench className="w-3.5 h-3.5 text-slate-400" />
                          <span>Technologies & Tools:</span>
                        </span>
                        <div className="flex flex-wrap gap-1.5">
                          {proj.technologies.map((tech) => (
                            <span
                              key={tech}
                              className="px-2 py-0.5 text-[11px] font-medium bg-slate-800/80 text-slate-300 border border-slate-700/80 rounded-md"
                            >
                              {tech}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {/* ACTION FOOTER */}
                  <div className="pt-4 border-t border-slate-800/80 flex items-center justify-between text-xs">
                    <div className="flex items-center gap-1.5 text-slate-400">
                      <Clock className="w-3.5 h-3.5 text-slate-500" />
                      <span>{proj.estimated_duration}</span>
                    </div>

                    <button
                      onClick={() =>
                        navigate(
                          `/what-if?internship_id=${selectedInternshipId}&project_id=${proj.project_id}`,
                          {
                            state: {
                              from: `/projects?internship_id=${selectedInternshipId}`,
                              fromLabel: 'Projects',
                              internshipId: selectedInternshipId,
                              projectId: proj.project_id
                            }
                          }
                        )
                      }
                      className="px-3.5 py-2 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-semibold rounded-xl shadow-lg shadow-purple-600/20 transition-all flex items-center gap-1.5 cursor-pointer"
                    >
                      <Sparkles className="w-3.5 h-3.5" />
                      <span>Simulate Completion</span>
                    </button>
                  </div>
                </motion.div>
              ))}
            </div>
          )}

          {/* SEPARATE NON-PROJECT SKILLS TO IMPROVE DISPLAY */}
          {((data.soft_skills_to_improve && data.soft_skills_to_improve.length > 0) ||
            (data.operational_skills_to_improve && data.operational_skills_to_improve.length > 0)) && (
            <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-4">
              <h3 className="text-base font-bold font-heading text-slate-200">
                Additional Skills to Improve (Non-Project Competencies)
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {data.soft_skills_to_improve && data.soft_skills_to_improve.length > 0 && (
                  <div className="p-4 bg-slate-900/80 rounded-2xl border border-slate-800 space-y-2">
                    <span className="text-xs font-bold text-emerald-400 flex items-center gap-1.5">
                      <Brain className="w-4 h-4" />
                      Soft Skills to Practice:
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {data.soft_skills_to_improve.map((s) => (
                        <span key={s} className="px-2.5 py-1 text-xs font-semibold bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 rounded-lg">
                          • {s}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {data.operational_skills_to_improve && data.operational_skills_to_improve.length > 0 && (
                  <div className="p-4 bg-slate-900/80 rounded-2xl border border-slate-800 space-y-2">
                    <span className="text-xs font-bold text-amber-400 flex items-center gap-1.5">
                      <ShieldCheck className="w-4 h-4" />
                      Operational Requirements:
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {data.operational_skills_to_improve.map((s) => (
                        <span key={s} className="px-2.5 py-1 text-xs font-semibold bg-amber-500/10 text-amber-300 border border-amber-500/20 rounded-lg">
                          • {s}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* BOTTOM NAVIGATION ACTIONS BAR */}
          <div className="glass-card p-6 rounded-2xl border border-slate-800 flex flex-col sm:flex-row items-center justify-between gap-4 mt-6">
            <div>
              <h4 className="text-sm font-bold text-slate-100">Next Steps & Related Workflows</h4>
              <p className="text-xs text-slate-400">
                Return to your detailed skill gap evaluation, review the internship posting, or simulate hypothetical readiness scores.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3 w-full sm:w-auto">
              <button
                type="button"
                onClick={() =>
                  navigate(`/skill-gap?internship_id=${selectedInternshipId}`, {
                    state: {
                      from: `/projects?internship_id=${selectedInternshipId}`,
                      fromLabel: 'Projects',
                      internshipId: selectedInternshipId
                    }
                  })
                }
                className="flex-1 sm:flex-initial px-4 py-2.5 bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 font-semibold text-xs rounded-xl border border-amber-500/30 flex items-center justify-center gap-2 transition-all cursor-pointer"
              >
                <Target className="w-4 h-4 text-amber-400" />
                <span>View Skill Gap Report</span>
              </button>
              <button
                type="button"
                onClick={() =>
                  navigate(`/internships/${selectedInternshipId}`, {
                    state: {
                      from: `/projects?internship_id=${selectedInternshipId}`,
                      fromLabel: 'Projects'
                    }
                  })
                }
                className="flex-1 sm:flex-initial px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-slate-200 text-xs font-semibold rounded-xl border border-slate-800 flex items-center justify-center gap-2 transition-colors cursor-pointer"
              >
                <span>Internship Details</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                onClick={() =>
                  navigate(`/what-if?internship_id=${selectedInternshipId}`, {
                    state: {
                      from: `/projects?internship_id=${selectedInternshipId}`,
                      fromLabel: 'Projects',
                      internshipId: selectedInternshipId
                    }
                  })
                }
                className="flex-1 sm:flex-initial px-4 py-2.5 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white text-xs font-semibold rounded-xl shadow-lg shadow-purple-600/20 flex items-center justify-center gap-2 transition-all cursor-pointer"
              >
                <Sparkles className="w-4 h-4" />
                <span>What-If Simulator</span>
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
