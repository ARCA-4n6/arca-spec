# SPDX-License-Identifier: Apache-2.0
"""Findings and the validation report."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

ERROR = "error"
WARNING = "warning"


@dataclass(frozen=True)
class Finding:
    level: str      # error | warning
    code: str       # stable identifier, e.g. manifest.hash_chain.entry_hash
    where: str      # location inside the package, e.g. manifest.json runs[0]
    message: str


@dataclass
class Report:
    package: str
    mode: str
    findings: list[Finding] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def error(self, code: str, where: str, message: str) -> None:
        self.findings.append(Finding(ERROR, code, where, message))

    def warning(self, code: str, where: str, message: str) -> None:
        self.findings.append(Finding(WARNING, code, where, message))

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == ERROR]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.level == WARNING]

    @property
    def valid(self) -> bool:
        return not self.errors

    def codes(self) -> set[str]:
        return {f.code for f in self.errors}

    def to_json(self) -> str:
        return json.dumps({"package": self.package, "mode": self.mode, "valid": self.valid, "stats": self.stats,
                           "findings": [asdict(f) for f in self.findings]}, indent=2, ensure_ascii=False)

    def to_text(self, max_per_code: int = 20) -> str:
        lines = ["ARCA validation report", f"Package: {self.package}", f"Mode:    {self.mode}"]
        if self.stats:
            lines.append("Checked: " + ", ".join(f"{k} {v}" for k, v in self.stats.items()))
        lines.append("")
        shown: dict[str, int] = {}
        for f in self.errors + self.warnings:
            n = shown.get(f.code, 0)
            shown[f.code] = n + 1
            if n < max_per_code:
                lines.append(f"  {f.level.upper():7} {f.code}")
                lines.append(f"          {f.where}: {f.message}")
            elif n == max_per_code:
                lines.append(f"  ...     further {f.code} findings omitted")
        if self.findings:
            lines.append("")
        verdict = "VALID" if self.valid else "INVALID"
        lines.append(f"Result: {verdict} ({len(self.errors)} errors, {len(self.warnings)} warnings)")
        return "\n".join(lines)
