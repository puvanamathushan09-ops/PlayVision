import { HealthStatusCard } from "./components/HealthStatusCard";

export function App() {
  return (
    <main className="page">
      <header className="hero">
        <span className="phase-pill">Phase 1 · Foundation</span>
        <h1>PlayVision</h1>
        <p className="subtitle">
          AI-assisted basketball video analysis platform. Frontend and backend
          foundation verified below.
        </p>
      </header>

      <HealthStatusCard />
    </main>
  );
}

export default App;
