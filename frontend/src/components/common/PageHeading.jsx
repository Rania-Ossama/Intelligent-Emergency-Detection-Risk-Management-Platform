import { Link } from 'react-router';
import { useWaypoint } from '../../context/waypointContext';
import Icon from './Icon';
import DemoLabel from './DemoLabel';
export default function PageHeading({ title, subtitle, section, backTo = '/', backLabel = 'backHome' }) {
  const { t } = useWaypoint();
  return <><Link className="back" style={{ textDecoration: 'none' }} to={backTo}><span className="arrow"><Icon name="back" size={18} /></span>{t(backLabel)}</Link>
    <div className="page-heading"><div><div className="eyebrow">Waypoint / {t(section)}</div><h1>{t(title)}</h1><p>{t(subtitle)}</p></div><DemoLabel /></div></>;
}
