"""Build hook: `uv sync` runs it to generate the API clients listed in pyproject.toml.

The spec of a client is kept in openapi/<package>.json and downloaded when that file is missing.
The generated code goes into .venv (and uv's cache), never into this project or git.
"""

import json
import shutil
import tempfile
import urllib.request
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface
from openapi_generator_cli import run


class GenerateClients(BuildHookInterface):
    def initialize(self, version, build_data):
        self.output = Path(tempfile.mkdtemp(prefix="api-clients-"))
        for package, url in self.config["clients"].items():
            spec = Path(self.root, "openapi", f"{package}.json")
            if not spec.exists():
                with urllib.request.urlopen(url, timeout=30) as response:
                    content = json.load(response)
                spec.parent.mkdir(exist_ok=True)
                spec.write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

            result = run(["generate", "-g", "python", "-i", str(spec), "-o", str(self.output / package),
                          "--package-name", package, "--additional-properties", "generateSourceCodeOnly=true"])
            if result.returncode != 0:
                raise RuntimeError(f"OpenAPI Generator failed on {spec} with exit code {result.returncode}")
            # uv installs this project as editable; the clients are copied into .venv in both modes
            for key in ("force_include", "force_include_editable"):
                build_data[key][str(self.output / package / package)] = package

    def finalize(self, version, build_data, artifact_path):
        shutil.rmtree(self.output, ignore_errors=True)
