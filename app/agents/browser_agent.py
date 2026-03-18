"""
Agente de Navegador Web basado en Agno
Integra Playwright con capacidades de IA para automatización inteligente
"""

import asyncio
from typing import Optional, Dict, Any
from dataclasses import dataclass

import agno
from agno.agent import Agent
from agno.models.deepseek import DeepSeek
from playwright.async_api import async_playwright, Page, Browser

from app.tools.playwright_tools import PlaywrightTools
from app.tools.stealth import StealthConfig, StealthManager, verify_stealth
from app.config.settings import settings


@dataclass
class BrowserAgentConfig:
    """Configuración del agente de navegador"""

    headless: bool = False
    stealth: bool = True
    viewport_width: int = 1920
    viewport_height: int = 1080
    user_agent: Optional[str] = None
    proxy: Optional[str] = None
    slow_mo: int = 0
    model_id: str = "deepseek-chat"
    api_key: Optional[str] = None

    stealth_config: Optional[StealthConfig] = None


class BrowserAgent:
    """
    Agente de navegación web con IA.
    Combina Playwright para automatización con Agno para razonamiento.
    Incluye anti-detección de bots con playwright-stealth.
    """

    def __init__(self, config: Optional[BrowserAgentConfig] = None):
        self.config = config or BrowserAgentConfig()
        self.page: Optional[Page] = None
        self.browser: Optional[Browser] = None
        self.playwright = None
        self.agent: Optional[Agent] = None
        self._tools = None
        self._stealth_manager: Optional[StealthManager] = None
        self._stealth_results: Optional[Dict[str, Any]] = None
        self._stealth_context = None

    async def initialize(self):
        """Inicializa Playwright y el agente Agno"""
        await self._init_browser()
        self._init_agent()

    async def _init_browser(self):
        """Configura e inicia el navegador con anti-detección"""
        from playwright_stealth import Stealth

        if self.config.stealth:
            self._stealth_context = Stealth().use_async(async_playwright())
            self.playwright = await self._stealth_context.__aenter__()
        else:
            self.playwright = await async_playwright().start()

        launch_options = {
            "headless": self.config.headless,
            "slow_mo": self.config.slow_mo,
        }

        browser = await self.playwright.chromium.launch(**launch_options)
        self.browser = browser

        context_options = {
            "viewport": {
                "width": self.config.viewport_width,
                "height": self.config.viewport_height,
            },
            "ignore_https_errors": True,
        }

        if self.config.user_agent:
            context_options["user_agent"] = self.config.user_agent

        if self.config.proxy:
            context_options["proxy"] = {"server": self.config.proxy}

        context = await browser.new_context(**context_options)
        self.page = await context.new_page()

        if self.config.stealth:
            stealth_config = self.config.stealth_config or StealthConfig()
            stealth_manager = StealthManager(self.page, stealth_config)
            stealth_manager.apply_additional_stealth()
            self._stealth_manager = stealth_manager
            self._stealth_results = await verify_stealth(self.page)

    def _init_agent(self):
        """Configura el agente Agno con herramientas de Playwright"""
        self._tools = PlaywrightTools(self.page)

        tool_dict = {name: getattr(self._tools, name) for name in dir(self._tools)}
        tools = [v for k, v in tool_dict.items() if callable(v) and not k.startswith("_")]

        print("   ✓ Herramientas de Playwright cargadas:", tool_dict)

        stealth_status = "habilitado" if self.config.stealth else "deshabilitado"

        self.agent = Agent(
            model=DeepSeek(
                id=self.config.model_id,
                api_key=self.config.api_key or settings.agent_api_key,
            ),
            tools=tools,
            system_message=f"""Eres un asistente de automatización web especializado en evadir detección de bots.
            
            Características:
            - Stealth mode: {stealth_status}
            - Simula comportamiento humano
            - Evita detecciones anti-bot comunes
            
            Puedes controlar un navegador Chromium para:
            - Navegar a páginas web
            - Rellenar formularios y hacer clic en botones
            - Extraer información de páginas
            - Tomar capturas de pantalla
            - Ejecutar JavaScript personalizado
            
            Usa las herramientas disponibles para completar las tareas.
            Proporciona resultados claros y concisos.""",
            markdown=True,
        )

    async def run(self, task: str) -> str:
        """Ejecuta una tarea con el agente"""
        if not self.agent:
            return "Error: Agente no inicializado. Llama a initialize() primero."

        response = await self.agent.arun(task)
        return response.content if hasattr(response, "content") else str(response)

    def get_tools(self) -> PlaywrightTools:
        """Retorna las herramientas para uso directo"""
        return self._tools

    def get_stealth_status(self) -> Optional[Dict[str, Any]]:
        """Retorna el estado de stealth del navegador"""
        return self._stealth_results

    async def verify_stealth(self) -> Dict[str, Any]:
        """Verifica y retorna el estado actual de anti-detección"""
        return await verify_stealth(self.page)

    async def human_delay(self):
        """Simula delay humano entre acciones"""
        if self._stealth_manager:
            await self._stealth_manager.simulate_human_behavior()
        else:
            await asyncio.sleep(0.1)

    async def close(self):
        """Cierra el navegador y recursos"""
        if self.page:
            await self.page.close()
        if self.browser:
            await self.browser.close()
        if self._stealth_context:
            await self._stealth_context.__aexit__(None, None, None)
        elif self.playwright:
            await self.playwright.stop()


class MultiTabAgent:
    """
    Agente con soporte para múltiples pestañas.
    Incluye anti-detección en todas las pestañas.
    """

    def __init__(self, num_tabs: int = 3, config: Optional[BrowserAgentConfig] = None):
        self.config = config or BrowserAgentConfig()
        self.num_tabs = num_tabs
        self.tabs: Dict[int, Page] = {}
        self.agent: Optional[Agent] = None
        self._current_tab = 0
        self._stealth_managers: Dict[int, StealthManager] = {}
        self._stealth_context = None

    async def initialize(self):
        """Inicializa múltiples pestañas con stealth"""
        from playwright_stealth import Stealth

        if self.config.stealth:
            self._stealth_context = Stealth().use_async(async_playwright())
            playwright = await self._stealth_context.__aenter__()
        else:
            playwright = await async_playwright().start()

        browser = await playwright.chromium.launch(
            headless=self.config.headless, slow_mo=self.config.slow_mo
        )

        context_options = {
            "viewport": {
                "width": self.config.viewport_width,
                "height": self.config.viewport_height,
            },
            "ignore_https_errors": True,
        }

        context = await browser.new_context(**context_options)

        for i in range(self.num_tabs):
            page = await context.new_page()
            self.tabs[i] = page

            if self.config.stealth:
                stealth_config = self.config.stealth_config or StealthConfig()
                stealth_manager = StealthManager(page, stealth_config)
                stealth_manager.apply_additional_stealth()
                self._stealth_managers[i] = stealth_manager

        self._init_agent(context, browser, playwright)

    def _init_agent(self, context, browser, playwright):
        """Configura el agente con acceso a múltiples pestañas"""

        async def switch_tab(tab_id: int) -> str:
            if tab_id in self.tabs:
                self._current_tab = tab_id
                return f"Cambiado a pestaña {tab_id}"
            return f"Pestaña {tab_id} no existe. Pestañas disponibles: {list(self.tabs.keys())}"

        async def open_new_tab(url: str = "about:blank") -> str:
            new_page = await context.new_page()
            tab_id = max(self.tabs.keys()) + 1 if self.tabs else 0
            self.tabs[tab_id] = new_page
            self._current_tab = tab_id

            if self.config.stealth:
                stealth_config = self.config.stealth_config or StealthConfig()
                stealth_manager = StealthManager(new_page, stealth_config)
                stealth_manager.apply_additional_stealth()
                self._stealth_managers[tab_id] = stealth_manager

            if url != "about:blank":
                await new_page.goto(url)
            return f"Nueva pestaña {tab_id} abierta: {url}"

        tools = PlaywrightTools(self.tabs[self._current_tab])
        tools.switch_tab = switch_tab
        tools.open_new_tab = open_new_tab

        tool_dict = {name: getattr(tools, name) for name in dir(tools)}
        tool_dict = {
            k: v for k, v in tool_dict.items() if callable(v) and not k.startswith("_")
        }

        stealth_status = "habilitado" if self.config.stealth else "deshabilitado"

        self.agent = Agent(
            model=DeepSeek(id=self.config.model_id),
            tools=tool_dict,
            system_message=f"""Eres un asistente de automatización web con soporte multi-pestaña y anti-detección.
            
            Stealth mode: {stealth_status}
            
            Herramientas disponibles:
            - navigate(url): Navega en la pestaña actual
            - click(selector): Hace clic en elemento
            - fill(selector, text): Rellena campo
            - switch_tab(tab_id): Cambia entre pestañas
            - open_new_tab(url): Abre nueva pestaña
            
            Pestañas disponibles: """
            + str(list(self.tabs.keys())),
            markdown=True,
        )

    async def run(self, task: str) -> str:
        """Ejecuta tarea"""
        response = await self.agent.arun(task)
        return response.content if hasattr(response, "content") else str(response)

    async def close(self):
        """Cierra todas las pestañas"""
        for page in self.tabs.values():
            await page.close()
        if self._stealth_context:
            await self._stealth_context.__aexit__(None, None, None)
