import { useEffect, useRef, useState } from 'react';
import { useWaypoint } from '../../../context/waypointContext';
import PageHeading from '../../../components/common/PageHeading';
import RequestProgress from '../components/RequestProgress';
import EmergencySidebar from '../components/EmergencySidebar';
import DescribeStep from '../components/DescribeStep';
import CategoryStep from '../components/CategoryStep';
import LocationStep from '../components/LocationStep';
import ResultStep from '../components/ResultStep';
import {
  classifyEmergency,
  submitEmergencyRequest,
  transcribeAudioWithBackend,
} from '../../../services/emergencyService';

export default function RequestPage() {
  const { t, lang } = useWaypoint();
  const [step, setStep] = useState(1);
  const [text, setText] = useState('');
  const [audioBlob, setAudioBlob] = useState(null);
  const [suggestion, setSuggestion] = useState(null);
  const [category, setCategory] = useState(null);
  const [location, setLocation] = useState('');
  const [locationSource, setLocationSource] = useState('address');
  const [submittedReport, setSubmittedReport] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const token = useRef(0);
  const panel = useRef(null);

  useEffect(() => () => { token.current += 1; }, []);
  useEffect(() => { panel.current?.focus({ preventScroll: true }); }, [step]);

  function go(next) {
    setError('');
    setStep(next);
  }

  function back() {
    token.current += 1;
    setBusy(false);
    setSubmitting(false);
    go(Math.max(1, step - 1));
  }

  async function analyze(skip) {
    if (!skip && !text.trim() && !audioBlob) {
      setError('noText');
      return;
    }
    setSuggestion(null);
    setCategory(null);
    go(2);
    if (skip) return;

    const id = ++token.current;
    setBusy(true);
    try {
      let currentText = text.trim();
      if (!currentText && audioBlob) {
        try {
          const stt = await transcribeAudioWithBackend(audioBlob, lang);
          if (id !== token.current) return;
          if (stt?.transcript) {
            currentText = stt.transcript.trim();
            setText(currentText);
          }
        } catch {
          // continue cleanly if local stt engine is not installed
        }
      }

      const result = currentText ? await classifyEmergency(currentText) : null;
      if (id !== token.current) return;
      setSuggestion(result);
      setCategory(result);
    } catch {
      if (id === token.current) {
        setSuggestion(null);
        setCategory(null);
      }
    } finally {
      if (id === token.current) {
        setBusy(false);
      }
    }
  }

  async function handleSubmit() {
    if (!location.trim()) {
      setError('locationRequired');
      return;
    }

    const id = ++token.current;
    setSubmitting(true);
    setError('');
    try {
      const response = await submitEmergencyRequest({
        category,
        text,
        audioBlob,
        locationText: location,
        locationSource,
        lang,
      });
      if (id !== token.current) return;
      setSubmittedReport(response?.report || null);
      go(4);
    } catch {
      if (id === token.current) {
        setError('submitError');
      }
    } finally {
      if (id === token.current) {
        setSubmitting(false);
      }
    }
  }

  function restart() {
    token.current += 1;
    setText('');
    setAudioBlob(null);
    setSuggestion(null);
    setCategory(null);
    setLocation('');
    setLocationSource('address');
    setSubmittedReport(null);
    setBusy(false);
    setSubmitting(false);
    go(1);
  }

  return (
    <section className="page">
      <PageHeading title="reqHead" subtitle="reqSub" section="request" />
      <div className="request-layout">
        <div>
          <RequestProgress step={step} />
          <div
            className="surface"
            ref={panel}
            tabIndex={-1}
            aria-label={t(['describe', 'category', 'location', 'finish'][step - 1])}
          >
            {step === 1 && (
              <DescribeStep
                text={text}
                setText={setText}
                setAudioBlob={setAudioBlob}
                analyze={analyze}
                error={error}
                busy={busy}
              />
            )}
            {step === 2 && (
              <CategoryStep
                category={category}
                setCategory={(value) => { setCategory(value); setError(''); }}
                suggestion={suggestion}
                busy={busy}
                error={error}
                back={back}
                next={() => (category ? go(3) : setError('pick'))}
              />
            )}
            {step === 3 && (
              <LocationStep
                category={category}
                location={location}
                setLocation={(value) => { setLocation(value); setError(''); }}
                setLocationSource={setLocationSource}
                error={error}
                submitting={submitting}
                back={back}
                submit={handleSubmit}
              />
            )}
            {step === 4 && (
              <ResultStep
                category={category}
                location={location}
                submittedReport={submittedReport}
                restart={restart}
              />
            )}
          </div>
        </div>
        <EmergencySidebar />
      </div>
    </section>
  );
}
