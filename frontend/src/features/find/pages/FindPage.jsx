import { useState } from 'react';
import { useWaypoint } from '../../../context/waypointContext';
import PageHeading from '../../../components/common/PageHeading';
import IllustrativeMap from '../../../components/map/IllustrativeMap';
import LocationSearch from '../components/LocationSearch';
import HospitalResults from '../components/HospitalResults';
import { hospitals } from '../../../mocks/hospitals';
import { getNearbyHospitals } from '../../../services/hospitalService';
export default function FindPage() {
  const { search } = useWaypoint();
  const results = getNearbyHospitals(search.coords);
  const [selectedId, setSelectedId] = useState(results[0]?.id ?? null);
  return <section className="page"><PageHeading title="findHead" subtitle="findSub" section="find" /><div className="find-layout find-overview"><LocationSearch onLocation={coords => setSelectedId(getNearbyHospitals(coords)[0]?.id ?? null)} /><IllustrativeMap hospitals={hospitals} selectedId={selectedId} onSelect={setSelectedId} /></div><HospitalResults hospitals={results} /></section>;
}
