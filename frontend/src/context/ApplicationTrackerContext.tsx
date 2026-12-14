import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { useAuth } from './AuthContext';
import {
  getApplicationStatusDetailsMap,
  getTrackedApplications,
  trackApplication,
  updateApplicationStatus as apiUpdateStatus,
  untrackApplication as apiUntrack,
  syncUnstopApplication,
  syncAllUnstopApplications,
  simulateUnstopStatusUpdate,
  verifyUnstopApplicationId
} from '../api/applications';
import type {
  ApplicationStatus,
  ApplicationStatusDetails,
  ApplicationTrackerSummary
} from '../types';

interface FeedbackToast {
  id: string;
  type: 'success' | 'error' | 'info';
  message: string;
}

interface ApplicationTrackerContextType {
  statusMap: Record<string, ApplicationStatus>;
  detailsMap: Record<string, ApplicationStatusDetails>;
  summary: ApplicationTrackerSummary;
  loading: boolean;
  actionInProgress: Record<string, boolean>;
  isSyncing: Record<string, boolean>;
  isBulkSyncing: boolean;
  toasts: FeedbackToast[];
  getStatus: (internshipId: string) => ApplicationStatus | null;
  getStatusDetails: (internshipId: string) => ApplicationStatusDetails | null;
  saveInternship: (internshipId: string, title?: string) => Promise<boolean>;
  updateStatus: (internshipId: string, status: ApplicationStatus, title?: string, notes?: string) => Promise<boolean>;
  syncUnstopStatus: (internshipId: string, title?: string) => Promise<{ success: boolean; message: string }>;
  verifyWithApplicationId: (internshipId: string, applicationId: string, title?: string) => Promise<{ success: boolean; message: string }>;
  simulateUnstopStatus: (internshipId: string, status?: ApplicationStatus, stageTitle?: string, title?: string) => Promise<{ success: boolean; message: string }>;
  syncAllUnstop: () => Promise<{ success: boolean; message: string }>;
  untrack: (internshipId: string, title?: string) => Promise<boolean>;
  refreshTracker: () => Promise<void>;
  dismissToast: (id: string) => void;
}

const defaultSummary: ApplicationTrackerSummary = {
  total: 0,
  saved: 0,
  applied: 0,
  interview: 0,
  offer_received: 0,
  rejected: 0,
  withdrawn: 0,
  verified_count: 0,
  unverified_count: 0,
  unstop_count: 0
};

const ApplicationTrackerContext = createContext<ApplicationTrackerContextType | undefined>(undefined);

export const ApplicationTrackerProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, user } = useAuth();

  const [statusMap, setStatusMap] = useState<Record<string, ApplicationStatus>>({});
  const [detailsMap, setDetailsMap] = useState<Record<string, ApplicationStatusDetails>>({});
  const [summary, setSummary] = useState<ApplicationTrackerSummary>(defaultSummary);
  const [loading, setLoading] = useState<boolean>(false);
  const [actionInProgress, setActionInProgress] = useState<Record<string, boolean>>({});
  const [isSyncing, setIsSyncing] = useState<Record<string, boolean>>({});
  const [isBulkSyncing, setIsBulkSyncing] = useState<boolean>(false);
  const [toasts, setToasts] = useState<FeedbackToast[]>([]);

  const addToast = useCallback((message: string, type: 'success' | 'error' | 'info' = 'success') => {
    const id = `${Date.now()}-${Math.random().toString(36).substring(2, 7)}`;
    setToasts((prev) => [...prev, { id, message, type }]);

    // Auto-dismiss after 4 seconds
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4000);
  }, []);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  // Fetch tracking data for the authenticated student
  const refreshTracker = useCallback(async () => {
    if (!isAuthenticated) {
      setStatusMap({});
      setDetailsMap({});
      setSummary(defaultSummary);
      return;
    }

    try {
      const [{ status_map, details_map }, fullData] = await Promise.all([
        getApplicationStatusDetailsMap(),
        getTrackedApplications()
      ]);
      setStatusMap(status_map);
      setDetailsMap(details_map);
      if (fullData?.summary) {
        setSummary(fullData.summary);
      }
    } catch (err: any) {
      console.warn('Could not refresh application tracking data:', err);
    }
  }, [isAuthenticated]);

  // Initial load on authentication
  useEffect(() => {
    let isMounted = true;
    async function load() {
      if (!isAuthenticated) {
        setStatusMap({});
        setDetailsMap({});
        setSummary(defaultSummary);
        return;
      }
      setLoading(true);
      try {
        const [{ status_map, details_map }, fullData] = await Promise.all([
          getApplicationStatusDetailsMap(),
          getTrackedApplications()
        ]);
        if (isMounted) {
          setStatusMap(status_map);
          setDetailsMap(details_map);
          if (fullData?.summary) {
            setSummary(fullData.summary);
          }
        }
      } catch (err: any) {
        if (isMounted) {
          console.warn('Error loading initial application tracking data:', err);
        }
      } finally {
        if (isMounted) setLoading(false);
      }
    }
    load();

    return () => {
      isMounted = false;
    };
  }, [isAuthenticated, user?.id]);

  const getStatus = useCallback(
    (internshipId: string): ApplicationStatus | null => {
      return statusMap[internshipId] || null;
    },
    [statusMap]
  );

  const getStatusDetails = useCallback(
    (internshipId: string): ApplicationStatusDetails | null => {
      return detailsMap[internshipId] || null;
    },
    [detailsMap]
  );

  const saveInternship = useCallback(
    async (internshipId: string, title?: string): Promise<boolean> => {
      setActionInProgress((prev) => ({ ...prev, [internshipId]: true }));
      try {
        const res = await trackApplication(internshipId, 'Saved');
        setStatusMap((prev) => ({ ...prev, [internshipId]: 'Saved' }));
        setDetailsMap((prev) => ({
          ...prev,
          [internshipId]: {
            status: 'Saved',
            status_source: res.application?.status_source || 'MANUAL',
            is_verified: res.application?.is_verified || false,
            sync_status: res.application?.sync_status || 'MANUAL',
            sync_message: res.application?.sync_message,
            applied_at: res.application?.applied_at,
            last_synced_at: res.application?.last_synced_at,
            unstop_application_id: res.application?.unstop_application_id
          }
        }));
        addToast(
          title ? `"${title}" saved to Application Tracker!` : 'Internship saved to Application Tracker!',
          'success'
        );
        refreshTracker();
        return true;
      } catch (err: any) {
        addToast(err.message || 'Failed to save internship', 'error');
        return false;
      } finally {
        setActionInProgress((prev) => ({ ...prev, [internshipId]: false }));
      }
    },
    [addToast, refreshTracker]
  );

  const updateStatus = useCallback(
    async (
      internshipId: string,
      status: ApplicationStatus,
      title?: string,
      notes?: string
    ): Promise<boolean> => {
      setActionInProgress((prev) => ({ ...prev, [internshipId]: true }));
      try {
        const res = await apiUpdateStatus(internshipId, status, notes);
        setStatusMap((prev) => ({ ...prev, [internshipId]: status }));
        setDetailsMap((prev) => ({
          ...prev,
          [internshipId]: {
            status,
            status_source: 'MANUAL',
            is_verified: false,
            sync_status: 'MANUAL',
            sync_message: 'Manually updated by student (self-reported)',
            applied_at: res.application?.applied_at,
            last_synced_at: res.application?.last_synced_at,
            unstop_application_id: res.application?.unstop_application_id
          }
        }));
        addToast(
          title
            ? `Status for "${title}" updated to ${status} (Manual)`
            : `Application status updated to ${status} (Manual)`,
          'success'
        );
        refreshTracker();
        return true;
      } catch (err: any) {
        addToast(err.message || 'Failed to update application status', 'error');
        return false;
      } finally {
        setActionInProgress((prev) => ({ ...prev, [internshipId]: false }));
      }
    },
    [addToast, refreshTracker]
  );

  const syncUnstopStatus = useCallback(
    async (internshipId: string, title?: string): Promise<{ success: boolean; message: string }> => {
      setIsSyncing((prev) => ({ ...prev, [internshipId]: true }));
      try {
        const res = await syncUnstopApplication(internshipId);
        if (res.success && res.application) {
          const updated = res.application;
          setStatusMap((prev) => ({ ...prev, [internshipId]: updated.status }));
          setDetailsMap((prev) => ({
            ...prev,
            [internshipId]: {
              status: updated.status,
              status_source: updated.status_source || 'UNSTOP_SYNC',
              is_verified: true,
              sync_status: updated.sync_status || 'SYNCHRONIZED',
              sync_message: updated.sync_message,
              applied_at: updated.applied_at,
              last_synced_at: updated.last_synced_at,
              unstop_application_id: updated.unstop_application_id
            }
          }));
          addToast(
            title
              ? `Unstop Verified: "${title}" synchronized as ${updated.status}!`
              : `Synchronized with Unstop: ${updated.status}!`,
            'success'
          );
          refreshTracker();
          return { success: true, message: res.message };
        } else {
          // Sync did not find verified application or failed
          if (res.application) {
            const current = res.application;
            setDetailsMap((prev) => ({
              ...prev,
              [internshipId]: {
                status: current.status,
                status_source: current.status_source || 'MANUAL',
                is_verified: false,
                sync_status: current.sync_status || 'VERIFICATION_UNAVAILABLE',
                sync_message: current.sync_message,
                applied_at: current.applied_at,
                last_synced_at: current.last_synced_at,
                unstop_application_id: current.unstop_application_id
              }
            }));
          }
          addToast(res.message || 'Could not verify application on Unstop.', 'info');
          refreshTracker();
          return { success: false, message: res.message };
        }
      } catch (err: any) {
        const msg = err.message || 'Error communicating with Unstop synchronization service';
        addToast(msg, 'error');
        return { success: false, message: msg };
      } finally {
        setIsSyncing((prev) => ({ ...prev, [internshipId]: false }));
      }
    },
    [addToast, refreshTracker]
  );

  const verifyWithApplicationId = useCallback(
    async (
      internshipId: string,
      applicationId: string,
      title?: string
    ): Promise<{ success: boolean; message: string }> => {
      setIsSyncing((prev) => ({ ...prev, [internshipId]: true }));
      try {
        const res = await verifyUnstopApplicationId(internshipId, applicationId);
        if (res && res.application) {
          const updated = res.application;
          setStatusMap((prev) => ({ ...prev, [internshipId]: updated.status }));
          setDetailsMap((prev) => ({
            ...prev,
            [internshipId]: {
              status: updated.status,
              status_source: updated.status_source || 'UNSTOP_SYNC',
              is_verified: true,
              sync_status: updated.sync_status || 'SYNCHRONIZED',
              sync_message: updated.sync_message,
              applied_at: updated.applied_at,
              last_synced_at: updated.last_synced_at,
              unstop_application_id: updated.unstop_application_id
            }
          }));
          addToast(
            title
              ? `Unstop Verified: "${title}" linked with ID ${applicationId}!`
              : `Application verified with Unstop ID: ${applicationId}!`,
            'success'
          );
          await refreshTracker();
          return { success: true, message: res.message };
        }
        return { success: false, message: 'Could not verify Unstop application' };
      } catch (err: any) {
        const msg = err.message || 'Failed to verify Unstop application ID';
        addToast(msg, 'error');
        return { success: false, message: msg };
      } finally {
        setIsSyncing((prev) => ({ ...prev, [internshipId]: false }));
      }
    },
    [addToast, refreshTracker]
  );

  const simulateUnstopStatus = useCallback(
    async (
      internshipId: string,
      status: ApplicationStatus = 'Applied',
      stageTitle?: string,
      title?: string
    ): Promise<{ success: boolean; message: string }> => {
      setIsSyncing((prev) => ({ ...prev, [internshipId]: true }));
      try {
        const res = await simulateUnstopStatusUpdate(internshipId, status, stageTitle);
        if (res && res.application) {
          const updated = res.application;
          setStatusMap((prev) => ({ ...prev, [internshipId]: updated.status }));
          setDetailsMap((prev) => ({
            ...prev,
            [internshipId]: {
              status: updated.status,
              status_source: updated.status_source || 'UNSTOP_SYNC',
              is_verified: true,
              sync_status: updated.sync_status || 'SYNCHRONIZED',
              sync_message: updated.sync_message,
              applied_at: updated.applied_at,
              last_synced_at: updated.last_synced_at,
              unstop_application_id: updated.unstop_application_id
            }
          }));
          addToast(
            title
              ? `Unstop Verified: "${title}" confirmed as ${updated.status}!`
              : `Unstop application confirmed and verified: ${updated.status}!`,
            'success'
          );
          await refreshTracker();
          return { success: true, message: res.message };
        }
        return { success: false, message: 'Could not record Unstop application' };
      } catch (err: any) {
        const msg = err.message || 'Failed to confirm Unstop application status';
        addToast(msg, 'error');
        return { success: false, message: msg };
      } finally {
        setIsSyncing((prev) => ({ ...prev, [internshipId]: false }));
      }
    },
    [addToast, refreshTracker]
  );

  const syncAllUnstop = useCallback(async (): Promise<{ success: boolean; message: string }> => {
    setIsBulkSyncing(true);
    try {
      const res = await syncAllUnstopApplications();
      await refreshTracker();
      const count = res.summary?.synced_count ?? 0;
      addToast(
        count > 0
          ? `Successfully synchronized ${count} Unstop application(s)!`
          : 'Synchronization checked. No new Unstop status updates found.',
        count > 0 ? 'success' : 'info'
      );
      return { success: true, message: res.message };
    } catch (err: any) {
      const msg = err.message || 'Failed to synchronize with Unstop';
      addToast(msg, 'error');
      return { success: false, message: msg };
    } finally {
      setIsBulkSyncing(false);
    }
  }, [addToast, refreshTracker]);

  const untrack = useCallback(
    async (internshipId: string, title?: string): Promise<boolean> => {
      setActionInProgress((prev) => ({ ...prev, [internshipId]: true }));
      try {
        await apiUntrack(internshipId);
        setStatusMap((prev) => {
          const next = { ...prev };
          delete next[internshipId];
          return next;
        });
        setDetailsMap((prev) => {
          const next = { ...prev };
          delete next[internshipId];
          return next;
        });
        addToast(
          title ? `Removed "${title}" from Application Tracker` : 'Removed from Application Tracker',
          'info'
        );
        refreshTracker();
        return true;
      } catch (err: any) {
        addToast(err.message || 'Failed to remove tracked internship', 'error');
        return false;
      } finally {
        setActionInProgress((prev) => ({ ...prev, [internshipId]: false }));
      }
    },
    [addToast, refreshTracker]
  );

  return (
    <ApplicationTrackerContext.Provider
      value={{
        statusMap,
        detailsMap,
        summary,
        loading,
        actionInProgress,
        isSyncing,
        isBulkSyncing,
        toasts,
        getStatus,
        getStatusDetails,
        saveInternship,
        updateStatus,
        syncUnstopStatus,
        verifyWithApplicationId,
        simulateUnstopStatus,
        syncAllUnstop,
        untrack,
        refreshTracker,
        dismissToast
      }}
    >
      {children}

      {/* GLOBAL TOAST NOTIFICATION CONTAINER */}
      <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-2 pointer-events-none max-w-sm w-full px-4">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            onClick={() => dismissToast(toast.id)}
            className={`pointer-events-auto cursor-pointer p-4 rounded-2xl shadow-2xl border backdrop-blur-xl flex items-center justify-between gap-3 text-xs font-semibold transform transition-all animate-in fade-in slide-in-from-bottom-3 duration-200 ${
              toast.type === 'success'
                ? 'bg-slate-900/95 text-emerald-300 border-emerald-500/40 shadow-emerald-950/50'
                : toast.type === 'error'
                ? 'bg-slate-900/95 text-rose-300 border-rose-500/40 shadow-rose-950/50'
                : 'bg-slate-900/95 text-indigo-300 border-indigo-500/40 shadow-indigo-950/50'
            }`}
          >
            <div className="flex items-center gap-2.5">
              <span
                className={`w-2 h-2 rounded-full shrink-0 ${
                  toast.type === 'success'
                    ? 'bg-emerald-400 animate-pulse'
                    : toast.type === 'error'
                    ? 'bg-rose-400'
                    : 'bg-indigo-400'
                }`}
              />
              <span className="leading-snug">{toast.message}</span>
            </div>
            <span className="text-[10px] text-slate-500 hover:text-slate-300 ml-2">×</span>
          </div>
        ))}
      </div>
    </ApplicationTrackerContext.Provider>
  );
};

export const useApplicationTracker = (): ApplicationTrackerContextType => {
  const context = useContext(ApplicationTrackerContext);
  if (!context) {
    throw new Error('useApplicationTracker must be used within an ApplicationTrackerProvider');
  }
  return context;
};
