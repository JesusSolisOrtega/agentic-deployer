"""
Property-Based Testing for SecurityContextValidator.

Uses `hypothesis` to generate random deployment intents and
verify that the validator ALWAYS detects security violations
when privileged ports or :latest tags are present.
"""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.application.security_validator import SecurityContextValidator
from app.domain.exceptions import SecurityViolationError
from app.domain.models import DeploymentAction, DeploymentIntent

# ---------------------------------------------------------------------------
# Generation strategies
# ---------------------------------------------------------------------------

# Generator for valid names: DNS-1123 labels (1-30 chars, start/end alphanumeric)
valid_name = st.from_regex(r"[a-z](?:[a-z0-9\-]{0,28}[a-z0-9])?", fullmatch=True)

# Generator for K8s-style CPU requests (e.g. "100m", "500m", "1")
valid_cpu = st.sampled_from(["100m", "250m", "500m", "1", "2"])

# Generator for K8s-style RAM requests (e.g. "64Mi", "128Mi", "256Mi")
valid_ram = st.sampled_from(["64Mi", "128Mi", "256Mi", "512Mi", "1Gi"])

# Generator for safe images (allowed registry, no :latest)
safe_image = st.from_regex(r"(docker\.io/|harbor\.universidad\.edu/)[a-z]{3,10}:[0-9]+\.[0-9]+", fullmatch=True)

# Generator for unsafe images (always contains :latest)
unsafe_latest_image = st.from_regex(r"(docker\.io/|harbor\.universidad\.edu/)[a-z]{3,10}:latest", fullmatch=True)

# Generator for safe ports (>= 1024)
safe_port = st.integers(min_value=1024, max_value=65535)

# Generator for unsafe ports (< 1024, > 0)
unsafe_port = st.integers(min_value=1, max_value=1023)


# ---------------------------------------------------------------------------
# Composite strategy: DeploymentIntent as dictionary
# ---------------------------------------------------------------------------

@st.composite
def deployment_intent_dict(
    draw: st.DrawFn,
    *,
    force_unsafe_port: bool = False,
    force_latest_image: bool = False,
) -> dict:
    """
    Generates a dictionary representing a DeploymentIntent (action=CREATE).

    Allows forcing unsafe conditions to prove the validator
    detects them deterministically.
    """
    name = draw(valid_name)
    image = draw(unsafe_latest_image if force_latest_image else safe_image)
    port = draw(unsafe_port if force_unsafe_port else safe_port)
    cpu = draw(valid_cpu)
    ram = draw(valid_ram)
    env: dict[str, str] = {}

    return {
        "name": name,
        "action": "CREATE",
        "image": image,
        "internal_port": port,
        "cpu": cpu,
        "ram": ram,
        "env_vars": env,
    }


# ---------------------------------------------------------------------------
# Validator instance under test
# ---------------------------------------------------------------------------

validator = SecurityContextValidator()


# ---------------------------------------------------------------------------
# Properties
# ---------------------------------------------------------------------------

class TestSecurityContextValidator:
    """Properties that must hold true FOR ALL generated inputs."""

    @given(data=deployment_intent_dict(force_unsafe_port=True, force_latest_image=False))
    @settings(max_examples=100)
    def test_privileged_port_always_raises(self, data: dict) -> None:
        """
        PROPERTY: If the port is < 1024, the validator ALWAYS raises
        SecurityViolationError with a message about the port.
        """
        intent = DeploymentIntent(**data)

        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)

        assert any("Privileged port" in v for v in exc_info.value.violations)

    @given(data=deployment_intent_dict(force_unsafe_port=False, force_latest_image=True))
    @settings(max_examples=100)
    def test_latest_tag_always_raises(self, data: dict) -> None:
        """
        PROPERTY: If the image contains ':latest', the validator ALWAYS
        raises SecurityViolationError with a message about the tag.
        """
        intent = DeploymentIntent(**data)

        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)

        assert any(":latest" in v for v in exc_info.value.violations)

    @given(data=deployment_intent_dict(force_unsafe_port=True, force_latest_image=True))
    @settings(max_examples=100)
    def test_both_violations_detected_simultaneously(self, data: dict) -> None:
        """
        PROPERTY: If BOTH unsafe conditions are present,
        the validator detects BOTH in a single pass.
        """
        intent = DeploymentIntent(**data)

        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)

        violations = exc_info.value.violations
        assert len(violations) == 2
        assert any("Privileged port" in v for v in violations)
        assert any(":latest" in v for v in violations)

    @given(data=deployment_intent_dict(force_unsafe_port=False, force_latest_image=False))
    @settings(max_examples=100)
    def test_safe_intent_never_raises(self, data: dict) -> None:
        """
        PROPERTY: If the port is >= 1024 and the image DOES NOT contain ':latest',
        the validator NEVER raises an exception.
        """
        intent = DeploymentIntent(**data)

        # Should not raise any exception
        validator.validate(intent)

    @given(
        name=valid_name,
        image=unsafe_latest_image | st.none(),
        port=unsafe_port | st.none()
    )
    @settings(max_examples=50)
    def test_delete_action_always_passes(
        self, name: str, image: str | None, port: int | None
    ) -> None:
        """
        PROPERTY: DELETE actions NEVER raise an exception
        regardless of other fields (even if invalid).
        """
        intent = DeploymentIntent(
            name=name,
            action=DeploymentAction.DELETE,
            image=image,
            internal_port=port
        )
        # Should not raise any exception
        validator.validate(intent)

    @given(data=deployment_intent_dict())
    @settings(max_examples=50)
    def test_untrusted_registry_always_raises(self, data: dict) -> None:
        """PROPERTY: Images outside the whitelist are always rejected."""
        data["image"] = "hacker.io/miner:1.0"
        intent = DeploymentIntent(**data)
        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)
        assert any("Untrusted registry" in v for v in exc_info.value.violations)

    @given(data=deployment_intent_dict())
    @settings(max_examples=50)
    def test_hardware_quotas_always_raises(self, data: dict) -> None:
        """PROPERTY: Exceeding 4 cores or 8Gi RAM always raises violation."""
        data["cpu"] = "5"      # Equivalent to 5000m > 4000m
        data["ram"] = "10Gi"   # Equivalent to 10240Mi > 8192Mi
        intent = DeploymentIntent(**data)
        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)
        violations = exc_info.value.violations
        assert any("CPU quota exceeded" in v for v in violations)
        assert any("RAM quota exceeded" in v for v in violations)

    @given(data=deployment_intent_dict())
    @settings(max_examples=50)
    def test_secrets_in_env_always_raises(self, data: dict) -> None:
        """PROPERTY: Detecting words like 'password' or 'secret' in env_vars dictionary raises violation."""
        data["env_vars"] = {"DB_PASSWORD": "supersecret", "API_KEY": "123"}
        intent = DeploymentIntent(**data)
        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)
        violations = exc_info.value.violations
        assert any("Potential plaintext secret" in v for v in violations)

    @pytest.mark.parametrize(
        "image",
        ["docker.io/postgres:14.0", "docker.io/mysql:8.0", "docker.io/redis:7.0", "docker.io/mongo:7.0"],
    )
    def test_database_without_storage_raises(self, image: str) -> None:
        """PROPERTY: Every supported database engine without explicit storage raises violation."""
        intent = DeploymentIntent(
            name="mydb",
            action=DeploymentAction.CREATE,
            image=image,
            internal_port=5432
        )
        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)
        assert "Databases require explicit storage (e.g. storage='10Gi')" in exc_info.value.violations

    @pytest.mark.parametrize("image", ["docker.io/postgres:14.0", "docker.io/redis:7.0"])
    def test_database_with_storage_is_allowed(self, image: str) -> None:
        """Databases that declare explicit storage pass the storage policy."""
        intent = DeploymentIntent(
            name="mydb",
            action=DeploymentAction.CREATE,
            image=image,
            internal_port=5432,
            storage="10Gi",
        )
        validator.validate(intent)  # must not raise

    @pytest.mark.parametrize(
        ("ram", "expected_mi"),
        [("512Mi", 512), ("2Gi", 2048), ("1Ti", 1048576), ("abc", 0), ("", 0)],
    )
    def test_parse_ram_units(self, ram: str, expected_mi: int) -> None:
        """Unit conversion to MiB, with unknown units falling back to 0."""
        assert validator._parse_ram(ram) == expected_mi

    @pytest.mark.parametrize(("cpu", "expected_m"), [("250m", 250), ("2", 2000), ("0", 0)])
    def test_parse_cpu_units(self, cpu: str, expected_m: int) -> None:
        """Unit conversion to millicores."""
        assert validator._parse_cpu(cpu) == expected_m

    def test_ram_tib_parsing(self) -> None:
        """Test that a TiB RAM request is parsed and exceeds the quota."""
        # 1Ti is 1048576 Mi, which is > MAX_RAM_MI (8192)
        intent = DeploymentIntent(
            name="huge-app",
            action=DeploymentAction.CREATE,
            image="docker.io/app:1.0",
            internal_port=8080,
            ram="1Ti"
        )
        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)
        assert any("RAM quota exceeded" in v for v in exc_info.value.violations)

    @pytest.mark.parametrize("cpu", ["4000m", "4"])
    def test_cpu_exactly_at_quota_is_allowed(self, cpu: str) -> None:
        """Boundary: requesting exactly MAX_CPU_MILLICORES (4 cores) is within quota."""
        intent = DeploymentIntent(
            name="max-cpu-app",
            action=DeploymentAction.CREATE,
            image="docker.io/app:1.0",
            internal_port=8080,
            cpu=cpu,
        )
        validator.validate(intent)  # must not raise

    @pytest.mark.parametrize("ram", ["8192Mi", "8Gi"])
    def test_ram_exactly_at_quota_is_allowed(self, ram: str) -> None:
        """Boundary: exactly MAX_RAM_MI (8 GiB) is within quota; pins the Gi→Mi factor (1024)."""
        intent = DeploymentIntent(
            name="max-ram-app",
            action=DeploymentAction.CREATE,
            image="docker.io/app:1.0",
            internal_port=8080,
            ram=ram,
        )
        validator.validate(intent)  # must not raise

    def test_cpu_one_millicore_over_quota_raises(self) -> None:
        """Boundary: MAX_CPU_MILLICORES + 1 exceeds the quota."""
        intent = DeploymentIntent(
            name="over-cpu-app",
            action=DeploymentAction.CREATE,
            image="docker.io/app:1.0",
            internal_port=8080,
            cpu="4001m",
        )
        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)
        assert any("CPU quota exceeded" in v for v in exc_info.value.violations)




# ---------------------------------------------------------------------------
# Injection hardening (regression tests): the service name and image reach the
# operator dashboard (HTML), the generated manifest (YAML) and the filesystem.
# ---------------------------------------------------------------------------

INJECTION_NAMES = [
    '<img src=x onerror="alert(1)">',   # stored XSS in the HITL dashboard
    "../../tmp/pwn",                    # path traversal in the manifest file name
    "web\n  hostNetwork: true",          # YAML injection
    "web\n",                             # trailing newline ('$' would accept it)
    "Web",                              # uppercase is not a valid K8s name
    "redis_service",                    # underscore is not a valid K8s name
    "-web",
    "web-",
    "x" * 64,                           # longer than a DNS label
]


class TestInjectionHardening:
    @pytest.mark.parametrize("name", INJECTION_NAMES)
    @pytest.mark.parametrize("action", [DeploymentAction.CREATE, DeploymentAction.DELETE])
    def test_invalid_service_names_are_rejected(self, name: str, action: DeploymentAction) -> None:
        intent = DeploymentIntent(
            name=name, action=action, image="docker.io/library/nginx:1.25.3", internal_port=8080
        )
        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)
        assert any("Invalid service name" in v for v in exc_info.value.violations)

    @pytest.mark.parametrize(
        "image",
        [
            "docker.io/library/nginx",                                   # implicit :latest
            "docker.io/library/nginx:1.25\n          securityContext:\n            privileged: true",
            "docker.io/library/nginx:1.25\n",
            "docker.io/library/Nginx:1.25",
            "docker.io/library/nginx:",
            "docker.io/library/nginx:1.25 && rm -rf /",
        ],
    )
    def test_malformed_or_unpinned_images_are_rejected(self, image: str) -> None:
        intent = DeploymentIntent(name="web", image=image, internal_port=8080)
        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)
        assert any("Malformed or unpinned image reference" in v for v in exc_info.value.violations)

    @pytest.mark.parametrize(
        "image",
        [
            "docker.io/library/nginx:1.25.3",
            "docker.io/library/python:3.12-slim",
            "harbor.universidad.edu/congreso-ia:v1.2",
            "quay.io/org/app@sha256:" + "a" * 64,
        ],
    )
    def test_pinned_images_from_trusted_registries_are_accepted(self, image: str) -> None:
        validator.validate(DeploymentIntent(name="web", image=image, internal_port=8080))

    @given(name=valid_name)
    @settings(max_examples=100)
    def test_every_dns1123_name_is_accepted(self, name: str) -> None:
        """PROPERTY: any valid DNS-1123 label passes the naming rule."""
        validator.validate(DeploymentIntent(name=name, action=DeploymentAction.DELETE))


class TestViolationMessages:
    """The violation texts reach the requester (HTTP 422) and are explained by the agent."""

    def test_exception_message_lists_every_violation(self) -> None:
        error = SecurityViolationError(["first rule", "second rule"])
        assert error.violations == ["first rule", "second rule"]
        assert str(error) == "Security violations: first rule, second rule"

    def test_invalid_name_message_explains_the_naming_rule(self) -> None:
        intent = DeploymentIntent(name="Web_Congreso", action=DeploymentAction.DELETE)
        with pytest.raises(SecurityViolationError) as exc_info:
            validator.validate(intent)
        assert exc_info.value.violations == [
            "Invalid service name 'Web_Congreso': use lowercase letters, digits "
            "and '-' (start/end alphanumeric, max 63 chars)"
        ]
