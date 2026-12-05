"""A transcript.json of another shape must not break the session list or forking a session."""
from __future__ import annotations

import json

import pytest

from freehand import session

CONTENTS = [
    '[{"role": "user", "content": "hello from a bare list"}]',
    "null",
    "{}",
    '{"items": 5}',
    '{"items": [1]}',
]


@pytest.mark.parametrize("content", CONTENTS)
def test_session_list_survives_a_transcript_of_another_shape(tmp_path, content):
    titled = session.create(tmp_path, interactive=True)
    session.set_title(titled, "Healthy")
    (titled / "messages.json").write_text('[{"time": 1, "text": "hello"}]')
    untitled = session.create(tmp_path, interactive=True)          # no title, as with session_titles off
    (untitled / "messages.json").write_text('[{"time": 1, "text": "hi"}]')
    (untitled / "transcript.json").write_text(content)
    rows = session.all_sessions()
    assert sorted(row["id"] for row in rows) == sorted([titled.name, untitled.name])
    by_id = {row["id"]: row for row in rows}
    assert by_id[titled.name]["title"] == "Healthy"
    expected = "hello from a bare list" if content.startswith("[") else ""
    assert by_id[untitled.name]["title"] == expected


@pytest.mark.parametrize("content", CONTENTS)
def test_fork_survives_a_transcript_of_another_shape(tmp_path, content):
    saved = session.create(tmp_path, interactive=True)
    (saved / "messages.json").write_text('[{"time": 1, "text": "hi"}]')
    (saved / "transcript.json").write_text(content)
    copy = session.fork(saved)                                     # what --resume ID --fork does
    items = json.loads((copy / "transcript.json").read_text(encoding="utf-8"))["items"]
    if content.startswith("["):
        assert items == [{"role": "user", "content": "hello from a bare list"}]
    else:
        assert items == []
