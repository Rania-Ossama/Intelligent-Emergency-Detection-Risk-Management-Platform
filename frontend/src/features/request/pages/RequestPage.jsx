import { useEffect, useRef, useState } from 'react';
import { useWaypoint } from '../../../context/waypointContext';
import PageHeading from '../../../components/common/PageHeading';
import RequestProgress from '../components/RequestProgress';
import EmergencySidebar from '../components/EmergencySidebar';
import DescribeStep from '../components/DescribeStep';
import CategoryStep from '../components/CategoryStep';
import LocationStep from '../components/LocationStep';
import ResultStep from '../components/ResultStep';
import { classifyEmergency } from '../../../services/emergencyService';
export default function RequestPage() {
  const { t } = useWaypoint();
  const [step, setStep] = useState(1);
  const [text, setText] = useState('');
  const [suggestion, setSuggestion] = useState(null);
  const [category, setCategory] = useState(null);
  const [location, setLocation] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const token = useRef(0);
  const panel = useRef(null);
  useEffect(() => () => { token.current += 1; }, []);
  useEffect(() => { panel.current?.focus({ preventScroll: true }); }, [step]);
  function go(next) { setError(''); setStep(next); }
  function back() { token.current += 1; setBusy(false); go(Math.max(1, step - 1)); }
  async function analyze(skip) {
    if (!skip && !text.trim()) { setError('noText'); return; }
    setSuggestion(null); setCategory(null); go(2);
    if (skip) return;
    const id = ++token.current;
    setBusy(true);
    try {
      const result = await classifyEmergency(text);
      if (id !== token.current) return;
      setSuggestion(result); setCategory(result);
    } catch {
      if (id === token.current) { setSuggestion(null); setCategory(null); }
    } finally { if (id === token.current) setBusy(false); }
  }
  function restart() {
    token.current += 1; setText(''); setSuggestion(null); setCategory(null); setLocation(''); setBusy(false); go(1);
  }
  return <section className="page"><PageHeading title="reqHead" subtitle="reqSub" section="request" /><div className="request-layout"><div><RequestProgress step={step} /><div className="surface" ref={panel} tabIndex={-1} aria-label={t(['describe', 'category', 'location', 'finish'][step - 1])}>
    {step === 1 && <DescribeStep text={text} setText={setText} analyze={analyze} error={error} busy={busy} />}
    {step === 2 && <CategoryStep category={category} setCategory={value => { setCategory(value); setError(''); }} suggestion={suggestion} busy={busy} error={error} back={back} next={() => category ? go(3) : setError('pick')} />}
    {step === 3 && <LocationStep category={category} location={location} setLocation={value => { setLocation(value); setError(''); }} error={error} back={back} submit={() => location.trim() ? go(4) : setError('locationRequired')} />}
    {step === 4 && <ResultStep category={category} location={location} restart={restart} />}
  </div></div><EmergencySidebar /></div></section>;
}
