import apiClient from "./apiClient.js";

export async function getNearbyHospitals({ latitude, longitude, radius_km = 5 }) {
  const response = await apiClient.post("/hospitals/nearby/", {
    latitude,
    longitude,
    radius_km,
  });
  return response.data;
}

export async function getHospitalDetails(hospitalId) {
  const response = await apiClient.get(`/hospitals/${hospitalId}/`);
  return response.data;
}
