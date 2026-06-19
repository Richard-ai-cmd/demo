from app.agents.html5.schemas import ControlSpec, EntitySpec, GameDesignDocument


class DesignAgent:
    def create_design(
        self,
        title: str,
        prompt: str,
        tags: list[str],
        assets: list[dict] | None = None,
    ) -> GameDesignDocument:
        text = " ".join([prompt, *tags]).lower()
        if "quiz" in text or "\u95ee\u7b54" in text or "\u77e5\u8bc6" in text:
            genre = "quiz"
            core_loop = "Answer a short prompt, receive feedback, and restart for another attempt."
            controls = [
                ControlSpec(action="answer", keys=["Mouse", "Touch"], description="Select an answer"),
                ControlSpec(action="restart", keys=["R"], description="Reset score and question state"),
            ]
            entities = [
                EntitySpec(name="Question", behavior="Presents the main challenge"),
                EntitySpec(name="Answer Buttons", behavior="Collect player input and update score"),
            ]
            win_condition = "Pick the correct answer."
            lose_condition = "Pick an incorrect answer and try again."
            visual_style = "Readable classroom panel with strong contrast and clear answer states."
        elif "dodge" in text or "dodging" in text or "meteor" in text or "\u8eb2\u907f" in text or "\u9668\u77f3" in text:
            genre = "arcade-dodger"
            core_loop = "Move left and right, avoid falling hazards, gain score over time, restart after collision."
            controls = [
                ControlSpec(action="move_left", keys=["ArrowLeft", "A"], description="Move the player left"),
                ControlSpec(action="move_right", keys=["ArrowRight", "D"], description="Move the player right"),
                ControlSpec(action="restart", keys=["R"], description="Restart the run"),
            ]
            entities = [
                EntitySpec(name="Player", behavior="Moves horizontally near the bottom of the canvas"),
                EntitySpec(name="Meteor", behavior="Falls from the top and resets after leaving the screen"),
                EntitySpec(name="Score", behavior="Increases while the player survives"),
            ]
            win_condition = "Survive as long as possible and beat the score."
            lose_condition = "A meteor collides with the player."
            visual_style = "Crisp neon space arcade with a dark field, cyan player, and coral hazards."
        else:
            genre = "clicker"
            core_loop = "Click the target, increase score, trigger a small visual response, and restart at any time."
            controls = [
                ControlSpec(action="click_target", keys=["Mouse", "Touch"], description="Score a point"),
                ControlSpec(action="restart", keys=["R"], description="Reset the score"),
            ]
            entities = [
                EntitySpec(name="Target", behavior="Receives clicks and changes position"),
                EntitySpec(name="Score", behavior="Tracks successful clicks"),
            ]
            win_condition = "Reach a higher score than the previous attempt."
            lose_condition = "There is no hard fail state in the MVP clicker."
            visual_style = "Bold compact arcade interface with strong button feedback."

        asset_note = " Uploaded assets include bundle_path values that can be referenced as relative game resources." if assets else ""
        return GameDesignDocument(
            title=title,
            genre=genre,
            core_loop=f"{core_loop}{asset_note}",
            controls=controls,
            entities=entities,
            win_condition=win_condition,
            lose_condition=lose_condition,
            visual_style=visual_style,
            acceptance_criteria=[
                "Runs as a self-contained HTML file with inline CSS and JavaScript.",
                "Shows score or progress feedback.",
                "Provides a visible restart control and R key restart.",
                "Uses no external scripts, stylesheets, network calls, or remote assets; bundled asset paths are allowed.",
            ],
        )
