"use strict";
(() => {
  const estados = ["correcto", "advertencia", "fallido", "interrumpido", "en_ejecucion", "pendiente"];
  const terminales = estados.slice(0, 4);
  const etiquetas = Object.fromEntries(estados.map((x, i) => [x,
    ["Correcto", "Advertencia", "Fallido", "Interrumpido", "En ejecución", "Pendiente"][i]]));
  const procesos = { csv_calidad: "Calidad CSV", secure_staging: "SECURE ETL · Staging",
    secure_f: "SECURE ETL · Fase F" };
  const contratos = {
    csv_calidad: ["2.2", "csv_local", "diagnostico"],
    secure_staging: ["D1-1", "secure_etl_sintetico", "staging"],
    secure_f: ["F-1", "secure_etl_f_sintetico", "conciliacion"]
  };
  const magnitudes = {
    filas_mal_formadas: ["filas", "Filas mal formadas"],
    nulos: ["celdas", "Nulos"], clave_incompleta: ["filas", "Claves incompletas"],
    grupos_duplicados: ["claves", "Grupos duplicados"],
    filas_en_grupos_duplicados: ["filas", "Filas en grupos duplicados"],
    excedentes_duplicados: ["filas", "Excedentes duplicados"],
    filas_rechazadas: ["filas", "Filas rechazadas"], filas_repetidas: ["filas", "Filas repetidas"],
    filas_obsoletas: ["filas", "Filas obsoletas"], filas_posteriores: ["filas", "Filas posteriores"],
    valores_invalidos: ["filas", "Valores inválidos"],
    referencias_huerfanas: ["filas", "Referencias huérfanas"],
    conciliacion_diferencia: ["filas", "Diferencia de conciliación"],
    controles_fallidos: ["controles", "Controles fallidos"], antiguedad: ["s", "Antigüedad del dato"],
    volumen_base: ["filas", "Volumen base comparable"], variacion_volumen: ["filas", "Variación de volumen"],
    rendimiento_extremo_a_extremo: ["filas", "Rendimiento extremo a extremo"]
  };
  const reglas = {
    estructura_csv: "Estructura CSV", nulos_csv: "Nulos", duplicados_csv: "Duplicados",
    entrada_invalida: "Entrada no disponible o inválida", entrada_cambiada: "Entrada modificada",
    limite_entrada: "Límite de entrada", limite_tiempo: "Tiempo agotado",
    adaptador_incompatible: "Adaptador incompatible", resumen_incompatible: "Resumen incompatible",
    hallazgo_etl: "Hallazgo del ETL", reenvio_sin_identidad: "Reenvío sin identidad comprobada",
    telemetria_ausente: "Medición no disponible", error_adaptador: "Error de procesamiento",
    C01: "Conciliación de recepción", C02: "Conciliación de facturación", C03: "Conciliación de deuda",
    C04: "Conciliación de cartera", C05: "Asignación de tesorería", C06: "Cierre diario", C07: "Importes sin asignar",
    C08: "Conciliación de inventario"
  };
  const mxEntradas = 10000;
  const mxBytes = 32 * 1024 * 1024;
  const clavesRegistro = ["leidos", "aceptados", "rechazados", "omitidos"];
  const clavesControl = ["superados", "fallidos", "no_evaluados", "no_aplica"];
  const tiempos = ["inicio_utc", "fin_utc", "resuelto_utc", "ultima_actividad_utc"];
  const opVentana = ["serie_id", "ventana_inicio_utc", "ventana_fin_utc"];
  const runCampos = ["ejecucion_id", "proceso_id", "proceso_version", "politica_version", "origen_ref",
    "etapa", "lote_id", "intento", "reejecucion_de", "estado", ...tiempos, "duracion_ms",
    "registros", "controles", "incidencia_total", "incidencias", "metricas"];
  const severidades = ["bloqueante", "advertencia", "informativa"];
  const own = (o, k) => Object.hasOwn(o, k);
  const exigir = (ok, codigo = "contrato") => { if (!ok) throw new Error(codigo); };
  function forma(obj, campos, opcionales = []) {
    exigir(obj && typeof obj === "object" && !Array.isArray(obj));
    const permitidas = new Set([...campos, ...opcionales]);
    exigir(campos.every(k => own(obj, k)) && Object.keys(obj).every(k => permitidas.has(k)));
  }
  const uuid = x => typeof x === "string" && /^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/.test(x);
  const numero = (x, signed = false) => Number.isSafeInteger(x) && (signed || x >= 0);
  const opcional = (x, fn) => x === null || fn(x);
  const fecha = x => typeof x === "string" && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(x)
    && Number.isFinite(Date.parse(x)) && new Date(x).toISOString() === x;
  const ambito = x => typeof x === "string" && /^(entrada|ejecucion|campo_(0[1-9]|1[0-6]))$/.test(x);
  const decimal = x => typeof x === "string" && /^-?(?:0|[1-9]\d{0,18})\.\d{2}$/.test(x);
  function parsear(texto) {
    exigir(typeof texto === "string" && texto.length <= mxBytes, "tamano");
    let resultado;
    try { resultado = JSON.parse(texto); } catch { throw new Error("json"); }
    let i = 0;
    const espacio = () => { while (/[ \n\t\r]/.test(texto.charAt(i)) && i < texto.length) i++; };
    function cadena() {
      const inicio = i++;
      while (texto.charAt(i) !== '"') {
        if (texto.charAt(i) === "\\") i++;
        i++;
      }
      i++;
      return texto.slice(inicio, i);
    }
    function recorrer(nivel) {
      exigir(nivel <= 12, "contrato");
      espacio();
      const token = texto[i];
      if (token === '"') { cadena(); return; }
      if (token !== "{" && token !== "[") {
        while (i < texto.length && !/[,}\]\s]/.test(texto[i])) i++;
        return;
      }
      const objeto = token === "{";
      const fin = objeto ? "}" : "]";
      const vistas = objeto ? new Set() : null;
      i++;
      espacio();
      while (texto[i] !== fin) {
        if (objeto) {
          const nombre = JSON.parse(cadena());
          exigir(!vistas.has(nombre), "duplicado");
          vistas.add(nombre);
          espacio(); i++;
        }
        recorrer(nivel + 1);
        espacio();
        if (texto[i] === ",") { i++; espacio(); }
      }
      i++;
    }
    recorrer(0);
    return resultado;
  }
  function decimalExacto(n, d, multiplicador = 100) {
    if (n === null || d === null || BigInt(d) === 0n) return null;
    const numerador = BigInt(n);
    const base = BigInt(d);
    const escalado = ((numerador < 0n ? -numerador : numerador) * BigInt(100 * multiplicador) * 2n + base) / (base * 2n);
    return `${numerador < 0n ? "-" : ""}${escalado / 100n}.${String(escalado % 100n).padStart(2, "0")}`;
  }
  function corrida(r, abierta = false) {
    forma(r, runCampos, opVentana);
    exigir(uuid(r.ejecucion_id) && uuid(r.lote_id) && opcional(r.reejecucion_de, uuid) &&
      numero(r.intento) && r.intento > 0 && (r.intento === 1) === (r.reejecucion_de === null) &&
      r.reejecucion_de !== r.ejecucion_id);
    exigir(own(contratos, r.proceso_id) &&
      [r.proceso_version, r.origen_ref, r.etapa].every((v, i) => v === contratos[r.proceso_id][i]) &&
      r.politica_version === "1");
    exigir((abierta ? estados.slice(4) : terminales).includes(r.estado));
    exigir(tiempos.every(k => opcional(r[k], fecha)) && opcional(r.duracion_ms, numero));
    if (abierta) {
      exigir(r.fin_utc === null && r.resuelto_utc === null && r.duracion_ms === null &&
        (r.estado === "pendiente") === (r.inicio_utc === null));
    } else {
      exigir(r.inicio_utc !== null && r.resuelto_utc !== null &&
        (r.estado === "interrumpido" || r.fin_utc !== null) &&
        (r.fin_utc !== null || r.duracion_ms === null));
    }
    const [serie, desde, hasta] = opVentana.map(k => r[k] ?? null);
    exigir(opcional(serie, uuid) && opcional(desde, fecha) && opcional(hasta, fecha) &&
      (desde === null) === (hasta === null) && (desde === null ? serie === null : desde < hasta));
    forma(r.registros, clavesRegistro);
    forma(r.controles, clavesControl);
    exigir([...Object.values(r.registros), ...Object.values(r.controles), r.incidencia_total]
      .every(x => opcional(x, numero)));
    const { leidos, aceptados, rechazados, omitidos } = r.registros;
    const cifras = [aceptados, rechazados, omitidos];
    const suma = cifras.reduce((a, x) => a + BigInt(x ?? 0), 0n);
    exigir(leidos === null || (suma <= BigInt(leidos) &&
      (cifras.includes(null) || suma === BigInt(leidos))));

    exigir(Array.isArray(r.incidencias) && r.incidencias.length <= 60 &&
      Array.isArray(r.metricas) && r.metricas.length <= 80);
    const inc = new Set();
    let total = 0n;
    for (const x of r.incidencias) {
      forma(x, ["regla_id", "ambito_id", "gravedad", "cantidad"]);
      exigir(own(reglas, x.regla_id) && ambito(x.ambito_id) && severidades.includes(x.gravedad) &&
        numero(x.cantidad) && x.cantidad > 0);
      const k = [x.regla_id, x.ambito_id, x.gravedad].join(":");
      exigir(!inc.has(k), "duplicado"); inc.add(k);
      total += BigInt(x.cantidad);
    }
    exigir(r.incidencia_total === null || total === BigInt(r.incidencia_total));
    const met = new Set();
    const porcentuales = ["filas_mal_formadas", "nulos", "clave_incompleta", "filas_en_grupos_duplicados",
      "excedentes_duplicados", "filas_rechazadas", "valores_invalidos", "referencias_huerfanas",
      "controles_fallidos", "variacion_volumen"];
    for (const m of r.metricas) {
      forma(m, ["metrica_id", "ambito_id", "unidad", "valor", "denominador", "calidad_medicion",
        "formula_version", "ventana_id", "porcentaje"], ["filas_por_segundo"]);
      const signed = ["conciliacion_diferencia", "variacion_volumen"].includes(m.metrica_id);
      exigir(own(magnitudes, m.metrica_id) && m.unidad === magnitudes[m.metrica_id][0] &&
        ambito(m.ambito_id) && m.formula_version === "1" && m.ventana_id === "lote_actual" &&
        opcional(m.denominador, numero) && opcional(m.porcentaje, decimal));
      exigir(m.calidad_medicion === "medida" ? numero(m.valor, signed)
        : ["ausente", "incompleta", "no_comparable", "no_aplica"].includes(m.calidad_medicion) &&
          m.valor === null && m.denominador === null);
      exigir(m.porcentaje === (porcentuales.includes(m.metrica_id) ? decimalExacto(m.valor, m.denominador) : null));
      if (m.metrica_id === "variacion_volumen" && m.valor !== null) exigir(serie && desde && hasta);
      if (own(m, "filas_por_segundo")) {
        exigir(m.metrica_id === "rendimiento_extremo_a_extremo" &&
          m.filas_por_segundo === decimalExacto(m.valor, m.denominador, 1000));
      }
      const clave = [m.metrica_id, m.ambito_id, m.ventana_id].join(":");
      exigir(!met.has(clave), "duplicado"); met.add(clave);
    }
    const orden = campos => (a, b) => campos.map(k => a[k]).join(":").localeCompare(campos.map(k => b[k]).join(":"));
    return { ...r, serie_id: serie, ventana_inicio_utc: desde, ventana_fin_utc: hasta,
      incidencias: [...r.incidencias].sort(orden(["regla_id", "ambito_id", "gravedad"])),
      metricas: [...r.metricas].sort(orden(["metrica_id", "ambito_id", "ventana_id"])) };
  }
  function reporte(j) {
    exigir(j && j.schema_version === 1, "version");
    forma(j, ["schema_version", "informe_id", "dispositivo_id", "generado_utc", "ventana",
      "intentos_por_estado", "ejecuciones"]);
    exigir(uuid(j.informe_id) && uuid(j.dispositivo_id) && fecha(j.generado_utc));
    forma(j.ventana, ["desde_utc", "hasta_utc", "referencia"]);
    exigir(fecha(j.ventana.desde_utc) && fecha(j.ventana.hasta_utc) &&
      j.ventana.desde_utc < j.ventana.hasta_utc && j.ventana.referencia === "resuelto_utc");
    forma(j.intentos_por_estado, terminales);
    exigir(Array.isArray(j.ejecuciones) && j.ejecuciones.length <= 1000, "tamano");
    const ids = new Set();
    const cuenta = Object.fromEntries(terminales.map(e => [e, 0]));
    const ejecuciones = j.ejecuciones.map(raw => {
      const r = corrida(raw);
      exigir(!ids.has(r.ejecucion_id), "duplicado"); ids.add(r.ejecucion_id);
      exigir(r.resuelto_utc >= j.ventana.desde_utc && r.resuelto_utc < j.ventana.hasta_utc);
      cuenta[r.estado]++;
      return r;
    });
    exigir(terminales.every(k => cuenta[k] === j.intentos_por_estado[k]));
    return { ...j, ejecuciones: ejecuciones.sort((a, b) => a.ejecucion_id.localeCompare(b.ejecucion_id)) };
  }
  function canonico(x) {
    if (x === null || typeof x !== "object") return JSON.stringify(x);
    if (Array.isArray(x)) return "[" + x.map(canonico).join(",") + "]";
    return "{" + Object.keys(x).sort().map(k => JSON.stringify(k) + ":" + canonico(x[k])).join(",") + "}";
  }
  function unir(reportes, abiertas = []) {
    const porRun = new Map(), porInforme = new Map();
    let referencias = 0;
    for (const j of reportes) {
      if (porInforme.has(j.informe_id)) {
        exigir(canonico(j) === canonico(porInforme.get(j.informe_id)), "conflicto");
        continue;
      }
      exigir(porInforme.size < 100, "tamano");
      referencias += j.ejecuciones.length;
      exigir(referencias <= 2 * mxEntradas, "tamano");
      porInforme.set(j.informe_id, j);
      for (const r of j.ejecuciones) {
        const run = { ...r, dispositivo_id: j.dispositivo_id };
        const anterior = porRun.get(run.ejecucion_id);
        if (anterior) exigir(canonico(run) === canonico(anterior), "conflicto");
        else porRun.set(run.ejecucion_id, run);
      }
    }
    for (const a of abiertas) {
      forma(a, ["dispositivo_id", "registrado_utc", "ejecucion"]);
      exigir(uuid(a.dispositivo_id) && fecha(a.registrado_utc));
      const run = { ...corrida(a.ejecucion, true), dispositivo_id: a.dispositivo_id, registrado_utc: a.registrado_utc };
      exigir(!porRun.has(run.ejecucion_id), "duplicado"); porRun.set(run.ejecucion_id, run);
    }
    exigir(porRun.size <= mxEntradas, "tamano");
    return { reportes: [...porInforme.values()], runs: [...porRun.values()] };
  }

  const fechaMadrid = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Madrid",
    year: "numeric", month: "2-digit", day: "2-digit" });
  const relojMadrid = new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Madrid", hourCycle: "h23",
    year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" });
  function diaMadrid(timestamp) {
    if (!timestamp) return null;
    const p = Object.fromEntries(fechaMadrid.formatToParts(new Date(timestamp)).map(x => [x.type, x.value]));
    return `${p.year.padStart(4, "0")}-${p.month}-${p.day}`;
  }
  function sumarDia(dia, n) {
    return new Date(Date.parse(dia + "T00:00:00.000Z") + n * 86400000).toISOString().slice(0, 10);
  }
  function inicioDiaMadrid(dia) {
    const destino = Date.parse(dia + "T00:00:00.000Z");
    let utcMs = destino;
    for (let i = 0; i < 3; i++) {
      const p = Object.fromEntries(relojMadrid.formatToParts(utcMs).map(x => [x.type, x.value]));
      const equivale = Date.parse(`${p.year.padStart(4, "0")}-${p.month}-${p.day}T${p.hour}:${p.minute}:${p.second}.000Z`);
      utcMs += destino - equivale;
    }
    return new Date(utcMs).toISOString();
  }
  const fechaEje = r => r.resuelto_utc || r.registrado_utc || r.inicio_utc || null;
  const observada = r => r.inicio_utc || r.registrado_utc || r.resuelto_utc || null;
  function filtrar(runs, f) {
    const desde = f.desde ? inicioDiaMadrid(f.desde) : null;
    const hasta = f.hasta ? inicioDiaMadrid(sumarDia(f.hasta, 1)) : null;
    return runs.filter(r => {
      const t = fechaEje(r);
      return (!desde || (t && t >= desde)) && (!hasta || (t && t < hasta)) &&
        (!f.dispositivo || r.dispositivo_id === f.dispositivo) &&
        (!f.proceso || r.proceso_id === f.proceso) && (!f.estado || r.estado === f.estado);
    });
  }
  function sumar(valores) {
    const medida = valores.filter(x => x !== null);
    return { n: medida.length ? medida.reduce((a, x) => a + BigInt(x), 0n) : null, cobertura: medida.length };
  }
  const metric = (r, id, scope = "entrada") => r.metricas.find(m => m.metrica_id === id && m.ambito_id === scope) || null;
  function indicadores(runs) {
    const cerradas = runs.filter(r => terminales.includes(r.estado));
    const pares = runs.filter(r => r.registros.aceptados !== null && r.registros.rechazados !== null);
    const aceptadas = sumar(runs.map(r => r.registros.aceptados));
    const incidencias = sumar(runs.map(r => r.incidencia_total));
    const todas = runs.flatMap(r => r.incidencias);
    const altas = todas.filter(i => i.gravedad === "bloqueante").reduce((n, i) => n + BigInt(i.cantidad), 0n);
    return { total: runs.length, cerradas: cerradas.length, abiertas: runs.length - cerradas.length,
      correctas: cerradas.filter(r => r.estado === "correcto").length, aceptadas, incidencias,
      leidos: sumar(runs.filter(r => r.registros.aceptados !== null).map(r => r.registros.leidos)), altas,
      pares: pares.length, altasDisponibles: Boolean(todas.length || incidencias.cobertura) };
  }
  globalThis.ETL = { estados, terminales, etiquetas, procesos, reglas, magnitudes, severidades, mxBytes,
    exigir, parsear, reporte, unir, fecha, uuid, forma, diaMadrid, sumarDia, inicioDiaMadrid, fechaEje,
    observada, filtrar, sumar, metric, indicadores, decimalExacto };
})();
