"""Ensayo HTTP con preferencias temporales. No lee ni cambia las favoritas del usuario."""
import sys
import json
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import catalogo as c

controles = []


def verificar(nombre, condicion):
    if not condicion:
        raise AssertionError(nombre)
    controles.append(nombre)


def pedir(ruta, esperado, datos=None, metodo="POST", **headers):
    h = {"Origin":c.web.ORIGEN, "X-BI-Lab":"3", **headers}
    conexion = HTTPConnection(c.web.HOST, timeout=20)
    try:
        conexion.request(metodo, ruta, body=datos, headers=h)
        r = conexion.getresponse()
        contenido = r.read()
        verificar(f"{metodo} {ruta} · {esperado}", r.status==esperado)
        if esperado==200 and r.getheader("Content-Type").startswith("application/json"):
            return json.loads(contenido)
        return contenido
    finally:
        conexion.close()


def inicial():
    verificar("Sin preferencias iniciales",pedir("/favoritas",200)=={})
    for ruta in ("/tablas","/guardadas"):
        pagina=pedir(ruta,200,metodo="GET")
        verificar("Interfaz sin editor "+ruta, b'id="catalogo"' in pagina and b"<textarea" not in pagina)
    for ruta in ["/perfil/sql","/perfil/../","/ejecutar/select","/favoritas/otra/csv",
                 "/favoritas/nulos/archivo","/favoritas/nulos/csv?texto=1"]:
        pedir(ruta,404)
    for cabecera in [{"Origin":"null"},{"Host":"localhost"},{"X-BI-Lab":"otro"}]:
        pedir("/favoritas/nulos/csv",403,**cabecera)
    pedir("/favoritas/nulos/csv",403,b"SELECT 1")
    pedir("/favoritas/nulos/csv",404,metodo="GET")
    verificar("Sin escritura por entradas rechazadas",not c.FICHERO.exists())
    for k in c.motor.CONSULTAS:
        pedir("/favoritas/"+k+"/csv",200)
    pedir("/favoritas/nulos/parquet",200)
    verificar("Cinco claves permitidas",len(c.favoritas())==5 and c.favoritas()["nulos"]=="parquet")


def reiniciada():
    prefs=pedir("/favoritas",200)
    verificar("Persistencia tras recrear servidor",len(prefs)==5 and prefs["nulos"]=="parquet")
    verificar("Retirada selectiva","nulos" not in pedir("/favoritas/nulos/quitar",200))
    c.FICHERO.write_bytes(b'{"sql":"SELECT 1"}')
    pedir("/favoritas",503)
    pedir("/favoritas/nulos/csv",503)
    verificar("Sin sobrescribir preferencias inválidas",c.FICHERO.read_bytes()==b'{"sql":"SELECT 1"}')
    tiempos={}
    for fmt in c.FORMATOS:
        inicio=time.perf_counter()
        info=pedir("/perfil/"+fmt,200)
        tiempos[fmt]=round((time.perf_counter()-inicio)*1000)
        verificar("Solo metadatos "+fmt,tuple(info["tablas"])==c.TABLAS and
                  [v["filas"] for v in info["tablas"].values()]==[10000,5,1] and
                  all(set(v)=={"columnas","filas"} for v in info["tablas"].values()) and
                  all(x==0 for x in info["controles"].values()))
        if fmt=="csv":
            previo=info["tablas"]
        else:
            verificar("Esquemas iguales",previo==info["tablas"])
    print(json.dumps({"controles":len(controles),"superados":controles,
                      "ms_perfil":tiempos,"tablas":previo},indent=2,ensure_ascii=False))


if __name__=="__main__":
    with TemporaryDirectory() as carpeta:
        c.FICHERO=Path(carpeta)/"favoritas.json"
        c.web.PUERTO=0
        # Un puerto efímero por sesión para no interrumpir el uso del catálogo.
        def ciclo(accion):
            def prueba():
                c.web.HOST="127.0.0.1:"+str(servidor.server_port)
                c.web.ORIGEN="http://"+c.web.HOST
                accion()
            with c.web.Laboratorio() as servidor:
                c.preparar(servidor)
                hilo=threading.Thread(target=servidor.serve_forever,kwargs={"poll_interval":0.1},daemon=True)
                hilo.start()
                try:
                    verificar("Bucle local",servidor.server_address[0]=="127.0.0.1")
                    prueba()
                finally:
                    servidor.shutdown()
                    hilo.join()
        ciclo(inicial)
        ciclo(reiniciada)
