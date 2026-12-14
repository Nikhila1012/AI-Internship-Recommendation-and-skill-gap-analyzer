import React, { useState, useRef, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';

import {
  LayoutDashboard,
  Briefcase,
  User as UserIcon,
  Target,
  FolderGit2,
  Sparkles,
  FileText,
  ShieldCheck,
  Menu,
  X,
  Bot,
  ChevronRight,
  ChevronDown,
  LogOut,
  Lock,
  CheckCircle2,
  AlertCircle,
  BookmarkCheck
} from 'lucide-react';
import { useProfile } from '../context/ProfileContext';
import { useAuth } from '../context/AuthContext';

interface SidebarItem {
  name: string;
  path: string;
  icon: React.ElementType;
  protected: boolean;
  adminOnly?: boolean;
}

const sidebarItems: SidebarItem[] = [
  { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard, protected: true },
  { name: 'Internships', path: '/internships', icon: Briefcase, protected: true },
  { name: 'Application Tracker', path: '/applications', icon: BookmarkCheck, protected: true },
  { name: 'Skill Gap', path: '/skill-gap', icon: Target, protected: true },
  { name: 'Projects', path: '/projects', icon: FolderGit2, protected: true },
  { name: 'What-If Simulator', path: '/what-if', icon: Sparkles, protected: true },
  { name: 'Resume Analyzer', path: '/resume-analyzer', icon: FileText, protected: true },
  { name: 'Admin', path: '/admin', icon: ShieldCheck, protected: true, adminOnly: true },
];

export const DashboardLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const { activeProfile } = useProfile();
  const { user, logout, profileCompleted } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [lockNotice, setLockNotice] = useState<string | null>(null);

  const [dropdownOpen, setDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  const displayName = user?.name || activeProfile?.name || 'Student';
  const displayEmail = user?.email || activeProfile?.email || 'student@example.com';
  const userInitial = displayName.charAt(0).toUpperCase();

  const isProfileActive = location.pathname.startsWith('/profile');

  // Close dropdown on click outside or Escape key
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setDropdownOpen(false);
      }
    };

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setDropdownOpen(false);
      }
    };

    if (dropdownOpen) {
      document.addEventListener('mousedown', handleClickOutside);
      document.addEventListener('keydown', handleKeyDown);
    }

    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [dropdownOpen]);

  // Close dropdown on navigation
  useEffect(() => {
    setDropdownOpen(false);
  }, [location.pathname]);

  const visibleSidebarItems = sidebarItems.filter((item) => {
    if (item.adminOnly && user?.role !== 'admin') {
      return false;
    }
    return true;
  });

  const getHeaderTitle = () => {
    if (isProfileActive) return 'My Profile';
    return visibleSidebarItems.find((item) => location.pathname.startsWith(item.path))?.name || 'Overview';
  };

  const getHeaderSubtitle = () => {
    if (isProfileActive) return 'Manage your academic background, skills, and career preferences';
    return 'AI Internship Recommendation & Skill Gap Analysis Platform';
  };

  const handleProtectedClick = (e: React.MouseEvent, item: SidebarItem) => {
    if (item.protected && !profileCompleted) {
      e.preventDefault();
      setLockNotice(`Complete your student profile first to unlock ${item.name}.`);
      navigate('/profile');
      setTimeout(() => setLockNotice(null), 5000);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col md:flex-row">
      {/* MOBILE TOP NAVBAR */}
      <div className="md:hidden flex items-center justify-between px-4 py-3 bg-slate-900/90 backdrop-blur border-b border-slate-800 sticky top-0 z-40">
        <Link to="/" className="flex items-center gap-2">
          <div className="p-2 bg-indigo-600 rounded-lg text-white shadow-lg shadow-indigo-500/30">
            <Bot className="w-5 h-5" />
          </div>
          <span className="font-bold font-heading text-lg tracking-tight bg-gradient-to-r from-white via-slate-200 to-indigo-400 bg-clip-text text-transparent">
            SkillGap AI
          </span>
        </Link>
        <div className="flex items-center gap-2">
          {/* PROFILE BUTTON ON MOBILE TOP NAVBAR */}
          <Link
            to="/profile"
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border transition-all ${
              isProfileActive
                ? 'bg-indigo-600 text-white border-indigo-500 shadow-md shadow-indigo-600/25'
                : 'text-slate-300 hover:text-white bg-slate-800/90 border-slate-700 hover:bg-slate-700'
            }`}
          >
            <UserIcon className="w-3.5 h-3.5 text-indigo-400" />
            <span>Profile</span>
          </Link>
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="p-2 text-slate-400 hover:text-white bg-slate-800/80 rounded-lg border border-slate-700"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>

      {/* MOBILE DRAWER OVERLAY */}
      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setMobileOpen(false)}
            className="md:hidden fixed inset-0 bg-black/60 backdrop-blur-sm z-40"
          />
        )}
      </AnimatePresence>

      {/* DESKTOP SIDEBAR & MOBILE DRAWER */}
      <aside
        className={`fixed md:sticky top-0 z-50 h-screen w-72 bg-slate-900/95 md:bg-slate-900/60 backdrop-blur-xl border-r border-slate-800/80 flex flex-col justify-between transition-transform duration-300 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'
        }`}
      >
        <div>
          {/* LOGO */}
          <div className="p-6 border-b border-slate-800/60 hidden md:flex items-center gap-3">
            <div className="p-2.5 bg-gradient-to-tr from-indigo-600 to-violet-500 rounded-xl text-white shadow-lg shadow-indigo-500/25">
              <Bot className="w-6 h-6" />
            </div>
            <div>
              <h1 className="font-bold text-lg font-heading tracking-tight bg-gradient-to-r from-white via-indigo-100 to-indigo-400 bg-clip-text text-transparent">
                SkillGap AI
              </h1>
              <p className="text-xs text-slate-400">Career & Recommendation Engine</p>
            </div>
          </div>

          {/* USER ACCOUNT & PROFILE COMPLETION BADGE */}
          <Link
            to="/profile"
            onClick={() => setMobileOpen(false)}
            className="block p-4 mx-3 my-4 bg-slate-800/50 hover:bg-slate-800/80 border border-slate-700/50 hover:border-indigo-500/40 rounded-xl transition-all group"
          >
            <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
              <span className="group-hover:text-indigo-300 transition-colors">Logged In User</span>
              <span className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded border ${
                profileCompleted
                  ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                  : 'bg-amber-500/10 text-amber-300 border-amber-500/30'
              }`}>
                {profileCompleted ? 'Complete' : 'Incomplete'}
              </span>
            </div>
            <div className="font-semibold text-slate-200 group-hover:text-white truncate flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${profileCompleted ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`}></span>
              {displayName}
            </div>
            <div className="text-[11px] text-slate-400 truncate mt-0.5">
              {displayEmail}
            </div>
          </Link>

          {/* SIDEBAR NAVIGATION LINKS */}
          <nav className="px-3 space-y-1">
            {visibleSidebarItems.map((item) => {
              const isActive = location.pathname === item.path || (item.path !== '/' && location.pathname.startsWith(item.path));
              const isLocked = item.protected && !profileCompleted;
              const Icon = item.icon;

              return (
                <Link
                  key={item.path}
                  to={item.path}
                  onClick={(e) => {
                    handleProtectedClick(e, item);
                    setMobileOpen(false);
                  }}
                  className={`flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 group ${
                    isActive
                      ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-600/20 font-semibold'
                      : isLocked
                      ? 'text-slate-500 hover:text-slate-300 hover:bg-slate-900/60 cursor-pointer'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <Icon className={`w-4 h-4 transition-transform group-hover:scale-110 ${
                      isActive
                        ? 'text-white'
                        : isLocked
                        ? 'text-slate-600'
                        : 'text-slate-400 group-hover:text-indigo-400'
                    }`} />
                    <span>{item.name}</span>
                  </div>

                  {isLocked ? (
                    <Lock className="w-3.5 h-3.5 text-slate-600" />
                  ) : isActive ? (
                    <ChevronRight className="w-4 h-4 opacity-70" />
                  ) : null}
                </Link>
              );
            })}
          </nav>
        </div>

        {/* BOTTOM FOOTER / LOGOUT BUTTON */}
        <div className="p-4 border-t border-slate-800/60 space-y-2">
          <button
            onClick={() => {
              logout();
              navigate('/login');
            }}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 text-xs font-semibold text-rose-400 hover:text-white bg-rose-500/10 hover:bg-rose-600/20 rounded-xl transition-colors border border-rose-500/20"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span>Sign Out Account</span>
          </button>
        </div>
      </aside>

      {/* MAIN CONTENT AREA */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* HEADER BAR FOR DESKTOP */}
        <header className="hidden md:flex items-center justify-between px-8 py-4 bg-slate-950/80 backdrop-blur border-b border-slate-800/60 sticky top-0 z-30">
          <div>
            <h2 className="text-xl font-bold font-heading text-slate-100">
              {getHeaderTitle()}
            </h2>
            <p className="text-xs text-slate-400">{getHeaderSubtitle()}</p>
          </div>

          <div className="flex items-center gap-3">
            {/* USER PROFILE DROPDOWN MENU */}
            <div className="relative" ref={dropdownRef}>
              <button
                type="button"
                id="user-profile-menu-trigger"
                onClick={() => setDropdownOpen((prev) => !prev)}
                className={`flex items-center gap-3 px-3.5 py-1.5 rounded-xl text-xs transition-all duration-200 border cursor-pointer select-none ${
                  dropdownOpen
                    ? 'bg-slate-900 border-indigo-500 ring-2 ring-indigo-500/30 shadow-lg shadow-indigo-500/10'
                    : isProfileActive
                    ? 'bg-slate-900 border-indigo-500/60 ring-1 ring-indigo-500/20'
                    : 'bg-slate-900 hover:bg-slate-800/80 border-slate-800 hover:border-slate-700'
                }`}
                aria-haspopup="true"
                aria-expanded={dropdownOpen}
                aria-label="User account and profile menu"
              >
                <div className="w-7 h-7 rounded-lg bg-gradient-to-tr from-indigo-600 to-violet-500 border border-indigo-400/30 flex items-center justify-center text-white font-bold text-xs uppercase shadow-sm">
                  {userInitial}
                </div>
                <div className="text-left">
                  <strong className="text-slate-100 block">
                    {displayName}
                  </strong>
                  <span className="text-[10px] text-slate-400">
                    {profileCompleted ? (
                      <span className="text-emerald-400 flex items-center gap-1">
                        <CheckCircle2 className="w-3 h-3 inline" /> Profile Complete
                      </span>
                    ) : (
                      <span className="text-amber-400 flex items-center gap-1">
                        <Lock className="w-3 h-3 inline" /> Profile Incomplete
                      </span>
                    )}
                  </span>
                </div>
                <ChevronDown
                  className={`w-3.5 h-3.5 text-slate-400 transition-transform duration-200 ml-1 ${
                    dropdownOpen ? 'rotate-180 text-indigo-400' : ''
                  }`}
                />
              </button>

              {/* DROPDOWN MENU CONTENT */}
              <AnimatePresence>
                {dropdownOpen && (
                  <motion.div
                    id="user-profile-menu-dropdown"
                    initial={{ opacity: 0, y: 8, scale: 0.96 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 6, scale: 0.96 }}
                    transition={{ duration: 0.15, ease: 'easeOut' }}
                    className="absolute right-0 top-full mt-2 w-72 bg-slate-900/95 backdrop-blur-xl border border-slate-800 rounded-2xl shadow-2xl shadow-black/80 z-50 overflow-hidden"
                  >
                    {/* USER HEADER INFO */}
                    <div className="px-4 py-3 border-b border-slate-800/80 bg-slate-950/40">
                      <div className="text-[11px] text-slate-400">Signed in as</div>
                      <div className="text-xs font-semibold text-slate-200 truncate mt-0.5">
                        {displayEmail}
                      </div>
                    </div>

                    {/* MENU ACTIONS */}
                    <div className="p-2 space-y-1">
                      <Link
                        to="/profile"
                        onClick={() => setDropdownOpen(false)}
                        className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium transition-all ${
                          isProfileActive
                            ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/20'
                            : 'text-slate-200 hover:text-white hover:bg-slate-800/70'
                        }`}
                      >
                        <div
                          className={`p-1.5 rounded-lg ${
                            isProfileActive ? 'bg-indigo-700 text-white' : 'bg-indigo-500/10 text-indigo-400'
                          }`}
                        >
                          <UserIcon className="w-4 h-4" />
                        </div>
                        <div className="text-left flex-1">
                          <div className="font-semibold">My Profile</div>
                          <div className={`text-[10px] ${isProfileActive ? 'text-indigo-200' : 'text-slate-400'}`}>
                            View and edit academic info & skills
                          </div>
                        </div>
                      </Link>

                      <Link
                        to="/dashboard"
                        onClick={() => setDropdownOpen(false)}
                        className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium text-slate-200 hover:text-white hover:bg-slate-800/70 transition-all"
                      >
                        <div className="p-1.5 rounded-lg bg-sky-500/10 text-sky-400">
                          <LayoutDashboard className="w-4 h-4" />
                        </div>
                        <div className="text-left flex-1">
                          <div className="font-semibold">Dashboard</div>
                          <div className="text-[10px] text-slate-400">
                            Recommendations & analytics
                          </div>
                        </div>
                      </Link>

                      <Link
                        to="/applications"
                        onClick={() => setDropdownOpen(false)}
                        className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium text-slate-200 hover:text-white hover:bg-slate-800/70 transition-all"
                      >
                        <div className="p-1.5 rounded-lg bg-purple-500/10 text-purple-400">
                          <BookmarkCheck className="w-4 h-4" />
                        </div>
                        <div className="text-left flex-1">
                          <div className="font-semibold">Application Tracker</div>
                          <div className="text-[10px] text-slate-400">
                            Track application status & pipeline
                          </div>
                        </div>
                      </Link>
                    </div>

                    {/* SIGN OUT */}
                    <div className="p-2 border-t border-slate-800/80 bg-slate-950/20">
                      <button
                        onClick={() => {
                          setDropdownOpen(false);
                          logout();
                          navigate('/login');
                        }}
                        className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-semibold text-rose-400 hover:text-white hover:bg-rose-500/20 transition-all group cursor-pointer"
                      >
                        <div className="p-1.5 rounded-lg bg-rose-500/10 group-hover:bg-rose-500/20 text-rose-400">
                          <LogOut className="w-4 h-4" />
                        </div>
                        <div className="text-left flex-1">
                          <div>Sign Out</div>
                          <div className="text-[10px] text-slate-500 group-hover:text-rose-300/80 font-normal">
                            Log out of your session safely
                          </div>
                        </div>
                      </button>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </div>
        </header>

        {/* LOCKED FEATURE ALERT NOTICE */}
        {lockNotice && (
          <div className="m-4 md:mx-8 p-4 bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs rounded-xl flex items-center gap-2 animate-pulse">
            <AlertCircle className="w-4 h-4 text-amber-400 flex-shrink-0" />
            <span>{lockNotice}</span>
          </div>
        )}

        {/* DYNAMIC PAGE CONTENT WITH FRAMER MOTION ANIMATION */}
        <main className="flex-1 p-4 md:p-8 max-w-7xl w-full mx-auto">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.25, ease: 'easeOut' }}
          >
            {children}
          </motion.div>
        </main>
      </div>
    </div>
  );
};
