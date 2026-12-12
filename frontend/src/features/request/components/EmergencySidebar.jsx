import { useWaypoint } from '../../../context/waypointContext';
import Icon from '../../../components/common/Icon';
import ServiceLink from '../../../components/common/ServiceLink';
export default function EmergencySidebar() {
  const { t } = useWaypoint();
  return <aside className="side"><span style={{ color: 'var(--rust)' }}><Icon name="phone" size={26} /></span><h3>{t('safe')}</h3><p>{t('sideDirectDesc')}</p><div className="side-services"><ServiceLink label="accidentService" art="accident" number="123" sidebar /><ServiceLink label="fireSimple" art="fireService" number="180" sidebar /><ServiceLink label="medicalSimple" art="medical" number="123" sidebar /></div></aside>;
}
