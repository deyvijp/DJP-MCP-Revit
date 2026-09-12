using System;
using System.Reflection;
using Autodesk.Revit.UI;
using DJPMCP.Plugin.Addin.Chat;
using DJPMCP.Plugin.Addin.Cotas;
using DJPMCP.Plugin.Addin.Modelo3D;
using DJPMCP.Plugin.Addin.Vistas;

namespace DJPMCP.Plugin.Addin.Ribbon;

/// <summary>
///   Construye la pestaña Pascore en la cinta de Revit.
///
///   Revit compone la cinta una sola vez, durante <c>OnStartup</c>: no hay API
///   para añadir una pestaña o un botón a una sesión ya arrancada. Lo que deba
///   aparecer sin reiniciar Revit tiene que vivir *dentro* de un panel acoplable
///   cuyo contenido se refresque en caliente, no como un botón nuevo de la cinta.
///
///   Por eso la pestaña se mantiene corta a propósito: unos pocos puntos de
///   entrada estables aquí, y el catálogo de herramientas servido desde el
///   orquestador dentro del panel de chat.
/// </summary>
internal static class PascoreRibbon
{
    private const string Pestana = "Pascore";

    public static void Build(UIControlledApplication application)
    {
        try
        {
            application.CreateRibbonTab(Pestana);
        }
        catch (Autodesk.Revit.Exceptions.ArgumentException)
        {
            // La pestaña ya existe (otra instancia del addin, o una recarga). Bien así.
        }

        var ensamblado = Assembly.GetExecutingAssembly().Location;
        var panel = application.CreateRibbonPanel(Pestana, "Cotas y medidas");

        // Botón dividido: la mitad grande hace lo más frecuente —las tres cadenas—
        // y la flecha ofrece cada cadena por separado para los casos sueltos.
        var acotar = panel.AddItem(new SplitButtonData("PascoreAcotar", "Acotar")) as SplitButton;
        if (acotar is not null)
        {
            acotar.AddPushButton(new PushButtonData(
                "PascoreAcotarPlanta", "Acotar\nplanta", ensamblado, typeof(AcotarPlantaCommand).FullName)
            {
                LargeImage = Iconos.Grande("acotar_planta"),
                Image = Iconos.Pequeno("acotar_planta"),
                ToolTip = "Las tres cadenas: huecos, paños y general",
                LongDescription =
                    "Dibuja el acotado completo de la planta: la cadena de huecos pegada al dibujo, " +
                    "la de paños encima y la medida general por fuera, en el eje horizontal y en el vertical.\n\n" +
                    "Sin nada seleccionado acota la planta entera; con muros seleccionados, solo esos.\n\n" +
                    "Las cotas se apoyan en las caras reales de los muros, así que se actualizan solas si " +
                    "mueves un muro. Volver a pulsar sustituye las cadenas anteriores en vez de duplicarlas, " +
                    "y un solo Ctrl+Z lo deshace todo.",
            });

            acotar.AddPushButton(new PushButtonData(
                "PascoreAcotarHuecos", "Solo\nhuecos", ensamblado, typeof(AcotarHuecosCommand).FullName)
            {
                LargeImage = Iconos.Grande("acotar_huecos"),
                Image = Iconos.Pequeno("acotar_huecos"),
                ToolTip = "Una sola cadena con paños, testas y mochetas de los huecos",
                LongDescription =
                    "La cadena más pegada al dibujo: incluye las mochetas de puertas y ventanas, " +
                    "que es lo que necesita el albañil para replantear los huecos.",
            });

            acotar.AddPushButton(new PushButtonData(
                "PascoreAcotarPanos", "Solo\npaños", ensamblado, typeof(AcotarPanosCommand).FullName)
            {
                LargeImage = Iconos.Grande("acotar_panos"),
                Image = Iconos.Pequeno("acotar_panos"),
                ToolTip = "Una sola cadena con los cuerpos de muro, sin huecos",
                LongDescription =
                    "Mide de paño a paño ignorando puertas y ventanas. Es la cadena que se lee " +
                    "para comprobar las luces de las estancias.",
            });

            acotar.AddPushButton(new PushButtonData(
                "PascoreAcotarGeneral", "Solo\ngeneral", ensamblado, typeof(AcotarGeneralCommand).FullName)
            {
                LargeImage = Iconos.Grande("acotar_general"),
                Image = Iconos.Pequeno("acotar_general"),
                ToolTip = "Una única medida de extremo a extremo en cada eje",
                LongDescription = "La medida exterior total del conjunto, sin cadenas intermedias.",
            });
        }

        panel.AddSeparator();

        panel.AddStackedItems(
            new PushButtonData("PascoreMedir", "Medir", ensamblado, typeof(MedirCommand).FullName)
            {
                Image = Iconos.Pequeno("medir"),
                LargeImage = Iconos.Grande("medir"),
                ToolTip = "Mide la selección sin crear nada",
                LongDescription =
                    "Resume lo que tengas seleccionado: metros de muro, área y perímetro de habitaciones, " +
                    "recuento de puertas y ventanas, y la distancia entre dos elementos.\n\n" +
                    "No modifica el modelo.",
            },
            new PushButtonData("PascoreLimpiarCotas", "Limpiar", ensamblado, typeof(LimpiarCotasCommand).FullName)
            {
                Image = Iconos.Pequeno("limpiar"),
                LargeImage = Iconos.Grande("limpiar"),
                ToolTip = "Borra de esta vista las cotas creadas por Pascore",
                LongDescription =
                    "Retira las cotas del tipo «Pascore» de la vista activa. " +
                    "Las cotas que hayas puesto a mano no se tocan.",
            });

        // Vistas: lo que Revit hace en diez pasos, en un clic.
        var vistas = application.CreateRibbonPanel(Pestana, "Vistas");
        vistas.AddItem(new PushButtonData(
            "PascoreHabitacion3D", "3D\nHabitación", ensamblado, typeof(Habitacion3DCommand).FullName)
        {
            LargeImage = Iconos.Grande("habitacion_3d"),
            Image = Iconos.Pequeno("habitacion_3d"),
            ToolTip = "Vista 3D recortada de la habitación seleccionada",
            LongDescription =
                "Selecciona una o varias habitaciones (o toca una al pulsar) y crea para cada una su " +
                "vista 3D: caja de sección ajustada a la habitación con sus muros, estilo Realista, " +
                "nivel de detalle Alto, sombras y vista desde arriba en isométrica.\n\n" +
                "La vista queda en el proyecto con el nombre de la habitación, lista para exportar " +
                "o para pasarla a un modelo de imagen.",
        });

        // Modelos 3D: piezas que no están en ninguna biblioteca, desde una foto o un archivo.
        var modelos = application.CreateRibbonPanel(Pestana, "Modelos 3D");
        modelos.AddItem(new PushButtonData(
            "PascoreFoto3D", "3D desde\nfoto", ensamblado, typeof(Foto3DCommand).FullName)
        {
            LargeImage = Iconos.Grande("foto_3d"),
            Image = Iconos.Pequeno("foto_3d"),
            ToolTip = "Convierte la foto de un mueble en una pieza 3D de Revit",
            LongDescription =
                "Abre, pega o arrastra una foto (de Pinterest, de un catálogo o del móvil), recorta la pieza " +
                "e indica su altura real. La IA la modela en uno o dos minutos mientras sigues trabajando, y " +
                "Revit te pide dónde colocarla: con sus colores, a su tamaño y como mobiliario.\n\n" +
                "Usa el servicio Meshy con tu clave (MESHY_API_KEY).",
        });
        modelos.AddItem(new PushButtonData(
            "PascoreImportar3D", "Importar\n3D", ensamblado, typeof(Importar3DCommand).FullName)
        {
            LargeImage = Iconos.Grande("modelo_3d"),
            Image = Iconos.Pequeno("modelo_3d"),
            ToolTip = "Coloca un modelo 3D (GLB) como pieza de Revit",
            LongDescription =
                "Lee un archivo GLB (Sketchfab, Poly Haven, un modelo de IA) y lo coloca en la planta o en una " +
                "vista 3D, con un material por color y a la altura que indiques. La malla se simplifica " +
                "para que Revit la mueva con soltura.",
        });

        // El asistente va en su propio panel: no es una herramienta de cotas,
        // es la puerta a todo lo demás.
        var asistente = application.CreateRibbonPanel(Pestana, "Asistente");
        asistente.AddItem(new PushButtonData(
            "PascoreChat", "Chat", ensamblado, typeof(AbrirChatCommand).FullName)
        {
            LargeImage = Iconos.Grande("chat"),
            Image = Iconos.Pequeno("chat"),
            ToolTip = "Abre el asistente de Pascore",
            LongDescription =
                "Un panel acoplado a Revit donde pedir en tus palabras lo que necesites del " +
                "modelo: acotar, sacar cantidades, montar el juego de planos o preparar un " +
                "presupuesto.\n\n" +
                "Trabaja sobre el documento abierto. El modelo de lenguaje lo elige el agente, " +
                "así que puedes usar el que prefieras sin cambiar nada en Revit.",
        });

        asistente.AddItem(new PushButtonData(
            "PascoreConfigurar", "Configurar", ensamblado, typeof(ConfigurarCommand).FullName)
        {
            LargeImage = Iconos.Grande("ajustes"),
            Image = Iconos.Pequeno("ajustes"),
            ToolTip = "Elige el modelo y la cuenta que usa el asistente",
            LongDescription =
                "Puedes iniciar sesión con tu cuenta de Pascore, poner la clave de API de tu " +
                "proveedor (Claude, ChatGPT, Gemini o DeepSeek) o usar un modelo local con Ollama.\n\n" +
                "La credencial la guarda y la cifra el agente; Revit no la escribe en ningún sitio. " +
                "Cambiar de modelo tiene efecto al momento, sin reiniciar.",
        });

        Logger.Info("Pestaña Pascore creada en la cinta.");
    }
}
