using System;
using System.Collections.Generic;
using System.Linq;

namespace DJPMCP.Plugin.Addin.Modelo3D;

/// <summary>
///   Reduce una malla a un número de triángulos que Revit mueva con soltura.
///
///   Agrupación por celdas: cada vértice va al promedio de los vértices de su
///   celda de una rejilla cúbica, y se descartan los triángulos que quedan
///   degenerados o repetidos. Es rápida, estable y conserva bien la silueta de
///   muebles y plantas; la rejilla se va agrandando hasta caber en el máximo.
/// </summary>
internal static class Simplificar
{
    public static List<Tri> AMaximo(List<Tri> tris, int maximo)
    {
        if (tris.Count == 0)
        {
            return tris;
        }
        double minX = double.MaxValue, minY = double.MaxValue, minZ = double.MaxValue;
        double maxX = double.MinValue, maxY = double.MinValue, maxZ = double.MinValue;
        foreach (var t in tris)
        {
            foreach (var p in new[] { t.A, t.B, t.C })
            {
                minX = Math.Min(minX, p.X);
                minY = Math.Min(minY, p.Y);
                minZ = Math.Min(minZ, p.Z);
                maxX = Math.Max(maxX, p.X);
                maxY = Math.Max(maxY, p.Y);
                maxZ = Math.Max(maxZ, p.Z);
            }
        }
        var extension = Math.Max(maxX - minX, Math.Max(maxY - minY, maxZ - minZ));
        if (extension <= 0)
        {
            return new List<Tri>();
        }
        var origen = new V3(minX, minY, minZ);

        // Primero una rejilla muy fina: solo quita lo degenerado y lo repetido.
        var celdas = 1024;
        var resultado = Agrupar(tris, origen, extension / celdas);
        while (resultado.Count > maximo && celdas > 12)
        {
            celdas = (int)(celdas * 0.8);
            resultado = Agrupar(tris, origen, extension / celdas);
        }
        return resultado;
    }

    private static List<Tri> Agrupar(List<Tri> tris, V3 origen, double tam)
    {
        long Clave(V3 p)
        {
            var x = (long)Math.Floor((p.X - origen.X) / tam);
            var y = (long)Math.Floor((p.Y - origen.Y) / tam);
            var z = (long)Math.Floor((p.Z - origen.Z) / tam);
            return (x << 42) | (y << 21) | z;
        }

        var sumas = new Dictionary<long, (double X, double Y, double Z, int N)>();
        void Sumar(V3 p)
        {
            var k = Clave(p);
            sumas.TryGetValue(k, out var s);
            sumas[k] = (s.X + p.X, s.Y + p.Y, s.Z + p.Z, s.N + 1);
        }
        foreach (var t in tris)
        {
            Sumar(t.A);
            Sumar(t.B);
            Sumar(t.C);
        }
        V3 Centro(long k)
        {
            var s = sumas[k];
            return new V3(s.X / s.N, s.Y / s.N, s.Z / s.N);
        }

        var vistos = new HashSet<(long, long, long)>();
        var salida = new List<Tri>(tris.Count);
        foreach (var t in tris)
        {
            long a = Clave(t.A), b = Clave(t.B), c = Clave(t.C);
            if (a == b || b == c || a == c)
            {
                continue;
            }
            // Mismo triángulo con cualquier orden de vértices: se guarda una vez.
            var orden = new[] { a, b, c };
            Array.Sort(orden);
            if (!vistos.Add((orden[0], orden[1], orden[2])))
            {
                continue;
            }
            salida.Add(new Tri(Centro(a), Centro(b), Centro(c), t.Color));
        }
        return salida;
    }
}
