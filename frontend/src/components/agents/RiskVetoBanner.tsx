import { useMissionStore } from "../../store/missionStore";

export function RiskVetoBanner() {
  const veto = useMissionStore((state) => state.riskVetoes[state.riskVetoes.length - 1]);
  if (!veto?.vetoed) {
    return (
      <section className="risk-veto-banner quiet">
        <strong>RiskSentinel</strong>
        <span>No active veto. Council remains shadow-only.</span>
      </section>
    );
  }
  return (
    <section className="risk-veto-banner active">
      <strong>RiskSentinel Veto</strong>
      <span>{veto.reason}</span>
      <small>Fallback: {veto.safety_fallback_action}</small>
    </section>
  );
}
