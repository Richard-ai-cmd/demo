from app.agents.llm_agent import OpenAICompatibleAgent


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeHttpClient:
    def __init__(self):
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return FakeResponse(
            {
                "choices": [
                    {
                        "message": {
                            "content": """
```html
<!doctype html>
<html><head><title>LLM Game</title></head><body><canvas id="game"></canvas><script>window.ready=true;</script></body></html>
```
"""
                        }
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 30, "total_tokens": 40},
            }
        )


def test_openai_compatible_agent_generates_html_bundle_from_chat_completion():
    client = FakeHttpClient()
    agent = OpenAICompatibleAgent(
        api_key="test-key",
        base_url="https://llm.example.com/v1",
        model="game-model",
        http_client=client,
    )

    bundle = agent.generate_game_bundle(
        game_id="task-1",
        title="LLM Game",
        prompt="make a playable canvas game",
        tags=["Arcade"],
        assets=[],
    )

    assert client.calls[0][0] == "https://llm.example.com/v1/chat/completions"
    assert client.calls[0][1]["headers"]["Authorization"] == "Bearer test-key"
    assert client.calls[0][1]["json"]["model"] == "game-model"
    assert bundle.template == "llm-generated"
    assert bundle.manifest["agent"]["mode"] == "openai-compatible"
    assert bundle.manifest["cost"]["estimated_tokens"] == 40
    assert bundle.files["index.html"].decode("utf-8").startswith("<!doctype html>")
