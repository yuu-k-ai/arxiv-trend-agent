import json
import re

import pytest

from tests.conftest import ROOT

BUDGET_DIR = ROOT / "infra" / "budget"


def terraform_source() -> str:
    """infra/budget の .tf を、コメントを除いてつなげる。"""
    text = "\n".join(path.read_text() for path in sorted(BUDGET_DIR.glob("*.tf")))
    return re.sub(r"(?m)^\s*#.*$", "", text)


def blocks(source: str, header: str) -> list[str]:
    """`header {` で始まるブロックの中身を返す（入れ子の波かっこに対応）。"""
    found = []
    for match in re.finditer(rf"(?m)^\s*{header}\s*\{{", source):
        depth, index = 1, match.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(source[index], 0)
            index += 1
        found.append(source[match.end() : index - 1])
    return found


def attribute(block: str, name: str) -> str:
    match = re.search(rf"(?m)^\s*{name}\s*=\s*(.+?)\s*$", block)
    assert match, f"{name} がありません"
    return match[1]


@pytest.fixture
def budget() -> str:
    found = blocks(terraform_source(), r'resource "aws_budgets_budget" "\w+"')
    assert len(found) == 1
    return found[0]


def test_budget_is_the_only_resource():
    source = terraform_source()
    assert re.findall(r'(?m)^\s*resource\s+"(\w+)"', source) == ["aws_budgets_budget"]
    assert not re.search(r"(?m)^\s*module\s", source)


def test_monthly_cost_budget_of_5_usd(budget):
    assert attribute(budget, "name") == '"arxiv-trend-agent-monthly"'
    assert attribute(budget, "budget_type") == '"COST"'
    assert attribute(budget, "time_unit") == '"MONTHLY"'
    assert attribute(budget, "limit_amount") == '"5"'
    assert attribute(budget, "limit_unit") == '"USD"'


def test_notifications(budget):
    notifications = blocks(budget, "notification")
    assert [
        (attribute(n, "notification_type"), attribute(n, "threshold"))
        for n in notifications
    ] == [
        ('"ACTUAL"', "50"),
        ('"ACTUAL"', "80"),
        ('"ACTUAL"', "100"),
        ('"FORECASTED"', "100"),
    ]
    for n in notifications:
        assert attribute(n, "comparison_operator") == '"GREATER_THAN"'
        assert attribute(n, "threshold_type") == '"PERCENTAGE"'
        assert attribute(n, "subscriber_email_addresses") == "[var.notification_email]"


def test_credits_and_refunds_are_excluded(budget):
    [cost_types] = blocks(budget, "cost_types")
    assert attribute(cost_types, "include_credit") == "false"
    assert attribute(cost_types, "include_refund") == "false"


def test_notification_email_is_sensitive_and_has_no_default():
    [variable] = blocks(terraform_source(), 'variable "notification_email"')
    assert attribute(variable, "sensitive") == "true"
    assert not re.search(r"(?m)^\s*default\s*=", variable)


def test_tfvars_example_uses_placeholder_address():
    text = (BUDGET_DIR / "terraform.tfvars.example").read_text()
    assert re.findall(r'"([^"]*@[^"]*)"', text) == ["you@example.com"]


def test_budget_policy_is_limited_to_this_budget():
    policy = json.loads((ROOT / "docs" / "iam" / "budget-policy.json").read_text())
    [statement] = policy["Statement"]
    assert statement["Resource"] == (
        "arn:aws:budgets::<ACCOUNT_ID>:budget/arxiv-trend-agent-monthly"
    )
    assert all(a.startswith("budgets:") and "*" not in a for a in statement["Action"])
