import React, { useEffect, useState } from 'react';
import { useParams, useNavigate, useLocation } from 'react-router-dom';
import {
  Building2,
  MapPin,
  Clock,
  GraduationCap,
  CheckCircle2,
  XCircle,
  Sparkles,
  FolderGit2,
  Target,
  ExternalLink,
  Globe,
  AlertCircle,
  ShieldCheck,
  UserCheck,
  RefreshCw
} from 'lucide-react';
import { useProfile } from '../context/ProfileContext';
import { useApplicationTracker } from '../context/ApplicationTrackerContext';
import { getInternshipById } from '../api/internships';
import { getSingleRecommendation } from '../api/students';
import { FormattedDescription } from '../utils/descriptionUtils';
import { ApplicationStatusControl } from '../components/ApplicationStatusControl';
import { NavigationHeader } from '../components/NavigationHeader';
import { StatusBadge, DeadlineDisplayBadge, evaluateClientInternshipStatus } from '../utils/statusUtils';
import type { Internship, SingleRecommendationResponse } from '../types';

export const InternshipDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const { activeProfileId, activeProfile } = useProfile();
  const { getStatus, getStatusDetails, syncUnstopStatus, verifyWithApplicationId, isSyncing } = useApplicationTracker();

  const [internship, setInternship] = useState<Internship | null>(null);
  const [recommendation, setRecommendation] = useState<SingleRecommendationResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Modal state for entering genuine Unstop Application ID
  const [isVerifyModalOpen, setIsVerifyModalOpen] = useState<boolean>(false);
  const [enteredAppId, setEnteredAppId] = useState<string>('');
  const [isVerifyingId, setIsVerifyingId] = useState<boolean>(false);
  const [verifyError, setVerifyError] = useState<string | null>(null);

  useEffect(() => {
    async function loadDetail() {
      if (!id) return;
      // Single source of truth: reset previous state immediately to prevent stale data
      setInternship(null);
      setRecommendation(null);
      setLoading(true);
      setError(null);
      try {
        const found = await getInternshipById(id);
        setInternship(found);

        if (activeProfileId) {
          try {
            const rec = await getSingleRecommendation(activeProfileId, id);
            setRecommendation(rec);
          } catch (recErr) {
            console.warn('Could not load single recommendation:', recErr);
          }
        }
      } catch (err: any) {
        setError(err.message || 'Failed to load internship details');
      } finally {
        setLoading(false);
      }
    }
    loadDetail();
  }, [id, activeProfileId]);

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-10 w-32 bg-slate-900 rounded-xl" />
        <div className="h-64 bg-slate-900/60 rounded-2xl border border-slate-800" />
        <div className="h-48 bg-slate-900/60 rounded-2xl border border-slate-800" />
      </div>
    );
  }

  if (error || !internship) {
    return (
      <div className="glass-card p-8 rounded-2xl text-center space-y-4 border border-rose-500/20">
        <p className="text-rose-300">{error || 'Internship not found'}</p>
        <button
          onClick={() => navigate('/internships')}
          className="px-4 py-2 bg-slate-800 text-slate-200 rounded-xl text-xs font-semibold hover:bg-slate-700 transition-colors"
        >
          Back to Internship Catalog
        </button>
      </div>
    );
  }

  const totalRequiredSkills = recommendation?.total_required_skills ?? (internship.required_skills?.length || 0);
  const hasValidatedRequirements = totalRequiredSkills > 0 && recommendation?.requirements_status !== 'unavailable';
  const score = recommendation?.readiness_score ?? 0;
  const applyUrl = internship.application_url || internship.source?.source_url || '';
  const currentStatus = id ? getStatus(id) : null;
  const statusDetails = id ? getStatusDetails(id) : null;
  const isVerified = statusDetails?.is_verified ?? false;
  const isSyncActive = id ? !!isSyncing[id] : false;

  const handleVerifyWithId = async () => {
    if (!id || !enteredAppId.trim()) return;
    setIsVerifyingId(true);
    setVerifyError(null);
    try {
      const res = await verifyWithApplicationId(id, enteredAppId.trim(), internship.title);
      if (res.success) {
        setIsVerifyModalOpen(false);
      } else {
        setVerifyError(res.message || 'Could not verify Unstop Application ID');
      }
    } catch (err: any) {
      setVerifyError(err.message || 'Failed to verify Application ID');
    } finally {
      setIsVerifyingId(false);
    }
  };

  const originPath = location.state?.from || '/internships';
  const originLabel = location.state?.fromLabel || 'Internships';

  return (
    <div className="space-y-6 pb-12">
      {/* CONTEXT-AWARE NAVIGATION HEADER & BREADCRUMBS */}
      <NavigationHeader
        backTo={originPath}
        backLabel={`Back to ${originLabel}`}
        breadcrumbs={[
          { label: originLabel, to: originPath },
          { label: `${internship.company || 'Opportunity'} — ${internship.display_role_title || internship.title}` }
        ]}
      />

      {/* TOP SUMMARY HERO CARD */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 relative overflow-hidden space-y-6">
        <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-6">
          <div className="space-y-4 flex-1 min-w-0">
            {/* BADGES ROW */}
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-bold uppercase tracking-wider px-2.5 py-1 rounded-lg bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
                {internship.domain}
              </span>
              <StatusBadge item={internship} size="sm" />
              <span className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-slate-800 text-slate-300">
                {internship.internship_type}
              </span>
              <span className="text-xs font-semibold px-2.5 py-1 rounded-lg bg-slate-900 text-cyan-400 border border-slate-800 flex items-center gap-1.5">
                <Globe className="w-3.5 h-3.5" />
                <span>Source: {
                  internship.source?.name === 'UNSTOP_JOBS' ? 'Unstop' :
                  internship.source?.name === 'ADZUNA_JOBS' ? 'Adzuna' :
                  internship.source?.name === 'ARBEITNOW_JOBS' ? 'Arbeitnow' :
                  (internship.source?.name || 'API')
                }</span>
              </span>
              <DeadlineDisplayBadge
                deadline={internship.deadline}
                deadlineDisplay={internship.deadline_display}
                isExpired={evaluateClientInternshipStatus(internship).isExpired}
              />
            </div>

            {/* CLOSED WARNING IF INACTIVE OR EXPIRED */}
            {!evaluateClientInternshipStatus(internship).isOpen && (
              <div className="p-4 bg-rose-500/10 border border-rose-500/20 rounded-2xl flex items-center gap-3 text-rose-300 text-sm">
                <AlertCircle className="w-5 h-5 text-rose-400 shrink-0" />
                <div>
                  <strong className="font-semibold block">
                    {evaluateClientInternshipStatus(internship).isExpired
                      ? 'This internship application deadline has passed.'
                      : 'This internship opportunity is closed or no longer available.'}
                  </strong>
                  <span className="text-xs text-rose-400/80">
                    {evaluateClientInternshipStatus(internship).isExpired
                      ? `Applications closed on ${evaluateClientInternshipStatus(internship).deadlineDisplay || 'its closing date'}. Explore our active catalog listings instead.`
                      : 'This position has been closed by the host employer. Explore our active catalog listings instead.'}
                  </span>
                </div>
              </div>
            )}

            {/* TITLE & COMPANY INFO */}
            <div>
              <h1 className="text-2xl md:text-3xl font-extrabold font-heading text-white tracking-tight">
                {internship.display_role_title || internship.title}
              </h1>
              {internship.display_role_title && internship.display_role_title !== internship.title && (
                <p className="text-xs text-slate-400 font-mono mt-1">
                  Source Title: {internship.title}
                </p>
              )}
              <div className="flex flex-wrap items-center gap-4 text-sm text-slate-400 mt-2">
                <span className="flex items-center gap-1.5 font-medium text-slate-200">
                  <Building2 className="w-4 h-4 text-indigo-400" />
                  {internship.company}
                </span>
                <span className="flex items-center gap-1.5">
                  <MapPin className="w-4 h-4 text-slate-500" />
                  {internship.location}
                </span>
                <span className="flex items-center gap-1.5">
                  <Clock className="w-4 h-4 text-slate-500" />
                  {internship.duration}
                </span>
                <span className="flex items-center gap-1.5">
                  <GraduationCap className="w-4 h-4 text-slate-500" />
                  {internship.education}
                </span>
              </div>
            </div>

            {/* FORMATTED DESCRIPTION & RESPONSIBILITIES */}
            <div className="max-w-3xl pt-2">
              <FormattedDescription text={internship.description} />
            </div>
          </div>

          {/* SIDEBAR ACTIONS: READINESS GAUGE, VIEW SKILL GAP REPORT, APPLY NOW */}
          <div className="space-y-4 flex flex-col items-center w-full lg:w-72 shrink-0">
            {/* READINESS SCORE CARD (ONLY WHEN REQUIREMENTS ARE VALIDATED) */}
            {recommendation && (
              <div className="p-6 bg-slate-900/90 border border-slate-800 rounded-2xl flex flex-col items-center justify-center w-full text-center shadow-xl">
                <span className="text-xs text-slate-400 font-semibold mb-3">Readiness Score</span>
                <div className={`w-28 h-28 rounded-full flex items-center justify-center border-4 text-xl sm:text-2xl font-black font-heading tracking-tight px-2 text-center transition-all ${
                  typeof score === 'number' && hasValidatedRequirements
                    ? score >= 70
                      ? 'border-emerald-500 text-emerald-400 bg-emerald-500/10 shadow-lg shadow-emerald-500/10'
                      : score >= 40
                      ? 'border-amber-500 text-amber-400 bg-amber-500/10 shadow-lg shadow-amber-500/10'
                      : 'border-rose-500 text-rose-400 bg-rose-500/10 shadow-lg shadow-rose-500/10'
                    : 'border-slate-600 text-slate-400 bg-slate-800/40'
                }`}>
                  {typeof score === 'number' && hasValidatedRequirements ? `${score}%` : 'N/A'}
                </div>
                <span className="text-[11px] text-slate-400 mt-2 font-medium">
                  {hasValidatedRequirements
                    ? `For ${activeProfile?.name || 'Current Student'}`
                    : 'Requirements Not Specified in Listing'}
                </span>
                {hasValidatedRequirements ? (
                  <span className="text-[10px] text-emerald-400 font-semibold mt-1">
                    {recommendation.matched_skills.length} of {totalRequiredSkills} Requirements Matched
                  </span>
                ) : (
                  <span className="text-[10px] text-slate-500 mt-1 italic">
                    Cannot score without verified requirements
                  </span>
                )}
              </div>
            )}

            {/* APPLICATION STATUS TRACKER CONTROL */}
            {id && (
              <div className="w-full space-y-2">
                <ApplicationStatusControl
                  internshipId={id}
                  internshipTitle={internship.title}
                  size="lg"
                  variant="hero"
                  className="w-full"
                />

                {/* VERIFICATION AND METADATA CARD */}
                {currentStatus && (
                  <div className={`p-3 rounded-2xl border text-xs space-y-1.5 w-full ${
                    isVerified
                      ? 'bg-emerald-950/20 border-emerald-500/30 text-emerald-300'
                      : 'bg-slate-900/80 border-slate-800 text-slate-300'
                  }`}>
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 font-bold text-[11px]">
                        {isVerified ? (
                          <>
                            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                            <span>Unstop Verified</span>
                          </>
                        ) : (
                          <>
                            <UserCheck className="w-3.5 h-3.5 text-slate-400" />
                            <span>Self-Reported Entry</span>
                          </>
                        )}
                      </span>
                      {statusDetails?.unstop_application_id && (
                        <span className="text-[10px] font-mono text-emerald-400/90">
                          {statusDetails.unstop_application_id}
                        </span>
                      )}
                    </div>

                    {statusDetails?.sync_message && (
                      <p className="text-[10px] text-slate-400 leading-tight">
                        {statusDetails.sync_message}
                      </p>
                    )}

                    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] text-slate-500 pt-0.5 border-t border-slate-800/60">
                      {statusDetails?.applied_at && (
                        <span>Applied: {new Date(statusDetails.applied_at).toLocaleDateString()}</span>
                      )}
                      {statusDetails?.last_synced_at && (
                        <span>Synced: {new Date(statusDetails.last_synced_at).toLocaleDateString()}</span>
                      )}
                    </div>
                  </div>
                )}

                {/* ON-DEMAND UNSTOP SYNC BUTTON */}
                {(internship.source?.name === 'UNSTOP_JOBS' || (applyUrl && applyUrl.includes('unstop.com'))) && (
                  <button
                    type="button"
                    onClick={() => id && syncUnstopStatus(id, internship.title)}
                    disabled={isSyncActive}
                    className="w-full py-2.5 px-4 bg-purple-600/15 hover:bg-purple-600/25 text-purple-300 font-semibold text-xs rounded-xl border border-purple-500/30 flex items-center justify-center gap-2 transition-colors cursor-pointer disabled:opacity-50 shadow-sm"
                    title="Check and update application status directly from Unstop"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${isSyncActive ? 'animate-spin text-purple-400' : ''}`} />
                    <span>{isSyncActive ? 'Checking Unstop...' : 'Sync with Unstop'}</span>
                  </button>
                )}

                {/* VERIFY WITH UNSTOP APPLICATION ID ACTION */}
                {(internship.source?.name === 'UNSTOP_JOBS' || (applyUrl && applyUrl.includes('unstop.com'))) && !isVerified && (
                  <button
                    type="button"
                    onClick={() => {
                      setEnteredAppId('');
                      setVerifyError(null);
                      setIsVerifyModalOpen(true);
                    }}
                    className="w-full py-2 px-3 bg-sky-500/10 hover:bg-sky-500/20 text-sky-400 hover:text-sky-300 font-semibold text-[11px] rounded-xl border border-sky-500/30 flex items-center justify-center gap-1.5 transition-colors cursor-pointer shadow-sm"
                    title="Enter your Unstop Application ID from your submission to verify this application"
                  >
                    <ShieldCheck className="w-3.5 h-3.5 text-sky-400" />
                    <span>Enter Unstop Application ID</span>
                  </button>
                )}

              </div>
            )}

            {/* APPLY NOW BUTTON */}
            {applyUrl && (
              !evaluateClientInternshipStatus(internship).isOpen ? (
                <div className="w-full py-3 px-6 bg-slate-800 text-slate-500 font-bold text-sm rounded-2xl flex items-center justify-center gap-2 cursor-not-allowed border border-slate-700/50" title="Applications are currently closed">
                  <span>{evaluateClientInternshipStatus(internship).isExpired ? 'Application Expired' : 'Application Closed'}</span>
                </div>
              ) : (
                <div className="w-full space-y-1">
                  <a
                    href={applyUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="w-full py-3 px-6 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-bold text-sm rounded-2xl shadow-lg shadow-emerald-600/25 flex items-center justify-center gap-2 transition-all transform hover:-translate-y-0.5"
                  >
                    <span>Apply</span>
                    <ExternalLink className="w-4 h-4" />
                  </a>
                  <p className="text-[10px] text-slate-500 text-center">
                    Opens external opportunity · Status reflects once submitted on Unstop
                  </p>
                </div>
              )
            )}
          </div>
        </div>

        {/* QUALIFICATIONS, ELIGIBILITY & COMPANY STACK METADATA */}
        {(((internship.eligibility_requirements?.length ?? 0) > 0) ||
          ((internship.training_provided?.length ?? 0) > 0) ||
          ((internship.company_technologies?.length ?? 0) > 0)) && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-6 border-t border-slate-800/80">
            {/* ELIGIBILITY REQUIREMENTS */}
            {((internship.eligibility_requirements?.length ?? 0) > 0) && (
              <div className="p-4 bg-slate-900/80 rounded-2xl border border-slate-800 space-y-2">
                <span className="text-xs font-bold text-slate-300 uppercase tracking-wider block">
                  Eligibility Criteria
                </span>
                <ul className="space-y-1 pt-1">
                  {internship.eligibility_requirements?.map((el) => (
                    <li key={el} className="text-xs text-slate-300 flex items-center gap-1.5">
                      <GraduationCap className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
                      <span>{el}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* EMPLOYER-PROVIDED TRAINING */}
            {((internship.training_provided?.length ?? 0) > 0) && (
              <div className="p-4 bg-emerald-950/20 rounded-2xl border border-emerald-500/30 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-emerald-400 uppercase tracking-wider">
                    Training Provided
                  </span>
                  <span className="text-[10px] bg-emerald-500/20 text-emerald-300 px-2 py-0.5 rounded font-semibold">
                    Employer-Sponsored
                  </span>
                </div>
                <ul className="space-y-1 pt-1">
                  {internship.training_provided?.map((t) => (
                    <li key={t} className="text-xs text-emerald-200 flex items-center gap-1.5 font-medium">
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                      <span>{t}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* COMPANY SYSTEMS / STACK */}
            {((internship.company_technologies?.length ?? 0) > 0) && (
              <div className="p-4 bg-slate-900/80 rounded-2xl border border-slate-800 space-y-2">
                <span className="text-xs font-bold text-slate-300 uppercase tracking-wider block">
                  Company Tech Stack
                </span>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {internship.company_technologies?.map((tech) => (
                    <span key={tech} className="px-2.5 py-1 text-xs font-medium bg-slate-800 text-slate-300 border border-slate-700 rounded-lg">
                      {tech}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* QUICK ACTIONS BAR */}
      <div className="glass-card p-6 rounded-2xl border border-slate-800 flex flex-col sm:flex-row items-center justify-between gap-4">
        <div>
          <h4 className="text-sm font-bold text-slate-100">Explore Analysis & Next Steps</h4>
          <p className="text-xs text-slate-400">View detailed gap analysis, generate portfolio projects, or test hypothetical skills.</p>
        </div>
        <div className="flex flex-wrap items-center gap-3 w-full sm:w-auto">
          <button
            onClick={() =>
              navigate(`/skill-gap?internship_id=${id}`, {
                state: {
                  from: `/internships/${id}`,
                  fromLabel: internship.company ? `${internship.company}` : 'Internship Details',
                  internshipId: id
                }
              })
            }
            className="flex-1 sm:flex-initial px-4 py-2.5 bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 font-semibold text-xs rounded-xl border border-amber-500/30 flex items-center justify-center gap-2 transition-all cursor-pointer"
          >
            <Target className="w-4 h-4 text-amber-400" />
            <span>Skill Gap Report</span>
          </button>
          <button
            onClick={() =>
              navigate(`/projects?internship_id=${id}`, {
                state: {
                  from: `/internships/${id}`,
                  fromLabel: internship.company ? `${internship.company}` : 'Internship Details',
                  internshipId: id
                }
              })
            }
            className="flex-1 sm:flex-initial px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold rounded-xl shadow-lg shadow-indigo-600/20 flex items-center justify-center gap-2 transition-all cursor-pointer"
          >
            <FolderGit2 className="w-4 h-4" />
            <span>Recommended Projects</span>
          </button>
          <button
            onClick={() =>
              navigate(`/what-if?internship_id=${id}`, {
                state: {
                  from: `/internships/${id}`,
                  fromLabel: internship.company ? `${internship.company}` : 'Internship Details',
                  internshipId: id
                }
              })
            }
            className="flex-1 sm:flex-initial px-4 py-2.5 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500 text-white text-xs font-semibold rounded-xl shadow-lg shadow-purple-600/20 flex items-center justify-center gap-2 transition-all cursor-pointer"
          >
            <Sparkles className="w-4 h-4" />
            <span>What-If Simulator</span>
          </button>
        </div>
      </div>

      {/* ENTER UNSTOP APPLICATION ID MODAL */}
      {isVerifyModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4 animate-in fade-in duration-150">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-md w-full p-6 space-y-5 shadow-2xl relative">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-2xl bg-purple-500/15 border border-purple-500/30 flex items-center justify-center text-purple-400">
                  <ShieldCheck className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-slate-100">Verify Unstop Application</h3>
                  <p className="text-xs text-slate-400">Link your submitted Unstop application to enable tracking</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setIsVerifyModalOpen(false)}
                className="text-slate-400 hover:text-slate-200 p-1 rounded-lg cursor-pointer"
              >
                <XCircle className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-3">
              <p className="text-xs text-slate-300 leading-relaxed">
                If you have applied for <strong className="text-white">{internship.title}</strong> on Unstop, enter your <strong>Unstop Application ID</strong> or registration reference from your Unstop confirmation email or profile.
              </p>

              <div>
                <label htmlFor="unstop-app-id-input" className="block text-xs font-semibold text-slate-300 mb-1.5">
                  Unstop Application ID / Reference Number
                </label>
                <input
                  id="unstop-app-id-input"
                  type="text"
                  value={enteredAppId}
                  onChange={(e) => {
                    setEnteredAppId(e.target.value);
                    if (verifyError) setVerifyError(null);
                  }}
                  placeholder="e.g. UNS-1770195-20261 or 1770195"
                  className="w-full px-4 py-2.5 bg-slate-950 border border-slate-800 focus:border-purple-500 rounded-xl text-sm text-slate-100 placeholder-slate-600 outline-none transition-colors"
                  autoFocus
                />
              </div>

              {verifyError && (
                <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
                  <span>{verifyError}</span>
                </div>
              )}

              <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 text-[11px] text-slate-400 space-y-1">
                <span className="font-semibold text-slate-300 block">Where can I find my Application ID?</span>
                <p>1. Open your <strong>Unstop Profile</strong> &rarr; <strong>Applications</strong>.</p>
                <p>2. Locate this opportunity and copy the Application / Registration ID.</p>
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={() => setIsVerifyModalOpen(false)}
                className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-400 hover:text-slate-200 bg-slate-800 hover:bg-slate-700 transition-colors cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={isVerifyingId || !enteredAppId.trim()}
                onClick={handleVerifyWithId}
                className="px-5 py-2 rounded-xl text-xs font-bold text-white bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 shadow-lg shadow-purple-600/25 flex items-center gap-2 transition-all cursor-pointer disabled:opacity-50"
              >
                {isVerifyingId && <RefreshCw className="w-3.5 h-3.5 animate-spin" />}
                <span>{isVerifyingId ? 'Verifying...' : 'Verify & Link Application'}</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default InternshipDetailPage;
