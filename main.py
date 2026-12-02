"""Run a Google ADK multi-agent coding pipeline from a project request."""

import asyncio
import os
import sys
import time
from pathlib import Path
from typing import AsyncGenerator
from dotenv import load_dotenv
from google.adk.agents import LlmAgent, LoopAgent, SequentialAgent
from google.adk.models import Gemini
from google.adk.models.lite_llm import LiteLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from google.genai.errors import ServerError
from pydantic import PrivateAttr
import tools

load_dotenv()

GEMINI_REQUEST_INTERVAL_SECONDS = 4.1


class RateLimitedGemini(Gemini):
    """Space Gemini calls from this model instance to reduce quota spikes."""

    _last_request_started: float = PrivateAttr(default=0.0)
    _request_lock: asyncio.Lock = PrivateAttr(default_factory=asyncio.Lock)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        async with self._request_lock:
            delay = GEMINI_REQUEST_INTERVAL_SECONDS - (
                time.monotonic() - self._last_request_started
            )
            if delay > 0:
                await asyncio.sleep(delay)
            self._last_request_started = time.monotonic()

        async for response in super().generate_content_async(llm_request, stream):
            yield response


def load_skill(name: str) -> str:
    """Load one role's SKILL.md instructions from the repository."""
    return (Path(__file__).parent / "skills" / name / "SKILL.md").read_text(encoding="utf-8")


def build_model():
    """Build the configured Gemini or OpenAI-compatible model client."""
    model_name = os.getenv("GATEWAY_MODEL")
    api_key = os.getenv("GATEWAY_API_KEY")
    missing = [
        name
        for name, value in (("GATEWAY_MODEL", model_name), ("GATEWAY_API_KEY", api_key))
        if not value
    ]
    if missing:
        raise RuntimeError(
            "Missing environment variables: "
            + ", ".join(missing)
            + ". Copy .env.example to .env and set them."
        )
    if "/" in model_name:
        provider, _ = model_name.split("/", 1)
        model = model_name
    else:
        provider = "openai"
        model = "openai/" + model_name

    if provider == "gemini":
        os.environ["GOOGLE_API_KEY"] = api_key
        return RateLimitedGemini(
            model=model.split("/", 1)[1],
            client_kwargs={
                "http_options": types.HttpOptions(timeout=60_000),
            },
            retry_options=types.HttpRetryOptions(
                attempts=4,
                initial_delay=5,
                max_delay=30,
                http_status_codes=[408, 429, 500, 502, 503, 504],
            ),
        )
    elif provider == "openai":
        os.environ["OPENAI_API_KEY"] = api_key
        if os.getenv("GATEWAY_BASE_URL"):
            os.environ["OPENAI_API_BASE"] = os.environ["GATEWAY_BASE_URL"]
    else:
        raise RuntimeError(
            f"Unsupported model provider '{provider}'. Use 'gemini/<model-id>' or an OpenAI-compatible model."
        )

    return LiteLlm(model=model)


def make_agent(model, name, job, skill, extra_tools, key):
    """Create an ADK agent with shared model, role skill, and tools."""
    return LlmAgent(
        name=name,
        model=model,
        instruction=(
            f"{job} Start by calling load_skill('{skill}') and follow it.\n"
            "Plan: {plan?}\nCode: {code?}\nTests passed: {passed?}\nTest report: {report?}\n"
            "REPO_URL: " + (os.getenv("REPO_URL") or "not set")
        ),
        tools=[load_skill] + extra_tools,
        output_key=key,
    )


def build_pipeline():
    """Assemble planner, coder, bounded tester loop, and deployer agents."""
    model = build_model()
    file_tools = [tools.write_file, tools.read_file, tools.list_files]

    planner = make_agent(model, "planner", "You plan the software the user asks for.", "planning", [tools.set_project], "plan")
    coder = make_agent(model, "coder", "You write the code from the plan.", "coding", file_tools, "code")
    tester = make_agent(model, "tester", "You test the code and fix bugs.", "testing", file_tools + [tools.run_command, tools.tests_passed], "report")
    deployer = make_agent(model, "deployer", "You commit and push the finished project.", "deployment", file_tools + [tools.run_command], "deploy")

    return SequentialAgent(
        name="assistant",
        sub_agents=[planner, coder, LoopAgent(name="fix_loop", sub_agents=[tester], max_iterations=3), deployer],
    )


async def run(request):
    """Execute the coding pipeline and print progress and final responses."""
    if not request.strip():
        raise RuntimeError("Provide a project request as a command-line argument.")
    pipeline = build_pipeline()
    sessions = InMemorySessionService()
    session = await sessions.create_session(app_name="coder", user_id="me")
    runner = Runner(agent=pipeline, app_name="coder", session_service=sessions)
    message = types.Content(role="user", parts=[types.Part(text=request)])
    started_at = time.monotonic()

    async def report_waiting():
        while True:
            await asyncio.sleep(20)
            elapsed = int(time.monotonic() - started_at)
            print(f"Still waiting for the agent response ({elapsed}s elapsed)...", flush=True)

    print("Agent started. Waiting for Gemini; press Ctrl+C to cancel.", flush=True)
    progress_task = asyncio.create_task(report_waiting())
    try:
        async for event in runner.run_async(user_id="me", session_id=session.id, new_message=message):
            for part in (event.content.parts if event.content else []):
                if part.function_call:
                    print(f"{event.author}: calling {part.function_call.name}", flush=True)
                elif part.text and event.is_final_response():
                    print(f"\n[{event.author}]\n{part.text}\n", flush=True)
    finally:
        progress_task.cancel()
        try:
            await progress_task
        except asyncio.CancelledError:
            pass


if __name__ == "__main__":
    request = " ".join(sys.argv[1:])
    if not request.strip():
        print("Usage: python main.py <project request>")
        raise SystemExit(2)
    try:
        asyncio.run(run(request))
    except TimeoutError:
        print(
            "Gemini did not respond before the request timeout. "
            "Check that the model is available to your API key, then try again."
        )
        raise SystemExit(1)
    except ServerError as error:
        if error.code == 503:
            print(
                "Gemini is temporarily overloaded (HTTP 503). "
                "Wait a minute and retry, or select another Gemini model available to your API key."
            )
            raise SystemExit(1)
        raise
    except KeyboardInterrupt:
        print("\nRun cancelled.")
        raise SystemExit(130)
    except RuntimeError as error:
        print(f"Configuration error: {error}")
        raise SystemExit(1)
