import { Link } from 'react-router';
import { useWaypoint } from '../context/waypointContext';
export default function NotFoundPage() {
  const { t } = useWaypoint();
  return <section className="page"><h1>404</h1><p>{t('notFound')}</p><Link className="btn" to="/">{t('backHome')}</Link></section>;
}
