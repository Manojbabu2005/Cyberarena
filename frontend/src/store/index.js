import { configureStore } from "@reduxjs/toolkit";
import authReducer from "./slices/authSlice";
import systemReducer from "./slices/systemSlice";
import uiReducer from "./slices/uiSlice";

export const store = configureStore({
  reducer: {
    auth: authReducer,
    system: systemReducer,
    ui: uiReducer,
  },
});
