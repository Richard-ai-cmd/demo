from datetime import datetime

from app.agents.template_agent import generate_game_bundle
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Game, Tag, User
from app.services.auth_service import hash_password


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.query(User).filter(User.email == "demo@example.com").first():
        db.close()
        return
    user = User(email="demo@example.com", password_hash=hash_password("demo123456"), display_name="Demo User")
    db.add(user)
    tags = [Tag(name=name) for name in ["Arcade", "Puzzle", "Quiz", "Action", "Casual"]]
    db.add_all(tags)
    db.flush()
    samples = [
        ("Star Clicker", "Click stars as fast as possible.", ["Arcade", "Casual"]),
        ("Meteor Dodge", "Dodge falling meteors.", ["Action"]),
        ("Knowledge Quiz", "Answer quick quiz questions.", ["Quiz"]),
    ]
    for title, prompt, tag_names in samples:
        bundle = generate_game_bundle(settings.storage_root, title.lower().replace(" ", "-"), title, prompt, tag_names)
        game = Game(
            title=title,
            slug=title.lower().replace(" ", "-"),
            description=prompt,
            author=user,
            cover_url=bundle.cover_url,
            play_url=bundle.play_url,
            manifest_url=bundle.manifest_url,
            status="published",
            published_at=datetime.utcnow(),
        )
        game.tags.extend([tag for tag in tags if tag.name in tag_names])
        db.add(game)
    db.commit()
    db.close()


if __name__ == "__main__":
    seed()
