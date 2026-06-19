from pydantic import BaseModel, Field


class ControlSpec(BaseModel):
    action: str
    keys: list[str] = Field(default_factory=list)
    description: str = ""


class EntitySpec(BaseModel):
    name: str
    behavior: str


class GameDesignDocument(BaseModel):
    schema_version: str = "gameweb.gdd.v1"
    title: str
    genre: str
    target: str = "html5-single-file"
    core_loop: str
    controls: list[ControlSpec]
    entities: list[EntitySpec]
    win_condition: str
    lose_condition: str
    visual_style: str
    required_files: list[str] = Field(default_factory=lambda: ["index.html"])
    acceptance_criteria: list[str]


class QAReport(BaseModel):
    passed: bool
    checks: list[str] = Field(default_factory=list)
    failed_checks: list[str] = Field(default_factory=list)
    repair_hints: list[str] = Field(default_factory=list)
    html_bytes: int = 0
