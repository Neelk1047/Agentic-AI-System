import pytest
import tools


class FakeContext:
    state = {"project": "test-project"}


def test_path_outside_project_is_blocked():
    with pytest.raises(ValueError):
        tools.inside(FakeContext(), "../secret.txt")


def test_write_and_read_file():
    tools.write_file("a.txt", "hello", FakeContext())
    assert tools.read_file("a.txt", FakeContext()) == "hello"


def test_bad_command_is_blocked():
    assert tools.run_command("rm -rf /", FakeContext()) == "command not allowed"


def test_project_name_rejects_path_traversal():
    context = FakeContext()
    context.state = {"project": "test-project"}
    assert "only letters" in tools.set_project("../secret", context)
    assert context.state["project"] == "test-project"


def test_project_name_is_normalized():
    context = FakeContext()
    context.state = {"project": "test-project"}
    assert tools.set_project("Todo App", context) == "ok"
    assert context.state["project"] == "todo-app"
