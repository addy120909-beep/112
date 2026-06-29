# Engineering Baseline Stabilization Report

Date: 2026-06-28

Status: `BASELINE_VALIDATED_WITH_GIT_BLOCKER`

Scope:
- Stabilize validation tooling after `ACCEPTED_FOR_VISUAL_REVIEW_ONLY`.
- Do not add product features.
- Do not modify trading execution logic.
- Do not connect UI to live execution.
- Do not start the PySide WebSocket adapter.
- Keep ADR-0015 Stage 1 as dry-run audit only.

## Summary

The local validation baseline is now stable enough for the next ADR design step.

Implemented:
- Safe pre-change backup under `reports/backups/baseline-stabilization-20260628-215945`.
- Project-local Node/npm activation script: `scripts/use_local_node.ps1`.
- Safe V4 smoke runner: `scripts/run_v4_smoke.ps1`.

Validation passed:
- Python unittest discovery.
- TypeScript typecheck.
- TypeScript build.
- Stream gateway health smoke.
- Backend startup smoke.
- Frontend startup smoke.
- PySide offscreen mount smoke.
- Project status check.

Remaining blocker:
- `git` is not available on PATH.
- `.git` exists but is empty and has no `.git/HEAD`.
- Therefore `git status` and `git diff` cannot produce trustworthy repository state.

## Backup

Backup path:

```text
reports/backups/baseline-stabilization-20260628-215945
```

Backup manifest:

```text
reports/backups/baseline-stabilization-20260628-215945/backup-manifest.json
```

The backup excludes heavy/generated runtime folders such as `node_modules`, `.tools`, runtime logs, bulk data, and bulk reports.

## Local Node/npm

Project-local runtime:

```text
.tools/node-v20.20.2-win-x64/node.exe
.tools/node-v20.20.2-win-x64/npm.cmd
```

Verified versions:

```text
node v20.20.2
npm 10.8.2
```

Use:

```powershell
. .\scripts\use_local_node.ps1
npm run typecheck
npm run build
```

This modifies only the current PowerShell session PATH.

## Smoke Runner Design

Script:

```text
scripts/run_v4_smoke.ps1
```

Safety properties:
- Selects random free ports for gateway and frontend.
- Starts only npm workspace dev processes needed for smoke.
- Records root PID and process tree IDs.
- Cleans up only recorded process trees.
- Validates command lines before termination.
- Never kills unrelated processes just because they occupy a port.
- Reports stdout/stderr log tails as plain strings.
- Checks for newly remaining project Node/npm processes after cleanup.
- Writes Markdown and JSON smoke reports.

Latest passing report:

```text
reports/smoke/v4-smoke-20260628-221058/smoke-report.md
reports/smoke/v4-smoke-20260628-221058/smoke-report.json
```

Latest smoke result:

```text
SMOKE_SUMMARY=PASS
SMOKE_STEP=frontend:PASS
SMOKE_STEP=backend:PASS
SMOKE_STEP=gateway:PASS
```

Post-smoke check:
- No project Node/npm dev process remained after cleanup.
- Existing Python Mission Control/supervisor/strategy processes remained running.

## Commands Run

Passed:

```powershell
python -m unittest discover -s tests
. .\scripts\use_local_node.ps1 -Quiet; npm run typecheck
. .\scripts\use_local_node.ps1 -Quiet; npm run build
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_v4_smoke.ps1
$env:QT_QPA_PLATFORM='offscreen'; $env:PYTHONPATH=(Resolve-Path 'src').Path; python -c 'import sys; from PySide6.QtWidgets import QApplication; from trading_system.mission_control.window import MissionControlWindow; app=QApplication(sys.argv); w=MissionControlWindow(); print(type(w.centralWidget()).__name__); app.quit()'
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check_project_status.ps1
```

Results:
- Python unittest: 65 tests OK.
- TypeScript typecheck: PASS.
- TypeScript build: PASS.
- V4 smoke runner: PASS.
- PySide offscreen mount: `MissionControlPage`.
- Project status check: PASS, except git unavailable notice.

Known command-wrapper incident:
- One PySide smoke command failed due to PowerShell quoting, then passed with corrected quoting.
- One early smoke runner run failed because `$pid` conflicted with PowerShell's read-only `$PID`; fixed by renaming local variables.
- One intermediate smoke JSON became oversized because PowerShell serialized string extended properties; fixed by converting log tails to plain strings, and the invalid oversized intermediate JSON was removed.

## Runtime State

Confirmed running after validation:

```text
Mission Control PID: 7880
Dual Core supervisor PID: 27436
Dual Core strategy PID: 14704
```

No trading execution logic was modified.
No strategy runtime was restarted.
No UI-to-execution connection was created.

## Git / Repo Status

Current status:

```text
git: not available on PATH
.git: directory exists but is empty
.git/HEAD: missing
```

Impact:
- `git status` cannot be used.
- `git diff` cannot be used.
- No trustworthy branch/commit baseline can be produced from the current workspace.

Required future fix:
- Install Git for Windows or add `git.exe` to PATH.
- Restore or recreate valid repository metadata.
- Only then use `git status` / `git diff` as acceptance evidence.

## Decision

It is safe to proceed to an ADR for a PySide read-only V4 event adapter.

Boundary:
- ADR/design only is safe now.
- Implementation should still avoid execution wiring.
- Do not connect PySide UI events to trading execution.
- Do not start the adapter until ADR is accepted.
- Git metadata should be repaired before larger implementation work.
