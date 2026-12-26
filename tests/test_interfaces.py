import os
import subprocess
import sys

import pytest
from conftest import FakeProvider, candidate

from multi_skill_agent.api import create_app
from multi_skill_agent.cli import main
from multi_skill_agent.errors import ConfigurationError
from multi_skill_agent.service import AgentService


def test_cli_help_no_key():
    env = {**os.environ, "OPENROUTER_API_KEY": ""}
    p = subprocess.run(
        [sys.executable, "-m", "multi_skill_agent", "--help"],
        capture_output=True,
        text=True,
        env=env,
    )
    assert p.returncode == 0 and "--route-only" in p.stdout


def test_cli_requires_key(monkeypatch, capsys, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    assert main(["hello"]) == 2
    assert "configuration_error" in capsys.readouterr().err


def test_cli_invalid_prompt(capsys):
    assert main([" "]) == 2
    assert "invalid_input" in capsys.readouterr().err


def test_api_is_disabled_by_default(settings):
    with pytest.raises(ConfigurationError):
        create_app(settings)


def test_optional_api(settings):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    settings = settings.model_copy(update={"api_enabled": True})
    svc = AgentService(settings, FakeProvider(candidate(["calculator"], language="fa")))
    with TestClient(create_app(settings, svc)) as c:
        assert c.get("/health/live").status_code == 200
        assert c.get("/health/ready").json()["scope"] == "local configuration only"
        assert c.get("/openapi.json").status_code == 200
        result = c.post("/v1/agent/run", json={"prompt": "۲۵×۴"})
        assert result.status_code == 200
        assert result.json()["response"] == "100"
        assert c.post("/v1/agent/run", json={"prompt": ""}).status_code == 422
        assert c.post("/v1/agent/run", json={"prompt": "x" * 250_000}).status_code == 413


@pytest.mark.live
@pytest.mark.skipif(os.getenv("RUN_LIVE_TESTS") != "1", reason="Explicit live opt-in required")
def test_live_smoke():
    from multi_skill_agent.config import Settings
    from multi_skill_agent.trace import CallBudget

    settings = Settings()
    if not settings.openrouter_api_key.get_secret_value():
        pytest.skip("No authorized key")
    with AgentService(settings, budget=CallBudget(6)) as svc:
        result = svc.run("۲۵×۴")
    assert result.plan.skills == ["calculator"] and result.results[0].numeric_result == "100"
