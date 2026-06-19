from app.agents.html5.design_agent import DesignAgent
from app.agents.html5.programming_agent import ProgrammingAgent
from app.agents.html5.qa_agent import QAAgent
from app.agents.html5.schemas import QAReport
from app.agents.template_agent import BundleResult, cover_svg, generated_catalog_description


class Html5MultiAgentOrchestrator:
    def __init__(
        self,
        design_agent: DesignAgent | None = None,
        programming_agent: ProgrammingAgent | None = None,
        qa_agent: QAAgent | None = None,
        max_repair_attempts: int = 2,
    ) -> None:
        self.design_agent = design_agent or DesignAgent()
        self.programming_agent = programming_agent or ProgrammingAgent()
        self.qa_agent = qa_agent or QAAgent()
        self.max_repair_attempts = max_repair_attempts

    def generate_game_bundle(
        self,
        game_id: str,
        title: str,
        prompt: str,
        tags: list[str],
        assets: list[dict] | None = None,
    ) -> BundleResult:
        gdd = self.design_agent.create_design(title, prompt, tags, assets or [])
        qa_history: list[QAReport] = []
        programming_results = []
        qa_report: QAReport | None = None

        for attempt in range(self.max_repair_attempts + 1):
            programming_result = self.programming_agent.build_game(
                game_id=game_id,
                gdd=gdd,
                prompt=prompt,
                tags=tags,
                assets=assets or [],
                qa_report=qa_report,
            )
            programming_results.append(programming_result)
            qa_report = self.qa_agent.review(programming_result.html)
            qa_history.append(qa_report)
            if qa_report.passed:
                break
            if attempt == self.max_repair_attempts:
                failed = ", ".join(qa_report.failed_checks)
                raise ValueError(f"QA Agent failed after repair loop: {failed}")

        final_result = programming_results[-1]
        final_report = qa_history[-1]
        repair_attempts = len(programming_results) - 1
        cover_template = "quiz" if gdd.genre == "quiz" else "dodger" if gdd.genre == "arcade-dodger" else "clicker"
        steps = ["design-agent", "programming-agent", "qa-agent"]
        if repair_attempts:
            steps.insert(2, "orchestrator-repair-loop")

        manifest = {
            "schema_version": "gameweb.bundle.v1",
            "id": game_id,
            "title": title,
            "description": generated_catalog_description(title, cover_template, tags),
            "template": final_result.template,
            "tags": tags,
            "entrypoint": "index.html",
            "files": ["index.html", "metadata.json", "cover.svg"],
            "storage": {},
            "agent": {
                "mode": "multi-agent-html5",
                "target": "html5",
                "template": final_result.template,
                "steps": steps,
                "repair_attempts": repair_attempts,
                "max_repair_attempts": self.max_repair_attempts,
            },
            "gdd": gdd.model_dump(),
            "qa": final_report.model_dump(),
            "qa_history": [report.model_dump() for report in qa_history],
            "safety": {
                "status": "passed" if final_report.passed else "failed",
                "checks": final_report.checks,
            },
            "cost": {
                "currency": "USD",
                "estimated_tokens": sum(result.estimated_tokens for result in programming_results)
                + max(64, len(prompt.split()) * 10),
                "estimated_usd": 0.0,
            },
            "version": {
                "number": 1,
                "remix_of": None,
            },
            "assets": assets or [],
        }
        return BundleResult(
            template=final_result.template,
            manifest=manifest,
            files={
                "index.html": final_result.html,
                "cover.svg": cover_svg(title, cover_template).encode("utf-8"),
            },
        )
