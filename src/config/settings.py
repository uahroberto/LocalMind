"""
Configuration settings for LocalMind application.

Loads environment variables for database, LLM, and Ollama configuration.
"""

import os
from typing import Optional

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""

    # Database configuration
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "localmind_db")
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "localmind_user")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "password")
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "db")
    POSTGRES_PORT: str = os.getenv("POSTGRES_PORT", "5432")

    # LLM configuration
    LLM_MODEL: str = os.getenv("LLM_MODEL", "qwen2.5:7b")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "mxbai-embed-large")

    # Ollama configuration
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://ollama:11434")

    @classmethod
    def get_db_connection_string(cls) -> str:
        """Generate PostgreSQL connection string."""
        return (
            f"dbname={cls.POSTGRES_DB} "
            f"user={cls.POSTGRES_USER} "
            f"password={cls.POSTGRES_PASSWORD} "
            f"host={cls.POSTGRES_HOST} "
            f"port={cls.POSTGRES_PORT}"
        )


settings = Settings()
