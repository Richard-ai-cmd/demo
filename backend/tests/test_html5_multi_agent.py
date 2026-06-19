import json
import time

from app.agents.html5.design_agent import DesignAgent
from app.agents.html5.orchestrator import Html5MultiAgentOrchestrator
from app.agents.html5.programming_agent import ProgrammingResult
from app.agents.html5.qa_agent import QAAgent
from app.agents.html5.schemas import GameDesignDocument


def wait_for_task(client, token, task_id, expected_status="succeeded", timeout=5.0):
    deadline = time.time() + timeout
    last_body = None
    while time.time() < deadline:
        response = client.get(f"/api/generation-tasks/{task_id}", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        last_body = response.json()
        if last_body["status"] == expected_status:
            return last_body
        time.sleep(0.05)
    raise AssertionError(f"Task {task_id} did not reach {expected_status}: {last_body}")


def test_design_agent_creates_structured_gdd_for_simple_html5_game():
    gdd = DesignAgent().create_design(
        title="Meteor Dodge",
        prompt="make a meteor dodging game",
        tags=["Action"],
        assets=[],
    )

    assert isinstance(gdd, GameDesignDocument)
    assert gdd.schema_version == "gameweb.gdd.v1"
    assert gdd.title == "Meteor Dodge"
    assert gdd.target == "html5-single-file"
    assert gdd.required_files == ["index.html"]
    assert any(control.action == "restart" for control in gdd.controls)
    assert gdd.acceptance_criteria


def test_qa_agent_rejects_external_network_and_missing_restart_control():
    html = """<!doctype html>
<html>
<head><script src="https://cdn.example.com/game.js"></script></head>
<body><canvas id="game"></canvas><script>let score = 0; requestAnimationFrame(() => score += 1);</script></body>
</html>"""

    report = QAAgent(max_html_bytes=500_000).review(html.encode("utf-8"))

    assert report.passed is False
    assert "external-network-blocked" in report.failed_checks
    assert "restart-control-present" in report.failed_checks
    assert report.repair_hints


def test_orchestrator_repairs_bad_programming_output_before_returning_bundle():
    class RepairingProgrammer:
        def __init__(self):
            self.calls = []

        def build_game(self, game_id, gdd, prompt, tags, assets=None, qa_report=None):
            self.calls.append(qa_report)
            if qa_report is None:
                return ProgrammingResult(
                    html=b"<!doctype html><html><body><script src=\"https://cdn.example.com/game.js\"></script></body></html>",
                    template="html5-llm",
                    estimated_tokens=10,
                )
            return ProgrammingResult(
                html=b"<!doctype html><html><body><button id=\"restart\">Restart</button><p>Score: <span id=\"score\">0</span></p><canvas id=\"game\"></canvas><script>function loop(){requestAnimationFrame(loop)} loop();</script></body></html>",
                template="html5-llm",
                estimated_tokens=20,
            )

    programmer = RepairingProgrammer()
    bundle = Html5MultiAgentOrchestrator(
        design_agent=DesignAgent(),
        programming_agent=programmer,
        qa_agent=QAAgent(max_html_bytes=500_000),
        max_repair_attempts=1,
    ).generate_game_bundle(
        game_id="task-1",
        title="Meteor Dodge",
        prompt="make a meteor dodging game",
        tags=["Action"],
        assets=[],
    )

    assert len(programmer.calls) == 2
    assert programmer.calls[0] is None
    assert programmer.calls[1].passed is False
    assert bundle.manifest["agent"]["mode"] == "multi-agent-html5"
    assert bundle.manifest["agent"]["repair_attempts"] == 1
    assert bundle.manifest["gdd"]["schema_version"] == "gameweb.gdd.v1"
    assert bundle.manifest["qa"]["passed"] is True
    assert "cover.svg" in bundle.files


def test_generation_task_uses_multi_agent_html5_when_configured(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "generation_mode", "multi-agent")
    monkeypatch.setattr(settings, "generation_target", "html5")
    monkeypatch.setattr(settings, "generation_max_repair_attempts", 1)

    client.post(
        "/api/auth/register",
        json={"email": "multi@example.com", "password": "secret123", "display_name": "Multi"},
    )
    login = client.post("/api/auth/login", json={"email": "multi@example.com", "password": "secret123"})

    token = login.json()["access_token"]
    response = client.post(
        "/api/generation-tasks",
        headers={"Authorization": f"Bearer {token}"},
        json={"prompt": "make a meteor dodging game", "title": "Meteor Dodge", "tags": ["Action"]},
    )

    assert response.status_code == 201
    task = wait_for_task(client, token, response.json()["id"])
    manifest = task["artifact_manifest"]
    logs = json.loads(task["logs"])
    assert task["status"] == "succeeded"
    assert manifest["agent"]["mode"] == "multi-agent-html5"
    assert manifest["gdd"]["title"] == "Meteor Dodge"
    assert manifest["qa"]["passed"] is True
    assert [entry["agent"] for entry in logs] == [
        "Orchestrator",
        "Asset Agent",
        "Design Agent",
        "Programming Agent",
        "QA Agent",
        "Orchestrator",
        "Storage Agent",
        "Orchestrator",
    ]
    assert [entry["message"] for entry in logs] == [
        "Task queued",
        "Assets prepared",
        "Design prepared",
        "Programming completed",
        "QA completed",
        "Game bundle generated",
        "Artifact stored",
        "Draft saved",
    ]


def test_multi_agent_generation_injects_uploaded_assets_as_relative_bundle_paths(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "generation_mode", "multi-agent")
    monkeypatch.setattr(settings, "generation_target", "html5")

    client.post(
        "/api/auth/register",
        json={"email": "multi-assets@example.com", "password": "secret123", "display_name": "Multi Assets"},
    )
    login = client.post("/api/auth/login", json={"email": "multi-assets@example.com", "password": "secret123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    upload = client.post(
        "/api/assets/upload",
        headers=headers,
        files={"file": ("sprite.png", b"fake-sprite", "image/png")},
    )
    assert upload.status_code == 200

    response = client.post(
        "/api/generation-tasks",
        headers=headers,
        json={
            "prompt": "make a clicker using the uploaded sprite",
            "title": "Sprite Clicker",
            "tags": ["Arcade"],
            "asset_ids": [upload.json()["id"]],
        },
    )

    assert response.status_code == 201
    task = wait_for_task(client, login.json()["access_token"], response.json()["id"])
    manifest = task["artifact_manifest"]
    assert manifest["agent"]["mode"] == "multi-agent-html5"
    assert manifest["assets"][0]["bundle_path"] == "assets/sprite.png"
    assert "bundle_path values" in manifest["gdd"]["core_loop"]
    html = client.get(f"/assets/gameweb-test/games/{task['id']}/index.html")
    assert 'src="assets/sprite.png"' in html.text
