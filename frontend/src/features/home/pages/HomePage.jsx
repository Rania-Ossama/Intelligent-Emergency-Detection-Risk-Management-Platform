import { useWaypoint } from '../../../context/waypointContext';
import DemoLabel from '../../../components/common/DemoLabel';
import AboutWaypoint from '../components/AboutWaypoint';
import EmergencyLinks from '../components/EmergencyLinks';
export default function HomePage() {
  const { t } = useWaypoint();
  return <><section className="home-intro"><div><div className="eyebrow">{t('eyebrow')}</div><h1>{t('headline')}<br /><span>{t('headline2')}</span></h1></div><div className="intro-right"><DemoLabel /><p style={{ marginTop: 12 }}>{t('intro')}</p></div></section><AboutWaypoint /><EmergencyLinks /></>;
}
