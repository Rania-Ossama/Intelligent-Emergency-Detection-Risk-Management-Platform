import { useEffect, useState } from 'react';
import { WaypointContext } from './waypointContext';
import { translations } from '../constants/translations';

export default function WaypointProvider({ children }) {
  const [lang, setLang] = useState('en');
  const [search, setSearch] = useState({ coords: null, label: '', sample: '' });
  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  }, [lang]);
  const t = key => translations[lang][key] ?? translations.en[key] ?? key;
  return <WaypointContext.Provider value={{ lang, setLang, t, search, setSearch }}>{children}</WaypointContext.Provider>;
}
