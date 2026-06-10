from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://story:story123@localhost:5432/story_extractor"
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-v4-pro"

    # Feishu
    feishu_app_id: str = ""
    feishu_app_secret: str = ""

    # Feishu Bitable (多维表格) — auto-set after first init
    bitable_app_token: str = ""
    bitable_table_id: str = ""

    # Conversation limits
    max_messages_per_conversation: int = 60
    story_min_words: int = 1500
    story_max_words: int = 2000

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
