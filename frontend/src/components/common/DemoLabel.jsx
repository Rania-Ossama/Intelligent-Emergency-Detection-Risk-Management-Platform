import { useWaypoint } from '../../context/waypointContext';
export default function DemoLabel() {
  const { t } = useWaypoint();
  return <span className="demo"><span className="demo-dot" />{t('demo')}</span>;
}
