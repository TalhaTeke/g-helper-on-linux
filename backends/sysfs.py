"""Safe sysfs read/write helpers with optional pkexec privilege escalation."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


PRIV_HELPER_PATH = Path("/usr/libexec/ghelper-priv-helper")


class SysfsHelper:
    """Reads and writes Linux sysfs attributes with udev/pkexec support."""

    def __init__(self, root: Path | str = "/") -> None:
        self.root = Path(root)

    def path(self, rel_or_abs: str | Path) -> Path:
        raw = str(rel_or_abs)
        if str(self.root) != "/":
            p = Path(raw)
            if p == self.root or self.root in p.parents:
                return p
            return self.root / raw.lstrip("/\\")
        return Path(raw)

    def exists(self, rel_or_abs: str | Path) -> bool:
        return self.path(rel_or_abs).exists()

    def read_text(self, rel_or_abs: str | Path, default: str | None = None) -> str | None:
        target = self.path(rel_or_abs)
        try:
            return target.read_text(encoding="utf-8").strip()
        except OSError:
            return default

    def read_int(self, rel_or_abs: str | Path, default: int | None = None) -> int | None:
        raw = self.read_text(rel_or_abs)
        if raw is None:
            return default
        try:
            return int(raw.splitlines()[0].strip())
        except (ValueError, IndexError):
            return default

    def write_text(
        self,
        rel_or_abs: str | Path,
        value: str | int,
        use_pkexec: bool = True,
    ) -> tuple[bool, str]:
        target = self.path(rel_or_abs)
        text = str(value)
        try:
            target.write_text(text + "\n", encoding="utf-8")
            return True, "sysfs"
        except PermissionError as exc:
            if use_pkexec and str(self.root) == "/" and PRIV_HELPER_PATH.exists() and shutil.which("pkexec"):
                res = subprocess.run(
                    ["pkexec", str(PRIV_HELPER_PATH), "write", str(target), text],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
                if res.returncode == 0:
                    return True, "pkexec"
                return False, res.stderr.strip() or f"pkexec exited {res.returncode}"
            return False, f"Permission denied: {exc}"
        except OSError as exc:
            return False, str(exc)

    def find_first(self, candidates: list[str]) -> Path | None:
        for cand in candidates:
            p = self.path(cand)
            if p.exists():
                return p
        return None

    def glob(self, pattern: str) -> list[Path]:
        rel = pattern.lstrip("/\\")
        return sorted(self.root.glob(rel))


def run_cmd(args: list[str], timeout: float = 5.0) -> tuple[int, str, str]:
    """Run an external CLI command safely without shell=True."""
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", str(exc)


def is_command_available(name: str) -> bool:
    return shutil.which(name) is not None


def detect_dmi_product() -> str:
    sysfs = SysfsHelper()
    vendor = sysfs.read_text("/sys/devices/virtual/dmi/id/sys_vendor", "") or ""
    product = sysfs.read_text("/sys/devices/virtual/dmi/id/product_name", "") or ""
    family = sysfs.read_text("/sys/devices/virtual/dmi/id/product_family", "") or ""
    combined = " ".join(part for part in (vendor, product, family) if part).strip()
    return combined or os.uname().nodename
