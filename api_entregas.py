"""Ejecutar con Python 3.10 o superior y abrir http://127.0.0.1:8000/docs."""

import json
import math
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from statistics import linear_regression
from urllib.parse import parse_qs, urlsplit


# Observaciones de «python ejercicio1.py», en kilómetros y minutos.
DISTANCIAS = (2, 4, 6, 8, 10, 12, 14, 16)
TIEMPOS = (12, 18, 25, 30, 38, 43, 50, 55)
PENDIENTE, INTERCEPTO = linear_regression(DISTANCIAS, TIEMPOS)


def objeto_numerico(*campos):
    return {"type": "object", "required": list(campos),
            "properties": {campo: {"type": "number"} for campo in campos}}


def consulta(titulo, esquema, parametros=()):
    return {"get": {
        "summary": titulo,
        "parameters": list(parametros),
        "responses": {"200": {"description": "Consulta exitosa",
                              "content": {"application/json": {"schema": esquema}}}},
    }}


OPENAPI = {
    "openapi": "3.0.3",
    "info": {"title": "Regresión lineal de entregas", "version": "1.0.0",
             "description": "Estima el tiempo de entrega en minutos a partir de la distancia en kilómetros."},
    "paths": {
        "/datos": consulta("Consultar las ocho entregas del ejercicio", {
            "type": "array", "items": objeto_numerico("distancia_km", "tiempo_min")}),
        "/prediccion": consulta("Estimar el tiempo de una entrega",
                                objeto_numerico("distancia_km", "tiempo_estimado_min"), [{
            "name": "distancia_km", "in": "query", "required": True,
            "description": "Distancia en km. Fuera de 2 a 16 km el modelo extrapola.",
            "schema": {"type": "number", "minimum": 0}, "example": 20,
        }]),
    },
}
OPENAPI["paths"]["/prediccion"]["get"]["responses"]["400"] = {
    "description": "Se requiere una única distancia numérica, finita y mayor o igual a cero."
}

DOCS = """<!doctype html><html lang="es"><meta charset="utf-8">
<title>API de entregas | Swagger UI</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
<div id="swagger-ui"></div>
<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
<script>SwaggerUIBundle({url: '/openapi.json', dom_id: '#swagger-ui'});</script></html>"""


class APIEntregas(BaseHTTPRequestHandler):
    def responder(self, contenido, estado=200, html=False):
        cuerpo = (contenido if html else json.dumps(contenido, ensure_ascii=False)).encode("utf-8")
        self.send_response(estado)
        tipo = "text/html" if html else "application/json"
        self.send_header("Content-Type", tipo + "; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        ruta = urlsplit(self.path)
        if ruta.path in ("/", "/docs", "/docs/"):
            self.responder(DOCS, html=True)
        elif ruta.path == "/openapi.json":
            self.responder(OPENAPI)
        elif ruta.path == "/datos":
            self.responder([{"distancia_km": x, "tiempo_min": y}
                            for x, y in zip(DISTANCIAS, TIEMPOS)])
        elif ruta.path == "/prediccion":
            valores = parse_qs(ruta.query, keep_blank_values=True).get("distancia_km", [])
            try:
                valor, = valores
                distancia = float(valor)
                tiempo = INTERCEPTO + PENDIENTE * distancia
                if distancia < 0 or not math.isfinite(tiempo):
                    raise ValueError
            except ValueError:
                self.responder({"error": "Ingresa una sola distancia válida en km, mayor o igual a cero."}, 400)
                return
            self.responder({"distancia_km": distancia, "tiempo_estimado_min": round(tiempo, 2)})
        else:
            self.responder({"error": "Ruta desconocida."}, 404)


if __name__ == "__main__":
    host = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"
    puerto = int(os.environ.get("PORT", "8000"))
    with ThreadingHTTPServer((host, puerto), APIEntregas) as servidor:
        print(f"API escuchando en {host}:{puerto}. Swagger UI en /docs", flush=True)
        servidor.serve_forever()
