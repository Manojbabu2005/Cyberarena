/**
 * FILE: src/store/slices/uiSlice.js
 * PURPOSE: Redux state of the frame around the pages: sidebar open or collapsed, toasts.
 * CONCEPT: `prepare` builds the payload (adds the id) so the reducer stays pure.
 * USED BY: components/layout/AppHeader.jsx, components/layout/AppLayout.jsx, components/layout/Sidebar.jsx, components/ui/ToastContainer.jsx and 9 more.
 */
import { createSlice } from "@reduxjs/toolkit";

let nextToastId = 1;

const uiSlice = createSlice({
  name: "ui",
  initialState: {
    sidebarCollapsed: false,
    mobileSidebarOpen: false,
    toasts: [],
  },
  reducers: {
    toggleSidebarCollapsed(state) {
      state.sidebarCollapsed = !state.sidebarCollapsed;
    },
    setMobileSidebarOpen(state, action) {
      state.mobileSidebarOpen = Boolean(action.payload);
    },
    pushToast: {
      reducer(state, action) {
        state.toasts.push(action.payload);
      },
      prepare({ title, message, variant = "info" }) {
        return {
          payload: {
            id: nextToastId++,
            title,
            message,
            variant,
          },
        };
      },
    },
    dismissToast(state, action) {
      state.toasts = state.toasts.filter((t) => t.id !== action.payload);
    },
  },
});

export const {
  toggleSidebarCollapsed,
  setMobileSidebarOpen,
  pushToast,
  dismissToast,
} = uiSlice.actions;

export default uiSlice.reducer;
