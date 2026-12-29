"use strict";
(() => {
  const E = globalThis.ETL;
  const $ = id => document.getElementById(id);
  const uno = new Intl.NumberFormat("es-ES", { useGrouping: "always" });
  const dec = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 2, minimumFractionDigits: 2 });
  const reloj = new Intl.DateTimeFormat("es-ES", { timeZone: "Europe/Madrid", dateStyle: "short", timeStyle: "short" });
  const fechaLarga = new Intl.DateTimeFormat("es-ES", { timeZone: "Europe/Madrid", dateStyle: "medium", timeStyle: "short" });
  const color = { correcto: "good", advertencia: "warn", fallido: "bad",
    interrumpido: "other", en_ejecucion: "active", pendiente: "pending" };
  const badgeColor = { correcto: "s-ok", advertencia: "s-warn", fallido: "s-fail",
    interrumpido: "s-other", en_ejecucion: "s-run", pendiente: "s-other" };
  const nombres = {
    overview: ["Monitor ETL", "Estado, calidad y excepciones de los procesos"],
    runs: ["Ejecuciones", "Historial de intentos y reejecuciones"],
    quality: ["Calidad de datos", "Controles, cobertura y conciliación"],
    incidents: ["Incidencias", "Revisión por gravedad y antigüedad"],
    sources: ["Fuentes y frescura", "Último estado disponible por fuente, proceso y dispositivo"]
  };
  const causa = { medida: "Medida", ausente: "Medición no disponible", incompleta: "Cobertura incompleta",
    no_comparable: "Poblaciones no comparables", no_aplica: "No aplica" };
  const gravedades = { bloqueante: "Alta · Bloqueante", advertencia: "Media · Advertencia", informativa: "Informativa" };
  const mensajes = { version: "La versión del informe no es compatible.", json: "El archivo no contiene JSON válido.",
    contrato: "El informe contiene campos, valores o recuentos ajenos al contrato v1.",
    duplicado: "El archivo repite un identificador o un campo.",
    conflicto: "Un informe nuevo contradice una ejecución ya importada. Se conservó la vista anterior.",
    tamano: "La selección supera 32 MiB o los límites de informes y ejecuciones.", lectura: "No se pudo leer el archivo.",
    ambito: "Los datos sintéticos y los operativos se consultan en sesiones distintas. Recarga para abrir la otra selección." };
  const formatos = { local: "Windows local", portatil: "Instantánea exportada", importado: "Archivo importado", demo: "Datos sintéticos" };
  const n = x => x == null ? "—" : uno.format(x);
  const pct = x => {
    if (x == null) return "—";
    const [entera, fraccion] = x.replace("-", "").split(".");
    return `${x.startsWith("-") ? "−" : ""}${n(BigInt(entera))},${fraccion} %`;
  };
  const hora = x => x ? reloj.format(new Date(x)) : "—";
  const dur = x => x == null ? "—" : new Intl.NumberFormat("es-ES", { maximumFractionDigits: 3 }).format(x / 1000) + " s";
  const proc = r => E.procesos[r.proceso_id];
  const disp = id => id ? (aliases.get(id) || id.slice(0, 8)) : "—";
  const el = (tag, cls, texto) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (texto != null) node.textContent = texto;
    return node;
  };
  const boton = (txt, cls, fn) => {
    const b = el("button", cls, txt);
    b.type = "button";
    b.addEventListener("click", fn);
    return b;
  };
  const opcion = (v, texto) => { const p = el("option", "", texto); p.value = v; return p; };
  const badge = estado => el("span", "badge " + badgeColor[estado], "● " + E.etiquetas[estado]);
  function mensaje(texto, error = false) {
    const p = $("mensaje"); p.hidden = !texto; p.textContent = texto; p.className = error ? "aviso error" : "aviso";
  }
  function tarjeta(titulo, valor, nota, acento = "") {
    const c = el("article", "card metric");
    c.append(el("p", "label", titulo), el("p", "num " + acento, valor), el("small", "", nota));
    return c;
  }
  function cuadricula(...items) { const g = el("div", "grid4"); g.append(...items); return g; }
  function panel(titulo, nota, cuerpo, accion = null) {
    const c = el("article", "card");
    const head = el("div", "cardhead"), texto = el("div");
    texto.append(el("h2", "", titulo), el("small", "", nota));
    head.append(texto);
    if (accion) head.append(accion);
    c.append(head, cuerpo);
    return c;
  }
  function tabla(columnas, filas, vacio = "No hay resultados para estos filtros.") {
    const cont = el("div", "tablewrap");
    if (!filas.length) { cont.append(el("p", "empty", vacio)); return cont; }
    cont.tabIndex = 0; cont.setAttribute("role", "region"); cont.setAttribute("aria-label", "Tabla con desplazamiento");
    const t = el("table"), th = el("thead"), tr = el("tr"), body = el("tbody");
    columnas.forEach(c => { const h = el("th", "", c); h.scope = "col"; tr.append(h); });
    th.append(tr);
    filas.forEach(datos => {
      const fila = el("tr");
      datos.forEach(d => {
        const c = el("td");
        if (d instanceof Node) c.append(d);
        else c.textContent = d ?? "—";
        fila.append(c);
      });
      body.append(fila);
    });
    t.append(th, body); cont.append(t); return cont;
  }
  function dl(pares) {
    const d = el("dl");
    pares.forEach(([k, v]) => {
      const campo = el("dd");
      if (v instanceof Node) campo.append(v);
      else campo.textContent = v ?? "—";
      d.append(el("dt", "", k), campo);
    });
    return d;
  }
  let inicial, modelo, estado, vista = "overview", pagina = {};
  const aliases = new Map(), index = new Map(), diasCache = new Map();
  let filtradas = [], importaciones = 0, cargaImportacion = 0;
  let q = "", orden = "reciente", filaPagina = 25, limiteDato = "", limiteCierre = "";
  const idsFiltro = ["dispositivo", "proceso", "estado"];
  const filtro = () => {
    const periodo = $("periodo").value, hoy = E.diaMadrid(estado.capturado_utc);
    const desde = periodo === "all" ? "" : periodo === "custom" ? $("desde").value : E.sumarDia(hoy, 1 - Number(periodo));
    const hasta = periodo === "all" ? "" : periodo === "custom" ? $("hasta").value : hoy;
    return { desde, hasta, dispositivo: $("dispositivo").value, proceso: $("proceso").value, estado: $("estado").value };
  };
  function popularSelect(id, valores, primera) {
    const s = $(id), anterior = s.value;
    s.replaceChildren(opcion("", primera), ...valores.map(([v, t]) => opcion(v, t)));
    if (Array.from(s.options).some(o => o.value === anterior)) s.value = anterior;
  }
  function contexto() {
    const fuentes = [...new Set([estado.dispositivo_id, ...modelo.runs.map(r => r.dispositivo_id)].filter(Boolean))].sort();
    const faseF = estado.sintetica && modelo.runs.some(r => r.proceso_id === "secure_f");
    $("modo").textContent = formatos[estado.modo] +
      (faseF ? " · Ejecución real con datos sintéticos" :
        estado.sintetica && estado.modo !== "demo" ? " · Datos sintéticos" : "");
    $("modo").classList.toggle("etiqueta-actual", estado.modo === "local");
    $("modo-lateral").textContent = formatos[estado.modo];
    $("origen-lateral").textContent = estado.sintetica ? "Historial de demostración" : "Métricas agregadas";
    $("corte").textContent = (estado.modo === "importado" ? "Generado " : "Corte ") +
      fechaLarga.format(new Date(estado.capturado_utc)) +
      (estado.importado_utc ? " · Importado " + hora(estado.importado_utc) : "");
    $("dispositivos").textContent = fuentes.length ? "Origen " + fuentes.map(disp).slice(0, 4).join(" · ") +
      (fuentes.length > 4 ? ` · +${fuentes.length - 4}` : "") : "Sin origen configurado";
    $("pie").textContent = estado.modo === "local" ? "Ejecuta el lanzador con «actualizar» y recarga esta pestaña para renovar el corte."
      : estado.modo === "importado" ? `${importaciones} informe(s) en memoria · Recargar restablece la vista inicial.`
        : "Consulta local de la instantánea. Los filtros se aplican al corte mostrado.";
    popularSelect("dispositivo", fuentes.map(id => [id, disp(id)]), "Todos");
    popularSelect("proceso", Object.entries(E.procesos), "Todos");
    popularSelect("estado", Object.entries(E.etiquetas), "Todos");
  }
  function cambiar(destino, foco = false) {
    vista = destino;
    document.querySelectorAll("nav button").forEach(b => {
      if (b.dataset.view === vista) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    });
    $("page-title").textContent = nombres[vista][0];
    $("page-sub").textContent = nombres[vista][1];
    render();
    if (foco) $("page-title").focus();
  }
  function paginar(clave, registros, limite, construir) {
    const caja = el("div");
    const max = Math.max(1, Math.ceil(registros.length / limite));
    const p = Math.min(pagina[clave] || 1, max);
    caja.append(construir(registros.slice((p - 1) * limite, p * limite)));
    if (max > 1) {
      const barra = el("div", "paginacion");
      const activar = n => { pagina[clave] = n; render(); document.querySelector(".paginacion button:not(:disabled)")?.focus(); };
      const ant = boton("Anterior", "btn", () => activar(p - 1)), sig = boton("Siguiente", "btn", () => activar(p + 1));
      ant.disabled = p === 1; sig.disabled = p === max;
      barra.append(el("small", "", `Página ${p} de ${max} · ${n(registros.length)} filas`), ant, sig);
      caja.append(barra);
    }
    return caja;
  }
  const recencia = (a, b) => (E.observada(b) || "").localeCompare(E.observada(a) || "") ||
    a.ejecucion_id.localeCompare(b.ejecucion_id);
  function detalle(r) {
    $("detalle-titulo").textContent = proc(r) + " · " + E.etiquetas[r.estado];
    const base = dl([
      ["Ejecución", r.ejecucion_id], ["Dispositivo", r.dispositivo_id], ["Origen", r.origen_ref],
      ["Proceso y etapa", `${r.proceso_version} · ${r.etapa}`], ["Lote", r.lote_id], ["Intento", n(r.intento)],
      ["Reejecución de", r.reejecucion_de && index.has(r.reejecucion_de)
        ? boton(r.reejecucion_de, "link", () => detalle(index.get(r.reejecucion_de))) : r.reejecucion_de],
      ["Inicio", hora(r.inicio_utc)], ["Fin observado", hora(r.fin_utc)], ["Resolución registrada", hora(r.resuelto_utc)],
      ["Última actividad", hora(r.ultima_actividad_utc)], ["Duración", dur(r.duracion_ms)],
      ["Leídos / aceptados / rechazados", [r.registros.leidos, r.registros.aceptados, r.registros.rechazados].map(n).join(" / ")],
      ["Controles superados / fallidos / no evaluados", [r.controles.superados, r.controles.fallidos, r.controles.no_evaluados].map(n).join(" / ")],
      ["Incidencias registradas", n(r.incidencia_total)]
    ]);
    const medidas = tabla(["Métrica", "Ámbito", "Valor", "Base", "Tasa", "Cobertura"], r.metricas.map(m => [
      E.magnitudes[m.metrica_id][1], m.ambito_id, m.valor == null ? "—" : `${n(m.valor)} ${m.unidad}`,
      n(m.denominador), m.filas_por_segundo != null ? `${dec.format(Number(m.filas_por_segundo))} filas/s` : pct(m.porcentaje),
      causa[m.calidad_medicion]
    ]), "No hay observaciones persistidas para este intento.");
    $("detalle-cuerpo").replaceChildren(base, el("h3", "detalle-bloque", "Métricas"), medidas);
    if (!$("detalle").open) $("detalle").showModal();
  }
  const linkRun = (r, texto = proc(r)) => boton(texto, "link", () => detalle(r));
  function ultimas(rs, extensa = false) {
    return tabla(extensa
      ? ["Proceso / ejecución", "Dispositivo", "Inicio", "Fin observado", "Estado", "Duración", "Leídos", "Aceptados", "Rechazados", "Incidencias"]
      : ["Proceso", "Dispositivo", "Inicio", "Estado", "Leídos", "Duración"],
    rs.map(r => extensa ? [
      linkRun(r, `${proc(r)} · ${r.ejecucion_id.slice(0, 8)}`), disp(r.dispositivo_id), hora(r.inicio_utc),
      hora(r.fin_utc), badge(r.estado), dur(r.duracion_ms), n(r.registros.leidos), n(r.registros.aceptados),
      n(r.registros.rechazados), n(r.incidencia_total)
    ] : [linkRun(r), disp(r.dispositivo_id), hora(r.inicio_utc), badge(r.estado), n(r.registros.leidos), dur(r.duracion_ms)]));
  }
  function gruposDia(rs, f) {
    const grupos = new Map();
    for (const r of rs) {
      const marca = E.fechaEje(r);
      if (!marca) continue;
      if (!diasCache.has(marca)) diasCache.set(marca, E.diaMadrid(marca));
      const dia = diasCache.get(marca);
      if (!grupos.has(dia)) grupos.set(dia, Object.fromEntries(E.estados.map(e => [e, 0])));
      grupos.get(dia)[r.estado]++;
    }
    const dias = [...grupos.keys()].sort(), desde = f.desde || dias[0], hasta = f.hasta || dias.at(-1);
    if (!desde || !hasta || desde > hasta) return [];
    const amplitud = Math.round((Date.parse(hasta) - Date.parse(desde)) / 86400000) + 1;
    const ancho = Math.ceil(amplitud / 30), cantidad = Math.ceil(amplitud / ancho);
    const barras = Array.from({ length: cantidad }, (_, i) => ({
      inicio: E.sumarDia(desde, i * ancho), fin: E.sumarDia(desde, Math.min(amplitud - 1, (i + 1) * ancho - 1)),
      cuenta: Object.fromEntries(E.estados.map(e => [e, 0]))
    }));
    for (const [dia, cuenta] of grupos) {
      const i = Math.floor((Date.parse(dia) - Date.parse(desde)) / (86400000 * ancho));
      if (barras[i]) E.estados.forEach(e => { barras[i].cuenta[e] += cuenta[e]; });
    }
    return barras;
  }
  const diaBreve = d => d.slice(8, 10) + "/" + d.slice(5, 7);
  function tendencia(rs, f) {
    if (!rs.length) return el("p", "empty", "Sin ejecuciones en este periodo.");
    const caja = el("div", "pad");
    const leyenda = el("div", "legend");
    E.estados.forEach(e => { const item = el("span"); item.append(el("i", "key " + color[e]), document.createTextNode(E.etiquetas[e])); leyenda.append(item); });
    const datos = gruposDia(rs, f);
    const total = b => Object.values(b.cuenta).reduce((a, x) => a + x, 0);
    const max = 4 * Math.ceil(Math.max(1, ...datos.map(total)) / 4);
    const graf = el("div", "chartwrap"), eje = el("div", "axis"), plot = el("div", "plot");
    graf.setAttribute("role", "group"); graf.setAttribute("aria-label", "Ejecuciones agrupadas por fecha de resolución o registro");
    [max, max * .75, max * .5, max * .25, 0].forEach(t => eje.append(el("span", "", n(t))));
    for (const b of datos) {
      const col = el("div", "barcol"), stack = el("div", "stack");
      const intervalo = b.inicio === b.fin ? diaBreve(b.inicio) : `${diaBreve(b.inicio)}–${diaBreve(b.fin)}`;
      const info = E.estados.map(e => `${E.etiquetas[e]} ${b.cuenta[e]}`).join(", ");
      col.title = `${intervalo} · ${info}`;
      col.setAttribute("aria-label", col.title); col.setAttribute("role", "img");
      const segmentos = el("div", "segmentos");
      segmentos.append(el("span", "bar-total", total(b) > 0 ? n(total(b)) : ""));
      [...E.estados].reverse().forEach(e => {
        if (b.cuenta[e]) { const seg = el("div", "segment " + color[e]); seg.style.height = `${100 * b.cuenta[e] / max}%`; segmentos.append(seg); }
      });
      stack.append(segmentos);
      col.append(stack, el("span", "xlab", datos.length > 14 && datos.indexOf(b) % 3 ? "" : diaBreve(b.inicio)));
      plot.append(col);
    }
    graf.append(eje, plot);
    const accesible = el("details", "datos-grafico"); accesible.append(el("summary", "", "Ver recuentos del gráfico"));
    accesible.append(tabla(["Fecha o periodo", ...E.estados.map(e => E.etiquetas[e])],
      datos.map(b => [b.inicio === b.fin ? diaBreve(b.inicio) : `${diaBreve(b.inicio)}–${diaBreve(b.fin)}`,
        ...E.estados.map(e => n(b.cuenta[e]))])));
    caja.append(leyenda, graf, accesible); return caja;
  }
  function listaIncidencias(rs) {
    return rs.flatMap(r => r.incidencias.map(i => ({ ...i, r })))
      .sort((a, b) => E.severidades.indexOf(a.gravedad) - E.severidades.indexOf(b.gravedad) ||
        (E.fechaEje(a.r) || "").localeCompare(E.fechaEje(b.r) || "") ||
        a.r.ejecucion_id.localeCompare(b.r.ejecucion_id));
  }
  function previaIncidencias(inc) {
    const lista = el("div", "issue-list pad");
    if (!inc.length) lista.append(el("p", "empty", "Sin incidencias registradas en esta selección."));
    inc.slice(0, 3).forEach(i => {
      const b = boton("", "issue", () => detalle(i.r));
      const linea = el("span", "line");
      linea.append(el("strong", "", `${E.reglas[i.regla_id]} · ${proc(i.r)}`),
        el("small", "", `${gravedades[i.gravedad]} · ${disp(i.r.dispositivo_id)} · ${n(i.cantidad)} emisiones`));
      b.append(el("span", "severity " + (i.gravedad === "bloqueante" ? "bad" : "warn")), linea,
        el("span", "arrow", "›")); lista.append(b);
    });
    return lista;
  }
  function resumen(rs, f) {
    const m = E.indicadores(rs);
    const tasa = E.decimalExacto(m.correctas, m.cerradas);
    const kpis = cuadricula(
      tarjeta("Ejecuciones", n(m.total), `${n(m.cerradas)} cerradas · ${n(m.abiertas)} activas o pendientes`),
      tarjeta("Cierres correctos", pct(tasa), `${n(m.correctas)} de ${n(m.cerradas)} cierres`, "mint"),
      tarjeta("Registros aceptados", n(m.aceptadas.n), m.aceptadas.cobertura
        ? `${n(m.leidos.n)} leídos con cobertura · ${n(m.aceptadas.cobertura)}/${n(rs.length)} intentos`
        : "Sin aceptación medida por el productor", "mint"),
      tarjeta("Incidencias registradas", n(m.incidencias.n), `${n(m.altasDisponibles ? m.altas : null)} conocidas de gravedad alta · ${n(m.incidencias.cobertura)}/${n(rs.length)} medidos`, "amber")
    );
    const dos = el("div", "row2");
    dos.append(panel("Ejecuciones por día", "Estados del periodo · fecha de resolución o registro", tendencia(rs, f)),
      panel("Atención requerida", "Incidencias prioritarias", previaIncidencias(listaIncidencias(rs)),
        boton("Ver todas", "link", () => cambiar("incidents", true))));
    return [kpis, dos, panel("Últimas ejecuciones", "Ordenadas por inicio o fecha de registro",
      ultimas([...rs].sort(recencia).slice(0, 5)), boton("Ver historial", "link", () => cambiar("runs", true)))];
  }
  function ejecuciones(rs) {
    const herramientas = el("div", "herramientas");
    const buscador = el("input"); buscador.id = "buscar-ejecuciones"; buscador.type = "search"; buscador.placeholder = "ID, lote, proceso o dispositivo";
    buscador.setAttribute("aria-label", "Buscar ejecuciones"); buscador.value = q;
    buscador.addEventListener("input", () => { q = buscador.value; pagina.runs = 1; dibujar(); });
    const criterio = el("select"); criterio.id = "orden-ejecuciones"; criterio.setAttribute("aria-label", "Orden de ejecuciones");
    [["reciente", "Más recientes"], ["antigua", "Más antiguas"], ["duracion", "Mayor duración"], ["proceso", "Proceso"]]
      .forEach(([v, t]) => criterio.append(opcion(v, t)));
    criterio.value = orden;
    criterio.addEventListener("change", () => { orden = criterio.value; pagina.runs = 1; dibujar(); });
    const limites = el("select"); limites.id = "filas-por-pagina"; limites.setAttribute("aria-label", "Filas por página");
    [10, 25, 50].forEach(v => limites.append(opcion(String(v), `${v} por página`)));
    limites.value = filaPagina;
    limites.addEventListener("change", () => { filaPagina = Number(limites.value); pagina.runs = 1; dibujar(); });
    herramientas.append(buscador, criterio, limites);
    const resultados = el("div");
    function dibujar() {
      const texto = q.trim().toLocaleLowerCase("es");
      const vistas = rs.filter(r => !texto || [r.ejecucion_id, r.lote_id, proc(r), r.dispositivo_id, disp(r.dispositivo_id)]
        .join(" ").toLocaleLowerCase("es").includes(texto));
      vistas.sort(orden === "antigua" ? (a, b) => recencia(b, a) : orden === "proceso"
        ? (a, b) => proc(a).localeCompare(proc(b)) || recencia(a, b) : orden === "duracion"
          ? (a, b) => (b.duracion_ms ?? -1) - (a.duracion_ms ?? -1) || recencia(a, b) : recencia);
      resultados.replaceChildren(paginar("runs", vistas, filaPagina, x => ultimas(x, true)));
    }
    dibujar();
    const cuerpo = el("div"); cuerpo.append(herramientas, resultados);
    return [panel("Historial de intentos", "El ID identifica un intento. Abre una fila para consultar su lote y la reejecución.", cuerpo)];
  }
  function gruposAceptacion(rs) {
    const grupos = new Map();
    for (const r of rs.filter(x => x.registros.aceptados !== null && x.registros.rechazados !== null)) {
      const k = [r.dispositivo_id, r.proceso_id, r.etapa, r.origen_ref, r.serie_id || r.ejecucion_id].join(":");
      if (!grupos.has(k)) grupos.set(k, []);
      grupos.get(k).push(r);
    }
    const agregadas = [];
    for (const grupo of grupos.values()) {
      const porLote = new Map();
      for (const r of grupo) {
        if (!porLote.has(r.lote_id) || porLote.get(r.lote_id).intento < r.intento) porLote.set(r.lote_id, r);
      }
      const lotes = [...porLote.values()].sort((a, b) => (a.ventana_inicio_utc || "").localeCompare(b.ventana_inicio_utc || ""));
      const comparable = lotes.every((r, i) => r.serie_id && r.ventana_inicio_utc &&
        r.ventana_fin_utc && (!i || lotes[i - 1].ventana_fin_utc <= r.ventana_inicio_utc));
      for (const cohorte of comparable ? [lotes] : lotes.map(x => [x])) {
        const a = E.sumar(cohorte.map(r => r.registros.aceptados)).n;
        const b = E.sumar(cohorte.map(r => r.registros.rechazados)).n;
        agregadas.push({ r: cohorte[0], a, base: a + b, cobertura: cohorte.length, comparable });
      }
    }
    return agregadas;
  }
  function calidad(rs) {
    const medidos = rs.filter(r => r.controles.superados !== null && r.controles.fallidos !== null);
    const superados = E.sumar(medidos.map(r => r.controles.superados));
    const fallidos = E.sumar(medidos.map(r => r.controles.fallidos));
    const rechazados = E.sumar(rs.map(r => r.registros.rechazados));
    const leidos = E.sumar(rs.map(r => r.registros.leidos));
    const controlesTotal = superados.n === null ? null : superados.n + fallidos.n;
    const kpis = cuadricula(
      tarjeta("Registros leídos", n(leidos.n), `${n(leidos.cobertura)}/${n(rs.length)} intentos medidos`),
      tarjeta("Rechazados", n(rechazados.n), `${n(rechazados.cobertura)}/${n(rs.length)} intentos medidos`, "amber"),
      tarjeta("Controles superados", pct(E.decimalExacto(superados.n, controlesTotal)),
        `${n(superados.n)} / ${n(controlesTotal)} evaluados · ${n(medidos.length)}/${n(rs.length)} intentos`, "mint"),
      tarjeta("Controles fallidos", n(fallidos.n), "Suma de controles evaluados. Las poblaciones de datos conservan su propio grano.")
    );
    const tasas = gruposAceptacion(rs);
    const reconc = rs.flatMap(r => ["conciliacion_diferencia", "variacion_volumen"].flatMap(id => {
      const m = E.metric(r, id, id === "variacion_volumen" ? "ejecucion" : "entrada");
      return m ? [{ r, m }] : [];
    })).sort((a, b) => recencia(a.r, b.r));
    const controles = rs.flatMap(r => ["nulos", "excedentes_duplicados", "filas_mal_formadas", "referencias_huerfanas", "valores_invalidos"]
      .map(id => ({ r, id, m: E.metric(r, id) }))).sort((a, b) => recencia(a.r, b.r));
    const sumarTipo = new Map();
    for (const i of listaIncidencias(rs)) sumarTipo.set(i.regla_id, (sumarTipo.get(i.regla_id) || 0n) + BigInt(i.cantidad));
    const tipos = [...sumarTipo].sort((a, b) => a[1] === b[1] ? a[0].localeCompare(b[0]) : a[1] > b[1] ? -1 : 1);
    return [kpis, panel("Tasa de aceptación por proceso", "Aceptados / (aceptados + rechazados). Último intento medido por lote en la selección. Ventanas distintas se muestran por separado.",
      paginar("tasas", tasas, 15, xx => tabla(["Proceso", "Dispositivo", "Alcance", "Aceptados", "Evaluables", "Tasa"],
        xx.map(y => [linkRun(y.r), disp(y.r.dispositivo_id), y.comparable ? `${n(y.cobertura)} lote(s) de la misma serie` : "Un intento", n(y.a), n(y.base), pct(E.decimalExacto(y.a, y.base))]),
        "— Sin aceptación y rechazo simultáneamente medidos."))),
      panel("Conciliación y variación histórica", "Se muestran los contrastes emitidos por el motor. Cada variación usa su serie y base originales.",
        paginar("reconc", reconc, 15, xx => tabla(["Ejecución", "Contraste", "Cierre", "Diferencia", "Base", "Variación", "Cobertura"],
          xx.map(({ r, m }) => [linkRun(r), E.magnitudes[m.metrica_id][1], hora(r.resuelto_utc), n(m.valor), n(m.denominador), pct(m.porcentaje), causa[m.calidad_medicion]])))),
      panel("Estructura, nulos, duplicados e integridad referencial", "Métricas por intento. Los recuentos de celdas, claves y registros se presentan en sus propias unidades.",
        paginar("calidad", controles, 20, xx => tabla(["Ejecución", "Métrica", "Valor", "Denominador", "Tasa", "Cobertura"],
          xx.map(({ r, id, m }) => [linkRun(r), E.magnitudes[id][1], m?.valor == null ? "—" : `${n(m.valor)} ${m.unidad}`,
            n(m?.denominador), pct(m?.porcentaje), m ? causa[m.calidad_medicion] : "No informado por el adaptador"])))),
      panel("Distribución de incidencias", "Emisiones por código de regla, con el grano original del motor.",
        tabla(["Tipo", "Emisiones conocidas"], tipos.map(([id, cantidad]) => [E.reglas[id], n(cantidad)])))];
  }
  function incidencias(rs) {
    const lista = listaIncidencias(rs), m = E.indicadores(rs);
    const severidadTotal = sev => lista.filter(i => i.gravedad === sev).reduce((a, i) => a + BigInt(i.cantidad), 0n);
    const kpis = cuadricula(tarjeta("Incidencias registradas", n(m.incidencias.n), `${n(m.incidencias.cobertura)} intentos con total medido`),
      tarjeta("Gravedad alta", n(m.altasDisponibles ? severidadTotal("bloqueante") : null), "Emisiones bloqueantes conocidas", "amber"),
      tarjeta("Gravedad media", n(m.altasDisponibles ? severidadTotal("advertencia") : null), "Advertencias conocidas"),
      tarjeta("Ejecuciones afectadas", n(new Set(lista.map(i => i.r.ejecucion_id)).size), "Identificadores únicos con incidencias informadas"));
    return [kpis, panel("Detalle de incidencias", "Ordenadas por gravedad y fecha, con los grupos más antiguos primero.",
      paginar("incidencias", lista, 25, xx => tabla(["Referencia", "Tipo", "Gravedad", "Proceso", "Dispositivo", "Resolución", "Emisiones"],
        xx.map(i => [linkRun(i.r, `${i.r.ejecucion_id.slice(0, 8)} · ${i.regla_id}`), E.reglas[i.regla_id],
          gravedades[i.gravedad], proc(i.r), disp(i.r.dispositivo_id), hora(i.r.resuelto_utc), n(i.cantidad)]),
        "— El productor no informa incidencias para esta selección.")))];
  }
  function fuentes(rs) {
    const grupos = new Map();
    for (const r of [...rs].sort(recencia)) {
      const k = [r.dispositivo_id, r.proceso_id, r.origen_ref].join(":");
      if (!grupos.has(k)) grupos.set(k, []);
      grupos.get(k).push(r);
    }
    const opciones = el("div", "herramientas");
    function umbral(id, txt, valor, fn) {
      const label = el("label", "field", txt), input = el("input");
      input.id = id; input.type = "number"; input.min = 0; input.max = 87600; input.step = "any"; input.value = valor;
      input.placeholder = "Sin umbral"; label.append(input);
      input.addEventListener("change", () => { fn(input.validity.valid ? input.value : ""); render(); });
      return label;
    }
    opciones.append(umbral("umbral-antiguedad", "Alerta de antigüedad del dato (h)", limiteDato, x => { limiteDato = x; }),
      umbral("umbral-cierre", "Alerta desde cierre correcto (h)", limiteCierre, x => { limiteCierre = x; }));
    const segundos = (desde, hasta) => desde && hasta && hasta >= desde ? (Date.parse(hasta) - Date.parse(desde)) / 1000 : null;
    const horas = (seg, limite = "") => {
      if (seg === null) return "—";
      const h = seg / 3600;
      return `${dec.format(h)} h${limite !== "" && h > Number(limite) ? " · Umbral superado" : ""}`;
    };
    const listado = el("div", "source-grid");
    if (!grupos.size) listado.append(el("p", "empty", "— Sin fuentes para los filtros de dispositivo, proceso y estado."));
    for (const ejecs of grupos.values()) {
      const r = ejecs[0], porCierre = [...ejecs].sort((a, b) => (b.resuelto_utc || "").localeCompare(a.resuelto_utc || ""));
      const correcto = porCierre.find(x => x.estado === "correcto");
      const fresco = porCierre.find(x => E.metric(x, "antiguedad")?.valor != null);
      const c = el("article", "card sourceitem"), head = el("div", "head");
      head.append(linkRun(r, `${proc(r)} · ${disp(r.dispositivo_id)}`), badge(r.estado));
      c.append(head, dl([["Fuente", r.origen_ref], ["Último intento", hora(E.observada(r))],
        ["Último cierre correcto", hora(correcto?.fin_utc)], ["Última carga confirmada",
          r.proceso_id === "secure_f" ? "— · Conciliación local" : "— · Staging no acredita publicación"],
        ["Última medición de frescura", hora(fresco?.resuelto_utc)],
        ["Antigüedad del dato medida", horas(fresco ? E.metric(fresco, "antiguedad").valor : null, limiteDato)],
        ["Desde el cierre correcto al corte", horas(segundos(correcto?.fin_utc, estado.capturado_utc), limiteCierre)],
        ["Corte de la instantánea", hora(estado.capturado_utc)],
        ["Fecha de importación", hora(estado.importado_utc)],
        ["Antigüedad de la instantánea", horas(segundos(estado.capturado_utc, new Date().toISOString()))]]));
      listado.append(c);
    }
    return [panel("Configuración de umbrales", "Valores opcionales para esta sesión. El productor determina la frescura del dato.", opciones), listado];
  }
  function render() {
    const f = filtro();
    document.querySelectorAll(".fecha-campo").forEach(x => { x.hidden = $("periodo").value !== "custom"; });
    const valida = !f.desde || !f.hasta || f.desde <= f.hasta;
    filtradas = valida ? E.filtrar(modelo.runs, f) : [];
    const norte = f.desde && f.hasta ? `${diaBreve(f.desde)}–${diaBreve(f.hasta)}` : "Historial visible";
    $("alcance").textContent = (valida ? `${norte} · ${n(filtradas.length)} intentos` : "El inicio del intervalo supera su fin.") +
      (vista === "sources" ? " · Fuentes usa el último estado disponible sin filtro de periodo." : "") +
      (estado.parcial ? " · Selección parcial" : "");
    const contenido = vista === "overview" ? resumen(filtradas, f)
      : vista === "runs" ? ejecuciones(filtradas) : vista === "quality" ? calidad(filtradas)
        : vista === "incidents" ? incidencias(filtradas) : fuentes(E.filtrar(modelo.runs, { ...f, desde: "", hasta: "" }));
    $("content").replaceChildren(...contenido);
    if (!estado.configurada && estado.modo === "local" && !modelo.runs.length) {
      $("content").prepend(el("p", "aviso", "Historial sin configurar. Configura la ruta de Fase 7.1 desde el lanzador avanzado o importa un JSON v1."));
    }
  }
  function datosIniciales(datos) {
    E.forma(datos, ["panel_version", "modo", "capturado_utc", "reportes", "abiertas", "dispositivo_id",
      "parcial", "sintetica", "configurada"], ["alias_dispositivo"]);
    E.exigir(datos.panel_version === 1 && ["local", "portatil", "demo"].includes(datos.modo) &&
      E.fecha(datos.capturado_utc) && Array.isArray(datos.reportes) && datos.reportes.length <= 100 &&
      Array.isArray(datos.abiertas) && datos.abiertas.length <= 10000 &&
      [datos.parcial, datos.sintetica, datos.configurada].every(x => typeof x === "boolean") &&
      (datos.dispositivo_id === null || E.uuid(datos.dispositivo_id)));
    if (datos.alias_dispositivo && datos.sintetica) {
      for (const [id, alias] of Object.entries(datos.alias_dispositivo)) {
        E.exigir(E.uuid(id) && ["Windows (demo)", "Android (demo)", "Windows · ensayo F"].includes(alias));
        aliases.set(id, alias);
      }
    }
    return E.unir(datos.reportes.map(E.reporte), datos.abiertas);
  }
  function reiniciar() {
    $("periodo").value = "7";
    $("hasta").value = E.diaMadrid(estado.capturado_utc);
    $("desde").value = E.sumarDia($("hasta").value, -6);
    idsFiltro.forEach(id => { $(id).value = ""; });
    q = ""; orden = "reciente"; pagina = {};
  }
  function aplicar(datos, nuevo) {
    estado = datos; modelo = nuevo; index.clear(); diasCache.clear();
    modelo.runs.forEach(r => index.set(r.ejecucion_id, r));
    contexto(); reiniciar(); cambiar(vista);
  }

  function idNuevo() {
    if (typeof globalThis.crypto.randomUUID === "function") return globalThis.crypto.randomUUID();
    const a = globalThis.crypto.getRandomValues(new Uint8Array(16));
    a[6] = a[6] & 15 | 64; a[8] = a[8] & 63 | 128;
    return [...a].map((x, i) => ([4, 6, 8, 10].includes(i) ? "-" : "") + x.toString(16).padStart(2, "0")).join("");
  }
  const sello = () => new Date().toISOString().replace(/[:.]/g, "-");
  const cerrar = () => filtradas.filter(r => E.terminales.includes(r.estado));
  function piezas(estadoFiltro) {
    const grupos = new Map();
    for (const r of cerrar()) {
      if (!grupos.has(r.dispositivo_id)) grupos.set(r.dispositivo_id, []);
      grupos.get(r.dispositivo_id).push(r);
    }
    const desde = estadoFiltro.desde ? E.inicioDiaMadrid(estadoFiltro.desde) : "1970-01-01T00:00:00.000Z";
    const hasta = estadoFiltro.hasta ? E.inicioDiaMadrid(E.sumarDia(estadoFiltro.hasta, 1)) : "9999-12-31T23:59:59.999Z";
    const partes = [];
    for (const [id, grupo] of grupos) {
      for (let i = 0; i < grupo.length; i += 1000) {
        const ejecuciones = grupo.slice(i, i + 1000).map(({ dispositivo_id, registrado_utc, ...r }) => r);
        const conteo = Object.fromEntries(E.terminales.map(e => [e, ejecuciones.filter(r => r.estado === e).length]));
        partes.push({ schema_version: 1, informe_id: idNuevo(), dispositivo_id: id, generado_utc: new Date().toISOString(),
          ventana: { desde_utc: desde, hasta_utc: hasta, referencia: "resuelto_utc" },
          intentos_por_estado: conteo, ejecuciones });
      }
    }
    return partes;
  }
  function descargar(texto, tipo, nombre) {
    const url = URL.createObjectURL(new Blob([texto], { type: tipo }));
    const a = el("a"); a.href = url; a.download = nombre; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  }
  let paraExportar = [];
  function partesDispositivo() {
    const partes = paraExportar.filter(p => p.dispositivo_id === $("export-dispositivo").value);
    $("export-parte").replaceChildren(...partes.map((p, i) => opcion(p.informe_id, `${i + 1}/${partes.length} · ${n(p.ejecuciones.length)} cierres`)));
    $("guardar-json").disabled = !partes.length;
  }
  function htmlPortatil() {
    const copia = document.documentElement.cloneNode(true);
    for (const id of ["#content", "#detalle-cuerpo", "#detalle-titulo", "#mensaje", "#alcance"]) copia.querySelector(id).replaceChildren();
    copia.querySelectorAll("dialog").forEach(d => d.removeAttribute("open"));
    const datos = {
      panel_version: 1, modo: "portatil", capturado_utc: estado.capturado_utc, reportes: paraExportar, abiertas: [],
      dispositivo_id: estado.dispositivo_id, parcial: true, sintetica: estado.sintetica, configurada: true
    };
    if (estado.sintetica) datos.alias_dispositivo = Object.fromEntries(aliases);
    copia.querySelector("#instantanea").textContent = JSON.stringify(datos).replace(/[<>&]/g,
      c => ({ "<": "\\u003c", ">": "\\u003e", "&": "\\u0026" })[c]);
    descargar("<!doctype html>\n" + copia.outerHTML, "text/html;charset=utf-8", `ETL-portatil-parcial-${sello()}-${idNuevo()}.html`);
  }
  function celda(valor) {
    if (valor == null) return '""';
    const s = String(valor);
    const t = typeof valor === "string" && /^[\s]*[=+@\-]|^[\t\r\n]/.test(s) ? "'" + s : s;
    return '"' + t.replaceAll('"', '""') + '"';
  }
  function csvSeleccion() {
    const cabecera = ["alcance", "datos_sinteticos", "ejecucion_id", "dispositivo_id", "proceso_id", "origen_ref", "estado",
      "inicio_utc", "fin_utc", "resuelto_utc", "duracion_ms", "leidos", "aceptados", "rechazados", "incidencias", "intento", "reejecucion_de"];
    const filas = cerrar().map(r => ["parcial", estado.sintetica ? "sí" : "no",
      r.ejecucion_id, r.dispositivo_id, r.proceso_id, r.origen_ref, r.estado, r.inicio_utc, r.fin_utc,
      r.resuelto_utc, r.duracion_ms, r.registros.leidos, r.registros.aceptados, r.registros.rechazados,
      r.incidencia_total, r.intento, r.reejecucion_de]);
    descargar("\ufeff" + [cabecera, ...filas].map(r => r.map(celda).join(";")).join("\r\n") + "\r\n",
      "text/csv;charset=utf-8", `ETL-${estado.sintetica ? "demo-" : ""}parcial-${sello()}-${idNuevo()}.csv`);
  }
  async function importar(evento) {
    const archivos = Array.from(evento.target.files || []);
    evento.target.value = "";
    if (!archivos.length) return;
    const turno = ++cargaImportacion;
    const sintetica = $("import-datos-sinteticos").checked;
    try {
      E.exigir(archivos.length <= 100 && archivos.reduce((s, f) => s + f.size, 0) <= E.mxBytes, "tamano");
      const reportes = [];
      for (const archivo of archivos) {
        let texto;
        try { texto = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(await archivo.arrayBuffer()); }
        catch { throw new Error("lectura"); }
        reportes.push(E.reporte(E.parsear(texto)));
      }
      if (turno !== cargaImportacion) return;
      const anteriores = estado.modo === "importado" ? modelo.reportes : [];
      E.exigir(!anteriores.length || estado.sintetica === sintetica, "ambito");
      const nuevo = E.unir([...anteriores, ...reportes]);
      if (anteriores.length && nuevo.reportes.length === anteriores.length) {
        mensaje(`Importación repetida. Se conservan ${n(modelo.runs.length)} ejecuciones únicas.`);
        return;
      }
      const generado = nuevo.reportes.map(j => j.generado_utc).sort().at(-1);
      importaciones = nuevo.reportes.length;
      aliases.clear();
      aplicar({ modo: "importado", importado_utc: new Date().toISOString(), capturado_utc: generado, dispositivo_id: null, parcial: false,
        sintetica, configurada: true }, nuevo);
      mensaje(`${n(nuevo.runs.length)} ejecuciones únicas tras importar ${n(nuevo.reportes.length)} informes v1.`);
    } catch (e) {
      if (turno === cargaImportacion) mensaje(mensajes[e.message] || mensajes.contrato, true);
    }
  }
  try {
    inicial = E.parsear($("instantanea").textContent);
    const base = datosIniciales(inicial);
    document.querySelectorAll("nav button").forEach(b => b.addEventListener("click", () => cambiar(b.dataset.view, true)));
    document.querySelectorAll("[data-close]").forEach(b => b.addEventListener("click", () => $(b.dataset.close).close()));
    ["periodo", "desde", "hasta", ...idsFiltro].forEach(id => $(id).addEventListener("change", () => { pagina = {}; render(); }));
    $("restablecer").addEventListener("click", () => { reiniciar(); mensaje(""); render(); });
    $("importar").addEventListener("click", () => $("importacion").showModal());
    $("elegir-json").addEventListener("click", () => { $("importacion").close(); $("archivos").click(); });
    $("archivos").addEventListener("change", importar);
    $("exportar").addEventListener("click", () => {
      paraExportar = piezas(filtro());
      const ids = [...new Set(paraExportar.map(p => p.dispositivo_id))];
      $("export-dispositivo").replaceChildren(...ids.map(id => opcion(id, disp(id))));
      partesDispositivo();
      $("guardar-csv").disabled = !cerrar().length;
      $("export-nota").textContent = `${n(cerrar().length)} cierres en la selección.` +
        (estado.sintetica ? " Al importar este JSON, marca «Los informes contienen datos sintéticos»." : "");
      $("exportacion").showModal();
    });
    $("export-dispositivo").addEventListener("change", () => {
      partesDispositivo();
    });
    $("guardar-html").addEventListener("click", htmlPortatil);
    $("guardar-csv").addEventListener("click", csvSeleccion);
    $("guardar-json").addEventListener("click", () => {
      const p = paraExportar.find(j => j.informe_id === $("export-parte").value);
      if (!p) return;
      descargar(JSON.stringify(p, null, 2) + "\n", "application/json;charset=utf-8",
        `ETL-${estado.sintetica ? "demo-" : ""}parcial-${p.informe_id}.json`);
    });
    aplicar(inicial, base);
  } catch {
    mensaje("La instantánea local no es válida. Genera una nueva vista a partir del historial de Fase 7.1.", true);
  }
})();
