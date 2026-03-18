"""
Interfaz de Chat Interactivo para Kyo Automation
Permite conversar con el agente y manejar human-in-the-loop
"""
import asyncio
import sys
import signal
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import shlex


class MessageRole(Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    ACTION = "action"
    INTERVENTION = "intervention"


@dataclass
class Message:
    """Mensaje en el chat"""
    role: MessageRole
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ChatInterface:
    """
    Interfaz de chat interactiva para el agente de automatización.
    """
    
    def __init__(self, agent, hitl_handler=None):
        self.agent = agent
        self.hitl_handler = hitl_handler
        self.messages: List[Message] = []
        self.running = False
        self.command_history: List[str] = []
        self.history_index = -1
        
        signal.signal(signal.SIGINT, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Maneja Ctrl+C gracefully"""
        print("\n\n🛑 Deteniendo chat...")
        self.running = False
    
    def add_message(self, role: MessageRole, content: str, metadata: Dict = None):
        """Agrega un mensaje al historial"""
        msg = Message(
            role=role,
            content=content,
            metadata=metadata or {}
        )
        self.messages.append(msg)
        return msg
    
    def print_message(self, msg: Message):
        """Imprime un mensaje con formato"""
        timestamp = msg.timestamp.strftime("%H:%M:%S")
        
        if msg.role == MessageRole.USER:
            print(f"\n👤 [{timestamp}] Tú:")
            print(f"   {msg.content}")
        
        elif msg.role == MessageRole.ASSISTANT:
            print(f"\n🤖 [{timestamp}] Agente:")
            for line in msg.content.split('\n'):
                print(f"   {line}")
        
        elif msg.role == MessageRole.SYSTEM:
            print(f"\n⚙️  [{timestamp}] Sistema: {msg.content}")
        
        elif msg.role == MessageRole.ACTION:
            print(f"\n⚡ [{timestamp}] Acción: {msg.content}")
        
        elif msg.role == MessageRole.INTERVENTION:
            print(f"\n⚠️  [{timestamp}] INTERVENCIÓN: {msg.content}")
    
    def print_banner(self):
        """Imprime el banner inicial"""
        print("=" * 60)
        print("  Kyo Automation - Chat Interactivo con Agente IA")
        print("=" * 60)
        print("\nComandos disponibles:")
        print("  /help     - Muestra esta ayuda")
        print("  /status   - Estado del navegador")
        print("  /screenshot - Toma captura de pantalla")
        print("  /history  - Ver historial de chat")
        print("  /clear    - Limpiar pantalla")
        print("  /quit     - Salir del chat")
        print("\n" + "-" * 60)
    
    def print_help(self):
        """Muestra ayuda"""
        help_text = """
╔══════════════════════════════════════════════════════════╗
║                    COMANDOS DISPONIBLES                   ║
╠══════════════════════════════════════════════════════════╣
║  /help              - Muestra esta ayuda                 ║
║  /status            - Estado actual del navegador         ║
║  /screenshot [path] - Captura de pantalla                 ║
║  /navigate <url>    - Navegar a una URL específica        ║
║  /click <selector>  - Hacer clic en elemento CSS         ║
║  /fill <sel> <text> - Rellenar campo de texto            ║
║  /history           - Ver historial de conversación       ║
║  /pending           - Ver intervenciones pendientes       ║
║  /approve <id>      - Aprobar intervención                ║
║  /deny <id>         - Denegar intervención                ║
║  /clear             - Limpiar pantalla                   ║
║  /quit              - Salir del chat                     ║
╠══════════════════════════════════════════════════════════╣
║  También puedes escribir tus tareas en lenguaje natural   ║
║  y el agente las ejecutará.                               ║
╚══════════════════════════════════════════════════════════╝
"""
        print(help_text)
    
    async def handle_command(self, command: str) -> Optional[str]:
        """Procesa comandos especiales que empiezan con /"""
        parts = command.split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""
        
        if cmd == "/help":
            self.print_help()
            return None
        
        elif cmd == "/status":
            return await self._cmd_status()
        
        elif cmd == "/screenshot":
            return await self._cmd_screenshot(args)
        
        elif cmd == "/navigate":
            if not args:
                return "❌ Uso: /navigate <url>"
            return await self._cmd_navigate(args)
        
        elif cmd == "/click":
            if not args:
                return "❌ Uso: /click <selector>"
            return await self._cmd_click(args)
        
        elif cmd == "/fill":
            try:
                parts = shlex.split(args)
                if len(parts) < 2:
                    return "❌ Uso: /fill <selector> <texto>"
                selector, text = parts[0], parts[1]
                return await self._cmd_fill(selector, text)
            except:
                return "❌ Error al parsear el comando"
        
        elif cmd == "/history":
            return self._cmd_history()
        
        elif cmd == "/pending":
            return self._cmd_pending()
        
        elif cmd == "/approve":
            return await self._cmd_approve(args)
        
        elif cmd == "/deny":
            return await self._cmd_deny(args)
        
        elif cmd == "/clear":
            import os
            os.system('cls' if os.name == 'nt' else 'clear')
            return None
        
        elif cmd == "/quit":
            self.running = False
            return "👋 ¡Hasta luego!"
        
        else:
            return f"❌ Comando desconocido: {cmd}. Usa /help para ver comandos disponibles."
    
    async def _cmd_status(self) -> str:
        """Muestra estado del navegador"""
        try:
            if not self.agent.page:
                return "❌ Navegador no inicializado"
            
            url = self.agent.page.url
            title = await self.agent.page.title()
            
            status = f"""📊 Estado del Navegador:
   URL: {url}
   Título: {title}
   Stealth: {'✓ Activo' if self.agent.config.stealth else '✗ Inactivo'}
"""
            if hasattr(self.agent, 'get_stealth_status') and self.agent.get_stealth_status():
                status += "   Anti-detección: ✓ Verificado\n"
            
            return status
        except Exception as e:
            return f"❌ Error obteniendo estado: {e}"
    
    async def _cmd_screenshot(self, path: str) -> str:
        """Toma captura de pantalla"""
        try:
            path = path or f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            await self.agent.page.screenshot(path=path)
            return f"📸 Captura guardada: {path}"
        except Exception as e:
            return f"❌ Error tomando screenshot: {e}"
    
    async def _cmd_navigate(self, url: str) -> str:
        """Navega a una URL"""
        try:
            await self.agent.page.goto(url, wait_until="domcontentloaded")
            return f"✓ Navegado a {url}"
        except Exception as e:
            return f"❌ Error navegando: {e}"
    
    async def _cmd_click(self, selector: str) -> str:
        """Hace clic en un elemento"""
        try:
            await self.agent.page.click(selector)
            return f"✓ Clic en {selector}"
        except Exception as e:
            return f"❌ Error: {e}"
    
    async def _cmd_fill(self, selector: str, text: str) -> str:
        """Rellena un campo"""
        try:
            await self.agent.page.fill(selector, text)
            return f"✓ Rellenado {selector}"
        except Exception as e:
            return f"❌ Error: {e}"
    
    def _cmd_history(self) -> str:
        """Muestra historial de chat"""
        if not self.messages:
            return "📭 No hay mensajes en el historial"
        
        lines = ["\n📜 Historial de Chat:"]
        lines.append("-" * 40)
        
        for i, msg in enumerate(self.messages[-10:], 1):
            role_icon = {"user": "👤", "assistant": "🤖", "system": "⚙️"}.get(msg.role.value, "•")
            content = msg.content[:80] + "..." if len(msg.content) > 80 else msg.content
            lines.append(f"{i}. {role_icon} [{msg.role.value}] {content}")
        
        return "\n".join(lines)
    
    def _cmd_pending(self) -> str:
        """Muestra intervenciones pendientes"""
        if not self.hitl_handler:
            return "❌ Human-in-the-loop no configurado"
        
        pending = self.hitl_handler.hitl.get_pending_interventions()
        if not pending:
            return "✅ No hay intervenciones pendientes"
        
        lines = ["\n⚠️  Intervenciones Pendientes:"]
        lines.append("-" * 40)
        

        for intervention in pending:
            lines.append(f"  [{intervention.id}] {intervention.title}")
            lines.append(f"         Tipo: {intervention.type.value}")
            lines.append(f"         Desc: {intervention.description[:50]}...")
        
        lines.append("\n  Usa /approve <id> o /deny <id>")
        return "\n".join(lines)
    
    async def _cmd_approve(self, intervention_id: str) -> str:
        """Aprueba una intervención"""
        if not self.hitl_handler:
            return "❌ Human-in-the-loop no configurado"
        
        if not intervention_id:
            return "❌ Uso: /approve <id>"
        
        success = await self.hitl_handler.hitl.resolve_intervention(
            intervention_id,
            response={"approved": True},
            approved=True
        )
        
        if success:
            return f"✅ Intervención {intervention_id} aprobada"
        return f"❌ No se encontró intervención {intervention_id}"
    
    async def _cmd_deny(self, intervention_id: str) -> str:
        """Deniega una intervención"""
        if not self.hitl_handler:
            return "❌ Human-in-the-loop no configurado"
        
        if not intervention_id:
            return "❌ Uso: /deny <id>"
        
        success = await self.hitl_handler.hitl.resolve_intervention(
            intervention_id,
            response={"approved": False},
            approved=False
        )
        
        if success:
            return f"🚫 Intervención {intervention_id} denegada"
        return f"❌ No se encontró intervención {intervention_id}"
    
    async def process_input(self, user_input: str) -> Optional[str]:
        """Procesa input del usuario"""
        user_input = user_input.strip()
        
        if not user_input:
            return None
        
        self.command_history.append(user_input)
        self.history_index = len(self.command_history)
        
        if user_input.startswith("/"):
            return await self.handle_command(user_input)
        
        return user_input
    
    async def run(self):
        """Ejecuta el loop principal del chat"""
        self.running = True
        self.print_banner()
        
        self.add_message(
            MessageRole.SYSTEM,
            "Chat iniciado. Escribe /help para ver comandos disponibles."
        )
        
        while self.running:
            try:
                user_input = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: input("\n👤 Tú: ")
                )
                
                result = await self.process_input(user_input)
                
                if result is None:
                    continue
                
                if result.startswith("👋"):
                    print(f"\n{result}")
                    break
                
                if user_input.startswith("/"):
                    if result:
                        print(f"\n{result}")
                    continue
                
                self.add_message(MessageRole.USER, user_input)
                
                print("\n🤖 Agente está pensando...")
                
                response = await self.agent.run(result)
                
                if response:
                    self.add_message(MessageRole.ASSISTANT, response)
                    self.print_message(Message(
                        MessageRole.ASSISTANT, 
                        response
                    ))
                
                if self.hitl_handler and self.hitl_handler.hitl.has_pending():
                    print("\n⚠️  Hay intervenciones pendientes. Usa /pending para verlas.")
            
            except EOFError:
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")
        
        print("\n👋 Chat finalizado.")


class InteractiveAgent:
    """
    Agente interactivo que combina:
    - BrowserAgent (navegación)
    - HumanInTheLoop (intervención humana)
    - ChatInterface (interfaz de chat)
    """
    
    def __init__(self, browser_agent, hitl_handler=None):
        self.browser_agent = browser_agent
        self.hitl_handler = hitl_handler
    
    async def run_with_intervention(self, task: str) -> str:
        """
        Ejecuta una tarea verificando intervenciones humanas.
        """
        self.browser_agent.add_intervention_check(self._check_intervention)
        
        result = await self.browser_agent.run(task)
        
        return result
    
    async def _check_intervention(self, page):
        """Callback para verificar intervenciones"""
        if self.hitl_handler:
            intervention = await self.hitl_handler.hitl.check_for_intervention(page)
            if intervention:
                response = await self.hitl_handler.handle_intervention(intervention)
                return response
        return None
    
    async def run_chat(self):
        """Ejecuta la interfaz de chat"""
        chat = ChatInterface(self.browser_agent, self.hitl_handler)
        await chat.run()
