"""Fast bundling for the shared Lambda layer.

Two things make `cdk synth` slow with `Code.from_asset(".", bundling=Docker)`:
the default asset hash walks the whole repo (.venv, cdk.out, ...), and any change
anywhere re-runs pip inside Docker. This module fixes both:

* `compute_layer_hash()` hashes only the layer's real inputs.
* `LocalLayerBundler` builds the layer with the host's pip (Linux wheels) and
  returns False on any failure so CDK falls back to the Docker bundler.
"""
import hashlib
import os
import shutil
import subprocess
import sys

import jsii
from aws_cdk import ILocalBundling

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIREMENTS = os.path.join("shared", "python", "requirements.txt")
COPY_DIRS = [
    (os.path.join("shared", "python", "shared"), os.path.join("python", "shared")),
]
IGNORED = shutil.ignore_patterns("__pycache__", "*.pyc")

# Must match the Lambda runtime used in RootStack / BaseLambdaConstruct
PYTHON_VERSION = "3.11"

# Bump to force a layer rebuild when the bundling logic itself changes.
BUNDLING_VERSION = "1"


def compute_layer_hash() -> str:
    """Returns a hash of the layer's real inputs: requirements.txt, the shared package and BUNDLING_VERSION."""
    digest = hashlib.sha256(BUNDLING_VERSION.encode())
    files = [os.path.join(PROJECT_ROOT, REQUIREMENTS)]
    for source, _ in COPY_DIRS:
        for current, dirs, names in os.walk(os.path.join(PROJECT_ROOT, source)):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            files.extend(
                os.path.join(current, n) for n in sorted(names) if not n.endswith(".pyc")
            )
    for path in files:
        digest.update(os.path.relpath(path, PROJECT_ROOT).replace("\\", "/").encode())
        with open(path, "rb") as f:
            digest.update(f.read())
    return digest.hexdigest()


@jsii.implements(ILocalBundling)
class LocalLayerBundler:
    """Builds the layer on the host without Docker; returns False so CDK falls back to Docker on failure."""

    def try_bundle(self, output_dir: str, options) -> bool:
        try:
            target = os.path.join(output_dir, "python")
            os.makedirs(target, exist_ok=True)
            subprocess.run(
                [
                    sys.executable, "-m", "pip", "install",
                    "-r", os.path.join(PROJECT_ROOT, REQUIREMENTS),
                    "-t", target,
                    # Lambda runs on Linux, so install Linux wheels even when running on Windows
                    "--platform", "manylinux2014_x86_64",
                    "--implementation", "cp",
                    "--python-version", PYTHON_VERSION,
                    "--only-binary=:all:",
                    "--disable-pip-version-check",
                    "--quiet",
                ],
                check=True,
            )
            # Host-OS console-script launchers are useless in a Linux layer
            shutil.rmtree(os.path.join(target, "bin"), ignore_errors=True)
            for current, dirs, _ in os.walk(target):
                for d in [d for d in dirs if d == "__pycache__"]:
                    shutil.rmtree(os.path.join(current, d), ignore_errors=True)
                    dirs.remove(d)
            for source, dest in COPY_DIRS:
                shutil.copytree(
                    os.path.join(PROJECT_ROOT, source),
                    os.path.join(output_dir, dest),
                    ignore=IGNORED,
                    dirs_exist_ok=True,
                )
            return True
        except Exception as error:
            print(f"Local layer bundling failed, falling back to Docker: {error}", file=sys.stderr)
            shutil.rmtree(output_dir, ignore_errors=True)
            os.makedirs(output_dir, exist_ok=True)
            return False
