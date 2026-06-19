import re

from app.agents.html5.schemas import QAReport


class QAAgent:
    def __init__(self, max_html_bytes: int = 500_000, allow_external_network: bool = False) -> None:
        self.max_html_bytes = max_html_bytes
        self.allow_external_network = allow_external_network

    def review(self, html_bytes: bytes) -> QAReport:
        html = html_bytes.decode("utf-8", errors="replace")
        lowered = html.lower()
        checks: list[str] = []
        failed_checks: list[str] = []
        repair_hints: list[str] = []

        def check(name: str, condition: bool, hint: str) -> None:
            if condition:
                checks.append(name)
            else:
                failed_checks.append(name)
                repair_hints.append(hint)

        check(
            "html-size-limit",
            len(html_bytes) <= self.max_html_bytes,
            f"Keep index.html at or below {self.max_html_bytes} bytes.",
        )
        check(
            "doctype-present",
            lowered.lstrip().startswith("<!doctype html>"),
            "Start the file with <!doctype html>.",
        )
        check(
            "single-html-document",
            "<html" in lowered and "</html>" in lowered and "<body" in lowered and "</body>" in lowered,
            "Return one complete HTML document with html and body tags.",
        )
        check(
            "inline-game-script-present",
            "<script" in lowered and (
                "requestanimationframe" in lowered
                or "setinterval" in lowered
                or "addeventlistener" in lowered
                or "onclick" in lowered
            ),
            "Include inline JavaScript that drives a playable game loop or interaction.",
        )
        check(
            "score-feedback-present",
            "score" in lowered or "\u5206\u6570" in lowered,
            "Display score or progress feedback in the game UI.",
        )
        check(
            "restart-control-present",
            "restart" in lowered or "\u91cd\u65b0\u5f00\u59cb" in lowered,
            "Add a visible restart control and restart handler.",
        )
        check(
            "play-surface-present",
            "<canvas" in lowered or "<button" in lowered,
            "Use a canvas or interactive buttons as the play surface.",
        )
        if not self.allow_external_network:
            has_external_network = any(
                re.search(pattern, html, re.IGNORECASE | re.DOTALL)
                for pattern in [
                    r"<script\b[^>]*\bsrc\s*=",
                    r"<link\b[^>]*\bhref\s*=",
                    r"\bfetch\s*\(",
                    r"\bXMLHttpRequest\b",
                    r"\bWebSocket\b",
                    r"\bimport\s*\(",
                    r"https?://",
                ]
            )
            check(
                "external-network-blocked",
                not has_external_network,
                "Remove external scripts, stylesheets, imports, fetch calls, WebSockets, and remote URLs.",
            )

        return QAReport(
            passed=not failed_checks,
            checks=checks,
            failed_checks=failed_checks,
            repair_hints=repair_hints,
            html_bytes=len(html_bytes),
        )
