# Utilidades comunes a todas las pruebas de la app. TODO se hace por la interfaz de verdad
# (clics y teclado), como lo haría la usuaria: la app está dentro de una función cerrada y no
# expone nada por dentro, y así la prueba comprueba lo mismo que ella ve.
import urllib.request
from playwright.sync_api import sync_playwright

def reiniciar():
    """Deja la base de mentira en blanco: cada prueba empieza como el primer día."""
    r = urllib.request.Request("http://127.0.0.1:9870/__reset", method="DELETE")
    urllib.request.urlopen(r, timeout=5).read()

URL = "http://127.0.0.1:8871/index_test.html"
# La copia con el bloque de la mañana ENCENDIDO (ver preparar.sh). En la app ese bloque está
# apagado; sus pruebas corren contra esta copia para que siga comprobado por si se reactiva.
URL_MANANA = "http://127.0.0.1:8871/index_test_manana.html"
CHROMIUM = "/opt/pw-browsers/chromium"

def abrir(pw, headless=True):
    nav = pw.chromium.launch(executable_path=CHROMIUM, headless=headless, args=["--no-sandbox"])
    ctx = nav.new_context(accept_downloads=True, viewport={"width":1400,"height":950})
    errores = []
    pag = ctx.new_page()
    pag.on("pageerror", lambda e: errores.append("pageerror: " + str(e)))
    pag.on("console", lambda m: errores.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
    return nav, ctx, pag, errores

def entrar(pag, correo="prueba@gmail.com", clave="123456", limpio=True, url=None):
    if limpio: reiniciar()
    pag.goto(url or URL, wait_until="domcontentloaded")
    entrar_en(pag, correo, clave)
    pag.wait_for_timeout(700)

def entrar_en(pag, correo="prueba@gmail.com", clave="123456"):
    """La página de inicio (04-11-2026): la primera vez en el computador pide correo y clave; después
    solo tiene el botón Entrar; la ventana flotante entra sola. Esto sirve para los tres casos."""
    pag.wait_for_function("""()=>{
      const d=document.getElementById('authDialog'); if(!d) return false;
      const vis=(id)=>{const e=document.getElementById(id); return !!(e && e.offsetParent);};
      if(d.open && (vis('loginEmail') || vis('inicioEntrarBtn'))) return true;
      const u=document.getElementById('userLabel');
      return !d.open && u && u.textContent && u.textContent!=='Iniciar sesión';
    }""", timeout=20000)
    if pag.locator("#inicioEntrarBtn:visible").count():
        pag.click("#inicioEntrarBtn")
    elif pag.locator("#loginEmail:visible").count():
        pag.fill("#loginEmail", correo)
        pag.fill("#loginPassword", clave)
        pag.click("#loginBtn")
    pag.wait_for_selector("#authDialog", state="hidden", timeout=20000)

def importar(pag, bloque):
    # Importar vive en su propia ventana (se abre con el botón del encabezado), igual que para ella.
    pag.click("#abrirImportarBtn")
    pag.wait_for_selector("#importDialog[open]", timeout=10000)
    pag.evaluate("""(b)=>{
      const acc=document.getElementById('paso1Accordion'); if(acc) acc.open=true;
      const t=document.getElementById('bulkPaste'); t.value=b;
      t.dispatchEvent(new Event('input',{bubbles:true}));
    }""", bloque)
    pag.click("#importBtn")
    pag.wait_for_timeout(700)
    if pag.locator("#importReportDialog[open]").count():
        pag.click("#importReportCerrar")
        pag.wait_for_timeout(300)
    if pag.locator("#importDialog[open]").count():
        pag.click("#importDialogClose")
        pag.wait_for_timeout(300)

def ir_a(pag, radicado):
    """Selecciona un radicado haciendo clic en su fila de la cola, como la usuaria."""
    pag.evaluate("""()=>{
      const b=document.querySelector('#filterTabs button[data-filter="all"]'); if(b) b.click();
    }""")
    pag.wait_for_timeout(200)
    fila = pag.locator('#queuePanel .queue-item', has_text=radicado).first
    fila.click()
    cerrar_alerta(pag)
    pag.wait_for_timeout(300)

def cargar_sheet_manana(pag, ruta):
    """Carga el .xlsx del día como lo haría ella: por la ventana de «Cargar sheet del día»."""
    pag.click("#manArchivoBtn")
    pag.wait_for_selector("#manCargaDialog[open]", timeout=10000)
    pag.set_input_files("#manFile", ruta)
    pag.wait_for_timeout(2500)
    if pag.locator("#manCargaDialog[open]").count():
        pag.click("#manCargaClose"); pag.wait_for_timeout(400)

def abrir_listas(pag):
    """Abre la ventana de las dos listas que se entregan."""
    if not pag.locator("#manListasDialog[open]").count():
        pag.click("#manDescargarBtn"); pag.wait_for_timeout(600)

def cerrar_listas(pag):
    if pag.locator("#manListasDialog[open]").count():
        pag.click("#manListasClose"); pag.wait_for_timeout(300)

def ir_a_compacto(pag, radicado, vueltas=20):
    """En la ventana flotante la cola no se ve: se navega con "Siguiente", como ahí mismo.
    Si el filtro dejó la ventana vacía, primero se usa la salida ("Ver todos los radicados")."""
    if pag.locator("#captureEmptyVerTodos").count() and pag.locator("#captureEmptyVerTodos").is_visible():
        pag.click("#captureEmptyVerTodos"); pag.wait_for_timeout(600); cerrar_alerta(pag)
    for _ in range(vueltas):
        if radicado in pag.locator("#cc_radicadoLabel").inner_text(): return True
        # hacia adelante mientras se pueda; al llegar al final, hacia atrás. Es exactamente lo
        # que puede hacer una persona en esa ventana: no hay cola ni buscador.
        boton = "#cc_next" if not pag.locator("#cc_next").is_disabled() else "#cc_prev"
        if pag.locator(boton).is_disabled(): break
        antes = pag.locator("#cc_radicadoLabel").inner_text()
        pag.click(boton); pag.wait_for_timeout(350); confirmar_nombre(pag); cerrar_alerta(pag)
        # Desde el 04-11-2026 «Siguiente» no deja atrás un radicado trabajado y PENDIENTE: para
        # seguir sin terminarlo está «Dejar pendiente y seguir», como lo haría ella.
        if boton == "#cc_next" and pag.locator("#cc_radicadoLabel").inner_text() == antes \
           and pag.locator("#faltasDejarPendiente:visible").count():
            pag.click("#faltasDejarPendiente"); pag.wait_for_timeout(450); confirmar_nombre(pag)
    return radicado in pag.locator("#cc_radicadoLabel").inner_text()

def pegar_tira(pag, tira):
    pag.evaluate("""(t)=>{
      const el=document.getElementById('cc_comparendo');
      el.value=t; el.dispatchEvent(new Event('input',{bubbles:true}));
    }""", tira)
    pag.wait_for_timeout(250)

def escribir(pag, sel, valor):
    pag.fill(sel, valor)
    pag.dispatch_event(sel, "input")
    pag.wait_for_timeout(120)

def confirmar_nombre(pag):
    """La pregunta de "¿es la misma persona?" no es lo que se está probando aquí: se responde que sí."""
    if pag.locator("#nombreMismatchDialog[open]").count():
        pag.click("#nombreMismatchYes")
        pag.wait_for_timeout(300)

def avanzar(pag):
    """Guardar y siguiente, pasando por los diálogos que no son el objeto de la prueba."""
    confirmar_nombre(pag)
    pag.click("#cc_saveNext")
    pag.wait_for_timeout(500)
    confirmar_nombre(pag)
    pag.wait_for_timeout(400)

def cerrar_alerta(pag):
    """Cierra el aviso inmediato sin 'corregir' ni 'confirmar': lo más neutro posible."""
    if pag.locator("#alertaInmediataDialog[open]").count():
        pag.evaluate("()=>document.getElementById('alertaInmediataDialog').close()")
        pag.wait_for_timeout(200)

def chips(pag):
    return [c.strip() for c in pag.locator("#ccInsights .insight-chip").all_inner_texts()]

def desglose(pag):
    """Los campos separados de la tira, como los muestra la app."""
    pag.evaluate("()=>{const d=document.querySelector('.breakdown-details'); if(d) d.open=true;}")
    out = {}
    for it in pag.locator("#cc_breakdown .bd-item").all():
        k = it.locator(".k").inner_text().strip()
        v = it.locator(".v").inner_text().strip()
        out[k] = v
    return out

def faltas(pag):
    """Lo que la caja PENDIENTE dice que falta para dejar el radicado LISTO (04-11-2026)."""
    if not pag.locator("#avisoImperativas:visible:not(.listo)").count(): return []
    return [t.strip() for t in pag.locator("#avisoImperativas li").all_inner_texts()]

def esta_listo(pag):
    return pag.locator("#avisoImperativas.listo:visible").count() > 0

def avisos_alerta(pag):
    """Lo que la app dice que está mal en el radicado abierto. Desde el 04-11-2026 ya no hay aviso
    emergente al avanzar: lo dice la caja PENDIENTE. Se leen los dos sitios para que las pruebas
    viejas sigan exigiendo que el problema SE DIGA, esté donde esté."""
    out = []
    if pag.locator("#alertaInmediataDialog[open]").count():
        out += [t.strip() for t in pag.locator("#alertaInmediataLista .alerta-item").all_inner_texts()]
    return out + faltas(pag)

def descargar(pag, boton="#descargarMasivaBtn", ruta=None, espera=8000):
    """Pulsa descargar y guarda el archivo. Devuelve la ruta, o None si la app NO lo dejó salir."""
    try:
        with pag.expect_download(timeout=espera) as dl:
            pag.click(boton)
        if ruta is None:
            import os, tempfile
            ruta = os.path.join(tempfile.mkdtemp(), dl.value.suggested_filename)
        dl.value.save_as(ruta)
        return ruta
    except Exception:
        return None

def toast(pag):
    t = pag.locator("#toast")
    return t.inner_text() if t.count() else ""


def abrir_reglas(pag):
    """El catálogo de reglas ya no tiene botón a la vista (04-11-2026: las reglas quedan fijas), pero
    sigue en la app y las pruebas lo siguen leyendo para comprobar que ninguna regla se perdió."""
    pag.evaluate("()=>document.getElementById('reglasBtn').click()")
    pag.wait_for_timeout(300)


# 07-12-2026: la masiva ya no se frena. Si hay algo que mirar (PENDIENTES, sin clasificar, dos
# semanas...), al descargar sale el aviso #avisoSemanasDialog y ella elige. Estas tres ayudas son
# para las pruebas que antes esperaban el bloqueo: comprueban el aviso y lo cierran con «Volver».
def aviso_masiva(pag):
    return pag.evaluate("()=>{const d=document.getElementById('avisoSemanasDialog'); return !!(d && d.open);}")

def texto_aviso(pag):
    return pag.locator("#avisoSemanasDetalle").inner_text() if aviso_masiva(pag) else ""

def cerrar_aviso(pag):
    if aviso_masiva(pag):
        pag.click("#avisoSemanasVolver"); pag.wait_for_timeout(300)
