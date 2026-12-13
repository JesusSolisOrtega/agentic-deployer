"""
Security policy validator.

Pure logic (no I/O, no state) -> ideal for Property-Based Testing.
"""

from __future__ import annotations

import re

from app.domain.exceptions import SecurityViolationError
from app.domain.models import DeploymentAction, DeploymentIntent

# Kubernetes object names (RFC 1123 DNS label): lowercase alphanumerics and '-',
# starting and ending with an alphanumeric, at most 63 characters. Enforcing it
# also blocks HTML/YAML/path injection through the service name.
_DNS1123_LABEL = re.compile(r"[a-z0-9](?:[-a-z0-9]{0,61}[a-z0-9])?")

# OCI image reference: registry host[:port] / path components, followed by an
# explicit tag or a sha256 digest. No whitespace or control characters are possible,
# which prevents manifest (YAML) injection through the image field.
# fullmatch() is used on purpose: '$' would also accept a trailing newline.
_IMAGE_REFERENCE = re.compile(
    r"[a-z0-9]+(?:[.-][a-z0-9]+)*(?::\d+)?"           # registry host[:port]
    r"(?:/[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*)+"     # repository path
    r"(?::[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}|@sha256:[a-f0-9]{64})"  # tag or digest
)


class SecurityContextValidator:
    """
    Applies security policies to a deployment intent.

    Rules for every action (CREATE and DELETE):
      0. The service name must be a valid Kubernetes DNS-1123 label.

    Rules for action=CREATE:
      1. Internal port must be >= 1024 (privileged ports prohibited).
      2. The image CANNOT use the ':latest' tag (immutability).
      3. The image must come from a trusted registry (Whitelist).
      4. Hardware quotas cannot exceed 4 Cores or 8 GiB.
      5. Environment variables cannot contain plaintext secrets.
      6. Databases must have explicit storage defined.
      7. The image must be a well-formed reference pinned to an explicit tag or digest
         (an untagged image is an implicit ':latest').
    """

    ALLOWED_REGISTRIES = ("docker.io/", "quay.io/", "harbor.universidad.edu/")
    MAX_CPU_MILLICORES = 4000  # 4 Cores
    MAX_RAM_MI = 8192          # 8 GiB
    FORBIDDEN_ENV_KEYS = ("password", "secret", "token", "key", "credential")

    def _parse_cpu(self, cpu_str: str) -> int:
        if cpu_str.endswith("m"):
            return int(cpu_str[:-1])
        return int(cpu_str) * 1000

    def _parse_ram(self, ram_str: str) -> int:
        if ram_str.endswith("Mi"):
            return int(ram_str[:-2])
        if ram_str.endswith("Gi"):
            return int(ram_str[:-2]) * 1024
        if ram_str.endswith("Ti"):
            return int(ram_str[:-2]) * 1024 * 1024
        return 0

    def validate(self, intent: DeploymentIntent) -> None:
        """
        Validates the intent against all policies.
        """
        violations: list[str] = []

        if not _DNS1123_LABEL.fullmatch(intent.name):
            violations.append(
                f"Invalid service name '{intent.name[:80]}': use lowercase letters, digits "
                "and '-' (start/end alphanumeric, max 63 chars)"
            )

        if intent.action == DeploymentAction.DELETE:
            if violations:
                raise SecurityViolationError(violations)
            return

        if intent.internal_port is not None and intent.internal_port < 1024:
            violations.append(f"Privileged port not allowed: {intent.internal_port} < 1024")

        if intent.image:
            if ":latest" in intent.image:
                violations.append(f"':latest' tag prohibited in image: {intent.image}")

            if not any(intent.image.startswith(reg) for reg in self.ALLOWED_REGISTRIES):
                violations.append(f"Untrusted registry. Image must start with {self.ALLOWED_REGISTRIES}")

            if not _IMAGE_REFERENCE.fullmatch(intent.image):
                violations.append(
                    f"Malformed or unpinned image reference '{intent.image[:120]}': "
                    "use registry/path:tag (explicit version tag or @sha256 digest)"
                )

            if any(db in intent.image.lower() for db in ["postgres", "mysql", "redis", "mongo"]) and not intent.storage:
                violations.append("Databases require explicit storage (e.g. storage='10Gi')")

        cpu_m = self._parse_cpu(intent.cpu)
        if cpu_m > self.MAX_CPU_MILLICORES:
            violations.append(f"CPU quota exceeded: {intent.cpu} > {self.MAX_CPU_MILLICORES}m")

        ram_mi = self._parse_ram(intent.ram)
        if ram_mi > self.MAX_RAM_MI:
            violations.append(f"RAM quota exceeded: {intent.ram} > {self.MAX_RAM_MI}Mi")

        for key in intent.env_vars:
            if any(forbidden in key.lower() for forbidden in self.FORBIDDEN_ENV_KEYS):
                violations.append(f"Potential plaintext secret in variable: {key}")

        if violations:
            raise SecurityViolationError(violations)
