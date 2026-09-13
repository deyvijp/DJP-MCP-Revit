using System;
using System.Reflection;
using Autodesk.Revit.UI;
using DJPMCP.Plugin.Addin.Chat;
using DJPMCP.Plugin.Addin.Cotas;
using DJPMCP.Plugin.Addin.Modelo3D;
using DJPMCP.Plugin.Addin.Produccion;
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

        vistas.AddItem(new PushButtonData(
            "PascoreHabitaciones", "Habita-\nciones", ensamblado, typeof(HabitacionesCommand).FullName)
        {
            LargeImage = Iconos.Grande("habitaciones"),
            Image = Iconos.Pequeno("habitaciones"),
            ToolTip = "Crea las habitaciones de Revit en los espacios cerrados del nivel",
            LongDescription =
                "Para proyectos que llevan el nombre de cada espacio como texto suelto: crea una " +
                "habitación por cada espacio cerrado por muros y la nombra con el texto que ya tiene " +
                "el plano (SALA, COCINA…). Desde una planta, ese nivel; desde una vista 3D, todos.\n\n" +
                "Con habitaciones ya se puede usar 3D Habitación, sacar áreas y tablas y poner acabados.",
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

        // Producción: lo repetitivo del día a día del delineante, en un clic.
        var produccion = application.CreateRibbonPanel(Pestana, "Producción");
        produccion.AddStackedItems(
            new PushButtonData("PascoreAutoSuelo", "Auto suelo", ensamblado, typeof(AutoSueloCommand).FullName)
            {
                Image = Iconos.Pequeno("auto_suelo"),
                LargeImage = Iconos.Grande("auto_suelo"),
                ToolTip = "Un suelo por habitación, con el pavimento metido bajo las puertas",
                LongDescription =
                    "Crea un suelo del tipo por defecto del proyecto con el contorno de acabado de cada " +
                    "habitación seleccionada (o de las que toques al pulsar). Bajo cada puerta el suelo llega " +
                    "hasta el eje del muro, para que dos habitaciones vecinas se encuentren en el umbral.\n\n" +
                    "Si el acabado de suelo de la habitación es un número, se usa como desfase en metros.",
            },
            new PushButtonData("PascoreAutoTecho", "Auto techo", ensamblado, typeof(AutoTechoCommand).FullName)
            {
                Image = Iconos.Pequeno("auto_techo"),
                LargeImage = Iconos.Grande("auto_techo"),
                ToolTip = "Un techo por habitación a la altura que diga la habitación",
                LongDescription =
                    "Crea un techo con el contorno de acabado de cada habitación. La altura sale del acabado " +
                    "de techo si es un número, si no del desfase superior de la habitación, y si no queda a 2,70 m.",
            },
            new PushButtonData("PascoreAutoZocalo", "Auto zócalo", ensamblado, typeof(AutoZocaloCommand).FullName)
            {
                Image = Iconos.Pequeno("auto_zocalo"),
                LargeImage = Iconos.Grande("auto_zocalo"),
                ToolTip = "Rodapié por paño de muro, cortado en las puertas",
                LongDescription =
                    "Dibuja el zócalo de cada habitación como barandillas del tipo «Pascore Zócalo», un tramo " +
                    "por paño y sin pasar por las puertas. Se mide en metros lineales desde una tabla de " +
                    "barandillas y el perfil se cambia en el tipo.",
            });

        produccion.AddSeparator();

        produccion.AddStackedItems(
            new PushButtonData("PascoreRangoVista", "Rango de vista", ensamblado, typeof(RangoVistaCommand).FullName)
            {
                Image = Iconos.Pequeno("rango_vista"),
                LargeImage = Iconos.Grande("rango_vista"),
                ToolTip = "El rango de la planta en cotas absolutas, en metros",
                LongDescription =
                    "Muestra los planos superior, de corte, inferior y de profundidad de la planta activa como " +
                    "cotas reales del proyecto (nivel + desfase) y los cambia desde ahí, sin calcular desfases.",
            },
            new PushButtonData("PascoreNumerarPlanos", "Numerar planos", ensamblado, typeof(NumerarPlanosCommand).FullName)
            {
                Image = Iconos.Pequeno("numerar_planos"),
                LargeImage = Iconos.Grande("numerar_planos"),
                ToolTip = "Renumera los planos seguidos con prefijo y sufijo",
                LongDescription =
                    "Pone a los planos seleccionados (o a todos) números correlativos como A-01, A-02… en el orden " +
                    "de su número actual. Los cambios pasan por un número provisional para que no choquen entre sí.",
            },
            new PushButtonData("PascoreMostrarOcultos", "Mostrar ocultos", ensamblado, typeof(MostrarOcultosCommand).FullName)
            {
                Image = Iconos.Pequeno("mostrar_ocultos"),
                LargeImage = Iconos.Grande("mostrar_ocultos"),
                ToolTip = "Lista lo oculto en la vista activa y muestra solo lo que marques",
                LongDescription =
                    "Una ventana con los elementos ocultos por elemento en la vista, agrupados por categoría. " +
                    "Marca los que quieres recuperar y pulsa Mostrar; el resto sigue oculto.",
            });

        // Alinear anotaciones: un desplegable con las seis direcciones.
        var alinear = produccion.AddItem(new PulldownButtonData("PascoreAlinear", "Alinear")
        {
            LargeImage = Iconos.Grande("alinear"),
            Image = Iconos.Pequeno("alinear"),
            ToolTip = "Alinea etiquetas, textos y anotaciones seleccionadas",
            LongDescription =
                "Con dos o más etiquetas, textos o anotaciones genéricas seleccionadas, lleva el borde elegido " +
                "de todas a la más extrema del grupo; centrar las reparte sobre el promedio.",
        }) as PulldownButton;
        if (alinear is not null)
        {
            alinear.AddPushButton(new PushButtonData("PascoreAlinearIzquierda", "Izquierda", ensamblado, typeof(AlinearIzquierdaCommand).FullName)
            {
                Image = Iconos.Pequeno("alinear_izquierda"),
                LargeImage = Iconos.Grande("alinear_izquierda"),
                ToolTip = "Bordes izquierdos a la más a la izquierda",
            });
            alinear.AddPushButton(new PushButtonData("PascoreAlinearDerecha", "Derecha", ensamblado, typeof(AlinearDerechaCommand).FullName)
            {
                Image = Iconos.Pequeno("alinear_derecha"),
                LargeImage = Iconos.Grande("alinear_derecha"),
                ToolTip = "Bordes derechos a la más a la derecha",
            });
            alinear.AddPushButton(new PushButtonData("PascoreAlinearArriba", "Arriba", ensamblado, typeof(AlinearArribaCommand).FullName)
            {
                Image = Iconos.Pequeno("alinear_arriba"),
                LargeImage = Iconos.Grande("alinear_arriba"),
                ToolTip = "Bordes superiores a la más alta",
            });
            alinear.AddPushButton(new PushButtonData("PascoreAlinearAbajo", "Abajo", ensamblado, typeof(AlinearAbajoCommand).FullName)
            {
                Image = Iconos.Pequeno("alinear_abajo"),
                LargeImage = Iconos.Grande("alinear_abajo"),
                ToolTip = "Bordes inferiores a la más baja",
            });
            alinear.AddSeparator();
            alinear.AddPushButton(new PushButtonData("PascoreAlinearCentroH", "Centrar en horizontal", ensamblado, typeof(AlinearCentroHorizontalCommand).FullName)
            {
                Image = Iconos.Pequeno("alinear_centro_h"),
                LargeImage = Iconos.Grande("alinear_centro_h"),
                ToolTip = "Centros sobre una misma vertical",
            });
            alinear.AddPushButton(new PushButtonData("PascoreAlinearCentroV", "Centrar en vertical", ensamblado, typeof(AlinearCentroVerticalCommand).FullName)
            {
                Image = Iconos.Pequeno("alinear_centro_v"),
                LargeImage = Iconos.Grande("alinear_centro_v"),
                ToolTip = "Centros sobre una misma horizontal",
            });
        }

        produccion.AddSeparator();

        produccion.AddStackedItems(
            new PushButtonData("PascoreAcotarLineas", "Acotar líneas", ensamblado, typeof(AcotarLineasCommand).FullName)
            {
                Image = Iconos.Pequeno("acotar_lineas"),
                LargeImage = Iconos.Grande("acotar_lineas"),
                ToolTip = "Una cota por cada línea seleccionada",
                LongDescription =
                    "Acota entre los extremos de cada línea de detalle o separador de habitación seleccionado, " +
                    "40 cm a un lado. En los separadores la cota va hacia dentro de la habitación e incluye las " +
                    "jambas de los huecos que caen sobre la línea; los tramos cortos llevan el texto apartado.",
            },
            new PushButtonData("PascoreFiltro", "Filtro", ensamblado, typeof(FiltroCommand).FullName)
            {
                Image = Iconos.Pequeno("filtro"),
                LargeImage = Iconos.Grande("filtro"),
                ToolTip = "Afina la selección por categoría, tipo o valor de un parámetro",
                LongDescription =
                    "Una ventana con lo seleccionado (o con todo lo de la vista activa) en un árbol " +
                    "Categoría → Familia: Tipo → elemento con casillas, o un parámetro y un texto que debe " +
                    "aparecer en su valor. Seleccionar deja en Revit solo lo que marques.",
            },
            new PushButtonData("PascoreDuplicarEnPlano", "Duplicar en plano", ensamblado, typeof(DuplicarEnPlanoCommand).FullName)
            {
                Image = Iconos.Pequeno("duplicar_plano"),
                LargeImage = Iconos.Grande("duplicar_plano"),
                ToolTip = "Copia dentro del plano las vistas, tablas y textos seleccionados",
                LongDescription =
                    "En un plano, con ventanas de vista, tablas, textos o imágenes seleccionados, marca dos " +
                    "puntos y coloca la copia desplazada. Cada vista se duplica con detalle y recibe un número " +
                    "de detalle libre; las tablas se duplican también.",
            });

        // Favoritos: seis familias a un clic, y la ventana para definirlas.
        var favoritos = produccion.AddItem(new PulldownButtonData("PascoreFavoritos", "Favoritos")
        {
            LargeImage = Iconos.Grande("favoritos"),
            Image = Iconos.Pequeno("favoritos"),
            ToolTip = "Coloca una de tus seis familias favoritas",
            LongDescription =
                "Cada favorito es un archivo .rfa: al pulsarlo se carga si el proyecto no lo tiene, se activa " +
                "el tipo elegido y Revit te pide dónde colocarlo. Se definen en «Definir favoritos» y se " +
                "guardan por usuario, no por proyecto.",
        }) as PulldownButton;
        if (favoritos is not null)
        {
            var guardados = Favoritos.Cargar();
            var comandos = new[]
            {
                typeof(Favorito1Command), typeof(Favorito2Command), typeof(Favorito3Command),
                typeof(Favorito4Command), typeof(Favorito5Command), typeof(Favorito6Command),
            };
            for (var n = 1; n <= Favoritos.Huecos; n++)
            {
                var boton = favoritos.AddPushButton(new PushButtonData(
                    $"PascoreFavorito{n}", Favoritos.Rotulo(n, guardados[n]), ensamblado, comandos[n - 1].FullName)
                {
                    Image = Iconos.Pequeno("favorito"),
                    LargeImage = Iconos.Grande("favorito"),
                    ToolTip = $"Coloca la familia del favorito {n}",
                });
                Favoritos.RegistrarBoton(n, boton);
            }
            favoritos.AddSeparator();
            favoritos.AddPushButton(new PushButtonData(
                "PascoreDefinirFavoritos", "Definir favoritos", ensamblado, typeof(DefinirFavoritosCommand).FullName)
            {
                Image = Iconos.Pequeno("definir_favoritos"),
                LargeImage = Iconos.Grande("definir_favoritos"),
                ToolTip = "Elige el .rfa y el tipo de cada favorito",
            });
        }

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
