import urllib.error

import pytest

from scripts import check_services as cs


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def ok():
    return None


def broken():
    raise cs.CheckError("接続できません")


def test_all_ok(capsys):
    assert cs.run({"postgres": ok, "grafana": ok}, clock=FakeClock()) == 0
    assert capsys.readouterr().out == "OK postgres\nOK grafana\n"


def test_failure_does_not_stop_other_checks(capsys):
    assert cs.run({"postgres": broken, "grafana": ok}, clock=FakeClock()) == 1
    assert capsys.readouterr().out == "NG postgres: 接続できません\nOK grafana\n"


def test_retries_while_service_is_starting():
    attempts = []

    def starting():
        attempts.append(1)
        if len(attempts) < 3:
            raise ConnectionError("starting")

    assert cs.run({"opensearch": starting}, clock=FakeClock()) == 0
    assert len(attempts) == 3


def test_gives_up_after_120_seconds():
    clock = FakeClock()
    assert cs.run({"opensearch": broken}, clock=clock) == 1
    assert 120 <= clock.now < 130


def test_secrets_are_masked_in_reason(capsys):
    def leaky():
        raise cs.CheckError("bad password s3cret")

    cs.run({"postgres": leaky}, clock=FakeClock(), secrets=["s3cret"])
    assert "s3cret" not in capsys.readouterr().out


def fake_get_json(responses):
    return lambda url, auth=None: responses[url.split("9200", 1)[-1]]


@pytest.mark.parametrize(
    ("status", "heap", "passes"),
    [
        ("green", 512 * 1024**2, True),
        ("yellow", 512 * 1024**2, True),
        ("red", 512 * 1024**2, False),
        ("green", 1024**3, False),
    ],
)
def test_opensearch_health_and_heap(monkeypatch, status, heap, passes):
    responses = {
        "/_cluster/health": {"status": status},
        "/_nodes/jvm": {"nodes": {"a": {"jvm": {"mem": {"heap_max_in_bytes": heap}}}}},
    }
    monkeypatch.setattr(cs, "get_json", fake_get_json(responses))
    if passes:
        cs.check_opensearch()
    else:
        with pytest.raises(cs.CheckError):
            cs.check_opensearch()


@pytest.mark.parametrize(("state", "passes"), [("green", True), ("red", False)])
def test_dashboards_overall_state(monkeypatch, state, passes):
    response = {"status": {"overall": {"state": state}}}
    monkeypatch.setattr(cs, "get_json", lambda url, auth=None: response)
    if passes:
        cs.check_dashboards()
    else:
        with pytest.raises(cs.CheckError):
            cs.check_dashboards()


def test_grafana_uses_admin_password(monkeypatch):
    calls = []
    monkeypatch.setattr(
        cs, "get_json", lambda url, auth=None: calls.append((url, auth)) or {}
    )
    cs.check_grafana("pw")
    assert calls == [("http://127.0.0.1:3000/api/org", ("admin", "pw"))]


def test_postgres_runs_vector_search(monkeypatch):
    statements = []

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, sql):
            statements.append(sql)
            return self

        def fetchone(self):
            return (1,)

    connections = []

    def connect(**kwargs):
        connections.append(kwargs)
        return FakeConnection()

    monkeypatch.setattr(cs.psycopg, "connect", connect)
    cs.check_postgres("pw")
    assert connections[0]["host"] == "127.0.0.1"
    assert connections[0]["password"] == "pw"
    assert "vector(3)" in statements[0]
    assert "<->" in statements[-1]


@pytest.mark.parametrize(
    ("environ", "env_text", "expected"),
    [
        ({"POSTGRES_PASSWORD": "from-env"}, "POSTGRES_PASSWORD=from-file", "from-env"),
        ({}, 'POSTGRES_PASSWORD="from-file"', "from-file"),
        ({}, "POSTGRES_PASSWORD=", "localdev"),
        ({}, None, "localdev"),
    ],
)
def test_password_precedence(tmp_path, environ, env_text, expected):
    env_file = tmp_path / ".env"
    if env_text is not None:
        env_file.write_text(env_text + "\n")
    assert cs.load_password("POSTGRES_PASSWORD", environ, env_file) == expected


def test_authentication_failure_is_not_retried(capsys):
    attempts = []

    def wrong_password():
        attempts.append(1)
        raise cs.AuthError("パスワードが違います")

    assert cs.run({"grafana": wrong_password}, clock=FakeClock()) == 1
    assert len(attempts) == 1
    assert capsys.readouterr().out == "NG grafana: パスワードが違います\n"


def test_http_401_becomes_auth_error(monkeypatch):
    class Opener:
        def open(self, request, timeout):
            raise urllib.error.HTTPError(request.full_url, 401, "no", {}, None)

    monkeypatch.setattr(cs.urllib.request, "build_opener", lambda *a: Opener())
    with pytest.raises(cs.AuthError):
        cs.check_grafana("wrong")


def test_postgres_password_failure_becomes_auth_error(monkeypatch):
    def connect(**kwargs):
        raise cs.psycopg.OperationalError('password authentication failed for "arxiv"')

    monkeypatch.setattr(cs.psycopg, "connect", connect)
    with pytest.raises(cs.AuthError):
        cs.check_postgres("wrong")
