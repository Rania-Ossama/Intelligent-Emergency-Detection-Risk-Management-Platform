import { hospitals } from '../mocks/hospitals.js';
import { hav } from '../utils/coordinates.js';
import {
  getNearbyHospitals as apiGetNearbyHospitals,
  getHospitalDetails as apiGetHospitalDetails,
} from './hospitalsService.js';
import { getHospitalDirections as apiGetHospitalDirections } from './locationsService.js';

// map cairo and giza bounding coordinates into percentage space for illustrative previews
function mapCoordinatesToPercent(latitude, longitude) {
  const minLat = 29.94;
  const maxLat = 30.08;
  const minLon = 31.18;
  const maxLon = 31.36;
  const rawX = ((longitude - minLon) / (maxLon - minLon)) * 74 + 13;
  const rawY = ((maxLat - latitude) / (maxLat - minLat)) * 74 + 13;
  return {
    x: Math.max(10, Math.min(90, Math.round(rawX))),
    y: Math.max(12, Math.min(88, Math.round(rawY))),
  };
}

function normalizeBackendHospital(item) {
  const pos = mapCoordinatesToPercent(Number(item.latitude), Number(item.longitude));
  return {
    id: String(item.id),
    name: item.name,
    address: item.address || '',
    lat: Number(item.latitude),
    lon: Number(item.longitude),
    phone: item.phone || '',
    d: item.distance_km !== undefined ? Number(item.distance_km) : null,
    x: pos.x,
    y: pos.y,
    fromBackend: true,
  };
}

// synchronous demo lookup preserved for offline demo check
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

// live django api adapters with graceful demo fallback when offline
export async function fetchNearbyHospitals(coords, radiusKm = 50) {
  if (!coords) {
    return { hospitals: [], source: 'none', error: null };
  }
  const payload = await apiGetNearbyHospitals({
    latitude: Number(coords[0].toFixed(6)),
    longitude: Number(coords[1].toFixed(6)),
    radius_km: radiusKm,
  });
  return {
    hospitals: (payload.hospitals || []).map(normalizeBackendHospital),
    source: 'backend',
    distanceType: payload.distance_type || 'straight_line',
    error: null,
  };
}

export async function fetchHospitalById(id) {
  const localMatch = getHospitalById(id);
  if (localMatch && !/^\d+$/.test(String(id))) {
    return localMatch;
  }
  const payload = await apiGetHospitalDetails(id);
  if (!payload?.hospital) {
    return null;
  }
  return normalizeBackendHospital(payload.hospital);
}

export async function fetchHospitalRoute(coords, hospitalId) {
  if (!coords || !/^\d+$/.test(String(hospitalId))) {
    return null;
  }
  return apiGetHospitalDirections({
    latitude: Number(coords[0].toFixed(6)),
    longitude: Number(coords[1].toFixed(6)),
    hospital_id: Number(hospitalId),
  });
}
