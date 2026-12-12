import { categories } from '../../../constants/emergencies';
import { useWaypoint } from '../../../context/waypointContext';
import useGeolocation from '../../../hooks/useGeolocation';
import Icon from '../../../components/common/Icon';
import Button from '../../../components/common/Button';
export default function LocationStep({ category, location, setLocation, error, submit, back }) {
  const { t } = useWaypoint();
  const item = categories[category];
  const gps = useGeolocation();
  const status = gps.status || error;
  const invalid = ['locationRequired', 'gpsUnsupported', 'gpsError'].includes(status);
  return <><h2>{t('confirm')}</h2><p>{t('confirmHint')}</p><div className="review"><span className="cat-icon"><Icon name={item.icon} /></span><div style={{ flex: 1 }}><span>{t('selected')}</span><strong>{t(category)}</strong></div><button type="button" className="link-btn" onClick={back}>{t('edit')}</button></div><Button variant="outline block" icon="locate" disabled={gps.busy} onClick={() => gps.locate(coords => setLocation(coords.map(x => x.toFixed(5)).join(', ')))}>{t(gps.busy ? 'gpsWorking' : 'useGPS')}</Button><div className="field"><label htmlFor="req-location">{t('address')}</label><textarea id="req-location" style={{ minHeight: 95 }} value={location} onChange={e => { gps.cancel(); setLocation(e.target.value); }} placeholder={t('addressPlaceholder')} /></div>{status && <div role="status" className={invalid ? 'notice error' : 'status'}>{t(status)}</div>}<div className="notice">{t('callNote')}</div><div className="call-options"><a className="btn rust" href={`tel:${item.number}`}><Icon name="phone" size={18} />{t('callNow')} {item.number}</a><Button variant="outline" disabled={gps.busy} onClick={() => { gps.cancel(); submit(); }}>{t('simulate')}</Button></div>{category === 'accident' && <p className="muted" style={{ marginTop: 10 }}><a href="tel:122">{t('police')} 122</a> · <a href="tel:180">{t('fireService')} 180</a></p>}<div className="controls"><Button variant="outline" icon="back" onClick={back}>{t('back')}</Button></div></>;
}
