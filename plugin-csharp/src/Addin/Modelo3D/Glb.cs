using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>Punto o vector en coordenadas del archivo (glTF: metros, Y hacia arriba).</summary>
internal readonly struct V3
{
    public V3(double x, double y, double z)
    {
        X = x;
        Y = y;
        Z = z;
    }

    public double X { get; }
    public double Y { get; }
    public double Z { get; }
}

/// <summary>Un triángulo y el índice de su color en <see cref="ModeloGlb.Colores"/>.</summary>
internal sealed class Tri
{
    public Tri(V3 a, V3 b, V3 c, int color)
    {
        A = a;
        B = b;
        C = c;
        Color = color;
    }

    public V3 A { get; }
    public V3 B { get; }
    public V3 C { get; }
    public int Color { get; set; }
}

internal sealed class ModeloGlb
{
    public List<Tri> Triangulos { get; } = new();

    /// <summary>Paleta reducida (sRGB): Revit recibe un material por color.</summary>
    public List<(byte R, byte G, byte B)> Colores { get; } = new();
}

/// <summary>
///   Lector de GLB (glTF 2.0 binario), sin dependencias: lo que devuelven los
///   servicios de imagen a 3D y lo que se descarga de Sketchfab o Poly Haven.
///
///   Aplica la jerarquía de nodos (matriz o traslación, rotación y escala) y da
///   a cada triángulo el color de su textura en el centro del triángulo, de su
///   color de vértice o del color base del material. Luego reduce la paleta a
///   unos pocos colores: un modelo de IA trae una sola textura con todo (la
///   madera de la banca y el verde de las plantas) y sin esto saldría de un
///   color medio.
/// </summary>
internal static class Glb
{
    private const uint Magia = 0x46546C67;   // "glTF"
    private const uint ChunkJson = 0x4E4F534A;
    private const uint ChunkBin = 0x004E4942;

    public static ModeloGlb Leer(string ruta, int maxColores = 6) => Leer(File.ReadAllBytes(ruta), maxColores);

    public static ModeloGlb Leer(byte[] bytes, int maxColores = 6)
    {
        if (bytes.Length < 20 || BitConverter.ToUInt32(bytes, 0) != Magia)
        {
            throw new InvalidDataException("El archivo no es un modelo GLB.");
        }
        var largo = (int)Math.Min(BitConverter.ToUInt32(bytes, 8), (uint)bytes.Length);
        string? json = null;
        var bin = Array.Empty<byte>();
        for (var o = 12; o + 8 <= largo;)
        {
            var tam = (int)BitConverter.ToUInt32(bytes, o);
            var tipo = BitConverter.ToUInt32(bytes, o + 4);
            if (tipo == ChunkJson)
            {
                json = Encoding.UTF8.GetString(bytes, o + 8, tam);
            }
            else if (tipo == ChunkBin)
            {
                bin = new byte[tam];
                Buffer.BlockCopy(bytes, o + 8, bin, 0, tam);
            }
            o += 8 + tam;
        }
        if (json is null)
        {
            throw new InvalidDataException("El GLB no trae la descripción JSON.");
        }

        using var documento = JsonDocument.Parse(json);
        var raiz = documento.RootElement;
        if (raiz.TryGetProperty("extensionsRequired", out var requeridas) &&
            requeridas.EnumerateArray().Any(e => e.GetString() is "KHR_draco_mesh_compression" or "EXT_meshopt_compression"))
        {
            throw new NotSupportedException("El modelo viene comprimido (Draco o meshopt): hay que pedirlo sin compresión.");
        }

        var lector = new Lector(raiz, bin);
        var colores = new List<(double R, double G, double B)>();
        var tris = new List<Tri>();
        foreach (var nodo in NodosRaiz(raiz))
        {
            lector.Nodo(nodo, Matriz.Identidad(), tris, colores, 0);
        }
        var modelo = new ModeloGlb();
        modelo.Triangulos.AddRange(tris);
        Paleta(modelo, colores, maxColores);
        return modelo;
    }

    private static IEnumerable<int> NodosRaiz(JsonElement raiz)
    {
        if (raiz.TryGetProperty("scenes", out var escenas) && escenas.GetArrayLength() > 0)
        {
            var i = raiz.TryGetProperty("scene", out var e) ? e.GetInt32() : 0;
            if (i < escenas.GetArrayLength() && escenas[i].TryGetProperty("nodes", out var nodos))
            {
                return nodos.EnumerateArray().Select(n => n.GetInt32()).ToList();
            }
        }
        // Sin escena: los nodos que no son hijos de nadie.
        if (!raiz.TryGetProperty("nodes", out var todos))
        {
            return Array.Empty<int>();
        }
        var hijos = new HashSet<int>();
        foreach (var n in todos.EnumerateArray())
        {
            if (n.TryGetProperty("children", out var c))
            {
                foreach (var h in c.EnumerateArray())
                {
                    hijos.Add(h.GetInt32());
                }
            }
        }
        return Enumerable.Range(0, todos.GetArrayLength()).Where(i => !hijos.Contains(i)).ToList();
    }

    /// <summary>k-medias determinista sobre los colores de los triángulos.</summary>
    private static void Paleta(ModeloGlb modelo, List<(double R, double G, double B)> colores, int k)
    {
        if (colores.Count == 0)
        {
            modelo.Colores.Add((180, 180, 180));
            return;
        }
        k = Math.Max(1, k);
        var paso = Math.Max(1, colores.Count / 6000);
        var muestra = colores.Where((_, i) => i % paso == 0).ToList();
        // Centros iniciales: el promedio y luego, uno a uno, el color más lejano.
        var centros = new List<(double R, double G, double B)>
        {
            (muestra.Average(c => c.R), muestra.Average(c => c.G), muestra.Average(c => c.B)),
        };
        while (centros.Count < k)
        {
            var lejos = muestra.OrderByDescending(c => centros.Min(z => Dist(c, z))).First();
            if (centros.Min(z => Dist(lejos, z)) < 0.0015)
            {
                break;
            }
            centros.Add(lejos);
        }
        for (var vuelta = 0; vuelta < 10; vuelta++)
        {
            var suma = new (double R, double G, double B, int N)[centros.Count];
            foreach (var c in muestra)
            {
                var j = Cercano(c, centros);
                suma[j] = (suma[j].R + c.R, suma[j].G + c.G, suma[j].B + c.B, suma[j].N + 1);
            }
            for (var j = 0; j < centros.Count; j++)
            {
                if (suma[j].N > 0)
                {
                    centros[j] = (suma[j].R / suma[j].N, suma[j].G / suma[j].N, suma[j].B / suma[j].N);
                }
            }
        }
        // Colores casi iguales se funden: dos rojos del mismo tapizado partirían la
        // pieza en regiones con un borde ruidoso que Revit dibuja como aristas.
        var fundidos = new List<(double R, double G, double B)>();
        var destino = new int[centros.Count];
        for (var j = 0; j < centros.Count; j++)
        {
            var igual = fundidos.FindIndex(f => Math.Sqrt(Dist(f, centros[j])) < Fusion);
            if (igual < 0)
            {
                fundidos.Add(centros[j]);
                igual = fundidos.Count - 1;
            }
            destino[j] = igual;
        }
        for (var i = 0; i < modelo.Triangulos.Count; i++)
        {
            modelo.Triangulos[i].Color = destino[Cercano(colores[i], centros)];
        }
        foreach (var c in fundidos)
        {
            modelo.Colores.Add((AByte(c.R), AByte(c.G), AByte(c.B)));
        }
    }

    /// <summary>Distancia RGB (0-1) por debajo de la cual dos colores de la paleta son el mismo.</summary>
    private const double Fusion = 0.12;

    private static double Dist((double R, double G, double B) a, (double R, double G, double B) b) =>
        (a.R - b.R) * (a.R - b.R) + (a.G - b.G) * (a.G - b.G) + (a.B - b.B) * (a.B - b.B);

    private static int Cercano((double R, double G, double B) c, List<(double R, double G, double B)> centros)
    {
        var mejor = 0;
        var d = double.MaxValue;
        for (var j = 0; j < centros.Count; j++)
        {
            var dj = Dist(c, centros[j]);
            if (dj < d)
            {
                d = dj;
                mejor = j;
            }
        }
        return mejor;
    }

    private static byte AByte(double v) => (byte)Math.Round(Math.Max(0, Math.Min(1, v)) * 255);

    /// <summary>Matrices 4x4 por columnas, como en glTF.</summary>
    private static class Matriz
    {
        public static double[] Identidad() => new double[] { 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1 };

        public static double[] Por(double[] a, double[] b)
        {
            var c = new double[16];
            for (var col = 0; col < 4; col++)
            {
                for (var fila = 0; fila < 4; fila++)
                {
                    double s = 0;
                    for (var k = 0; k < 4; k++)
                    {
                        s += a[k * 4 + fila] * b[col * 4 + k];
                    }
                    c[col * 4 + fila] = s;
                }
            }
            return c;
        }

        public static double[] Trs(double[] t, double[] q, double[] s)
        {
            double x = q[0], y = q[1], z = q[2], w = q[3];
            var m = new double[16];
            m[0] = (1 - 2 * (y * y + z * z)) * s[0];
            m[1] = 2 * (x * y + z * w) * s[0];
            m[2] = 2 * (x * z - y * w) * s[0];
            m[4] = 2 * (x * y - z * w) * s[1];
            m[5] = (1 - 2 * (x * x + z * z)) * s[1];
            m[6] = 2 * (y * z + x * w) * s[1];
            m[8] = 2 * (x * z + y * w) * s[2];
            m[9] = 2 * (y * z - x * w) * s[2];
            m[10] = (1 - 2 * (x * x + y * y)) * s[2];
            m[12] = t[0];
            m[13] = t[1];
            m[14] = t[2];
            m[15] = 1;
            return m;
        }

        public static V3 Aplicar(double[] m, float x, float y, float z) => new(
            m[0] * x + m[4] * y + m[8] * z + m[12],
            m[1] * x + m[5] * y + m[9] * z + m[13],
            m[2] * x + m[6] * y + m[10] * z + m[14]);
    }

    private sealed class Lector
    {
        private readonly JsonElement _raiz;
        private readonly byte[] _bin;
        private readonly Dictionary<int, (int Ancho, int Alto, byte[] Bgra)?> _imagenes = new();

        public Lector(JsonElement raiz, byte[] bin)
        {
            _raiz = raiz;
            _bin = bin;
        }

        public void Nodo(int indice, double[] padre, List<Tri> tris, List<(double R, double G, double B)> colores, int profundidad)
        {
            if (profundidad > 64)
            {
                return;
            }
            var nodo = _raiz.GetProperty("nodes")[indice];
            var local = Matriz.Identidad();
            if (nodo.TryGetProperty("matrix", out var mat))
            {
                local = mat.EnumerateArray().Select(v => v.GetDouble()).ToArray();
            }
            else
            {
                var t = Vector(nodo, "translation", new double[] { 0, 0, 0 });
                var r = Vector(nodo, "rotation", new double[] { 0, 0, 0, 1 });
                var s = Vector(nodo, "scale", new double[] { 1, 1, 1 });
                local = Matriz.Trs(t, r, s);
            }
            var global = Matriz.Por(padre, local);
            if (nodo.TryGetProperty("mesh", out var malla))
            {
                Malla(malla.GetInt32(), global, tris, colores);
            }
            if (nodo.TryGetProperty("children", out var hijos))
            {
                foreach (var h in hijos.EnumerateArray())
                {
                    Nodo(h.GetInt32(), global, tris, colores, profundidad + 1);
                }
            }
        }

        private static double[] Vector(JsonElement e, string nombre, double[] defecto) =>
            e.TryGetProperty(nombre, out var v) ? v.EnumerateArray().Select(x => x.GetDouble()).ToArray() : defecto;

        private void Malla(int indice, double[] m, List<Tri> tris, List<(double R, double G, double B)> colores)
        {
            foreach (var prim in _raiz.GetProperty("meshes")[indice].GetProperty("primitives").EnumerateArray())
            {
                if (prim.TryGetProperty("mode", out var modo) && modo.GetInt32() != 4)
                {
                    continue; // solo triángulos; líneas y puntos no son volumen
                }
                var atributos = prim.GetProperty("attributes");
                if (!atributos.TryGetProperty("POSITION", out var posAcc))
                {
                    continue;
                }
                var pos = Floats(posAcc.GetInt32(), out var nPos);
                var idx = prim.TryGetProperty("indices", out var iAcc)
                    ? Indices(iAcc.GetInt32())
                    : Enumerable.Range(0, nPos).ToArray();
                float[]? uv = atributos.TryGetProperty("TEXCOORD_0", out var uvAcc) ? Floats(uvAcc.GetInt32(), out _) : null;
                float[]? col = null;
                var nCol = 0;
                if (atributos.TryGetProperty("COLOR_0", out var cAcc))
                {
                    col = Floats(cAcc.GetInt32(), out _);
                    nCol = Componentes(cAcc.GetInt32());
                }
                var (factor, textura) = Material(prim);
                var imagen = textura is int ti ? Imagen(ti) : null;

                for (var i = 0; i + 2 < idx.Length; i += 3)
                {
                    int a = idx[i], b = idx[i + 1], c = idx[i + 2];
                    if (a >= nPos || b >= nPos || c >= nPos)
                    {
                        continue;
                    }
                    tris.Add(new Tri(
                        Matriz.Aplicar(m, pos[a * 3], pos[a * 3 + 1], pos[a * 3 + 2]),
                        Matriz.Aplicar(m, pos[b * 3], pos[b * 3 + 1], pos[b * 3 + 2]),
                        Matriz.Aplicar(m, pos[c * 3], pos[c * 3 + 1], pos[c * 3 + 2]), 0));

                    double r = factor[0], g = factor[1], bl = factor[2];
                    if (imagen is { } img && uv is not null)
                    {
                        var u = (uv[a * 2] + uv[b * 2] + uv[c * 2]) / 3.0;
                        var v = (uv[a * 2 + 1] + uv[b * 2 + 1] + uv[c * 2 + 1]) / 3.0;
                        var (tr, tg, tb) = Muestra(img, u, v);
                        r *= tr;
                        g *= tg;
                        bl *= tb;
                    }
                    else if (col is not null && nCol >= 3)
                    {
                        r *= (col[a * nCol] + col[b * nCol] + col[c * nCol]) / 3.0;
                        g *= (col[a * nCol + 1] + col[b * nCol + 1] + col[c * nCol + 1]) / 3.0;
                        bl *= (col[a * nCol + 2] + col[b * nCol + 2] + col[c * nCol + 2]) / 3.0;
                    }
                    colores.Add((r, g, bl));
                }
            }
        }

        private (double[] Factor, int? Textura) Material(JsonElement prim)
        {
            var factor = new double[] { 0.72, 0.72, 0.72, 1 };
            if (!prim.TryGetProperty("material", out var mi) || !_raiz.TryGetProperty("materials", out var mats))
            {
                return (factor, null);
            }
            var mat = mats[mi.GetInt32()];
            if (!mat.TryGetProperty("pbrMetallicRoughness", out var pbr))
            {
                return (factor, null);
            }
            factor = pbr.TryGetProperty("baseColorFactor", out var f)
                ? f.EnumerateArray().Select(x => x.GetDouble()).ToArray()
                : new double[] { 1, 1, 1, 1 };
            int? textura = null;
            if (pbr.TryGetProperty("baseColorTexture", out var bt) && bt.TryGetProperty("index", out var ti) &&
                _raiz.TryGetProperty("textures", out var texs) && texs[ti.GetInt32()].TryGetProperty("source", out var src))
            {
                textura = src.GetInt32();
            }
            return (factor, textura);
        }

        private (int Ancho, int Alto, byte[] Bgra)? Imagen(int indice)
        {
            if (_imagenes.TryGetValue(indice, out var hecha))
            {
                return hecha;
            }
            (int, int, byte[])? resultado = null;
            try
            {
                var img = _raiz.GetProperty("images")[indice];
                byte[]? datos = null;
                if (img.TryGetProperty("bufferView", out var bv))
                {
                    var (ini, lon, _) = Vista(bv.GetInt32());
                    datos = new byte[lon];
                    Buffer.BlockCopy(_bin, ini, datos, 0, lon);
                }
                else if (img.TryGetProperty("uri", out var uri) && uri.GetString() is { } u && u.StartsWith("data:"))
                {
                    datos = Convert.FromBase64String(u.Substring(u.IndexOf(',') + 1));
                }
                if (datos is not null)
                {
                    using var flujo = new MemoryStream(datos);
                    var decodificador = BitmapDecoder.Create(flujo, BitmapCreateOptions.PreservePixelFormat, BitmapCacheOption.OnLoad);
                    var bgra = new FormatConvertedBitmap(decodificador.Frames[0], PixelFormats.Bgra32, null, 0);
                    var pixeles = new byte[bgra.PixelWidth * bgra.PixelHeight * 4];
                    bgra.CopyPixels(pixeles, bgra.PixelWidth * 4, 0);
                    resultado = (bgra.PixelWidth, bgra.PixelHeight, pixeles);
                }
            }
            catch (Exception)
            {
                resultado = null; // textura ilegible: queda el color base
            }
            _imagenes[indice] = resultado;
            return resultado;
        }

        private static (double R, double G, double B) Muestra((int Ancho, int Alto, byte[] Bgra) img, double u, double v)
        {
            u -= Math.Floor(u);
            v -= Math.Floor(v);
            var x = Math.Min(img.Ancho - 1, (int)(u * img.Ancho));
            var y = Math.Min(img.Alto - 1, (int)(v * img.Alto));
            var o = (y * img.Ancho + x) * 4;
            return (img.Bgra[o + 2] / 255.0, img.Bgra[o + 1] / 255.0, img.Bgra[o] / 255.0);
        }

        private (int Inicio, int Largo, int Paso) Vista(int indice)
        {
            var bv = _raiz.GetProperty("bufferViews")[indice];
            if (bv.TryGetProperty("buffer", out var buf) && buf.GetInt32() != 0)
            {
                throw new NotSupportedException("El GLB usa búferes externos.");
            }
            var ini = bv.TryGetProperty("byteOffset", out var o) ? o.GetInt32() : 0;
            var paso = bv.TryGetProperty("byteStride", out var s) ? s.GetInt32() : 0;
            return (ini, bv.GetProperty("byteLength").GetInt32(), paso);
        }

        private int Componentes(int accessor) => _raiz.GetProperty("accessors")[accessor].GetProperty("type").GetString() switch
        {
            "SCALAR" => 1,
            "VEC2" => 2,
            "VEC3" => 3,
            "VEC4" => 4,
            _ => 1,
        };

        /// <summary>Lee un accessor como floats (normaliza enteros, como pide glTF para UV y color).</summary>
        private float[] Floats(int accessor, out int cuenta)
        {
            var a = _raiz.GetProperty("accessors")[accessor];
            cuenta = a.GetProperty("count").GetInt32();
            var comps = Componentes(accessor);
            var tipo = a.GetProperty("componentType").GetInt32();
            var salida = new float[cuenta * comps];
            if (!a.TryGetProperty("bufferView", out var bvi))
            {
                return salida;
            }
            var (ini, _, paso) = Vista(bvi.GetInt32());
            ini += a.TryGetProperty("byteOffset", out var off) ? off.GetInt32() : 0;
            var tam = tipo switch { 5126 => 4, 5125 => 4, 5123 => 2, 5122 => 2, _ => 1 };
            if (paso == 0)
            {
                paso = tam * comps;
            }
            for (var i = 0; i < cuenta; i++)
            {
                for (var c = 0; c < comps; c++)
                {
                    var o = ini + i * paso + c * tam;
                    salida[i * comps + c] = tipo switch
                    {
                        5126 => BitConverter.ToSingle(_bin, o),
                        5123 => BitConverter.ToUInt16(_bin, o) / 65535f,
                        5121 => _bin[o] / 255f,
                        5122 => Math.Max(-1f, BitConverter.ToInt16(_bin, o) / 32767f),
                        5120 => Math.Max(-1f, (sbyte)_bin[o] / 127f),
                        _ => BitConverter.ToSingle(_bin, o),
                    };
                }
            }
            return salida;
        }

        private int[] Indices(int accessor)
        {
            var a = _raiz.GetProperty("accessors")[accessor];
            var cuenta = a.GetProperty("count").GetInt32();
            var tipo = a.GetProperty("componentType").GetInt32();
            var (ini, _, paso) = Vista(a.GetProperty("bufferView").GetInt32());
            ini += a.TryGetProperty("byteOffset", out var off) ? off.GetInt32() : 0;
            var tam = tipo == 5125 ? 4 : tipo == 5123 ? 2 : 1;
            if (paso == 0)
            {
                paso = tam;
            }
            var salida = new int[cuenta];
            for (var i = 0; i < cuenta; i++)
            {
                var o = ini + i * paso;
                salida[i] = tipo == 5125 ? (int)BitConverter.ToUInt32(_bin, o)
                    : tipo == 5123 ? BitConverter.ToUInt16(_bin, o) : _bin[o];
            }
            return salida;
        }
    }
}
