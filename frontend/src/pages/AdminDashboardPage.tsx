import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  ShieldCheck,
  Plus,
  Edit2,
  Trash2,
  Building2,
  MapPin,
  FolderGit2,
  X,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Power,
  Database,
  Globe,
  FileSpreadsheet,
  Layers,
  History,
  Activity
} from 'lucide-react';
import {
  getInternships,
  createInternship,
  updateInternship,
  deleteInternship,
  getSourcesStatus,
  toggleSource,
  syncAllSources,
  syncSingleSource,
  getSyncHistory
} from '../api/internships';
import { createProject } from '../api/projects';
import type { Internship, ProjectItem, SourceConfig, SyncLog } from '../types';
import { NavigationHeader } from '../components/NavigationHeader';
import { StatusBadge, DeadlineDisplayBadge } from '../utils/statusUtils';

export const AdminDashboardPage: React.FC = () => {
  const [internships, setInternships] = useState<Internship[]>([]);
  const [sources, setSources] = useState<SourceConfig[]>([]);
  const [syncLogs, setSyncLogs] = useState<SyncLog[]>([]);
  
  const [loading, setLoading] = useState<boolean>(true);
  const [syncingAll, setSyncingAll] = useState<boolean>(false);
  const [syncingSource, setSyncingSource] = useState<string | null>(null);
  
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // MODAL STATES
  const [modalOpen, setModalOpen] = useState<boolean>(false);
  const [editingId, setEditingId] = useState<string | null>(null);

  const [form, setForm] = useState<{
    title: string;
    company: string;
    location: string;
    internship_type: string;
    domain: string;
    required_skills: string;
    education: string;
    duration: string;
    description: string;
    deadline?: string;
  }>({
    title: '',
    company: '',
    location: 'Hybrid',
    internship_type: 'Full-Time',
    domain: 'Software Engineering',
    required_skills: '',
    education: 'B.Tech / B.E',
    duration: '3 months',
    description: '',
    deadline: '',
  });

  // PROJECT MODAL
  const [projectModalOpen, setProjectModalOpen] = useState<boolean>(false);
  const [projForm, setProjForm] = useState<{
    title: string;
    description: string;
    skills: string;
    domain: string;
    difficulty: string;
    technologies: string;
    project_type: string;
    estimated_duration: string;
  }>({
    title: '',
    description: '',
    skills: '',
    domain: 'Machine Learning',
    difficulty: 'Intermediate',
    technologies: '',
    project_type: 'Practical Project',
    estimated_duration: '4 weeks',
  });

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [internshipData, sourceData, logData] = await Promise.all([
        getInternships({ active_only: false }),
        getSourcesStatus().catch(() => []),
        getSyncHistory().catch(() => [])
      ]);
      setInternships(internshipData);
      setSources(sourceData);
      setSyncLogs(logData);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleSyncAll = async () => {
    setSyncingAll(true);
    setError(null);
    setSuccess(null);
    try {
      await syncAllSources();
      setSuccess(`Synchronization completed across all enabled sources!`);
      await fetchData();
    } catch (err: any) {
      setError(err.message || 'Synchronization failed');
    } finally {
      setSyncingAll(false);
    }
  };

  const handleSyncSource = async (sourceName: string) => {
    setSyncingSource(sourceName);
    setError(null);
    setSuccess(null);
    try {
      await syncSingleSource(sourceName);
      setSuccess(`Sync completed for ${sourceName}!`);
      await fetchData();
    } catch (err: any) {
      setError(err.message || `Failed to sync ${sourceName}`);
    } finally {
      setSyncingSource(null);
    }
  };

  const handleToggleSource = async (sourceName: string, currentEnabled: boolean) => {
    setError(null);
    try {
      await toggleSource(sourceName, !currentEnabled);
      setSuccess(`Source '${sourceName}' ${!currentEnabled ? 'enabled' : 'disabled'}.`);
      await fetchData();
    } catch (err: any) {
      setError(err.message || 'Failed to toggle source');
    }
  };

  const openCreateModal = () => {
    setEditingId(null);
    setForm({
      title: '',
      company: '',
      location: 'Hybrid',
      internship_type: 'Full-Time',
      domain: 'Software Engineering',
      required_skills: 'Python, SQL, FastApi',
      education: 'B.Tech / B.E',
      duration: '3 months',
      description: 'Role responsibilities and learning objectives.',
      deadline: '',
    });
    setModalOpen(true);
  };

  const openEditModal = (item: Internship) => {
    setEditingId(item._id || null);
    setForm({
      title: item.title,
      company: item.company,
      location: item.location,
      internship_type: item.internship_type,
      domain: item.domain,
      required_skills: item.required_skills ? item.required_skills.join(', ') : '',
      education: item.education || '',
      duration: item.duration || '',
      description: item.description || '',
      deadline: item.deadline ? item.deadline.slice(0, 10) : (item.raw_deadline || ''),
    });
    setModalOpen(true);
  };

  const handleSaveInternship = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    const payload: Omit<Internship, '_id'> = {
      title: form.title.trim(),
      company: form.company.trim(),
      location: form.location.trim(),
      internship_type: form.internship_type.trim(),
      domain: form.domain.trim(),
      required_skills: form.required_skills
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      education: form.education.trim(),
      duration: form.duration.trim(),
      description: form.description.trim(),
      deadline: form.deadline?.trim() || undefined,
    };

    try {
      if (editingId) {
        await updateInternship(editingId, payload);
        setSuccess('Internship updated successfully!');
      } else {
        await createInternship(payload);
        setSuccess('New manual internship created successfully!');
      }
      setModalOpen(false);
      await fetchData();
    } catch (err: any) {
      setError(err.message || 'Failed to save internship');
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm('Are you sure you want to delete this internship?')) return;
    setError(null);
    setSuccess(null);
    try {
      await deleteInternship(id);
      setSuccess('Internship deleted.');
      await fetchData();
    } catch (err: any) {
      setError(err.message || 'Failed to delete internship');
    }
  };

  const handleSaveProject = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    const payload: Omit<ProjectItem, '_id'> = {
      title: projForm.title.trim(),
      description: projForm.description.trim(),
      skills: projForm.skills.split(',').map((s) => s.trim()).filter(Boolean),
      domain: projForm.domain.trim(),
      difficulty: projForm.difficulty.trim(),
      technologies: projForm.technologies.split(',').map((s) => s.trim()).filter(Boolean),
      project_type: projForm.project_type.trim(),
      estimated_duration: projForm.estimated_duration.trim(),
    };

    try {
      await createProject(payload);
      setSuccess('New project template added to catalog!');
      setProjectModalOpen(false);
    } catch (err: any) {
      setError(err.message || 'Failed to create project');
    }
  };

  const getSourceIcon = (type: string) => {
    switch (type.toLowerCase()) {
      case 'api':
        return <Globe className="w-4 h-4 text-cyan-400" />;
      case 'excel':
        return <FileSpreadsheet className="w-4 h-4 text-emerald-400" />;
      case 'manual':
        return <Database className="w-4 h-4 text-purple-400" />;
      default:
        return <Layers className="w-4 h-4 text-amber-400" />;
    }
  };

  return (
    <div className="space-y-8 pb-16">
      <NavigationHeader
        backTo="/dashboard"
        backLabel="Back to Dashboard"
        breadcrumbs={[
          { label: 'Dashboard', to: '/dashboard' },
          { label: 'Admin Ingestion Portal' },
        ]}
      />

      {/* HEADER */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 bg-gradient-to-r from-slate-900 via-indigo-950/30 to-slate-900">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-300 text-xs font-semibold mb-2 border border-indigo-500/20">
              <ShieldCheck className="w-3.5 h-3.5 text-indigo-400" />
              <span>Administrator Monitoring & Supervisor Portal</span>
            </div>
            <h1 className="text-2xl md:text-3xl font-extrabold font-heading text-white tracking-tight">
              Internship Ingestion & Management
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Monitor automated multi-source ingestion feeds, execute synchronization, and manage internship listings.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={handleSyncAll}
              disabled={syncingAll}
              className="px-4 py-2.5 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white font-semibold text-xs rounded-xl shadow-lg shadow-emerald-600/20 flex items-center gap-2 transition-all"
            >
              <RefreshCw className={`w-4 h-4 ${syncingAll ? 'animate-spin' : ''}`} />
              <span>{syncingAll ? 'Syncing Sources...' : 'Sync All Sources'}</span>
            </button>

            <button
              onClick={() => setProjectModalOpen(true)}
              className="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-200 font-semibold text-xs rounded-xl border border-slate-700 flex items-center gap-2"
            >
              <FolderGit2 className="w-4 h-4 text-purple-400" />
              <span>Add Project</span>
            </button>

            <button
              onClick={openCreateModal}
              className="px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-indigo-600/25 flex items-center gap-2"
            >
              <Plus className="w-4 h-4" />
              <span>Add Manual</span>
            </button>
          </div>
        </div>
      </div>

      {success && (
        <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 text-sm rounded-xl flex items-center gap-2">
          <CheckCircle2 className="w-5 h-5 text-emerald-400 flex-shrink-0" />
          <span>{success}</span>
        </div>
      )}

      {error && (
        <div className="p-4 bg-rose-500/10 border border-rose-500/20 text-rose-300 text-sm rounded-xl flex items-center gap-2">
          <AlertCircle className="w-5 h-5 text-rose-400 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* SECTION: INTERNSHIP SOURCES & SYNC METRICS */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div className="flex items-center gap-2">
            <Activity className="w-5 h-5 text-cyan-400" />
            <h2 className="text-lg font-bold font-heading text-white">
              Internship Sources & Sync Status
            </h2>
          </div>
          <span className="text-xs text-slate-400 font-medium">
            {sources.length} Configured Sources
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {sources.map((src) => {
            const isSyncing = syncingSource === src.source_name;
            return (
              <div
                key={src.source_name}
                className="p-5 bg-slate-950/80 border border-slate-800 hover:border-slate-700 rounded-2xl space-y-4 flex flex-col justify-between transition-all"
              >
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      {getSourceIcon(src.source_type)}
                      <h3 className="font-bold text-sm text-slate-100">{src.source_name}</h3>
                    </div>
                    <button
                      onClick={() => handleToggleSource(src.source_name, src.enabled)}
                      className={`p-1.5 rounded-lg border transition-colors ${
                        src.enabled
                          ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20'
                          : 'bg-rose-500/10 border-rose-500/30 text-rose-400 hover:bg-rose-500/20'
                      }`}
                      title={src.enabled ? 'Disable Source' : 'Enable Source'}
                    >
                      <Power className="w-3.5 h-3.5" />
                    </button>
                  </div>

                  <div className="flex items-center gap-2 text-xs">
                    <span
                      className={`px-2 py-0.5 rounded font-semibold text-[10px] uppercase border ${
                        src.status === 'Success' || src.status === 'Idle'
                          ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/20'
                          : src.status === 'Syncing'
                          ? 'bg-cyan-500/10 text-cyan-300 border-cyan-500/20'
                          : 'bg-rose-500/10 text-rose-300 border-rose-500/20'
                      }`}
                    >
                      {src.status}
                    </span>
                    <span className="text-slate-500">|</span>
                    <span className="text-slate-400 text-[11px]">
                      {src.last_sync_at
                        ? new Date(src.last_sync_at).toLocaleTimeString()
                        : 'Never synced'}
                    </span>
                  </div>
                </div>

                {/* METRICS GRID */}
                <div className="grid grid-cols-4 gap-1.5 p-2 bg-slate-900/60 rounded-xl text-center text-[10px]">
                  <div>
                    <span className="text-slate-400 block">Fetched</span>
                    <span className="font-bold text-slate-200">{src.metrics?.total_fetched || 0}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block">New</span>
                    <span className="font-bold text-emerald-400">{src.metrics?.total_inserted || 0}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block">Dupes</span>
                    <span className="font-bold text-amber-400">{src.metrics?.total_duplicates || 0}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block">Rejected</span>
                    <span className="font-bold text-rose-400">{src.metrics?.total_rejected || 0}</span>
                  </div>
                </div>

                <div className="pt-2 flex items-center justify-between border-t border-slate-900">
                  <span className="text-[11px] text-slate-400">
                    Type: <span className="text-slate-300 capitalize font-medium">{src.source_type}</span>
                  </span>
                  <button
                    onClick={() => handleSyncSource(src.source_name)}
                    disabled={!src.enabled || isSyncing}
                    className="px-3 py-1.5 bg-indigo-600/80 hover:bg-indigo-500 disabled:opacity-40 text-white font-medium text-xs rounded-lg flex items-center gap-1.5 transition-all"
                  >
                    <RefreshCw className={`w-3 h-3 ${isSyncing ? 'animate-spin' : ''}`} />
                    <span>Sync Now</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* SECTION: RECENT SYNC HISTORY LOGS */}
      {syncLogs.length > 0 && (
        <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-800 pb-4">
            <History className="w-5 h-5 text-indigo-400" />
            <h2 className="text-lg font-bold font-heading text-white">Recent Ingestion Executions</h2>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="text-[10px] uppercase font-bold text-slate-400 bg-slate-900/60 border-b border-slate-800">
                <tr>
                  <th className="p-3">Source</th>
                  <th className="p-3">Completed At</th>
                  <th className="p-3">Duration</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Fetched</th>
                  <th className="p-3">Inserted</th>
                  <th className="p-3">Updated</th>
                  <th className="p-3">Rejected</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {syncLogs.slice(0, 8).map((log) => (
                  <tr key={log._id || log.started_at} className="hover:bg-slate-900/40 transition-colors">
                    <td className="p-3 font-bold text-slate-100 flex items-center gap-2">
                      {getSourceIcon(log.source_type)}
                      <span>{log.source}</span>
                    </td>
                    <td className="p-3 text-slate-400">
                      {new Date(log.completed_at).toLocaleString()}
                    </td>
                    <td className="p-3 font-mono text-slate-400">{log.duration_seconds}s</td>
                    <td className="p-3">
                      <span
                        className={`px-2 py-0.5 text-[10px] font-bold rounded uppercase border ${
                          log.status === 'success'
                            ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                            : 'bg-rose-500/10 text-rose-400 border-rose-500/20'
                        }`}
                      >
                        {log.status}
                      </span>
                    </td>
                    <td className="p-3 font-semibold text-slate-200">{log.fetched}</td>
                    <td className="p-3 font-semibold text-emerald-400">{log.inserted}</td>
                    <td className="p-3 font-semibold text-amber-400">{log.updated}</td>
                    <td className="p-3 font-semibold text-rose-400">{log.rejected}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* INTERNSHIPS TABLE / CARDS LIST */}
      <div className="glass-card p-6 md:p-8 rounded-3xl border border-slate-800 space-y-6">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <h2 className="text-lg font-bold font-heading text-white">
            All Database Internships ({internships.length})
          </h2>
          <span className="text-xs text-slate-400">
            Real-time MongoDB normalized collection
          </span>
        </div>

        {loading ? (
          <div className="space-y-4 animate-pulse">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-20 bg-slate-900/60 rounded-xl" />
            ))}
          </div>
        ) : (
          <div className="space-y-4">
            {internships.map((item) => (
              <div
                key={item._id}
                className="p-4 bg-slate-950/80 border border-slate-800 hover:border-slate-700 rounded-2xl flex flex-col md:flex-row md:items-center justify-between gap-4 transition-all"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/20">
                      {item.domain}
                    </span>
                    <span className="text-[10px] font-medium px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                      {item.internship_type}
                    </span>
                    <StatusBadge item={item} />
                    <DeadlineDisplayBadge item={item} />
                    <span
                      className={`text-[10px] font-semibold px-2 py-0.5 rounded border ${
                        item.source_type === 'api'
                          ? 'bg-cyan-500/10 text-cyan-300 border-cyan-500/20'
                          : item.source_type === 'excel'
                          ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/20'
                          : item.source_type === 'manual'
                          ? 'bg-purple-500/10 text-purple-300 border-purple-500/20'
                          : 'bg-amber-500/10 text-amber-300 border-amber-500/20'
                      }`}
                    >
                      Source: {item.source?.name || item.source_type?.toUpperCase() || 'DEMO'}
                    </span>
                  </div>
                  <h3 className="text-base font-bold text-slate-100">{item.title}</h3>
                  <div className="flex items-center gap-4 text-xs text-slate-400">
                    <span className="flex items-center gap-1">
                      <Building2 className="w-3.5 h-3.5 text-slate-500" />
                      {item.company}
                    </span>
                    <span className="flex items-center gap-1">
                      <MapPin className="w-3.5 h-3.5 text-slate-500" />
                      {item.location}
                    </span>
                  </div>
                </div>

                {/* SKILLS */}
                <div className="max-w-md hidden lg:block">
                  <span className="text-[10px] font-semibold text-slate-500 block mb-1">Required Skills:</span>
                  <div className="flex flex-wrap gap-1">
                    {item.required_skills?.map((s) => (
                      <span key={s} className="px-1.5 py-0.5 text-[10px] bg-slate-900 text-slate-300 border border-slate-800 rounded">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>

                {/* ACTIONS */}
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => openEditModal(item)}
                    className="p-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl transition-colors"
                  >
                    <Edit2 className="w-4 h-4 text-indigo-400" />
                  </button>

                  <button
                    onClick={() => item._id && handleDelete(item._id)}
                    className="p-2 bg-slate-800 hover:bg-rose-950 text-slate-200 rounded-xl transition-colors"
                  >
                    <Trash2 className="w-4 h-4 text-rose-400" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* CREATE / EDIT INTERNSHIP MODAL */}
      <AnimatePresence>
        {modalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm overflow-y-auto">
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              className="bg-slate-900 border border-slate-800 rounded-3xl p-6 md:p-8 w-full max-w-2xl shadow-2xl space-y-6 my-8"
            >
              <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                <h3 className="text-lg font-bold font-heading text-white">
                  {editingId ? 'Edit Internship Position' : 'Add New Manual Internship'}
                </h3>
                <button onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-white">
                  <X className="w-5 h-5" />
                </button>
              </div>

              <form onSubmit={handleSaveInternship} className="space-y-4 text-xs">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">Title</label>
                    <input
                      type="text"
                      value={form.title}
                      onChange={(e) => setForm({ ...form, title: e.target.value })}
                      required
                      className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">Company</label>
                    <input
                      type="text"
                      value={form.company}
                      onChange={(e) => setForm({ ...form, company: e.target.value })}
                      required
                      className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">Location</label>
                    <input
                      type="text"
                      value={form.location}
                      onChange={(e) => setForm({ ...form, location: e.target.value })}
                      required
                      className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">Domain</label>
                    <input
                      type="text"
                      value={form.domain}
                      onChange={(e) => setForm({ ...form, domain: e.target.value })}
                      required
                      className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">Type</label>
                    <input
                      type="text"
                      value={form.internship_type}
                      onChange={(e) => setForm({ ...form, internship_type: e.target.value })}
                      required
                      className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                    />
                  </div>
                </div>

                <div>
                  <label className="block font-semibold text-slate-300 mb-1">
                    Required Skills (comma separated)
                  </label>
                  <input
                    type="text"
                    value={form.required_skills}
                    onChange={(e) => setForm({ ...form, required_skills: e.target.value })}
                    required
                    placeholder="Python, SQL, MongoDB"
                    className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100 font-mono"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">Education Requirement</label>
                    <input
                      type="text"
                      value={form.education}
                      onChange={(e) => setForm({ ...form, education: e.target.value })}
                      required
                      className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">Duration</label>
                    <input
                      type="text"
                      value={form.duration}
                      onChange={(e) => setForm({ ...form, duration: e.target.value })}
                      required
                      className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                    />
                  </div>
                </div>

                <div>
                  <label className="block font-semibold text-slate-300 mb-1">
                    Application Deadline (Optional)
                  </label>
                  <input
                    type="date"
                    value={form.deadline || ''}
                    onChange={(e) => setForm({ ...form, deadline: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                  />
                  <p className="text-[11px] text-slate-500 mt-1">
                    Date-only deadlines expire at end-of-day (23:59:59).
                  </p>
                </div>

                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Description</label>
                  <textarea
                    rows={3}
                    value={form.description}
                    onChange={(e) => setForm({ ...form, description: e.target.value })}
                    required
                    className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                  />
                </div>

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setModalOpen(false)}
                    className="px-4 py-2 text-slate-400 hover:text-white"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold rounded-xl"
                  >
                    Save Internship
                  </button>
                </div>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* CREATE PROJECT MODAL */}
      <AnimatePresence>
        {projectModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm overflow-y-auto">
            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              className="bg-slate-900 border border-slate-800 rounded-3xl p-6 md:p-8 w-full max-w-xl shadow-2xl space-y-6"
            >
              <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                <h3 className="text-lg font-bold font-heading text-white">Add Project to Catalog</h3>
                <button onClick={() => setProjectModalOpen(false)} className="text-slate-400 hover:text-white">
                  <X className="w-5 h-5" />
                </button>
              </div>

              <form onSubmit={handleSaveProject} className="space-y-4 text-xs">
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Project Title</label>
                  <input
                    type="text"
                    value={projForm.title}
                    onChange={(e) => setProjForm({ ...projForm, title: e.target.value })}
                    required
                    className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">Domain</label>
                    <input
                      type="text"
                      value={projForm.domain}
                      onChange={(e) => setProjForm({ ...projForm, domain: e.target.value })}
                      required
                      className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                    />
                  </div>

                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">Difficulty</label>
                    <select
                      value={projForm.difficulty}
                      onChange={(e) => setProjForm({ ...projForm, difficulty: e.target.value })}
                      className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                    >
                      <option value="Beginner">Beginner</option>
                      <option value="Intermediate">Intermediate</option>
                      <option value="Advanced">Advanced</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Skills Addressed (comma separated)</label>
                  <input
                    type="text"
                    value={projForm.skills}
                    onChange={(e) => setProjForm({ ...projForm, skills: e.target.value })}
                    required
                    placeholder="Python, NumPy, Pandas"
                    className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100 font-mono"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Technologies Used (comma separated)</label>
                  <input
                    type="text"
                    value={projForm.technologies}
                    onChange={(e) => setProjForm({ ...projForm, technologies: e.target.value })}
                    required
                    placeholder="Python, TensorFlow"
                    className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                  />
                </div>

                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Description</label>
                  <textarea
                    rows={2}
                    value={projForm.description}
                    onChange={(e) => setProjForm({ ...projForm, description: e.target.value })}
                    required
                    className="w-full px-3 py-2 bg-slate-950 border border-slate-700 rounded-xl text-slate-100"
                  />
                </div>

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setProjectModalOpen(false)}
                    className="px-4 py-2 text-slate-400 hover:text-white"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 bg-purple-600 hover:bg-purple-500 text-white font-semibold rounded-xl"
                  >
                    Save Project
                  </button>
                </div>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
};
