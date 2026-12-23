"""scripts/add_key.py: puts a key into .env without showing it or breaking the file."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import add_key  # noqa: E402

EXAMPLE = "# copy me — nothing required\nGEMINI_API_KEY=\nGEMINI_IMAGE_MODEL=m\nFAL_KEY=\n"


@pytest.fixture()
def root(tmp_path, monkeypatch):
    (tmp_path / ".env.example").write_text(EXAMPLE, encoding="utf-8")
    monkeypatch.setattr(add_key, "ROOT", tmp_path)
    return tmp_path


def _run(monkeypatch, typed, argv=()):
    monkeypatch.setattr(add_key, "ask", lambda name: typed)
    return add_key.main(list(argv))


def test_creates_env_and_never_prints_the_key(root, monkeypatch, capsys):
    assert _run(monkeypatch, "  secret-123  ") == 0
    data = (root / ".env").read_bytes()
    assert not data.startswith(b"\xef\xbb\xbf") and "GEMINI_API_KEY=secret-123" in data.decode("utf-8").splitlines()
    assert "—" in data.decode("utf-8") and "secret-123" not in capsys.readouterr().out


def test_replaces_the_old_key_and_keeps_other_settings(root, monkeypatch):
    (root / ".env").write_text("BRAND_NAME=Mine\nFAL_KEY=old\n", encoding="utf-8")
    assert _run(monkeypatch, "new", ["fal"]) == 0
    assert (root / ".env").read_text(encoding="utf-8").splitlines() == ["BRAND_NAME=Mine", "FAL_KEY=new"]
    _run(monkeypatch, "g1")
    assert (root / ".env").read_text(encoding="utf-8").splitlines()[-1] == "GEMINI_API_KEY=g1"


@pytest.mark.parametrize("typed", ["", "two words", "\x16"])
def test_a_bad_paste_changes_nothing(root, monkeypatch, typed, capsys):
    assert _run(monkeypatch, typed) == 1
    assert not (root / ".env").exists() and "right-click" in capsys.readouterr().out
