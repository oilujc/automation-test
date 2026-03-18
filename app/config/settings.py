"""
Configuración centralizada de Kyo Automation
"""

import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

load_dotenv()  # Carga variables de entorno desde .env


@dataclass
class Settings:
    """Configuración global de la aplicación"""

    agent_api_key: Optional[str] = os.getenv("DEEPSEEK_API_KEY")
    playwright_headless: bool = False
    playwright_stealth: bool = True
    viewport_width: int = 1920
    viewport_height: int = 1080
    default_timeout: int = 30000
    slow_mo: int = 0

    agent_model: str = "deepseek-chat"

    @classmethod
    def from_env(cls) -> "Settings":
        """Crea Settings desde variables de entorno"""
        return cls(
            agent_api_key=os.getenv("DEEPSEEK_API_KEY"),
            playwright_headless=os.getenv("HEADLESS", "false").lower() == "true",
            playwright_stealth=os.getenv("STEALTH", "true").lower() == "true",
        )


settings = Settings.from_env()
