import { useEffect, useRef, useState } from 'react';

// Browser permission is requested only when the user presses the location button.
export default function useGeolocation() {
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);
  const token = useRef(0);
  useEffect(() => () => { token.current += 1; }, []);
  function cancel() {
    token.current += 1;
    setBusy(false);
    setStatus('');
  }
  function locate(onSuccess) {
    const id = ++token.current;
    if (!navigator.geolocation) { setStatus('gpsUnsupported'); return; }
    setBusy(true); setStatus('gpsWorking');
    navigator.geolocation.getCurrentPosition(position => {
      if (id !== token.current) return;
      const coords = [position.coords.latitude, position.coords.longitude];
      setBusy(false); setStatus('locationSet');
      onSuccess(coords);
    }, () => {
      if (id !== token.current) return;
      setBusy(false); setStatus('gpsError');
    }, { timeout: 12000, maximumAge: 0, enableHighAccuracy: false });
  }
  return { locate, cancel, status, busy };
}
