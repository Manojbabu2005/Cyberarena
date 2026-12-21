/**
 * FILE: src/services/healthService.js
 *
 * PURPOSE:
 *   Reads the backend liveness/readiness probes for the header status pill.
 */
import apiClient from "./apiClient";

export async function fetchApiHealth() {
  const { data } = await apiClient.get("/health");
  return data.data;
}

export async function fetchDatabaseHealth() {
  const { data } = await apiClient.get("/health/db");
  return data.data;
}
