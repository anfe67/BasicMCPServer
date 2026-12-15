from pydantic_settings import BaseSettings


class ServerSettings(BaseSettings):
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    SERVER_NAME: str = "Local Web Search"

    model_config = {"env_prefix": "BASIC_MCP_SERVER_"}
