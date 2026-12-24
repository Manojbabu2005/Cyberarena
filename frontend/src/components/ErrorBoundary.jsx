/**
 * FILE: src/components/ErrorBoundary.jsx
 *
 * PURPOSE:
 *   Catches an error thrown while a page renders and shows a message with a
 *   way out. Without it React removes the whole app and leaves a white page.
 *
 * NOTES:
 *   * `resetKey` (the URL) clears the error when the user moves to another page.
 *   * Failed API calls do not end up here; pages show those themselves.
 *   * Also covers a page file that cannot be loaded, e.g. after an update of
 *     the site while the tab was open. Reloading fixes that.
 */
import { Component } from "react";
import { TriangleAlert } from "lucide-react";

import { Button } from "./ui";

export class ErrorBoundary extends Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidUpdate(previous) {
    if (this.state.failed && previous.resetKey !== this.props.resetKey) this.setState({ failed: false });
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="ca-forbidden" role="alert">
        <TriangleAlert size={36} aria-hidden="true" />
        <h1>Something went wrong</h1>
        <p>This page could not be shown. Your saved progress is not affected.</p>
        <Button onClick={() => window.location.reload()}>Reload the page</Button>
      </div>
    );
  }
}
