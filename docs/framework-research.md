# Agent Framework and Skills Research

Prepared for the Agentic AI System submission. Reviewed 2026-12-02 against
the official documentation linked below. This is a high-level comparison, not
a benchmark or a claim that every framework was installed and executed.

## Executive summary

This project selects **Google Agent Development Kit (ADK)**. Its Python API
provides agents, tools, sessions, runners, and multi-agent workflow primitives;
those map directly to this project's planner, coder, tester, and deployer
pipeline. The project currently uses ADK `SequentialAgent` and `LoopAgent`,
`InMemorySessionService`, native Gemini access, and LiteLLM for OpenAI-compatible
providers.

The current implementation is a prototype. It is not a production sandbox:
the tool command allowlist is not a substitute for OS-level isolation, state is
ephemeral, and external API limits still apply.

## Agent Skills

Agent Skills are reusable, filesystem-based packages of metadata, instructions,
and optional supporting resources. The Agent Skills format describes a
`SKILL.md` file with at least `name` and `description`; clients discover a
skill, load its instructions when relevant, then read supporting resources as
needed. This staged loading is often called progressive disclosure.

This repository contains four small skills in `skills/`: planning, coding,
testing, and deployment. They are project-specific prompt instructions loaded
by the `load_skill` Python function. They are not bundled scripts or a
third-party skills marketplace integration.

References:

- [Anthropic Agent Skills overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
- [Agent Skills open format](https://agentskills.io/home)
- [Anthropic public skills repository](https://github.com/anthropics/skills)

## Framework comparison

| Platform | Main model and agent pattern | State and tool integration | Fit and trade-offs |
|---|---|---|---|
| [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview) | Embeds the Claude Code agent loop in Python or TypeScript; includes coding-oriented capabilities. | Built-in file/command tools, permissions, hooks, sessions, subagents, MCP, and Skills. | Strong coding harness and rich built-ins. Model/service ecosystem is Anthropic-centred. This project did not select it. |
| [Google Antigravity Agent SDK](https://antigravity.google/product/antigravity-sdk) | Python SDK whose runtime provides the agent loop and context management. | The SDK describes built-in filesystem/terminal tools, custom callables, MCP, reusable skills, multimodal inputs, stateful conversations, and policies. Install the published `google-antigravity` wheel; the source checkout alone lacks the compiled runtime. | Relevant to autonomous coding and local tool use. This project did not select it; review its runtime and policy requirements before adopting. |
| [Google ADK](https://adk.dev/) | Open-source framework for Python and other languages; supports single agents and multi-agent/workflow orchestration. | Model adapters, tools, sessions, context management, evaluation, and deployment integrations. | Selected here because its Python agents, tools, runner, sessions, sequential agents, and loop agent fit the assignment's staged coding flow. |
| [Microsoft Agent Framework](https://learn.microsoft.com/en-us/agent-framework/overview/?pivots=programming-language-python) | Agents and explicit functional or graph workflows in .NET, Python, and Go. | Model clients, agent sessions, context providers, middleware, MCP, and a harness agent with planning/context/file capabilities. | A strong option for Microsoft-aligned or cross-provider workflows. The documentation identifies harness and workflow primitives that this prototype implements only in a simpler form. |
| [Microsoft Foundry SDK and Agent Framework integration](https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/sdk-overview?pivots=programming-language-python) | Foundry SDK gives project-endpoint access; Agent Framework can orchestrate hosted agents and multi-agent systems. | Project APIs and hosted model/platform tools; supports Microsoft identity options and API-key use on selected endpoints. | Fits Azure-hosted deployments, managed identity, and Foundry tools. It requires Foundry resources and is not the selected local-first prototype. |
| [Amazon Bedrock](https://aws.amazon.com/bedrock/) | Managed model access and agent services; AWS now directs code-defined agent development toward AgentCore and framework integrations. | AWS-managed model access, IAM controls, knowledge bases, guardrails, and AgentCore runtime capabilities. | Best considered when AWS governance and managed infrastructure are priorities. The older Agents Classic documentation states new sign-ups are closed; do not treat it as the current default. |
| [Strands Agents SDK](https://strandsagents.com/) | Open-source, model-driven agent SDK with tools and composable agent behavior. | Python SDK, tools, model providers, session/context features, evaluations, and integrations; the current site also describes a harness and sandbox components. | Useful for lightweight model-driven agents and AWS-oriented integration. This project did not select it. Check exact feature maturity for a chosen SDK release. |

### Notes on state and tool integration

- **Explicit orchestration:** ADK and Microsoft Agent Framework expose workflow
  constructs for predictable multi-step execution. This project uses ADK's
  sequential pipeline and a bounded test loop.
- **Session state:** ADK's session service stores conversation events/state.
  This project's `InMemorySessionService` is process-local and does not provide
  durable cross-run storage.
- **Tools and permissions:** frameworks expose tools and policy/permission
  controls in different ways. This project wraps local file operations and an
  allowlisted subprocess command helper; it does not run code inside a hardened
  sandbox.
- **Deployment:** managed services can provide identity, telemetry, scaling,
  and hosting, but require cloud resources and configuration. This project
  currently runs locally and can invoke Git commands when the deployment skill
  is followed.

## Selected design: Google ADK

The runtime builds four logical roles:

1. **Planner** creates a compact project plan and selects the project folder.
2. **Coder** writes the files in the plan.
3. **Tester** executes tests and attempts repairs inside a bounded loop.
4. **Deployer** follows the deployment skill after test status is marked
   successful.

The skill files are loaded when requested, not copied into every role's
instruction up front. The session state carries plan/output keys and the
project name for a single run. Local files are stored under `workspace/`.

The model configuration supports two paths: native ADK Gemini and LiteLLM with
an OpenAI-compatible endpoint. For OmniRoute, set `GATEWAY_BASE_URL` to the
reachable OmniRoute `/v1` endpoint and configure a model/provider that the
running OmniRoute instance exposes. Local self-hosted OmniRoute documentation
shows `http://localhost:20128/v1` as its default local endpoint. This is
configuration guidance; the project does not install, host, or verify an
OmniRoute server.

## Engineering concepts in the implementation

| Concept | Present implementation | Limitation |
|---|---|---|
| AI Skills | Four role-specific `SKILL.md` files and a loader | Minimal instruction files; no skill validation or reusable skill package manifest |
| Harness engineering | Agent runner, tools, session, output keys, allowlisted commands, status flag | No isolated execution sandbox, robust observability, policy engine, or durable resumability |
| Context engineering | Role-specific instructions, skill loading, and session state | No token budget planner, context summarization, retrieval, or persistent memory |
| Loop engineering | Tester is wrapped in a loop with a maximum iteration count | No explicit per-iteration quality score or structured stop reason beyond the success tool |
| Forward Deployed Engineering | The design can be tailored to a user's requested project and can use a configured remote | No human-in-the-loop customer discovery, deployment environment provisioning, operational feedback, or ongoing ownership workflow |

## Official sources

1. Claude Agent SDK overview: <https://code.claude.com/docs/en/agent-sdk/overview>
2. Claude Python SDK: <https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python>
3. Anthropic Agent Skills: <https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview>
4. Open Agent Skills format: <https://agentskills.io/home>
5. Google Antigravity SDK product page: <https://antigravity.google/product/antigravity-sdk>
6. Google Antigravity Python SDK source: <https://github.com/google-antigravity/antigravity-sdk-python>
7. Google ADK: <https://adk.dev/>
8. Microsoft Agent Framework: <https://learn.microsoft.com/en-us/agent-framework/overview/?pivots=programming-language-python>
9. Microsoft Foundry SDK overview: <https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/sdk-overview?pivots=programming-language-python>
10. Amazon Bedrock: <https://aws.amazon.com/bedrock/>
11. Amazon Bedrock Agents status: <https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html>
12. Strands Agents: <https://strandsagents.com/>
13. OmniRoute: <https://www.omniroute.online/>

