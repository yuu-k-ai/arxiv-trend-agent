import re
import subprocess

from tests.conftest import ROOT

PATTERNS = {
    "アクセスキー": re.compile(r"(?<![A-Z0-9])(AKIA|ASIA)[0-9A-Z]{16}(?![A-Z0-9])"),
    "アカウント ID 入りの ARN": re.compile(r"arn:aws[\w-]*:[\w-]*:[\w-]*:\d{12}:"),
    "メールアドレス": re.compile(
        r"[\w.+-]+@(?!example\.com|anthropic\.com)[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"
    ),
}
FORBIDDEN_FILES = re.compile(
    r"(^|/)(\.env|terraform\.tfvars|[^/]*\.tfstate(\.[^/]*)?)$"
)


def repository_files():
    """コミット済みと、これからコミットできるファイル。"""
    output = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [name for name in output.split("\0") if name and (ROOT / name).is_file()]


def test_no_secret_files():
    assert [name for name in repository_files() if FORBIDDEN_FILES.search(name)] == []


def test_no_secrets_or_personal_data_in_files():
    found = []
    for name in repository_files():
        text = (ROOT / name).read_text(errors="ignore")
        found += [
            f"{name}: {label}"
            for label, regex in PATTERNS.items()
            if regex.search(text)
        ]
    assert found == []
