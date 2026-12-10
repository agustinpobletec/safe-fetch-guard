"""Check the release SBOM generator against synthetic distributions."""

import hashlib
import io
from pathlib import Path
import runpy
import tarfile
import tempfile
import unittest
import zipfile

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "generate-python-sbom"
build = runpy.run_path(str(SCRIPT))["build"]


def metadata(version: str = "1.2.3", extra_lines: tuple[str, ...] = ()) -> bytes:
    lines = [
        "Metadata-Version: 2.4",
        "Name: safe-fetch-guard",
        f"Version: {version}",
        "License-Expression: Apache-2.0",
        'Requires-Dist: requests>=2.31,<3 ; extra == "requests"',
        *extra_lines,
    ]
    return ("\n".join(lines) + "\n").encode()


def write_dist(directory: Path, wheel: bytes, sdist: bytes) -> None:
    with zipfile.ZipFile(directory / "pkg-1.2.3-py3-none-any.whl", "w") as archive:
        archive.writestr("pkg-1.2.3.dist-info/METADATA", wheel)
    with tarfile.open(directory / "pkg-1.2.3.tar.gz", "w:gz") as archive:
        info = tarfile.TarInfo("pkg-1.2.3/PKG-INFO")
        info.size = len(sdist)
        archive.addfile(info, io.BytesIO(sdist))


class SbomTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def test_describes_both_artifacts_and_only_optional_dependencies(self) -> None:
        write_dist(self.directory, metadata(), metadata())
        document = build(self.directory)
        root = document["metadata"]["component"]
        self.assertEqual(root["purl"], "pkg:pypi/safe-fetch-guard@1.2.3")
        digests = {item["name"]: item["hashes"][0]["content"] for item in root["components"]}
        self.assertEqual(digests, {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in self.directory.iterdir()
        })
        (dependency,) = document["components"]
        self.assertEqual((dependency["name"], dependency["scope"]), ("requests", "optional"))
        self.assertEqual(document, build(self.directory))

    def test_rejects_a_required_runtime_dependency(self) -> None:
        for line in ("Requires-Dist: idna>=3", 'Requires-Dist: idna ; python_version < "3.12"'):
            with self.subTest(line=line):
                payload = metadata(extra_lines=(line,))
                write_dist(self.directory, payload, payload)
                with self.assertRaisesRegex(ValueError, "runtime requirement"):
                    build(self.directory)

    def test_rejects_disagreeing_or_extra_artifacts(self) -> None:
        write_dist(self.directory, metadata(), metadata("1.2.4"))
        with self.assertRaisesRegex(ValueError, "disagree"):
            build(self.directory)
        write_dist(self.directory, metadata(), metadata())
        (self.directory / "other.whl").write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "exactly one wheel"):
            build(self.directory)


if __name__ == "__main__":
    unittest.main()
