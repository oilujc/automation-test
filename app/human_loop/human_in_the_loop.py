"""
Sistema de Human-in-the-Loop para Kyo Automation
Permite intervención humana cuando el agente necesita confirmación o datos
"""

import asyncio
from enum import Enum
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
import re


class InterventionType(Enum):
    """Tipos de intervención humana"""

    CAPTCHA = "captcha"
    LOGIN_REQUIRED = "login_required"
    FORM_FILL = "form_fill"
    CONFIRMATION = "confirmation"
    VERIFICATION = "verification"
    ERROR_RECOVERY = "error_recovery"
    DATA_NEEDED = "data_needed"
    APPROVAL = "approval"


class ActionType(Enum):
    """Tipos de acciones que requieren aprobación"""

    SUBMIT_FORM = "submit_form"
    CLICK_BUTTON = "click_button"
    NAVIGATE = "navigate"
    EXTRACT_DATA = "extract_data"
    DOWNLOAD = "download"
    UPLOAD = "upload"
    DELETE = "delete"
    SCREENSHOT = "screenshot"


@dataclass
class Intervention:
    """Representa una intervención requerida"""

    id: str
    type: InterventionType
    title: str
    description: str
    context: Dict[str, Any] = field(default_factory=dict)
    page_snapshot: Optional[str] = None
    screenshot_path: Optional[str] = None
    suggested_actions: list = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    resolved: bool = False
    response: Optional[Any] = None
    user_notes: Optional[str] = None


@dataclass
class ActionApproval:
    """Solicitud de aprobación de acción"""

    action: ActionType
    description: str
    selector: Optional[str] = None
    url: Optional[str] = None
    consequences: str = ""
    risk_level: str = "low"
    requires_confirmation: bool = True


class HumanInTheLoop:
    """
    Sistema de intervención humana.
    Detecta situaciones que requieren input del usuario y pausa la ejecución.
    """

    def __init__(self, auto_approve_low_risk: bool = False):
        self.auto_approve_low_risk = auto_approve_low_risk
        self.pending_interventions: Dict[str, Intervention] = {}
        self.approval_callback: Optional[Callable] = None
        self.intervention_counter = 0

        self.captcha_patterns = [
            r"captcha",
            r"recaptcha",
            r"hcaptcha",
            r"are you a robot",
            r"verify you are human",
            r"prove you are human",
            r"/challenge",
        ]

        self.login_patterns = [
            r"login",
            r"sign in",
            r"signin",
            r"auth",
            r"password",
            r"username",
        ]

        self.sensitive_actions = ["submit", "delete", "remove", "cancel", "unsubscribe"]

    def set_approval_callback(self, callback: Callable):
        """Configura callback para solicitar aprobación"""
        self.approval_callback = callback

    async def check_for_intervention(
        self,
        page,
        action: Optional[ActionType] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> Optional[Intervention]:
        """
        Verifica si la situación actual requiere intervención humana.
        Retorna Intervention si se necesita, None si se puede continuar.
        """
        context = context or {}

        if intervention := self._detect_captcha(page):
            return intervention

        if intervention := self._detect_login_required(page):
            return intervention

        if intervention := self._detect_form_needing_human_data(page):
            return intervention

        if action and self._requires_approval(action, context):
            return await self._request_approval(action, context)

        return None

    def _detect_captcha(self, page) -> Optional[Intervention]:
        """Detecta presencia de CAPTCHA"""
        page_content = ""
        try:
            page_content = page.content().lower()
        except:
            pass

        for pattern in self.captcha_patterns:
            if re.search(pattern, page_content, re.IGNORECASE):
                return self._create_intervention(
                    InterventionType.CAPTCHA,
                    "CAPTCHA Detectado",
                    "Se detectó un CAPTCHA que requiere resolución manual",
                    {"pattern_matched": pattern, "page_url": page.url},
                )

        return None

    def _detect_login_required(self, page) -> Optional[Intervention]:
        """Detecta que se requiere login"""
        try:
            url = page.url.lower()
            page_content = page.content().lower()

            for pattern in self.login_patterns:
                if re.search(pattern, url, re.IGNORECASE):
                    return self._create_intervention(
                        InterventionType.LOGIN_REQUIRED,
                        "Login Requerido",
                        "La página requiere autenticación",
                        {"url": page.url, "login_pattern": pattern},
                    )

            login_indicators = ["email", "password", "ingresar", "entrar"]
            matches = [ind for ind in login_indicators if ind in page_content]
            if len(matches) >= 2:
                return self._create_intervention(
                    InterventionType.LOGIN_REQUIRED,
                    "Posible Formulario de Login",
                    "Se detectó un formulario de autenticación",
                    {"indicators": matches},
                )
        except:
            pass

        return None

    def _detect_form_needing_human_data(self, page) -> Optional[Intervention]:
        """Detecta formularios que requieren datos humanos sensibles"""
        sensitive_fields = [
            "phone",
            "telefono",
            "dni",
            "cpf",
            "ssn",
            "credit",
            "card",
            "tarjeta",
            "cvv",
        ]

        try:
            page_content = page.content().lower()

            for field in sensitive_fields:
                if field in page_content:
                    return self._create_intervention(
                        InterventionType.FORM_FILL,
                        "Formulario con Datos Sensibles",
                        f"Se detectó un campo que puede contener datos sensibles: {field}",
                        {"sensitive_field": field},
                    )
        except:
            pass

        return None

    def _requires_approval(self, action: ActionType, context: Dict) -> bool:
        """Determina si una acción requiere aprobación"""
        action_str = action.value.lower()

        if any(word in action_str for word in self.sensitive_actions):
            return True

        if context.get("risk_level") in ["medium", "high"]:
            return True

        return False

    async def _request_approval(
        self, action: ActionType, context: Dict
    ) -> Optional[Intervention]:
        """Solicita aprobación para una acción"""
        risk_level = context.get("risk_level", "low")

        if self.auto_approve_low_risk and risk_level == "low":
            return None

        return self._create_intervention(
            InterventionType.APPROVAL,
            f"Aprobación Requerida: {action.value}",
            f"Se necesita confirmar la acción: {action.value}",
            {
                "action": action.value,
                "risk_level": risk_level,
                "consequences": context.get("consequences", ""),
                "selector": context.get("selector"),
                "url": context.get("url"),
            },
        )

    def _create_intervention(
        self, itype: InterventionType, title: str, description: str, context: Dict
    ) -> Intervention:
        """Crea una nueva intervención"""
        self.intervention_counter += 1
        intervention_id = f"INT-{self.intervention_counter:04d}"

        intervention = Intervention(
            id=intervention_id,
            type=itype,
            title=title,
            description=description,
            context=context,
        )

        self.pending_interventions[intervention_id] = intervention
        return intervention

    async def resolve_intervention(
        self,
        intervention_id: str,
        response: Any,
        approved: bool = True,
        notes: Optional[str] = None,
    ) -> bool:
        """
        Resuelve una intervención.

        Args:
            intervention_id: ID de la intervención
            response: Respuesta/data del usuario
            approved: Si la acción fue aprobada
            notes: Notas opcionales del usuario

        Returns:
            True si se resolvió correctamente
        """
        if intervention_id not in self.pending_interventions:
            return False

        intervention = self.pending_interventions[intervention_id]
        intervention.resolved = True
        intervention.approved = approved
        intervention.response = response
        intervention.user_notes = notes

        del self.pending_interventions[intervention_id]
        return True

    def get_pending_interventions(self) -> list:
        """Retorna lista de intervenciones pendientes"""
        return list(self.pending_interventions.values())

    def has_pending(self) -> bool:
        """Verifica si hay intervenciones pendientes"""
        return len(self.pending_interventions) > 0

    async def wait_for_resolution(
        self, intervention_id: str, timeout: Optional[float] = None
    ) -> Optional[Intervention]:
        """
        Espera hasta que una intervención sea resuelta.
        Compatible con callbacks asíncronos.
        """
        start = asyncio.get_event_loop().time()
        timeout = timeout or 300

        while intervention_id in self.pending_interventions:
            if asyncio.get_event_loop().time() - start > timeout:
                return None
            await asyncio.sleep(0.5)

        intervention = Intervention(
            id=intervention_id,
            type=InterventionType.VERIFICATION,
            title="Resuelto",
            description="Intervención resuelta",
        )
        intervention.resolved = True
        return intervention


class InterventionHandler:
    """
    Manejador de intervenciones con el usuario.
    Conecta el sistema de intervención con la interfaz de chat.
    """

    def __init__(self, hitl: HumanInTheLoop):
        self.hitl = hitl
        self._resolution_queue: asyncio.Queue = asyncio.Queue()

    async def handle_intervention(self, intervention: Intervention) -> Dict[str, Any]:
        """
        Maneja una intervención mostrándola al usuario
        y esperando su respuesta.
        """
        print("\n" + "=" * 60)
        print(f"⚠️  INTERVENCIÓN REQUERIDA [{intervention.id}]")
        print("=" * 60)
        print(f"Tipo: {intervention.type.value}")
        print(f"Título: {intervention.title}")
        print(f"Descripción: {intervention.description}")

        if intervention.context:
            print("\nContexto adicional:")
            for key, value in intervention.context.items():
                print(f"  - {key}: {value}")

        print("=" * 60)

        response = await self._get_user_response(intervention)
        return response

    async def _get_user_response(self, intervention: Intervention) -> Dict[str, Any]:
        """Obtiene la respuesta del usuario según el tipo de intervención"""

        if intervention.type == InterventionType.CAPTCHA:
            return await self._handle_captcha(intervention)

        elif intervention.type == InterventionType.LOGIN_REQUIRED:
            return await self._handle_login(intervention)

        elif intervention.type == InterventionType.FORM_FILL:
            return await self._handle_form(intervention)

        elif intervention.type == InterventionType.APPROVAL:
            return await self._handle_approval(intervention)

        else:
            return await self._handle_generic(intervention)

    async def _handle_captcha(self, intervention: Intervention) -> Dict[str, Any]:
        """Maneja resolución de CAPTCHA"""
        print("\n🤖 Opciones:")
        print("  1. Resolver manualmente en el navegador")
        print("  2. Esperar y continuar (si ya se resolvió)")
        print("  3. Saltar esta página")
        print("  4. Abortar tarea")

        choice = input("\nSelecciona opción (1-4): ").strip()

        if choice == "1":
            input("\n⏳ Presiona ENTER cuando hayas completado el CAPTCHA...")
            return {"action": "continue", "approved": True}
        elif choice == "2":
            return {"action": "continue", "approved": True}
        elif choice == "3":
            return {"action": "skip", "approved": False}
        else:
            return {"action": "abort", "approved": False}

    async def _handle_login(self, intervention: Intervention) -> Dict[str, Any]:
        """Maneja requerimiento de login"""
        print("\n🔐 Opciones de Login:")
        print("  1. Proporcionar credenciales")
        print("  2. Continuar sin login (si es posible)")
        print("  3. Saltar esta página")
        print("  4. Abortar tarea")

        choice = input("\nSelecciona opción (1-4): ").strip()

        if choice == "1":
            username = input("Usuario/Email: ").strip()
            password = input("Contraseña: ").strip()
            return {
                "action": "login",
                "approved": True,
                "credentials": {"username": username, "password": password},
            }
        elif choice == "2":
            return {"action": "continue", "approved": True}
        elif choice == "3":
            return {"action": "skip", "approved": False}
        else:
            return {"action": "abort", "approved": False}

    async def _handle_form(self, intervention: Intervention) -> Dict[str, Any]:
        """Maneja formularios con datos sensibles"""
        print("\n📝 Formulario detectado con datos sensibles.")
        print("  1. Proporcionar datos manualmente")
        print("  2. El agente intenta completar automáticamente")
        print("  3. Saltar este formulario")
        print("  4. Abortar tarea")

        choice = input("\nSelecciona opción (1-4): ").strip()

        if choice == "1":
            data = {}
            while True:
                field = input("Campo (o 'fin' para terminar): ").strip()
                if field.lower() == "fin":
                    break
                value = input(f"Valor para '{field}': ").strip()
                data[field] = value
            return {"action": "fill", "approved": True, "data": data}
        elif choice == "2":
            return {"action": "auto", "approved": True}
        elif choice == "3":
            return {"action": "skip", "approved": False}
        else:
            return {"action": "abort", "approved": False}

    async def _handle_approval(self, intervention: Intervention) -> Dict[str, Any]:
        """Maneja solicitud de aprobación"""
        print("\n⚡ Solicitud de Acción:")
        print(f"  Consecuencias: {intervention.context.get('consequences', 'Ninguna')}")
        print(f"  Nivel de riesgo: {intervention.context.get('risk_level', 'unknown')}")

        choice = input("\n¿Aprobar acción? (s/n): ").strip().lower()

        if choice in ["s", "si", "y", "yes"]:
            notes = input("Notas adicionales (opcional): ").strip()
            return {"action": "approve", "approved": True, "notes": notes}
        else:
            return {"action": "deny", "approved": False}

    async def _handle_generic(self, intervention: Intervention) -> Dict[str, Any]:
        """Manejo genérico para otros tipos de intervención"""
        print("\n❓ ¿Cómo deseas proceder?")
        print("  1. Continuar")
        print("  2. Proporcionar información")
        print("  3. Saltar")
        print("  4. Abortar")

        choice = input("\nSelecciona opción (1-4): ").strip()

        options = {
            "1": ("continue", True, None),
            "2": ("input", True, input("Información: ").strip()),
            "3": ("skip", False, None),
            "4": ("abort", False, None),
        }

        action, approved, data = options.get(choice, ("abort", False, None))
        return {"action": action, "approved": approved, "data": data}

    async def capture_state(self, page, title: str = "") -> Dict[str, Any]:
        """Captura el estado actual de la página para mostrar al usuario"""
        state = {
            "url": page.url,
            "title": title or await page.title(),
            "timestamp": datetime.now().isoformat(),
        }

        try:
            await page.screenshot(
                path=f"intervention_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            )
            state["screenshot"] = (
                f"intervention_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            )
        except:
            pass

        return state
