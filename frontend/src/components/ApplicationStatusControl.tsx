import React, { useState, useRef, useEffect, useCallback } from 'react';
import { createPortal } from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Bookmark,
  BookmarkCheck,
  Send,
  Calendar,
  Award,
  XCircle,
  Archive,
  ChevronDown,
  Check,
  Trash2,
  Loader2,
  RefreshCw,
  ShieldCheck,
  UserCheck
} from 'lucide-react';
import { useApplicationTracker } from '../context/ApplicationTrackerContext';
import type { ApplicationStatus } from '../types';

interface ApplicationStatusControlProps {
  internshipId: string;
  internshipTitle?: string;
  size?: 'sm' | 'md' | 'lg';
  variant?: 'badge' | 'button' | 'hero';
  showLabel?: boolean;
  className?: string;
  onStatusChanged?: (newStatus: ApplicationStatus | null) => void;
}

const statusConfig: Record<
  ApplicationStatus,
  {
    label: string;
    icon: React.ElementType;
    badgeClass: string;
    dotClass: string;
    description: string;
  }
> = {
  Saved: {
    label: 'Saved',
    icon: BookmarkCheck,
    badgeClass: 'bg-purple-500/15 text-purple-300 border-purple-500/30 hover:bg-purple-500/25',
    dotClass: 'bg-purple-400',
    description: 'Saved for later review'
  },
  Applied: {
    label: 'Applied',
    icon: Send,
    badgeClass: 'bg-sky-500/15 text-sky-300 border-sky-500/30 hover:bg-sky-500/25',
    dotClass: 'bg-sky-400',
    description: 'Application submitted'
  },
  Interview: {
    label: 'Interview',
    icon: Calendar,
    badgeClass: 'bg-amber-500/15 text-amber-300 border-amber-500/30 hover:bg-amber-500/25',
    dotClass: 'bg-amber-400',
    description: 'Interview round active'
  },
  'Offer Received': {
    label: 'Offer Received',
    icon: Award,
    badgeClass: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30 hover:bg-emerald-500/25',
    dotClass: 'bg-emerald-400',
    description: 'Received official offer'
  },
  Rejected: {
    label: 'Rejected',
    icon: XCircle,
    badgeClass: 'bg-rose-500/15 text-rose-300 border-rose-500/30 hover:bg-rose-500/25',
    dotClass: 'bg-rose-400',
    description: 'Application not moving forward'
  },
  Withdrawn: {
    label: 'Withdrawn',
    icon: Archive,
    badgeClass: 'bg-slate-800 text-slate-400 border-slate-700/80 hover:bg-slate-700',
    dotClass: 'bg-slate-500',
    description: 'Withdrawn by student'
  }
};

const allStatuses: ApplicationStatus[] = [
  'Saved',
  'Applied',
  'Interview',
  'Offer Received',
  'Rejected',
  'Withdrawn'
];

interface FloatingMenuProps {
  isOpen: boolean;
  anchorRef: React.RefObject<HTMLDivElement | null>;
  menuRef: React.RefObject<HTMLDivElement | null>;
  widthClass?: string;
  children: React.ReactNode;
}

/**
 * Portaled floating menu that escapes all card/grid stacking contexts
 * and renders at root level with fixed coordinates and maximum z-index.
 */
const FloatingMenu: React.FC<FloatingMenuProps> = ({
  isOpen,
  anchorRef,
  menuRef,
  widthClass = 'w-72',
  children
}) => {
  const [coords, setCoords] = useState<{ top: number; left: number; openUp?: boolean } | null>(null);

  const updateCoords = useCallback(() => {
    if (!anchorRef.current) return;
    const rect = anchorRef.current.getBoundingClientRect();

    const menuWidth = Math.min(288, window.innerWidth - 24);
    const menuHeight = 320;

    // Check if bottom viewport space is tight, flip upwards if needed
    const spaceBelow = window.innerHeight - rect.bottom;
    const openUp = spaceBelow < menuHeight && rect.top > menuHeight;

    const top = openUp ? Math.max(8, rect.top - menuHeight - 6) : rect.bottom + 6;

    // Align to left of button, clamped within viewport bounds
    let left = rect.left;
    if (left + menuWidth > window.innerWidth - 12) {
      left = Math.max(12, window.innerWidth - menuWidth - 12);
    }
    if (left < 12) {
      left = 12;
    }

    setCoords({ top, left, openUp });
  }, [anchorRef]);

  useEffect(() => {
    if (isOpen) {
      updateCoords();
      const onScrollOrResize = () => {
        updateCoords();
      };
      window.addEventListener('scroll', onScrollOrResize, true);
      window.addEventListener('resize', onScrollOrResize);
      return () => {
        window.removeEventListener('scroll', onScrollOrResize, true);
        window.removeEventListener('resize', onScrollOrResize);
      };
    }
  }, [isOpen, updateCoords]);

  if (!isOpen || !coords) return null;

  return createPortal(
    <AnimatePresence>
      <motion.div
        ref={menuRef}
        initial={{ opacity: 0, y: coords.openUp ? -4 : 6, scale: 0.96 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: coords.openUp ? -4 : 4, scale: 0.96 }}
        transition={{ duration: 0.15 }}
        style={{
          position: 'fixed',
          top: coords.top,
          left: coords.left,
          zIndex: 99999
        }}
        className={`${widthClass} max-w-[calc(100vw-24px)] bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl shadow-black/95 p-2 text-left backdrop-blur-2xl ring-1 ring-white/10`}
      >
        {children}
      </motion.div>
    </AnimatePresence>,
    document.body
  );
};

export const ApplicationStatusControl: React.FC<ApplicationStatusControlProps> = ({
  internshipId,
  internshipTitle = 'Internship',
  size = 'md',
  variant = 'badge',
  showLabel = true,
  className = '',
  onStatusChanged
}) => {
  const {
    getStatus,
    getStatusDetails,
    saveInternship,
    updateStatus,
    syncUnstopStatus,
    untrack,
    actionInProgress,
    isSyncing
  } = useApplicationTracker();

  const currentStatus = getStatus(internshipId);
  const details = getStatusDetails(internshipId);
  const isBusy = !!actionInProgress[internshipId];
  const isSyncActive = !!isSyncing[internshipId];

  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  // Close dropdown on outside click or Escape
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      const target = e.target as Node;
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(target) &&
        (!menuRef.current || !menuRef.current.contains(target))
      ) {
        setIsOpen(false);
      }
    };

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setIsOpen(false);
    };

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
      document.addEventListener('keydown', handleKeyDown);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [isOpen]);

  const handleSelectStatus = async (status: ApplicationStatus, e: React.MouseEvent) => {
    e.stopPropagation();
    e.preventDefault();
    if (isBusy || isSyncActive) return;

    setIsOpen(false);
    const success = await updateStatus(internshipId, status, internshipTitle);
    if (success && onStatusChanged) {
      onStatusChanged(status);
    }
  };

  const handleQuickSave = async (e: React.MouseEvent) => {
    e.stopPropagation();
    e.preventDefault();
    if (isBusy || isSyncActive) return;

    const success = await saveInternship(internshipId, internshipTitle);
    if (success && onStatusChanged) {
      onStatusChanged('Saved');
    }
  };

  const handleTriggerSync = async (e: React.MouseEvent) => {
    e.stopPropagation();
    e.preventDefault();
    if (isBusy || isSyncActive) return;

    const res = await syncUnstopStatus(internshipId, internshipTitle);
    if (res.success && onStatusChanged) {
      const updatedStatus = getStatus(internshipId);
      onStatusChanged(updatedStatus);
    }
  };

  const handleUntrack = async (e: React.MouseEvent) => {
    e.stopPropagation();
    e.preventDefault();
    if (isBusy || isSyncActive) return;

    setIsOpen(false);
    const success = await untrack(internshipId, internshipTitle);
    if (success && onStatusChanged) {
      onStatusChanged(null);
    }
  };

  // Sizing definitions
  const sizeClasses = {
    sm: 'text-[11px] px-2.5 py-1 gap-1.5 rounded-lg',
    md: 'text-xs px-3 py-1.5 gap-2 rounded-xl',
    lg: 'text-sm px-4 py-2.5 gap-2.5 rounded-2xl'
  }[size];

  const iconSizes = {
    sm: 'w-3 h-3',
    md: 'w-3.5 h-3.5',
    lg: 'w-4 h-4'
  }[size];

  const isVerified = details?.is_verified ?? false;

  // Untracked state: show Save button or Hero track button
  if (!currentStatus || !statusConfig[currentStatus]) {
    if (variant === 'hero') {
      return (
        <div className={`relative ${className}`} ref={dropdownRef}>
          <button
            type="button"
            disabled={isBusy}
            onClick={() => setIsOpen(!isOpen)}
            className="w-full py-3.5 px-6 bg-purple-600/20 hover:bg-purple-600/30 text-purple-300 font-bold text-sm rounded-2xl border border-purple-500/40 shadow-lg shadow-purple-600/10 flex items-center justify-center gap-2 transition-all transform hover:-translate-y-0.5 cursor-pointer disabled:opacity-50"
            title="Track this internship application"
          >
            {isBusy ? (
              <Loader2 className="w-4 h-4 animate-spin text-purple-400" />
            ) : (
              <Bookmark className="w-4 h-4 text-purple-400" />
            )}
            <span>Track Application Status</span>
            <ChevronDown className={`w-3.5 h-3.5 transition-transform ${isOpen ? 'rotate-180' : ''}`} />
          </button>

          {/* PORTAL DROPDOWN MENU */}
          <FloatingMenu isOpen={isOpen} anchorRef={dropdownRef} menuRef={menuRef} widthClass="w-72">
            <div className="px-3 py-2 border-b border-slate-800 text-[11px] font-semibold text-slate-400">
              Select Status to Track:
            </div>
            <div className="py-1 space-y-0.5">
              {allStatuses.map((st) => {
                const cfg = statusConfig[st];
                const StIcon = cfg.icon;
                return (
                  <button
                    key={st}
                    onClick={(e) => handleSelectStatus(st, e)}
                    className="w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs text-slate-300 hover:text-white hover:bg-slate-800 transition-colors text-left cursor-pointer"
                  >
                    <div className="flex items-center gap-2.5">
                      <span className={`w-2 h-2 rounded-full ${cfg.dotClass}`} />
                      <StIcon className="w-3.5 h-3.5 text-slate-400" />
                      <span className="font-medium">{st}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          </FloatingMenu>
        </div>
      );
    }

    // Default button / badge for untracked: Quick Save
    return (
      <div className={`relative inline-block ${className}`} ref={dropdownRef}>
        <div className="inline-flex items-center rounded-xl overflow-hidden border border-slate-800 hover:border-purple-500/40 bg-slate-900/80 transition-all">
          <button
            type="button"
            disabled={isBusy}
            onClick={handleQuickSave}
            className={`inline-flex items-center font-medium text-slate-300 hover:text-purple-300 hover:bg-purple-500/10 transition-colors ${sizeClasses}`}
            title="Save for Later"
          >
            {isBusy ? (
              <Loader2 className={`${iconSizes} animate-spin text-purple-400`} />
            ) : (
              <Bookmark className={`${iconSizes} text-slate-400 group-hover:text-purple-400`} />
            )}
            {showLabel && <span>Save for Later</span>}
          </button>
          <button
            type="button"
            disabled={isBusy}
            onClick={(e) => {
              e.stopPropagation();
              setIsOpen(!isOpen);
            }}
            className="px-1.5 py-1.5 border-l border-slate-800 text-slate-400 hover:text-white hover:bg-slate-800/80 transition-colors cursor-pointer"
            title="Choose specific tracking status"
          >
            <ChevronDown className="w-3 h-3" />
          </button>
        </div>

        {/* PORTAL DROPDOWN MENU */}
        <FloatingMenu isOpen={isOpen} anchorRef={dropdownRef} menuRef={menuRef} widthClass="w-64">
          <div className="px-3 py-1.5 text-[10px] uppercase font-bold text-slate-400 tracking-wider border-b border-slate-800/80 mb-1">
            Track Application As:
          </div>
          <div className="space-y-0.5">
            {allStatuses.map((st) => {
              const cfg = statusConfig[st];
              const StIcon = cfg.icon;
              return (
                <button
                  key={st}
                  onClick={(e) => handleSelectStatus(st, e)}
                  className="w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs text-slate-300 hover:text-white hover:bg-slate-800 transition-colors text-left cursor-pointer"
                >
                  <div className="flex items-center gap-2">
                    <span className={`w-2 h-2 rounded-full ${cfg.dotClass}`} />
                    <StIcon className="w-3.5 h-3.5 text-slate-400" />
                    <span className="font-medium">{st}</span>
                  </div>
                </button>
              );
            })}
          </div>
        </FloatingMenu>
      </div>
    );
  }

  // Tracked State: Shows current status badge with verification icon & dropdown
  const config = statusConfig[currentStatus];
  const IconComponent = config.icon;

  return (
    <div className={`relative inline-block ${className}`} ref={dropdownRef}>
      <button
        type="button"
        disabled={isBusy || isSyncActive}
        onClick={(e) => {
          e.stopPropagation();
          e.preventDefault();
          setIsOpen(!isOpen);
        }}
        className={`inline-flex items-center font-semibold border transition-all shadow-sm ${config.badgeClass} ${sizeClasses} cursor-pointer select-none`}
        title={`Status: ${config.label} (${isVerified ? 'Unstop Verified' : 'Self-Reported'}). Click to manage.`}
      >
        {isBusy || isSyncActive ? (
          <Loader2 className={`${iconSizes} animate-spin`} />
        ) : isVerified ? (
          <ShieldCheck className={`${iconSizes} text-emerald-400 shrink-0`} />
        ) : (
          <span className={`w-2 h-2 rounded-full ${config.dotClass}`} />
        )}

        <IconComponent className={iconSizes} />
        {showLabel && <span>{config.label}</span>}

        {/* VERIFICATION BADGE INDICATOR */}
        {isVerified && (
          <span className="hidden sm:inline-block px-1 py-0.2 bg-emerald-500/20 text-emerald-300 text-[9px] font-bold rounded border border-emerald-500/30">
            Unstop
          </span>
        )}

        <ChevronDown
          className={`w-3 h-3 opacity-70 transition-transform ${isOpen ? 'rotate-180' : ''}`}
        />
      </button>

      {/* PORTAL DROPDOWN MENU */}
      <FloatingMenu isOpen={isOpen} anchorRef={dropdownRef} menuRef={menuRef} widthClass="w-72">
        {/* SOURCE & VERIFICATION BANNER */}
        <div className="p-2.5 rounded-xl bg-slate-950/80 border border-slate-800/80 mb-2">
          <div className="flex items-center justify-between text-[11px] mb-1">
            <span className="text-slate-400 font-medium">Status Source:</span>
            {isVerified ? (
              <span className="flex items-center gap-1 text-emerald-400 font-bold">
                <ShieldCheck className="w-3.5 h-3.5" />
                <span>Unstop Verified</span>
              </span>
            ) : (
              <span className="flex items-center gap-1 text-slate-400 font-semibold">
                <UserCheck className="w-3.5 h-3.5" />
                <span>Self-Reported</span>
              </span>
            )}
          </div>

          {details?.sync_message && (
            <p className="text-[10px] text-slate-400 leading-tight">
              {details.sync_message}
            </p>
          )}

          {details?.applied_at && (
            <div className="text-[10px] text-slate-500 mt-1">
              Applied: {new Date(details.applied_at).toLocaleDateString()}
            </div>
          )}
        </div>

        {/* SYNC WITH UNSTOP BUTTON */}
        <div className="mb-2">
          <button
            type="button"
            disabled={isBusy || isSyncActive}
            onClick={handleTriggerSync}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold text-purple-300 bg-purple-600/15 hover:bg-purple-600/25 border border-purple-500/30 transition-all shadow-sm cursor-pointer disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isSyncActive ? 'animate-spin text-purple-400' : ''}`} />
            <span>{isSyncActive ? 'Checking Unstop...' : 'Sync with Unstop'}</span>
          </button>
        </div>

        {/* STATUS OPTIONS */}
        <div className="px-2 py-1 text-[10px] uppercase font-bold text-slate-400 tracking-wider">
          Update Status Manually:
        </div>
        <div className="py-1 space-y-0.5">
          {allStatuses.map((st) => {
            const cfg = statusConfig[st];
            const StIcon = cfg.icon;
            const isSelected = currentStatus === st;

            return (
              <button
                key={st}
                onClick={(e) => handleSelectStatus(st, e)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs transition-colors cursor-pointer ${
                  isSelected
                    ? 'bg-purple-600/20 text-purple-300 font-bold border border-purple-500/30'
                    : 'text-slate-300 hover:text-white hover:bg-slate-800/80'
                }`}
              >
                <div className="flex items-center gap-2">
                  <span className={`w-2 h-2 rounded-full ${cfg.dotClass}`} />
                  <StIcon className={`w-3.5 h-3.5 ${isSelected ? 'text-purple-400' : 'text-slate-400'}`} />
                  <span>{st}</span>
                </div>
                {isSelected && <Check className="w-3.5 h-3.5 text-purple-400" />}
              </button>
            );
          })}
        </div>

        {/* UNTRACK ACTION */}
        <div className="pt-1 mt-1 border-t border-slate-800/80">
          <button
            type="button"
            onClick={handleUntrack}
            className="w-full flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs text-rose-400 hover:text-rose-300 hover:bg-rose-500/10 transition-colors cursor-pointer"
          >
            <Trash2 className="w-3.5 h-3.5 text-rose-400" />
            <span>Remove from Tracker</span>
          </button>
        </div>
      </FloatingMenu>
    </div>
  );
};

export default ApplicationStatusControl;
