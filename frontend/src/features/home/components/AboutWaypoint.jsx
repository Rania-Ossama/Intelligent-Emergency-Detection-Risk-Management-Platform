import { useWaypoint } from '../../../context/waypointContext';
import Icon from '../../../components/common/Icon';
export default function AboutWaypoint() {
  const { t } = useWaypoint();
  return <section className="about-waypoint" aria-labelledby="about-title"><div className="about-heading"><div className="eyebrow">{t('aboutLabel')}</div><h2 id="about-title">{t('aboutTitle')}</h2></div><div className="about-content"><p>{t('aboutBody')}</p><div className="about-features">{[['pin', 'aboutFind', 'aboutFindDesc'], ['medical', 'aboutRequest', 'aboutRequestDesc']].map(([icon, title, description]) => <div className="about-feature" key={title}><span className="about-icon"><Icon name={icon} size={23} /></span><div><h3>{t(title)}</h3><p>{t(description)}</p></div></div>)}</div></div></section>;
}
