import React, { useEffect, useState } from 'react';
import { ArrowLeft, ShieldCheck, Eye, EyeOff } from 'lucide-react';
import { CognitChatLogo } from './BrandLogo.jsx';

export function AuthShell({ title, subtitle, onBack, children }) {
  return (
    <div className="auth-page" style={{ background: 'radial-gradient(circle at top, #172554 0%, #070b16 60%)' }}>
      <div className="auth-card" style={{ borderColor: 'rgba(96, 165, 250, 0.25)', boxShadow: '0 24px 60px rgba(0, 0, 0, 0.55)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
          <div className="auth-brand" style={{ marginBottom: 0 }}>
            <CognitChatLogo size={36} />
            <div>
              <strong>CognitChat</strong>
              <span>Ask Anything. Understand Everything.</span>
            </div>
          </div>
          {onBack && (
            <button
              type="button"
              className="text-link"
              style={{ marginTop: 0, display: 'inline-flex', alignItems: 'center', gap: 5 }}
              onClick={onBack}
            >
              <ArrowLeft size={14} /> Home
            </button>
          )}
        </div>
        <h1>{title}</h1>
        <p>{subtitle}</p>
        {children}
      </div>
    </div>
  );
}

export function LoginPage({ api, tokenKey, initialNotice = '', onLogin, onNavigate }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function submit(e) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      const r = await api.post('/auth/login', { email, password });
      localStorage.setItem(tokenKey, r.data.token);
      onLogin(r.data.user);
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Invalid email or password');
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell
      title="Welcome back"
      subtitle="Continue studying with your personal document assistant."
      onBack={() => onNavigate('landing')}
    >
      <form onSubmit={submit}>
        <input
          type="email"
          placeholder="Email address"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <div style={{ position: 'relative' }}>
          <input
            type={showPassword ? 'text' : 'password'}
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={8}
            style={{ paddingRight: 42 }}
          />
          <button
            type="button"
            onClick={() => setShowPassword((s) => !s)}
            aria-label={showPassword ? 'Hide password' : 'Show password'}
            title={showPassword ? 'Hide password' : 'Show password'}
            style={{
              position: 'absolute',
              right: 10,
              top: '50%',
              transform: 'translateY(-50%)',
              background: 'transparent',
              border: 'none',
              color: '#94a3b8',
              padding: 4,
              cursor: 'pointer',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
          </button>
        </div>
        {error && <div className="auth-error">{error}</div>}
        {initialNotice && !error && <div className="auth-notice">{initialNotice}</div>}
        <button disabled={busy}>{busy ? 'Signing in…' : 'Sign In'}</button>
      </form>
      <div className="auth-links">
        <button type="button" className="text-link" onClick={() => onNavigate('forgot')}>
          Forgot password?
        </button>
        <button type="button" className="text-link" onClick={() => onNavigate('register')}>
          Don&apos;t have an account? Create one
        </button>
      </div>
    </AuthShell>
  );
}

export function RegisterPage({ api, onNavigate, onRegistered }) {
  const [step, setStep] = useState('form'); // 'form' | 'otp'
  const [form, setForm] = useState({
    name: '',
    email: '',
    phone: '',
    username: '',
    password: '',
    confirmPassword: '',
  });
  const [challenge, setChallenge] = useState('');
  const [otp, setOtp] = useState('');
  const [cooldown, setCooldown] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => clearTimeout(t);
  }, [cooldown]);

  const update = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  function validateForm() {
    const email = form.email.trim();
    const phone = form.phone.trim();
    if (form.name.trim().length < 2) return 'Full Name must be at least 2 characters.';
    if (!email || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return 'Enter a valid email address.';
    if (phone && !/^\+?[0-9\s\-()]{7,20}$/.test(phone)) return 'Enter a valid phone number (7-20 digits).';
    if (!/^[a-zA-Z0-9_]{3,32}$/.test(form.username.trim())) {
      return 'Username must be 3-32 characters (letters, numbers, underscores).';
    }
    if (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) {
      return 'Password must be at least 8 characters and include a letter and a number.';
    }
    if (form.password !== form.confirmPassword) return 'Passwords do not match.';
    return '';
  }

  async function submitForm(e) {
    e.preventDefault();
    setError('');
    setNotice('');
    const validationError = validateForm();
    if (validationError) {
      setError(validationError);
      return;
    }
    setBusy(true);
    try {
      const email = form.email.trim().toLowerCase();
      const phone = form.phone.trim();
      const r = await api.post('/auth/register', {
        name: form.name.trim(),
        email,
        phone: phone || null,
        username: form.username.trim().toLowerCase(),
        password: form.password,
      });
      setChallenge(r.data.challenge_id);
      setNotice(r.data.message || 'Verification code sent to your email.');
      setCooldown(60);
      setStep('otp');
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Unable to register. Please check your details.');
    } finally {
      setBusy(false);
    }
  }

  async function verifyOtp(e) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      await api.post('/auth/register/verify', { challenge_id: challenge, otp: otp.trim() });
      onRegistered('Account verified and created! Please log in.');
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Invalid or expired verification code.');
    } finally {
      setBusy(false);
    }
  }

  async function resend() {
    if (!challenge || cooldown > 0) return;
    setError('');
    setBusy(true);
    try {
      const r = await api.post('/auth/otp/resend', { challenge_id: challenge });
      setChallenge(r.data.challenge_id);
      setNotice(r.data.message || 'A new verification code was sent.');
      setCooldown(60);
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Unable to resend code.');
    } finally {
      setBusy(false);
    }
  }

  if (step === 'otp') {
    return (
      <AuthShell
        title="Verify your email"
        subtitle={`Enter the 6-digit code sent to ${form.email.trim().toLowerCase()}.`}
        onBack={() => onNavigate('landing')}
      >
        <form onSubmit={verifyOtp}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.84rem', color: '#93c5fd', marginBottom: 4 }}>
            <ShieldCheck size={16} /> Code expires in 10 minutes
          </div>
          <input
            placeholder="6-digit OTP"
            value={otp}
            onChange={(e) => setOtp(e.target.value)}
            required
            maxLength={6}
            inputMode="numeric"
          />
          {error && <div className="auth-error">{error}</div>}
          {notice && <div className="auth-notice">{notice}</div>}
          <button disabled={busy}>{busy ? 'Verifying…' : 'Verify & Create Account'}</button>
        </form>
        <div className="auth-links">
          <button type="button" className="text-link" disabled={cooldown > 0 || busy} onClick={resend}>
            {cooldown > 0 ? `Resend code in ${cooldown}s` : 'Resend verification code'}
          </button>
          <button type="button" className="text-link" onClick={() => setStep('form')}>
            Edit registration details
          </button>
        </div>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      title="Create your account"
      subtitle="Join CognitChat to chat with your PDFs and get page-level citations."
      onBack={() => onNavigate('landing')}
    >
      <form onSubmit={submitForm}>
        <div style={{ fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.08em', color: '#60a5fa', marginTop: 4 }}>
          Personal Details
        </div>
        <input placeholder="Full Name" value={form.name} onChange={update('name')} required />
        <input type="email" placeholder="Email Address" value={form.email} onChange={update('email')} required />
        <input type="tel" placeholder="Phone Number (optional)" value={form.phone} onChange={update('phone')} />
        <input placeholder="Username" value={form.username} onChange={update('username')} required />

        <div style={{ fontSize: '0.75rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.08em', color: '#60a5fa', marginTop: 6 }}>
          Account Security
        </div>
        <input type="password" placeholder="Password (8+ chars, letter & number)" value={form.password} onChange={update('password')} required minLength={8} />
        <input type="password" placeholder="Confirm Password" value={form.confirmPassword} onChange={update('confirmPassword')} required minLength={8} />

        {error && <div className="auth-error">{error}</div>}
        <button disabled={busy}>{busy ? 'Sending verification code…' : 'Create Account'}</button>
      </form>
      <div className="auth-links">
        <button type="button" className="text-link" onClick={() => onNavigate('login')}>
          Already have an account? Log in
        </button>
      </div>
    </AuthShell>
  );
}

export function ForgotPasswordPage({ api, onNavigate }) {
  const [step, setStep] = useState('email'); // 'email' | 'otp' | 'reset'
  const [email, setEmail] = useState('');
  const [challenge, setChallenge] = useState('');
  const [otp, setOtp] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [password, setPassword] = useState('');
  const [cooldown, setCooldown] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => clearTimeout(t);
  }, [cooldown]);

  async function requestCode(e) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      const r = await api.post('/auth/password/forgot', { email: email.trim().toLowerCase() });
      setNotice(r.data.message);
      if (r.data.challenge_id) {
        setChallenge(r.data.challenge_id);
        setCooldown(60);
        setStep('otp');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to send reset code');
    } finally {
      setBusy(false);
    }
  }

  async function verifyCode(e) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      const r = await api.post('/auth/password/forgot/verify', { challenge_id: challenge, otp });
      setResetToken(r.data.reset_token);
      setStep('reset');
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid or expired code');
    } finally {
      setBusy(false);
    }
  }

  async function resetPassword(e) {
    e.preventDefault();
    setError('');
    setBusy(true);
    try {
      const r = await api.post('/auth/password/reset', { reset_token: resetToken, password });
      setNotice(r.data.message);
      onNavigate('login');
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to reset password');
    } finally {
      setBusy(false);
    }
  }

  async function resend() {
    if (!challenge || cooldown > 0) return;
    setError('');
    setBusy(true);
    try {
      const r = await api.post('/auth/otp/resend', { challenge_id: challenge });
      setChallenge(r.data.challenge_id);
      setNotice(r.data.message);
      setCooldown(60);
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to resend code');
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell
      title={step === 'reset' ? 'Set new password' : step === 'otp' ? 'Verify reset code' : 'Reset password'}
      subtitle={step === 'reset' ? 'Enter a strong new password.' : 'We will send a verification code to your email.'}
      onBack={() => onNavigate('landing')}
    >
      {step === 'email' && (
        <form onSubmit={requestCode}>
          <input type="email" placeholder="Registered email address" value={email} onChange={(e) => setEmail(e.target.value)} required />
          {error && <div className="auth-error">{error}</div>}
          {notice && <div className="auth-notice">{notice}</div>}
          <button disabled={busy}>{busy ? 'Sending…' : 'Send reset code'}</button>
        </form>
      )}
      {step === 'otp' && (
        <form onSubmit={verifyCode}>
          <input placeholder="6-digit OTP" value={otp} onChange={(e) => setOtp(e.target.value)} required maxLength={6} />
          {error && <div className="auth-error">{error}</div>}
          {notice && <div className="auth-notice">{notice}</div>}
          <button disabled={busy}>{busy ? 'Verifying…' : 'Verify code'}</button>
        </form>
      )}
      {step === 'reset' && (
        <form onSubmit={resetPassword}>
          <input type="password" placeholder="New password (8+ chars)" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
          {error && <div className="auth-error">{error}</div>}
          <button disabled={busy}>{busy ? 'Saving…' : 'Update password'}</button>
        </form>
      )}
      <div className="auth-links">
        {step === 'otp' && (
          <button type="button" className="text-link" disabled={cooldown > 0 || busy} onClick={resend}>
            {cooldown > 0 ? `Resend code in ${cooldown}s` : 'Resend code'}
          </button>
        )}
        <button type="button" className="text-link" onClick={() => onNavigate('login')}>
          Back to login
        </button>
      </div>
    </AuthShell>
  );
}
