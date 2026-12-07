# LA PLANTILLA DE AGENDAMIENTOS SALE AUNQUE QUEDEN AGENDAMIENTOS PENDIENTES (07-12-2026).
#
# Decisión de ella el 07-12-2026 en la tarjeta "¿La plantilla de agendamientos también debe
# descargarse con agendamientos PENDIENTES?": "Sí, igual que la masiva". Desde el 04-11 un solo
# agendamiento PENDIENTE frenaba la plantilla (conRevisionAgenda), y la audiencia del ciudadano
# corre con término.
#
# REGLA NUEVA: sale un aviso propio de la app con cada agendamiento PENDIENTE y qué le falta, y
# los botones "Descargar igual", "Ir al primer pendiente" y "Volver sin descargar". "Descargar
# igual" descarga con lo que haya; los pendientes siguen marcados en la lista.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import base as B, openpyxl
T="\t"
TIRA=T.join(["11001000000046855268","C02","19/04/2025","19/04/2025","No","CAMARAS SALVAVIDAS","VIGENTE",
  "","","","CEDULA DE CIUDADANIA","1886999","PERSONA 1","ABC123"])
A_OK   = "202670000000501"   # agendamiento completo
A_PEND = "202670000000502"   # agendamiento sin correo y sin decir si pidió pruebas → PENDIENTE
BLOQUE = "\n".join([
  A_OK  +"\t20/11/2026\t30/11/2026\tPERSONA UNO",
  A_PEND+"\t20/11/2026\t01/12/2026\tPERSONA DOS",
])
fallos=[]
def ok(c,m):
    print(("  OK  " if c else "  FALLA  ")+m)
    if not c: fallos.append(m)
def abierto(pag, id_):
    return pag.evaluate("(i)=>{const d=document.getElementById(i); return !!(d && d.open);}", id_)
def lista_guardada(pag):
    return pag.evaluate("""()=>{
      const k = Object.keys(localStorage).find(x=>x.indexOf('radicados_semanales_v2::')===0);
      return JSON.parse(localStorage.getItem(k)).map(r=>[r.radicado, r.id, r.formato||'', r.direccion||'']);
    }""")

with sync_playwright() as pw:
    nav,ctx,pag,err=B.abrir(pw)
    B.entrar(pag); B.importar(pag,BLOQUE)
    B.ir_a(pag,A_OK); B.pegar_tira(pag,TIRA)
    B.escribir(pag,"#cc_formato","AGENDAMIENTO"); B.escribir(pag,"#cc_direccion","uno@gmail.com")
    pag.locator('#wrap_pruebas input[value="SI"]').check(); pag.wait_for_timeout(250)
    pag.click("#cc_save"); pag.wait_for_timeout(600); B.confirmar_nombre(pag); B.cerrar_alerta(pag)
    B.ir_a(pag,A_PEND); B.pegar_tira(pag,TIRA.replace("46855268","46855269"))
    B.escribir(pag,"#cc_formato","AGENDAMIENTO")
    pag.click("#cc_save"); pag.wait_for_timeout(600); B.confirmar_nombre(pag); B.cerrar_alerta(pag)
    pag.wait_for_timeout(600)
    B.ir_a(pag,A_OK)
    ok(B.esta_listo(pag), "el agendamiento completo está LISTO")
    B.ir_a(pag,A_PEND)
    ok(not B.esta_listo(pag), "el otro está PENDIENTE → "+" | ".join(B.faltas(pag))[:120])
    antes = lista_guardada(pag)

    print("1) AL DESCARGAR LA PLANTILLA SALE EL AVISO, NO UN BLOQUEO")
    pag.click("#agendaTriggerBtn"); pag.wait_for_timeout(700)
    ok(B.descargar(pag, boton="#downloadAgendaBtn") is None, "no descarga sin que ella elija")
    ok(abierto(pag,"avisoAgendaDialog"), "se abre el aviso propio de la app")
    det = pag.locator("#avisoAgendaDetalle").inner_text() if abierto(pag,"avisoAgendaDialog") else ""
    ok("PENDIENTE" in det.upper() and A_PEND in det, "nombra el agendamiento PENDIENTE → "+det[:140])
    ok(A_OK not in det, "y no nombra al que está LISTO")

    print("2) 'DESCARGAR IGUAL' DESCARGA LA PLANTILLA CON LOS DOS")
    ruta = None
    if abierto(pag,"avisoAgendaDialog"):
        ruta = B.descargar(pag, boton="#avisoAgendaIgual",
                           ruta=os.path.join(os.path.dirname(__file__),"agenda_con_pendientes.xlsx"), espera=20000)
    ok(ruta is not None, "la plantilla sale → "+B.toast(pag)[:140])
    ok("PENDIENTE" in B.toast(pag).upper(), "y el aviso final dice que van pendientes → "+B.toast(pag)[:140])
    if ruta:
        ws=openpyxl.load_workbook(ruta).active
        todo=" ".join(str(ws.cell(row=i,column=c).value or "") for i in range(2,ws.max_row+1) for c in range(1,ws.max_column+1))
        ok(ws.max_row-1==2, "con 2 filas → "+str(ws.max_row-1))
        ok(A_OK in todo and A_PEND in todo, "los dos agendamientos están")
    ok(not abierto(pag,"avisoAgendaDialog"), "el aviso se cierra")
    ok(sorted(lista_guardada(pag))==sorted(antes), "la lista quedó igual")

    print("3) COPIAR TAMBIÉN PASA POR EL AVISO")
    if not abierto(pag,"agendaDialog"):
        pag.click("#agendaTriggerBtn"); pag.wait_for_timeout(600)
    pag.click("#copyAgendaBtn"); pag.wait_for_timeout(500)
    ok(abierto(pag,"avisoAgendaDialog"), "copiar abre el mismo aviso")
    if abierto(pag,"avisoAgendaDialog"):
        ok(pag.locator("#avisoAgendaIgual").inner_text().startswith("Copiar"), "y el botón dice Copiar")
        pag.click("#avisoAgendaVolver"); pag.wait_for_timeout(300)
    ok(not abierto(pag,"avisoAgendaDialog"), "'Volver' lo cierra sin copiar")

    print("4) 'IR AL PRIMER PENDIENTE' ABRE EL AGENDAMIENTO Y DICE QUÉ LE FALTA")
    if not abierto(pag,"agendaDialog"):
        pag.click("#agendaTriggerBtn"); pag.wait_for_timeout(600)
    pag.click("#downloadAgendaBtn"); pag.wait_for_timeout(500)
    if abierto(pag,"avisoAgendaDialog"):
        pag.click("#avisoAgendaIrPendiente"); pag.wait_for_timeout(700)
    ok(not abierto(pag,"avisoAgendaDialog") and not abierto(pag,"agendaDialog"), "se cierran el aviso y la ventana de agendamientos")
    activo = pag.evaluate("()=>document.getElementById('cc_radicado') ? document.getElementById('cc_radicado').value : ''")
    ok(activo == A_PEND, "queda abierto el pendiente → "+str(activo))
    ok(len(B.faltas(pag))>0, "con lo que le falta a la vista → "+" | ".join(B.faltas(pag))[:120])

    print("errores js:", err or "ninguno")
    if err: fallos.append("errores de JavaScript")
    nav.close()
print("\nRESULTADO:", "TODO BIEN" if not fallos else str(len(fallos))+" FALLA(S)")
sys.exit(1 if fallos else 0)
