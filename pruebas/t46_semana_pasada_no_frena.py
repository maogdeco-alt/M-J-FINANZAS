# LA MASIVA SIEMPRE SE DESCARGA, AUNQUE LA LISTA TENGA RADICADOS DE LA SEMANA PASADA (07-12-2026).
#
# Reportado por ella: "NO me deja descargar la masiva porque tengo algunos radicados de la semana
# pasada, es necesario que se deje descargar así aparezca el aviso". Desde el rediseño del 04-11
# una lista con dos semanas de asignación frenaba la masiva (frenoDeEntrega + invariante I4) y no
# había forma de sacarla sin cerrar la semana, que archiva TODO, incluidos los de esta semana.
#
# REGLA NUEVA: dos semanas en la lista AVISAN, no frenan. Al descargar sale un aviso propio de la
# app (no uno del navegador) que dice qué radicados son de cada semana y deja elegir:
#   · "Descargar con todos"            (los de la semana pasada también van; es lo normal cuando
#                                       quedaron sin entregar)
#   · "Solo la semana del ..."         (si los de la semana pasada ya se entregaron en otra masiva)
# Las dos descargan. Ningún radicado se borra de la lista por elegir una u otra.
# Un radicado REASIGNADO (mismo número con dos fechas de asignación) sale UNA vez en el archivo,
# con la asignación más reciente, y la otra fila sigue en la lista.
# Desde la decisión del 07-12 (t47) tampoco frenan los PENDIENTES: van en el mismo aviso.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import base as B, openpyxl
T="\t"
TIRA=T.join(["11001000000046855268","C02","19/04/2025","19/04/2025","No","CAMARAS SALVAVIDAS","VIGENTE",
  "","","","CEDULA DE CIUDADANIA","1886999","PERSONA 1","ABC123"])
ESTA   = ["202670000000101", "202670000000102", "202670000000103"]   # semana del 30-11 al 06-12
PASADA = ["202670000000201", "202670000000202"]                      # semana del 23-11 al 29-11
REASIG = "202670000000301"                                           # asignado en las dos
BLOQUE = "\n".join([
  ESTA[0]  +"\t20/11/2026\t30/11/2026\tPERSONA UNO",
  ESTA[1]  +"\t20/11/2026\t02/12/2026\tPERSONA DOS",
  ESTA[2]  +"\t20/11/2026\t04/12/2026\tPERSONA TRES",
  PASADA[0]+"\t15/11/2026\t24/11/2026\tPERSONA CUATRO",
  PASADA[1]+"\t15/11/2026\t27/11/2026\tPERSONA CINCO",
  REASIG   +"\t15/11/2026\t25/11/2026\tPERSONA SEIS",
])
fallos=[]
def ok(c,m):
    print(("  OK  " if c else "  FALLA  ")+m)
    if not c: fallos.append(m)
def radicados(ruta):
    ws=openpyxl.load_workbook(ruta).active
    return [str(ws.cell(row=i,column=1).value) for i in range(2,ws.max_row+1)], ws.max_column, ws
def lista_guardada(pag):
    return pag.evaluate("""()=>{
      const k = Object.keys(localStorage).find(x=>x.indexOf('radicados_semanales_v2::')===0);
      return JSON.parse(localStorage.getItem(k)).map(r=>[r.radicado, r.fechaAsignacion, r.id]);
    }""")
def dialogo_visible(pag):
    return pag.evaluate("()=>{const d=document.getElementById('avisoSemanasDialog'); return !!(d && d.open);}")

with sync_playwright() as pw:
    nav,ctx,pag,err=B.abrir(pw)
    B.entrar(pag); B.importar(pag,BLOQUE)
    for i,r in enumerate(ESTA+PASADA+[REASIG]):
        B.ir_a(pag,r); B.pegar_tira(pag,TIRA.replace("46855268","4685530"+str(i)))
        B.escribir(pag,"#cc_formato","T14"); B.escribir(pag,"#cc_direccion","p"+str(i)+"@gmail.com")
        B.escribir(pag,"#cc_res","13690"+str(i)); B.escribir(pag,"#cc_fechaRes","26/07/2024")
        pag.click("#cc_save"); pag.wait_for_timeout(450); B.confirmar_nombre(pag); B.cerrar_alerta(pag)
    pag.wait_for_timeout(700)
    # El radicado reasignado llega otra vez ESTA semana (otra ventana / otro pegado, con su propio id).
    pag.evaluate("""(rad)=>{
      const k = Object.keys(localStorage).find(x=>x.indexOf('radicados_semanales_v2::')===0);
      const lista = JSON.parse(localStorage.getItem(k));
      const viejo = lista.find(r=>r.radicado===rad);
      const nuevo = JSON.parse(JSON.stringify(viejo));
      nuevo.id = 'reasignado_esta_semana'; nuevo.fechaAsignacion = '03-12-2026';
      nuevo.modificadoEn = Date.now()+60000; nuevo.order = (viejo.order||0) + 100;
      lista.push(nuevo);
      localStorage.setItem(k, JSON.stringify(lista));
    }""", REASIG)
    pag.reload(wait_until="domcontentloaded"); pag.wait_for_timeout(1200)
    B.entrar_en(pag, "prueba@gmail.com"); pag.wait_for_timeout(1600)
    antes = lista_guardada(pag)
    ok(len(antes)==7, "la lista tiene 7 filas (6 radicados, uno asignado dos veces) → "+str(len(antes)))
    ok(pag.locator("#masivaListaBadge").inner_text()=="7", "las 7 están LISTAS → "+pag.locator("#masivaListaBadge").inner_text())

    print("1) LA FRANJA DE ARRIBA SIGUE AVISANDO, PERO YA NO DICE QUE NO SE DESCARGA")
    franja = pag.locator("#avisoSemanas")
    ok(franja.is_visible(), "la franja se ve")
    t = franja.inner_text()
    ok("2 semanas" in t, "dice cuántas semanas → "+t[:90])
    ok("no se descarga" not in t.lower(), "y no dice que la masiva no se descarga → "+t[:160])

    print("2) AL DESCARGAR SALE EL AVISO DE LA APP, NO UN BLOQUEO")
    pag.click("#descargarMasivaBtn"); pag.wait_for_timeout(500)
    ok(dialogo_visible(pag), "se abre el aviso de semanas (diálogo propio)")
    det = pag.locator("#avisoSemanasDetalle").inner_text() if dialogo_visible(pag) else ""
    ok(all(r in det for r in ESTA+PASADA), "el aviso nombra los radicados de cada semana")
    ok("23-11" in det and "30-11" in det, "con las dos semanas → "+det[:200])
    ok(REASIG in det, "y nombra el radicado asignado dos veces")

    print("3) 'DESCARGAR CON TODOS' DESCARGA, CON EL REASIGNADO UNA SOLA VEZ")
    ruta = None
    if dialogo_visible(pag):
        ruta = B.descargar(pag, boton="#avisoSemanasTodos",
                           ruta=os.path.join(os.path.dirname(__file__),"masiva_dos_semanas.xlsx"), espera=20000)
    ok(ruta is not None, "la masiva sale → "+B.toast(pag)[:120])
    if ruta:
        rads, cols, ws = radicados(ruta)
        ok(cols==27, "con 27 columnas → "+str(cols))
        ok(sorted(rads)==sorted(ESTA+PASADA+[REASIG]), "con los 6 radicados, ninguno repetido → "+str(rads))
        fila = [r for r in range(2,ws.max_row+1) if str(ws.cell(row=r,column=1).value)==REASIG]
        fa = str(ws.cell(row=fila[0],column=9).value) if fila else ""
        ok(fa.startswith("03") and ("12" in fa or "dic" in fa.lower()), "el reasignado sale con la asignación más reciente (03-12) → "+fa)
    ok(not dialogo_visible(pag), "y el aviso se cierra")
    ok(sorted(lista_guardada(pag))==sorted(antes), "la lista quedó igual: nada se borró ni se cruzó")

    print("4) 'SOLO LA SEMANA DEL ...' TAMBIÉN DESCARGA, SOLO CON LA MÁS RECIENTE")
    pag.click("#descargarMasivaBtn"); pag.wait_for_timeout(500)
    ruta2 = None
    if dialogo_visible(pag):
        ok("30-11" in pag.locator("#avisoSemanasUltima").inner_text(), "el botón dice qué semana → "+pag.locator("#avisoSemanasUltima").inner_text())
        ruta2 = B.descargar(pag, boton="#avisoSemanasUltima",
                            ruta=os.path.join(os.path.dirname(__file__),"masiva_solo_ultima.xlsx"), espera=20000)
    ok(ruta2 is not None, "la masiva sale")
    if ruta2:
        rads, cols, ws = radicados(ruta2)
        ok(sorted(rads)==sorted(ESTA+[REASIG]), "solo con los de esta semana (y el reasignado de esta semana) → "+str(rads))
    ok(sorted(lista_guardada(pag))==sorted(antes), "la lista sigue igual: los de la semana pasada no se perdieron")

    print("5) 'VOLVER' NO DESCARGA NI TOCA NADA")
    pag.click("#descargarMasivaBtn"); pag.wait_for_timeout(500)
    if dialogo_visible(pag):
        pag.click("#avisoSemanasVolver"); pag.wait_for_timeout(300)
    ok(not dialogo_visible(pag), "el aviso se cierra")
    ok(sorted(lista_guardada(pag))==sorted(antes), "y la lista sigue igual")

    print("6) COPIAR LA MASIVA TAMBIÉN PASA POR EL AVISO, NO POR UN BLOQUEO")
    pag.evaluate("()=>document.getElementById('copyFinalBtn').click()"); pag.wait_for_timeout(500)
    ok(dialogo_visible(pag), "copiar abre el mismo aviso")
    if dialogo_visible(pag): pag.click("#avisoSemanasVolver"); pag.wait_for_timeout(300)

    print("7) EL RANGO DE FECHAS (cuadre) TAMPOCO SE FRENA POR LAS DOS SEMANAS")
    # El cuadre ya no tiene botón a la vista desde el 04-11, pero el camino sigue en el código.
    pag.evaluate("""()=>{document.getElementById('cuadreDesde').value='2026-11-23';
      document.getElementById('cuadreHasta').value='2026-12-06';}""")
    ruta3 = None
    try:
        with pag.expect_download(timeout=20000) as dl:
            pag.evaluate("()=>document.getElementById('cuadreRangoDescargar').click()")
        ruta3 = dl.value.path()
    except Exception: pass
    ok(ruta3 is not None, "el rango se descarga → "+B.toast(pag)[:100])
    pag.evaluate("()=>{const d=document.getElementById('cuadreDialog'); if(d.open) d.close();}")

    print("8) UN PENDIENTE TAMPOCO FRENA: VA EN EL MISMO AVISO Y LA MASIVA SALE (decisión del 07-12, t47)")
    B.ir_a(pag, ESTA[0]); B.escribir(pag,"#cc_res",""); pag.click("#cc_save")
    pag.wait_for_timeout(700); B.cerrar_alerta(pag)
    ok(B.descargar(pag) is None, "no sale sin que ella elija")
    ok(dialogo_visible(pag), "se abre el aviso")
    det = pag.locator("#avisoSemanasDetalle").inner_text() if dialogo_visible(pag) else ""
    ok(ESTA[0] in det and "PENDIENTE" in det.upper() and "23-11" in det, "nombra el pendiente y las dos semanas")
    ruta4 = B.descargar(pag, boton="#avisoSemanasTodos", espera=20000) if dialogo_visible(pag) else None
    ok(ruta4 is not None, "y con 'Descargar igual con todos' sale → "+B.toast(pag)[:120])

    print("errores js:", err or "ninguno")
    if err: fallos.append("errores de JavaScript")
    nav.close()
print("\nRESULTADO:", "TODO BIEN" if not fallos else str(len(fallos))+" FALLA(S)")
sys.exit(1 if fallos else 0)
