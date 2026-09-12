# Pascore · instalación

## Instalar

1. Cierra Revit.
2. Ejecuta en PowerShell (no hacen falta permisos de administrador):

   ```powershell
   powershell -ExecutionPolicy Bypass -File instalar.ps1
   ```

   Detecta Revit 2024, 2025 y 2026, copia el complemento, el agente y el
   conocimiento del estudio a `%APPDATA%\Autodesk\Revit\Addins\<año>`, y
   comprueba los requisitos del asistente.
3. Abre Revit y un proyecto. La primera vez Revit pregunta si carga el
   complemento: responde **Cargar siempre**. La pestaña **Pascore** solo se ve
   con un proyecto abierto.
4. Pestaña Pascore › **Chat**. Si no hay sesión de Claude, escribe `/login` en
   el propio chat: se abre el navegador, autorizas y pegas en el chat el código
   que te muestre claude.ai.

## Qué necesita el asistente

| Requisito | Para qué | Si falta |
|---|---|---|
| Revit 2024, 2025 o 2026 | la pestaña, las cotas y el panel | no hay nada que instalar |
| Python 3.11+ para Windows | arrancar el agente del chat | el chat dice que el agente no está disponible |
| Claude Code con sesión iniciada | usar tu suscripción de Claude | elige otro proveedor en Pascore › Configurar |
| pyRevit | que el asistente lea y modifique el modelo | conversa y usa el conocimiento, pero no ve el modelo |
| Memoria libre | unos 0,4 GB por conversación abierta (como mucho tres, más una de reserva) | el equipo va lento; cerrar programas pesados |

## Pestaña Pascore

| Panel | Botón | Qué hace |
|---|---|---|
| Cotas y medidas | Acotar (planta, huecos, paños, general) | Cadenas de cotas apoyadas en las caras reales de los muros |
| Cotas y medidas | Medir | Longitudes, áreas y volúmenes de lo seleccionado, sin tocar el modelo |
| Cotas y medidas | Limpiar | Quita las cotas «Pascore» de la vista |
| Vistas | 3D Habitación | Vista 3D de la habitación seleccionada: caja de sección ajustada, Realista, detalle Alto, sombras |
| Asistente | Chat | El panel de conversación |
| Asistente | Configurar | Proveedor, modelo y rapidez |

Lo que el asistente hace por el chat sigue las reglas del estudio: plantas en Línea oculta sobre fondo blanco, tablas con las columnas a medida del texto, puertas que abren hacia dentro y no barren muebles, y toda vista exportada se revisa en la imagen antes de darla por buena.

## Órdenes del chat

| Orden | Qué hace |
|---|---|
| `/login` | inicia sesión con tu cuenta de Claude, dentro del chat |
| `/logout` | cierra la sesión de Claude |
| `/estado` | con qué cuenta y qué modelo trabaja |
| `/cancelar` | deja a medias un inicio de sesión |
| `/ayuda` | la lista de órdenes |

Botones del panel: **Nueva** empieza una conversación desde cero; mientras el
asistente trabaja, **Enviar** se convierte en **Detener** (o pulsa **Esc**), que
corta la tarea en seco (lo ya cambiado en el modelo se deshace con Ctrl+Z).
**Clic derecho › Copiar** sobre cualquier mensaje lo copia al portapapeles.

Mientras trabaja, el panel enseña el paso en curso («Consultando el modelo»,
«Generando el presupuesto en PDF y Excel»…) y la respuesta a medida que se
escribe. La conversación sigue ahí al cerrar y volver a abrir Revit (una por
versión de Revit); las que llevan más de 14 días sin usarse se olvidan. Las
órdenes como `/login` y el código de acceso no se guardan.

## Configurar

Pascore › **Configurar**: proveedor (Claude Code con tu suscripción, cuenta
Pascore, clave propia de Claude, ChatGPT, Gemini o DeepSeek, o modelo local con
Ollama), modelo y **rapidez**:

- **Rápido**: consultas sencillas.
- **Equilibrado**: lo recomendado para trabajar.
- **Profundo**: presupuestos, juegos de planos y revisiones a fondo.

## Dónde queda cada cosa

| Qué | Dónde |
|---|---|
| Complemento, agente y conocimiento | `%APPDATA%\Autodesk\Revit\Addins\<año>` |
| Configuración del modelo | `%APPDATA%\Pascore\config.json` (la clave de API va cifrada con tu cuenta de Windows) |
| Clave local panel ↔ agente | `%APPDATA%\Pascore\token.txt` (solo tu usuario puede leerla) |
| Conversación del panel | `%APPDATA%\Pascore\conversacion-<año>.json` (últimos 80 mensajes) |
| Registro del agente | `%APPDATA%\Pascore\agente.log` (rutas y tiempos, nunca mensajes) |
| Registro del complemento | `%LOCALAPPDATA%\DJPMCP\plugin.log` |

## Desinstalar

```powershell
powershell -ExecutionPolicy Bypass -File desinstalar.ps1        # quita Pascore
powershell -ExecutionPolicy Bypass -File desinstalar.ps1 -Todo  # y también su configuración
```

## Límites conocidos

- **El complemento no está firmado.** Revit pregunta al cargarlo y vuelve a
  preguntar tras cada actualización. Para distribuirlo hace falta firmarlo con
  un certificado de firma de código.
- **El asistente completo depende de este equipo de desarrollo**: los métodos
  del estudio (skills), el motor y los servidores de Revit viven en WSL. En otro
  equipo el chat conversa y usa el conocimiento del estudio, pero para que
  trabaje sobre el modelo hay que instalar también esa parte, que todavía no
  está empaquetada.
- Si una instalación antigua quedó en `C:\ProgramData\Autodesk\Revit\Addins`,
  el instalador avisa; borrarla requiere permisos de administrador.
