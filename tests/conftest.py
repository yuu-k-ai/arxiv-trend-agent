import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
OVERRIDABLE = ("POSTGRES_PASSWORD", "GRAFANA_ADMIN_PASSWORD")


@pytest.fixture
def compose_config():
    """compose.yaml を展開した結果を返す。手元の .env と環境変数の影響は受けない。"""

    def run(
        env_file: str | Path = os.devnull, env: dict[str, str] | None = None
    ) -> dict:
        clean = {
            key: value
            for key, value in os.environ.items()
            if key not in OVERRIDABLE and not key.startswith("COMPOSE_")
        }
        result = subprocess.run(
            [
                "docker",
                "compose",
                "--env-file",
                str(env_file),
                "config",
                "--format",
                "json",
            ],
            cwd=ROOT,
            env=clean | (env or {}),
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(result.stdout)

    return run
