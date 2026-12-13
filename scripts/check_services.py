"""ローカルの 4 サービスに接続できるかを確認する。

使い方: uv run python scripts/check_services.py
"""

import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from functools import partial
from pathlib import Path

import psycopg

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
LOCAL_DEFAULT = "localdev"
TIMEOUT_SECONDS = 120
RETRY_SECONDS = 3
HEAP_BYTES = 512 * 1024**2
OPENSEARCH_URL = "http://127.0.0.1:9200"
DASHBOARDS_URL = "http://127.0.0.1:5601"
GRAFANA_URL = "http://127.0.0.1:3000"


class CheckError(Exception):
    """接続はできたが、期待する状態でない。"""


class AuthError(CheckError):
    """認証の失敗。待っても直らず、くり返すとログインが止められるので再試行しない。"""


def load_password(
    name: str, environ: Mapping[str, str] = os.environ, env_file=ENV_FILE
) -> str:
    """環境変数、.env、ローカル専用の既定値の順に読む（compose と同じ順）。"""
    value = environ.get(name)
    if value is None and env_file.is_file():
        for line in env_file.read_text().splitlines():
            key, separator, raw = line.partition("=")
            if separator and key.strip() == name:
                value = raw.strip().strip("\"'")
    return value or LOCAL_DEFAULT


def get_json(url: str, auth: tuple[str, str] | None = None) -> dict:
    request = urllib.request.Request(url)
    if auth:
        token = base64.b64encode(":".join(auth).encode()).decode()
        request.add_header("Authorization", f"Basic {token}")
    # ローカルへの接続なので、環境変数のプロキシは使わない。
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=5) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 401:
            raise AuthError("パスワードが違います（README を参照）") from error
        raise


def check_postgres(password: str) -> None:
    try:
        connection = psycopg.connect(
            host="127.0.0.1",
            port=5432,
            user="arxiv",
            dbname="arxiv",
            password=password,
            connect_timeout=5,
        )
    except psycopg.OperationalError as error:
        if "password authentication failed" in str(error):
            raise AuthError("パスワードが違います（README を参照）") from error
        raise
    with connection:
        connection.execute("CREATE TEMP TABLE check_vector (v vector(3))")
        connection.execute("INSERT INTO check_vector VALUES ('[1,0,0]'), ('[0,1,0]')")
        row = connection.execute(
            "SELECT count(*) FROM "
            "(SELECT v FROM check_vector ORDER BY v <-> '[1,0,0]' LIMIT 1) t"
        ).fetchone()
    if row != (1,):
        raise CheckError("ベクトルの類似検索の結果がありません")


def check_opensearch() -> None:
    status = get_json(f"{OPENSEARCH_URL}/_cluster/health")["status"]
    if status not in ("green", "yellow"):
        raise CheckError(f"クラスタの状態が {status} です")
    for node in get_json(f"{OPENSEARCH_URL}/_nodes/jvm")["nodes"].values():
        heap = node["jvm"]["mem"]["heap_max_in_bytes"]
        if heap != HEAP_BYTES:
            raise CheckError(f"ヒープの上限が {heap // 1024**2}MB です（期待は 512MB）")


def check_dashboards() -> None:
    state = get_json(f"{DASHBOARDS_URL}/api/status")["status"]["overall"]["state"]
    if state != "green":
        raise CheckError(f"全体の状態が {state} です")


def check_grafana(password: str) -> None:
    get_json(f"{GRAFANA_URL}/api/org", auth=("admin", password))


def run(
    checks: Mapping[str, Callable[[], None]],
    clock=time,
    secrets: list[str] | None = None,
) -> int:
    """全サービスを確認する。準備中は、全体で 120 秒まで待つ。"""
    deadline = clock.time() + TIMEOUT_SECONDS
    failed = False
    for name, check in checks.items():
        while True:
            try:
                check()
            except Exception as error:  # noqa: BLE001 理由を表示して次へ進む
                retryable = not isinstance(error, AuthError)
                if retryable and clock.time() < deadline:
                    clock.sleep(RETRY_SECONDS)
                    continue
                reason = str(error).strip().replace("\n", " ") or type(error).__name__
                for secret in secrets or []:
                    reason = reason.replace(secret, "***")
                print(f"NG {name}: {reason}")
                failed = True
            else:
                print(f"OK {name}")
            break
    return 1 if failed else 0


def main() -> int:
    postgres_password = load_password("POSTGRES_PASSWORD")
    grafana_password = load_password("GRAFANA_ADMIN_PASSWORD")
    checks = {
        "postgres": partial(check_postgres, postgres_password),
        "opensearch": check_opensearch,
        "dashboards": check_dashboards,
        "grafana": partial(check_grafana, grafana_password),
    }
    return run(checks, secrets=[postgres_password, grafana_password])


if __name__ == "__main__":
    sys.exit(main())
