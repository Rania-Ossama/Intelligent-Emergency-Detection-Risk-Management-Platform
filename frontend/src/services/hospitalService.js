import { hospitals } from '../mocks/hospitals.js';
import { hav } from '../utils/coordinates.js';

// Demo data only. These functions are the adapter boundary for the future hospital API.
export function getNearbyHospitals(coords) {
  if (!coords) return [];
  return hospitals.map(hospital => ({ ...hospital, d: hav(coords, hospital) })).sort((a, b) => a.d - b.d);
}
export function getHospitalById(id) {
  return hospitals.find(hospital => hospital.id === id);
}
export function realHospitalSearch(search) {
  const location = search.coords?.join(',') || search.label || '';
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`hospitals ${location}`)}`;
}
