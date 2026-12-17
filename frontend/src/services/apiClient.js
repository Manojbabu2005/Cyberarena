import axios from "axios";

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 10000,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const normalized = {
      status: error.response?.status ?? null,
      code: error.response?.data?.error?.code || "network_error",
      message:
        error.response?.data?.error?.message ||
        error.message ||
        "Unable to reach CyberArena API.",
      raw: error.response?.data ?? null,
    };
    return Promise.reject(normalized);
  }
);

export default apiClient;
