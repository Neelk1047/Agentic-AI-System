import os
import asyncio
import time

import main


def test_build_model_configures_gemini(monkeypatch):
    settings = {}

    class FakeGemini:
        def __init__(self, *, model, client_kwargs, retry_options):
            settings["model"] = model
            settings["client_kwargs"] = client_kwargs
            settings["retry_options"] = retry_options

    monkeypatch.setattr(main, "RateLimitedGemini", FakeGemini)
    monkeypatch.setenv("GATEWAY_MODEL", "gemini/gemini-3.6-flash")
    monkeypatch.setenv("GATEWAY_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    main.build_model()

    assert settings["model"] == "gemini-3.6-flash"
    assert settings["client_kwargs"]["http_options"].timeout == 60_000
    assert settings["retry_options"].attempts == 4
    assert settings["retry_options"].initial_delay == 5
    assert 503 in settings["retry_options"].http_status_codes
    assert os.environ["GOOGLE_API_KEY"] == "test-key"
    assert "GEMINI_API_KEY" not in os.environ


def test_gemini_requests_are_spaced(monkeypatch):
    starts = []

    async def fake_generate(self, llm_request, stream=False):
        starts.append(time.monotonic())
        yield object()

    monkeypatch.setattr(main.Gemini, "generate_content_async", fake_generate)
    monkeypatch.setattr(main, "GEMINI_REQUEST_INTERVAL_SECONDS", 0.01)
    model = main.RateLimitedGemini(model="gemini-3.6-flash")

    async def send_requests():
        for _ in range(2):
            async for _response in model.generate_content_async(main.LlmRequest()):
                pass

    asyncio.run(send_requests())

    assert starts[1] - starts[0] >= 0.01


def test_build_model_rejects_missing_gemini_key(monkeypatch):
    monkeypatch.setenv("GATEWAY_MODEL", "gemini/gemini-3.6-flash")
    monkeypatch.delenv("GATEWAY_API_KEY", raising=False)

    try:
        main.build_model()
    except RuntimeError as error:
        assert "GATEWAY_API_KEY" in str(error)
    else:
        raise AssertionError("Expected missing API key to be reported")
