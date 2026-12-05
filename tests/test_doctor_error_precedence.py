from types import SimpleNamespace

import pytest

from learningloop.doctor import CapabilityDoctor
from learningloop.llm.gateway import ModelGateway
from learningloop.models import ModelRoute


@pytest.mark.parametrize(
    ("structured_status", "stream_status", "expected_error"),
    [
        (401, None, "AuthenticationError"),
        (403, None, "PermissionDeniedError"),
        (None, 401, "AuthenticationError"),
        (None, 403, "PermissionDeniedError"),
    ],
)
async def test_auth_error_takes_precedence_across_probes(
    settings, db, monkeypatch, structured_status, stream_status, expected_error
):
    clients = []

    class ProbeError(Exception):
        def __init__(self, status_code):
            super().__init__("synthetic provider response must not escape")
            self.status_code = status_code

    class Client:
        def __init__(self, **kwargs):
            self.models = self
            self.closed = False
            clients.append(self)

        async def list(self):
            return SimpleNamespace(data=[])

        async def close(self):
            self.closed = True

    class Adapter:
        last_usage = {"tokens_in": 1, "model": "fake"}

        async def complete(self, **kwargs):
            if "response_format" in kwargs:
                if structured_status is not None:
                    raise ProbeError(structured_status)
                return {"text": "invalid JSON"}
            return {"text": "OK"}

        async def stream_complete(self, **kwargs):
            if stream_status is not None:
                raise ProbeError(stream_status)
            raise RuntimeError("synthetic stream failure")
            yield ""

    settings = settings.model_copy(update={"deepseek_api_key": None})
    doctor = CapabilityDoctor(settings, db)

    def build(alias, route, index):
        adapter = Adapter()
        doctor.gateway.adapters[f"{alias}_{route.value}"] = adapter
        return adapter

    monkeypatch.setattr("learningloop.doctor.AsyncOpenAI", Client)
    monkeypatch.setattr(doctor.gateway, "_build_adapter", build)
    results = await doctor.run_live()

    for alias in ("vibe", "kcne"):
        for route in (ModelRoute.FLASH, ModelRoute.PRO):
            result = results[f"{alias}_{route.value}"]
            assert result["chat_ok"] is True
            assert result["structured_ok"] is False
            assert result["streaming_ok"] is False
            assert result["error"] == expected_error
            assert result["available"] is False
            assert result["status"] == "unavailable"
            assert "key and model permissions" in result["error_hint"]
            saved = db.fetch_one(
                "SELECT error FROM provider_capabilities "
                "WHERE provider_alias=? AND model_route=?",
                (alias, route.value),
            )
            assert saved["error"] == expected_error

    gateway = ModelGateway(settings, db, build_router=False)
    assert gateway._candidate_aliases(ModelRoute.FLASH) == []
    assert gateway._candidate_aliases(ModelRoute.PRO) == []
    assert len(clients) == 4 and all(client.closed for client in clients)
    assert "synthetic provider response" not in str(results)
    assert "synthetic stream failure" not in str(results)
