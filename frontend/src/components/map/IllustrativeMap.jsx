import { mapArtwork } from '../../constants/artwork';
import { useWaypoint } from '../../context/waypointContext';
import DemoLabel from '../common/DemoLabel';
import Icon from '../common/Icon';
import { realHospitalSearch } from '../../services/hospitalService';

// This reproduces the prototype illustration, NOT a live geographic map.
export default function IllustrativeMap({ hospitals, selectedId, onSelect, route = false }) {
  const { t, search } = useWaypoint();
  const selected = hospitals.find(h => h.id === selectedId);
  const origin = search.coords ? [46, 51] : null;
  const routePath = route && selected && origin ? `M${origin[0]} ${origin[1]} L${origin[0]} ${selected.y} L${selected.x} ${selected.y}` : null;
  return <div className={`map-shell ${route ? 'route-map' : ''}`}>
    <div className="map-top"><strong>{t(route ? 'routePreview' : 'map')}</strong><DemoLabel /></div>
    <div className="map-visual" aria-label={t('mapLabel')}>
      <div style={{ position: 'absolute', inset: 0 }} dangerouslySetInnerHTML={{ __html: mapArtwork.replace('<svg ', '<svg width="100%" height="100%" ') }} />
      <div className="map-chip">{t('mapLabel')}</div>
      {routePath && <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d={routePath} fill="none" stroke="#fffdfa" strokeWidth="2.5" strokeLinejoin="round" /><path d={routePath} fill="none" stroke="#a13e31" strokeWidth="1.25" strokeDasharray="2 1" strokeLinejoin="round" /></svg>}
      {origin && <span className="user-pin" style={{ left: `${origin[0]}%`, top: `${origin[1]}%` }} role="img" aria-label={t('you')} />}
      {hospitals.map(h => {
        const className = `map-pin ${h.id === selectedId ? 'selected' : ''}`;
        const style = { left: `${h.x}%`, top: `${h.y}%` };
        return route ? <span key={h.id} className={className} style={style} aria-label={t(h.name)} role="img"><Icon name="cross" size={23} /></span> : <button key={h.id} type="button" className={className} style={style} title={t(h.name)} aria-label={t(h.name)} aria-pressed={h.id === selectedId} onClick={() => onSelect(h.id)}><Icon name="cross" size={22} /></button>;
      })}
    </div>
    {route && <div className="route-legend">{origin && <span><i className="legend-origin" />{t('you')}</span>}<span><i className="legend-destination" />{t('destination')}</span>{origin && <span><i className="legend-path" />{t('routeLine')}</span>}</div>}
    <div className="map-bottom"><span>{t(route ? 'demoRoute' : 'approx')}</span>{!route && <a href={realHospitalSearch(search)} target="_blank" rel="noopener noreferrer">{t('realMap')} <Icon name="external" size={14} /></a>}</div>
  </div>;
}
