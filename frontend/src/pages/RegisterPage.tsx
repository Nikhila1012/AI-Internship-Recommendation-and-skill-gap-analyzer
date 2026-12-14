import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Brain,
  Lock,
  Mail,
  User as UserIcon,
  Phone,
  Eye,
  EyeOff,
  ArrowRight,
  AlertCircle,
  Sparkles,
  CheckCircle2,
  FileText,
  Clock,
  KeyRound,
  ShieldCheck
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const SECURITY_QUESTIONS = [
  "What was the name of your first school?",
  "What is the name of your favorite teacher or mentor?",
  "What city were you born in?",
  "What was your childhood nickname?",
  "What was your favorite subject in high school?",
  "What is your primary field of study?"
];

export const RegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const { register } = useAuth();

  const [form, setForm] = useState({
    name: '',
    email: '',
    phone: '',
    password: '',
    confirm_password: '',
    security_question: 'What was the name of your first school?',
    security_answer: '',
  });

  const [showPassword, setShowPassword] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [registrationComplete, setRegistrationComplete] = useState<boolean>(false);

  useEffect(() => {
    setForm({
      name: '',
      email: '',
      phone: '',
      password: '',
      confirm_password: '',
      security_question: 'What was the name of your first school?',
      security_answer: '',
    });
    setShowPassword(false);
    setLoading(false);
    setError(null);
    setRegistrationComplete(false);
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const name = form.name.trim();
    const email = form.email.trim();
    const phone = form.phone.trim();
    const password = form.password;
    const confirm_password = form.confirm_password;

    if (!name || !email || !phone) {
      setError('Please fill in all required basic account details.');
      return;
    }

    if (password !== confirm_password) {
      setError('Passwords do not match.');
      return;
    }

    if (password.length < 8) {
      setError('Password must contain at least 8 characters.');
      return;
    }

    if (!form.security_answer.trim() || form.security_answer.trim().length < 2) {
      setError('Please provide a secret answer (at least 2 characters) for account recovery.');
      return;
    }

    setLoading(true);
    try {
      await register({
        name,
        email,
        phone,
        password,
        confirm_password,
        security_question: form.security_question,
        security_answer: form.security_answer.trim(),
      });
      setRegistrationComplete(true);
      // Clear sensitive form state after successful submission
      setForm({
        name: '',
        email: '',
        phone: '',
        password: '',
        confirm_password: '',
        security_question: 'What was the name of your first school?',
        security_answer: '',
      });
    } catch (err: any) {
      setError(err.message || 'Registration failed. Please check your information.');
    } finally {
      setLoading(false);
    }
  };

  const handleCompleteNow = () => {
    navigate('/profile');
  };

  const handleCompleteLater = () => {
    navigate('/profile');
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-between selection:bg-indigo-500 selection:text-white relative overflow-hidden">
      {/* BACKGROUND AI GLOW & DECORATIVE GRAPHICS */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none z-0">
        <div className="absolute top-[-10%] left-1/2 -translate-x-1/2 w-[700px] h-[400px] bg-gradient-to-tr from-purple-600/20 via-indigo-600/15 to-pink-500/10 blur-[120px] rounded-full" />
        <div className="absolute bottom-[-10%] right-[10%] w-[400px] h-[300px] bg-blue-600/10 blur-[120px] rounded-full" />
      </div>

      {/* HEADER */}
      <header className="relative z-10 max-w-7xl w-full mx-auto px-6 py-6 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-3">
          <div className="p-2.5 bg-gradient-to-tr from-indigo-600 to-violet-500 rounded-2xl text-white shadow-xl shadow-indigo-500/25">
            <Brain className="w-6 h-6" />
          </div>
          <span className="font-bold text-xl font-heading tracking-tight bg-gradient-to-r from-white via-indigo-100 to-indigo-400 bg-clip-text text-transparent">
            SkillGap AI
          </span>
        </Link>
        <Link
          to="/login"
          className="text-xs font-semibold text-indigo-400 hover:text-indigo-300 flex items-center gap-1.5 px-4 py-2 bg-slate-900/80 hover:bg-slate-800 border border-slate-800 rounded-xl transition-all"
        >
          <span>Sign In</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </header>

      {/* REGISTRATION CARD / MODAL */}
      <main className="relative z-10 max-w-md w-full mx-auto px-6 py-8 my-auto">
        <AnimatePresence mode="wait">
          {!registrationComplete ? (
            <motion.div
              key="register-form"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.5 }}
              className="glass-card p-8 rounded-3xl border border-slate-800 shadow-2xl relative"
            >
              <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-purple-500/10 border border-purple-500/20 text-purple-300 text-xs font-semibold mb-4">
                <Sparkles className="w-3.5 h-3.5 text-purple-400" />
                <span>Quick 1-Minute Registration</span>
              </div>

              <h1 className="text-2xl font-extrabold font-heading text-white tracking-tight">
                Create Your Account
              </h1>
              <p className="text-xs text-slate-400 mt-1 mb-6">
                Start your personalized internship journey.
              </p>

              {error && (
                <div className="mb-4 p-3.5 bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs rounded-xl flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 text-rose-400 flex-shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              <form onSubmit={handleSubmit} autoComplete="off" className="space-y-3.5 text-xs">
                {/* FULL NAME */}
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">
                    Full Name
                  </label>
                  <div className="relative">
                    <UserIcon className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type="text"
                      name="name"
                      autoComplete="name"
                      value={form.name}
                      onChange={(e) => setForm({ ...form, name: e.target.value })}
                      placeholder="Enter your full name"
                      required
                      className="w-full pl-10 pr-4 py-2.5 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500 transition-colors"
                    />
                  </div>
                </div>

                {/* EMAIL */}
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">
                    Email Address
                  </label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type="email"
                      name="email"
                      autoComplete="email"
                      value={form.email}
                      onChange={(e) => setForm({ ...form, email: e.target.value })}
                      placeholder="Enter your email address"
                      required
                      className="w-full pl-10 pr-4 py-2.5 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500 transition-colors"
                    />
                  </div>
                </div>

                {/* PHONE */}
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">
                    Phone Number
                  </label>
                  <div className="relative">
                    <Phone className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type="tel"
                      name="phone"
                      autoComplete="tel"
                      value={form.phone}
                      onChange={(e) => setForm({ ...form, phone: e.target.value })}
                      placeholder="Enter your phone number"
                      required
                      className="w-full pl-10 pr-4 py-2.5 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500 transition-colors"
                    />
                  </div>
                </div>

                {/* PASSWORD */}
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">
                    Password (min 8 chars)
                  </label>
                  <div className="relative">
                    <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      name="password"
                      autoComplete="new-password"
                      value={form.password}
                      onChange={(e) => setForm({ ...form, password: e.target.value })}
                      placeholder="••••••••"
                      required
                      className="w-full pl-10 pr-10 py-2.5 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500 transition-colors"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300"
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>

                {/* CONFIRM PASSWORD */}
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">
                    Confirm Password
                  </label>
                  <div className="relative">
                    <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      name="confirm_password"
                      autoComplete="new-password"
                      value={form.confirm_password}
                      onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
                      placeholder="••••••••"
                      required
                      className="w-full pl-10 pr-10 py-2.5 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-purple-500 transition-colors"
                    />
                  </div>
                </div>

                {/* ACCOUNT RECOVERY SECURITY QUESTION */}
                <div className="pt-2 border-t border-slate-800/80 space-y-3">
                  <div className="flex items-center gap-1.5 text-indigo-400 font-semibold text-xs">
                    <KeyRound className="w-3.5 h-3.5" />
                    <span>Password Recovery Setup</span>
                  </div>

                  {/* SELECT QUESTION */}
                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">
                      Security Question
                    </label>
                    <select
                      value={form.security_question}
                      onChange={(e) => setForm({ ...form, security_question: e.target.value })}
                      className="w-full px-3 py-2 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 text-xs focus:outline-none focus:border-purple-500 transition-colors"
                    >
                      {SECURITY_QUESTIONS.map((q) => (
                        <option key={q} value={q} className="bg-slate-900 text-slate-100">
                          {q}
                        </option>
                      ))}
                    </select>
                  </div>

                  {/* SECRET ANSWER */}
                  <div>
                    <label className="block font-semibold text-slate-300 mb-1">
                      Your Secret Answer
                    </label>
                    <div className="relative">
                      <ShieldCheck className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                      <input
                        type="text"
                        name="security_answer"
                        value={form.security_answer}
                        onChange={(e) => setForm({ ...form, security_answer: e.target.value })}
                        placeholder="e.g. St. Xavier's, Hyderabad, etc."
                        required
                        className="w-full pl-10 pr-4 py-2 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 placeholder-slate-500 text-xs focus:outline-none focus:border-purple-500 transition-colors"
                      />
                    </div>
                    <p className="text-[10px] text-slate-500 mt-1 pl-1">
                      Used to instantly recover your account if you forget your password. Answers are case-insensitive.
                    </p>
                  </div>
                </div>

                {/* SUBMIT BUTTON */}
                <button
                  type="submit"
                  disabled={loading}
                  className="w-full mt-3 py-3.5 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 disabled:opacity-50 text-white font-semibold text-sm rounded-xl shadow-lg shadow-purple-600/25 transition-all flex items-center justify-center gap-2 group"
                >
                  <span>{loading ? 'Creating Account...' : 'Create Account'}</span>
                  <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                </button>
              </form>

              {/* FOOTER LINK */}
              <div className="mt-6 pt-4 border-t border-slate-800/80 text-center text-xs text-slate-400">
                Already have an account?{' '}
                <Link to="/login" className="font-semibold text-purple-400 hover:text-purple-300 transition-colors">
                  Login
                </Link>
              </div>
            </motion.div>
          ) : (
            /* POST-REGISTRATION CHOICES MODAL */
            <motion.div
              key="post-register-modal"
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.4 }}
              className="glass-card p-8 rounded-3xl border border-purple-500/30 shadow-2xl text-center space-y-6"
            >
              <div className="p-4 bg-emerald-500/10 border border-emerald-500/20 rounded-2xl w-fit mx-auto text-emerald-400">
                <CheckCircle2 className="w-10 h-10" />
              </div>

              <div>
                <h2 className="text-xl font-extrabold font-heading text-white">
                  Account Created Successfully!
                </h2>
                <p className="text-xs text-slate-300 mt-2 leading-relaxed">
                  Your basic student account is ready and linked to your profile in MongoDB. Complete your student profile now or later to unlock full career analytics.
                </p>
              </div>

              <div className="flex flex-col gap-3 pt-2">
                <button
                  onClick={handleCompleteNow}
                  className="w-full py-3.5 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-indigo-600/25 flex items-center justify-center gap-2"
                >
                  <FileText className="w-4 h-4" />
                  <span>Complete Profile Now</span>
                </button>

                <button
                  onClick={handleCompleteLater}
                  className="w-full py-3 bg-slate-900 hover:bg-slate-800 text-slate-300 font-semibold text-xs rounded-xl border border-slate-800 flex items-center justify-center gap-2"
                >
                  <Clock className="w-4 h-4 text-slate-400" />
                  <span>Complete Profile Later</span>
                </button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      {/* FOOTER */}
      <footer className="relative z-10 max-w-7xl w-full mx-auto px-6 py-4 text-center text-xs text-slate-500">
        AI Internship Recommendation & Skill Gap Analyzer &copy; {new Date().getFullYear()}
      </footer>
    </div>
  );
};
