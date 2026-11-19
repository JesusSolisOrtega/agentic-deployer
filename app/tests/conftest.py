import atexit
import os
import shutil
import tempfile

from hypothesis import HealthCheck, settings

# Isolate the test suite from the developer's real SQLite database: some tests wipe the
# `deployments` table, so they must never touch ./agentic_deployer.db. This runs before
# any test module imports app.infrastructure.main (which reads DATABASE_PATH at import).
_TEST_DB_DIR = tempfile.mkdtemp(prefix="agentic_deployer_tests_")
atexit.register(shutil.rmtree, _TEST_DB_DIR, ignore_errors=True)
os.environ["DATABASE_PATH"] = os.path.join(_TEST_DB_DIR, "test.db")
# Same for the manifests written by FakeK8sAdapter on approval (default ./outputs).
os.environ["MANIFESTS_DIR"] = os.path.join(_TEST_DB_DIR, "outputs")

# Global profile so Hypothesis doesn't fail due to mutmut's isolated/parallel executors
settings.register_profile(
    "mutmut_profile",
    suppress_health_check=[HealthCheck.differing_executors]
)

# Load profile automatically
settings.load_profile("mutmut_profile")
