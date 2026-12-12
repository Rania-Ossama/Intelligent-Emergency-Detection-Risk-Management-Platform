import { useEffect, useRef, useState } from 'react';
import { Outlet, useLocation } from 'react-router';
import { useWaypoint } from '../context/waypointContext';
import Navbar from '../components/navigation/Navbar';
import Footer from '../components/navigation/Footer';
export default function MainLayout() {
  const { t } = useWaypoint();
  const { pathname } = useLocation();
  const main = useRef(null);
  const [online, setOnline] = useState(navigator.onLine);
  useEffect(() => {
    const change = () => setOnline(navigator.onLine);
    window.addEventListener('online', change); window.addEventListener('offline', change);
    return () => { window.removeEventListener('online', change); window.removeEventListener('offline', change); };
  }, []);
  useEffect(() => { window.scrollTo(0, 0); main.current?.focus({ preventScroll: true }); }, [pathname]);
  return <><a className="skip" href="#main">{t('skip')}</a><Navbar /><main id="main" ref={main} tabIndex={-1} className="wrap">{!online && <div className="notice" role="status">{t('offline')}</div>}<Outlet /></main><Footer /></>;
}
