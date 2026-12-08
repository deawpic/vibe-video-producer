# -*- coding: utf-8 -*-
"""Google Colab GPU Offload Bridge (SSH / SFTP Orchestrator) for vibe-video-producer.

CRITICAL TERMS OF SERVICE (ToS) WARNING:
Remote SSH / tunnel access on Google Colab VIOLATES Google's Terms of Service on
the FREE tier and may result in account restriction. Use ONLY with paid plans
(Colab Pro / Pro+ / Pay-as-you-go Compute Units / Google AI Pro / Ultra).

Supports:
- Direct SSH/SFTP via Paramiko (Windows/macOS/Linux native)
- Cloudflare Tunnel SSH (`COLAB_USE_CLOUDFLARED=true`) via ProxyCommand
- Bi-directional SQLite Cache sync (`cache/vibe_video_cache.db`) for Session Timeout resume
- Remote execution of `colab/worker_entrypoint.py` + local pull for Iron Law ffprobe check
"""

import argparse
import json
import os
import posixpath
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

TOS_WARNING_BANNER = """
================================================================================
[COLAB ToS WARNING] คำเตือนข้อกำหนดการใช้งาน Google Colab
การทำ Remote SSH / เปิด Tunnel บน Google Colab ผิด Terms of Service (ToS)
ของ Google หากใช้งานบนแพ็กเกจฟรี (Colab Free Tier) และอาจถูกระงับสิทธิ์ได้
กรุณาใช้ฟีเจอร์นี้เฉพาะบัญชีแพ็กเกจแบบเสียเงินเท่านั้น
(Colab Pro / Pro+ / Compute Units / Google AI Pro / Ultra)
================================================================================
""".strip()


def _load_dotenv() -> None:
    env_path = ROOT_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def enforce_tos_notice(confirm_paid_tier: bool = False) -> None:
    """Always display Google Colab Free Tier ToS warning and enforce paid-tier acknowledgement."""
    print(TOS_WARNING_BANNER)
    env_confirmed = os.getenv("COLAB_PAID_TIER_CONFIRMED", "false").strip().lower() in ("1", "true", "yes")
    if not (confirm_paid_tier or env_confirmed):
        raise RuntimeError(
            "Colab SSH blocked by ToS Safety Gate: Please confirm you are using a PAID Colab/Google AI plan "
            "by setting COLAB_PAID_TIER_CONFIRMED=true in .env or passing --confirm-paid-tier."
        )


class ColabSSHBridge:
    """SSH/SFTP Bridge managing payload upload, remote GPU execution, and artifact download."""

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        user: Optional[str] = None,
        key_path: Optional[str] = None,
        remote_workdir: Optional[str] = None,
        use_cloudflared: Optional[bool] = None,
    ):
        _load_dotenv()
        self.host = host or os.getenv("COLAB_SSH_HOST", "").strip()
        self.port = int(port or os.getenv("COLAB_SSH_PORT", "22") or 22)
        self.user = user or os.getenv("COLAB_SSH_USER", "root").strip()
        self.key_path = key_path or os.getenv("COLAB_KEY_PATH", "").strip()
        self.remote_workdir = remote_workdir or os.getenv("COLAB_REMOTE_WORKDIR", "/content/vibe-video-producer").strip()
        local_gd = os.getenv("LOCAL_GDRIVE_SYNC_DIR", "").strip()
        self.local_gdrive_dir: Optional[Path] = Path(local_gd).expanduser() if local_gd else None
        if use_cloudflared is None:
            self.use_cloudflared = os.getenv("COLAB_USE_CLOUDFLARED", "true").strip().lower() in ("1", "true", "yes")
        else:
            self.use_cloudflared = use_cloudflared

        if not self.host:
            raise ValueError(
                "COLAB_SSH_HOST is not configured. Run colab/Colab_GPU_Worker_Setup.ipynb on your paid Colab runtime "
                "and set COLAB_SSH_HOST in .env."
            )

    def _connect_paramiko(self):
        import paramiko

        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        sock = None
        if self.use_cloudflared:
            cf_bin = shutil.which("cloudflared")
            if not cf_bin:
                raise RuntimeError(
                    "COLAB_USE_CLOUDFLARED=true but 'cloudflared' binary was not found in PATH. "
                    "Install cloudflared (Windows: winget install Cloudflare.cloudflared) or use direct SSH."
                )
            sock = paramiko.ProxyCommand(f'"{cf_bin}" access ssh --hostname {self.host}')

        connect_kwargs: Dict[str, Any] = {
            "hostname": self.host,
            "port": self.port,
            "username": self.user,
            "timeout": 25,
        }
        if self.key_path:
            connect_kwargs["key_filename"] = str(Path(self.key_path).expanduser())
        if sock is not None:
            connect_kwargs["sock"] = sock

        client.connect(**connect_kwargs)
        return client

    def _remote_mkdir_p(self, sftp, remote_dir: str) -> None:
        parts = remote_dir.strip("/").split("/")
        cur = ""
        for p in parts:
            cur = f"{cur}/{p}"
            try:
                sftp.stat(cur)
            except IOError:
                sftp.mkdir(cur)

    def exec_remote(self, command: str, stream_output: bool = True) -> tuple[int, str, str]:
        client = self._connect_paramiko()
        try:
            _, stdout, stderr = client.exec_command(command)
            out_lines: List[str] = []
            if stream_output:
                for line in iter(stdout.readline, ""):
                    if not line:
                        break
                    print(f"[COLAB] {line.rstrip()}")
                    out_lines.append(line)
            else:
                out_lines = [stdout.read().decode("utf-8", errors="replace")]
            err_txt = stderr.read().decode("utf-8", errors="replace")
            exit_code = stdout.channel.recv_exit_status()
            if stream_output and err_txt.strip():
                print(err_txt.strip(), file=sys.stderr)
            return exit_code, "".join(out_lines), err_txt
        finally:
            client.close()

    def upload_file(self, local_path: Path, remote_rel_path: str) -> None:
        if not local_path.exists():
            return
        client = self._connect_paramiko()
        try:
            sftp = client.open_sftp()
            remote_full = posixpath.join(self.remote_workdir, remote_rel_path.replace("\\", "/"))
            self._remote_mkdir_p(sftp, posixpath.dirname(remote_full))
            sftp.put(str(local_path), remote_full)
            sftp.close()
            print(f"[SYNC-UP] {local_path.name} -> {remote_full}")
        finally:
            client.close()

    def upload_directory(self, local_dir: Path, remote_rel_dir: str) -> int:
        if not local_dir.exists():
            return 0
        count = 0
        client = self._connect_paramiko()
        try:
            sftp = client.open_sftp()
            for item in local_dir.rglob("*"):
                if item.is_file():
                    rel = item.relative_to(local_dir).as_posix()
                    remote_full = posixpath.join(self.remote_workdir, remote_rel_dir.replace("\\", "/"), rel)
                    self._remote_mkdir_p(sftp, posixpath.dirname(remote_full))
                    sftp.put(str(item), remote_full)
                    count += 1
            sftp.close()
        finally:
            client.close()
        print(f"[SYNC-UP] Uploaded {count} files from {local_dir.name} -> {remote_rel_dir}")
        return count

    def download_file(self, remote_rel_path: str, local_path: Path) -> bool:
        client = self._connect_paramiko()
        try:
            sftp = client.open_sftp()
            remote_full = posixpath.join(self.remote_workdir, remote_rel_path.replace("\\", "/"))
            try:
                sftp.stat(remote_full)
            except IOError:
                sftp.close()
                return False
            local_path.parent.mkdir(parents=True, exist_ok=True)
            sftp.get(remote_full, str(local_path))
            sftp.close()
            print(f"[SYNC-DOWN] {remote_full} -> {local_path}")
            return True
        finally:
            client.close()

    def ping(self) -> Dict[str, Any]:
        cmd = (
            f"cd {self.remote_workdir} && "
            "nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader && "
            "ffmpeg -hide_banner -encoders | grep -q h264_nvenc && echo NVENC_OK || echo NVENC_NONE"
        )
        code, out, err = self.exec_remote(cmd, stream_output=False)
        lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
        return {
            "connected": code == 0,
            "host": self.host,
            "gpu_info": lines[0] if lines else "unknown",
            "nvenc_available": any("NVENC_OK" in ln for ln in lines),
            "stderr": err.strip()[:300],
        }

    def _stage_to_local_gdrive(
        self,
        scenes_path: Path,
        slug: str,
        stocks_dir: Optional[Path],
    ) -> None:
        assert self.local_gdrive_dir is not None
        job_dir = self.local_gdrive_dir / "jobs" / slug
        job_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(scenes_path, job_dir / scenes_path.name)

        local_cache_db = ROOT_DIR / "cache" / "vibe_video_cache.db"
        if local_cache_db.exists():
            gd_cache = self.local_gdrive_dir / "cache"
            gd_cache.mkdir(parents=True, exist_ok=True)
            shutil.copy2(local_cache_db, gd_cache / "vibe_video_cache.db")

        if stocks_dir and stocks_dir.exists():
            gd_stocks = job_dir / "user_stocks"
            gd_stocks.mkdir(parents=True, exist_ok=True)
            for item in stocks_dir.rglob("*"):
                if item.is_file():
                    dest = gd_stocks / item.relative_to(stocks_dir)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(item, dest)
        print(f"[DRIVE-SYNC] Staged payload into local Google Drive folder -> {job_dir}")

    def _pull_from_local_gdrive(self, slug: str, filename: str, local_dest: Path, wait_sec: int = 20) -> bool:
        if not self.local_gdrive_dir:
            return False
        candidate = self.local_gdrive_dir / "outputs" / slug / filename
        for _ in range(max(1, wait_sec // 2)):
            if candidate.exists() and candidate.stat().st_size > 0:
                local_dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(candidate, local_dest)
                print(f"[DRIVE-SYNC] Synced output from Google Drive -> {local_dest}")
                return True
            time.sleep(2)
        return False

    def offload_pipeline(
        self,
        scenes_path: Path,
        slug: str,
        aspect: str,
        extra_args: List[str],
        stocks_dir: Optional[Path] = None,
        output_mp4: Optional[Path] = None,
        stills_only: bool = False,
        sync_mode: str = "auto",
    ) -> Dict[str, Any]:
        """Full Hybrid Offload: sync via Google Drive for Desktop or SFTP -> run Colab GPU -> pull outputs."""
        t0 = time.perf_counter()

        use_drive = (
            sync_mode == "drive"
            or (sync_mode == "auto" and self.local_gdrive_dir is not None and self.local_gdrive_dir.exists())
        )
        if use_drive and (self.local_gdrive_dir is None or not self.local_gdrive_dir.exists()):
            print(
                "[WARNING] --sync-mode drive requested, but LOCAL_GDRIVE_SYNC_DIR is not set or missing. "
                "Install Google Drive for Desktop and set LOCAL_GDRIVE_SYNC_DIR in .env; falling back to SFTP."
            )
            use_drive = False

        local_cache_db = ROOT_DIR / "cache" / "vibe_video_cache.db"
        remote_scenes_rel = f"workspace/{scenes_path.name}"

        # 1. Sync payload UP (Google Drive for Desktop OR SFTP)
        if use_drive:
            self._stage_to_local_gdrive(scenes_path, slug, stocks_dir)
            # Also push lightweight scenes.json over SFTP in case Drive desktop sync lags by a few seconds
            self.upload_file(scenes_path, remote_scenes_rel)
        else:
            self.upload_file(scenes_path, remote_scenes_rel)
            if local_cache_db.exists():
                self.upload_file(local_cache_db, "cache/vibe_video_cache.db")
            if stocks_dir and stocks_dir.exists():
                self.upload_directory(stocks_dir, f"workspace/user_stocks/{slug}")

        # 2. Execute remote Colab GPU worker_entrypoint.py
        remote_out_rel = f"output/{slug}_{aspect.replace(':', 'x')}.mp4"
        quoted_extra = " ".join(extra_args)
        remote_cmd = (
            f"cd {self.remote_workdir} && "
            f"python3 colab/worker_entrypoint.py "
            f"--scenes {remote_scenes_rel} "
            f"--slug {slug} "
            f"--output {remote_out_rel} "
            f"--hwaccel nvenc "
            f"{'--drive-sync ' if use_drive else ''}"
            f"{'--stills-only ' if stills_only else ''}"
            f"{quoted_extra}"
        )
        exit_code, _, err = self.exec_remote(remote_cmd, stream_output=True)
        elapsed_min = round((time.perf_counter() - t0) / 60.0, 3)

        # 3. Always sync SQLite cache back so partial runs resume smoothly after Session Timeout
        gd_cache_db = (self.local_gdrive_dir / "cache" / "vibe_video_cache.db") if (use_drive and self.local_gdrive_dir) else None
        if gd_cache_db and gd_cache_db.exists():
            local_cache_db.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(gd_cache_db, local_cache_db)
        else:
            self.download_file("cache/vibe_video_cache.db", local_cache_db)

        if exit_code != 0:
            raise RuntimeError(f"Colab remote worker failed (exit code {exit_code}): {err[:300]}")

        # 4. Pull Visual QC stills, metrics, and final MP4 (prefer Drive Sync -> fallback SFTP)
        local_stills = ROOT_DIR / "workspace" / f"build_{slug}" / "stills_grid.jpg"
        if not (use_drive and self._pull_from_local_gdrive(slug, "stills_grid.jpg", local_stills, wait_sec=10)):
            self.download_file(f"workspace/build_{slug}/stills_grid.jpg", local_stills)

        local_metrics = ROOT_DIR / "workspace" / f"build_{slug}" / "colab_run_metrics.json"
        if not (use_drive and self._pull_from_local_gdrive(slug, "colab_run_metrics.json", local_metrics, wait_sec=8)):
            self.download_file(f"workspace/build_{slug}/colab_run_metrics.json", local_metrics)

        downloaded_mp4 = False
        if not stills_only and output_mp4 is not None:
            if use_drive and self._pull_from_local_gdrive(slug, output_mp4.name, output_mp4, wait_sec=24):
                downloaded_mp4 = True
            else:
                downloaded_mp4 = self.download_file(remote_out_rel, output_mp4)

        return {
            "status": "ok",
            "sync_mode_used": "drive" if use_drive else "sftp",
            "colab_compute_minutes": elapsed_min,
            "api_cost_usd": 0.0,
            "stills_path": str(local_stills) if local_stills.exists() else None,
            "output_mp4": str(output_mp4) if downloaded_mp4 else None,
            "metrics_path": str(local_metrics) if local_metrics.exists() else None,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="vibe-video-producer Google Colab SSH/SFTP GPU Bridge")
    parser.add_argument(
        "--confirm-paid-tier",
        action="store_true",
        help="Confirm you are using a PAID Colab/Google AI plan (SSH on Free Tier violates Google ToS)",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ping", help="Test SSH connection, NVIDIA GPU, VRAM, and NVENC availability")

    p_up = sub.add_parser("sync-up", help="Upload scenes.json and SQLite cache to Colab")
    p_up.add_argument("--scenes", required=True)

    p_down = sub.add_parser("sync-down", help="Download remote file from Colab workdir")
    p_down.add_argument("--remote", required=True)
    p_down.add_argument("--local", required=True)

    args = parser.parse_args()
    enforce_tos_notice(confirm_paid_tier=args.confirm_paid_tier)
    bridge = ColabSSHBridge()

    if args.command == "ping":
        res = bridge.ping()
        print(json.dumps(res, ensure_ascii=False, indent=2))
        if not res["connected"]:
            sys.exit(1)
    elif args.command == "sync-up":
        sp = Path(args.scenes)
        bridge.upload_file(sp, f"workspace/{sp.name}")
        db = ROOT_DIR / "cache" / "vibe_video_cache.db"
        if db.exists():
            bridge.upload_file(db, "cache/vibe_video_cache.db")
    elif args.command == "sync-down":
        ok = bridge.download_file(args.remote, Path(args.local))
        if not ok:
            print(f"[ERROR] Remote file not found: {args.remote}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
