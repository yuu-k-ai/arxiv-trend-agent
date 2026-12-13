import pytest

from tests.conftest import ROOT

SERVICES = {"postgres", "opensearch", "dashboards", "grafana"}


@pytest.fixture
def services(compose_config):
    return compose_config()["services"]


def test_only_the_four_services(services):
    assert set(services) == SERVICES


def test_ports_are_published_only_on_loopback(services):
    published = {
        name: [(port["host_ip"], port["published"]) for port in service["ports"]]
        for name, service in services.items()
    }
    assert published == {
        "postgres": [("127.0.0.1", "5432")],
        "opensearch": [("127.0.0.1", "9200")],
        "dashboards": [("127.0.0.1", "5601")],
        "grafana": [("127.0.0.1", "3000")],
    }


def test_image_versions_are_pinned(services):
    assert {name: service["image"] for name, service in services.items()} == {
        "postgres": "pgvector/pgvector:1.0.0-pg18",
        "opensearch": "opensearchproject/opensearch:3.10.1",
        "dashboards": "opensearchproject/opensearch-dashboards:3.10.0",
        "grafana": "grafana/grafana:13.3.3",
    }


def test_opensearch_is_single_node_with_512mb_heap(services):
    env = services["opensearch"]["environment"]
    assert env["OPENSEARCH_JAVA_OPTS"] == "-Xms512m -Xmx512m"
    assert env["discovery.type"] == "single-node"


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_every_service_has_healthcheck(services, name):
    assert services[name]["healthcheck"]["test"]


@pytest.mark.parametrize(
    ("name", "target"),
    [
        ("postgres", "/var/lib/postgresql"),
        ("opensearch", "/usr/share/opensearch/data"),
        ("grafana", "/var/lib/grafana"),
    ],
)
def test_data_is_stored_in_named_volume(services, name, target):
    mounts = {m["target"]: m["type"] for m in services[name]["volumes"]}
    assert mounts[target] == "volume"


def passwords(config):
    services = config["services"]
    return (
        services["postgres"]["environment"]["POSTGRES_PASSWORD"],
        services["grafana"]["environment"]["GF_SECURITY_ADMIN_PASSWORD"],
    )


def test_local_defaults_without_env_file(compose_config):
    assert passwords(compose_config()) == ("localdev", "localdev")


def test_env_file_overrides_passwords(compose_config, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("POSTGRES_PASSWORD=pg-test\nGRAFANA_ADMIN_PASSWORD=gf-test\n")
    assert passwords(compose_config(env_file=env_file)) == ("pg-test", "gf-test")


def test_env_example_lists_passwords_and_no_aws_credentials():
    text = (ROOT / ".env.example").read_text()
    assert "POSTGRES_PASSWORD=" in text
    assert "GRAFANA_ADMIN_PASSWORD=" in text
    assert "AWS_" not in text


def test_compose_file_says_defaults_are_local_only():
    assert "ローカル専用" in (ROOT / "compose.yaml").read_text()
