import json
import os
from typing import Any, cast

from pydantic import Field as PydanticField
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_unset = object()


def _load_default_prompts() -> list[dict[str, Any]]:
    """Load default prompts from the JSON file."""
    default_prompts_path = os.path.join(
        os.path.dirname(__file__), "default_prompts.json"
    )
    try:
        with open(default_prompts_path, "r") as f:
            return cast(list[dict[str, Any]], json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return []


class PromptSettings(BaseSettings):
    enabled: bool = True
    templates_json: str = PydanticField(default="")
    templates_list: Any = PydanticField(default=_unset)

    model_config = SettingsConfigDict(env_prefix="PROMPTS_", extra="ignore")

    @field_validator("templates_json", mode="before")
    @classmethod
    def parse_templates_json(cls, value: str | None) -> str:
        if not value:
            return ""
        try:
            parsed = json.loads(value)
            return json.dumps(parsed)
        except json.JSONDecodeError:
            return ""

    @field_validator("templates_list", mode="before")
    @classmethod
    def parse_templates_list(cls, value: Any) -> Any:
        if value is _unset:
            return _unset
        if value is None:
            return []
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return []
        return value

    def __init__(
        self, templates: list[dict[str, Any]] | None = None, **kwargs: Any
    ) -> None:
        if templates is not None:
            kwargs["templates_list"] = templates
        super().__init__(**kwargs)

    @property
    def templates(self) -> list[dict[str, Any]]:
        if self.templates_list is not _unset:
            return cast(list[dict[str, Any]], self.templates_list)
        if self.templates_json:
            try:
                return cast(list[dict[str, Any]], json.loads(self.templates_json))
            except json.JSONDecodeError:
                return []
        return _load_default_prompts()


class ServerSettings(BaseSettings):
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    SERVER_NAME: str = "Local Web Search"
    prompts: PromptSettings = PydanticField(default_factory=PromptSettings)

    model_config = SettingsConfigDict(env_prefix="BASIC_MCP_SERVER_")
