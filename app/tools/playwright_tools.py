"""
Herramientas de Playwright para Agno Agent
"""

import asyncio
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from playwright.async_api import Page, Locator


@dataclass
class NavigationResult:
    url: str
    title: str
    status: bool
    message: str = ""


class PlaywrightTools:
    """
    Colección de herramientas de navegación web para el agente.
    Cada método retorna un string descriptivo del resultado.
    """

    def __init__(self, page: Page):
        self.page = page

    async def navigate(self, url: str) -> str:
        """Navega a una URL y retorna información de la página"""
        try:
            response = await self.page.goto(url, wait_until="domcontentloaded")
            await asyncio.sleep(0.3)

            if response and response.ok:
                return f"✓ Navegado a {url}\n  Título: {await self.page.title()}\n  Status: {response.status}"
            return f"⚠ Navegado a {url} pero status: {response.status if response else 'unknown'}"
        except Exception as e:
            return f"✗ Error navegando a {url}: {str(e)}"

    async def click(self, selector: str) -> str:
        """Hace clic en el primer elemento que coincida con el selector CSS"""
        try:
            await self.page.click(selector)
            await asyncio.sleep(0.2)
            return f"✓ Clic exitoso en: {selector}"
        except Exception as e:
            return f"✗ Error en clic ({selector}): {str(e)}"

    async def click_all(self, selector: str) -> str:
        """Hace clic en todos los elementos que coincidan con el selector"""
        try:
            count = await self.page.locator(selector).count()
            await self.page.locator(selector).click()
            await asyncio.sleep(0.2)
            return f"✓ Clic en {count} elementos: {selector}"
        except Exception as e:
            return f"✗ Error en clic múltiple ({selector}): {str(e)}"

    async def fill(self, selector: str, text: str) -> str:
        """Rellena un campo de texto"""
        try:
            await self.page.fill(selector, text)
            return f"✓ Campo {selector} rellenado con: {text[:50]}{'...' if len(text) > 50 else ''}"
        except Exception as e:
            return f"✗ Error rellenando ({selector}): {str(e)}"

    async def type_text(self, selector: str, text: str, delay: int = 50) -> str:
        """Escribe texto con delay para simular escritura humana"""
        try:
            await self.page.type(selector, text, delay=delay)
            return f"✓ Texto escrito en {selector}"
        except Exception as e:
            return f"✗ Error escribiendo ({selector}): {str(e)}"

    async def get_text(self, selector: str) -> str:
        """Obtiene el texto plano de un elemento"""
        try:
            text = await self.page.text_content(selector)
            if text:
                cleaned = text.strip().replace("\n", " ")[:200]
                return f'Texto en {selector}: "{cleaned}"'
            return f"Elemento {selector} está vacío"
        except Exception as e:
            return f"✗ Error obteniendo texto ({selector}): {str(e)}"

    async def get_html(self, selector: Optional[str] = None) -> str:
        """Obtiene el HTML de un elemento o de toda la página"""
        try:
            if selector:
                html = await self.page.inner_html(selector)
            else:
                html = await self.page.content()
            return f"HTML ({selector or 'page'}): {html[:500]}..."
        except Exception as e:
            return f"✗ Error obteniendo HTML: {str(e)}"

    async def get_attribute(self, selector: str, attribute: str) -> str:
        """Obtiene el valor de un atributo específico"""
        try:
            value = await self.page.get_attribute(selector, attribute)
            return f"Atributo {attribute} de {selector}: {value}"
        except Exception as e:
            return f"✗ Error obteniendo atributo: {str(e)}"

    async def screenshot(
        self, path: str = "screenshot.png", full_page: bool = False
    ) -> str:
        """Captura de pantalla"""
        try:
            await self.page.screenshot(path=path, full_page=full_page)
            return f"✓ Captura guardada: {path}"
        except Exception as e:
            return f"✗ Error en screenshot: {str(e)}"

    async def evaluate(self, script: str) -> str:
        """Ejecuta JavaScript en el contexto de la página"""
        try:
            result = await self.page.evaluate(script)
            return f"JS Result: {str(result)[:200]}"
        except Exception as e:
            return f"✗ Error JS: {str(e)}"

    async def wait_for(
        self, selector: str, timeout: int = 30000, state: str = "visible"
    ) -> str:
        """Espera a que un elemento esté en un estado específico"""
        try:
            await self.page.wait_for_selector(selector, timeout=timeout, state=state)
            return f"✓ Elemento {selector} ahora está {state}"
        except Exception as e:
            return f"✗ Timeout esperando {selector}: {str(e)}"

    async def scroll(
        self, direction: str = "down", amount: int = 500, selector: Optional[str] = None
    ) -> str:
        """Scroll en la página o dentro de un elemento"""
        try:
            if selector:
                await self.page.locator(selector).scroll_by(amount=amount)
            else:
                delta = amount if direction == "down" else -amount
                await self.page.evaluate(f"window.scrollBy(0, {delta})")
            return f"✓ Scrolleado {direction} {amount}px"
        except Exception as e:
            return f"✗ Error en scroll: {str(e)}"

    async def scroll_to_element(self, selector: str) -> str:
        """Scroll hasta que un elemento sea visible"""
        try:
            await self.page.locator(selector).scroll_into_view_if_needed()
            return f"✓ Scroll a {selector}"
        except Exception as e:
            return f"✗ Error scroll a elemento: {str(e)}"

    async def select_option(self, selector: str, value: str) -> str:
        """Selecciona una opción en un dropdown/select"""
        try:
            await self.page.select_option(selector, value)
            return f"✓ Opción seleccionada: {value}"
        except Exception as e:
            return f"✗ Error seleccionando: {str(e)}"

    async def check(self, selector: str) -> str:
        """Marca un checkbox como checked"""
        try:
            await self.page.check(selector)
            return f"✓ Checkbox marcado: {selector}"
        except Exception as e:
            return f"✗ Error marcando checkbox: {str(e)}"

    async def uncheck(self, selector: str) -> str:
        """Desmarca un checkbox"""
        try:
            await self.page.uncheck(selector)
            return f"✓ Checkbox desmarcado: {selector}"
        except Exception as e:
            return f"✗ Error desmarcando checkbox: {str(e)}"

    async def hover(self, selector: str) -> str:
        """Pasa el mouse sobre un elemento"""
        try:
            await self.page.hover(selector)
            return f"✓ Hover en {selector}"
        except Exception as e:
            return f"✗ Error en hover: {str(e)}"

    async def press(self, selector: str, key: str) -> str:
        """Presiona una tecla en un elemento"""
        try:
            await self.page.press(selector, key)
            return f"✓ Tecla '{key}' presionada en {selector}"
        except Exception as e:
            return f"✗ Error presionando tecla: {str(e)}"

    async def get_page_info(self) -> str:
        """Obtiene información general de la página actual"""
        try:
            title = await self.page.title()
            url = self.page.url
            return f"Página actual:\n  URL: {url}\n  Título: {title}"
        except Exception as e:
            return f"✗ Error obteniendo info: {str(e)}"

    async def find_elements(self, selector: str) -> str:
        """Encuentra todos los elementos que coincidan con el selector"""
        try:
            elements = await self.page.locator(selector).all()
            count = len(elements)
            return f"Encontrados {count} elementos: {selector}"
        except Exception as e:
            return f"✗ Error buscando elementos: {str(e)}"

    async def is_visible(self, selector: str) -> str:
        """Verifica si un elemento es visible"""
        try:
            visible = await self.page.locator(selector).is_visible()
            status = "visible" if visible else "no visible"
            return f"Elemento {selector}: {status}"
        except Exception as e:
            return f"✗ Error verificando visibilidad: {str(e)}"
