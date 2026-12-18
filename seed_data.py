"""Genera datos de ejemplo 100% inventados para la demo de trazabilidad-proveedores.

Incluye a proposito certificados ya vencidos y certificados por vencer en los
proximos 30 dias, para poder probar las alertas del dashboard.

Ejecutar una vez para poblar trazabilidad.db:
    python seed_data.py
"""
import random
from datetime import datetime, timedelta

from database import db_session, init_db

PROVEEDORES = [
    ("Proveedor Demo S.A.", "Materias primas", "contacto@proveedordemo.example"),
    ("Agroinsumos del Valle Ltda.", "Insumos agricolas", "ventas@agroinsumosvalle.example"),
    ("Envases y Embalajes Ficticio SpA", "Envases", "contacto@envasesficticio.example"),
    ("Distribuidora Sur Genérica", "Logistica e insumos", "pedidos@distribuidorasur.example"),
    ("Quimicos Industriales Modelo Ltda.", "Quimicos de limpieza", "soporte@quimicosmodelo.example"),
    ("Insumos del Norte Ejemplo S.A.", "Materias primas", "contacto@insumosnorte.example"),
    ("Condimentos y Especias Imaginaria", "Aditivos y condimentos", "ventas@condimentosimaginaria.example"),
    ("Plasticos Genericos del Sur", "Envases", "info@plasticosgenericos.example"),
    ("Refrigerados Ficticios Ltda.", "Materias primas refrigeradas", "contacto@refrigeradosficticios.example"),
    ("Logistica y Materiales Demo SpA", "Logistica e insumos", "contacto@logisticademo.example"),
]

TIPOS_CERTIFICADO = ["FSSC 22000", "HACCP", "BRCGS", "ISO 22000"]

PRODUCTOS = [
    "Materia prima tipo A",
    "Materia prima tipo B",
    "Envases primarios",
    "Envases secundarios",
    "Aditivo alimentario X",
    "Insumo de limpieza industrial",
    "Material de empaque flexible",
    "Insumo refrigerado tipo C",
]

UNIDADES = ["kg", "unidad", "caja", "litro", "pallet"]


def generar_certificados_proveedor(conn, proveedor_id, hoy, forzar_estado=None):
    """Crea 1 o 2 certificados para un proveedor.

    forzar_estado puede ser 'vencido', 'por_vencer' o None (vigente normal),
    para garantizar que el seed deje casos de prueba para las alertas.
    """
    cantidad_certs = random.randint(1, 2)
    tipos = random.sample(TIPOS_CERTIFICADO, k=cantidad_certs)

    for i, tipo in enumerate(tipos):
        # Solo forzamos el estado especial en el primer certificado del proveedor.
        estado = forzar_estado if i == 0 else None

        if estado == "vencido":
            vencimiento = hoy - timedelta(days=random.randint(5, 90))
        elif estado == "por_vencer":
            vencimiento = hoy + timedelta(days=random.randint(1, 29))
        else:
            vencimiento = hoy + timedelta(days=random.randint(60, 400))

        emision = vencimiento - timedelta(days=365)
        conn.execute(
            """INSERT INTO certificados
               (proveedor_id, tipo_certificado, fecha_emision, fecha_vencimiento)
               VALUES (?, ?, ?, ?)""",
            (
                proveedor_id,
                tipo,
                emision.strftime("%Y-%m-%d"),
                vencimiento.strftime("%Y-%m-%d"),
            ),
        )


def poblar():
    init_db()
    with db_session() as conn:
        existentes = conn.execute("SELECT COUNT(*) AS n FROM proveedores").fetchone()["n"]
        if existentes:
            print("Ya hay datos cargados, no se vuelve a poblar.")
            return

        hoy = datetime.now()

        # Forzamos estados especiales en los primeros proveedores para que el
        # dashboard siempre tenga algo que mostrar en las alertas de demo.
        estados_forzados = ["vencido", "vencido", "por_vencer", "por_vencer"]

        proveedor_ids = []
        for idx, (nombre, rubro, contacto) in enumerate(PROVEEDORES):
            cur = conn.execute(
                "INSERT INTO proveedores (nombre, rubro, contacto) VALUES (?, ?, ?)",
                (nombre, rubro, contacto),
            )
            proveedor_id = cur.lastrowid
            proveedor_ids.append(proveedor_id)

            forzar = estados_forzados[idx] if idx < len(estados_forzados) else None
            generar_certificados_proveedor(conn, proveedor_id, hoy, forzar_estado=forzar)

        # ~80 recepciones de lotes distribuidas en los ultimos 3 meses.
        for n in range(1, 81):
            proveedor_id = random.choice(proveedor_ids)
            fecha_recepcion = hoy - timedelta(days=random.randint(0, 90))
            conn.execute(
                """INSERT INTO recepciones
                   (proveedor_id, lote, producto, fecha_recepcion, cantidad, unidad)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    proveedor_id,
                    f"LOTE-{n:04d}",
                    random.choice(PRODUCTOS),
                    fecha_recepcion.strftime("%Y-%m-%d"),
                    round(random.uniform(10, 500), 1),
                    random.choice(UNIDADES),
                ),
            )

        print(f"Listo: {len(proveedor_ids)} proveedores, 80 recepciones de lotes.")


if __name__ == "__main__":
    poblar()
