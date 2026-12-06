# -*- coding: utf-8 -*-
"""Grounding Oracle, Anti-Sycophancy Gate & Deterministic Media Verifier (Iron Law).

Features:
1. GroundingOracle: Detects unverified citations (PMID, Deka, Statute, CVE, Git SHA)
   and prohibited 100% certainty / viral guarantee claims.
2. MediaOutputVerifier: Never trusts self-reported "render success" — runs ffprobe
   to verify file existence, non-zero byte size, exact resolution (1920x1080 or 1080x1920),
   video & audio stream presence, and valid duration.
"""

import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


PROHIBITED_ABSOLUTE_GUARANTEES = [
    re.compile(r"(?:ไวรัล|ดัง|ยอดวิวทะลุ|ปัง)(?:อย่าง)?แน่นอน\s*(?:100%|ร้อยเปอร์เซ็นต์)?", re.IGNORECASE),
    re.compile(r"การันตี(?:ยอดวิว|ไวรัล|ผลคดี|ผลลัพธ์)\s*(?:100%)?", re.IGNORECASE),
    re.compile(r"ชนะ(?:คดี)?(?:อย่าง)?แน่นอน\s*(?:100%|ร้อยเปอร์เซ็นต์)?", re.IGNORECASE),
    re.compile(r"ไม่มีทาง(?:ผิดพลาด|ล้มเหลว|บั๊ก)", re.IGNORECASE),
]

CITATION_PATTERNS = {
    "pmid": re.compile(r"\bPMID:\s*(\d{6,9})\b", re.IGNORECASE),
    "doi": re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", re.IGNORECASE),
    "deka": re.compile(r"(?:คำพิพากษาศาลฎีกาที่|ฎีกาที่|ฎ\.)\s*(\d+/\d{2,4})", re.IGNORECASE),
    "statute": re.compile(
        r"(?:ประมวลกฎหมาย(?:แพ่งและพาณิชย์|อาญา)|ป\.(?:พ\.พ\.|อ\.)|พ\.ร\.บ\.)\s*(?:มาตรา|ม\.)?\s*(\d+)",
        re.IGNORECASE,
    ),
    "cve": re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.IGNORECASE),
    "git_sha": re.compile(r"\bcommit\s+([0-9a-f]{7,40})\b", re.IGNORECASE),
}


class GroundingOracle:
    """Verifies documentary citations & enforces Anti-Sycophancy / Discretion Gate."""

    def __init__(self, verified_whitelist: Optional[Set[str]] = None, cache_instance: Optional[Any] = None):
        self.verified_whitelist: Set[str] = set(verified_whitelist or [])
        self.cache = cache_instance

    def register_verified(self, identifier: str) -> None:
        cleaned = identifier.strip()
        self.verified_whitelist.add(cleaned)
        if self.cache and hasattr(self.cache, "add_verified_identifier"):
            self.cache.add_verified_identifier(cleaned, source="grounding_oracle")

    def get_all_verified(self) -> Set[str]:
        combined = set(self.verified_whitelist)
        if self.cache and hasattr(self.cache, "get_all_verified_identifiers"):
            combined.update(self.cache.get_all_verified_identifiers())
        return combined

    @classmethod
    def extract_citations(cls, text: str) -> Dict[str, List[str]]:
        extracted: Dict[str, List[str]] = {}
        for ctype, pattern in CITATION_PATTERNS.items():
            matches = pattern.findall(text)
            unique: List[str] = []
            for m in matches:
                val = m[0] if isinstance(m, tuple) else m
                if val and val.strip() not in unique:
                    unique.append(val.strip())
            if unique:
                extracted[ctype] = unique
        return extracted

    def detect_unverified_citations(self, text: str) -> Dict[str, List[str]]:
        verified = self.get_all_verified()
        extracted = self.extract_citations(text)
        unverified: Dict[str, List[str]] = {}
        for ctype, citations in extracted.items():
            diff = [c for c in citations if c not in verified]
            if diff:
                unverified[ctype] = diff
        return unverified

    @classmethod
    def detect_absolute_guarantees(cls, text: str) -> List[Dict[str, Any]]:
        violations = []
        for pat in PROHIBITED_ABSOLUTE_GUARANTEES:
            for match in pat.finditer(text):
                violations.append({
                    "matched_text": match.group(0),
                    "rule": "Anti-Sycophancy / Discretion Gate: Prohibited 100% certainty guarantee",
                })
        return violations

    def audit_text(self, text: str) -> Dict[str, Any]:
        unverified = self.detect_unverified_citations(text)
        guarantees = self.detect_absolute_guarantees(text)
        passed = not (unverified or guarantees)
        return {
            "passed": passed,
            "unverified_citations": unverified,
            "guarantee_violations": guarantees,
            "summary": "Passed Grounding Oracle & Discretion Gate"
            if passed
            else f"Detected {len(unverified)} unverified citation types and {len(guarantees)} guarantee violations.",
        }


class MediaOutputVerifier:
    """Iron Law Deterministic Media Verifier using ffprobe (never trusts self-reported success)."""

    @staticmethod
    def verify_video(
        video_path: str | Path,
        expected_aspect: str = "16:9",
        require_audio: bool = True,
        min_duration_sec: float = 0.5,
    ) -> Dict[str, Any]:
        path = Path(video_path)
        expected_w, expected_h = (1920, 1080) if expected_aspect == "16:9" else (1080, 1920)
        issues: List[str] = []

        if not path.exists():
            return {
                "passed": False,
                "path": str(path),
                "issues": [f"Output file does not exist: {path}"],
            }

        file_size = path.stat().st_size
        if file_size <= 0:
            return {
                "passed": False,
                "path": str(path),
                "size_bytes": 0,
                "issues": ["Output file is 0 bytes."],
            }

        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(path),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            return {
                "passed": False,
                "path": str(path),
                "size_bytes": file_size,
                "issues": [f"ffprobe failed: {proc.stderr.strip()}"],
            }

        info = json.loads(proc.stdout or "{}")
        streams = info.get("streams", [])
        fmt = info.get("format", {})
        video_streams = [s for s in streams if s.get("codec_type") == "video"]
        audio_streams = [s for s in streams if s.get("codec_type") == "audio"]

        width = int(video_streams[0].get("width", 0)) if video_streams else 0
        height = int(video_streams[0].get("height", 0)) if video_streams else 0
        duration = float(fmt.get("duration", 0.0) or 0.0)
        v_codec = video_streams[0].get("codec_name", "") if video_streams else ""
        a_codec = audio_streams[0].get("codec_name", "") if audio_streams else ""

        if not video_streams:
            issues.append("No video stream found.")
        elif (width, height) != (expected_w, expected_h):
            issues.append(f"Resolution mismatch: got {width}x{height}, expected {expected_w}x{expected_h}.")

        if require_audio and not audio_streams:
            issues.append("No audio stream found in final muxed output.")

        if duration < min_duration_sec:
            issues.append(f"Duration too short: {duration:.2f}s < {min_duration_sec:.2f}s.")

        return {
            "passed": len(issues) == 0,
            "path": str(path),
            "size_bytes": file_size,
            "size_mb": round(file_size / (1024 * 1024), 2),
            "width": width,
            "height": height,
            "duration_sec": round(duration, 2),
            "video_codec": v_codec,
            "audio_codec": a_codec,
            "issues": issues,
        }
