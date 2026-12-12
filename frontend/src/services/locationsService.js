import apiClient from "./apiClient.js";

export async function validateLocation({ latitude, longitude }) {
  const response = await apiClient.post("/locations/validate/", {
    latitude,
    longitude,
  });
  return response.data;
}

export async function getHospitalDirections({ latitude, longitude, hospital_id }) {
  const response = await apiClient.post("/locations/directions/", {
    latitude,
    longitude,
    hospital_id,
  });
  return response.data;
}
