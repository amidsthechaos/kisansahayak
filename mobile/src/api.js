// mobile/src/api.js
import axios from "axios";

// Configure your backend base URL here (use ngrok / local network IP when testing on device)
const API_BASE = process.env.EXPO_PUBLIC_API_URL || "http://10.0.2.2:8000"; // Android emulator default -> backend running on host

// Chat query
export async function queryChat(userId, message, chatId = null, language = "hi-IN") {
  const resp = await axios.post(`${API_BASE}/chat/query`, {
    user_id: userId,
    chat_id: chatId,
    message,
    language
  });
  return resp.data;
}

// Upload audio for transcription
export async function uploadAudioForTranscription(fileUri, fileName = "audio.wav", userId = "demo") {
  const formData = new FormData();
  // fileUri: local file URI from expo FileSystem/Recording
  formData.append("file", {
    uri: fileUri,
    name: fileName,
    type: "audio/wav"
  });
  formData.append("user_id", userId);

  const resp = await axios.post(`${API_BASE}/voice/transcribe`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 120000
  });
  return resp.data;
}

// Fetch prices relevant for user
export async function fetchPricesForUser(userId) {
  const resp = await axios.get(`${API_BASE}/prices/for_user`, { params: { user_id: userId }});
  return resp.data;
}

// Save user profile (supabase backend endpoint expected)
export async function saveUserProfile(userId, profile) {
  const resp = await axios.post(`${API_BASE}/users/profile`, { user_id: userId, profile });
  return resp.data;
}
