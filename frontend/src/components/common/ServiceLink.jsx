import { useWaypoint } from '../../context/waypointContext';
import { serviceArtwork } from '../../constants/artwork';
import Icon from './Icon';
export default function ServiceLink({ label, number, art = label, sidebar = false }) {
  const { t } = useWaypoint();
  return <a className={sidebar ? 'side-service' : 'service-link'} href={`tel:${number}`} aria-label={`${t(label)} — ${t('callDirectly')} ${number}`}>
    <span className="service-art" dangerouslySetInnerHTML={{ __html: serviceArtwork[art] || serviceArtwork.ambulance }} />
    <span className="qtext"><strong>{t(label)}</strong><small>{t('callDirectly')}</small></span>
    <span className="out"><Icon name="external" size={17} /></span>
  </a>;
}
