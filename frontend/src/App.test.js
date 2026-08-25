import { render, screen } from "@testing-library/react";
import App from "./App";

// Smoke test only: App.js makes network calls (token + calls list) on
// mount/click, which aren't mocked here. This just confirms the page
// renders its static content without throwing.
test("renders the call-start button", () => {
  render(<App />);
  expect(screen.getByText(/start demo call/i)).toBeInTheDocument();
});
