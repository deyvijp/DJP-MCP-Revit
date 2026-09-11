#!/usr/bin/env python3
"""Ejecuta codigo IronPython en una instancia de Revit por el puerto de pyRevit Routes.

Sirve para manejar DOS versiones de Revit a la vez: la primera que arranca toma el
puerto 48884 (la usan los servidores MCP) y la segunda toma 48885.

Uso:
    python3 /opt/revit/tools/rvt.py <puerto> <archivo.py> [descripcion]
    python3 /opt/revit/tools/rvt.py 48885 --status
"""
import json, sys, urllib.request, urllib.error

def call(port, code, desc="Code execution", timeout=600):
    url = "http://localhost:%s/revit_mcp/execute_code/" % port
    data = json.dumps({"code": code, "description": desc}).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return json.loads(body)
        except Exception:
            return {"status": "http_error", "code": e.code, "body": body[:4000]}

def status(port, timeout=15):
    with urllib.request.urlopen("http://localhost:%s/revit_mcp/status/" % port, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

if __name__ == "__main__":
    port = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == "--status":
        print(json.dumps(status(port), ensure_ascii=False)); sys.exit(0)
    src = open(sys.argv[2], encoding="utf-8").read()
    desc = sys.argv[3] if len(sys.argv) > 3 else "Code execution"
    res = call(port, src, desc)
    if isinstance(res, dict):
        for k in ("result", "output", "partial_output"):
            if res.get(k):
                print(res[k]); break
        else:
            print(json.dumps(res, ensure_ascii=False)[:6000])
        if res.get("status") == "error" or res.get("error"):
            print("--- ERROR:", str(res.get("error"))[:500])
            if res.get("traceback"): print(str(res["traceback"])[-1500:])
            sys.exit(2)
    else:
        print(res)
