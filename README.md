# Kyo Automation

Framework de automatización web que combina **Playwright** con **Agno** para crear agentes de IA capaces de navegar e interactuar con páginas web, con **anti-detección de bots** y **human-in-the-loop** para intervención humana cuando sea necesario.

## Características

- 🤖 **Agente IA con Agno** - Razonamiento y ejecución de tareas
- 🕵️ **Anti-Detección** - 9 técnicas de stealth con playwright-stealth
- 👤 **Human-in-the-Loop** - Intervención en CAPTCHAs, logins, datos sensibles
- 💬 **Chat Interactivo** - Interfaz CLI para conversar con el agente
- 📸 **20+ Herramientas** - Navegación, clicks, formularios, screenshots

## Estructura del Proyecto

```
kyo-automation/
├── app/
│   ├── main.py                      # Punto de entrada con chat interactivo
│   ├── agents/
│   │   └── browser_agent.py         # Agente de navegador Agno + Playwright
│   ├── chat/
│   │   └── cli_chat.py              # Interfaz de chat interactivo
│   ├── config/
│   │   └── settings.py              # Configuración centralizada
│   ├── human_loop/
│   │   └── human_in_the_loop.py     # Sistema de intervención humana
│   ├── tools/
│   │   ├── playwright_tools.py       # Herramientas de navegación
│   │   └── stealth.py               # Configuración anti-detección
│   └── examples/
│       ├── interactive_chat.py       # Ejemplos de chat
│       └── stealth_examples.py       # Ejemplos de stealth
├── requirements.txt
└── README.md
```

## Instalación

```bash
pip install -r requirements.txt
playwright install chromium
```

## Variables de Entorno

```env
GOOGLE_API_KEY=tu_api_key_de_google
HEADLESS=false
STEALTH=true
```

## Uso Rápido

### Chat Interactivo (Recomendado)

```bash
python app/main.py
```

El chat permite:
- Escribir tareas en lenguaje natural
- Usar comandos como `/navigate`, `/click`, `/screenshot`
- Intervenir cuando el agente lo solicite
- Aprobar/denegar acciones sensibles

### Ejemplo Programático

```python
import asyncio
from app import BrowserAgent, BrowserAgentConfig, HumanInTheLoop, InterventionHandler

async def main():
    agent = BrowserAgent(BrowserAgentConfig(stealth=True))
    await agent.initialize()
    
    result = await agent.run("Navega a example.com y dame el título")
    print(result)
    
    await agent.close()

asyncio.run(main())
```

## Sistema Human-in-the-Loop

### Intervenciones Automáticas

El sistema detecta y pausa la ejecución para:

| Tipo | Descripción |
|------|-------------|
| `CAPTCHA` | reCAPTCHA, hCaptcha, verificación visual |
| `LOGIN_REQUIRED` | Páginas que requieren autenticación |
| `FORM_FILL` | Formularios con datos sensibles (teléfono, DNI, etc.) |
| `APPROVAL` | Acciones sensibles que requieren confirmación |
| `VERIFICATION` | Páginas de verificación |

### Manejo de Intervenciones

```python
from app import HumanInTheLoop, InterventionHandler

hitl = HumanInTheLoop(auto_approve_low_risk=False)
handler = InterventionHandler(hitl)

# Cuando el agente detecta una intervención:
intervention = await hitl.check_for_intervention(page)
if intervention:
    response = await handler.handle_intervention(intervention)
    # response = {"action": "continue", "approved": True}
```

### Comandos de Chat para Intervenciones

```
/pending           - Ver intervenciones pendientes
/approve <id>      - Aprobar intervención
/deny <id>         - Denegar intervención
```

## Comandos del Chat

| Comando | Descripción |
|---------|-------------|
| `/help` | Muestra todos los comandos |
| `/status` | Estado del navegador |
| `/screenshot [path]` | Captura de pantalla |
| `/navigate <url>` | Navegar a URL |
| `/click <selector>` | Clic en elemento CSS |
| `/fill <selector> <text>` | Rellenar campo |
| `/history` | Ver historial de chat |
| `/pending` | Intervenciones pendientes |
| `/approve <id>` | Aprobar intervención |
| `/deny <id>` | Denegar intervención |
| `/clear` | Limpiar pantalla |
| `/quit` | Salir del chat |

## Técnicas de Anti-Detección

| Técnica | Descripción |
|---------|-------------|
| `mask_webdriver` | Oculta `navigator.webdriver` |
| `mask_language` | Randomiza idiomas |
| `mask_permissions` | Simula permisos normales |
| `mask_webrtc` | Bloquea fugas de IP |
| `mask_plugins` | Simula plugins de Chrome |
| `hide_chrome_props` | Oculta propiedades de Chrome |
| `randomize_viewport` | Viewports aleatorios |
| `randomize_user_agent` | User-Agents rotativos |

## Ejemplos

Ver `app/examples/interactive_chat.py` para ejemplos completos:

```bash
python app/examples/interactive_chat.py
```

Selecciona:
1. Chat interactivo completo
2. Demo de human-in-the-loop
3. Tarea con aprobaciones manuales
