import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Brain,
  Mail,
  Lock,
  ArrowRight,
  ArrowLeft,
  AlertCircle,
  KeyRound,
  CheckCircle2,
  HelpCircle,
  ShieldCheck,
  Eye,
  EyeOff,
  Check,
  X
} from 'lucide-react';
import { lookupSecurityQuestion, verifySecurityAnswer, resetPassword } from '../api/auth';

type Step = 'IDENTIFY' | 'QUESTION' | 'NEW_PASSWORD' | 'SUCCESS';

export const ForgotPasswordPage: React.FC = () => {
  const navigate = useNavigate();

  // Wizard Step
  const [step, setStep] = useState<Step>('IDENTIFY');

  // Step 1: Identifier
  const [identifier, setIdentifier] = useState<string>('');
  const [loadingLookup, setLoadingLookup] = useState<boolean>(false);

  // Step 2: Security Question & Answer
  const [questionData, setQuestionData] = useState<{
    identifier: string;
    userName: string;
    question: string;
  } | null>(null);
  const [answer, setAnswer] = useState<string>('');
  const [loadingVerify, setLoadingVerify] = useState<boolean>(false);
  const [resetToken, setResetToken] = useState<string>('');

  // Step 3: New Password
  const [password, setPassword] = useState<string>('');
  const [confirmPassword, setConfirmPassword] = useState<string>('');
  const [showPassword, setShowPassword] = useState<boolean>(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState<boolean>(false);
  const [loadingReset, setLoadingReset] = useState<boolean>(false);

  // General Error & Countdown
  const [error, setError] = useState<string | null>(null);
  const [countdown, setCountdown] = useState<number>(3);

  useEffect(() => {
    document.title = 'Password Recovery | SkillGap AI';
  }, []);

  // Redirect countdown after successful password reset
  useEffect(() => {
    if (step !== 'SUCCESS') return;
    if (countdown <= 0) {
      navigate('/login', {
        state: {
          message: 'Your password has been reset successfully. Please sign in with your new password.',
          successMessage: 'Password updated successfully.'
        }
      });
      return;
    }

    const timer = setTimeout(() => {
      setCountdown((prev) => prev - 1);
    }, 1000);

    return () => clearTimeout(timer);
  }, [step, countdown, navigate]);

  // Step 1: Handle Lookup
  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const trimmed = identifier.trim();
    if (!trimmed) {
      setError('Please enter your registered email address or username.');
      return;
    }

    setLoadingLookup(true);
    try {
      const res = await lookupSecurityQuestion(trimmed);
      setQuestionData({
        identifier: res.identifier,
        userName: res.user_name,
        question: res.question
      });
      setStep('QUESTION');
    } catch (err: any) {
      setError(err.message || 'No registered account found matching this email or username.');
    } finally {
      setLoadingLookup(false);
    }
  };

  // Step 2: Handle Answer Verification
  const handleVerifyAnswer = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!answer.trim()) {
      setError('Please enter your answer to the security question.');
      return;
    }

    if (!questionData) return;

    setLoadingVerify(true);
    try {
      const res = await verifySecurityAnswer(questionData.identifier, answer.trim());
      setResetToken(res.reset_token);
      setStep('NEW_PASSWORD');
    } catch (err: any) {
      setError(err.message || 'Incorrect answer to your security question. Please try again.');
    } finally {
      setLoadingVerify(false);
    }
  };

  // Step 3: Password Strength Validation
  const hasMinLength = password.length >= 8;
  const hasNumberOrSymbol = /[\d!@#$%^&*(),.?":{}|<>]/.test(password);
  const hasLetter = /[a-zA-Z]/.test(password);
  const passwordsMatch = password.length > 0 && password === confirmPassword;
  const isPasswordValid = hasMinLength && hasNumberOrSymbol && hasLetter && passwordsMatch;

  // Step 3: Handle Reset Submission
  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!hasMinLength) {
      setError('Password must contain at least 8 characters.');
      return;
    }

    if (password !== confirmPassword) {
      setError('Passwords do not match. Please verify both fields.');
      return;
    }

    setLoadingReset(true);
    try {
      await resetPassword({
        token: resetToken,
        password,
        confirm_password: confirmPassword
      });
      setStep('SUCCESS');
    } catch (err: any) {
      setError(err.message || 'Failed to reset password. The session may have expired.');
    } finally {
      setLoadingReset(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col justify-between selection:bg-indigo-500 selection:text-white relative overflow-hidden">
      {/* BACKGROUND AI GLOW & DECORATIVE GRAPHICS */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none z-0">
        <div className="absolute top-[-10%] left-1/2 -translate-x-1/2 w-[700px] h-[400px] bg-gradient-to-tr from-indigo-600/20 via-purple-600/15 to-pink-500/10 blur-[120px] rounded-full" />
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
          className="text-xs font-semibold text-slate-300 hover:text-white flex items-center gap-1.5 px-4 py-2 bg-slate-900/80 hover:bg-slate-800 border border-slate-800 rounded-xl transition-all"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Back to Sign In</span>
        </Link>
      </header>

      {/* RECOVERY CARD */}
      <main className="relative z-10 max-w-md w-full mx-auto px-6 py-8 my-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="glass-card p-8 rounded-3xl border border-slate-800 shadow-2xl relative"
        >
          {/* STEPPER PILL */}
          <div className="flex items-center justify-between mb-4">
            <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 text-xs font-semibold">
              <KeyRound className="w-3.5 h-3.5 text-indigo-400" />
              <span>Instant Account Recovery</span>
            </div>
            {step !== 'SUCCESS' && (
              <span className="text-[11px] font-medium text-slate-500">
                Step {step === 'IDENTIFY' ? '1' : step === 'QUESTION' ? '2' : '3'} of 3
              </span>
            )}
          </div>

          {/* ERROR NOTIFICATION */}
          {error && (
            <div className="mb-5 p-3.5 bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs rounded-xl flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-rose-400 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <AnimatePresence mode="wait">
            {/* STEP 1: IDENTIFY ACCOUNT */}
            {step === 'IDENTIFY' && (
              <motion.div
                key="step-identify"
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 10 }}
                transition={{ duration: 0.2 }}
                className="space-y-4"
              >
                <div>
                  <h1 className="text-2xl font-extrabold font-heading text-white tracking-tight">
                    Reset Your Password
                  </h1>
                  <p className="text-xs text-slate-400 mt-1 leading-relaxed">
                    Enter your registered email address or username to verify your security question.
                  </p>
                </div>

                <form onSubmit={handleLookup} className="space-y-4 text-xs">
                  <div>
                    <label htmlFor="recovery-ident" className="block font-semibold text-slate-300 mb-1.5">
                      Email Address or Username
                    </label>
                    <div className="relative">
                      <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                      <input
                        id="recovery-ident"
                        type="text"
                        value={identifier}
                        onChange={(e) => setIdentifier(e.target.value)}
                        placeholder="e.g. student@example.com or Your Name"
                        required
                        autoFocus
                        autoComplete="username"
                        className="w-full pl-10 pr-4 py-3 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-colors"
                      />
                    </div>
                  </div>

                  <button
                    type="submit"
                    id="submit-identify"
                    disabled={loadingLookup}
                    className="w-full mt-2 py-3.5 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 disabled:opacity-50 text-white font-semibold text-sm rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center justify-center gap-2 group"
                  >
                    <span>{loadingLookup ? 'Locating Account...' : 'Continue'}</span>
                    <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                  </button>
                </form>
              </motion.div>
            )}

            {/* STEP 2: ANSWER SECURITY QUESTION */}
            {step === 'QUESTION' && questionData && (
              <motion.div
                key="step-question"
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 10 }}
                transition={{ duration: 0.2 }}
                className="space-y-4"
              >
                <div>
                  <h1 className="text-2xl font-extrabold font-heading text-white tracking-tight">
                    Security Verification
                  </h1>
                  <p className="text-xs text-slate-400 mt-1">
                    Recovering account for <span className="font-semibold text-white">{questionData.userName}</span>
                  </p>
                </div>

                {/* QUESTION CARD */}
                <div className="p-4 bg-indigo-500/10 border border-indigo-500/20 rounded-2xl space-y-2">
                  <div className="flex items-center gap-2 text-indigo-400 font-semibold text-xs">
                    <HelpCircle className="w-4 h-4 flex-shrink-0" />
                    <span>Your Security Question:</span>
                  </div>
                  <p className="text-sm font-bold text-slate-100 pl-6 leading-snug">
                    {questionData.question}
                  </p>
                </div>

                <form onSubmit={handleVerifyAnswer} className="space-y-4 text-xs">
                  <div>
                    <label htmlFor="security-answer" className="block font-semibold text-slate-300 mb-1.5">
                      Your Secret Answer
                    </label>
                    <div className="relative">
                      <ShieldCheck className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                      <input
                        id="security-answer"
                        type="text"
                        value={answer}
                        onChange={(e) => setAnswer(e.target.value)}
                        placeholder="Type your answer here..."
                        required
                        autoFocus
                        autoComplete="off"
                        className="w-full pl-10 pr-4 py-3 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-colors"
                      />
                    </div>
                    <p className="text-[11px] text-slate-400 mt-1.5 pl-1">
                      Answers are case-insensitive.
                    </p>
                  </div>

                  <button
                    type="submit"
                    id="submit-verify-answer"
                    disabled={loadingVerify}
                    className="w-full mt-2 py-3.5 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 disabled:opacity-50 text-white font-semibold text-sm rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center justify-center gap-2 group"
                  >
                    <span>{loadingVerify ? 'Verifying Answer...' : 'Verify Answer'}</span>
                    <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                  </button>

                  <button
                    type="button"
                    onClick={() => {
                      setStep('IDENTIFY');
                      setError(null);
                      setAnswer('');
                    }}
                    className="w-full text-center text-xs text-slate-400 hover:text-slate-300 py-1 transition-colors"
                  >
                    Use a different email or username
                  </button>
                </form>
              </motion.div>
            )}

            {/* STEP 3: CREATE NEW PASSWORD */}
            {step === 'NEW_PASSWORD' && (
              <motion.div
                key="step-new-password"
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 10 }}
                transition={{ duration: 0.2 }}
                className="space-y-4"
              >
                <div>
                  <h1 className="text-2xl font-extrabold font-heading text-white tracking-tight">
                    Create New Password
                  </h1>
                  <p className="text-xs text-slate-400 mt-1">
                    Identity verified! Enter your new password below.
                  </p>
                </div>

                <form onSubmit={handleResetPassword} className="space-y-4 text-xs">
                  {/* NEW PASSWORD */}
                  <div>
                    <label htmlFor="new-password" className="block font-semibold text-slate-300 mb-1.5">
                      New Password
                    </label>
                    <div className="relative">
                      <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                      <input
                        id="new-password"
                        type={showPassword ? 'text' : 'password'}
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder="••••••••"
                        required
                        autoFocus
                        autoComplete="new-password"
                        className="w-full pl-10 pr-10 py-3 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-colors"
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
                    <label htmlFor="confirm-new-password" className="block font-semibold text-slate-300 mb-1.5">
                      Confirm New Password
                    </label>
                    <div className="relative">
                      <Lock className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                      <input
                        id="confirm-new-password"
                        type={showConfirmPassword ? 'text' : 'password'}
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        placeholder="••••••••"
                        required
                        autoComplete="new-password"
                        className="w-full pl-10 pr-10 py-3 bg-slate-950 border border-slate-700/80 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-colors"
                      />
                      <button
                        type="button"
                        onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                        className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300"
                      >
                        {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                      </button>
                    </div>
                  </div>

                  {/* SECURITY CHECKLIST */}
                  <div className="p-3 bg-slate-900/60 border border-slate-800 rounded-xl space-y-1.5 text-[11px]">
                    <p className="font-semibold text-slate-400 mb-1">Security Checklist:</p>
                    <div className={`flex items-center gap-1.5 ${hasMinLength ? 'text-emerald-400' : 'text-slate-500'}`}>
                      {hasMinLength ? <Check className="w-3.5 h-3.5" /> : <X className="w-3.5 h-3.5" />}
                      <span>At least 8 characters long</span>
                    </div>
                    <div className={`flex items-center gap-1.5 ${hasLetter && hasNumberOrSymbol ? 'text-emerald-400' : 'text-slate-500'}`}>
                      {hasLetter && hasNumberOrSymbol ? <Check className="w-3.5 h-3.5" /> : <X className="w-3.5 h-3.5" />}
                      <span>Contains letters and numbers/symbols</span>
                    </div>
                    <div className={`flex items-center gap-1.5 ${passwordsMatch ? 'text-emerald-400' : 'text-slate-500'}`}>
                      {passwordsMatch ? <Check className="w-3.5 h-3.5" /> : <X className="w-3.5 h-3.5" />}
                      <span>Passwords match</span>
                    </div>
                  </div>

                  <button
                    type="submit"
                    id="submit-new-password"
                    disabled={loadingReset || !isPasswordValid}
                    className="w-full mt-2 py-3.5 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 disabled:opacity-50 text-white font-semibold text-sm rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center justify-center gap-2 group"
                  >
                    <span>{loadingReset ? 'Updating Password...' : 'Reset Password'}</span>
                    <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                  </button>
                </form>
              </motion.div>
            )}

            {/* STEP 4: SUCCESS STATE */}
            {step === 'SUCCESS' && (
              <motion.div
                key="step-success"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.3 }}
                className="space-y-6 text-center py-4"
              >
                <div className="w-14 h-14 mx-auto rounded-2xl bg-emerald-500/10 border border-emerald-500/25 flex items-center justify-center text-emerald-400 shadow-xl shadow-emerald-500/10">
                  <CheckCircle2 className="w-8 h-8" />
                </div>
                <div className="space-y-2">
                  <h2 className="text-xl font-bold font-heading text-white">Password Reset Complete!</h2>
                  <p className="text-xs text-slate-300 leading-relaxed max-w-xs mx-auto">
                    Your password has been securely updated. You can now log in with your new credentials.
                  </p>
                </div>
                <div className="p-3 bg-slate-900/60 border border-slate-800 rounded-xl text-xs text-indigo-300">
                  Redirecting to Sign In in <span className="font-bold text-white">{countdown}</span> seconds...
                </div>
                <button
                  type="button"
                  id="sign-in-now-button"
                  onClick={() =>
                    navigate('/login', {
                      state: {
                        message: 'Your password has been reset successfully. Please sign in with your new password.'
                      }
                    })
                  }
                  className="w-full py-3 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-indigo-600/25 transition-all flex items-center justify-center gap-2"
                >
                  <span>Sign In Now</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </motion.div>
            )}
          </AnimatePresence>

          {/* BACK TO LOGIN */}
          {step !== 'SUCCESS' && (
            <div className="mt-6 pt-4 border-t border-slate-800/80 text-center text-xs text-slate-400">
              Remembered your password?{' '}
              <Link to="/login" className="font-semibold text-indigo-400 hover:text-indigo-300 transition-colors">
                Sign In
              </Link>
            </div>
          )}
        </motion.div>
      </main>

      {/* FOOTER */}
      <footer className="relative z-10 max-w-7xl w-full mx-auto px-6 py-4 text-center text-xs text-slate-500">
        AI Internship Recommendation & Skill Gap Analyzer &copy; {new Date().getFullYear()}
      </footer>
    </div>
  );
};
