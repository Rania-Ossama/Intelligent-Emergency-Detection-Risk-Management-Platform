import { useParams, Navigate } from 'react-router';
import { useWaypoint } from '../../../context/waypointContext';
import PageHeading from '../../../components/common/PageHeading';
import Icon from '../../../components/common/Icon';
import IllustrativeMap from '../../../components/map/IllustrativeMap';
import { getNearbyHospitals, getHospitalById, realHospitalSearch } from '../../../services/hospitalService';
import { hav } from '../../../utils/coordinates';
export default function HospitalDetailsPage() {
  const { hospitalId } = useParams();
  const { t, search } = useWaypoint();
  const hospital = getHospitalById(hospitalId);
  if (!hospital) return <Navigate to="/find" replace />;
  const distance = search.coords ? hav(search.coords, hospital) : null;
  const nearest = getNearbyHospitals(search.coords)[0]?.id === hospitalId;
  const facts = [ ['pin', 'hospitalLocation', t(`sampleArea${hospitalId}`)], ['locate', 'demoCoordinates', `${hospital.lat.toFixed(5)}, ${hospital.lon.toFixed(5)}`], ['pin', 'fromLocation', search.label || t('notSet')], ['car', 'travelTime', t('notAvailable')] ];
  return <section className="page route-page"><PageHeading title="routeHead" subtitle="routeSub" section="find" backTo="/find" backLabel="backResults" /><div className="route-layout"><section className="surface route-details" aria-label={t('hospitalDetails')}><div className="route-identity"><span className="hospital-mark"><Icon name="cross" size={25} /></span><div><h2>{t(hospital.name)}</h2><p>{t('sampleAddr')}</p>{nearest && <span className="nearest-tag"><Icon name="check" size={14} />{t('nearest')}</span>}</div></div><div className="route-distance"><strong>{distance === null ? '—' : `${distance.toFixed(1)} ${t('km')}`}</strong><small>{t('distance')}</small></div><dl className="route-facts">{facts.map(([icon, label, value]) => <div key={label}><Icon name={icon} size={20} /><div><dt>{t(label)}</dt><dd dir="auto">{value}</dd></div></div>)}</dl><div className="notice">{t('routeNotice')}</div><a className="btn outline block" href={realHospitalSearch(search)} target="_blank" rel="noopener noreferrer"><Icon name="external" size={17} />{t('realHospitals')}</a></section><IllustrativeMap hospitals={[hospital]} selectedId={hospitalId} route /></div></section>;
}
