import { NavLink, Link } from 'react-router';
import { useWaypoint } from '../../context/waypointContext';
const links = [{ to: '/', label: 'home' }, { to: '/find', label: 'find' }, { to: '/request', label: 'request' }, { to: '/account', label: 'account' }];
function Navigation({ mobile = false }) {
  const { t, user } = useWaypoint();
  return <nav className={mobile ? 'mobile-nav' : 'nav'} aria-label={mobile ? 'Mobile navigation' : 'Main navigation'}>
    {links.map(({ to, label }) => <NavLink key={to} to={to} end={to === '/'}>{to === '/account' && user ? user.username : t(label)}</NavLink>)}
  </nav>;
}
export default function Navbar() {
  const { lang, setLang, t } = useWaypoint();
  return <header className="top"><div className="wrap head">
    <Link className="brand" to="/" aria-label="Waypoint home"><span className="brandmark"><svg width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M3 12h5l3-7 3 14 3-7h4" /></svg></span>waypoint<span style={{ color: 'var(--rust)', marginInlineStart: '-8px' }}>.</span></Link>
    <Navigation />
    <div className="head-right"><button className="language" type="button" onClick={() => setLang(lang === 'en' ? 'ar' : 'en')} aria-label={lang === 'en' ? 'Switch to Arabic' : 'Switch to English'}>{lang === 'en' ? 'العربية' : 'English'}</button><a className="call-link" href="tel:112"><span>{t('emergency')}</span> 112</a></div>
    </div><Navigation mobile /></header>;
}
