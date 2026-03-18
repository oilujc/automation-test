"""
Kyo Automation - Punto de Entrada Principal
Chat interactivo con Agente IA + Human-in-the-Loop + Stealth
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.agents.browser_agent import BrowserAgent, BrowserAgentConfig
from app.human_loop.human_in_the_loop import HumanInTheLoop, InterventionHandler
from app.chat.cli_chat import ChatInterface, InteractiveAgent
from app.tools.stealth import StealthConfig
from app.config.settings import settings


def print_banner():
    """Imprime el banner de Kyo Automation"""
    banner = """
╔══════════════════════════════════════════════════════════════════════╗
║                                                                      ║
║   ██╗    ██╗███████╗██╗      ██████╗ ██████╗ ███╗   ███╗███████╗    ║
║   ██║    ██║██╔════╝██║     ██╔════╝██╔═══██╗████╗ ████║██╔════╝    ║
║   ██║ █╗ ██║█████╗  ██║     ██║     ██║   ██║██╔████╔██║█████╗      ║
║   ██║███╗██║██╔══╝  ██║     ██║     ██║   ██║██║╚██╔╝██║██╔══╝      ║
║   ╚███╔███╔╝███████╗███████╗╚██████╗╚██████╔╝██║ ╚═╝ ██║███████╗    ║
║    ╚══╝╚══╝ ╚══════╝╚══════╝ ╚═════╝ ╚═════╝ ╚═╝     ╚═╝╚══════╝    ║
║                                                                      ║
║   Automatización Web con IA + Anti-Detección + Human-in-the-Loop     ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
"""
    print(banner)


async def main():
    """Función principal"""
    print_banner()

    print("\n📋 Configuración:")
    print(f"   • Headless: {settings.playwright_headless}")
    print(f"   • Stealth: {settings.playwright_stealth}")
    print(f"   • Modelo: {settings.agent_model}")

    stealth_config = StealthConfig(
        enabled=True,
        randomize_viewport=True,
        randomize_user_agent=True,
        mask_webdriver=True,
        mask_language=True,
        mask_webrtc=True,
        mask_plugins=True,
    )

    browser_config = BrowserAgentConfig(
        headless=settings.playwright_headless,
        stealth=settings.playwright_stealth,
        stealth_config=stealth_config,
        slow_mo=30,
    )

    print("\n🚀 Inicializando navegador...")

    try:
        browser_agent = BrowserAgent(browser_config)
        await browser_agent.initialize()
        print("   ✓ Navegador iniciado")

        stealth_status = await browser_agent.verify_stealth()
        print(f"   ✓ Stealth activo: webdriver={stealth_status['webdriver']}")

        hitl = HumanInTheLoop(auto_approve_low_risk=False)
        hitl_handler = InterventionHandler(hitl)
        print("   ✓ Sistema Human-in-the-Loop listo")

        interactive = InteractiveAgent(browser_agent, hitl_handler)

        print("\n" + "=" * 60)
        print("  CHAT INTERACTIVO INICIADO")
        print("=" * 60)
        print("\n💡 Escribe tus tareas en lenguaje natural o usa /help")
        print("   El agente las ejecutará en el navegador.")
        print("   Se pausará si detecta CAPTCHAs, logins, o datos sensibles.")
        print("-" * 60)

        await interactive.run_chat()

    except KeyboardInterrupt:
        print("\n\n🛑 Interrumpido por el usuario")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()

    finally:
        if "browser_agent" in locals():
            await browser_agent.close()
            print("\n✓ Navegador cerrado")


if __name__ == "__main__":
    asyncio.run(main())
