import { parseCoords } from '../utils/coordinates.js';
import {
  submitTextEmergencyReport,
  submitVoiceEmergencyReport,
  transcribeEmergencyAudio,
  getEmergencyReport,
  listEmergencyReports,
} from './emergenciesService.js';

// synchronous keyword classifier preserved for client-side guidance and demo checks
export function classify(text) {
  const patterns = {
    fire: /\b(fire|smoke|burning|flames|explosion)\b|حريق|دخان|نار|اشتعال|حرايق|حريكه/i,
    accident: /\b(accident|crash|collision|overturned|hit by)\b|حادث|حادثة|تصادم|عربية خبطت|انقلاب/i,
    medical: /\b(chest pain|heart|unconscious|breathing|bleeding|injured|stroke|seizure|ambulance|fainted|pain)\b|إغماء|اغماء|نزيف|قلب|تنفس|مريض|إسعاف|اسعاف|تعبان|مصاب|ألم/i,
  };
  const matches = Object.keys(patterns).filter(k => patterns[k].test(text));
  return matches.length === 1 ? matches[0] : null;
}

export async function classifyEmergency(text) {
  return classify(text);
}

function buildAudioFile(audioBlob) {
  if (!audioBlob) return null;
  if (typeof File !== 'undefined' && audioBlob instanceof File) {
    return audioBlob;
  }
  const mime = audioBlob.type || 'audio/webm';
  const ext = mime.includes('wav') ? 'wav' : mime.includes('mp3') ? 'mp3' : mime.includes('ogg') ? 'ogg' : 'webm';
  return new File([audioBlob], `voice-report.${ext}`, { type: mime });
}

export async function transcribeAudioWithBackend(audioBlob, lang = '') {
  const file = buildAudioFile(audioBlob);
  if (!file) {
    return { transcript: '', warning: null };
  }
  return transcribeEmergencyAudio(file, lang);
}

export async function submitEmergencyRequest({
  category,
  text,
  audioBlob,
  locationText,
  locationSource = 'address',
  lang = '',
}) {
  const parsed = parseCoords(locationText || '');
  const latitude = parsed ? Number(parsed[0].toFixed(6)) : null;
  const longitude = parsed ? Number(parsed[1].toFixed(6)) : null;
  const normalizedSource = parsed
    ? (locationSource === 'gps' ? 'gps' : 'map')
    : 'address';
  const safeText = (text || '').trim() || `Emergency category selected: ${category}`;

  if (audioBlob) {
    return submitVoiceEmergencyReport({
      audioFile: buildAudioFile(audioBlob),
      transcript: safeText,
      latitude,
      longitude,
      address: (locationText || '').trim(),
      location_source: normalizedSource,
      language: lang,
    });
  }

  return submitTextEmergencyReport({
    description: safeText,
    latitude,
    longitude,
    address: (locationText || '').trim(),
    location_source: normalizedSource,
  });
}

export { getEmergencyReport, listEmergencyReports };
