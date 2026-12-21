/**
 * FILE: src/store/index.js
 *
 * PURPOSE:
 *   Creates the Redux store and connects apiClient's session callbacks to
 *   it, so a silent token refresh (or an expired session) updates the UI.
 *
 * WHY THE WIRING LIVES HERE:
 *   apiClient must not import the store (that would create an import cycle
 *   store -> slice -> service -> apiClient -> store). Instead the store
 *   registers callbacks on apiClient.
 */
import { configureStore } from "@reduxjs/toolkit";

import authReducer, { sessionExpired, sessionRefreshed } from "./slices/authSlice";
import systemReducer from "./slices/systemSlice";
import uiReducer from "./slices/uiSlice";
import { registerSessionHandlers } from "../services/apiClient";

export function makeStore(preloadedState) {
  return configureStore({
    reducer: { auth: authReducer, system: systemReducer, ui: uiReducer },
    preloadedState,
  });
}

export const store = makeStore();

registerSessionHandlers({
  onSessionRefreshed: (data) => store.dispatch(sessionRefreshed(data.user)),
  onSessionExpired: () => store.dispatch(sessionExpired()),
});
