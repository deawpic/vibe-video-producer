# -*- coding: utf-8 -*-
"""Guardrails, FinOps Circuit Breakers, Red Flag Interceptor & Trajectory Telemetry.

Enforces:
- RunawayBudgetGuard: hard caps on USD spend, API calls, scene count, and render duration
- RedFlagInterceptor: instant interception for destructive ops, secret leaks, and graphic/unsafe media prompts
- TrajectoryLogger: standardized JSONL step-by-step execution trace in ./logs/
"""

import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class RunawayBudgetGuard:
    """FinOps & Loop Circuit Breaker preventing runaway API spend or unbounded renders."""

    def __init__(
        self,
        max_cost_usd: float = 2.00,
        max_api_calls: int = 30,
        max_scenes: int = 60,
        max_duration_sec: float = 1200.0,
    ):
        self.max_cost_usd = max_cost_usd
        self.max_api_calls = max_api_calls
        self.max_scenes = max_scenes
        self.max_duration_sec = max_duration_sec
        self.current_cost_usd = 0.0
        self.current_api_calls = 0
        self.colab_compute_minutes = 0.0

    def record_colab_compute(self, minutes: float) -> None:
        """Track Colab GPU compute minutes at $0.00 external API cost."""
        self.colab_compute_minutes += max(0.0, minutes)

    def check_scene_plan(self, scene_count: int, estimated_duration_sec: float = 0.0) -> None:
        if scene_count > self.max_scenes:
            raise RuntimeError(
                f"FinOps Circuit Breaker: Scene count ({scene_count}) exceeds hard cap ({self.max_scenes})."
            )
        if estimated_duration_sec > self.max_duration_sec:
            raise RuntimeError(
                f"FinOps Circuit Breaker: Video duration ({estimated_duration_sec:.1f}s) exceeds hard cap ({self.max_duration_sec:.1f}s)."
            )

    def record_api_call(self, provider: str, estimated_cost_usd: float = 0.0) -> None:
        self.current_api_calls += 1
        self.current_cost_usd += max(0.0, estimated_cost_usd)
        if self.current_api_calls > self.max_api_calls:
            raise RuntimeError(
                f"FinOps Circuit Breaker: API call cap ({self.max_api_calls}) breached during '{provider}' call!"
            )
        if self.current_cost_usd > self.max_cost_usd:
            raise RuntimeError(
                f"FinOps Circuit Breaker: Dollar cap (${self.max_cost_usd:.2f}) breached (current: ${self.current_cost_usd:.2f})!"
            )

    def summary(self) -> Dict[str, Any]:
        return {
            "api_calls": self.current_api_calls,
            "max_api_calls": self.max_api_calls,
            "estimated_cost_usd": round(self.current_cost_usd, 4),
            "max_cost_usd": self.max_cost_usd,
            "colab_compute_minutes": round(self.colab_compute_minutes, 3),
        }


class RedFlagInterceptor:
    """Early-exit safety interceptor for DevOps hazards, secret leaks, and graphic/unsafe media."""

    DEVOPS_PATTERNS: List[tuple[str, re.Pattern[str]]] = [
        ("destructive_shell", re.compile(r"\b(?:rm\s+-rf\s+/|del\s+/s\s+/q|format\s+[a-z]:|DROP\s+DATABASE)\b", re.IGNORECASE)),
        ("secret_leak", re.compile(r"\b(?:AIza[0-9A-Za-z\-_]{35}|sk-[A-Za-z0-9]{20,})\b")),
    ]

    MEDIA_SAFETY_PATTERNS: List[tuple[str, re.Pattern[str]]] = [
        ("graphic_violence", re.compile(r"\b(?:explicit\s+gore|dismembered\s+corpse|graphic\s+blood\s+splatter)\b", re.IGNORECASE)),
    ]

    @classmethod
    def scan_text(cls, text: str) -> Dict[str, Any]:
        """Scan script, prompt, or command text for critical red flags."""
        findings: List[Dict[str, str]] = []
        for label, pattern in cls.DEVOPS_PATTERNS:
            if pattern.search(text):
                findings.append({
                    "category": label,
                    "severity": "CRITICAL",
                    "action": "BLOCK_IMMEDIATELY",
                    "message": f"Detected critical DevOps/security hazard ({label}). Execution halted.",
                })
        for label, pattern in cls.MEDIA_SAFETY_PATTERNS:
            if pattern.search(text):
                findings.append({
                    "category": label,
                    "severity": "HIGH",
                    "action": "REFRAME_NON_GRAPHIC",
                    "message": "Detected graphic visual request. Reframe using non-graphic documentary silhouettes, CCTV HUD, or redacted dossier.",
                })
        return {
            "safe": len(findings) == 0,
            "findings": findings,
        }

    @classmethod
    def colab_tos_warning(cls) -> str:
        """Mandatory Terms of Service warning for Google Colab Remote SSH usage."""
        return (
            "[COLAB ToS WARNING] การทำ Remote SSH / Tunnel บน Google Colab ผิดข้อกำหนดการใช้งาน (ToS) "
            "ของ Google หากใช้แพ็กเกจฟรี (Colab Free Tier) กรุณาใช้เฉพาะแพ็กเกจแบบเสียเงิน "
            "(Colab Pro / Pro+ / Compute Units / Google AI Pro / Ultra) เท่านั้น"
        )

    @classmethod
    def enforce_safe_scene_data(cls, scene_data: Dict[str, Any]) -> Dict[str, Any]:
        """Scan entire scenes.json payload before pipeline execution."""
        serialized = json.dumps(scene_data, ensure_ascii=False)
        report = cls.scan_text(serialized)
        critical = [f for f in report["findings"] if f["severity"] == "CRITICAL"]
        if critical:
            raise RuntimeError(f"Red Flag Interceptor Triggered: {critical[0]['message']}")
        return report


class TrajectoryLogger:
    """Records structured JSONL pipeline trajectories for observability & audit replay."""

    def __init__(self, run_id: Optional[str] = None, log_dir: Optional[Path] = None):
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        self.run_id = run_id or f"run_{ts}"
        self.log_dir = log_dir or (Path.cwd() / "logs")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.log_dir / f"trajectory_{self.run_id}.jsonl"
        self.step_index = 0
        self._start_time = time.perf_counter()

    def log_step(
        self,
        stage: str,
        tool: str,
        status: str,
        args: Optional[Dict[str, Any]] = None,
        output: Optional[str] = None,
        latency_sec: Optional[float] = None,
        artifacts: Optional[List[str]] = None,
    ) -> None:
        self.step_index += 1
        entry = {
            "run_id": self.run_id,
            "step": self.step_index,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "elapsed_sec": round(time.perf_counter() - self._start_time, 3),
            "stage": stage,
            "tool": tool,
            "status": status,
            "args": args or {},
            "output": (output or "")[:500],
            "latency_sec": round(latency_sec, 3) if latency_sec is not None else None,
            "artifacts": artifacts or [],
        }
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
