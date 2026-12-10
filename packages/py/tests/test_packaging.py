"""The distribution verifier must follow the declared build backend pin."""

import runpy
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
VERIFIER = runpy.run_path(str(ROOT / "scripts/verify-python-pack"), run_name="verifier")


@unittest.skipIf(sys.version_info < (3, 11), "tomllib needs CPython 3.11")
class BackendPin(unittest.TestCase):
    def read(self, requirement: str) -> str:
        with tempfile.TemporaryDirectory() as directory:
            pyproject = Path(directory) / "pyproject.toml"
            pyproject.write_text(f'[build-system]\nrequires = ["{requirement}"]\n', encoding="utf-8")
            return VERIFIER["backend_version"](pyproject)

    def test_version_is_read_from_the_build_requirements(self) -> None:
        self.assertEqual(self.read("flit_core==99.1.0"), "99.1.0")

    def test_unpinned_backend_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.read("flit_core>=3")

    def test_development_pin_matches(self) -> None:
        version = VERIFIER["backend_version"](ROOT / "packages/py/pyproject.toml")
        pins = (ROOT / "packages/py/requirements-dev.txt").read_text(encoding="utf-8")
        self.assertRegex(pins, rf"(?m)^flit_core=={version.replace('.', '[.]')}\b")
