import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createEvent, validateEvent, type ExecutionCandidatePayload } from "@mission-control/core";
import { CouncilExecutionBridge } from "./CouncilExecutionBridge";

async function main(): Promise<void> {
  disabledBridgeCreatesNoIntent();
  dryRunIntentIsAuditableAndBlocked();
  killSwitchRejectsCandidate();
  duplicateCandidateIsRejectedIdempotently();
  malformedCandidateIsRejectedSafely();
  console.log("Council execution bridge self-test passed.");
}

function disabledBridgeCreatesNoIntent(): void {
  const dir = tempDir();
  const bridge = new CouncilExecutionBridge({
    enabled: false,
    mode: "disabled",
    killSwitch: false,
    auditDir: dir,
    killSwitchPath: join(dir, "kill_switch.json")
  });
  assert.equal(bridge.evaluate(sampleCandidate()), undefined);
  cleanup(dir);
}

function dryRunIntentIsAuditableAndBlocked(): void {
  const dir = tempDir();
  const bridge = new CouncilExecutionBridge({
    enabled: true,
    mode: "dry_run",
    killSwitch: false,
    auditDir: dir,
    killSwitchPath: join(dir, "kill_switch.json")
  });
  const intent = bridge.evaluate(sampleCandidate());
  assert.ok(intent);
  assert.equal(intent.status, "recorded_dry_run");
  assert.equal(intent.execution_allowed, false);
  assert.equal(intent.approved_for_live, false);
  assert.equal(intent.risk_controls.okx_call_allowed, false);
  assert.equal(intent.risk_controls.trade_engine_call_allowed, false);
  assert.equal(validateEvent(createEvent("EXECUTION_INTENT", "council_execution_bridge", intent)).ok, true);
  const audit = readFileSync(join(dir, "dry_run_intents.jsonl"), "utf8");
  assert.match(audit, /"execution_allowed":false/);
  cleanup(dir);
}

function killSwitchRejectsCandidate(): void {
  const dir = tempDir();
  const killSwitchPath = join(dir, "kill_switch.json");
  writeFileSync(killSwitchPath, JSON.stringify({ enabled: true, reason: "test" }), "utf8");
  const bridge = new CouncilExecutionBridge({
    enabled: true,
    mode: "dry_run",
    killSwitch: false,
    auditDir: dir,
    killSwitchPath
  });
  const intent = bridge.evaluate(sampleCandidate());
  assert.equal(intent?.status, "blocked_kill_switch");
  assert.equal(intent?.execution_allowed, false);
  const audit = readFileSync(join(dir, "rejected_intents.jsonl"), "utf8");
  assert.match(audit, /blocked_kill_switch/);
  cleanup(dir);
}

function duplicateCandidateIsRejectedIdempotently(): void {
  const dir = tempDir();
  const bridge = new CouncilExecutionBridge({
    enabled: true,
    mode: "dry_run",
    killSwitch: false,
    auditDir: dir,
    killSwitchPath: join(dir, "kill_switch.json")
  });
  assert.equal(bridge.evaluate(sampleCandidate())?.status, "recorded_dry_run");
  const duplicate = bridge.evaluate(sampleCandidate());
  assert.equal(duplicate?.status, "blocked_duplicate_candidate");
  assert.equal(duplicate?.execution_allowed, false);
  cleanup(dir);
}

function malformedCandidateIsRejectedSafely(): void {
  const dir = tempDir();
  const bridge = new CouncilExecutionBridge({
    enabled: true,
    mode: "dry_run",
    killSwitch: false,
    auditDir: dir,
    killSwitchPath: join(dir, "kill_switch.json")
  });
  const badCandidate = { ...sampleCandidate(), candidate_id: "" };
  const intent = bridge.evaluate(badCandidate);
  assert.equal(intent?.status, "blocked_invalid_candidate");
  assert.equal(validateEvent(createEvent("EXECUTION_INTENT", "council_execution_bridge", intent)).ok, true);
  cleanup(dir);
}

function sampleCandidate(): ExecutionCandidatePayload {
  return {
    candidate_id: "candidate_1",
    decision_id: "decision_1",
    timestamp: Date.now(),
    symbol: "BTC-USDT-SWAP",
    action: "BUY",
    shadow_mode: true,
    approved_for_live: false,
    validation_status: "blocked_shadow_mode",
    required_gates: ["RiskSentinel", "SafePromotionGate", "ExecutionValidationLayer", "HumanApproval"],
    reason: "Shadow execution candidate only."
  };
}

function tempDir(): string {
  return mkdtempSync(join(tmpdir(), "council-bridge-"));
}

function cleanup(dir: string): void {
  rmSync(dir, { recursive: true, force: true });
}

void main().catch((error) => {
  console.error(error);
  process.exit(1);
});
