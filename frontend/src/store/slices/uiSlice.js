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
