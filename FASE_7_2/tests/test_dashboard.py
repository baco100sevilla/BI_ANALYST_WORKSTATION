"""Comprobaciones Windows del puente SQLite y las exportaciones."""

import base64
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest

FASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FASE / "src"))
sys.path.insert(0, str(FASE / "fixtures"))

from dashboard import cortar, csv_intercambio, escapar_json, exportar_archivos, instantanea, proteger_csv, renderizar
from datos_sinteticos import datos_demo
from dominio import Solicitud, utc, uuid_id
from repositorio import Repositorio, conexion, transaccion


class DashboardTests(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory(prefix="etl72-test-")
        self.addCleanup(temporal.cleanup)
        self.raiz = Path(temporal.name)

    def test_lectura_consistente_y_apertura_sin_escrituras(self):
        repo = Repositorio(self.raiz / "db")
        repo.inicializar()
        r = repo.registrar(Solicitud(uuid_id(), "csv_calidad", uuid_id()))
        instante = utc()
        repo.iniciar(r["id"], instante)
        with conexion(repo.base, escritura=True) as db, transaccion(db, escritura=True):
            db.execute("UPDATE ejecuciones SET estado = 'correcto', fin_utc = ?, resuelto_utc = ? WHERE id = ?",
                       (instante, instante, r["id"]))
            anterior = instantanea(repo.raiz)
            self.assertEqual(anterior["abiertas"][0]["ejecucion"]["estado"], "en_ejecucion")
            self.assertEqual(anterior["reportes"], [])
        antes = hashlib.sha256(repo.base.read_bytes()).digest()
        actual = instantanea(repo.raiz)
        self.assertEqual(actual["reportes"][0]["ejecuciones"][0]["estado"], "correcto")
        self.assertFalse(actual["abiertas"])
        self.assertEqual(hashlib.sha256(repo.base.read_bytes()).digest(), antes)
        self.assertEqual(instantanea(None)["configurada"], False)

    def test_referencia_autocontenida_privacidad_y_csp(self):
        repo = datos_demo(self.raiz / "datos", 21, abiertas=2)
        datos = instantanea(repo.raiz, "portatil", sintetica=True)
        self.assertEqual(datos["abiertas"], [])
        salida = renderizar(datos)
        scripts = re.findall(r"<script(?: [^>]*)?>(.*?)</script>", salida, re.S)
        self.assertEqual(len(scripts), 2)
        huella = base64.b64encode(hashlib.sha256(scripts[1].encode("utf-8")).digest()).decode("ascii")
        self.assertIn(f"script-src 'sha256-{huella}'", salida)
        self.assertIn("connect-src 'none'", salida)
        self.assertNotRegex(salida, r"<(?:script|link)[^>]+(?:src|href)=[\"']")
        self.assertNotIn(str(repo.raiz), salida)
        self.assertNotIn("<", escapar_json({"demo": "<b>aquí</b>"}))
        reconstruido = json.loads(scripts[0])
        self.assertEqual(reconstruido["modo"], "portatil")
        self.assertTrue(reconstruido["sintetica"])
        self.assertEqual(len(reconstruido["reportes"][0]["ejecuciones"]), 19)

    def test_exportaciones_csv_json_html_y_sin_sobrescritura(self):
        repo = datos_demo(self.raiz / "datos", 21, abiertas=2)
        datos = instantanea(repo.raiz, "portatil", sintetica=True)
        datos = cortar(datos, "2026-12-20T00:00:00.000Z", "2026-12-22T00:00:00.000Z")
        carpeta = self.raiz / "salida"
        resultados = {tipo: exportar_archivos(datos, tipo, carpeta) for tipo in ("json", "csv", "html")}
        informe = json.loads(resultados["json"][0].read_bytes())
        self.assertEqual(informe["schema_version"], 1)
        self.assertIn("parcial", resultados["json"][0].name)
        self.assertTrue(all(informe["ventana"]["desde_utc"] <= x["resuelto_utc"] < informe["ventana"]["hasta_utc"]
                            for x in informe["ejecuciones"]))
        csv_path = resultados["csv"][0]
        self.assertTrue(csv_path.read_bytes().startswith(b"\xef\xbb\xbf"))
        with csv_path.open(encoding="utf-8-sig", newline="") as f:
            filas = list(csv.DictReader(f, delimiter=";"))
        self.assertEqual({f["ejecucion_id"] for f in filas}, {r["ejecucion_id"] for r in informe["ejecuciones"]})
        self.assertTrue(all(f["datos_sinteticos"] == "sí" and f["alcance"] == "parcial" for f in filas))
        self.assertIn("Instantánea exportada", resultados["html"][0].read_text(encoding="utf-8"))
        anterior = resultados["json"][0].read_bytes()
        with self.assertRaises(FileExistsError):
            exportar_archivos(datos, "json", carpeta)
        self.assertEqual(resultados["json"][0].read_bytes(), anterior)
        self.assertEqual(proteger_csv(" =2"), "' =2")
        self.assertEqual(proteger_csv("\tfoo"), "'\tfoo")
        self.assertEqual(proteger_csv(-2), -2)
        self.assertTrue(csv_intercambio(datos).startswith("\ufeff"))

    def test_capacidad_lotes_v1_y_orden(self):
        repo = datos_demo(self.raiz / "db", 1001)
        datos = instantanea(repo.raiz, "local")
        self.assertEqual([len(x["ejecuciones"]) for x in datos["reportes"]], [1000, 1])
        with sqlite3.connect(repo.base) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        db.close()


if __name__ == "__main__":
    unittest.main()
