# -*- coding: utf-8 -*-
"""vibe-video-producer Core Agent Harness Middleware Package.

Implements the 8 Golden Production Harness Master Standards:
1. Visual & Diagram Protocol (MermaidUnicodeGuardian)
2. Clean Markdown-Native Documentation & Export (document)
3. Grounding Oracle & Deterministic Media Verification (verifier)
4. Anti-Sycophancy & Discretion Gate (verifier)
5. Emergency & Red Flag Interceptor + FinOps Circuit Breakers (guardrails)
6. Tier-0 Dual-Layer Caching & Exponential Backoff Resilience (cache)
7. Adaptive 3-Tier Persona Routing (AGENTS.md)
8. Strict Token Optimization & Test Control (test_guardian)
"""

from harness.cache import DualLayerCache, MAX_LATENCY_PROBE_REQUESTS, backoff_retry
from harness.document import (
    audit_document_formatting,
    detect_ascii_tables_or_diagrams,
    export_markdown_document,
    get_pdf_export_guidance,
    run_safe_python_script,
)
from harness.guardrails import RedFlagInterceptor, RunawayBudgetGuard, TrajectoryLogger
from harness.mermaid_guardian import MermaidUnicodeGuardian, sanitize_mermaid, validate_mermaid
from harness.test_guardian import TestControlGuardian, audit_test_policy_compliance
from harness.verifier import GroundingOracle, MediaOutputVerifier

__all__ = [
    "DualLayerCache",
    "MAX_LATENCY_PROBE_REQUESTS",
    "backoff_retry",
    "RedFlagInterceptor",
    "RunawayBudgetGuard",
    "TrajectoryLogger",
    "GroundingOracle",
    "MediaOutputVerifier",
    "MermaidUnicodeGuardian",
    "sanitize_mermaid",
    "validate_mermaid",
    "export_markdown_document",
    "audit_document_formatting",
    "detect_ascii_tables_or_diagrams",
    "get_pdf_export_guidance",
    "run_safe_python_script",
    "TestControlGuardian",
    "audit_test_policy_compliance",
]
