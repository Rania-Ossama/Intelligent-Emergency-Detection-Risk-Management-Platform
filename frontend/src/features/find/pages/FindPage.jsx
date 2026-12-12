import { useEffect, useState } from 'react';
import { useWaypoint } from '../../../context/waypointContext';
import PageHeading from '../../../components/common/PageHeading';
import IllustrativeMap from '../../../components/map/IllustrativeMap';
import LocationSearch from '../components/LocationSearch';
import HospitalResults from '../components/HospitalResults';
import { hospitals as mockHospitals } from '../../../mocks/hospitals';
import { fetchNearbyHospitals, getNearbyHospitals } from '../../../services/hospitalService';

export default function FindPage() {
  const { search, t } = useWaypoint();
  const [searchState, setSearchState] = useState({
    coordsKey: '',
    results: [],
    selectedId: null,
    busy: false,
    fallbackNotice: '',
  });
  const coordsKey = search.coords ? search.coords.join(',') : '';

  useEffect(() => {
    const coords = search.coords;
    if (!coords) return undefined;

    let active = true;
    Promise.resolve()
      .then(() => {
        if (!active) return null;
        setSearchState((prev) => ({
          ...prev,
          coordsKey,
          busy: true,
          fallbackNotice: '',
        }));
        return fetchNearbyHospitals(coords);
      })
      .then((payload) => {
        if (!active || !payload) return;
        const list = payload.hospitals || [];
        setSearchState({
          coordsKey,
          results: list,
          selectedId: list[0]?.id ?? null,
          busy: false,
          fallbackNotice: '',
        });
      })
      .catch(() => {
        if (!active) return;
        const fallback = getNearbyHospitals(coords);
        setSearchState({
          coordsKey,
          results: fallback,
          selectedId: fallback[0]?.id ?? null,
          busy: false,
          fallbackNotice: 'apiOfflineFallback',
        });
      });

    return () => {
      active = false;
    };
  }, [coordsKey, search.coords]);

  const activeResults = search.coords && searchState.coordsKey === coordsKey ? searchState.results : [];
  const activeSelectedId = search.coords && searchState.coordsKey === coordsKey ? searchState.selectedId : null;
  const activeBusy = Boolean(search.coords && searchState.coordsKey === coordsKey && searchState.busy);
  const activeNotice = search.coords && searchState.coordsKey === coordsKey ? searchState.fallbackNotice : '';
  const mapHospitals = activeResults.length > 0 ? activeResults : mockHospitals;

  return (
    <section className="page">
      <PageHeading title="findHead" subtitle="findSub" section="find" />
      <div className="find-layout find-overview">
        <LocationSearch onLocation={(coords) => {
          if (!coords) {
            setSearchState({
              coordsKey: '',
              results: [],
              selectedId: null,
              busy: false,
              fallbackNotice: '',
            });
          }
        }} />
        <IllustrativeMap
          hospitals={mapHospitals}
          selectedId={activeSelectedId}
          onSelect={(id) => setSearchState((prev) => ({ ...prev, selectedId: id }))}
        />
      </div>
      {activeBusy && <div className="status" role="status">{t('searchingHospitals')}</div>}
      {activeNotice && <div className="notice" role="status">{t(activeNotice)}</div>}
      <HospitalResults hospitals={activeResults} />
    </section>
  );
}
