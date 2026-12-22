/**
 * FILE: src/store/slices/authSlice.js
 *
 * PURPOSE:
 *   Holds the logged-in user and session status in Redux, and the async
 *   actions (thunks) that log in, restore a session and log out.
 *
 * STATUS VALUES:
 *   "idle"          app just started, nothing checked yet
 *   "restoring"     calling /auth/refresh with the HttpOnly cookie
 *   "authenticated" user is known
 *   "anonymous"     no valid session
 *
 * EXECUTION FLOW ON PAGE LOAD:
 *   App mounts -> dispatch(restoreSession()) -> POST /auth/refresh
 *   -> success: user + access token (token kept in apiClient memory)
 *   -> failure: anonymous (ProtectedRoute then redirects to /login)
 *
 * NOTE:
 *   The access token is deliberately NOT stored in Redux (Redux DevTools and
 *   state persistence could expose it). Only apiClient holds it.
 */
import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";

import { authService } from "../../services/authService";
import { setAccessToken } from "../../services/apiClient";

export const restoreSession = createAsyncThunk("auth/restoreSession", async (_, { rejectWithValue }) => {
  try {
    const data = await authService.refresh();
    return data.user;
  } catch (error) {
    return rejectWithValue(error);
  }
});

export const loginUser = createAsyncThunk("auth/login", async (credentials, { rejectWithValue }) => {
  try {
    const data = await authService.login(credentials);
    setAccessToken(data.access_token);
    return data.user;
  } catch (error) {
    return rejectWithValue(error);
  }
});

export const logoutUser = createAsyncThunk("auth/logout", async () => {
  try {
    await authService.logout();
  } finally {
    setAccessToken(null);
  }
});

const initialState = { user: null, status: "idle", error: null };

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    sessionRefreshed(state, action) {
      state.user = action.payload;
      state.status = "authenticated";
    },
    sessionExpired(state) {
      state.user = null;
      state.status = "anonymous";
      state.error = null;
    },
    clearAuthError(state) {
      state.error = null;
    },
    /** Profile edits (name, avatar) refresh the header without a new /auth/me call. */
    userUpdated(state, action) {
      if (state.user) state.user = { ...state.user, ...action.payload };
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(restoreSession.pending, (state) => {
        state.status = "restoring";
      })
      .addCase(restoreSession.fulfilled, (state, action) => {
        state.user = action.payload;
        state.status = "authenticated";
      })
      .addCase(restoreSession.rejected, (state) => {
        state.user = null;
        state.status = "anonymous";
      })
      .addCase(loginUser.pending, (state) => {
        state.error = null;
      })
      .addCase(loginUser.fulfilled, (state, action) => {
        state.user = action.payload;
        state.status = "authenticated";
        state.error = null;
      })
      .addCase(loginUser.rejected, (state, action) => {
        state.error = action.payload || { message: "Login failed." };
      })
      .addCase(logoutUser.fulfilled, (state) => {
        state.user = null;
        state.status = "anonymous";
      })
      .addCase(logoutUser.rejected, (state) => {
        state.user = null;
        state.status = "anonymous";
      });
  },
});

export const { sessionRefreshed, sessionExpired, clearAuthError, userUpdated } = authSlice.actions;

export const selectUser = (state) => state.auth.user;
export const selectAuthStatus = (state) => state.auth.status;
export const selectHasRole = (role) => (state) => Boolean(state.auth.user?.roles?.includes(role));

export default authSlice.reducer;
