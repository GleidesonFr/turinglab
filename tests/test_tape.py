
import pytest

from backend.app.core.tape import Tape


def test_initial_tape():
    tape = Tape("aabb")

    assert tape.head == 0
    assert tape.read() == "a"
    assert tape.get_content() == ["a", "a", "b", "b"]


def test_empty_tape():
    tape = Tape()

    assert tape.head == 0
    assert tape.read() == "_"
    assert tape.get_content() == ["_"]


def test_write_symbol():
    tape = Tape("aabb")

    tape.write("X")

    assert tape.read() == "X"
    assert tape.get_content() == ["X", "a", "b", "b"]


def test_move_right():
    tape = Tape("ab")

    tape.move("D")

    assert tape.head == 1
    assert tape.read() == "b"


def test_move_left():
    tape = Tape("ab")

    tape.move("D")
    tape.move("E")

    assert tape.head == 0
    assert tape.read() == "a"


def test_expand_right():
    tape = Tape("a")

    tape.move("D")

    assert tape.head == 1
    assert tape.read() == "_"
    assert tape.get_content() == ["a", "_"]


def test_expand_left():
    tape = Tape("a")

    tape.move("E")

    assert tape.head == -1
    assert tape.read() == "_"
    assert tape.get_content() == ["_", "a"]


def test_write_negative_position():
    tape = Tape("a")

    tape.move("E")
    tape.write("X")

    assert tape.head == -1
    assert tape.read() == "X"
    assert tape.get_content() == ["X", "a"]


def test_expand_both_directions():
    tape = Tape("a")

    tape.move("E")
    tape.move("E")

    for _ in range(4):
        tape.move("D")

    assert tape.head == 2
    assert tape.get_bounds() == (-2, 2)
    assert tape.get_content() == [
        "_", "_", "a", "_", "_"
    ]


def test_invalid_direction():
    tape = Tape("a")

    with pytest.raises(ValueError):
        tape.move("S")

    assert tape.head == 0


@pytest.mark.parametrize("symbol", ["", "AB", None, 10])
def test_invalid_symbol(symbol):
    tape = Tape("a")

    with pytest.raises(ValueError):
        tape.write(symbol)

    assert tape.read() == "a"


def test_snapshot_independence():
    tape = Tape("ab")

    snapshot = tape.snapshot()

    tape.write("X")
    tape.move("D")

    assert snapshot["head"] == 0
    assert snapshot["cells"][0] == "a"
    assert snapshot["content"] == ["a", "b"]

    assert tape.head == 1
    assert tape.get_content() == ["X", "b"]


def test_reset_tape():
    tape = Tape("ab")

    tape.move("E")
    tape.write("X")

    tape.reset("bb")

    assert tape.head == 0
    assert tape.get_bounds() == (0, 1)
    assert tape.get_content() == ["b", "b"]


def test_large_expansion():
    tape = Tape("a")

    for _ in range(1000):
        tape.move("E")

    tape.write("X")

    assert tape.head == -1000
    assert tape.read() == "X"
    assert tape.get_bounds() == (-1000, 0)
    assert len(tape.get_content()) == 1001

    for _ in range(2000):
        tape.move("D")

    assert tape.head == 1000
    assert tape.read() == "_"
    assert tape.get_bounds() == (-1000, 1000)
    assert len(tape.get_content()) == 2001
