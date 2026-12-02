# Architecture Diagram

This document describes the current Simple Coding Agent implementation, not a
proposed production architecture. It is based on the checked-in Python source
and dependency manifest.

## Application Architecture

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
```mermaid
flowchart TD
    subgraph Client["Local User"]
        Request["Command line request"]
    end
    subgraph Runtime["Python Agent Runtime"]
        Runner["Google ADK Runner"]
        Plan["Planner agent"]
        Code["Coder agent"]
        TestLoop["Testing loop"]
        Tester["Tester agent"]
        Deploy["Deployment agent"]
        Tools["Python project tools"]
        Session["In-memory session"]
        ModelConfig["Selected model client"]
    end
    subgraph ModelAccess["Model Access"]
        Gemini["Native Gemini client"]
        OpenAICompat["LiteLLM OpenAI-compatible client"]
        GeminiAPI["Google Gemini API"]
        Gateway["Configured compatible endpoint"]
    end
    subgraph Workspace["Local Project Workspace"]
        Files["Generated project files"]
        Process["Python and Git subprocesses"]
    end

    Request -->|"starts run"| Runner
    Runner -->|"creates"| Session
    Runner -->|"runs in order"| Plan
    Plan -->|"passes plan"| Code
    Code -->|"passes files"| TestLoop
    TestLoop -->|"repeats tester"| Tester
    TestLoop -->|"continues after success"| Deploy
    Plan -->|"model requests"| ModelConfig
    Code -->|"model requests"| ModelConfig
    Tester -->|"model requests"| ModelConfig
    Deploy -->|"model requests"| ModelConfig
    ModelConfig -->|"Gemini configuration"| Gemini
    Gemini -->|"HTTPS"| GeminiAPI
    ModelConfig -->|"compatible configuration"| OpenAICompat
    OpenAICompat -->|"HTTPS"| Gateway
    Plan -->|"calls tools"| Tools
    Code -->|"calls tools"| Tools
    Tester -->|"calls tools"| Tools
    Deploy -->|"calls tools"| Tools
    Tools -->|"reads and writes"| Files
    Tools -->|"runs allowed commands"| Process
    Process -->|"tests and Git operations"| Files
```

### Technology Stack Summary

| Layer | Technology | Version observed | Purpose |
|---|---|---:|---|
| Language/runtime | Python | 3.13 in the inspected environment | Runs the agent and project tools |
| Agent framework | Google ADK | 2.15.1 | Defines agents, sequential orchestration, loop, runner, and sessions |
| Google model client | Google GenAI through ADK `Gemini` | Installed with ADK; version is environment-managed | Calls Gemini directly when configured |
| Compatible model client | LiteLLM | 1.111.1 | Calls OpenAI-compatible endpoints |
| Configuration | python-dotenv | 1.2.4 | Loads local `.env` values |
| Tests | pytest | 9.2.0 | Runs the agent's unit tests |
| Workspace storage | Local filesystem | N/A | Stores generated project files |

Dependency versions are observations from the development virtual environment,
not pinned versions: `requirements.txt` currently lists package names without
version constraints.

### Data Storage & External Services

The agent has no database. ADK's `InMemorySessionService` stores session state
only in process memory for a single run, while generated project files are
written beneath `workspace/<project-name>`. Model calls go either to Google's
Gemini API using the native ADK client or to an OpenAI-compatible endpoint
through LiteLLM. The tools can start allowed local Python, pytest, pip, Git, and
file-list/read commands as subprocesses.

### Key Architectural Decisions

- Uses ADK's `SequentialAgent` to order planning, coding, testing, and
  deployment, with a bounded `LoopAgent` around testing.
- Shares one model client across the agents in a run. Gemini requests are
  paced locally to reduce free-tier rate-limit responses; this is not a
  cross-process quota coordinator.
- Restricts project file paths to the workspace and command names to an
  allowlist, but generated code and subprocess behavior still require
  appropriate user review before use.

## Component Relationships

<!-- mermaid-checked: no \n, no em-dash/en-dash, no {} in labels, subgraphs are id["label"], arrows are -->|"label"|, all subgraphs closed by end, ids unique -->
```mermaid
flowchart LR
    subgraph cPresentation["Presentation"]
        cCli["main.py command line"]
    end
    subgraph cOrchestration["Agent Orchestration"]
        cRun["run request"]
        cAdkRunner["ADK Runner"]
        cPlanner["Planner LlmAgent"]
        cCoder["Coder LlmAgent"]
        cLoop["LoopAgent"]
        cTester["Tester LlmAgent"]
        cDeployer["Deployer LlmAgent"]
        cSession["InMemorySessionService"]
        cModelConfig["build_model selector"]
    end
    subgraph cTools["Tools and Skills"]
        cSkill["load_skill"]
        cProject["set_project"]
        cFileTools["read write list tools"]
        cCommand["run_command"]
        cPassed["tests_passed"]
    end
    subgraph cInfrastructure["Infrastructure"]
        cWorkspace["workspace filesystem"]
        cSubprocess["Allowed subprocess commands"]
        cGemini["ADK Gemini client"]
        cLite["LiteLLM client"]
        cServices["Model API endpoint"]
    end

    cCli -->|"validates request"| cRun
    cRun -->|"starts"| cAdkRunner
    cRun -->|"creates"| cSession
    cAdkRunner -->|"invokes"| cPlanner
    cAdkRunner -->|"invokes after plan"| cCoder
    cAdkRunner -->|"invokes test loop"| cLoop
    cLoop -->|"runs tester"| cTester
    cTester -->|"signals success"| cPassed
    cAdkRunner -->|"invokes after tests"| cDeployer
    cPlanner -->|"loads instructions"| cSkill
    cCoder -->|"loads instructions"| cSkill
    cTester -->|"loads instructions"| cSkill
    cDeployer -->|"loads instructions"| cSkill
    cPlanner -->|"selects project"| cProject
    cCoder -->|"creates and reads files"| cFileTools
    cTester -->|"reads files and runs tests"| cFileTools
    cTester -->|"runs tests"| cCommand
    cDeployer -->|"runs deployment commands"| cCommand
    cProject -->|"creates directory"| cWorkspace
    cFileTools -->|"reads and writes"| cWorkspace
    cCommand -->|"executes from project folder"| cSubprocess
    cPlanner -->|"model call"| cModelConfig
    cCoder -->|"model call"| cModelConfig
    cTester -->|"model call"| cModelConfig
    cDeployer -->|"model call"| cModelConfig
    cModelConfig -->|"Gemini configuration"| cGemini
    cGemini -->|"Gemini provider"| cServices
    cModelConfig -->|"compatible configuration"| cLite
    cLite -->|"OpenAI-compatible provider"| cServices
```

### Component Inventory

| Component | Layer | Type | Responsibility |
|---|---|---|---|
| `main.py` command line | Presentation | CLI entry point | Reads the user's project request and starts an async run |
| `run` | Orchestration | Async function | Creates an in-memory session, runner, and prints progress/events |
| Planner | Orchestration | ADK `LlmAgent` | Produces a plan and chooses a workspace project name |
| Coder | Orchestration | ADK `LlmAgent` | Writes the planned project files |
| Tester | Orchestration | ADK `LlmAgent` | Runs project tests and attempts to fix failures |
| Testing loop | Orchestration | ADK `LoopAgent` | Repeats testing up to its configured iteration limit |
| Deployer | Orchestration | ADK `LlmAgent` | Follows deployment skill instructions after the test loop |
| `load_skill` | Tools and skills | Python tool | Reads a named `SKILL.md` instruction file |
| Project/file tools | Tools and skills | Python tools | Select a project folder and read, write, or list project files |
| `run_command` | Tools and skills | Python tool | Starts an allowlisted command in the project directory |
| `tests_passed` | Tools and skills | Python tool | Marks success in session state and requests loop escalation |
| `build_model` | Infrastructure | Model factory | Selects Gemini or LiteLLM from environment configuration |
| `RateLimitedGemini` | Infrastructure | ADK model subclass | Adds per-instance pacing for Gemini model requests |
| LiteLLM model | Infrastructure | Model adapter | Connects to an OpenAI-compatible endpoint |
| Workspace | Infrastructure | Local filesystem | Holds generated code and project data |

