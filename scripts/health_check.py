# -*- coding: utf-8 -*-
"""vibe-video-producer Harness Health & Compliance Audit Probe."""

import json
import re
import shutil
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from harness.cache import DualLayerCache
from harness.document import audit_document_formatting
from harness.mermaid_guardian import MermaidUnicodeGuardian
from harness.test_guardian import audit_test_policy_compliance

EXPECTED_SKILLS = [
    "universal-video-studio",
    "netflix-doc",
    "video-router",
    "film-crew",
    "gemini-api-dev",
    "imagen",
    "creative-psychology-hooks",
    "visual-emotion-engineer",
    "youtube-seo-optimizer",
]


def main() -> None:
    skills_dir = ROOT_DIR / ".agent" / "skills"
    installed_skills = sorted([d.name for d in skills_dir.iterdir() if d.is_dir() and (d / "SKILL.md").exists()]) if skills_dir.exists() else []
    missing_skills = [s for s in EXPECTED_SKILLS if s not in installed_skills]

    colab_dir = ROOT_DIR / "colab"
    colab_required = [
        colab_dir / "Colab_GPU_Worker_Setup.ipynb",
        colab_dir / "worker_entrypoint.py",
        colab_dir / "requirements_colab.txt",
        colab_dir / "providers" / "vram_utils.py",
        colab_dir / "providers" / "flux_image.py",
        colab_dir / "providers" / "wan_video.py",
        colab_dir / "providers" / "f5_tts_th.py",
        colab_dir / "providers" / "whisper_align.py",
        ROOT_DIR / "scripts" / "colab_bridge.py",
    ]
    colab_missing = [p.relative_to(ROOT_DIR).as_posix() for p in colab_required if not p.exists()]

    report = {
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "ffprobe": bool(shutil.which("ffprobe")),
        "skills_installed": installed_skills,
        "skills_missing": missing_skills,
        "thai_font_ready": (skills_dir / "netflix-doc" / "assets" / "fonts" / "Kanit-Bold.ttf").exists(),
        "prompt_studio_ready": (ROOT_DIR / "scripts" / "prompt_studio.py").exists(),
        "stock_assembler_ready": (ROOT_DIR / "scripts" / "stock_assembler.py").exists(),
        "colab_worker_ready": len(colab_missing) == 0,
        "colab_missing": colab_missing,
        "colab_tos_warning_enforced": False,
        "cache": {},
        "docs_audit": {},
        "test_policy_audit": {},
    }

    cache = DualLayerCache(db_path=ROOT_DIR / "cache" / "vibe_video_cache.db")
    k = cache.generate_cache_key("health_check", "ping", {"v": 1})
    cache.set(k, {"ok": True}, tag="health")
    t0 = time.perf_counter()
    _ = cache.get(k)
    l1_ms = round((time.perf_counter() - t0) * 1000, 3)
    cache.purge_tag("health")
    report["cache"] = {
        "status": "ok",
        "l1_latency_ms": l1_ms,
        "db": cache.db_path.relative_to(ROOT_DIR).as_posix(),
    }

    abs_path_re = re.compile(
        r"(?:^|[\s`\"'(\[])(?:[A-Za-z]:[\\/]|file:///|/(?:Users|home|root|opt|tmp|var|etc|usr|System|Library)/)"
    )

    doc_files = [
        ROOT_DIR / "README.md",
        ROOT_DIR / "MANUAL.md",
        ROOT_DIR / "AGENTS.md",
        skills_dir / "universal-video-studio" / "SKILL.md",
        skills_dir / "netflix-doc" / "SKILL.md",
        skills_dir / "netflix-doc" / "references" / "engine-guide.md",
        skills_dir / "netflix-doc" / "references" / "netflix-style-guide.md",
        ROOT_DIR / "workspace" / "user_stocks" / "README.md",
    ]
    all_docs_ok = True
    for df in doc_files:
        rel_label = df.relative_to(ROOT_DIR).as_posix()
        if not df.exists():
            report["docs_audit"][rel_label] = {"exists": False}
            all_docs_ok = False
            continue
        txt = df.read_text(encoding="utf-8")
        fmt_res = audit_document_formatting(txt)
        mmd_res = MermaidUnicodeGuardian.audit_markdown_text(txt)
        abs_hits = [
            idx
            for idx, ln in enumerate(txt.splitlines(), start=1)
            if abs_path_re.search(re.sub(r"https?://\S+", "", ln))
        ]
        passed = bool(fmt_res["passed"] and mmd_res["passed"] and not abs_hits)
        if not passed:
            all_docs_ok = False
        report["docs_audit"][rel_label] = {
            "passed": passed,
            "ascii_violations": fmt_res["violation_count"],
            "abs_path_violations": len(abs_hits),
            "mermaid_blocks": mmd_res["block_count"],
            "mermaid_passed": mmd_res["passed"],
        }

    agents_md = ROOT_DIR / "AGENTS.md"
    if agents_md.exists():
        agents_txt = agents_md.read_text(encoding="utf-8")
        report["test_policy_audit"] = audit_test_policy_compliance(agents_txt)
        report["colab_tos_warning_enforced"] = bool(
            re.search(r"Free\s*Tier", agents_txt, re.IGNORECASE)
            and re.search(r"ToS|Terms of Service", agents_txt, re.IGNORECASE)
            and re.search(r"Remote\s*SSH", agents_txt, re.IGNORECASE)
        )

    overall_ok = (
        report["ffmpeg"]
        and report["ffprobe"]
        and not missing_skills
        and report["thai_font_ready"]
        and report["prompt_studio_ready"]
        and report["stock_assembler_ready"]
        and report["colab_worker_ready"]
        and report["colab_tos_warning_enforced"]
        and all_docs_ok
        and report["test_policy_audit"].get("passed", False)
    )
    report["overall_status"] = "HEALTHY" if overall_ok else "ATTENTION_REQUIRED"
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not overall_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
