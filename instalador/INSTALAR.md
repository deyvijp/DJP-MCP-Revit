# Pascore · instalación

## Instalar

1. Cierra Revit.
2. Descomprime el `.zip` de Pascore y ejecuta en PowerShell, dentro de esa
   carpeta (no hacen falta permisos de administrador):

   ```powershell
   powershell -ExecutionPolicy Bypass -File instalar.ps1
   ```

   Detecta Revit 2024, 2025 y 2026 y deja todo listo:
   - el complemento, el agente, el motor, el conocimiento y los métodos del
     estudio en `%APPDATA%\Autodesk\Revit\Addins\<año>`;
   - pyRevit con las dos extensiones que dejan al asistente leer y modificar el
     modelo, y sus rutas encendidas;
   - Python y las librerías del motor (láminas, PDF, Excel);
   - Codex (ChatGPT), Claude Code y Git para Windows, que Claude Code necesita.

   Lo que falte lo instala con winget. Con `-SinDescargas` solo comprueba y avisa.
3. Abre Revit y un proyecto. La primera vez Revit pregunta si carga el
   complemento: responde **Cargar siempre**. La pestaña **Pascore** solo se ve
   con un proyecto abierto.
4. Pestaña Pascore › **Chat** y escribe **iniciar sesión con ChatGPT** o
   **usar Claude**. Se abre el navegador y entras con tu cuenta. Puedes cambiar
   de asistente cuando quieras («usar ChatGPT», «usar Claude») y la
   conversación sigue.

## Modo entrenador (equipo de Pascore)

Pascore aprende de las correcciones de los arquitectos:

- Cuando el asistente se equivoque, corrígelo en el mismo chat: di qué está mal
  y cómo lo hace el estudio («la cota va a la cara del muro, no al eje»). Una
  corrección por mensaje es lo que mejor se aprovecha.
- Cada semana, o cuando lo pidan, escribe **exportar historial**. Deja un `.zip`
  en `Documentos\Pascore\historial` con las conversaciones y el registro de uso,
  nunca claves ni configuración. Envíaselo al equipo de desarrollo.
- Nada entra solo: cada corrección se revisa contra el reglamento antes de
  pasar al conocimiento o a una regla del motor.

## Qué necesita el asistente

| Requisito | Para qué | Si falta |
|---|---|---|
| Revit 2024, 2025 o 2026 | la pestaña, las cotas y el panel | no hay nada que instalar |
| Python 3.11+ para Windows | arrancar el agente y el motor fuera de Revit | el chat dice que el agente no está disponible |
| pyRevit con sus rutas y las dos extensiones | que el asistente lea y modifique el modelo | conversa y usa el conocimiento, pero no ve el modelo |
| Codex o Claude Code con sesión iniciada | usar tu suscripción de ChatGPT o de Claude | `/instalar codex` o `/instalar claude` en el chat |
| Git para Windows | Claude Code ejecuta sus órdenes con Git Bash | Claude no puede trabajar; ChatGPT sí |
| Memoria libre | unos 0,4 GB por conversación abierta (como mucho tres, más una de reserva) | el equipo va lento; cerrar programas pesados |

## Pestaña Pascore (lo principal)

| Panel | Botón | Qué hace |
|---|---|---|
| Cotas y medidas | Acotar (planta, huecos, paños, general) | Cadenas de cotas apoyadas en las caras reales de los muros |
| Cotas y medidas | Medir | Longitudes, áreas y volúmenes de lo seleccionado, sin tocar el modelo |
| Cotas y medidas | Limpiar | Quita las cotas «Pascore» de la vista |
| Vistas | 3D Habitación | Vista 3D de la habitación seleccionada: caja de sección ajustada, Realista, detalle Alto, sombras |
| Asistente | Chat | El panel de conversación |
| Asistente | Configurar | Proveedor, modelo y rapidez |

Lo que el asistente hace por el chat sigue las reglas del estudio: plantas en Línea oculta sobre fondo blanco, tablas con las columnas a medida del texto, puertas que abren hacia dentro y no barren muebles, y toda vista exportada se revisa en la imagen antes de darla por buena.

## En el chat

Escrito tal cual:

| Frase | Qué hace |
|---|---|
| iniciar sesión (con ChatGPT / con Google) | entras con tu suscripción, aquí mismo |
| usar ChatGPT · usar Claude · usar Gemini | cambias de asistente y la conversación sigue |
| cambiar de cuenta | cierra la actual y abre el inicio con otra |
| ¿con qué cuenta estoy? | quién está conectado |
| cerrar sesión | sales de tu cuenta en este equipo |
| exportar historial | guarda tus conversaciones en un .zip para enviarlo a Pascore |

Órdenes: `/login [claude|codex|google]`, `/proveedor`, `/instalar claude|codex|google`,
`/estado`, `/pais [do]`, `/cancelar`, `/logout`, `/ayuda`.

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

Pascore › **Configurar**: proveedor (ChatGPT o Claude con tu suscripción,
cuenta Pascore, clave propia, Gemini o DeepSeek, o modelo local con Ollama),
modelo y **rapidez**:

- **Rápido**: consultas sencillas.
- **Equilibrado**: lo recomendado para trabajar.
- **Profundo**: presupuestos, juegos de planos y revisiones a fondo.

## Dónde queda cada cosa

| Qué | Dónde |
|---|---|
| Complemento, agente, motor, conocimiento y métodos del estudio | `%APPDATA%\Autodesk\Revit\Addins\<año>` |
| Carpeta de trabajo del asistente (métodos adaptados a este equipo) | `%APPDATA%\Pascore\trabajo` |
| Extensiones de pyRevit | `%APPDATA%\pyRevit\Extensions` (el ini anterior queda en `pyRevit_config.ini.pascore-bak`) |
| Configuración del modelo | `%APPDATA%\Pascore\config.json` (la clave de API va cifrada con tu cuenta de Windows) |
| Clave local panel ↔ agente | `%APPDATA%\Pascore\token.txt` (solo tu usuario puede leerla) |
| Conversación del panel | `%APPDATA%\Pascore\conversacion-<año>.json` (últimos 80 mensajes) |
| Historial exportado | `Documentos\Pascore\historial` |
| Registro del agente | `%APPDATA%\Pascore\agente.log` (rutas y tiempos, nunca mensajes) |
| Registro del complemento | `%LOCALAPPDATA%\DJPMCP\plugin.log` |

## Desinstalar

```powershell
powershell -ExecutionPolicy Bypass -File desinstalar.ps1        # quita Pascore
powershell -ExecutionPolicy Bypass -File desinstalar.ps1 -Todo  # y también su configuración
```

Python, pyRevit, Codex, Claude Code y Git se quedan: se desinstalan desde
Configuración de Windows › Aplicaciones.

## Límites conocidos

- **El complemento no está firmado.** Revit pregunta al cargarlo y vuelve a
  preguntar tras cada actualización: responde **Cargar siempre**.
- Revit tiene que cerrarse y abrirse después de instalar para que pyRevit
  cargue las extensiones y encienda las rutas.
- Si una instalación antigua quedó en `C:\ProgramData\Autodesk\Revit\Addins`,
  el instalador avisa; borrarla requiere permisos de administrador.
