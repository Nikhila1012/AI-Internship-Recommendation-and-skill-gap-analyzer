import React, { useEffect, useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Briefcase,
  TrendingUp,
  Target,
  FolderGit2,
  Sparkles,
  ArrowRight,
  CheckCircle2,
  XCircle,
  MapPin,
  Building2,
  ChevronRight,
  AlertCircle,
  ExternalLink,
  Layers,
  Columns,
  Grid,
  Search
} from 'lucide-react';
import { useProfile } from '../context/ProfileContext';
import { getAllRecommendations } from '../api/students';
import { ApplicationStatusControl } from '../components/ApplicationStatusControl';
import { StatusBadge, DeadlineDisplayBadge } from '../utils/statusUtils';
import type { AllRecommendationsResponse, InternshipRecommendation } from '../types';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { activeProfile, activeProfileId, loading: profileLoading } = useProfile();
  const [recommendationsData, setRecommendationsData] = useState<AllRecommendationsResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Source tab filter & layout mode
  const [sourceFilter, setSourceFilter] = useState<'all' | 'adzuna' | 'unstop'>('all');
  const [viewLayout, setViewLayout] = useState<'tabs' | 'dual'>('tabs');
  const [searchTerm, setSearchTerm] = useState<string>('');
  const [displayLimit, setDisplayLimit] = useState<number>(6);

  useEffect(() => {
    async function loadData() {
      if (!activeProfileId) return;
      setLoading(true);
      setError(null);
      try {
        const res = await getAllRecommendations(activeProfileId);
        setRecommendationsData(res);
      } catch (err: any) {
        setError(err.message || 'Failed to fetch recommendations');
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [activeProfileId]);

  const recommendations = useMemo(() => recommendationsData?.recommendations || [], [recommendationsData]);

  // Source classification helpers
  const isUnstop = (src?: string) => (src || '').toUpperCase().includes('UNSTOP');
  const isAdzuna = (src?: string) => (src || '').toUpperCase().includes('ADZUNA');
  const isItemActive = (r: InternshipRecommendation) =>
    r.is_active !== false &&
    r.application_status !== 'expired' &&
    r.application_status !== 'closed' &&
    (!r.deadline || new Date(r.deadline).getTime() >= new Date().getTime());

  const activeRecommendations = useMemo(() => {
    return recommendations.filter(isItemActive);
  }, [recommendations]);

  const activeAdzunaRecommendations = useMemo(() => {
    return activeRecommendations.filter((r) => isAdzuna(r.source));
  }, [activeRecommendations]);

  const activeUnstopRecommendations = useMemo(() => {
    return activeRecommendations.filter((r) => isUnstop(r.source));
  }, [activeRecommendations]);

  const adzunaRecommendations = useMemo(() => {
    return recommendations.filter((r) => isAdzuna(r.source));
  }, [recommendations]);

  const unstopRecommendations = useMemo(() => {
    return recommendations.filter((r) => isUnstop(r.source));
  }, [recommendations]);

  // Overall statistics
  const numericScores = useMemo(() => {
    return recommendations
      .map((r) => (typeof r.readiness_score === 'number' ? r.readiness_score : null))
      .filter((s): s is number => s !== null);
  }, [recommendations]);

  const avgReadiness = numericScores.length > 0
    ? Math.round(numericScores.reduce((acc, s) => acc + s, 0) / numericScores.length)
    : 0;

  const adzunaAvg = useMemo(() => {
    const scores = adzunaRecommendations
      .map((r) => (typeof r.readiness_score === 'number' ? r.readiness_score : null))
      .filter((s): s is number => s !== null);
    return scores.length > 0 ? Math.round(scores.reduce((acc, s) => acc + s, 0) / scores.length) : 0;
  }, [adzunaRecommendations]);

  const unstopAvg = useMemo(() => {
    const scores = unstopRecommendations
      .map((r) => (typeof r.readiness_score === 'number' ? r.readiness_score : null))
      .filter((s): s is number => s !== null);
    return scores.length > 0 ? Math.round(scores.reduce((acc, s) => acc + s, 0) / scores.length) : 0;
  }, [unstopRecommendations]);

  const totalSkillGaps = useMemo(() => {
    return new Set(recommendations.flatMap((r) => r.missing_skills)).size;
  }, [recommendations]);

  // Top match opportunity: resolves highest readiness score opportunity
  const topMatchOpportunity = useMemo(() => {
    if (recommendations.length === 0) return null;
    return (
      [...recommendations].sort((a, b) => {
        const scoreA = typeof a.readiness_score === 'number' ? a.readiness_score : -1;
        const scoreB = typeof b.readiness_score === 'number' ? b.readiness_score : -1;
        return scoreB - scoreA;
      })[0] || recommendations[0]
    );
  }, [recommendations]);

  // Filtered recommendations for Tab view
  const filteredRecommendations = useMemo(() => {
    let list = recommendations;
    if (sourceFilter === 'adzuna') {
      list = adzunaRecommendations;
    } else if (sourceFilter === 'unstop') {
      list = unstopRecommendations;
    }

    if (searchTerm.trim()) {
      const q = searchTerm.toLowerCase().trim();
      list = list.filter(
        (r) =>
          r.title.toLowerCase().includes(q) ||
          r.company.toLowerCase().includes(q) ||
          r.domain.toLowerCase().includes(q) ||
          r.location.toLowerCase().includes(q) ||
          r.matched_skills.some((s) => s.toLowerCase().includes(q))
      );
    }
    return list;
  }, [recommendations, sourceFilter, adzunaRecommendations, unstopRecommendations, searchTerm]);

  if (profileLoading || loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-28 bg-slate-900/60 rounded-3xl border border-slate-800" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-32 bg-slate-900/60 rounded-2xl border border-slate-800" />
          ))}
        </div>
        <div className="h-96 bg-slate-900/60 rounded-3xl border border-slate-800" />
      </div>
    );
  }

  // Helper to render an internship recommendation card
  const renderCard = (item: InternshipRecommendation) => {
    const unstop = isUnstop(item.source);
    const adzuna = isAdzuna(item.source);

    return (
      <motion.div
        key={item.internship_id}
        layout
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.98 }}
        whileHover={{ y: -3 }}
        className="glass-card glass-card-hover p-5 md:p-6 rounded-2xl border border-slate-800/90 flex flex-col justify-between space-y-4 hover:border-slate-700 transition-all shadow-lg relative focus-within:z-30 hover:z-20"
      >
        <div>
          <div className="flex items-start justify-between gap-3">
            <div className="space-y-1.5 flex-1 min-w-0">
              <div className="flex items-center gap-1.5 flex-wrap">
                <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-md bg-slate-800 text-indigo-400 border border-slate-700/60">
                  {item.domain}
                </span>

                {/* Platform Badge */}
                {unstop ? (
                  <span className="inline-flex items-center gap-1 text-[10px] font-bold px-2.5 py-0.5 rounded-md bg-amber-500/10 text-amber-300 border border-amber-500/30">
                    <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
                    UNSTOP
                  </span>
                ) : adzuna ? (
                  <span className="inline-flex items-center gap-1 text-[10px] font-bold px-2.5 py-0.5 rounded-md bg-cyan-500/10 text-cyan-300 border border-cyan-500/30">
                    <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-pulse" />
                    ADZUNA
                  </span>
                ) : (
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded-md bg-slate-800 text-slate-300 border border-slate-700">
                    {item.source || 'OPPORTUNITY'}
                  </span>
                )}

                <StatusBadge item={item} />
                <DeadlineDisplayBadge deadline={item.deadline} deadlineDisplay={item.deadline_display} isExpired={!isItemActive(item)} />
              </div>

              <h3 className="text-base md:text-lg font-bold text-slate-100 hover:text-indigo-300 transition-colors line-clamp-1 mt-1">
                {item.title}
              </h3>

              <div className="flex items-center gap-3 text-xs text-slate-400">
                <span className="flex items-center gap-1 truncate">
                  <Building2 className="w-3.5 h-3.5 text-slate-500 flex-shrink-0" />
                  <span className="truncate">{item.company}</span>
                </span>
                <span className="flex items-center gap-1 truncate">
                  <MapPin className="w-3.5 h-3.5 text-slate-500 flex-shrink-0" />
                  <span className="truncate">{item.location}</span>
                </span>
              </div>
            </div>

            {/* READINESS PROGRESS RING / BADGE */}
            <div className="flex flex-col items-center flex-shrink-0">
              <div
                className={`w-13 h-13 md:w-14 md:h-14 rounded-full flex items-center justify-center border-4 font-bold text-xs md:text-sm font-heading ${
                  typeof item.readiness_score === 'number'
                    ? item.readiness_score >= 70
                      ? 'border-emerald-500 text-emerald-400 bg-emerald-500/10 shadow-lg shadow-emerald-500/10'
                      : item.readiness_score >= 40
                      ? 'border-amber-500 text-amber-400 bg-amber-500/10 shadow-lg shadow-amber-500/10'
                      : 'border-rose-500 text-rose-400 bg-rose-500/10 shadow-lg shadow-rose-500/10'
                    : 'border-slate-600 text-slate-400 bg-slate-800/40'
                }`}
              >
                {typeof item.readiness_score === 'number' ? `${item.readiness_score}%` : 'N/A'}
              </div>
              <span className="text-[10px] text-slate-400 mt-1 font-medium">Readiness</span>
            </div>
          </div>

          {/* MATCHED & MISSING SKILLS CHIPS */}
          <div className="mt-3.5 space-y-2">
            <div>
              <p className="text-[11px] font-semibold text-slate-400 mb-1 flex items-center gap-1">
                <CheckCircle2 className="w-3 h-3 text-emerald-400 flex-shrink-0" />
                <span>Matched Skills ({item.matched_skills.length}):</span>
              </p>
              <div className="flex flex-wrap gap-1.5">
                {item.matched_skills.length > 0 ? (
                  item.matched_skills.slice(0, 4).map((skill) => (
                    <span
                      key={skill}
                      className="px-2 py-0.5 text-[11px] font-medium bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 rounded-md"
                    >
                      {skill}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-500 italic">None matched yet</span>
                )}
                {item.matched_skills.length > 4 && (
                  <span className="px-1.5 py-0.5 text-[10px] text-slate-400 bg-slate-800/80 rounded">
                    +{item.matched_skills.length - 4} more
                  </span>
                )}
              </div>
            </div>

            <div>
              <p className="text-[11px] font-semibold text-slate-400 mb-1 flex items-center gap-1">
                <XCircle className="w-3 h-3 text-rose-400 flex-shrink-0" />
                <span>Missing Skills ({item.missing_skills.length}):</span>
              </p>
              <div className="flex flex-wrap gap-1.5">
                {item.missing_skills.length > 0 ? (
                  item.missing_skills.slice(0, 4).map((skill) => (
                    <span
                      key={skill}
                      className="px-2 py-0.5 text-[11px] font-medium bg-rose-500/10 text-rose-300 border border-rose-500/20 rounded-md"
                    >
                      {skill}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-emerald-400 font-medium">100% Skill Coverage!</span>
                )}
                {item.missing_skills.length > 4 && (
                  <span className="px-1.5 py-0.5 text-[10px] text-slate-400 bg-slate-800/80 rounded">
                    +{item.missing_skills.length - 4} more
                  </span>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* ACTION BUTTONS */}
        <div className="pt-3 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <ApplicationStatusControl
              internshipId={item.internship_id}
              internshipTitle={item.title}
              size="sm"
            />

            <button
              onClick={() =>
                navigate(`/internships/${item.internship_id}`, {
                  state: { from: '/dashboard', fromLabel: 'Dashboard' }
                })
              }
              className="text-indigo-400 hover:text-indigo-300 font-medium flex items-center gap-1 transition-colors cursor-pointer"
            >
              <span>View Details</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </button>

            {item.application_url && (
              <a
                href={item.application_url}
                target="_blank"
                rel="noopener noreferrer"
                className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition-all ${
                  unstop
                    ? 'bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border-amber-500/30'
                    : 'bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-300 border-cyan-500/30'
                }`}
                title="Apply on Official Portal (opens in new tab)"
              >
                <span>Apply</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            )}
          </div>

          <button
            onClick={() =>
              navigate(`/projects?internship_id=${item.internship_id}`, {
                state: {
                  from: '/dashboard',
                  fromLabel: 'Dashboard',
                  internshipId: item.internship_id
                }
              })
            }
            className="px-3 py-1.5 bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 border border-indigo-500/30 rounded-lg transition-colors flex items-center gap-1.5 cursor-pointer"
          >
            <FolderGit2 className="w-3 h-3" />
            <span>Recommend Projects</span>
          </button>
        </div>
      </motion.div>
    );
  };

  return (
    <div className="space-y-8 pb-12">
      {/* WELCOME BANNER */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800/80 bg-gradient-to-r from-indigo-950/40 via-slate-900/60 to-slate-900/80 relative overflow-hidden">
        <div className="absolute top-0 right-0 w-96 h-96 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none" />
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-300 text-xs font-semibold mb-3 border border-indigo-500/20">
              <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
              <span>Multi-Platform AI Career Analytics Active</span>
            </div>
            <h1 className="text-2xl md:text-3xl font-extrabold font-heading text-white tracking-tight">
              Welcome back, {activeProfile?.name || 'Student'}! 👋
            </h1>
            <p className="text-sm text-slate-400 mt-1 max-w-2xl">
              Real-time opportunities aggregated and ranked for you from{' '}
              <span className="text-cyan-300 font-semibold">Adzuna Jobs</span> and{' '}
              <span className="text-amber-300 font-semibold">Unstop Internships</span>.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={() => navigate('/what-if', { state: { from: '/dashboard', fromLabel: 'Dashboard' } })}
              className="px-5 py-3 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white font-semibold text-sm rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center justify-center gap-2 whitespace-nowrap cursor-pointer"
            >
              <Sparkles className="w-4 h-4" />
              <span>Launch What-If Simulator</span>
            </button>
          </div>
        </div>
      </div>

      {/* ERROR NOTICE IF ANY */}
      {error && (
        <div className="p-4 bg-rose-500/10 border border-rose-500/20 text-rose-300 text-sm rounded-xl flex items-center gap-3">
          <AlertCircle className="w-5 h-5 text-rose-400 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* STATS CARDS GRID */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* STAT 1: ACTIVE OPPORTUNITIES WITH SOURCE BREAKDOWN */}
        <div className="glass-card p-5 rounded-2xl border border-slate-800 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400 font-medium">Active Opportunities</p>
              <h3 className="text-2xl font-bold font-heading text-white mt-1">
                {activeRecommendations.length}
              </h3>
            </div>
            <div className="p-3 bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 rounded-xl">
              <Briefcase className="w-6 h-6" />
            </div>
          </div>
          {/* Adzuna & Unstop Breakdown Pills */}
          <div className="mt-3 pt-2.5 border-t border-slate-800/80 flex items-center justify-between text-[11px]">
            <div className="flex items-center gap-1.5" title="Active Adzuna Opportunities">
              <span className="w-2 h-2 rounded-full bg-cyan-400" />
              <span className="text-slate-400">Adzuna:</span>
              <span className="font-bold text-cyan-300">{activeAdzunaRecommendations.length}</span>
            </div>
            <span className="text-slate-700">|</span>
            <div className="flex items-center gap-1.5" title="Active Unstop Internships">
              <span className="w-2 h-2 rounded-full bg-amber-400" />
              <span className="text-slate-400">Unstop:</span>
              <span className="font-bold text-amber-300">{activeUnstopRecommendations.length}</span>
            </div>
          </div>
        </div>

        {/* STAT 2: AVERAGE READINESS */}
        <div className="glass-card p-5 rounded-2xl border border-slate-800 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400 font-medium">Average Readiness</p>
              <h3 className="text-2xl font-bold font-heading text-emerald-400 mt-1">
                {avgReadiness}%
              </h3>
            </div>
            <div className="p-3 bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 rounded-xl">
              <TrendingUp className="w-6 h-6" />
            </div>
          </div>
          <div className="mt-3 pt-2.5 border-t border-slate-800/80 flex items-center justify-between text-[11px] text-slate-400">
            <span>Adzuna avg: <strong className="text-cyan-300">{adzunaAvg}%</strong></span>
            <span className="text-slate-700">|</span>
            <span>Unstop avg: <strong className="text-amber-300">{unstopAvg}%</strong></span>
          </div>
        </div>

        {/* STAT 3: IDENTIFIED SKILL GAPS */}
        <div className="glass-card p-5 rounded-2xl border border-slate-800 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400 font-medium">Unique Skill Gaps</p>
              <h3 className="text-2xl font-bold font-heading text-amber-400 mt-1">
                {totalSkillGaps}
              </h3>
            </div>
            <div className="p-3 bg-amber-500/10 border border-amber-500/20 text-amber-400 rounded-xl">
              <Target className="w-6 h-6" />
            </div>
          </div>
          <div className="mt-3 pt-2.5 border-t border-slate-800/80 text-[11px] text-slate-500">
            <span>Skills to target with learning & projects</span>
          </div>
        </div>

        {/* STAT 4: TOP MATCH */}
        <div className="glass-card p-5 rounded-2xl border border-slate-800 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400 font-medium">Top Match Score</p>
              <h3 className="text-2xl font-bold font-heading text-indigo-400 mt-1 truncate max-w-[130px]">
                {topMatchOpportunity
                  ? typeof topMatchOpportunity.readiness_score === 'number'
                    ? `${topMatchOpportunity.readiness_score}%`
                    : 'N/A'
                  : 'N/A'}
              </h3>
            </div>
            <div className="p-3 bg-purple-500/10 border border-purple-500/20 text-purple-400 rounded-xl">
              <FolderGit2 className="w-6 h-6" />
            </div>
          </div>
          <div className="mt-3 pt-2.5 border-t border-slate-800/80 text-[11px] text-slate-400 truncate">
            {topMatchOpportunity ? (
              <span className="truncate block" title={topMatchOpportunity.title}>
                Top: <strong className="text-slate-300">{topMatchOpportunity.title}</strong>
              </span>
            ) : (
              <span>No active matches yet</span>
            )}
          </div>
        </div>
      </div>

      {/* TOP OPPORTUNITIES SHOWCASE WITH ADZUNA & UNSTOP CONTROLS */}
      <div className="space-y-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 border-b border-slate-800/80 pb-5">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xl md:text-2xl font-extrabold font-heading text-white">
                Top Active Recommendations
              </h2>
              <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                {recommendations.length} Live
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Personalized readiness rankings across both verified industry networks
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {/* SEARCH INPUT */}
            <div className="relative min-w-[180px]">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="text"
                placeholder="Search roles or skills..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-8 pr-3 py-1.5 bg-slate-900/80 border border-slate-800 rounded-xl text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-colors"
              />
            </div>

            {/* VIEW LAYOUT SWITCHER */}
            <div className="flex items-center p-1 bg-slate-900 border border-slate-800 rounded-xl">
              <button
                onClick={() => setViewLayout('tabs')}
                className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all ${
                  viewLayout === 'tabs'
                    ? 'bg-indigo-600 text-white shadow-md'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
                title="Tabbed Filter View"
              >
                <Grid className="w-3.5 h-3.5" />
                <span>Grid</span>
              </button>
              <button
                onClick={() => setViewLayout('dual')}
                className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-all ${
                  viewLayout === 'dual'
                    ? 'bg-indigo-600 text-white shadow-md'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
                title="Side-by-side Dual View (Adzuna vs Unstop)"
              >
                <Columns className="w-3.5 h-3.5" />
                <span>Side-by-Side</span>
              </button>
            </div>

            {/* VIEW ALL INTERNSHIPS LINK */}
            <button
              onClick={() => navigate('/internships', { state: { from: '/dashboard', fromLabel: 'Dashboard' } })}
              className="px-3.5 py-1.5 text-xs font-semibold text-indigo-400 hover:text-indigo-300 bg-indigo-500/10 hover:bg-indigo-500/20 border border-indigo-500/20 rounded-xl flex items-center gap-1.5 transition-colors cursor-pointer"
            >
              <span>Explore All</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* LAYOUT OPTION A: TABBED / FILTER VIEW */}
        {viewLayout === 'tabs' && (
          <div className="space-y-6">
            {/* SOURCE FILTER TABS */}
            <div className="flex items-center gap-2 overflow-x-auto pb-1">
              {/* ALL TAB */}
              <button
                onClick={() => {
                  setSourceFilter('all');
                  setDisplayLimit(6);
                }}
                className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-2 border transition-all whitespace-nowrap ${
                  sourceFilter === 'all'
                    ? 'bg-indigo-600 text-white border-indigo-500 shadow-lg shadow-indigo-600/25'
                    : 'bg-slate-900/60 hover:bg-slate-900 text-slate-400 hover:text-slate-200 border-slate-800'
                }`}
              >
                <Layers className="w-3.5 h-3.5" />
                <span>All Sources</span>
                <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${
                  sourceFilter === 'all' ? 'bg-indigo-700 text-white' : 'bg-slate-800 text-slate-400'
                }`}>
                  {recommendations.length}
                </span>
              </button>

              {/* ADZUNA TAB */}
              <button
                onClick={() => {
                  setSourceFilter('adzuna');
                  setDisplayLimit(6);
                }}
                className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-2 border transition-all whitespace-nowrap ${
                  sourceFilter === 'adzuna'
                    ? 'bg-cyan-600 text-white border-cyan-500 shadow-lg shadow-cyan-600/25'
                    : 'bg-slate-900/60 hover:bg-slate-900 text-slate-400 hover:text-cyan-300 border-slate-800'
                }`}
              >
                <span className="w-2 h-2 rounded-full bg-cyan-400" />
                <span>Adzuna Jobs</span>
                <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${
                  sourceFilter === 'adzuna' ? 'bg-cyan-700 text-white' : 'bg-slate-800 text-cyan-400'
                }`}>
                  {adzunaRecommendations.length}
                </span>
              </button>

              {/* UNSTOP TAB */}
              <button
                onClick={() => {
                  setSourceFilter('unstop');
                  setDisplayLimit(6);
                }}
                className={`px-4 py-2 rounded-xl text-xs font-bold flex items-center gap-2 border transition-all whitespace-nowrap ${
                  sourceFilter === 'unstop'
                    ? 'bg-amber-600 text-white border-amber-500 shadow-lg shadow-amber-600/25'
                    : 'bg-slate-900/60 hover:bg-slate-900 text-slate-400 hover:text-amber-300 border-slate-800'
                }`}
              >
                <span className="w-2 h-2 rounded-full bg-amber-400" />
                <span>Unstop Internships</span>
                <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${
                  sourceFilter === 'unstop' ? 'bg-amber-700 text-white' : 'bg-slate-800 text-amber-400'
                }`}>
                  {unstopRecommendations.length}
                </span>
              </button>
            </div>

            {/* CARDS GRID */}
            {filteredRecommendations.length === 0 ? (
              <div className="glass-card p-12 rounded-3xl text-center text-slate-400 border border-slate-800 space-y-3">
                <AlertCircle className="w-8 h-8 text-slate-500 mx-auto" />
                <p className="text-sm font-medium">
                  {searchTerm
                    ? `No matching opportunities found for "${searchTerm}".`
                    : 'No active recommendations available for this source filter.'}
                </p>
                <button
                  onClick={() => {
                    setSearchTerm('');
                    setSourceFilter('all');
                  }}
                  className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-indigo-300 rounded-xl transition-colors"
                >
                  Clear Filters
                </button>
              </div>
            ) : (
              <div className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <AnimatePresence>
                    {filteredRecommendations.slice(0, displayLimit).map((item) => renderCard(item))}
                  </AnimatePresence>
                </div>

                {/* SHOW MORE / VIEW ALL BUTTONS */}
                <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-2">
                  <span className="text-xs text-slate-400">
                    Showing {Math.min(displayLimit, filteredRecommendations.length)} of {filteredRecommendations.length} opportunities
                  </span>

                  <div className="flex items-center gap-3">
                    {filteredRecommendations.length > displayLimit && (
                      <button
                        onClick={() => setDisplayLimit((prev) => prev + 6)}
                        className="px-4 py-2 bg-slate-900 hover:bg-slate-800 border border-slate-800 text-xs font-semibold text-slate-200 rounded-xl transition-all"
                      >
                        Show More on Dashboard
                      </button>
                    )}

                    <button
                      onClick={() =>
                        navigate(
                          sourceFilter === 'adzuna'
                            ? '/internships?source=Adzuna'
                            : sourceFilter === 'unstop'
                            ? '/internships?source=Unstop'
                            : '/internships',
                          { state: { from: '/dashboard', fromLabel: 'Dashboard' } }
                        )
                      }
                      className="px-4 py-2 bg-indigo-600/20 hover:bg-indigo-600/30 border border-indigo-500/30 text-xs font-semibold text-indigo-300 rounded-xl flex items-center gap-1.5 transition-all cursor-pointer"
                    >
                      <span>
                        Browse in Internship Finder
                        {sourceFilter === 'adzuna'
                          ? ' (Adzuna)'
                          : sourceFilter === 'unstop'
                          ? ' (Unstop)'
                          : ''}
                      </span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* LAYOUT OPTION B: SIDE-BY-SIDE DUAL VIEW (ADZUNA & UNSTOP TOGETHER) */}
        {viewLayout === 'dual' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* COLUMN 1: ADZUNA OPPORTUNITIES */}
            <div className="space-y-4">
              <div className="p-4 rounded-2xl bg-gradient-to-r from-cyan-950/40 to-slate-900/60 border border-cyan-500/20 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-400">
                    <Briefcase className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-white flex items-center gap-2">
                      <span>Adzuna Opportunities</span>
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-cyan-500/20 text-cyan-300 border border-cyan-500/30">
                        {adzunaRecommendations.length}
                      </span>
                    </h3>
                    <p className="text-xs text-slate-400">
                      Average Readiness: <span className="text-cyan-300 font-semibold">{adzunaAvg}%</span>
                    </p>
                  </div>
                </div>

                <button
                  onClick={() => navigate('/internships?source=Adzuna', { state: { from: '/dashboard', fromLabel: 'Dashboard' } })}
                  className="text-xs font-medium text-cyan-400 hover:text-cyan-300 flex items-center gap-1 transition-colors cursor-pointer"
                >
                  <span>All Adzuna</span>
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>

              {adzunaRecommendations.length === 0 ? (
                <div className="glass-card p-8 rounded-2xl text-center text-slate-400 border border-slate-800 text-xs">
                  No Adzuna opportunities match current profile criteria.
                </div>
              ) : (
                <div className="space-y-4">
                  {adzunaRecommendations.slice(0, 4).map((item) => renderCard(item))}
                </div>
              )}
            </div>

            {/* COLUMN 2: UNSTOP INTERNSHIPS */}
            <div className="space-y-4">
              <div className="p-4 rounded-2xl bg-gradient-to-r from-amber-950/40 to-slate-900/60 border border-amber-500/20 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-400">
                    <Sparkles className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-white flex items-center gap-2">
                      <span>Unstop Internships</span>
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 border border-amber-500/30">
                        {unstopRecommendations.length}
                      </span>
                    </h3>
                    <p className="text-xs text-slate-400">
                      Average Readiness: <span className="text-amber-300 font-semibold">{unstopAvg}%</span>
                    </p>
                  </div>
                </div>

                <button
                  onClick={() => navigate('/internships?source=Unstop', { state: { from: '/dashboard', fromLabel: 'Dashboard' } })}
                  className="text-xs font-medium text-amber-400 hover:text-amber-300 flex items-center gap-1 transition-colors cursor-pointer"
                >
                  <span>All Unstop</span>
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>

              {unstopRecommendations.length === 0 ? (
                <div className="glass-card p-8 rounded-2xl text-center text-slate-400 border border-slate-800 text-xs">
                  No Unstop internships match current profile criteria.
                </div>
              ) : (
                <div className="space-y-4">
                  {unstopRecommendations.slice(0, 4).map((item) => renderCard(item))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
