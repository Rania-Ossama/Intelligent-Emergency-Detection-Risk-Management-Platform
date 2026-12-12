import { useEffect, useRef, useState } from 'react';

// Local audio recording and optional browser speech recognition. No upload occurs.
export default function useVoiceRecorder({ lang, onTranscript }) {
  const [phase, setPhase] = useState('idle');
  const [status, setStatus] = useState('ready');
  const [seconds, setSeconds] = useState(0);
  const [audioURL, setAudioURL] = useState(null);
  const [audioBlob, setAudioBlob] = useState(null);
  const session = useRef(null);
  const url = useRef(null);
  useEffect(() => () => {
    const current = session.current;
    session.current = null;
    if (current) {
      clearInterval(current.timer);
      try { current.recognition?.abort(); } catch { /* already ended */ }
      try { if (current.recorder?.state === 'recording') current.recorder.stop(); } catch { /* already stopped */ }
      current.stream?.getTracks().forEach(track => track.stop());
    }
    if (url.current) URL.revokeObjectURL(url.current);
    url.current = null;
  }, []);
  function clearAudio() {
    if (url.current) URL.revokeObjectURL(url.current);
    url.current = null;
    setAudioURL(null);
    setAudioBlob(null);
  }
  function cancel() {
    const current = session.current;
    session.current = null;
    if (current) {
      clearInterval(current.timer);
      try { current.recognition?.abort(); } catch { /* already ended */ }
      try { if (current.recorder?.state === 'recording') current.recorder.stop(); } catch { /* already stopped */ }
      current.stream?.getTracks().forEach(track => track.stop());
    }
    clearAudio(); setPhase('idle'); setStatus('ready'); setSeconds(0);
  }
  async function start() {
    if (session.current) return;
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) { setStatus('micError'); return; }
    clearAudio(); setSeconds(0); setPhase('starting'); setStatus('loading');
    const current = { stream: null, recorder: null, recognition: null, timer: null };
    session.current = current;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (session.current !== current) { stream.getTracks().forEach(track => track.stop()); return; }
      current.stream = stream;
      const recorder = new MediaRecorder(stream);
      current.recorder = recorder;
      const chunks = [];
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      recorder.onstop = () => {
        clearInterval(current.timer);
        stream.getTracks().forEach(track => track.stop());
        if (session.current !== current) return;
        session.current = null;
        if (chunks.length) {
          const blob = new Blob(chunks, { type: recorder.mimeType || chunks[0].type });
          url.current = URL.createObjectURL(blob);
          setAudioBlob(blob);
          setAudioURL(url.current);
        }
        setPhase('idle'); setStatus('recorded');
      };
      recorder.onerror = () => { if (session.current === current) { cancel(); setStatus('micError'); } };
      recorder.start();
      const started = Date.now();
      current.timer = setInterval(() => { if (session.current === current) setSeconds(Math.floor((Date.now() - started) / 1000)); }, 250);
      setPhase('recording'); setStatus('recording');
      const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (Recognition) {
        try {
          const recognition = new Recognition(); current.recognition = recognition;
          recognition.lang = lang === 'ar' ? 'ar-EG' : 'en-US';
          recognition.continuous = true; recognition.interimResults = false;
          recognition.onresult = event => {
            if (session.current !== current) return;
            const text = Array.from(event.results).slice(event.resultIndex).map(result => result[0].transcript).join(' ');
            if (text.trim()) onTranscript(text);
          };
          recognition.onerror = () => { if (session.current === current) setStatus('recognitionError'); };
          recognition.start();
        } catch { setStatus('recognitionError'); }
      } else { setStatus('recognitionError'); }
    } catch {
      if (session.current === current) { cancel(); setStatus('micError'); }
    }
  }
  function stop() {
    const current = session.current;
    if (!current || current.recorder?.state !== 'recording') return;
    clearInterval(current.timer);
    try { current.recognition?.stop(); } catch { /* already ended */ }
    setPhase('stopping');
    try { current.recorder.stop(); } catch { cancel(); setStatus('micError'); }
  }
  return { phase, status, seconds, audioURL, audioBlob, start, stop, cancel };
}
