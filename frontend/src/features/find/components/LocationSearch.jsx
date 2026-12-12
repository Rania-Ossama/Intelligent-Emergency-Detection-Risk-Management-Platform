import { useState } from 'react';
import { useWaypoint } from '../../../context/waypointContext';
import useGeolocation from '../../../hooks/useGeolocation';
import { samples } from '../../../mocks/hospitals';
import { parseCoords } from '../../../utils/coordinates';
import Button from '../../../components/common/Button';
export default function LocationSearch({ onLocation }) {
  const { t, search, setSearch } = useWaypoint();
  const [input, setInput] = useState(search.label);
  const [localStatus, setLocalStatus] = useState(search.coords ? 'locationSet' : '');
  const gps = useGeolocation();
  function update(coords, label, sample = '') {
    setSearch({ coords, label, sample }); setInput(label);
    setLocalStatus(coords ? 'locationSet' : 'manualOnly'); onLocation(coords);
  }
  function manual(event) {
    event.preventDefault(); gps.cancel();
    const value = input.trim();
    if (!value) { setLocalStatus('locationNeeded'); return; }
    update(parseCoords(value), value);
  }
  const status = gps.status || localStatus;
  const error = ['gpsError', 'gpsUnsupported', 'locationNeeded'].includes(status);
  return <div className="surface"><h2>{t('yourLocation')}</h2><p>{t('locationHint')}</p>
    <div style={{ marginTop: 18 }}><Button variant="block" icon="locate" disabled={gps.busy} onClick={() => gps.locate(coords => update(coords, coords.map(v => v.toFixed(5)).join(', ')))}>{t(gps.busy ? 'gpsWorking' : 'useGPS')}</Button></div>
    <div className="separator">{t('or')}</div>
    <form onSubmit={manual}><div className="field" style={{ marginTop: 0 }}><label htmlFor="find-manual">{t('manual')}</label><input id="find-manual" value={input} onChange={e => { gps.cancel(); setInput(e.target.value); setLocalStatus(''); }} placeholder={t('manualPlaceholder')} /></div><Button type="submit" variant="outline block">{t('useLocation')}</Button></form>
    <div className="field"><label htmlFor="sample">{t('sample')}</label><select id="sample" value={search.sample} onChange={e => { gps.cancel(); const key = e.target.value; if (samples[key]) update(samples[key], samples[key].join(', '), key); else { setSearch({ coords: null, label: '', sample: '' }); setInput(''); setLocalStatus(''); onLocation(null); } }}><option value="">{t('choose')}</option>{Object.keys(samples).map(key => <option key={key} value={key}>{t(key)}</option>)}</select></div>
    <div role="status" className={error ? 'notice error' : 'status'}>{status && t(status)}</div>
  </div>;
}
