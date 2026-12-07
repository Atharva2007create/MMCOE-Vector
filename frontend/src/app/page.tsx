import { BackendHealth } from "../components/backend-health";

export default function Page() {
  return (
    <main className="mx-auto max-w-2xl px-6 py-16 text-neutral-900">
      <p className="text-sm text-neutral-600">Phase 0 · Local development</p>
      <h1 className="mt-2 text-4xl font-semibold">MMCOE Vector</h1>
      <p className="mt-4">
        Chatbot functionality is planned for a later phase.
      </p>
      <BackendHealth />
    </main>
  );
}
