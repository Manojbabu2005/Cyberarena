/**
 * FILE: src/main.jsx
 * PURPOSE: Entry point: puts the app into <div id="root"> of index.html.
 * ORDER: Redux store (Provider) -> router (BrowserRouter) -> App. StrictMode runs
 * effects twice in development to reveal missing cleanup; not in production.
 */
import React from "react";
import ReactDOM from "react-dom/client";
import { Provider } from "react-redux";
import { BrowserRouter } from "react-router-dom";

import { store } from "./store";
import App from "./App";
import { ToastContainer } from "./components/ui";

import "./styles/tokens.css";
import "./styles/global.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <Provider store={store}>
      <BrowserRouter>
        <App />
        <ToastContainer />
      </BrowserRouter>
    </Provider>
  </React.StrictMode>
);