import { useEffect, useState } from 'react';
import { useParams, Navigate } from 'react-router';
import { useWaypoint } from '../../../context/waypointContext';
import PageHeading from '../../../components/common/PageHeading';
import Icon from '../../../components/common/Icon';
import IllustrativeMap from '../../../components/map/IllustrativeMap';
import {
  fetchHospitalById,
  fetchHospitalRoute,
  getHospitalById,
  realHospitalSearch,
} from '../../../services/hospitalService';
import { hav } from '../../../utils/coordinates';

export default function HospitalDetailsPage() {
  const { hospitalId } = useParams();
  const { t, search } = useWaypoint();
  const isNumericId = /^\d+$/.test(String(hospitalId));
  const localMatch = getHospitalById(hospitalId) || null;
  const [detailState, setDetailState] = useState({
    id: null,
    hospital: null,
    notFound: false,
  });
  const [routeState, setRouteState] = useState({
    key: '',
    status: 'idle',
    route: null,
  });

  useEffect(() => {
    if (!isNumericId && localMatch) return undefined;

    let active = true;
    fetchHospitalById(hospitalId)
      .then((item) => {
        if (!active) return;
        setDetailState({
          id: hospitalId,
          hospital: item || null,
          notFound: !item,
        });
      })
      .catch(() => {
        if (active) {
          setDetailState({
            id: hospitalId,
            hospital: null,
            notFound: true,
          });
        }
      });

    return () => {
      active = false;
    };
  }, [hospitalId, isNumericId, localMatch]);

  const hospital = (!isNumericId && localMatch)
    ? localMatch
    : detailState.id === hospitalId
      ? detailState.hospital
      : null;
  const loading = isNumericId && detailState.id !== hospitalId;
  const notFound = (!isNumericId && !localMatch) || (detailState.id === hospitalId && detailState.notFound);

  const routeKey = hospital && hospital.fromBackend && search.coords
    ? `${hospital.id}:${search.coords.join(',')}`
    : '';

  useEffect(() => {
    if (!routeKey || !hospital || !search.coords) return undefined;

    let active = true;
    Promise.resolve()
      .then(() => {
        if (!active) return null;
        setRouteState({ key: routeKey, status: 'loading', route: null });
        return fetchHospitalRoute(search.coords, hospital.id);
      })
      .then((data) => {
        if (!active || !data) return;
        setRouteState({ key: routeKey, status: 'ready', route: data.route || null });
      })
      .catch(() => {
        if (!active) return;
        setRouteState({ key: routeKey, status: 'error', route: null });
      });

    return () => {
      active = false;
    };
  }, [routeKey, hospital, search.coords]);

  if (loading) {
    return (
      <section className="page route-page">
        <PageHeading title="routeHead" subtitle="routeSub" section="find" backTo="/find" backLabel="backResults" />
        <div className="loading" role="status"><span className="spinner" />{t('loading')}</div>
      </section>
    );
  }

  if (notFound || !hospital) {
    return <Navigate to="/find" replace />;
  }

  const activeRouteState = routeKey && routeState.key === routeKey
    ? routeState
    : { status: 'idle', route: null };

  const straightDistance = search.coords ? hav(search.coords, hospital) : null;
  const routeDistance = activeRouteState.route?.distance_km ?? straightDistance;
  const travelTimeText = activeRouteState.status === 'loading'
    ? t('routeLoading')
    : activeRouteState.route
      ? `${activeRouteState.route.duration_minutes} min (${activeRouteState.route.distance_km.toFixed(1)} ${t('km')})`
      : activeRouteState.status === 'error'
        ? t('routeUnavailable')
        : t('notAvailable');

  const locationLabel = hospital.address || t(`sampleArea${hospitalId}`);
  const facts = [
    ['pin', 'hospitalLocation', locationLabel],
    ['locate', 'demoCoordinates', `${hospital.lat.toFixed(5)}, ${hospital.lon.toFixed(5)}`],
    ['pin', 'fromLocation', search.label || t('notSet')],
    ['car', 'travelTime', travelTimeText],
  ];

  return (
    <section className="page route-page">
      <PageHeading title="routeHead" subtitle="routeSub" section="find" backTo="/find" backLabel="backResults" />
      <div className="route-layout">
        <section className="surface route-details" aria-label={t('hospitalDetails')}>
          <div className="route-identity">
            <span className="hospital-mark"><Icon name="cross" size={25} /></span>
            <div>
              <h2 dir="auto">{t(hospital.name)}</h2>
              <p dir="auto">{locationLabel}</p>
            </div>
          </div>
          <div className="route-distance">
            <strong>{routeDistance === null ? '-' : `${routeDistance.toFixed(1)} ${t('km')}`}</strong>
            <small>{t(activeRouteState.route ? 'drivingRouteSummary' : 'distance')}</small>
          </div>
          <dl className="route-facts">
            {facts.map(([icon, label, value]) => (
              <div key={label}>
                <Icon name={icon} size={20} />
                <div>
                  <dt>{t(label)}</dt>
                  <dd dir="auto">{value}</dd>
                </div>
              </div>
            ))}
          </dl>
          <div className="notice">{t('routeNotice')}</div>
          <a className="btn outline block" href={realHospitalSearch(search)} target="_blank" rel="noopener noreferrer">
            <Icon name="external" size={17} />
            {t('realHospitals')}
          </a>
        </section>
        <IllustrativeMap hospitals={[hospital]} selectedId={hospital.id} route />
      </div>
    </section>
  );
}
