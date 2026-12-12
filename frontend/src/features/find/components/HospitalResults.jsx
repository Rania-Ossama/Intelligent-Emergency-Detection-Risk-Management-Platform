import { Link } from 'react-router';
import { useWaypoint } from '../../../context/waypointContext';
import Icon from '../../../components/common/Icon';

function HospitalCard({ hospital, nearest }) {
  const { t } = useWaypoint();
  const distanceText = hospital.d !== null && hospital.d !== undefined ? hospital.d.toFixed(1) : '-';
  const addressText = hospital.address || t('sampleAddr');
  const availabilityText = hospital.phone || t('unavailable');

  return (
    <article className={`hospital-card ${nearest ? 'nearest-card' : ''}`}>
      <div className="hospital-card-top">
        <span className="hospital-mark">
          <Icon name="cross" size={23} />
        </span>
        <div className="hospital-distance">
          <strong>{distanceText} <small>{t('km')}</small></strong>
          <span>{t('distance')}</span>
        </div>
      </div>
      <div className="hospital-card-body">
        <h3 dir="auto">{t(hospital.name)}</h3>
        <p dir="auto">{addressText}</p>
        {nearest && (
          <span className="nearest-tag">
            <Icon name="check" size={14} />
            {t('nearest')}
          </span>
        )}
      </div>
      <p className="hospital-availability" dir="auto">{availabilityText}</p>
      <Link className="btn outline hospital-route" to={`/find/hospital/${hospital.id}`}>
        <Icon name="pin" size={17} />
        {t('directions')}
        <span className="arrow"><Icon name="arrow" size={17} /></span>
      </Link>
    </article>
  );
}

export default function HospitalResults({ hospitals }) {
  const { t } = useWaypoint();
  return (
    <section className="hospital-results" aria-labelledby="results-title">
      <div className="results-heading">
        <div>
          <h2 id="results-title">{t('results')}</h2>
          <p>{t('distance')}</p>
        </div>
        {hospitals.length > 0 && (
          <span className="results-count">{hospitals.length} {t('hospitalCount')}</span>
        )}
      </div>
      {hospitals.length > 0 ? (
        <div className="hospital-grid">
          {hospitals.map((hospital, i) => (
            <HospitalCard key={hospital.id} hospital={hospital} nearest={i === 0} />
          ))}
        </div>
      ) : (
        <div className="hospital-empty">
          <span className="hospital-mark"><Icon name="pin" size={23} /></span>
          <p>{t('noResults')}</p>
        </div>
      )}
    </section>
  );
}
