import pytest

from app.config import parse_env_line


@pytest.mark.parametrize("line,expected", [
    ("ENV=prod", ("ENV", "prod")),
    ("ENV=prod                      # dev | prod  (prod disables API docs)", ("ENV", "prod")),
    ("ADMIN_EMAILS=               # comma separated", ("ADMIN_EMAILS", "")),
    ("ADMIN_EMAILS=a@b.in,c@d.in # two admins", ("ADMIN_EMAILS", "a@b.in,c@d.in")),
    ('SMTP_PASSWORD="ab cd#ef gh"   # app password', ("SMTP_PASSWORD", "ab cd#ef gh")),
    ("SECRET=pa#ss", ("SECRET", "pa#ss")),          # a # with no space before it belongs to the value
    ("  PROVIDER = cutout ", ("PROVIDER", "cutout")),
])
def test_dotenv_lines(line, expected):
    assert parse_env_line(line) == expected


@pytest.mark.parametrize("line", ["", "   ", "# a comment", "no equals sign here"])
def test_dotenv_ignores_blank_and_comment_lines(line):
    assert parse_env_line(line) is None
