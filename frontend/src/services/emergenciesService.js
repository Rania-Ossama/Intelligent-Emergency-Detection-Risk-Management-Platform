import apiClient from "./apiClient.js";

export async function submitTextEmergencyReport({
  description,
  latitude = null,
  longitude = null,
  address = "",
  location_source = "unknown",
}) {
  const payload = {
    input_method: "text",
    description,
    address,
    location_source,
  };
  if (latitude !== null && longitude !== null) {
    payload.latitude = latitude;
    payload.longitude = longitude;
  }
  const response = await apiClient.post("/emergencies/reports/", payload);
  return response.data;
}

export async function submitVoiceEmergencyReport({
  audioFile,
  transcript = "",
  latitude = null,
  longitude = null,
  address = "",
  location_source = "unknown",
  language = "",
}) {
  const formData = new FormData();
  formData.append("input_method", "voice");
  if (audioFile) {
    formData.append("audio_file", audioFile);
  }
  if (transcript) {
    formData.append("transcript", transcript);
  }
  if (latitude !== null && longitude !== null) {
    formData.append("latitude", String(latitude));
    formData.append("longitude", String(longitude));
  }
  if (address) {
    formData.append("address", address);
  }
  formData.append("location_source", location_source);
  if (language) {
    formData.append("language", language);
  }

  const response = await apiClient.post("/emergencies/reports/", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function listEmergencyReports(filters = {}) {
  const response = await apiClient.get("/emergencies/reports/", { params: filters });
  return response.data;
}

export async function getEmergencyReport(publicId) {
  const response = await apiClient.get(`/emergencies/reports/${publicId}/`);
  return response.data;
}

export async function updateEmergencyStatus(publicId, { status, message = "", actor_type = "system" }) {
  const response = await apiClient.patch(`/emergencies/reports/${publicId}/status/`, {
    status,
    message,
    actor_type,
  });
  return response.data;
}

export async function transcribeEmergencyAudio(audioFile, language = "") {
  const formData = new FormData();
  formData.append("audio_file", audioFile);
  if (language) {
    formData.append("language", language);
  }

  const response = await apiClient.post("/emergencies/transcribe/", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}
