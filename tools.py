"""Workspace-safe file, command, and test-status tools exposed to ADK agents."""

import subprocess
import shlex
import re
from pathlib import Path
from google.adk.tools import ToolContext

WORK = Path(__file__).parent / "workspace"
ALLOWED = {"python", "pytest", "pip", "git", "ls", "cat"}


def project_folder(ctx):
    """Create and return the active project's folder under the workspace."""
    folder = (WORK / ctx.state.get("project", "project")).resolve()
    if WORK not in folder.parents and folder != WORK:
        raise ValueError("project path is outside the workspace")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def inside(ctx, name):
    """Resolve a project-relative path and reject paths outside the project."""
    folder = project_folder(ctx)
    path = (folder / name).resolve()
    if folder not in path.parents and path != folder:
        raise ValueError("path is outside the project")
    return path


def set_project(name: str, tool_context: ToolContext) -> str:
    """Set the project folder name, for example todo-app."""
    project_name = name.strip().lower().replace(" ", "-")
    if not project_name or not re.fullmatch(r"[a-zA-Z0-9_-]+", project_name):
        return "project name must contain only letters, numbers, hyphens or underscores"
    tool_context.state["project"] = project_name
    try:
        project_folder(tool_context)
    except ValueError as error:
        return str(error)
    return "ok"


def write_file(path: str, content: str, tool_context: ToolContext) -> str:
    """Create or overwrite a file in the project."""
    try:
        target = inside(tool_context, path)
    except ValueError as error:
        return str(error)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return "saved " + path


def read_file(path: str, tool_context: ToolContext) -> str:
    """Read a file from the project."""
    try:
        return inside(tool_context, path).read_text(encoding="utf-8")[:4000]
    except (ValueError, OSError) as error:
        return str(error)


def list_files(tool_context: ToolContext) -> str:
    """List project files while omitting files inside Git metadata."""
    folder = project_folder(tool_context)
    names = [str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file() and ".git" not in p.parts]
    return "\n".join(sorted(names))


def run_command(command: str, tool_context: ToolContext) -> str:
    """Run an allowlisted command in the project folder with a fixed timeout."""
    parts = shlex.split(command)
    if not parts or parts[0] not in ALLOWED:
        return "command not allowed"
    try:
        result = subprocess.run(parts, cwd=project_folder(tool_context), capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return "command timed out"
    except (OSError, ValueError) as error:
        return str(error)
    return (result.stdout + result.stderr)[-4000:] or "done"


def tests_passed(summary: str, tool_context: ToolContext) -> str:
    """Call this once all tests pass. It stops the fix loop."""
    tool_context.state["passed"] = True
    if hasattr(tool_context, "actions"):
        tool_context.actions.escalate = True
    return summary
