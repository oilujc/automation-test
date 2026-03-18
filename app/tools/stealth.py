"""
Módulo de Anti-Detección para Playwright
Implementa técnicas avanzadas para evitar detección de bots
"""

import asyncio
import random
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from playwright.async_api import Page, BrowserContext


@dataclass
class StealthConfig:
    """Configuración de stealth avanzada"""

    enabled: bool = True
    randomize_viewport: bool = True
    randomize_user_agent: bool = True
    mask_webdriver: bool = True
    mask_language: bool = True
    mask_permissions: bool = True
    mask_webrtc: bool = True
    mask_plugins: bool = True
    hide_chrome_props: bool = True

    viewport_widths: List[int] = None
    viewport_heights: List[int] = None
    user_agents: List[str] = None

    def __post_init__(self):
        if self.viewport_widths is None:
            self.viewport_widths = [1920, 1366, 1536, 1440, 1280]
        if self.viewport_heights is None:
            self.viewport_heights = [1080, 768, 864, 900, 720]
        if self.user_agents is None:
            self.user_agents = [
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
            ]


class StealthManager:
    """
    Gestor de configuraciones anti-detección.
    Aplica múltiples técnicas para evitar ser detectado como bot.
    """

    def __init__(self, page: Page, config: Optional[StealthConfig] = None):
        self.page = page
        self.config = config or StealthConfig()
        self._original_viewport = None

    async def apply_additional_stealth(self):
        """Aplica técnicas adicionales de stealth via JS (además de playwright-stealth)"""
        if not self.config.enabled:
            return

        if self.config.randomize_user_agent:
            await self._randomize_user_agent()

        if self.config.mask_language:
            await self._mask_language()

        if self.config.mask_webrtc:
            await self._mask_webrtc()

        if self.config.mask_permissions:
            await self._mask_permissions()

    async def apply_stealth(self):
        """Método async para compatibilidad - llama a apply_additional_stealth"""
        await self.apply_additional_stealth()

    async def _randomize_user_agent(self):
        """Randomiza el User-Agent"""
        ua = random.choice(self.config.user_agents)
        await self.page.set_extra_http_headers({"User-Agent": ua})

    async def _mask_language(self):
        """Randomiza los idiomas del navegador"""
        languages = ["en-US", "en-GB", "es-ES", "es-MX", "de-DE", "fr-FR"]
        lang = random.choice(languages)

        await self.page.add_init_script(f"""
            Object.defineProperty(navigator, 'languages', {{
                get: () => ['{lang}', '{lang.split("-")[0]}', 'en'],
                configurable: true
            }});
            Object.defineProperty(navigator, 'language', {{
                get: () => '{lang}',
                configurable: true
            }});
        """)

    async def _mask_permissions(self):
        """Simula permisos de navegador normales"""
        await self.page.add_init_script("""
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
        """)

    async def _mask_webrtc(self):
        """Bloquea/oculta WebRTC para evitar fugas de IP"""
        await self.page.add_init_script("""
            const originalRTCPeerConnection = window.RTCPeerConnection;
            window.RTCPeerConnection = function(...args) {
                const pc = new originalRTCPeerConnection(...args);
                pc.createDataChannel = () => {};
                return pc;
            };
            Object.defineProperty(window, 'RTCPeerConnection', {
                value: window.RTCPeerConnection
            });
            
            if (window.webkitRTCPeerConnection) {
                window.webkitRTCPeerConnection = window.RTCPeerConnection;
            }
        """)

    async def simulate_human_behavior(self):
        """
        Simula comportamientos humanos básicos.
        Útil para ejecutar entre acciones.
        """
        await asyncio.sleep(random.uniform(0.1, 0.5))


async def verify_stealth(page: Page) -> Dict[str, Any]:
    """
    Verifica el estado de stealth de una página.
    Útil para debugging y testing.

    Returns:
        Dict con resultados de las verificaciones
    """
    results = {}

    results["webdriver"] = await page.evaluate("""
        () => navigator.webdriver
    """)

    results["plugins_length"] = await page.evaluate("""
        () => navigator.plugins.length
    """)

    results["languages"] = await page.evaluate("""
        () => navigator.languages
    """)

    results["user_agent"] = await page.evaluate("""
        () => navigator.userAgent
    """)

    results["permissions"] = await page.evaluate("""
        () => {
            return navigator.permissions ? 
                'supported' : 'not supported';
        }
    """)

    results["chrome_props"] = await page.evaluate("""
        () => {
            return {
                hasChrome: !!window.chrome,
                hasRuntime: !!(window.chrome && window.chrome.runtime)
            };
        }
    """)

    return results
