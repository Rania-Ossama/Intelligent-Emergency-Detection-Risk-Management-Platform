import { useWaypoint } from '../../context/waypointContext';
export default function Footer() {
  const { t } = useWaypoint();
  return <footer className="wrap"><span>{t('footer')}</span><span><a href="https://kfs.gov.eg/index.php/directory" target="_blank" rel="noopener noreferrer">{t('source')}</a> · {t('noDispatch')}</span></footer>;
}
