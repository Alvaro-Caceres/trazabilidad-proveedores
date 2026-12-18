# Trazabilidad de Proveedores (demo de portafolio)

## La historia

Los certificados de calidad de cada proveedor (FSSC 22000, HACCP, BRCGS,
ISO 22000...) se guardaban como PDFs sueltos en carpetas compartidas, uno
por proveedor, actualizados a mano cada vez que llegaba una renovacion.
El problema: nadie revisaba esas carpetas de forma proactiva, asi que un
certificado podia vencer silenciosamente y nadie se enteraba hasta que
alguien lo necesitaba con urgencia.

Peor aun: si llegaba una alerta de un lote con problemas (un posible
recall), armar el informe de trazabilidad — que proveedor lo envio, con
que certificado vigente contaba ese dia, cuando llego a planta — era un
trabajo manual de cruzar PDFs con planillas de recepcion, bajo presion de
tiempo.

Esta app reemplaza ambos procesos: un registro digital de certificados con
alertas de vencimiento, y un buscador de trazabilidad que reconstruye en
segundos el estado de certificacion de un proveedor en la fecha exacta en
que llego un lote.

> Datos 100% sinteticos generados por `seed_data.py`. Los proveedores
> (nombres, contactos, rubros) son completamente ficticios y no
> representan a ninguna empresa real.

## Que resuelve

- **Alertas de vencimiento**: dashboard con certificados ya vencidos
  (rojo) y por vencer en los proximos 30 dias (amarillo), para reaccionar
  antes de que el proveedor quede sin certificacion vigente.
- **Busqueda de trazabilidad**: por numero de lote o nombre de proveedor,
  muestra la recepcion completa y reconstruye el estado del certificado
  **en la fecha exacta de esa recepcion** (no el estado actual), clave
  para responder rapido ante un eventual recall.
- **Listado de proveedores**: todos los proveedores con su historial de
  certificados y si tienen certificacion vigente hoy o no.

## Stack

FastAPI + Jinja2 + HTMX + SQLite. La busqueda de trazabilidad usa HTMX
para traer resultados sin recargar la pagina.

## Como correrlo

```bash
cd trazabilidad-proveedores
uv venv
uv pip install -r requirements.txt
.venv\Scripts\python.exe seed_data.py
.venv\Scripts\uvicorn.exe main:app --reload
```

Abrir http://localhost:8000
