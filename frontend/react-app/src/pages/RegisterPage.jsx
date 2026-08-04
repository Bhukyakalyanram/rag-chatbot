import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { User, Mail, Lock, Eye, EyeOff, Bot, AlertCircle, Building2, CheckCircle } from 'lucide-react';
import { api } from '../api';

function strengthLabel(pw) {
  if (!pw) return { level: 0, label: '' };
  let score = 0;
  if (pw.length >= 8)  score++;
  if (/[A-Z]/.test(pw)) score++;
  if (/[0-9]/.test(pw)) score++;
  if (/[^A-Za-z0-9]/.test(pw)) score++;
  const labels = ['', 'Weak', 'Fair', 'Good', 'Strong'];
  return { level: score, label: labels[score] };
}

export default function RegisterPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: '', email: '', password: '', department: '', role: 'customer' });
  const [show,    setShow]    = useState(false);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState('');
  const [success, setSuccess] = useState(false);

  const handle = e => setForm(f => ({ ...f, [e.target.name]: e.target.value }));
  const strength = strengthLabel(form.password);

  const submit = async e => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await api.register(form);
      setSuccess(true);
      setTimeout(() => navigate('/login'), 2000);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (success) return (
    <div className="auth-page">
      <div className="auth-glow auth-glow-1" />
      <div className="auth-card auth-card--center">
        <CheckCircle size={48} className="success-icon" />
        <h2 className="auth-title">Account created!</h2>
        <p className="auth-subtitle">Redirecting to login…</p>
      </div>
    </div>
  );

  return (
    <div className="auth-page">
      <div className="auth-glow auth-glow-1" />
      <div className="auth-glow auth-glow-2" />

      <div className="auth-card">
        <div className="auth-header">
          <div className="auth-logo"><Bot size={28} /></div>
          <h1 className="auth-title">Create account</h1>
          <p className="auth-subtitle">Join your company's knowledge base</p>
        </div>

        <form className="auth-form" onSubmit={submit}>
          {error && (
            <div className="auth-error">
              <AlertCircle size={15} /><span>{error}</span>
            </div>
          )}

          <div className="field-row">
            <div className="field-group">
              <label className="field-label">Full name</label>
              <div className="field-wrap">
                <User size={16} className="field-icon" />
                <input type="text" name="name" placeholder="Jane Smith" required
                  value={form.name} onChange={handle}
                  className="field-input field-input--icon" />
              </div>
            </div>
            <div className="field-group">
              <label className="field-label">Department</label>
              <div className="field-wrap">
                <Building2 size={16} className="field-icon" />
                <input type="text" name="department" placeholder="Engineering"
                  value={form.department} onChange={handle}
                  className="field-input field-input--icon" />
              </div>
            </div>
          </div>

          <div className="field-group">
            <label className="field-label">Email</label>
            <div className="field-wrap">
              <Mail size={16} className="field-icon" />
              <input type="email" name="email" placeholder="you@company.com" required
                autoComplete="email" value={form.email} onChange={handle}
                className="field-input field-input--icon" />
            </div>
          </div>

          <div className="field-group">
            <label className="field-label">Password</label>
            <div className="field-wrap">
              <Lock size={16} className="field-icon" />
              <input type={show ? 'text' : 'password'} name="password"
                placeholder="Min. 8 characters" required minLength={8}
                autoComplete="new-password" value={form.password} onChange={handle}
                className="field-input field-input--icon field-input--icon-right" />
              <button type="button" className="field-icon-right" onClick={() => setShow(s => !s)}>
                {show ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
            {form.password && (
              <div className="strength-bar">
                {[1,2,3,4].map(i => (
                  <div key={i} className={`strength-seg${i <= strength.level ? ` seg-${strength.level}` : ''}`} />
                ))}
                <span className={`strength-label lvl-${strength.level}`}>{strength.label}</span>
              </div>
            )}
          </div>

          <div className="field-group">
            <label className="field-label">Account type</label>
            <div className="role-pills">
              {[
                { value: 'customer', label: 'Customer', desc: 'Standard knowledge base access' },
                { value: 'staff',    label: 'Staff',    desc: 'Internal staff access' },
              ].map(r => (
                <label key={r.value} className={`role-pill${form.role === r.value ? ' selected' : ''}`}>
                  <input type="radio" name="role" value={r.value}
                    checked={form.role === r.value} onChange={handle} />
                  <div>
                    <div className="role-pill-name">{r.label}</div>
                    <div className="role-pill-desc">{r.desc}</div>
                  </div>
                </label>
              ))}
            </div>
          </div>

          <button type="submit" className="auth-submit" disabled={loading}>
            {loading ? <span className="btn-spinner" /> : 'Create Account'}
          </button>
        </form>

        <p className="auth-switch">
          Already have an account?{' '}
          <Link to="/login" className="auth-link">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
