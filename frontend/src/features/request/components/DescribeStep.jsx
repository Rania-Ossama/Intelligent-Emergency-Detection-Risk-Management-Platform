import { useEffect, useRef, useState } from 'react';
import { useWaypoint } from '../../../context/waypointContext';
import Icon from '../../../components/common/Icon';
import Button from '../../../components/common/Button';
import useVoiceRecorder from '../hooks/useVoiceRecorder';

function formatTime(seconds) {
  return `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
}

export default function DescribeStep({ text, setText, setAudioBlob, analyze, busy, error }) {
  const { t, lang } = useWaypoint();
  const [mode, setMode] = useState('text');
  const textTab = useRef(null);
  const voiceTab = useRef(null);
  const voice = useVoiceRecorder({
    lang,
    onTranscript: transcript => setText(previous => `${previous} ${transcript}`.trim()),
  });

  useEffect(() => {
    setAudioBlob?.(voice.audioBlob || null);
  }, [voice.audioBlob, setAudioBlob]);

  function changeMode(next) {
    if (next !== mode) {
      voice.cancel();
      setMode(next);
    }
  }

  function keyDown(e) {
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return;
    e.preventDefault();
    const next = e.key === 'Home' ? 'text' : e.key === 'End' ? 'voice' : mode === 'text' ? 'voice' : 'text';
    changeMode(next);
    (next === 'text' ? textTab : voiceTab).current?.focus();
  }

  function handleContinue(skip) {
    if (voice.phase === 'recording') {
      voice.stop();
    }
    analyze(skip);
  }

  const recording = voice.phase === 'recording';

  return (
    <>
      <h2>{t('what')}</h2>
      <p>{t('whatHint')}</p>
      <div className="tabs" role="tablist" aria-label={t('description')} onKeyDown={keyDown}>
        <button
          ref={textTab}
          type="button"
          id="tab-text"
          role="tab"
          aria-selected={mode === 'text'}
          aria-controls="input-panel"
          tabIndex={mode === 'text' ? 0 : -1}
          onClick={() => changeMode('text')}
        >
          <Icon name="text" size={19} />
          {t('text')}
        </button>
        <button
          ref={voiceTab}
          type="button"
          id="tab-voice"
          role="tab"
          aria-selected={mode === 'voice'}
          aria-controls="input-panel"
          tabIndex={mode === 'voice' ? 0 : -1}
          onClick={() => changeMode('voice')}
        >
          <Icon name="mic" size={19} />
          {t('voice')}
        </button>
      </div>
      <div id="input-panel" role="tabpanel" aria-labelledby={`tab-${mode}`}>
        {mode === 'voice' && (
          <div className="voice-box">
            <p>{t('voiceHint')}</p>
            <button
              type="button"
              className={`mic ${recording ? 'recording' : ''}`}
              onClick={recording ? voice.stop : voice.start}
              disabled={['starting', 'stopping'].includes(voice.phase)}
              aria-label={t(recording ? 'stop' : 'record')}
            >
              <Icon name={recording ? 'stop' : 'mic'} size={32} />
            </button>
            <div className="timer">{formatTime(voice.seconds)}</div>
            <div className="status" role="status">{t(voice.status)}</div>
            {voice.audioURL && (
              <>
                <audio controls src={voice.audioURL} />
                <br />
                <button type="button" className="link-btn" onClick={voice.start}>
                  {t('retry')}
                </button>
              </>
            )}
          </div>
        )}
        <div className="field">
          <label htmlFor="desc">{t(mode === 'text' ? 'description' : 'transcription')}</label>
          <textarea
            id="desc"
            value={text}
            onChange={e => setText(e.target.value)}
            placeholder={t(mode === 'text' ? 'placeholder' : 'transPlaceholder')}
          />
        </div>
        {mode === 'voice' && <p className="muted">{t('privacy')}</p>}
      </div>
      {error && <div className="notice error" role="alert">{t(error)}</div>}
      <div className="controls">
        <button type="button" className="link-btn" disabled={busy} onClick={() => handleContinue(true)}>
          {t('skipAI')}
        </button>
        <Button variant="rust" icon="arrow" disabled={busy} onClick={() => handleContinue(false)}>
          {t(busy ? 'processing' : 'analyze')}
        </Button>
      </div>
    </>
  );
}
