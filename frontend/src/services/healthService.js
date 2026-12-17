import apiClient from "./apiClient";

export async function fetchApiHealth() {
  const { data } = await apiClient.get("/health");
  return data;
}

export async function fetchDatabaseHealth() {
  const { data } = await apiClient.get("/health/db");
  return data;
}
