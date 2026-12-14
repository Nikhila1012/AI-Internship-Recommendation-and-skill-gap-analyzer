import React from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { ArrowLeft, ChevronRight, Home } from 'lucide-react';

export interface BreadcrumbItem {
  label: string;
  to?: string;
}

export interface NavigationHeaderProps {
  /** Explicit fallback URL if no location.state.from exists */
  backTo?: string;
  /** Custom label for the back button (e.g. "Back to Internship", "Back to Projects") */
  backLabel?: string;
  /** Breadcrumb items for deep navigation orientation */
  breadcrumbs?: BreadcrumbItem[];
  /** Optional custom back handler (e.g. for dirty form prompt) */
  onBack?: () => void;
  /** Optional element to render on the right side of the navigation bar */
  actionRight?: React.ReactNode;
  /** Custom wrapper CSS class */
  className?: string;
}

export const NavigationHeader: React.FC<NavigationHeaderProps> = ({
  backTo = '/dashboard',
  backLabel,
  breadcrumbs = [],
  onBack,
  actionRight,
  className = ''
}) => {
  const navigate = useNavigate();
  const location = useLocation();

  // 1. Determine destination URL:
  // If location.state.from is a valid in-app route string, use it.
  // Otherwise, use the explicit backTo fallback.
  const stateFrom = location.state?.from;
  const stateFromLabel = location.state?.fromLabel;

  const resolvedBackTo: string =
    typeof stateFrom === 'string' && stateFrom.startsWith('/')
      ? stateFrom
      : (stateFrom?.pathname
          ? `${stateFrom.pathname}${stateFrom.search || ''}${stateFrom.hash || ''}`
          : backTo);

  // 2. Determine display label for back button:
  // If backLabel prop was provided, prefer it.
  // Else if stateFromLabel was provided, use "Back to " + stateFromLabel.
  // Otherwise generate sensible label from resolvedBackTo.
  const getComputedLabel = (): string => {
    if (backLabel) return backLabel;
    if (stateFromLabel) return `Back to ${stateFromLabel}`;

    if (resolvedBackTo.startsWith('/internships/')) return 'Back to Internship';
    if (resolvedBackTo.startsWith('/internships')) return 'Back to Internships';
    if (resolvedBackTo.startsWith('/skill-gap')) return 'Back to Skill Gap Report';
    if (resolvedBackTo.startsWith('/projects')) return 'Back to Projects';
    if (resolvedBackTo.startsWith('/what-if')) return 'Back to What-If Simulator';
    if (resolvedBackTo.startsWith('/applications')) return 'Back to Application Tracker';
    if (resolvedBackTo.startsWith('/profile')) return 'Back to Profile';
    if (resolvedBackTo.startsWith('/dashboard')) return 'Back to Dashboard';
    return 'Back';
  };

  const computedLabel = getComputedLabel();

  const handleBackClick = () => {
    if (onBack) {
      onBack();
      return;
    }

    // Direct navigation to resolvedBackTo ensures predictable target,
    // preserves query parameters, and avoids getting stuck in browser history loops.
    navigate(resolvedBackTo);
  };

  return (
    <nav
      aria-label="Contextual Page Navigation"
      className={`flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3 mb-2 border-b border-slate-800/80 ${className}`}
    >
      <div className="flex flex-wrap items-center gap-2.5 min-w-0">
        {/* BACK / RETURN BUTTON */}
        <button
          type="button"
          onClick={handleBackClick}
          className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-semibold text-slate-300 hover:text-white bg-slate-900/90 hover:bg-slate-800 border border-slate-800 hover:border-indigo-500/40 transition-all duration-150 shadow-sm cursor-pointer group shrink-0"
          title={`Return to ${computedLabel}`}
        >
          <ArrowLeft className="w-3.5 h-3.5 text-slate-400 group-hover:text-indigo-400 group-hover:-translate-x-0.5 transition-transform" />
          <span>{computedLabel}</span>
        </button>

        {/* BREADCRUMB TRAIL */}
        {breadcrumbs.length > 0 && (
          <div className="hidden sm:flex items-center gap-1.5 text-xs text-slate-400 min-w-0">
            <span className="text-slate-600">|</span>
            <Link
              to="/dashboard"
              className="text-slate-500 hover:text-slate-300 transition-colors p-1 rounded hover:bg-slate-900"
              title="Dashboard Overview"
            >
              <Home className="w-3.5 h-3.5" />
            </Link>

            {breadcrumbs.map((crumb, idx) => {
              const isLast = idx === breadcrumbs.length - 1;
              return (
                <React.Fragment key={`${crumb.label}-${idx}`}>
                  <ChevronRight className="w-3 h-3 text-slate-600 shrink-0" />
                  {crumb.to && !isLast ? (
                    <Link
                      to={crumb.to}
                      className="text-slate-400 hover:text-indigo-300 transition-colors truncate max-w-[140px] md:max-w-[200px]"
                      title={crumb.label}
                    >
                      {crumb.label}
                    </Link>
                  ) : (
                    <span
                      className={`truncate max-w-[160px] md:max-w-[260px] ${
                        isLast ? 'text-slate-200 font-semibold' : 'text-slate-400'
                      }`}
                      title={crumb.label}
                    >
                      {crumb.label}
                    </span>
                  )}
                </React.Fragment>
              );
            })}
          </div>
        )}
      </div>

      {/* OPTIONAL RIGHT-SIDE CONTROLS */}
      {actionRight && (
        <div className="flex items-center gap-2 shrink-0">
          {actionRight}
        </div>
      )}
    </nav>
  );
};
export default NavigationHeader;
