// Se carga después del panel validado y comparte sus controles y resultados.
if (id("catalogo")) {
  const panel = id("catalogo");
  const cuerpo = id("controles");
  const zona = nodo("div","");
  const aviso = nodo("p","","mensaje");
  aviso.setAttribute("role","status");
  const menu = nodo("div","","vistas");
  const formatos = ["csv","parquet"];
  const areas = {tablas:"Explorar tablas",guardadas:"Consultas guardadas"};
  let vista = location.pathname.slice(1);
  let cortes = {};
  let espera = false;
  let formato = "csv";
  let favoritas = {};
  let lectura = true;

  function boton(texto, accion) {
    const b = nodo("button",texto);
    b.type = "button";
    b.addEventListener("click", accion);
    return b;
  }
  function estado(texto, error=false) {
    aviso.textContent=texto;
    aviso.classList.toggle("error",error);
  }
  function bloquear(valor) {
    espera=valor;
    for(const b of panel.querySelectorAll("button,select")) b.disabled=valor;
  }
  function consultas(nombre, origen) {
    if(ocupado || espera) return;
    id("motor").value="duckdb";
    id("origen").value=origen;
    actual=nombre;
    invalidar();
    cuerpo.requestSubmit();
    cuerpo.scrollIntoView({block:"start"});
  }
  function tablas(resumen) {
    const opciones=nodo("div","","origenes");
    for(const fmt of formatos){
      const b=boton(fmt.toUpperCase(),()=>{formato=fmt;mostrar()});
      b.setAttribute("aria-pressed", String(formato===fmt));
      opciones.append(b);
    }
    zona.replaceChildren(opciones);
    estado("Comprobando las tres vistas en memoria…");
    return solicitar("/perfil/"+resumen).then(r=>r.json()).then(perfil=>{
      const grupo=nodo("div","","esquemas");
      for(const [nombre,info] of Object.entries(perfil.tablas)){
        const ficha=nodo("article","","card");
        ficha.append(nodo("h2",nombre),nodo("p",entero.format(info.filas)+(info.filas===1 ? " fila" : " filas")));
        for(const [columna,tipo] of Object.entries(info.columnas)){
          const linea=nodo("div","","campo");
          linea.append(nodo("span",columna),nodo("code",tipo));
          ficha.append(linea);
        }
        grupo.append(ficha);
      }
      const c=perfil.controles;
      zona.append(grupo,nodo("p","Ventas · ID duplicados: "+c.duplicados_venta_id+" · Filas duplicadas: "+c.duplicados_fila_completa+" · Fechas inválidas: "+c.fechas_invalidas));
      estado("DuckDB · "+resumen.toUpperCase()+" · Solo nombres, tipos y recuentos del lote sintético.");
    });
  }
  async function marcar(nombre,eleccion){
    if(espera)return;
    bloquear(true);
    try{
      favoritas=await (await solicitar("/favoritas/"+nombre+"/"+eleccion)).json();
      lista();
      estado(eleccion==="quitar" ? "Favorita retirada." : "Favorita guardada en el PC · "+eleccion.toUpperCase());
    }catch(e){estado(e.message,true)}
    finally{bloquear(false)}
  }
  function lista(){
    zona.replaceChildren();
    const claves=Object.keys(definiciones);
    const orden=claves.sort((a,b)=>Number(Object.hasOwn(favoritas,b))-Number(Object.hasOwn(favoritas,a)));
    for(const nombre of orden){
      const [titulo,descripcion]=definiciones[nombre];
      const linea=nodo("article","","ficha");
      const texto=nodo("div","");
      const activa=Object.hasOwn(favoritas,nombre);
      texto.append(nodo("h2",(activa?"★ ":"")+titulo),nodo("p",descripcion));
      const selector=nodo("select","");
      selector.setAttribute("aria-label","Formato de "+titulo);
      for(const fmt of formatos) selector.add(new Option(fmt.toUpperCase(),fmt));
      selector.value=favoritas[nombre] || "csv";
      const ejecutar=boton("Ejecutar",()=>consultas(nombre,selector.value));
      ejecutar.className="main";
      const guardar=boton("",()=>marcar(nombre,activa && favoritas[nombre]===selector.value ? "quitar":selector.value));
      function rotular(){
        guardar.textContent=!activa ? "Guardar favorita" : favoritas[nombre]===selector.value ? "Quitar favorita" : "Actualizar formato";
        guardar.setAttribute("aria-label",guardar.textContent+" · "+titulo);
        ejecutar.setAttribute("aria-label","Ejecutar "+titulo+" en "+selector.value.toUpperCase());
      }
      selector.addEventListener("change",rotular);
      rotular();
      linea.append(texto,selector,guardar,ejecutar);
      zona.append(linea);
    }
  }
  async function mostrar(){
    if(espera)return;
    zona.replaceChildren();
    for(const b of menu.children)b.setAttribute("aria-pressed",String(vista===b.value));
    id("motor").value="duckdb";
    invalidar();
    document.querySelector("h1").textContent=areas[vista];
    document.title=areas[vista]+" · DuckDB";
    bloquear(true);
    try{
      if(vista==="tablas"){
        await tablas(formato);
      }else{
        estado("Recuperando preferencias locales…");
        favoritas=await (await solicitar("/favoritas")).json();
        lista();
        estado("Las favoritas aparecen primero. Solo se guardan la consulta y el formato en el PC.");
      }
    }catch(e){estado("No se pudo validar el catálogo. Comprueba los recursos del PC y vuelve a pulsar la vista.",true)}
    finally{bloquear(false)}
  }
  for(const [clave,etiqueta] of Object.entries(areas)){
    const b=boton(etiqueta,()=>{if(!espera&&!ocupado){vista=clave;history.replaceState(null,"","/"+clave);mostrar()}});
    b.value=clave;
    menu.append(b);
  }
  panel.append(menu,aviso,zona);
  mostrar();
}
