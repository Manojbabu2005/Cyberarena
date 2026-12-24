/**
 * FILE: src/store/slices/systemSlice.js
 * PURPOSE: Redux state about the server itself: is the API reachable, is its database up.
 * FLOW: checkBackendConnectivity() -> healthService -> pending/fulfilled/rejected.
 * USED BY: components/BackendStatus.jsx, store/index.js.
 */
import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { fetchApiHealth } from "../../services/healthService";

export const checkBackendConnectivity = createAsyncThunk(
  "system/checkBackendConnectivity",
  async (_, { rejectWithValue }) => {
    try {
      return await fetchApiHealth();
    } catch (err) {
      return rejectWithValue(err);
    }
  }
);

const initialState = {
  apiReachable: false,
  status: "idle", // idle | loading | succeeded | failed
  service: null,
  environment: null,
  version: null,
  database: {
    connected: false,
    status: "unknown",
    dialect: null,
    message: "Not checked yet",
  },
  lastCheckedAt: null,
  error: null,
};

const systemSlice = createSlice({
  name: "system",
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(checkBackendConnectivity.pending, (state) => {
        state.status = "loading";
        state.error = null;
      })
      .addCase(checkBackendConnectivity.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.apiReachable = true;
        state.service = action.payload.service;
        state.environment = action.payload.environment;
        state.version = action.payload.version;
        state.database = action.payload.database || initialState.database;
        state.lastCheckedAt = action.payload.timestamp;
        state.error = null;
      })
      .addCase(checkBackendConnectivity.rejected, (state, action) => {
        state.status = "failed";
        state.apiReachable = false;
        state.database = {
          connected: false,
          status: "unavailable",
          dialect: null,
          message: "Backend API unreachable",
        };
        state.lastCheckedAt = new Date().toISOString();
        state.error = action.payload?.message || "Failed to connect to backend API";
      });
  },
});

export default systemSlice.reducer;
