import { existsSync, mkdirSync, readFileSync, appendFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import type {
  ExecutionCandidatePayload,
  ExecutionGateResult,
  ExecutionIntentPayload
} from "@mission-control/core";

export interface CouncilExecutionBridgeConfig {
  enabled: boolean;
  mode: "disabled" | "dry_run";
  killSwitch: boolean;
  auditDir: string;
  killSwitchPath: string;
}

export class CouncilExecutionBridge {
  private readonly seenCandidateIds = new Set<string>();

  constructor(private readonly config: CouncilExecutionBridgeConfig = loadCouncilExecutionBridgeConfig()) {}

  evaluate(candidate: ExecutionCandidatePayload): ExecutionIntentPayload | undefined {
    if (!this.config.enabled) {
      return undefined;
    }
    const createdAt = new Date().toISOString();
    const killSwitchActive = this.config.killSwitch || this.fileKillSwitchActive();
    const gates = this.evaluateGates(candidate, killSwitchActive);
    const blockedGate = gates.find((gate) => !gate.passed);
    const status = blockedGate ? statusForGate(blockedGate.gate) : "recorded_dry_run";
    const rejectionReason = blockedGate?.reason ?? null;
    const intent = this.createIntent(candidate, createdAt, status, rejectionReason, gates, killSwitchActive);

    if (status !== "blocked_duplicate_candidate") {
      this.seenCandidateIds.add(candidate.candidate_id);
    }

    this.writeAudit(intent);
    return intent;
  }

  private evaluateGates(candidate: ExecutionCandidatePayload, killSwitchActive: boolean): ExecutionGateResult[] {
    return [
      gate("BridgeEnabled", this.config.enabled, "COUNCIL_EXECUTION_BRIDGE_ENABLED must be true for Stage 1 dry-run recording."),
      gate("Stage1DryRunMode", this.config.mode === "dry_run", "Only COUNCIL_EXECUTION_MODE=dry_run is allowed in Stage 1."),
      gate("KillSwitch", !killSwitchActive, "Council execution kill switch is active."),
      gate("CandidateShape", isCandidateShapeValid(candidate), "Execution candidate payload is malformed."),
      gate("ShadowCandidateOnly", candidate.shadow_mode === true, "Stage 1 only accepts shadow candidates."),
      gate("NotLiveApproved", candidate.approved_for_live === false, "Stage 1 rejects live-approved candidates; none should exist."),
      gate("CandidateIsExecutionCandidate", candidate.validation_status === "blocked_shadow_mode", "Only blocked shadow candidates may become dry-run intents."),
      gate("SupportedAction", candidate.action === "BUY" || candidate.action === "SELL", "Only BUY or SELL candidates can be represented as dry-run intents."),
      gate("NotDuplicate", !this.seenCandidateIds.has(candidate.candidate_id), "Duplicate candidate id ignored idempotently."),
      gate("NoOrderCalls", true, "Stage 1 bridge does not call OKX or Python Trade Engine.")
    ];
  }

  private createIntent(
    candidate: ExecutionCandidatePayload,
    createdAt: string,
    status: ExecutionIntentPayload["status"],
    rejectionReason: string | null,
    gateResults: ExecutionGateResult[],
    killSwitchActive: boolean
  ): ExecutionIntentPayload {
    const auditPath = this.auditPath(status);
    const candidateKey = stableId(candidate.candidate_id) || `invalid_${candidate.timestamp || Date.now()}`;
    return {
      intent_id: `dry_intent_${candidateKey}`,
      candidate_id: candidate.candidate_id || candidateKey,
      decision_id: candidate.decision_id,
      created_at: createdAt,
      candidate_timestamp: candidate.timestamp,
      stage: "stage_1_dry_run",
      mode: "dry_run",
      symbol: candidate.symbol,
      action: candidate.action,
      dry_run: true,
      execution_allowed: false,
      approved_for_live: false,
      status,
      rejection_reason: rejectionReason,
      idempotency_key: `stage1:${candidateKey}`,
      audit_path: auditPath,
      gate_results: gateResults,
      source_candidate: {
        validation_status: candidate.validation_status,
        shadow_mode: true,
        approved_for_live: false,
        reason: candidate.reason
      },
      risk_controls: {
        bridge_enabled: this.config.enabled,
        kill_switch_active: killSwitchActive,
        human_approval_required: true,
        okx_call_allowed: false,
        trade_engine_call_allowed: false
      }
    };
  }

  private writeAudit(intent: ExecutionIntentPayload): void {
    const auditPath = intent.audit_path;
    mkdirSync(dirname(auditPath), { recursive: true });
    appendFileSync(auditPath, `${JSON.stringify(intent)}\n`, { encoding: "utf8" });
  }

  private auditPath(status: ExecutionIntentPayload["status"]): string {
    let fileName = "rejected_intents.jsonl";
    if (status === "recorded_dry_run") {
      fileName = "dry_run_intents.jsonl";
    }
    return resolvePath(this.config.auditDir, fileName);
  }

  private fileKillSwitchActive(): boolean {
    const path = resolvePath(this.config.killSwitchPath);
    if (!existsSync(path)) {
      return false;
    }
    try {
      const parsed = JSON.parse(readFileSync(path, "utf8")) as { enabled?: unknown };
      return parsed.enabled === true;
    } catch {
      return true;
    }
  }
}

export function loadCouncilExecutionBridgeConfig(): CouncilExecutionBridgeConfig {
  return {
    enabled: process.env.COUNCIL_EXECUTION_BRIDGE_ENABLED === "true",
    mode: parseMode(process.env.COUNCIL_EXECUTION_MODE),
    killSwitch: process.env.COUNCIL_EXECUTION_KILL_SWITCH === "true",
    auditDir: process.env.COUNCIL_EXECUTION_AUDIT_DIR ?? "reports/council_execution",
    killSwitchPath: process.env.COUNCIL_EXECUTION_KILL_SWITCH_PATH ?? "runtime/council_execution_kill_switch.json"
  };
}

function parseMode(value: string | undefined): CouncilExecutionBridgeConfig["mode"] {
  if (value === "dry_run") {
    return value;
  }
  return "disabled";
}

function isCandidateShapeValid(candidate: ExecutionCandidatePayload): boolean {
  return (
    typeof candidate.candidate_id === "string" &&
    candidate.candidate_id.length > 0 &&
    typeof candidate.decision_id === "string" &&
    candidate.decision_id.length > 0 &&
    typeof candidate.timestamp === "number" &&
    Number.isFinite(candidate.timestamp)
  );
}

function gate(gateName: string, passed: boolean, failureReason: string): ExecutionGateResult {
  return {
    gate: gateName,
    passed,
    reason: passed ? "passed" : failureReason
  };
}

function statusForGate(gateName: string): ExecutionIntentPayload["status"] {
  const mapping: Record<string, ExecutionIntentPayload["status"]> = {
    BridgeEnabled: "blocked_disabled",
    Stage1DryRunMode: "blocked_unsupported_mode",
    KillSwitch: "blocked_kill_switch",
    CandidateShape: "blocked_invalid_candidate",
    ShadowCandidateOnly: "blocked_invalid_candidate",
    NotLiveApproved: "blocked_unapproved_candidate",
    CandidateIsExecutionCandidate: "blocked_unapproved_candidate",
    SupportedAction: "blocked_unsupported_action",
    NotDuplicate: "blocked_duplicate_candidate"
  };
  return mapping[gateName] ?? "rejected";
}

function stableId(value: string): string {
  return value.replace(/[^a-zA-Z0-9_-]+/g, "_").slice(0, 120);
}

function resolvePath(path: string, fileName?: string): string {
  const base = resolve(__dirname, "../../..");
  return fileName ? resolve(base, path, fileName) : resolve(base, path);
}
