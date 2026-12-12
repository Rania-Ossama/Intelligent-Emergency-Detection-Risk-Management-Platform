import { useState } from 'react';
import { useWaypoint } from '../../../context/waypointContext';
import PageHeading from '../../../components/common/PageHeading';
import Button from '../../../components/common/Button';
import Icon from '../../../components/common/Icon';
import { extractApiError } from '../../../services/apiClient';
import { loginAccount, registerAccount } from '../../../services/authService';

export default function AccountPage() {
  const { t, user, setUser, logout } = useWaypoint();
  const [mode, setMode] = useState('login');
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  const [loginForm, setLoginForm] = useState({ identifier: '', password: '' });
  const [registerForm, setRegisterForm] = useState({
    username: '',
    email: '',
    password: '',
    first_name: '',
    last_name: '',
    phone: '',
    role: 'emergency_requester',
    provider_type: 'hospital',
    organization_name: '',
  });

  function formatError(err) {
    const parsed = extractApiError(err);
    if (parsed.errors && typeof parsed.errors === 'object') {
      const firstKey = Object.keys(parsed.errors)[0];
      const detail = parsed.errors[firstKey];
      if (Array.isArray(detail) && detail.length > 0) {
        return `${firstKey}: ${detail[0]}`;
      }
      if (typeof detail === 'string') {
        return detail;
      }
    }
    return parsed.message || t('authError');
  }

  async function handleLogin(event) {
    event.preventDefault();
    setBusy(true);
    setStatus('');
    setErrorMsg('');
    try {
      const data = await loginAccount(loginForm.identifier, loginForm.password);
      if (data?.user) {
        setUser(data.user);
      }
      setStatus(t('authSuccessLogin'));
    } catch (err) {
      setErrorMsg(formatError(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleRegister(event) {
    event.preventDefault();
    setBusy(true);
    setStatus('');
    setErrorMsg('');
    try {
      const payload = { ...registerForm };
      if (payload.role !== 'emergency_provider') {
        payload.provider_type = 'none';
        payload.organization_name = '';
      }
      const data = await registerAccount(payload);
      if (data?.user) {
        setUser(data.user);
      }
      setStatus(t('authSuccessRegister'));
    } catch (err) {
      setErrorMsg(formatError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="page">
      <PageHeading title="accountHead" subtitle="accountSub" section="account" />
      <div className="request-layout">
        <div className="surface">
          {user ? (
            <>
              <div className="success-icon">
                <Icon name="check" size={32} />
              </div>
              <h2>{t('signedInAs')}</h2>
              <div className="review">
                <div>
                  <span>{t('username')}</span>
                  <strong dir="auto">{user.username}</strong>
                  {user.email && <p dir="auto">{user.email}</p>}
                  <p>{user.role === 'emergency_provider' ? t('roleProvider') : t('roleRequester')}</p>
                  {user.organization_name && <p dir="auto">{user.organization_name}</p>}
                </div>
              </div>
              {status && <div className="notice" role="status">{status}</div>}
              <div className="controls">
                <Button variant="outline" onClick={logout}>{t('signOut')}</Button>
              </div>
            </>
          ) : (
            <>
              <div className="tabs" role="tablist" aria-label={t('account')}>
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === 'login'}
                  onClick={() => { setMode('login'); setErrorMsg(''); setStatus(''); }}
                >
                  {t('signIn')}
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={mode === 'register'}
                  onClick={() => { setMode('register'); setErrorMsg(''); setStatus(''); }}
                >
                  {t('signUp')}
                </button>
              </div>

              {mode === 'login' ? (
                <form onSubmit={handleLogin}>
                  <div className="field">
                    <label htmlFor="auth-identifier">{t('identifier')}</label>
                    <input
                      id="auth-identifier"
                      required
                      value={loginForm.identifier}
                      onChange={e => setLoginForm({ ...loginForm, identifier: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="auth-login-password">{t('password')}</label>
                    <input
                      id="auth-login-password"
                      type="password"
                      required
                      value={loginForm.password}
                      onChange={e => setLoginForm({ ...loginForm, password: e.target.value })}
                    />
                  </div>
                  {errorMsg && <div className="notice error" role="alert">{errorMsg}</div>}
                  <div className="controls">
                    <Button type="submit" variant="rust block" disabled={busy}>
                      {busy ? t('loading') : t('signIn')}
                    </Button>
                  </div>
                </form>
              ) : (
                <form onSubmit={handleRegister}>
                  <div className="field">
                    <label htmlFor="reg-username">{t('username')}</label>
                    <input
                      id="reg-username"
                      required
                      value={registerForm.username}
                      onChange={e => setRegisterForm({ ...registerForm, username: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="reg-email">{t('email')}</label>
                    <input
                      id="reg-email"
                      type="email"
                      value={registerForm.email}
                      onChange={e => setRegisterForm({ ...registerForm, email: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="reg-password">{t('password')}</label>
                    <input
                      id="reg-password"
                      type="password"
                      minLength={6}
                      required
                      value={registerForm.password}
                      onChange={e => setRegisterForm({ ...registerForm, password: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="reg-first-name">{t('firstName')}</label>
                    <input
                      id="reg-first-name"
                      value={registerForm.first_name}
                      onChange={e => setRegisterForm({ ...registerForm, first_name: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="reg-last-name">{t('lastName')}</label>
                    <input
                      id="reg-last-name"
                      value={registerForm.last_name}
                      onChange={e => setRegisterForm({ ...registerForm, last_name: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="reg-phone">{t('phone')}</label>
                    <input
                      id="reg-phone"
                      value={registerForm.phone}
                      onChange={e => setRegisterForm({ ...registerForm, phone: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="reg-role">{t('role')}</label>
                    <select
                      id="reg-role"
                      value={registerForm.role}
                      onChange={e => setRegisterForm({ ...registerForm, role: e.target.value })}
                    >
                      <option value="emergency_requester">{t('roleRequester')}</option>
                      <option value="emergency_provider">{t('roleProvider')}</option>
                    </select>
                  </div>
                  {registerForm.role === 'emergency_provider' && (
                    <>
                      <div className="field">
                        <label htmlFor="reg-provider-type">{t('providerType')}</label>
                        <select
                          id="reg-provider-type"
                          value={registerForm.provider_type}
                          onChange={e => setRegisterForm({ ...registerForm, provider_type: e.target.value })}
                        >
                          <option value="hospital">{t('providerHospital')}</option>
                          <option value="ambulance">{t('providerAmbulance')}</option>
                          <option value="fire_department">{t('providerFire')}</option>
                          <option value="police">{t('providerPolice')}</option>
                          <option value="other">{t('providerOther')}</option>
                        </select>
                      </div>
                      <div className="field">
                        <label htmlFor="reg-org-name">{t('organizationName')}</label>
                        <input
                          id="reg-org-name"
                          required
                          value={registerForm.organization_name}
                          onChange={e => setRegisterForm({ ...registerForm, organization_name: e.target.value })}
                        />
                      </div>
                    </>
                  )}
                  {errorMsg && <div className="notice error" role="alert">{errorMsg}</div>}
                  <div className="controls">
                    <Button type="submit" variant="rust block" disabled={busy}>
                      {busy ? t('loading') : t('signUp')}
                    </Button>
                  </div>
                </form>
              )}
            </>
          )}
        </div>
      </div>
    </section>
  );
}
