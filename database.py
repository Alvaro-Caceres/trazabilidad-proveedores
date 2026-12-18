"""Configuracion y esquema de base de datos para trazabilidad-proveedores.

Base de datos SQLite con 3 tablas:
- proveedores: catalogo de proveedores (datos ficticios)
- certificados: certificaciones de calidad por proveedor, con vigencia
- recepciones: lotes recibidos en planta, por proveedor
"""
import sqlite3
from contextlib import contextmanager

DB_PATH = "trazabilidad.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS proveedores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    rubro TEXT NOT NULL,
    contacto TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS certificados (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proveedor_id INTEGER NOT NULL REFERENCES proveedores(id),
    tipo_certificado TEXT NOT NULL,
    fecha_emision TEXT NOT NULL,
    fecha_vencimiento TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recepciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    proveedor_id INTEGER NOT NULL REFERENCES proveedores(id),
    lote TEXT NOT NULL,
    producto TEXT NOT NULL,
    fecha_recepcion TEXT NOT NULL,
    cantidad REAL NOT NULL,
    unidad TEXT NOT NULL
);
"""


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_connection() as conn:
        conn.executescript(SCHEMA)


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
