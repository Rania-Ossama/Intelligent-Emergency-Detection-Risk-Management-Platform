import { Link } from 'react-router';
import { categories } from '../../../constants/emergencies';
import { useWaypoint } from '../../../context/waypointContext';
import Icon from '../../../components/common/Icon';
import Button from '../../../components/common/Button';

export default function ResultStep({ category, location, submittedReport, restart }) {
  const { t } = useWaypoint();
  const number = categories[category].number;
  const hasReport = Boolean(submittedReport?.public_id);

  return (
    <>
      <div className="success-icon">
        <Icon name="check" size={35} />
      </div>
      <h2>{t(hasReport ? 'submittedTitle' : 'simTitle')}</h2>
      <div className={hasReport ? 'notice' : 'notice error'} role="status">
        {t(hasReport ? 'submittedText' : 'simText')}
      </div>
      <div className="review">
        <div>
          <span>{t('simDetails')}</span>
          <strong>{t(category)}</strong>
          <p dir="auto">{location}</p>
          {hasReport && (
            <>
              <p><strong>{t('reportReference')}:</strong> {submittedReport.public_id}</p>
              <p><strong>{t('reportStatus')}:</strong> {submittedReport.case_status}</p>
            </>
          )}
        </div>
      </div>
      <a className="btn rust block" href={`tel:${number}`}>
        <Icon name="phone" size={18} />
        {t('callNow')} {number}
      </a>
      <div className="controls">
        <Button variant="outline" onClick={restart}>{t('restart')}</Button>
        <Link className="link-btn" to="/">{t('backHome')}</Link>
      </div>
    </>
  );
}
