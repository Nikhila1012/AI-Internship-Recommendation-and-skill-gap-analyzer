import React, { useEffect, useState, useMemo, useCallback } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Layers,
  BookmarkCheck,
  Send,
  Calendar,
  Award,
  Archive,
  Search,
  RefreshCw,
  Building2,
  MapPin,
  Clock,
  ExternalLink,
  ChevronRight,
  AlertCircle,
  ArrowUpDown,
  Sparkles,
  ShieldCheck,
  UserCheck,
  Info
} from 'lucide-react';
import { getTrackedApplications } from '../api/applications';
import { ApplicationStatusControl } from '../components/ApplicationStatusControl';
import { useApplicationTracker } from '../context/ApplicationTrackerContext';
import { StatusBadge, DeadlineDisplayBadge } from '../utils/statusUtils';
import type {
  ApplicationTrackerItem,
  ApplicationTrackerSummary
} from '../types';

export const ApplicationTrackerPage: React.FC = () => {
  const navigate = useNavigate();
  const {
    summary: contextSummary,
    refreshTracker,
    syncAllUnstop,
    syncUnstopStatus,
    isBulkSyncing,
    isSyncing
  } = useApplicationTracker();

  const [applications, setApplications] = useState<ApplicationTrackerItem[]>([]);
  const [summary, setSummary] = useState<ApplicationTrackerSummary>(contextSummary);
  const [loading, setLoading] = useState<boolean>(true);
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Filters & Search
  const [statusFilter, setStatusFilter] = useState<string>('All');
  const [searchTerm, setSearchTerm] = useState<string>('');
  const [sortBy, setSortBy] = useState<'updated_at' | 'created_at' | 'company' | 'title'>('updated_at');

  const loadData = useCallback(async (showRefreshingState = false) => {
    if (showRefreshingState) setIsRefreshing(true);
    else setLoading(true);
    setError(null);

    try {
      const data = await getTrackedApplications({
        status: statusFilter !== 'All' ? statusFilter : undefined,
        search: searchTerm ? searchTerm.trim() : undefined
      });
      setApplications(data.items || []);
      if (data.summary) {
        setSummary(data.summary);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load applications');
    } finally {
      setLoading(false);
      setIsRefreshing(false);
    }
  }, [statusFilter, searchTerm]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Synchronize summary from context when context updates
  useEffect(() => {
    if (contextSummary && contextSummary.total !== undefined) {
      setSummary((prev) => ({ ...prev, ...contextSummary }));
    }
  }, [contextSummary]);

  const handleManualRefresh = async () => {
    await refreshTracker();
    await loadData(true);
  };

  const handleBulkSyncUnstop = async () => {
    await syncAllUnstop();
    await loadData(true);
  };

  const handleCardSync = async (internshipId: string, title?: string) => {
    await syncUnstopStatus(internshipId, title);
    await loadData(true);
  };

  // Sort applications
  const sortedApplications = useMemo(() => {
    return [...applications].sort((a, b) => {
      if (sortBy === 'company') {
        return (a.internship?.company || '').localeCompare(b.internship?.company || '');
      }
      if (sortBy === 'title') {
        return (a.internship?.title || '').localeCompare(b.internship?.title || '');
      }
      if (sortBy === 'created_at') {
        return new Date(b.created_at || '').getTime() - new Date(a.created_at || '').getTime();
      }
      // default: updated_at descending
      return new Date(b.updated_at || '').getTime() - new Date(a.updated_at || '').getTime();
    });
  }, [applications, sortBy]);

  const formatDate = (dateStr?: string | null) => {
    if (!dateStr) return 'N/A';
    try {
      const d = new Date(dateStr);
      return d.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric'
      });
    } catch {
      return dateStr;
    }
  };

  const formatDateTime = (dateStr?: string | null) => {
    if (!dateStr) return 'Recently';
    try {
      const d = new Date(dateStr);
      return d.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return dateStr;
    }
  };

  // Status Filter Tabs Configuration
  const filterTabs = [
    { id: 'All', label: 'All Opportunities', count: summary.total },
    { id: 'Saved', label: 'Saved', count: summary.saved },
    { id: 'Applied', label: 'Applied', count: summary.applied },
    { id: 'Interview', label: 'Interview', count: summary.interview },
    { id: 'Offer Received', label: 'Offers', count: summary.offer_received },
    { id: 'Rejected', label: 'Rejected', count: summary.rejected },
    { id: 'Withdrawn', label: 'Withdrawn', count: summary.withdrawn }
  ];

  return (
    <div className="space-y-8 pb-12">
      {/* PAGE HEADER */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="p-2 bg-gradient-to-tr from-purple-600 to-indigo-600 rounded-xl text-white shadow-lg shadow-purple-600/25">
              <BookmarkCheck className="w-5 h-5" />
            </span>
            <h1 className="text-2xl md:text-3xl font-extrabold font-heading text-white tracking-tight">
              Application Tracker
            </h1>
          </div>
          <p className="text-xs md:text-sm text-slate-400 mt-1">
            Track and synchronize your internship pipeline with Unstop application lifecycle.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* SYNC ALL WITH UNSTOP BUTTON */}
          <button
            onClick={handleBulkSyncUnstop}
            disabled={isBulkSyncing || isRefreshing}
            className="flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold text-purple-200 hover:text-white bg-purple-600/20 hover:bg-purple-600/30 border border-purple-500/40 transition-all shadow-md shadow-purple-900/20 disabled:opacity-50 cursor-pointer"
            title="Synchronize all tracked Unstop applications with live Unstop portal status"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isBulkSyncing ? 'animate-spin text-purple-300' : 'text-purple-400'}`} />
            <span>{isBulkSyncing ? 'Syncing Unstop...' : 'Sync with Unstop'}</span>
          </button>

          {/* MANUAL REFRESH */}
          <button
            onClick={handleManualRefresh}
            disabled={isRefreshing}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:text-white bg-slate-900/80 hover:bg-slate-800 border border-slate-800 transition-all shadow-sm disabled:opacity-50 cursor-pointer"
            title="Refresh application data"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? 'animate-spin text-purple-400' : ''}`} />
            <span>{isRefreshing ? 'Refreshing...' : 'Refresh'}</span>
          </button>

          <Link
            to="/internships"
            className="flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold text-white bg-purple-600 hover:bg-purple-500 shadow-md shadow-purple-600/25 transition-all"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Find Internships</span>
          </Link>
        </div>
      </div>

      {/* METRIC SUMMARY CARDS ROW */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 md:gap-4">
        {/* TOTAL */}
        <div
          onClick={() => setStatusFilter('All')}
          className={`p-4 rounded-2xl border transition-all cursor-pointer ${
            statusFilter === 'All'
              ? 'bg-purple-950/30 border-purple-500/50 shadow-lg shadow-purple-900/20 ring-1 ring-purple-500/30'
              : 'bg-slate-900/60 hover:bg-slate-900 border-slate-800/80 hover:border-slate-700'
          }`}
        >
          <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
            <span>Total Tracked</span>
            <Layers className="w-4 h-4 text-purple-400" />
          </div>
          <div className="text-2xl font-black font-heading text-white">{summary.total}</div>
          <div className="text-[10px] text-slate-500 mt-1">All pipeline items</div>
        </div>

        {/* SAVED */}
        <div
          onClick={() => setStatusFilter('Saved')}
          className={`p-4 rounded-2xl border transition-all cursor-pointer ${
            statusFilter === 'Saved'
              ? 'bg-purple-950/30 border-purple-500/50 shadow-lg shadow-purple-900/20 ring-1 ring-purple-500/30'
              : 'bg-slate-900/60 hover:bg-slate-900 border-slate-800/80 hover:border-slate-700'
          }`}
        >
          <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
            <span>Saved</span>
            <BookmarkCheck className="w-4 h-4 text-purple-400" />
          </div>
          <div className="text-2xl font-black font-heading text-purple-300">{summary.saved}</div>
          <div className="text-[10px] text-slate-500 mt-1">Bookmarked for later</div>
        </div>

        {/* APPLIED */}
        <div
          onClick={() => setStatusFilter('Applied')}
          className={`p-4 rounded-2xl border transition-all cursor-pointer ${
            statusFilter === 'Applied'
              ? 'bg-sky-950/30 border-sky-500/50 shadow-lg shadow-sky-900/20 ring-1 ring-sky-500/30'
              : 'bg-slate-900/60 hover:bg-slate-900 border-slate-800/80 hover:border-slate-700'
          }`}
        >
          <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
            <span>Applied</span>
            <Send className="w-4 h-4 text-sky-400" />
          </div>
          <div className="text-2xl font-black font-heading text-sky-300">{summary.applied}</div>
          <div className="text-[10px] text-slate-500 mt-1">Submissions sent</div>
        </div>

        {/* INTERVIEW */}
        <div
          onClick={() => setStatusFilter('Interview')}
          className={`p-4 rounded-2xl border transition-all cursor-pointer ${
            statusFilter === 'Interview'
              ? 'bg-amber-950/30 border-amber-500/50 shadow-lg shadow-amber-900/20 ring-1 ring-amber-500/30'
              : 'bg-slate-900/60 hover:bg-slate-900 border-slate-800/80 hover:border-slate-700'
          }`}
        >
          <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
            <span>Interviews</span>
            <Calendar className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-2xl font-black font-heading text-amber-300">{summary.interview}</div>
          <div className="text-[10px] text-slate-500 mt-1">In discussion</div>
        </div>

        {/* OFFERS */}
        <div
          onClick={() => setStatusFilter('Offer Received')}
          className={`p-4 rounded-2xl border transition-all cursor-pointer ${
            statusFilter === 'Offer Received'
              ? 'bg-emerald-950/30 border-emerald-500/50 shadow-lg shadow-emerald-900/20 ring-1 ring-emerald-500/30'
              : 'bg-slate-900/60 hover:bg-slate-900 border-slate-800/80 hover:border-slate-700'
          }`}
        >
          <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
            <span>Offers</span>
            <Award className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-black font-heading text-emerald-300">{summary.offer_received}</div>
          <div className="text-[10px] text-slate-500 mt-1">Offers received</div>
        </div>

        {/* REJECTED / WITHDRAWN */}
        <div
          onClick={() => setStatusFilter('Rejected')}
          className={`p-4 rounded-2xl border transition-all cursor-pointer ${
            statusFilter === 'Rejected' || statusFilter === 'Withdrawn'
              ? 'bg-rose-950/30 border-rose-500/50 shadow-lg shadow-rose-900/20 ring-1 ring-rose-500/30'
              : 'bg-slate-900/60 hover:bg-slate-900 border-slate-800/80 hover:border-slate-700'
          }`}
        >
          <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
            <span>Other</span>
            <Archive className="w-4 h-4 text-rose-400" />
          </div>
          <div className="text-2xl font-black font-heading text-slate-300">
            {summary.rejected + summary.withdrawn}
          </div>
          <div className="text-[10px] text-slate-500 mt-1">
            {summary.rejected} rejected · {summary.withdrawn} withdrawn
          </div>
        </div>
      </div>

      {/* SYNCHRONIZATION STATUS HIGHLIGHT BAR */}
      <div className="p-3.5 rounded-2xl bg-slate-900/70 border border-slate-800 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1.5 font-semibold text-emerald-400">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>{summary.verified_count || 0} Unstop Verified</span>
          </span>
          <span className="text-slate-600">|</span>
          <span className="flex items-center gap-1.5 font-medium text-slate-400">
            <UserCheck className="w-4 h-4 text-slate-400" />
            <span>{summary.unverified_count || 0} Self-Reported</span>
          </span>
        </div>
        <div className="flex items-center gap-2 text-slate-400 text-[11px]">
          <Info className="w-3.5 h-3.5 text-purple-400" />
          <span>
            Clicking Apply opens Unstop. Status reflects live Unstop progress once submitted.
          </span>
        </div>
      </div>

      {/* FILTER TABS & SEARCH BAR */}
      <div className="glass-card p-4 rounded-2xl border border-slate-800 space-y-4">
        {/* TABS ROW */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 scrollbar-none">
          {filterTabs.map((tab) => {
            const isActive = statusFilter === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setStatusFilter(tab.id)}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition-all cursor-pointer ${
                  isActive
                    ? 'bg-purple-600 text-white shadow-md shadow-purple-600/25'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/80'
                }`}
              >
                <span>{tab.label}</span>
                <span
                  className={`px-1.5 py-0.5 rounded-md text-[10px] font-bold ${
                    isActive ? 'bg-purple-700 text-white' : 'bg-slate-800 text-slate-400'
                  }`}
                >
                  {tab.count}
                </span>
              </button>
            );
          })}
        </div>

        {/* SEARCH AND SORT BAR */}
        <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-3 border-t border-slate-800/60">
          <div className="relative w-full sm:w-80">
            <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search by title, company, location..."
              className="w-full bg-slate-900 border border-slate-800 focus:border-purple-500 rounded-xl pl-9 pr-4 py-2 text-xs text-slate-200 placeholder-slate-500 focus:outline-none transition-colors"
            />
            {searchTerm && (
              <button
                onClick={() => setSearchTerm('')}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 text-xs"
              >
                ×
              </button>
            )}
          </div>

          <div className="flex items-center gap-2 w-full sm:w-auto justify-end">
            <span className="text-xs text-slate-400 flex items-center gap-1">
              <ArrowUpDown className="w-3.5 h-3.5 text-slate-500" />
              <span>Sort:</span>
            </span>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="bg-slate-900 border border-slate-800 text-slate-300 text-xs rounded-xl px-3 py-1.5 focus:border-purple-500 focus:outline-none transition-colors"
            >
              <option value="updated_at">Recently Updated</option>
              <option value="created_at">Date Added</option>
              <option value="company">Company (A-Z)</option>
              <option value="title">Internship Title (A-Z)</option>
            </select>
          </div>
        </div>
      </div>

      {/* CONTENT LISTING */}
      {loading ? (
        <div className="space-y-4 animate-pulse">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-36 bg-slate-900/60 rounded-2xl border border-slate-800" />
          ))}
        </div>
      ) : error ? (
        <div className="glass-card p-8 rounded-2xl border border-rose-500/30 text-center space-y-3">
          <AlertCircle className="w-8 h-8 text-rose-400 mx-auto" />
          <p className="text-rose-300 text-sm font-semibold">{error}</p>
          <button
            onClick={() => loadData()}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold rounded-xl"
          >
            Try Again
          </button>
        </div>
      ) : sortedApplications.length === 0 ? (
        /* EMPTY STATE */
        <div className="glass-card p-12 rounded-3xl border border-slate-800 text-center space-y-6 max-w-2xl mx-auto my-8">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-purple-600/20 to-indigo-600/20 border border-purple-500/30 flex items-center justify-center mx-auto text-purple-400 shadow-xl shadow-purple-900/20">
            <BookmarkCheck className="w-8 h-8" />
          </div>

          <div className="space-y-2">
            <h3 className="text-xl font-bold font-heading text-white">
              {summary.total === 0
                ? 'Your Application Tracker is Empty'
                : `No Opportunities Found with Status '${statusFilter}'`}
            </h3>
            <p className="text-xs text-slate-400 max-w-md mx-auto leading-relaxed">
              {summary.total === 0
                ? 'You have not tracked any internships yet. Browse the catalog to save opportunities, track your applications, and automatically sync your Unstop progress.'
                : 'No tracked opportunities match your current filter criteria. You can switch filters or browse additional internships.'}
            </p>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
            {summary.total > 0 && (
              <button
                onClick={() => {
                  setStatusFilter('All');
                  setSearchTerm('');
                }}
                className="px-4 py-2.5 bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-300 rounded-xl text-xs font-semibold transition-colors"
              >
                Clear Filters
              </button>
            )}
            <Link
              to="/internships"
              className="px-5 py-2.5 bg-purple-600 hover:bg-purple-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-purple-600/25 transition-all flex items-center gap-2"
            >
              <span>Explore Internship Catalog</span>
              <ChevronRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      ) : (
        /* APPLICATIONS LIST */
        <div className="space-y-4">
          <div className="flex items-center justify-between text-xs text-slate-400 px-1">
            <span>
              Showing <strong className="text-slate-200">{sortedApplications.length}</strong> tracked{' '}
              {sortedApplications.length === 1 ? 'opportunity' : 'opportunities'}
            </span>
          </div>

          <div className="space-y-3">
            <AnimatePresence>
              {sortedApplications.map((app) => {
                const internship = app.internship;
                const isInactive = internship?.is_active === false;
                const applyUrl = internship?.application_url;
                const isUnstop = internship?.is_unstop ?? (internship?.source?.name === 'UNSTOP_JOBS' || (applyUrl && applyUrl.includes('unstop.com')));
                const isVerified = app.is_verified ?? false;
                const isItemSyncing = !!isSyncing[app.internship_id];

                return (
                  <motion.div
                    key={app.id || app.internship_id}
                    layout
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.98 }}
                    className="glass-card p-5 md:p-6 rounded-2xl border border-slate-800/80 hover:border-slate-700 transition-all shadow-lg hover:shadow-purple-950/20 space-y-4 group"
                  >
                    <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
                      {/* LEFT COLUMN: TITLE, COMPANY, DOMAIN, DATES & VERIFICATION BADGE */}
                      <div className="space-y-3 flex-1 min-w-0">
                        {/* BADGES ROW */}
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-md bg-purple-500/10 text-purple-300 border border-purple-500/20">
                            {internship?.domain || 'General'}
                          </span>

                          {/* VERIFICATION & SOURCE BADGE */}
                          {isVerified ? (
                            <span className="text-[10px] font-semibold px-2 py-0.5 rounded-md bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 flex items-center gap-1.5 shadow-sm">
                              <ShieldCheck className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                              <span>Unstop Verified</span>
                              {app.unstop_application_id && (
                                <span className="text-[9px] font-mono text-emerald-400/80">
                                  ({app.unstop_application_id})
                                </span>
                              )}
                            </span>
                          ) : isUnstop ? (
                            <span className="text-[10px] font-semibold px-2 py-0.5 rounded-md bg-slate-800/90 text-slate-300 border border-slate-700 flex items-center gap-1.5">
                              <UserCheck className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                              <span>Self-Reported · Unstop Opportunity</span>
                            </span>
                          ) : (
                            <span className="text-[10px] font-semibold px-2 py-0.5 rounded-md bg-slate-800/90 text-slate-400 border border-slate-700 flex items-center gap-1.5">
                              <UserCheck className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                              <span>Self-Reported Entry</span>
                            </span>
                          )}

                          <StatusBadge item={internship} />
                          <DeadlineDisplayBadge
                            deadline={internship?.deadline}
                            deadlineDisplay={internship?.deadline_display}
                            isExpired={isInactive}
                          />

                          {internship?.internship_type && (
                            <span className="text-[10px] font-semibold px-2 py-0.5 rounded-md bg-slate-800 text-slate-300">
                              {internship.internship_type}
                            </span>
                          )}
                        </div>

                        {/* TITLE & COMPANY */}
                        <div>
                          <Link
                            to={`/internships/${app.internship_id}`}
                            className="text-lg font-bold text-white hover:text-purple-300 transition-colors line-clamp-1 block"
                          >
                            {internship?.display_role_title || internship?.title}
                          </Link>

                          <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-slate-400 mt-1">
                            <span className="flex items-center gap-1.5 font-medium text-slate-300">
                              <Building2 className="w-3.5 h-3.5 text-purple-400 shrink-0" />
                              <span>{internship?.company || 'Company'}</span>
                            </span>
                            <span className="flex items-center gap-1.5">
                              <MapPin className="w-3.5 h-3.5 text-slate-500 shrink-0" />
                              <span>{internship?.location || 'Location'}</span>
                            </span>
                          </div>
                        </div>

                        {/* APPLICATION DATES ROW */}
                        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-400 pt-1">
                          {app.applied_at && (
                            <span className="flex items-center gap-1.5 text-sky-400/90 font-medium">
                              <Calendar className="w-3 h-3 shrink-0" />
                              <span>Applied: {formatDate(app.applied_at)}</span>
                            </span>
                          )}

                          <span className="flex items-center gap-1.5 text-slate-500">
                            <Clock className="w-3 h-3 shrink-0" />
                            <span>Last updated: {formatDateTime(app.updated_at)}</span>
                          </span>

                          {app.last_synced_at && (
                            <span className="flex items-center gap-1 text-emerald-400/80">
                              <ShieldCheck className="w-3 h-3 shrink-0" />
                              <span>Synced: {formatDateTime(app.last_synced_at)}</span>
                            </span>
                          )}
                        </div>

                        {/* SYNC NOTICE / MESSAGE */}
                        {app.sync_message && (
                          <div className="text-[11px] text-slate-400 bg-slate-900/60 border border-slate-800/80 px-2.5 py-1 rounded-lg inline-block">
                            <span className="text-slate-500 font-semibold mr-1">Notice:</span>
                            <span>{app.sync_message}</span>
                          </div>
                        )}

                        {/* SKILLS CHIPS */}
                        {internship?.required_skills && internship.required_skills.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 pt-1">
                            {internship.required_skills.slice(0, 5).map((sk) => (
                              <span
                                key={sk}
                                className="px-2 py-0.5 text-[10px] font-medium bg-slate-900/90 text-slate-300 rounded-md border border-slate-800"
                              >
                                {sk}
                              </span>
                            ))}
                            {internship.required_skills.length > 5 && (
                              <span className="px-1.5 py-0.5 text-[10px] text-slate-500 bg-slate-900 rounded">
                                +{internship.required_skills.length - 5} more
                              </span>
                            )}
                          </div>
                        )}
                      </div>

                      {/* RIGHT COLUMN: APPLICATION STATUS CONTROL & ACTIONS */}
                      <div className="flex flex-row md:flex-col items-center md:items-end justify-between md:justify-start gap-3 shrink-0 pt-2 md:pt-0 border-t md:border-t-0 border-slate-800/60">
                        {/* INLINE STATUS CONTROLLER */}
                        <div className="flex items-center gap-2">
                          <ApplicationStatusControl
                            internshipId={app.internship_id}
                            internshipTitle={internship?.title}
                            size="md"
                            onStatusChanged={() => {
                              loadData(true);
                            }}
                          />
                        </div>

                        {/* ON-DEMAND SYNC BUTTON (FOR UNSTOP OPPORTUNITIES) */}
                        {isUnstop && (
                          <button
                            type="button"
                            onClick={() => handleCardSync(app.internship_id, internship?.title)}
                            disabled={isItemSyncing}
                            className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-medium text-purple-300 hover:text-white bg-purple-500/10 hover:bg-purple-500/20 border border-purple-500/20 transition-colors disabled:opacity-50 cursor-pointer"
                            title="Synchronize status with Unstop"
                          >
                            <RefreshCw className={`w-3 h-3 ${isItemSyncing ? 'animate-spin text-purple-400' : ''}`} />
                            <span>{isItemSyncing ? 'Syncing...' : 'Sync Unstop'}</span>
                          </button>
                        )}

                        {/* ACTION BUTTONS */}
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() =>
                              navigate(`/internships/${app.internship_id}`, {
                                state: {
                                  from: '/applications',
                                  fromLabel: 'Application Tracker'
                                }
                              })
                            }
                            className="px-3 py-1.5 bg-slate-900 hover:bg-slate-800 text-slate-300 hover:text-white rounded-xl text-xs font-semibold border border-slate-800 transition-colors flex items-center gap-1 cursor-pointer"
                          >
                            <span>Details</span>
                            <ChevronRight className="w-3.5 h-3.5" />
                          </button>

                          {applyUrl && (
                            <a
                              href={applyUrl}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="px-3 py-1.5 bg-purple-600/20 hover:bg-purple-600/30 text-purple-300 rounded-xl text-xs font-semibold border border-purple-500/30 transition-colors flex items-center gap-1.5 cursor-pointer"
                              title="Open original Unstop application link (does not automatically change status)"
                            >
                              <span>Unstop Portal</span>
                              <ExternalLink className="w-3 h-3" />
                            </a>
                          )}
                        </div>
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </AnimatePresence>
          </div>
        </div>
      )}
    </div>
  );
};
