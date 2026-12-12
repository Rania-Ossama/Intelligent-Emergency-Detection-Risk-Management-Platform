import { useEffect, useState } from 'react';
import { WaypointContext } from './waypointContext';
import { translations } from '../constants/translations';
import { getAuthToken, clearAuthToken } from '../services/apiClient';
import { getCurrentUser, logoutAccount } from '../services/authService';

export default function WaypointProvider({ children }) {
  const [lang, setLang] = useState('en');
  const [search, setSearch] = useState({ coords: null, label: '', sample: '' });
  const [user, setUser] = useState(null);

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  }, [lang]);

  useEffect(() => {
    if (!getAuthToken()) return;
    let active = true;
    getCurrentUser()
      .then((data) => {
        if (active && data?.user) {
          setUser(data.user);
        }
      })
      .catch(() => {
        clearAuthToken();
        if (active) setUser(null);
      });
    return () => {
      active = false;
    };
  }, []);

  async function logout() {
    try {
      await logoutAccount();
    } catch {
      // local token is still cleared in finally inside logoutAccount
    } finally {
      setUser(null);
    }
  }

  const t = key => translations[lang][key] ?? translations.en[key] ?? key;

  return (
    <WaypointContext.Provider value={{ lang, setLang, t, search, setSearch, user, setUser, logout }}>
      {children}
    </WaypointContext.Provider>
  );
}
