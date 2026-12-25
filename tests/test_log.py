import pytest

import log


@pytest.fixture
def log_file(tmp_path, monkeypatch):
    path = tmp_path / "log.txt"
    monkeypatch.setattr(log, "path", str(path))
    monkeypatch.setattr(log, "stamp", lambda: "+5s")
    return path


def test_lines_are_stamped_and_appended(log_file, capsys):
    log.write("first")
    log.write("second", ValueError("broken"))
    assert log_file.read_text() == "+5s first\n+5s second\nValueError: broken\n"
    assert "first" in capsys.readouterr().out


def test_the_size_is_capped(log_file, monkeypatch):
    monkeypatch.setattr(log, "max_bytes", 100)
    for number in range(100):
        log.write(f"message {number}")
    old = log_file.with_name("log.txt.old")
    assert log_file.stat().st_size < 120
    assert old.stat().st_size < 120
    assert "message 99" in log_file.read_text()
    assert len(list(log_file.parent.iterdir())) == 2


def test_a_failing_write_does_not_raise(tmp_path, monkeypatch):
    monkeypatch.setattr(log, "path", str(tmp_path / "no" / "folder.txt"))
    log.write("still fine")


def test_nothing_is_written_without_a_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    log.write("printed only")
    assert list(tmp_path.iterdir()) == []
