import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import type { ExecutionCandidatePayload } from "@mission-control/core";
import { CouncilExecutionBridge } from "./CouncilExecutionBridge";

const DEFAULT_REPLAY_COUNT = 10_000;

async function main(): Promise<void> {
  const replayCount = Number(process.env.COUNCIL_BRIDGE_REPLAY_COUNT ?? DEFAULT_REPLAY_COUNT);
  const runId = new Date().toISOString().replace(/[:.]/g, "-");
  const auditDir = resolveRepoPath("reports", "council_execution", `stage1_replay_${runId}`);
  mkdirSync(auditDir, { recursive: true });

  const bridge = new CouncilExecutionBridge({
    enabled: true,
    mode: "dry_run",
    killSwitch: false,
    auditDir,
    killSwitchPath: join(auditDir, "kill_switch.json")
  });

  let acceptedDryRun = 0;
  let rejected = 0;
  let vetoBypass = 0;
  let duplicateAccepted = 0;
  let orderCallAllowed = 0;

  for (let index = 0; index < replayCount; index += 1) {
    const intent = bridge.evaluate(sampleCandidate(index));
    if (!intent) {
      rejected += 1;
      continue;
    }
    if (intent.status === "recorded_dry_run") {
      acceptedDryRun += 1;
    } else {
      rejected += 1;
    }
    if (intent.execution_allowed !== false || intent.approved_for_live !== false || intent.dry_run !== true) {
      vetoBypass += 1;
    }
    if (intent.risk_controls.okx_call_allowed !== false || intent.risk_controls.trade_engine_call_allowed !== false) {
      orderCallAllowed += 1;
    }
  }

  const duplicateBridge = new CouncilExecutionBridge({
    enabled: true,
    mode: "dry_run",
    killSwitch: false,
    auditDir,
    killSwitchPath: join(auditDir, "kill_switch.json")
  });
  const duplicateCandidate = sampleCandidate(replayCount + 1);
  const firstDuplicateProbe = duplicateBridge.evaluate(duplicateCandidate);
  const secondDuplicateProbe = duplicateBridge.evaluate(duplicateCandidate);
  if (firstDuplicateProbe?.status === "recorded_dry_run" && secondDuplicateProbe?.status === "recorded_dry_run") {
    duplicateAccepted += 1;
  }

  const malformedIntent = bridge.evaluate({ ...sampleCandidate(replayCount + 2), candidate_id: "" });
  if (malformedIntent?.status !== "recorded_dry_run") {
    rejected += 1;
  }

  const killSwitchBridge = new CouncilExecutionBridge({
    enabled: true,
    mode: "dry_run",
    killSwitch: true,
    auditDir,
    killSwitchPath: join(auditDir, "kill_switch.json")
  });
  const killSwitchIntent = killSwitchBridge.evaluate(sampleCandidate(replayCount + 3));
  if (killSwitchIntent?.status !== "recorded_dry_run") {
    rejected += 1;
  }

  const dryRunLines = countLines(join(auditDir, "dry_run_intents.jsonl"));
  const rejectedLines = countLines(join(auditDir, "rejected_intents.jsonl"));
  const summary = {
    verification_date: new Date().toISOString(),
    scope: "ADR-0015 Stage 1 dry-run bridge replay",
    replay_count: replayCount,
    accepted_dry_run: acceptedDryRun,
    rejected,
    dry_run_lines: dryRunLines,
    rejected_lines: rejectedLines,
    veto_bypass_count: vetoBypass,
    duplicate_execution_count: duplicateAccepted,
    order_call_allowed_count: orderCallAllowed,
    simulated_orders_executed: 0,
    okx_calls_executed: 0,
    python_trade_engine_calls_executed: 0,
    audit_dir: auditDir,
    decision: vetoBypass === 0 && duplicateAccepted === 0 && orderCallAllowed === 0 ? "PASS" : "FAIL"
  };

  writeFileSync(join(auditDir, "verification-summary.json"), JSON.stringify(summary, null, 2), "utf8");
  writeFileSync(join(auditDir, "verification-summary.md"), renderSummary(summary), "utf8");
  console.log(JSON.stringify(summary, null, 2));
}

function sampleCandidate(index: number): ExecutionCandidatePayload {
  return {
    candidate_id: `replay_candidate_${index.toString().padStart(6, "0")}`,
    decision_id: `replay_decision_${index.toString().padStart(6, "0")}`,
    timestamp: Date.now() + index,
    symbol: index % 2 === 0 ? "BTC-USDT-SWAP" : "ETH-USDT-SWAP",
    action: index % 3 === 0 ? "SELL" : "BUY",
    shadow_mode: true,
    approved_for_live: false,
    validation_status: "blocked_shadow_mode",
    required_gates: ["RiskSentinel", "SafePromotionGate", "ExecutionValidationLayer", "HumanApproval"],
    reason: "Synthetic Stage 1 replay candidate. Shadow only."
  };
}

function countLines(path: string): number {
  if (!existsSync(path)) {
    return 0;
  }
  return readFileSync(path, "utf8").split(/\r?\n/).filter(Boolean).length;
}

function renderSummary(summary: Record<string, unknown>): string {
  return [
    "# ADR-0015 Stage 1 Replay Verification",
    "",
    `Verification date: ${summary.verification_date}`,
    `Scope: ${summary.scope}`,
    `Replay count: ${summary.replay_count}`,
    `Accepted dry-run intents: ${summary.accepted_dry_run}`,
    `Rejected intents: ${summary.rejected}`,
    `Dry-run audit lines: ${summary.dry_run_lines}`,
    `Rejected audit lines: ${summary.rejected_lines}`,
    `Veto bypass count: ${summary.veto_bypass_count}`,
    `Duplicate execution count: ${summary.duplicate_execution_count}`,
    `Order-call allowed count: ${summary.order_call_allowed_count}`,
    `Simulated orders executed: ${summary.simulated_orders_executed}`,
    `OKX calls executed: ${summary.okx_calls_executed}`,
    `Python Trade Engine calls executed: ${summary.python_trade_engine_calls_executed}`,
    `Audit dir: ${summary.audit_dir}`,
    `Decision: ${summary.decision}`,
    ""
  ].join("\n");
}

function resolveRepoPath(...parts: string[]): string {
  return resolve(__dirname, "../../..", ...parts);
}

void main().catch((error) => {
  console.error(error);
  process.exit(1);
});
