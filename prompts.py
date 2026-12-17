import re
from collections.abc import Callable
from typing import Any, cast

from fastmcp import FastMCP
from fastmcp.prompts import Message
from loguru import logger

from server_settings import PromptSettings


def register_prompts(mcp: FastMCP, settings: PromptSettings) -> None:
    """Register prompt templates from settings.

    Args:
        mcp: The FastMCP server instance
        settings: Prompt settings containing enabled flag and template list
    """
    if not settings.enabled:
        logger.info("Prompts disabled in settings")
        return

    templates = settings.templates

    if not templates:
        logger.info("No prompt templates configured")
        return

    for template in templates:
        name = template.get("name")
        description = template.get("description", "")
        messages = template.get("messages", [])
        arguments = template.get("arguments", {})

        if not name or not messages:
            logger.warning(
                f"Skipping invalid prompt template (missing name or messages): {template}"
            )
            continue

        func = _make_prompt_function(name, messages, description, arguments)
        func = mcp.prompt()(func)
        logger.info(f"Registered prompt: {name}")


def _format_arg_signature(arg_name: str, arg_def: dict[str, Any]) -> str:
    """Format a function parameter with type hint and default value."""
    arg_type = arg_def.get("type", "str")
    default = arg_def.get("default")

    type_map = {
        "string": "str",
        "str": "str",
        "integer": "int",
        "int": "int",
        "number": "float",
        "float": "float",
        "boolean": "bool",
        "bool": "bool",
        "array": "list",
        "list": "list",
    }

    py_type = type_map.get(arg_type, "str")

    if default is not None:
        if arg_type in ("array", "list") or arg_type in ("string", "str"):
            default_str = repr(default)
        else:
            default_str = repr(default)
        return f"{arg_name}: {py_type} = {default_str}"
    return f"{arg_name}: {py_type}"


def _build_function_code(
    name: str,
    messages: list[dict[str, Any]],
    arguments: dict[str, Any],
    description: str,
) -> str:
    """Build the function source code with arguments.

    Returns:
        The generated function source code
    """
    if not arguments:
        signature = ""
    else:
        param_parts = []
        for arg_name, arg_def in arguments.items():
            param_parts.append(_format_arg_signature(arg_name, arg_def))

        signature = ", ".join(param_parts)

    # Collect all placeholder names from messages
    all_placeholders = set()
    for msg in messages:
        content = msg.get("content", "")
        placeholders = re.findall(r"\{(\w+)\}", content)
        all_placeholders.update(placeholders)

    # Build function body
    lines = [f"def {name}({signature}) -> list[Message]:"]
    lines.append('    """Prompt function with parameterized arguments."""')
    lines.append("    system_content = ''")
    lines.append("    result = []")
    lines.append("")
    lines.append("    for m in messages:")
    lines.append("        role = m['role']")
    lines.append("        content = m.get('content', '')")
    lines.append("")
    lines.append("        # Replace placeholders with argument values")
    lines.append("        for placeholder, value in args_dict.items():")
    lines.append("            if isinstance(value, list):")
    lines.append("                value = ', '.join(str(v) for v in value)")
    lines.append(
        "            content = content.replace(f'{{{placeholder}}}', str(value))"
    )
    lines.append("")
    lines.append("        if role == 'system':")
    lines.append("            system_content += content + '\\n\\n'")
    lines.append("        else:")
    lines.append("            if system_content and not result:")
    lines.append("                combined = system_content + content")
    lines.append("                result.append(Message(role=role, content=combined))")
    lines.append("                system_content = ''")
    lines.append("            else:")
    lines.append("                result.append(Message(role=role, content=content))")
    lines.append("")
    lines.append("    return result")

    # Build args_dict definition
    args_lines = ["    args_dict = {"]
    for arg_name in arguments:
        args_lines.append(f"        '{arg_name}': {arg_name},")
    args_lines.append("    }")

    # Insert args_dict after the docstring
    final_lines = []
    for line in lines:
        final_lines.append(line)
        if '"""Prompt function' in line:
            final_lines.append("")
            final_lines.extend(args_lines)
            final_lines.append("")

    return "\n".join(final_lines)


def _make_prompt_function(
    name: str,
    messages: list[dict[str, Any]],
    description: str,
    arguments: dict[str, Any] | None = None,
) -> Callable[..., Any]:
    """Create a prompt function from a template with optional arguments.

    Args:
        name: The prompt name (used as function name)
        messages: List of message dicts with 'role' and 'content' keys
        description: Prompt description for MCP registry
        arguments: Optional dict of argument definitions for parameterized prompts

    Returns:
        A decorated function that returns the prompt messages
    """
    if arguments:
        # Build function dynamically with arguments
        func_code = _build_function_code(name, messages, arguments, description)
        local_vars: dict[str, Any] = {"Message": Message, "messages": messages}
        exec(func_code, local_vars)  # noqa: S102
        func = local_vars[name]
    else:
        # Build function without arguments
        def prompt_func() -> list[Message]:
            system_content = ""
            result: list[Message] = []

            for m in messages:
                role = m["role"]
                if role == "system":
                    system_content += m["content"] + "\n\n"
                else:
                    if system_content and not result:
                        combined = system_content + m["content"]
                        result.append(Message(role=role, content=combined))
                        system_content = ""
                    else:
                        result.append(Message(role=role, content=m["content"]))

            return result

        func = prompt_func

    func.__name__ = name
    func.__doc__ = description
    return cast(Callable[..., Any], func)
