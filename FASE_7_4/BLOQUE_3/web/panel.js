"use strict";
const id = nombre => document.getElementById(nombre);
const enlaces = [...document.querySelectorAll("nav button")];
const moneda = new Intl.NumberFormat("es-ES", {style:"currency",currency:"EUR"});
const entero = new Intl.NumberFormat("es-ES",{useGrouping:"always"});
const definiciones = {
  total_ventas: ["Total de ventas", "Suma de los importes medidos del periodo."],
  ventas_por_periodo: ["Ventas por periodo", "Un registro por mes. Las ventas sin importe cuentan como filas."],
  nulos: ["Nulos", "Ausencias por columna en las 10.000 ventas."],
  huerfanas: ["Claves huérfanas", "Clientes informados que no figuran en el catálogo."],
  conciliacion: ["Conciliación", "Importe medido menos referencia del mes, con precisión de un céntimo."]
};
const titulos = {
  periodo:"Periodo", filas:"Ventas", importes_medidos:"Importes medidos", ventas_centimos:"Ventas medidas",
  cliente_id:"Cliente", ventas_huerfanas:"Ventas huérfanas", columna:"Columna", nulos:"Nulos",
  referencia_centimos:"Referencia", diferencia_centimos:"Diferencia", estado:"Estado"
};
const textos = {venta_id:"ID de venta",fecha:"Fecha",cliente_id:"ID de cliente",
  importe_centimos:"Importe",descuadre:"Descuadre",conciliado:"Conciliado",incompleto:"Incompleto",sin_datos:"Sin datos"};
let actual = "total_ventas";
let datos = null;
let ocupado = false;
function nodo(etiqueta, contenido, clase) {
  const x = document.createElement(etiqueta);
  x.textContent = contenido;
  if (clase) x.className = clase;
  return x;
}
function valor(campo, v) {
  if (v === null) return "Sin dato";
  if (campo.endsWith("_centimos"))
    return (campo === "diferencia_centimos" && v > 0 ? "+" : "") + moneda.format(v / 100);
  if (typeof v === "number") return entero.format(v);
  return Object.hasOwn(textos, v) ? textos[v] : v;
}
function avisar(mensaje, error = false) {
  id("aviso").textContent = mensaje;
  id("aviso").classList.toggle("error",error);
}
function habilitar() {
  id("motor").disabled = ocupado;
  id("origen").disabled = ocupado || id("motor").value === "sqlite";
  id("ejecutar").disabled = ocupado;
  id("descargar").disabled = id("guardar").disabled = ocupado || !datos;
  id("resultado").setAttribute("aria-busy", String(ocupado));
}
function dibujar() {
  const [titulo, descripcion] = definiciones[actual];
  id("titulo").textContent = titulo;
  id("detalle").textContent = descripcion;
  for (const b of enlaces) {
    if (b.value === actual) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  }
  const tabla = id("tabla");
  tabla.replaceChildren();
  id("nota").textContent = "";
  id("kpis").hidden = !datos;
  if (!datos) {
    id("nota").textContent = "El catálogo admite las cinco consultas predefinidas.";
    id("huella").textContent = "Lote sintético · Solo lectura";
    return;
  }
  const t = datos.tablas;
  const [filas, medidos, ventas] = t.total_ventas.filas[0];
  const nulos = t.nulos.filas.reduce((a,f)=>a+f[1],0);
  const fuera = t.huerfanas.filas.reduce((a,f)=>a+f[1],0);
  const [periodo,,,,,delta,estado] = t.conciliacion.filas[0];
  const indicadores = [
    ["Ventas",entero.format(filas), entero.format(medidos)+" importes medidos",""],
    ["Ventas medidas",valor("ventas_centimos",ventas),"Suma de importes conocidos","mint"],
    ["Valores nulos",entero.format(nulos),entero.format(fuera)+" venta con clave huérfana","amber"],
    ["Diferencia del KPI",valor("diferencia_centimos",delta),periodo+" · "+valor("estado",estado),"red"]
  ];
  id("kpis").replaceChildren(...indicadores.map(([etiqueta,numero,pie,color])=>{
    const bloque = document.createElement("article");
    bloque.className = "kpi";
    bloque.append(nodo("span",etiqueta),nodo("strong",numero,color),nodo("small",pie));
    return bloque;
  }));
  const {columnas,filas:registros} = t[actual];
  const rejilla = document.createElement("table");
  rejilla.setAttribute("aria-label",titulo);
  const cabecera = rejilla.createTHead().insertRow();
  const cuerpo = rejilla.createTBody();
  columnas.forEach((c,i)=>{
    const th=nodo("th",titulos[c]);
    th.scope="col";
    if(typeof registros[0][i]==="number") th.className="num";
    cabecera.append(th);
  });
  for (const fila of registros) {
    const tr=cuerpo.insertRow();
    fila.forEach((celda,i)=>{
      const c=columnas[i], td=nodo("td",valor(c,celda));
      td.dataset.titulo=titulos[c];
      if(typeof celda==="number") td.classList.add("num");
      if(c==="diferencia_centimos"||c==="estado") td.classList.add("red");
      if((c==="nulos"||c==="ventas_huerfanas")&&celda>0) td.classList.add("amber");
      tr.append(td);
    });
  }
  tabla.append(rejilla);
  id("nota").textContent = {
    total_ventas:"Falta un importe en febrero. El total medido excluye ese valor desconocido.",
    ventas_por_periodo:"Febrero tiene un importe sin medir. Solo enero tiene referencia mensual.",
    nulos:"Se cuentan celdas vacías por columna. Un nulo no representa un cero.",
    huerfanas:"El cliente sin informar se contabiliza en Nulos y queda fuera de este control.",
    conciliacion:"Enero supera la referencia. Febrero carece de referencia y tiene un importe sin medir."
  }[actual];
  id("huella").textContent = "5 consultas verificadas · 28 celdas coincidentes · CSV con importes en céntimos";
}
async function solicitar(ruta) {
  const headers = {"X-BI-Lab":"3"};
  if(datos) headers["X-BI-Lote"]=datos.lote;
  const resp=await fetch(ruta,{method:"POST",headers,cache:"no-store",credentials:"omit"});
  if(!resp.ok) throw new Error(resp.status===409 ? "El resultado caducó. Ejecuta de nuevo." :
    resp.status===504 ? "Tiempo agotado. El proceso se ha detenido." :
    "No se pudo validar la operación. Revisa el origen y los recursos del PC.");
  return resp;
}
function invalidar() {
  datos=null;
  const sqlite = id("motor").value==="sqlite";
  if(sqlite) id("origen").value="csv";
  habilitar();
  dibujar();
  avisar(sqlite ? "SQLite trabaja en memoria con CSV. Pulsa Ejecutar." : "Nueva selección. Pulsa Ejecutar para actualizar los resultados.");
}
id("motor").addEventListener("change",invalidar);
id("origen").addEventListener("change",invalidar);
for(const boton of enlaces) boton.addEventListener("click",()=>{
  actual=boton.value;
  dibujar();
});
id("controles").addEventListener("submit",async e=>{
  e.preventDefault();
  if(ocupado) return;
  ocupado=true;
  datos=null;
  habilitar();
  dibujar();
  avisar("Ejecutando las cinco consultas sobre el mismo lote…");
  try{
    const tipo=id("motor").value+"-"+id("origen").value;
    const resp=await solicitar("/ejecutar/"+tipo);
    datos=await resp.json();
    dibujar();
    const nombre=id("motor").value==="sqlite" ? "SQLite" : "DuckDB";
    avisar(nombre+" "+datos.version+" · "+id("origen").value.toUpperCase()+" · "+datos.duracion+" ms en el PC · "+datos.pico_mib.toLocaleString("es-ES")+" MiB de pico residente");
  }catch(err){
    datos=null;
    dibujar();
    avisar(err.message==="Failed to fetch" ? "Comprueba la conexión local con el equipo Windows." : err.message,true);
  }finally{ocupado=false;habilitar()}
});
async function exportar(loteCompleto){
  if(ocupado||!datos)return;
  ocupado=true;
  habilitar();
  try{
    if(loteCompleto){
      await solicitar("/guardar");
      avisar("Cinco CSV verificados en la carpeta de evidencias del PC.");
    }else{
      const nombre=actual;
      const resp=await solicitar("/csv/"+nombre);
      const url=URL.createObjectURL(await resp.blob());
      const a=document.createElement("a");
      a.download="BI74B3-"+nombre+".csv";
      a.href=url;
      a.click();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
      avisar("Descarga solicitada: "+a.download);
    }
  }catch(err){avisar(err.message,true)}
  finally{ocupado=false;habilitar()}
}
id("guardar").addEventListener("click",()=>exportar(true));
id("descargar").addEventListener("click",()=>exportar(false));
dibujar();
