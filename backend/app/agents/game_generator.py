from app.agents.llm_agent import OpenAICompatibleAgent
from app.agents.html5.orchestrator import Html5MultiAgentOrchestrator
from app.agents.html5.programming_agent import ProgrammingAgent
from app.agents.html5.qa_agent import QAAgent
from app.agents.template_agent import BundleResult, generate_game_bundle
from app.config import settings


def build_game_bundle(
    game_id: str,
    title: str,
    prompt: str,
    tags: list[str],
    assets: list[dict] | None = None,
) -> BundleResult:
    generation_mode = settings.generation_mode.lower()
    generation_target = settings.generation_target.lower()
    if generation_mode == "multi-agent" and generation_target == "html5":
        return Html5MultiAgentOrchestrator(
            programming_agent=ProgrammingAgent(
                provider=settings.llm_provider,
                api_key=settings.llm_api_key,
                base_url=settings.llm_base_url,
                model=settings.llm_model,
            ),
            qa_agent=QAAgent(
                max_html_bytes=settings.generation_max_html_bytes,
                allow_external_network=settings.generation_allow_external_network,
            ),
            max_repair_attempts=settings.generation_max_repair_attempts,
        ).generate_game_bundle(game_id, title, prompt, tags, assets)

    provider = settings.llm_provider.lower()
    if provider in {"openai", "openai-compatible"}:
        if not settings.llm_api_key:
            raise ValueError("LLM_API_KEY is required when LLM_PROVIDER is openai-compatible")
        return OpenAICompatibleAgent(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            model=settings.llm_model,
        ).generate_game_bundle(game_id, title, prompt, tags, assets)
    return generate_game_bundle(game_id, title, prompt, tags, assets)
