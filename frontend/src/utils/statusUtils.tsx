import React from 'react';
import { Calendar, AlertCircle, Clock } from 'lucide-react';

export type EffectiveApplicationStatus = 'open' | 'expired' | 'closed' | 'unknown';

export interface StatusEvaluation {
  status: EffectiveApplicationStatus;
  label: string;
  badgeClass: string;
  dotColor?: string;
  isExpired: boolean;
  isClosed: boolean;
  isOpen: boolean;
  deadlineDisplay?: string;
}

export function evaluateClientInternshipStatus(item?: {
  is_active?: boolean;
  application_status?: string;
  deadline?: string | null;
  deadline_display?: string;
}): StatusEvaluation {
  if (!item) {
    return {
      status: 'unknown',
      label: 'Unavailable',
      badgeClass: 'bg-slate-800 text-slate-400 border-slate-700',
      isExpired: false,
      isClosed: true,
      isOpen: false,
    };
  }

  const { is_active, application_status, deadline, deadline_display } = item;

  // Format display string if not already provided
  let displayDate = deadline_display;
  if (!displayDate && deadline) {
    try {
      const dt = new Date(deadline);
      if (!isNaN(dt.getTime())) {
        displayDate = dt.toLocaleDateString(undefined, {
          day: 'numeric',
          month: 'short',
          year: 'numeric'
        });
      }
    } catch {
      displayDate = undefined;
    }
  }

  // 1. Explicit closed
  if (application_status === 'closed' || is_active === false && !deadline) {
    return {
      status: 'closed',
      label: 'Closed',
      badgeClass: 'bg-rose-500/10 text-rose-400 border-rose-500/20',
      isExpired: false,
      isClosed: true,
      isOpen: false,
      deadlineDisplay: displayDate
    };
  }

  // 2. Deadline evaluation
  if (deadline) {
    try {
      const deadlineDt = new Date(deadline);
      const now = new Date();
      if (!isNaN(deadlineDt.getTime())) {
        // If deadline has passed or backend marked it expired
        if (deadlineDt.getTime() < now.getTime() || application_status === 'expired') {
          return {
            status: 'expired',
            label: 'Expired',
            badgeClass: 'bg-rose-500/10 text-rose-400 border border-rose-500/30',
            isExpired: true,
            isClosed: true,
            isOpen: false,
            deadlineDisplay: displayDate
          };
        }
      }
    } catch {
      // Unparseable
    }
  }

  // 3. Backend marked expired
  if (application_status === 'expired') {
    return {
      status: 'expired',
      label: 'Expired',
      badgeClass: 'bg-rose-500/10 text-rose-400 border border-rose-500/30',
      isExpired: true,
      isClosed: true,
      isOpen: false,
      deadlineDisplay: displayDate
    };
  }

  // 4. Open status
  if (application_status === 'open' || is_active === true) {
    return {
      status: 'open',
      label: 'Active',
      badgeClass: 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20',
      dotColor: 'bg-emerald-400',
      isExpired: false,
      isClosed: false,
      isOpen: true,
      deadlineDisplay: displayDate
    };
  }

  // 5. Unknown
  return {
    status: 'unknown',
    label: 'Deadline Unspecified',
    badgeClass: 'bg-slate-800/80 text-slate-400 border border-slate-700/60',
    isExpired: false,
    isClosed: false,
    isOpen: false,
    deadlineDisplay: displayDate || 'Unspecified'
  };
}

interface StatusBadgeProps {
  item?: {
    is_active?: boolean;
    application_status?: string;
    deadline?: string | null;
    deadline_display?: string;
  };
  size?: 'xs' | 'sm' | 'md';
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ item, size = 'xs', className = '' }) => {
  const evalRes = evaluateClientInternshipStatus(item);

  const textSize = size === 'xs' ? 'text-[10px] px-2 py-0.5' : size === 'sm' ? 'text-xs px-2.5 py-1' : 'text-sm px-3 py-1';

  return (
    <span
      className={`inline-flex items-center gap-1.5 font-semibold rounded-md border ${evalRes.badgeClass} ${textSize} ${className}`}
      title={evalRes.isExpired ? `Application deadline passed on ${evalRes.deadlineDisplay || 'date'}` : evalRes.label}
    >
      {evalRes.isOpen ? (
        <span className={`w-1.5 h-1.5 rounded-full ${evalRes.dotColor || 'bg-emerald-400'} animate-pulse`} />
      ) : evalRes.isExpired ? (
        <Clock className="w-3 h-3 text-rose-400 flex-shrink-0" />
      ) : evalRes.isClosed ? (
        <AlertCircle className="w-3 h-3 text-rose-400 flex-shrink-0" />
      ) : null}
      <span>{evalRes.label}</span>
    </span>
  );
};

interface DeadlineDisplayBadgeProps {
  item?: {
    deadline?: string | null;
    deadline_display?: string;
    application_status?: string;
  };
  deadline?: string | null;
  deadlineDisplay?: string;
  isExpired?: boolean;
  className?: string;
}

export const DeadlineDisplayBadge: React.FC<DeadlineDisplayBadgeProps> = ({
  item,
  deadline,
  deadlineDisplay,
  isExpired,
  className = ''
}) => {
  const actualDeadline = deadline !== undefined ? deadline : item?.deadline;
  const actualDisplay = deadlineDisplay || item?.deadline_display;
  const actualIsExpired = isExpired !== undefined ? isExpired : item?.application_status === 'expired';

  let display = actualDisplay;
  if (!display && actualDeadline) {
    try {
      const dt = new Date(actualDeadline);
      if (!isNaN(dt.getTime())) {
        display = dt.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
      }
    } catch {
      display = undefined;
    }
  }

  if (!display && !actualDeadline) return null;

  return (
    <span
      className={`inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-md border ${
        actualIsExpired
          ? 'bg-rose-500/10 text-rose-300 border-rose-500/20'
          : 'bg-amber-500/10 text-amber-300 border-amber-500/20'
      } ${className}`}
      title={actualIsExpired ? `Expired on: ${display}` : `Application Deadline: ${display}`}
    >
      <Calendar className="w-3 h-3 flex-shrink-0" />
      <span>{actualIsExpired ? 'Closed:' : 'Deadline:'} {display}</span>
    </span>
  );
};
