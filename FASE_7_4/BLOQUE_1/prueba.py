"""Cotejo reproducible de las cinco consultas y medición local de dos pasadas."""

from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analitica import BASE, MUESTRA, abrir, cargar, consultas, exportar


ESPERADO = {
    "total_ventas": [(10000, 9999, 12499000)],
    "ventas_por_periodo": [("2026-01", 5000, 5000, 6250250), ("2026-02", 5000, 4999, 6248750)],
    "nulos": [("venta_id", 0), ("fecha", 0), ("cliente_id", 1), ("importe_centimos", 1)],
    "huerfanas": [("C99", 1)],
    "conciliacion": [("2026-01", 5000, 5000, 6250250, 6250000, 250, "descuadre")],
}


def sha(ruta):
    with ruta.open("rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").hexdigest()


def validar(base, destino):
    datos = []
    for _ in range(2):
        inicio = time.perf_counter()
        assert cargar(base, MUESTRA) == 10_000
        with closing(abrir(base)) as db:
            resultados = consultas(db)
        datos.append(round((time.perf_counter() - inicio) * 1000, 2))
        assert {k: v[1] for k, v in resultados.items()} == ESPERADO
        with tempfile.TemporaryDirectory(dir=base.parent) as tmp:
            copia = exportar(resultados, Path(tmp))
            hashes = {p.name: sha(p) for p in copia.glob("*.csv")}
        if len(datos) == 1:
            primera = hashes
        else:
            assert hashes == primera
    informe = {"pared_carga_y_consultas_ms": datos, "resultados": ESPERADO, "sha256_csv": hashes}
    if destino is not None:
        publicacion = exportar(resultados, destino)
        assert {p.name: sha(p) for p in publicacion.glob("*.csv")} == primera
        informe["lote_exportado"] = publicacion.name
    return informe


if __name__ == "__main__":
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as tmp:
        informe = validar(Path(tmp) / "analitica.sqlite3", None)
    print(json.dumps(informe, ensure_ascii=False))
