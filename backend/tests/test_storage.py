from app.agents.template_agent import generate_game_bundle, select_template
from app.storage.object_storage import ObjectStorage


class FakeMinioClient:
    def __init__(self):
        self.puts = []
        self.objects = {}

    def put_object(self, bucket_name, object_name, data, length, content_type):
        content = data.read()
        self.puts.append(
            {
                "bucket_name": bucket_name,
                "object_name": object_name,
                "data": content,
                "length": length,
                "content_type": content_type,
            }
        )
        self.objects[(bucket_name, object_name)] = content

    def get_object(self, bucket_name, object_name):
        return FakeMinioObject(self.objects[(bucket_name, object_name)])


class FakeMinioObject:
    def __init__(self, data):
        self.data = data

    def read(self):
        return self.data

    def close(self):
        pass

    def release_conn(self):
        pass


def test_template_selection_is_predictable():
    assert select_template("make a quiz about history") == "quiz"
    assert select_template("生成一个躲避陨石的游戏") == "dodger"
    assert select_template("click stars quickly") == "clicker"


def test_template_agent_generates_bundle():
    result = generate_game_bundle(
        game_id="game-1",
        title="Meteor Dodge",
        prompt="make a dodging game about meteors",
        tags=["Action"],
    )

    assert result.files["index.html"].decode("utf-8").startswith("<!doctype html>")
    assert result.files["cover.svg"].decode("utf-8").startswith("<svg")
    assert result.template == "dodger"
    assert result.manifest["entrypoint"] == "index.html"


def test_object_storage_publishes_bundle_with_local_manifest():
    bundle = generate_game_bundle(
        game_id="game-1",
        title="Meteor Dodge",
        prompt="make a dodging game about meteors",
        tags=["Action"],
    )
    storage = ObjectStorage()

    artifact = storage.publish_game_bundle("game-1", bundle)

    assert artifact.play_url == "http://testserver/assets/gameweb-test/games/game-1/index.html"
    assert artifact.manifest_url == "http://testserver/assets/gameweb-test/games/game-1/metadata.json"
    assert artifact.cover_url == "http://testserver/assets/gameweb-test/games/game-1/cover.svg"
    assert artifact.manifest["storage"]["provider"] == "local"
    assert artifact.manifest["storage"]["bucket"] == "gameweb-test"
    assert artifact.manifest["storage"]["objects"]["index.html"]["key"] == "games/game-1/index.html"


def test_object_storage_can_publish_with_minio_client():
    bundle = generate_game_bundle(
        game_id="game-1",
        title="Meteor Dodge",
        prompt="make a dodging game about meteors",
        tags=["Action"],
    )
    minio_client = FakeMinioClient()
    storage = ObjectStorage(
        bucket="real-bucket",
        provider="minio",
        public_base_url="https://cdn.example.com/real-bucket",
        minio_client=minio_client,
    )

    artifact = storage.publish_game_bundle("game-1", bundle)

    uploaded_keys = {call["object_name"] for call in minio_client.puts}
    assert "games/game-1/index.html" in uploaded_keys
    assert "games/game-1/cover.svg" in uploaded_keys
    assert "games/game-1/metadata.json" in uploaded_keys
    assert minio_client.puts[0]["bucket_name"] == "real-bucket"
    assert minio_client.puts[0]["content_type"] == "text/html; charset=utf-8"
    assert artifact.play_url == "https://cdn.example.com/real-bucket/games/game-1/index.html"
    assert artifact.manifest["storage"]["provider"] == "minio"


def test_object_storage_reads_uploaded_asset_from_minio_client():
    minio_client = FakeMinioClient()
    storage = ObjectStorage(
        bucket="real-bucket",
        provider="minio",
        public_base_url="https://cdn.example.com/real-bucket",
        minio_client=minio_client,
    )
    storage.put_object("uploads/user-1/sprite.png", b"sprite-bytes", "image/png")

    content = storage.read_object("uploads/user-1/sprite.png")

    assert content == b"sprite-bytes"
