import { createSlice } from "@reduxjs/toolkit";

/**
 * Auth slice — UI PREVIEW ONLY for the foundation phase.
 * ---------------------------------------------------------------------------
 * There is NO real authentication backend yet (planned for Module 2: Auth &
 * RBAC). This slice stores a mock "preview" session so the role-specific app
 * shells and dashboards can be navigated during UI development.
 *
 * It is intentionally isolated: a real `authSlice` will replace this once the
 * JWT login/register endpoints exist. Nothing here performs a network call or
 * pretends to authenticate against a server.
 */

const PREVIEW_USER = {
  id: 1,
  username: "preview.user",
  email: "preview@cyberarena.local",
  full_name: "Preview User",
  role: "student",
  is_active: true,
  is_preview: true,
};

const initialState = {
  // `null` means "not authenticated". A non-null object is a preview session.
  user: PREVIEW_USER,
  status: "preview", // preview | authenticated | anonymous
  accessToken: null,
  error: null,
};

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    previewLoginAs(state, action) {
      const role = action.payload;
      state.user = { ...PREVIEW_USER, role };
      state.status = "preview";
      state.error = null;
    },
    previewLogout(state) {
      state.user = null;
      state.status = "anonymous";
      state.accessToken = null;
    },
  },
});

export const { previewLoginAs, previewLogout } = authSlice.actions;
export default authSlice.reducer;