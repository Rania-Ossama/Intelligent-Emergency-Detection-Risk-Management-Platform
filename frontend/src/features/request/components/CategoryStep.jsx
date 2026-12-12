import { categories } from '../../../constants/emergencies';
import { useWaypoint } from '../../../context/waypointContext';
import Icon from '../../../components/common/Icon';
import Button from '../../../components/common/Button';
export default function CategoryStep({ category, setCategory, suggestion, busy, error, next, back }) {
  const { t } = useWaypoint();
  return <><h2>{t('select')}</h2>{busy ? <><div className="loading" role="status"><span className="spinner" />{t('processing')}</div><Button variant="outline" icon="back" onClick={back}>{t('back')}</Button></> : <><p>{t('selectHint')}</p><div className="notice">{t(suggestion ? 'aiDemo' : 'uncertain')}</div><fieldset style={{ padding: 0, margin: '18px 0', border: 0 }}><legend className="sr-only">{t('category')}</legend>{Object.entries(categories).map(([key, item]) => <label className="category" key={key}><input type="radio" name="category" value={key} checked={category === key} onChange={() => setCategory(key)} /><span className="cat-icon"><Icon name={item.icon} /></span><span className="cat-text"><strong>{t(key)}</strong><small>{t(item.desc)}</small>{suggestion === key && <span className="recommend"><Icon name="check" size={13} />{t('recommended')}</span>}</span></label>)}</fieldset>{error && <div className="notice error" role="alert">{t(error)}</div>}<div className="controls"><Button variant="outline" icon="back" onClick={back}>{t('back')}</Button><Button variant="rust" icon="arrow" onClick={next}>{t('continue')}</Button></div></>}</>;
}
