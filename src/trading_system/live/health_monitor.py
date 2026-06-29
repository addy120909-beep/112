from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Protocol


CheckCallback = Callable[[], "HealthCheckResult"]
RecoveryCallback = Callable[[], "RecoveryResult"]


class HealthLogger(Protocol):
    def write(self, event: str, **payload: object) -> None:
        ...


class HealthNotifier(Protocol):
    def send(self, title: str, message: str) -> object:
        ...


@dataclass(frozen=True)
class HealthCheckResult:
    name: str
    ok: bool
    message: str
    details: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class RecoveryResult:
    ok: bool
    message: str
    details: dict[str, object] = field(default_factory=dict)


class HealthMonitor:
    """Runs recoverable health checks without depending on the removed desktop UI."""

    def __init__(
        self,
        interval_seconds: float = 300.0,
        logger: HealthLogger | None = None,
        notifier: HealthNotifier | None = None,
    ) -> None:
        self.interval_seconds = interval_seconds
        self.logger = logger
        self.notifier = notifier
        self.last_run_at = time.monotonic()
        self.last_results: list[HealthCheckResult] = []
        self.failed_recoveries = 0

    def due(self, now: float | None = None) -> bool:
        current = time.monotonic() if now is None else now
        return current - self.last_run_at >= self.interval_seconds

    def run(
        self,
        checks: Mapping[str, CheckCallback],
        recoveries: Mapping[str, RecoveryCallback] | None = None,
        now: float | None = None,
    ) -> list[HealthCheckResult]:
        self.last_run_at = time.monotonic() if now is None else now
        recoveries = recoveries or {}
        results: list[HealthCheckResult] = []

        for name, check in checks.items():
            result = self._run_check(name, check)
            if not result.ok:
                result = self._recover(name, result, recoveries.get(name))
            results.append(result)

        self.last_results = results
        self._write(
            "health_check_completed",
            ok=all(result.ok for result in results),
            results=[result.__dict__ for result in results],
        )
        return results

    def _run_check(self, name: str, check: CheckCallback) -> HealthCheckResult:
        try:
            result = check()
            self._write("health_check_item", name=name, ok=result.ok, message=result.message)
            return result
        except Exception as exc:
            result = HealthCheckResult(name=name, ok=False, message=str(exc))
            self._write("health_check_item", name=name, ok=False, message=str(exc))
            return result

    def _recover(
        self,
        name: str,
        failed_result: HealthCheckResult,
        recovery: RecoveryCallback | None,
    ) -> HealthCheckResult:
        if recovery is None:
            self._notify_failure(name, failed_result, RecoveryResult(False, "recovery_not_configured"))
            return failed_result
        try:
            recovery_result = recovery()
        except Exception as exc:
            recovery_result = RecoveryResult(False, f"recovery_failed: {exc}")

        if recovery_result.ok:
            self._write(
                "health_recovery_succeeded",
                name=name,
                failure=failed_result.message,
                recovery=recovery_result.message,
            )
            return HealthCheckResult(
                name=name,
                ok=True,
                message=f"recovered: {recovery_result.message}",
                details=recovery_result.details,
            )

        self.failed_recoveries += 1
        self._write(
            "health_recovery_failed",
            name=name,
            failure=failed_result.message,
            recovery=recovery_result.message,
        )
        self._notify_failure(name, failed_result, recovery_result)
        return HealthCheckResult(
            name=name,
            ok=False,
            message=f"{failed_result.message}; recovery failed: {recovery_result.message}",
            details={**failed_result.details, **recovery_result.details},
        )

    def _notify_failure(
        self,
        name: str,
        failed_result: HealthCheckResult,
        recovery_result: RecoveryResult,
    ) -> None:
        if self.notifier is None:
            return
        self.notifier.send(
            "Mission Control health recovery failed",
            f"check: {name}\nerror: {failed_result.message}\nrecovery: {recovery_result.message}",
        )

    def _write(self, event: str, **payload: object) -> None:
        if self.logger:
            self.logger.write(event, **payload)

