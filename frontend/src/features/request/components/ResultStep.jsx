import { Link } from 'react-router';
import { categories } from '../../../constants/emergencies';
import { useWaypoint } from '../../../context/waypointContext';
import Icon from '../../../components/common/Icon';
import Button from '../../../components/common/Button';
export default function ResultStep({ category, location, restart }) {
  const { t } = useWaypoint();
  const number = categories[category].number;
  return <><div className="success-icon"><Icon name="check" size={35} /></div><h2>{t('simTitle')}</h2><div className="notice error" role="status">{t('simText')}</div><div className="review"><div><span>{t('simDetails')}</span><strong>{t(category)}</strong><p dir="auto">{location}</p></div></div><a className="btn rust block" href={`tel:${number}`}><Icon name="phone" size={18} />{t('callNow')} {number}</a><div className="controls"><Button variant="outline" onClick={restart}>{t('restart')}</Button><Link className="link-btn" to="/">{t('backHome')}</Link></div></>;
}
