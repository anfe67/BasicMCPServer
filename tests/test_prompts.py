import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from prompts import _make_prompt_function, register_prompts
from server_settings import PromptSettings, _load_default_prompts

DEFAULT_PROMPTS_PATH = Path(__file__).parent.parent / "default_prompts.json"


@pytest.fixture
def default_prompts_from_file() -> list[dict[str, Any]]:
    """Load default prompts from the JSON file."""
    return _load_default_prompts()


class TestLoadDefaultPrompts:
    def test_loads_from_file(self) -> None:
        prompts = _load_default_prompts()
        assert isinstance(prompts, list)
        assert len(prompts) > 0

    def test_all_default_prompts_exist(self) -> None:
        prompts = _load_default_prompts()
        names = [p["name"] for p in prompts]
        assert "find_studio_rentals" in names
        assert "rank_programming_languages" in names
        assert "find_freelance_jobs" in names

    def test_default_prompt_structure(self) -> None:
        for template in _load_default_prompts():
            assert "name" in template
            assert "description" in template
            assert "messages" in template
            assert isinstance(template["messages"], list)
            assert len(template["messages"]) > 0

            for msg in template["messages"]:
                assert "role" in msg
                assert "content" in msg
                assert msg["role"] in ("system", "user", "assistant")
                assert isinstance(msg["content"], str)
                assert len(msg["content"]) > 0

    def test_find_studio_rental_prompt_content(self) -> None:
        prompts = _load_default_prompts()
        studio = next(p for p in prompts if p["name"] == "find_studio_rentals")
        assert "studio apartment" in studio["description"].lower()
        system_msg = studio["messages"][0]
        assert system_msg["role"] == "system"
        assert "100 EUR" in system_msg["content"]
        assert "15 minutes" in system_msg["content"]
        # Check that arguments are defined
        arguments = studio.get("arguments", {})
        assert "city" in arguments
        assert "nation" in arguments
        assert "transport_types" in arguments
        assert arguments["city"]["default"] == "Heidelberg"
        assert arguments["nation"]["default"] == "Germany"

    def test_rank_programming_languages_prompt_content(self) -> None:
        prompts = _load_default_prompts()
        lang = next(p for p in prompts if p["name"] == "rank_programming_languages")
        system_msg = lang["messages"][0]
        assert "TIOBE" in system_msg["content"]
        assert "PYPL" in system_msg["content"]
        assert "GitHub" in system_msg["content"]

    def test_find_freelance_jobs_requires_cv(self) -> None:
        prompts = _load_default_prompts()
        jobs = next(p for p in prompts if p["name"] == "find_freelance_jobs")
        system_msg = jobs["messages"][0]
        assert "CV" in system_msg["content"] or "cv" in system_msg["content"]
        assert "{cv}" in jobs["messages"][1]["content"]


class TestPromptSettings:
    def test_defaults(self) -> None:
        settings = PromptSettings()
        assert settings.enabled is True
        assert settings.templates == _load_default_prompts()

    def test_enabled_can_be_disabled(self) -> None:
        settings = PromptSettings(enabled=False)
        assert settings.enabled is False

    def test_templates_from_json_string(self) -> None:
        templates = [
            {
                "name": "test_prompt",
                "description": "A test",
                "messages": [{"role": "user", "content": "Hello"}],
            }
        ]
        settings = PromptSettings(templates_json=json.dumps(templates))
        assert len(settings.templates) == 1
        assert settings.templates[0]["name"] == "test_prompt"

    def test_templates_empty_string_returns_defaults(self) -> None:
        settings = PromptSettings(templates_json="")
        assert settings.templates == _load_default_prompts()

    def test_templates_invalid_json_returns_defaults(self) -> None:
        settings = PromptSettings(templates_json="not valid json")
        assert settings.templates == _load_default_prompts()

    def test_templates_list_overrides_json(self) -> None:
        custom = [
            {
                "name": "custom",
                "description": "C",
                "messages": [{"role": "user", "content": "Hi"}],
            }
        ]
        settings = PromptSettings(
            templates=custom,
            templates_json='[{"name": "other", "description": "O", "messages": []}]',
        )
        assert len(settings.templates) == 1
        assert settings.templates[0]["name"] == "custom"


class TestMakePromptFunction:
    def test_creates_function_with_correct_name(self) -> None:
        messages = [{"role": "user", "content": "Test message"}]
        func = _make_prompt_function("my_prompt", messages, "Test description")
        assert func.__name__ == "my_prompt"
        assert func.__doc__ == "Test description"

    def test_returns_message_list(self) -> None:
        messages = [
            {"role": "user", "content": "First message"},
            {"role": "assistant", "content": "Response"},
        ]
        func = _make_prompt_function("test", messages, "Desc")
        result = func()
        assert isinstance(result, list)
        assert len(result) == 2
        assert result[0].role == "user"
        assert "First message" in result[0].content.text
        assert result[1].role == "assistant"
        assert "Response" in result[1].content.text

    def test_system_message_merged_into_first_user(self) -> None:
        messages = [
            {"role": "system", "content": "System prompt"},
            {"role": "user", "content": "User message"},
        ]
        func = _make_prompt_function("test", messages, "Desc")
        result = func()
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0].role == "user"
        assert "System prompt" in result[0].content.text
        assert "User message" in result[0].content.text

    def test_parameterized_prompt_replaces_placeholders(self) -> None:
        messages = [
            {"role": "user", "content": "Search for apartments in {city}, {nation}"},
        ]
        arguments = {
            "city": {"type": "string", "default": "Munich"},
            "nation": {"type": "string", "default": "Germany"},
        }
        func = _make_prompt_function("test", messages, "Desc", arguments)
        result = func()
        assert len(result) == 1
        assert "Munich" in result[0].content.text
        assert "Germany" in result[0].content.text
        assert "{city}" not in result[0].content.text
        assert "{nation}" not in result[0].content.text

    def test_parameterized_prompt_with_custom_args(self) -> None:
        messages = [
            {
                "role": "user",
                "content": "Search in {city}, {nation}, near {transport_types}",
            },
        ]
        arguments = {
            "city": {"type": "string"},
            "nation": {"type": "string"},
            "transport_types": {"type": "array", "default": ["bus", "tram"]},
        }
        func = _make_prompt_function("test", messages, "Desc", arguments)
        result = func(
            city="Berlin", nation="Germany", transport_types=["U-Bahn", "S-Bahn"]
        )
        assert len(result) == 1
        assert "Berlin" in result[0].content.text
        assert "Germany" in result[0].content.text
        assert "U-Bahn" in result[0].content.text
        assert "S-Bahn" in result[0].content.text

    def test_parameterized_prompt_uses_defaults(self) -> None:
        messages = [
            {"role": "user", "content": "Search in {city}, {nation}"},
        ]
        arguments = {
            "city": {"type": "string", "default": "Heidelberg"},
            "nation": {"type": "string", "default": "Germany"},
        }
        func = _make_prompt_function("test", messages, "Desc", arguments)
        result = func()
        assert len(result) == 1
        assert "Heidelberg" in result[0].content.text
        assert "Germany" in result[0].content.text


class TestRegisterPrompts:
    @pytest.mark.asyncio
    async def test_disabled_does_not_register(self) -> None:
        mcp = MagicMock()
        settings = PromptSettings(enabled=False)
        register_prompts(mcp, settings)
        mcp.prompt.assert_not_called()

    @pytest.mark.asyncio
    async def test_enabled_uses_defaults_from_json(self) -> None:
        mcp = MagicMock()
        mcp.prompt.return_value = lambda f: f
        settings = PromptSettings(enabled=True, templates_json="")
        register_prompts(mcp, settings)
        expected_count = len(_load_default_prompts())
        assert mcp.prompt.call_count == expected_count

    @pytest.mark.asyncio
    async def test_registers_custom_templates(self) -> None:
        mcp = MagicMock()
        mcp.prompt.return_value = lambda f: f
        custom_templates = [
            {
                "name": "custom1",
                "description": "Custom prompt 1",
                "messages": [{"role": "user", "content": "Hi"}],
            },
            {
                "name": "custom2",
                "description": "Custom prompt 2",
                "messages": [{"role": "user", "content": "Hello"}],
            },
        ]
        settings = PromptSettings(enabled=True, templates=custom_templates)
        register_prompts(mcp, settings)
        assert mcp.prompt.call_count == 2

    @pytest.mark.asyncio
    async def test_skips_invalid_template(self) -> None:
        mcp = MagicMock()
        mcp.prompt.return_value = lambda f: f
        invalid_templates: list[dict[str, Any]] = [
            {"name": "missing_messages", "description": "No messages"},
            {
                "description": "Missing name",
                "messages": [{"role": "user", "content": "Hi"}],
            },
            {
                "name": "valid",
                "description": "Valid",
                "messages": [{"role": "user", "content": "Hi"}],
            },
        ]
        settings = PromptSettings(enabled=True, templates=invalid_templates)
        register_prompts(mcp, settings)
        assert mcp.prompt.call_count == 1

    @pytest.mark.asyncio
    async def test_no_templates_logs_warning(self) -> None:
        mcp = MagicMock()
        mcp.prompt.return_value = lambda f: f
        settings = PromptSettings(enabled=True, templates=[])
        register_prompts(mcp, settings)
        assert mcp.prompt.call_count == 0
