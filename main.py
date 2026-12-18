"""App de demo: Trazabilidad de Lotes y Proveedores.

Reemplaza un control manual en carpetas de PDFs (certificados de
proveedores guardados sueltos, que vencian sin que nadie se diera cuenta)
por un registro digital de certificaciones y recepciones de lotes, con
alertas de vencimiento y busqueda de trazabilidad por lote o proveedor.

Datos 100% sinteticos, generados por seed_data.py. Los nombres de
proveedores son ficticios.
"""
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from database import db_session, init_db

app = FastAPI(title="Trazabilidad de Proveedores - Demo de Portafolio")
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
def startup():
    init_db()


def estado_certificado_en_fecha(conn, proveedor_id: int, fecha: str) -> dict:
    """Determina el estado del certificado de un proveedor en una fecha dada.

    Se usa para reconstruir, a posteriori, con que certificado contaba el
    proveedor el dia que llego un lote especifico (clave para un recall).
    """
    vigente = conn.execute(
        """SELECT tipo_certificado, fecha_vencimiento FROM certificados
           WHERE proveedor_id = ? AND fecha_emision <= ? AND fecha_vencimiento >= ?
           ORDER BY fecha_vencimiento DESC LIMIT 1""",
        (proveedor_id, fecha, fecha),
    ).fetchone()
    if vigente:
        return {
            "texto": f"{vigente['tipo_certificado']} vigente (vence {vigente['fecha_vencimiento']})",
            "clase": "text-green-700 bg-green-100",
        }

    existio_antes = conn.execute(
        """SELECT tipo_certificado FROM certificados
           WHERE proveedor_id = ? AND fecha_vencimiento < ?
           ORDER BY fecha_vencimiento DESC LIMIT 1""",
        (proveedor_id, fecha),
    ).fetchone()
    if existio_antes:
        return {
            "texto": f"{existio_antes['tipo_certificado']} ya vencido en esa fecha",
            "clase": "text-red-700 bg-red-100",
        }

    return {"texto": "Sin certificado registrado en esa fecha", "clase": "text-gray-600 bg-gray-100"}


def certificado_vigente_hoy(certificados) -> bool:
    return any(c["dias_para_vencer"] is not None and c["dias_para_vencer"] >= 0 for c in certificados)


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    with db_session() as conn:
        vencidos = conn.execute(
            """SELECT p.nombre AS proveedor, c.tipo_certificado, c.fecha_vencimiento
               FROM certificados c JOIN proveedores p ON p.id = c.proveedor_id
               WHERE date(c.fecha_vencimiento) < date('now')
               ORDER BY c.fecha_vencimiento ASC"""
        ).fetchall()

        por_vencer = conn.execute(
            """SELECT p.nombre AS proveedor, c.tipo_certificado, c.fecha_vencimiento
               FROM certificados c JOIN proveedores p ON p.id = c.proveedor_id
               WHERE date(c.fecha_vencimiento) >= date('now')
                 AND date(c.fecha_vencimiento) <= date('now', '+30 days')
               ORDER BY c.fecha_vencimiento ASC"""
        ).fetchall()

        proveedores = conn.execute("SELECT id FROM proveedores").fetchall()
        vigentes_count = 0
        for p in proveedores:
            tiene_vigente = conn.execute(
                "SELECT 1 FROM certificados WHERE proveedor_id = ? AND date(fecha_vencimiento) >= date('now') LIMIT 1",
                (p["id"],),
            ).fetchone()
            if tiene_vigente:
                vigentes_count += 1
        total_proveedores = len(proveedores)
        no_vigentes_count = total_proveedores - vigentes_count

        recepciones_90d = conn.execute(
            "SELECT COUNT(*) AS n FROM recepciones WHERE date(fecha_recepcion) >= date('now', '-90 days')"
        ).fetchone()["n"]

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "vencidos": vencidos,
            "por_vencer": por_vencer,
            "vigentes_count": vigentes_count,
            "no_vigentes_count": no_vigentes_count,
            "total_proveedores": total_proveedores,
            "recepciones_90d": recepciones_90d,
        },
    )


@app.get("/proveedores", response_class=HTMLResponse)
def proveedores_listado(request: Request):
    with db_session() as conn:
        proveedores = conn.execute("SELECT * FROM proveedores ORDER BY nombre").fetchall()
        certificados = conn.execute(
            """SELECT *,
                      CAST(julianday(fecha_vencimiento) - julianday('now') AS INTEGER) AS dias_para_vencer
               FROM certificados ORDER BY fecha_vencimiento ASC"""
        ).fetchall()

    por_proveedor: dict[int, list] = {}
    for c in certificados:
        por_proveedor.setdefault(c["proveedor_id"], []).append(c)

    filas = []
    for p in proveedores:
        certs = por_proveedor.get(p["id"], [])
        filas.append({"proveedor": p, "certificados": certs, "vigente": certificado_vigente_hoy(certs)})

    return templates.TemplateResponse("proveedores.html", {"request": request, "filas": filas})


@app.get("/trazabilidad", response_class=HTMLResponse)
def trazabilidad_form(request: Request):
    return templates.TemplateResponse("trazabilidad.html", {"request": request, "q": None, "resultados": None})


@app.get("/trazabilidad/buscar", response_class=HTMLResponse)
def trazabilidad_buscar(request: Request, q: str = ""):
    resultados = []
    q = (q or "").strip()
    if q:
        patron = f"%{q.lower()}%"
        with db_session() as conn:
            filas = conn.execute(
                """SELECT r.*, p.nombre AS proveedor_nombre, p.id AS proveedor_id
                   FROM recepciones r JOIN proveedores p ON p.id = r.proveedor_id
                   WHERE LOWER(r.lote) LIKE ? OR LOWER(p.nombre) LIKE ?
                   ORDER BY r.fecha_recepcion DESC""",
                (patron, patron),
            ).fetchall()

            for fila in filas:
                estado = estado_certificado_en_fecha(conn, fila["proveedor_id"], fila["fecha_recepcion"])
                resultados.append({"recepcion": fila, "estado": estado})

    return templates.TemplateResponse(
        "partials/resultados_trazabilidad.html",
        {"request": request, "q": q, "resultados": resultados},
    )
