# Simple Coding Agent

A coding-agent pipeline built with Google ADK. It creates projects under
`workspace/` and can run their tests.

## 1. Set up the agent

Open PowerShell in the repository root—the folder containing `main.py`—then
create the virtual environment and install the agent dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create `.env` if it does not already exist, then open it:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

For Google AI Studio, create an API key at
[Google AI Studio API keys](https://aistudio.google.com/apikey). Set the key
and a model that AI Studio currently shows as available to your account:

```env
GATEWAY_API_KEY=your-key
GATEWAY_MODEL=gemini/<model-id>
GATEWAY_BASE_URL=
REPO_URL=
```

For example, if AI Studio lists `gemini-3.5-flash-lite`, set
`GATEWAY_MODEL=gemini/gemini-3.5-flash-lite`. Gemini uses Google's default API
endpoint, so leave `GATEWAY_BASE_URL` blank. The base URL is only needed for
an OpenAI-compatible provider. Keep `.env` private; never commit or share the
API key.

Gemini requests are paced to reduce free-tier rate-limit errors, have a
60-second request timeout, and retry transient failures. Free-tier models and
quotas can change; see Google's [pricing and terms](https://aistudio.google.com/docs/pricing)
before sending private or sensitive source code.

## 2. Run the coding agent

From the repository root, provide a project request:

```powershell
.\.venv\Scripts\python.exe main.py "Build a small todo application"
```

The agent plans, writes, tests, and reports on the generated project. Generated
files are placed in `workspace\<project-name>`. The agent may initialize and
commit a Git repository; if `REPO_URL` is set, it may also attempt to push, so
ensure the remote repository exists and you have permission.

## 3. Run a generated web application

For the generated Todo application, install its dependencies and start Flask:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\workspace\todo-app\requirements.txt
Set-Location .\workspace\todo-app
..\..\.venv\Scripts\python.exe app.py
```

Keep the terminal open while the server is running, then open
<http://127.0.0.1:5000> in your browser. Press **Ctrl+C** in the terminal to
stop it.

## 4. Run tests

Run the coding agent's own tests from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
```

Run the generated Todo application's tests from its project folder:

```powershell
Set-Location .\workspace\todo-app
..\..\.venv\Scripts\python.exe -m pytest -q tests
```

Running the two suites from their respective folders keeps pytest from mixing
the agent's tests with tests belonging to generated projects.

## Submission documents

- [System architecture and component diagrams](.github/modernize/assessment/engines/facts/architecture-diagram.md)
- [Agent framework and Skills research](docs/framework-research.md)
- [Submission checklist and remaining manual steps](docs/submission-checklist.md)
- [Curated source archive](submission/simple-coding-agent-source.zip)
