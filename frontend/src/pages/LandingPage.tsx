import React from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Sparkles,
  Target,
  FolderGit2,
  FileText,
  ArrowRight,
  Brain,
  CheckCircle2
} from 'lucide-react';

import { useProfile } from '../context/ProfileContext';
import { useAuth } from '../context/AuthContext';

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const { activeProfile } = useProfile();
  const { isAuthenticated, logout } = useAuth();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-between selection:bg-indigo-500 selection:text-white">
      {/* BACKGROUND AI GLOW & DECORATIVE GRAPHICS */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none z-0">
        <div className="absolute top-[-10%] left-1/2 -translate-x-1/2 w-[800px] h-[450px] bg-gradient-to-tr from-indigo-600/20 via-purple-600/15 to-pink-500/10 blur-[130px] rounded-full" />
        <div className="absolute bottom-[10%] right-[10%] w-[400px] h-[300px] bg-blue-600/10 blur-[120px] rounded-full" />
      </div>

      {/* TOP HEADER */}
      <header className="relative z-10 max-w-7xl w-full mx-auto px-6 py-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 bg-gradient-to-tr from-indigo-600 to-violet-500 rounded-2xl text-white shadow-xl shadow-indigo-500/25">
            <Brain className="w-6 h-6" />
          </div>
          <span className="font-bold text-xl font-heading tracking-tight bg-gradient-to-r from-white via-indigo-100 to-indigo-400 bg-clip-text text-transparent">
            SkillGap AI
          </span>
        </div>
        
        {/* CLEAR LOGIN / REGISTER OR AUTHENTICATED CONTROLS */}
        <div className="flex items-center gap-3">
          {isAuthenticated ? (
            <>
              <button
                onClick={() => navigate('/dashboard')}
                className="px-5 py-2.5 text-sm font-semibold text-slate-200 hover:text-white bg-slate-900/80 hover:bg-slate-800 border border-slate-800 rounded-xl transition-all shadow-sm"
              >
                Open Dashboard
              </button>
              <button
                onClick={logout}
                className="px-5 py-2.5 text-sm font-semibold text-rose-400 hover:text-white bg-rose-500/10 hover:bg-rose-600/20 border border-rose-500/20 rounded-xl transition-all"
              >
                Sign Out
              </button>
            </>
          ) : (
            <>
              <button
                onClick={() => navigate('/login')}
                className="px-5 py-2.5 text-sm font-semibold text-slate-200 hover:text-white bg-slate-900/90 hover:bg-slate-800 border border-slate-700/80 rounded-xl transition-all shadow-sm flex items-center gap-1.5"
              >
                Login
              </button>
              <button
                onClick={() => navigate('/register')}
                className="px-5 py-2.5 text-sm font-semibold bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center gap-1.5"
              >
                <span>Register</span>
              </button>
            </>
          )}
        </div>
      </header>

      {/* HERO SECTION */}
      <main className="relative z-10 max-w-6xl w-full mx-auto px-6 py-12 text-center my-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="space-y-6"
        >
          {/* FEATURE BADGE */}
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 text-xs font-semibold tracking-wide">
            <Sparkles className="w-3.5 h-3.5 text-indigo-400 animate-pulse" />
            <span>AI-Driven Skill Gap Analysis & Project Simulator</span>
          </div>

          {/* MAIN TITLE */}
          <h1 className="text-4xl md:text-6xl font-extrabold font-heading tracking-tight text-white leading-tight max-w-4xl mx-auto">
            AI Internship Recommendation &{' '}
            <span className="bg-gradient-to-r from-indigo-400 via-purple-300 to-pink-400 bg-clip-text text-transparent">
              Skill Gap Analyzer
            </span>
          </h1>

          {/* SUBTITLE */}
          <p className="text-lg md:text-xl text-slate-400 max-w-2xl mx-auto font-normal leading-relaxed">
            Discover internships tailored to your profile, uncover your exact missing skills, and build the right competencies through targeted practical projects.
          </p>

          {/* CTA BUTTONS WITH CLEAR LOGIN / REGISTER OPTIONS */}
          <div className="pt-4 flex flex-col sm:flex-row items-center justify-center gap-4">
            {isAuthenticated ? (
              <>
                <button
                  onClick={() => navigate('/dashboard')}
                  className="w-full sm:w-auto px-8 py-4 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white font-semibold text-base rounded-2xl shadow-xl shadow-indigo-600/30 transition-all flex items-center justify-center gap-3 group"
                >
                  <span>Explore Dashboard & Recommendations</span>
                  <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </button>
                <button
                  onClick={() => navigate('/resume-analyzer')}
                  className="w-full sm:w-auto px-8 py-4 bg-slate-900/90 hover:bg-slate-800/90 text-slate-200 hover:text-white font-semibold text-base rounded-2xl border border-slate-800 transition-all flex items-center justify-center gap-2"
                >
                  <FileText className="w-5 h-5 text-indigo-400" />
                  <span>Upload PDF Resume</span>
                </button>
              </>
            ) : (
              <>
                <button
                  onClick={() => navigate('/register')}
                  className="w-full sm:w-auto px-8 py-4 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white font-semibold text-base rounded-2xl shadow-xl shadow-indigo-600/30 transition-all flex items-center justify-center gap-3 group"
                >
                  <span>Get Started / Create Student Account</span>
                  <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </button>
                <button
                  onClick={() => navigate('/login')}
                  className="w-full sm:w-auto px-8 py-4 bg-slate-900/90 hover:bg-slate-800/90 text-slate-200 hover:text-white font-semibold text-base rounded-2xl border border-slate-700 transition-all flex items-center justify-center gap-2"
                >
                  <span>Login to Account</span>
                </button>
              </>
            )}
          </div>

          {/* DEMO STUDENT BANNER */}
          {activeProfile && (
            <div className="pt-6">
              <div className="inline-flex items-center gap-3 px-4 py-2 bg-slate-900/80 border border-slate-800 rounded-xl text-xs text-slate-300">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                <span>Logged in as: <strong className="text-white">{activeProfile.name}</strong> ({activeProfile.education[0]?.degree || 'B.Tech'})</span>
              </div>
            </div>
          )}
        </motion.div>

        {/* CORE FEATURES GRID */}
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
          className="mt-16 grid grid-cols-1 md:grid-cols-3 gap-6 text-left"
        >
          {/* CARD 1 */}
          <div className="glass-card glass-card-hover p-6 rounded-2xl border border-slate-800/80">
            <div className="p-3 bg-indigo-500/10 border border-indigo-500/20 rounded-xl w-fit text-indigo-400 mb-4">
              <Target className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-bold text-slate-100 mb-2">Readiness Scoring</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Algorithmic skill matching evaluates your skills against internship requisites to compute real-time readiness scores.
            </p>
          </div>

          {/* CARD 2 */}
          <div className="glass-card glass-card-hover p-6 rounded-2xl border border-slate-800/80">
            <div className="p-3 bg-purple-500/10 border border-purple-500/20 rounded-xl w-fit text-purple-400 mb-4">
              <FolderGit2 className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-bold text-slate-100 mb-2">Multi-Factor Project Ranking</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Rank projects based on 50% skill gap coverage, 25% domain match, 15% skill compatibility, and 10% difficulty level.
            </p>
          </div>

          {/* CARD 3 */}
          <div className="glass-card glass-card-hover p-6 rounded-2xl border border-slate-800/80">
            <div className="p-3 bg-pink-500/10 border border-pink-500/20 rounded-xl w-fit text-pink-400 mb-4">
              <Sparkles className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-bold text-slate-100 mb-2">What-If Learning Simulator</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Interactive simulator demonstrating potential readiness boosts before you invest time in learning new skills or building projects.
            </p>
          </div>
        </motion.div>
      </main>

      {/* FOOTER */}
      <footer className="relative z-10 max-w-7xl w-full mx-auto px-6 py-6 border-t border-slate-900 flex flex-col md:flex-row items-center justify-between text-xs text-slate-500 gap-4">
        <div>
          AI Internship Recommendation & Skill Gap Analyzer &copy; {new Date().getFullYear()} — Final Year Academic Project
        </div>
        <div className="flex items-center gap-6">
          <button onClick={() => navigate('/internships')} className="hover:text-slate-300">Internship Catalog</button>
          <button onClick={() => navigate('/what-if')} className="hover:text-slate-300">What-If Simulator</button>
          <button onClick={() => navigate('/resume-analyzer')} className="hover:text-slate-300">Gemini Resume Parsing</button>
        </div>
      </footer>
    </div>
  );
};
