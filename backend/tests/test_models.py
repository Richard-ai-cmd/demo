from app.models import Game, GenerationTask, Tag, User


def test_core_models_can_be_created():
    user = User(email="demo@example.com", password_hash="hash", display_name="Demo")
    tag = Tag(name="Arcade")
    game = Game(
        title="Click Star",
        slug="click-star",
        description="Click stars to score.",
        author=user,
        cover_url="/assets/games/click-star/cover.png",
        play_url="/assets/games/click-star/index.html",
        manifest_url="/assets/games/click-star/metadata.json",
        status="published",
    )
    task = GenerationTask(user=user, prompt="make a click game", status="pending", progress=0)

    assert user.email == "demo@example.com"
    assert tag.name == "Arcade"
    assert game.play_url.endswith("index.html")
    assert task.status == "pending"
