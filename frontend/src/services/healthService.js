/**
 * FILE: src/services/healthService.js
 *
 * PURPOSE:
 *   Reads the backend liveness/readiness probes for the header status pill.
 */
import apiClient from "./apiClient";

/** A proxy or another program on the port may answer 200 with a web page. That is not our API. */
function payload({ data }) {
  if (!data?.data) throw { code: "unexpected_response", message: "The server's answer is not from the CyberArena API." };
  return data.data;
}

export async function fetchApiHealth() {
  return payload(await apiClient.get("/health"));
}

export async function fetchDatabaseHealth() {
  return payload(await apiClient.get("/health/db"));
}
