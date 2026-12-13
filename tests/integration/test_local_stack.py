"""起動中の 4 サービスに対する確認。先に `docker compose up -d` を実行する。"""

import os
import subprocess
import urllib.request
import uuid

import psycopg
import pytest

from scripts import check_services as cs
from tests.conftest import OVERRIDABLE, ROOT

pytestmark = pytest.mark.integration


def compose(*args, env=None):
    clean = {k: v for k, v in os.environ.items() if k not in OVERRIDABLE}
    return subprocess.run(
        ["docker", "compose", *args],
        cwd=ROOT,
        env=clean | (env or {}),
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def password():
    return cs.load_password("POSTGRES_PASSWORD")


def connect(port=5432, secret=None):
    return psycopg.connect(
        host="127.0.0.1",
        port=port,
        user="arxiv",
        dbname="arxiv",
        password=secret or password(),
        autocommit=True,
    )


def opensearch(method, path, body=None):
    request = urllib.request.Request(
        f"http://127.0.0.1:9200{path}",
        method=method,
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode()


def test_check_services_succeeds():
    assert cs.main() == 0


@pytest.mark.parametrize(
    "url", ["http://127.0.0.1:5601/", "http://127.0.0.1:3000/login"]
)
def test_web_screens_are_served(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        assert response.status == 200


def test_ports_listen_only_on_loopback():
    for service, port in [
        ("postgres", 5432),
        ("opensearch", 9200),
        ("dashboards", 5601),
        ("grafana", 3000),
    ]:
        assert compose("port", service, str(port)).strip() == f"127.0.0.1:{port}"


def test_data_survives_down_and_up():
    name = f"it_{uuid.uuid4().hex[:8]}"
    with connect() as conn:
        conn.execute(f"CREATE TABLE {name} (v vector(3))")
        conn.execute(f"INSERT INTO {name} VALUES ('[1,2,3]')")
    opensearch("PUT", f"/{name}/_doc/1?refresh=true", b'{"title": "persist"}')
    try:
        compose("down")
        compose("up", "-d", "--wait")
        with connect() as conn:
            assert conn.execute(f"SELECT count(*) FROM {name}").fetchone() == (1,)
        assert "persist" in opensearch("GET", f"/{name}/_doc/1")
    finally:
        with connect() as conn:
            conn.execute(f"DROP TABLE IF EXISTS {name}")
        opensearch("DELETE", f"/{name}?ignore_unavailable=true")


@pytest.mark.parametrize(
    "secret", [None, "it-other-password"], ids=["default", "env-file"]
)
def test_fresh_stack_uses_default_or_env_file_password(tmp_path, secret):
    """開発用とは別の project とポートで起動し、そのボリュームだけを消す。"""
    env_file = tmp_path / ".env"
    env_file.write_text(
        f"POSTGRES_PASSWORD={secret}\nGRAFANA_ADMIN_PASSWORD={secret}\n"
        if secret
        else ""
    )
    override = tmp_path / "ports.yaml"
    override.write_text(
        "services:\n"
        '  postgres:\n    ports: !override ["127.0.0.1:15432:5432"]\n'
        '  grafana:\n    ports: !override ["127.0.0.1:13000:3000"]\n'
    )
    args = ["-p", "arxiv-it", "--env-file", str(env_file)]
    args += ["-f", "compose.yaml", "-f", str(override)]
    expected = secret or "localdev"
    try:
        compose(*args, "up", "-d", "--wait", "postgres", "grafana")
        with connect(port=15432, secret=expected) as conn:
            assert conn.execute("SELECT '[1,2,3]'::vector").fetchone()
        cs.get_json("http://127.0.0.1:13000/api/org", auth=("admin", expected))
    finally:
        compose(*args, "down", "-v")
