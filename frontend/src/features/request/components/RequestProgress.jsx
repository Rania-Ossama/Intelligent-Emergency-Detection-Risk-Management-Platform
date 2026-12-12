import Icon from '../../../components/common/Icon';
import { useWaypoint } from '../../../context/waypointContext';
export default function RequestProgress({ step }) {
  const { t } = useWaypoint();
  return <ol className="journey">{['describe', 'category', 'location', 'finish'].map((label, i) => <li key={label} className={i + 1 === step ? 'current' : i + 1 < step ? 'done' : ''} aria-current={i + 1 === step ? 'step' : undefined}><span className="step-num">{i + 1 < step ? <Icon name="check" size={14} /> : i + 1}</span>{t(label)}</li>)}</ol>;
}
