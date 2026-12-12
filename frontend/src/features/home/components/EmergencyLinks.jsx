import { useWaypoint } from '../../../context/waypointContext';
import ServiceLink from '../../../components/common/ServiceLink';
export default function EmergencyLinks() {
  const { t } = useWaypoint();
  return <section className="quick" aria-label={t('direct')}><div className="quick-intro"><strong>{t('direct')}</strong><small>{t('directDesc')}</small></div><ServiceLink label="ambulance" number="123" /><ServiceLink label="fireService" number="180" /><ServiceLink label="police" number="122" /></section>;
}
