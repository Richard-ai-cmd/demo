import os
import tempfile
from pathlib import Path

from app.agents.template_agent import generate_game_bundle, select_template


def test_template_selection_is_predictable():
    assert select_template("make a quiz about history") == "quiz"
    assert select_template("生成一个躲避陨石的游戏") == "dodger"
    assert select_template("click stars quickly") == "clicker"


def test_template_agent_generates_bundle():
    tmp_path = Path(tempfile.mkdtemp(dir=os.environ["STORAGE_ROOT"]))
    result = generate_game_bundle(
        storage_root=str(tmp_path),
        game_id="game-1",
        title="Meteor Dodge",
        prompt="make a dodging game about meteors",
        tags=["Action"],
    )

    assert result.play_url.endswith("/assets/games/game-1/index.html")
    assert result.manifest_url.endswith("/assets/games/game-1/metadata.json")
    assert Path(tmp_path / "games" / "game-1" / "index.html").exists()
    assert Path(tmp_path / "games" / "game-1" / "metadata.json").exists()
    assert Path(tmp_path / "games" / "game-1" / "cover.svg").exists()
