# LA MASIVA SALE AUNQUE QUEDEN RADICADOS PENDIENTES (07-12-2026).
#
# Decisión de ella el 07-12-2026 en la tarjeta "¿La masiva también debe descargarse aunque queden
# radicados PENDIENTES?": "Sí, descargar y avisar". Desde el rediseño del 04-11 un solo PENDIENTE
# frenaba la descarga (frenoDeEntrega) y la red final (revisarArchivoMasiva) también frenaba si una
# fila traía, por ejemplo, un correo inválido.
#
# REGLA NUEVA: nada frena la masiva. Antes de descargar sale un aviso propio de la app (no uno del
# navegador) con:
#   · los PENDIENTES que van en la masiva y qué le falta a cada uno,
#   · los que NO van porque están sin clasificar (nunca se quedan fuera callados),
#   · y los botones "Descargar igual", "Ir al primer pendiente" y "Volver sin descargar".
# "Descargar igual" descarga con lo que haya; los pendientes siguen marcados PENDIENTE en la lista.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import base as B, openpyxl
T="\t"
TIRA=T.join(["11001000000046855268","C02","19/04/2025","19/04/2025","No","CAMARAS SALVAVIDAS","VIGENTE",
  "","","","CEDULA DE CIUDADANIA","1886999","PERSONA 1","ABC123"])
LISTO   = "202670000000401"   # completo
SIN_RES = "202670000000402"   # T14 sin resolución → PENDIENTE, va en la masiva
MAL_MAIL= "202670000000403"   # T14 con correo con espacio → PENDIENTE y la red final lo marcaría
SIN_CLAS= "202670000000404"   # importado y sin tocar: sin clasificar → no va en la masiva
BLOQUE = "\n".join([
  LISTO   +"\t20/11/2026\t30/11/2026\tPERSONA UNO",
  SIN_RES +"\t20/11/2026\t01/12/2026\tPERSONA DOS",
  MAL_MAIL+"\t20/11/2026\t02/12/2026\tPERSONA TRES",
  SIN_CLAS+"\t20/11/2026\t03/12/2026\tPERSONA CUATRO",
])
fallos=[]
def ok(c,m):
    print(("  OK  " if c else "  FALLA  ")+m)
    if not c: fallos.append(m)
def lista_guardada(pag):
    return pag.evaluate("""()=>{
      const k = Object.keys(localStorage).find(x=>x.indexOf('radicados_semanales_v2::')===0);
      return JSON.parse(localStorage.getItem(k)).map(r=>[r.radicado, r.fechaAsignacion, r.id, r.formato||'', r.res||'', r.direccion||'']);
    }""")
def dialogo_visible(pag):
    return pag.evaluate("()=>{const d=document.getElementById('avisoSemanasDialog'); return !!(d && d.open);}")
def trabajar(pag, rad, i, res, correo):
    B.ir_a(pag,rad); B.pegar_tira(pag,TIRA.replace("46855268","4685540"+str(i)))
    B.escribir(pag,"#cc_formato","T14"); B.escribir(pag,"#cc_direccion",correo)
    B.escribir(pag,"#cc_res",res); B.escribir(pag,"#cc_fechaRes","26/07/2024")
    pag.click("#cc_save"); pag.wait_for_timeout(450); B.confirmar_nombre(pag); B.cerrar_alerta(pag)

with sync_playwright() as pw:
    nav,ctx,pag,err=B.abrir(pw)
    B.entrar(pag); B.importar(pag,BLOQUE)
    trabajar(pag, LISTO, 1, "1369101", "uno@gmail.com")
    trabajar(pag, SIN_RES, 2, "", "dos@gmail.com")
    trabajar(pag, MAL_MAIL, 3, "1369103", "pedro perez@gmail.com")
    pag.wait_for_timeout(700)
    antes = lista_guardada(pag)
    badge = pag.locator("#masivaListaBadge").inner_text()
    ok(badge.startswith("faltan 3"), "el botón dice que faltan 3 (dos pendientes y uno sin clasificar) → "+badge)

    print("1) AL DESCARGAR SALE EL AVISO, NO UN BLOQUEO")
    ok(B.descargar(pag) is None, "no descarga sin que ella elija")
    ok(dialogo_visible(pag), "se abre el aviso propio de la app")
    det = pag.locator("#avisoSemanasDetalle").inner_text() if dialogo_visible(pag) else ""
    ok("PENDIENTE" in det.upper(), "dice que hay PENDIENTES → "+det[:140])
    ok(SIN_RES in det and MAL_MAIL in det, "nombra los dos pendientes que van en la masiva")
    ok(SIN_CLAS in det and "sin clasificar" in det.lower(), "y nombra el sin clasificar, que NO va")
    ok(LISTO not in det, "no nombra al que está LISTO")
    ok(pag.locator("#avisoIrPendiente").is_visible(), "ofrece ir al primer pendiente")
    ok(not pag.locator("#avisoSemanasUltima").is_visible(), "con una sola semana no ofrece elegir semana")

    print("2) 'DESCARGAR IGUAL' DESCARGA CON LO QUE HAY")
    ruta = None
    if dialogo_visible(pag):
        ok("igual" in pag.locator("#avisoSemanasTodos").inner_text().lower(), "el botón dice 'igual' → "+pag.locator("#avisoSemanasTodos").inner_text())
        ruta = B.descargar(pag, boton="#avisoSemanasTodos",
                           ruta=os.path.join(os.path.dirname(__file__),"masiva_con_pendientes.xlsx"), espera=20000)
    ok(ruta is not None, "la masiva sale → "+B.toast(pag)[:140])
    ok("PENDIENTE" in B.toast(pag).upper(), "y el aviso final dice que van pendientes → "+B.toast(pag)[:140])
    if ruta:
        ws=openpyxl.load_workbook(ruta).active
        rads=[str(ws.cell(row=i,column=1).value) for i in range(2,ws.max_row+1)]
        ok(ws.max_column==27, "27 columnas → "+str(ws.max_column))
        ok(sorted(rads)==sorted([LISTO,SIN_RES,MAL_MAIL]), "salen el LISTO y los dos pendientes, no el sin clasificar → "+str(rads))
    ok(not dialogo_visible(pag), "el aviso se cierra")
    ok(sorted(lista_guardada(pag))==sorted(antes), "la lista quedó igual: nada se borró, movió ni cambió")
    ok(pag.locator("#masivaListaBadge").inner_text().startswith("faltan 3"), "y siguen marcados PENDIENTES → "+pag.locator("#masivaListaBadge").inner_text())

    print("3) COPIAR TAMBIÉN PASA POR EL AVISO")
    pag.evaluate("()=>document.getElementById('copyFinalBtn').click()"); pag.wait_for_timeout(500)
    ok(dialogo_visible(pag), "copiar abre el mismo aviso")
    if dialogo_visible(pag): pag.click("#avisoSemanasVolver"); pag.wait_for_timeout(300)
    ok(not dialogo_visible(pag), "'Volver' lo cierra sin descargar")

    print("4) 'IR AL PRIMER PENDIENTE' ABRE EL RADICADO Y DICE QUÉ LE FALTA")
    pag.click("#descargarMasivaBtn"); pag.wait_for_timeout(500)
    if dialogo_visible(pag):
        pag.click("#avisoIrPendiente"); pag.wait_for_timeout(600)
    ok(not dialogo_visible(pag), "el aviso se cierra")
    activo = pag.evaluate("()=>document.getElementById('cc_radicado') ? document.getElementById('cc_radicado').value : ''")
    ok(activo in (SIN_RES, MAL_MAIL, SIN_CLAS), "queda abierto un pendiente → "+str(activo))
    ok(len(B.faltas(pag))>0, "con lo que le falta a la vista → "+" | ".join(B.faltas(pag))[:120])

    print("5) CON TODO LISTO, LA MASIVA SALE DIRECTO, SIN AVISO")
    B.ir_a(pag, SIN_RES); B.escribir(pag,"#cc_res","1369102"); pag.click("#cc_save"); pag.wait_for_timeout(500); B.cerrar_alerta(pag)
    B.ir_a(pag, MAL_MAIL); B.escribir(pag,"#cc_direccion","pedroperez@gmail.com"); pag.click("#cc_save"); pag.wait_for_timeout(500); B.cerrar_alerta(pag)
    B.ir_a(pag, SIN_CLAS); B.escribir(pag,"#cc_formato","DEVUELTO"); pag.click("#cc_save"); pag.wait_for_timeout(500); B.confirmar_nombre(pag); B.cerrar_alerta(pag)
    pag.wait_for_timeout(600)
    ok(not pag.locator("#masivaListaBadge").inner_text().startswith("faltan"), "ya no falta ninguno → "+pag.locator("#masivaListaBadge").inner_text())
    ruta2 = B.descargar(pag, espera=20000)
    ok(ruta2 is not None and not dialogo_visible(pag), "sale directo, sin aviso")

    print("errores js:", err or "ninguno")
    if err: fallos.append("errores de JavaScript")
    nav.close()
print("\nRESULTADO:", "TODO BIEN" if not fallos else str(len(fallos))+" FALLA(S)")
sys.exit(1 if fallos else 0)
