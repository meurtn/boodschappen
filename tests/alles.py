"""Tests voor Lijstjes. Draaien vanuit de map van de app:  python tests/alles.py
Nodig: pip install playwright, en Chrome. Firebase wordt nagemaakt (nep-firebase.js), er gaat niets naar de echte database."""
import asyncio, json, os, pathlib, sys
from playwright.async_api import async_playwright
MAP = pathlib.Path(__file__).resolve().parent.parent
STUB = (MAP / "tests/nep-firebase.js").read_text(encoding="utf8")
BASIS = """const n=Date.now(); __db.data={state:{mig:{v:2}},stores:{plus:{name:'Plus'},lidl:{name:'Lidl'}},
xlists:{action:{name:'Action',known:{},at:1},cadeau:{name:'Cadeaus',known:{},at:2}},
'lists/boodschappen/items':{melk:{name:'Melk',cat:'zuivel',qty:2,store:'plus',at:n},brood:{name:'Brood',cat:'brood',qty:1,store:'plus',at:n},kaas:{name:'Kaas',cat:'kaas',qty:1,store:'lidl',at:n}},
xitems:{'action|tape':{list:'action',name:'Tape',qty:1,at:n}},templates:{week:{name:'Week',items:[{name:'Melk',qty:1,store:'plus'},{name:'Rijst',qty:1,store:'lidl'}]}},
todolists:{t1:{name:'Klussen',color:'#27ae60',emoji:'\U0001F6E0',at:1},t2:{name:'Tuin',color:'#eb5757',emoji:'\U0001F331',at:2}},
todos:{a:{list:'t1',text:'Zolder',at:n},b:{list:'t1',text:'Auto',at:n+1},c:{list:'t1',text:'Muur',at:n+2}}};localStorage.setItem('lijstjes.list','s:plus');"""
fout = []
def ok(naam, goed, extra=""):
    print(("  goed  " if goed else "  FOUT  ") + naam + ("" if goed else "   " + str(extra)))
    if not goed: fout.append(naam)
async def pagina(b, init=BASIS, pad="/"):
    ctx = await b.new_context(viewport={"width":390,"height":844}, has_touch=True, is_mobile=True, service_workers="block")
    pg = await ctx.new_page(); pg.errs = []; pg.api = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)[:200]))
    async def r(route):
        u = route.request.url
        if "firebasejs" in u: return await route.fulfill(content_type="text/javascript", body=STUB, headers={"Access-Control-Allow-Origin":"*"})
        if "firebase-config" in u: return await route.fulfill(content_type="text/javascript", body='window.FIREBASE_CONFIG={apiKey:"x"}')
        if "/api/" in u: pg.api.append(json.loads(route.request.post_data)); return await route.fulfill(content_type="application/json", body='{"verstuurd":1}')
        if u.split("?")[0] == "https://test.local/": return await route.fulfill(content_type="text/html", body=(MAP / "index.html").read_text(encoding="utf8"))
        return await route.fulfill(status=404, body="")
    await ctx.route("**/*", r)
    await pg.add_init_script("window.__db={data:{},subs:[],writes:0,commits:0,dubbel:false,traag:{}};" + init)
    await pg.goto("https://test.local" + pad); await pg.wait_for_timeout(2600); return pg
async def veeg(pg, y, x0, x1):
    c = await pg.context.new_cdp_session(pg); st = -15 if x1 < x0 else 15
    P = lambda t, x: c.send("Input.dispatchTouchEvent", {"type":t, "touchPoints":[] if t == "touchEnd" else [{"x":x,"y":y}]})
    await P("touchStart", x0)
    for x in range(x0, x1, st): await P("touchMove", x); await pg.wait_for_timeout(16)
    await P("touchEnd", x1); await pg.wait_for_timeout(700)
async def main():
    async with async_playwright() as p:
        kw = {"executable_path":"/usr/bin/google-chrome"} if os.path.exists("/usr/bin/google-chrome") else {"channel":"chrome"}
        b = await p.chromium.launch(args=["--no-sandbox"], **kw); alle = []
        print("Boodschappen"); pg = await pagina(b); alle.append(pg); ev = pg.evaluate; w = pg.wait_for_timeout
        ok("app start op de laatste lijst", await ev("curList()") == "s:plus" and await ev("document.querySelectorAll('#list .row').length") == 2)
        await pg.fill("#q", "3 appels"); await pg.press("#q", "Enter"); await w(200)
        ok("toevoegen met aantal", await ev("(S.items.appels||{}).qty") == 3)
        await pg.fill("#q", "melk"); await pg.press("#q", "Enter"); await w(200)
        ok("zelfde product ophogen", await ev("S.items.melk.qty") == 3 and await ev("__db.data['lists/boodschappen/items'].melk.qty") == 3)
        await veeg(pg, 700, 340, 40); ok("vegen naar een andere lijst", await ev("curList()") != "s:plus", await ev("curList()"))
        await ev("switchList('cadeau')"); await pg.fill("#q", "Puzzel"); await pg.press("#q", "Enter"); await w(200)
        ok("losse lijst", await ev("!!S.xitems['cadeau|puzzel']"))
        await ev("switchList('s:plus');ACT.rowtap('melk')"); await w(250); await pg.select_option("#storeSel", "lidl"); await w(200)
        ok("productkaart: andere lijst", await ev("S.items.melk.store") == "lidl"); await ev("closeCard()"); await w(250)
        print("Winkelronde"); pg = await pagina(b); alle.append(pg); ev = pg.evaluate; w = pg.wait_for_timeout
        await ev("startSel=['s:plus','x:action'];startMode='new';ACT.stgo()"); await w(300)
        ok("ronde gestart en melding verstuurd", await ev("tourOn()") and pg.api and pg.api[0]["winkels"] == ["Plus","Action"], pg.api)
        await pg.tap("#shopFab"); await w(200); await pg.tap(".sachip[data-k='x:action']"); await pg.fill("#q", "Lijm"); await pg.press("#q", "Enter"); await w(200)
        ok("tijdens de ronde toevoegen aan losse lijst", await ev("!!S.xitems['action|lijm']") and await ev("Object.keys(S.xlists).join()") == "action,cadeau", await ev("Object.keys(S.xitems)"))
        await pg.tap(".sachip[data-k='s:plus']"); await pg.fill("#q", "Eieren"); await pg.press("#q", "Enter"); await w(200)
        ok("tijdens de ronde toevoegen aan winkel", await ev("(S.items.eieren||{}).store") == "plus"); await ev("shopAddClose()"); await w(150)
        await pg.tap(".row[data-row='melk'] .tick"); await w(800)
        ok("afvinken telt mee voor Inzicht", await ev("S.items.melk.checked") and await ev("S.products.melk.log.length") == 1)
        c0 = await ev("__db.commits"); await ev("finish()"); await w(200); await pg.tap("[data-rk='brood']"); await pg.tap("[data-a=finishok]"); await w(400)
        ok("afronden: gekocht weg, rest blijft", await ev("!S.items.melk&&!S.items.brood&&!!S.items.eieren&&!tourOn()"))
        ok("afronden gaat in een paar bundels", await ev("__db.commits") - c0 <= 3, await ev("__db.commits") - c0)
        await pg.tap(".toast button"); await w(400); ok("afronden ongedaan maken", await ev("tourOn()&&S.items.melk.checked&&S.items.brood.checked&&!Object.keys(S.history).length"))
        print("Meekijken"); pg = await pagina(b, BASIS + "__db.data.state.tour={active:true,by:'Anne',at:n,stops:['s:plus']};"); alle.append(pg); ev = pg.evaluate; w = pg.wait_for_timeout
        await pg.tap("[data-a=watch]"); await w(300); await ev("Fire.F.setDoc(Fire.ref('items','melk'),{checked:true,checkedAt:Date.now(),checkedBy:'Anne'},{merge:true})"); await w(300)
        ok("nieuw product groot in beeld", "Melk" in await pg.inner_text("#flashHost")); await pg.tap("[data-a=wsound]"); await w(100); ok("geluid uit blijft uit", await ev("!soundOn()"))
        print("Templates en pagina's"); pg = await pagina(b); alle.append(pg); ev = pg.evaluate; w = pg.wait_for_timeout
        await pg.tap("#tabs [data-k=templates]"); await w(300); await pg.fill("#tNew", "Gourmet"); await pg.tap("[data-a=tnew]"); await w(600)
        ok("nieuwe template maken", await ev("!!S.templates.gourmet&&route==='template'&&Object.keys(S.todolists).length===2"))
        await ev("applyPack('Week',S.templates.week.items,false)"); await w(200); ok("template toevoegen", await ev("S.items.rijst.store==='lidl'&&S.items.melk.qty===3"))
        ok("botsende actienamen", await ev("Object.keys(TODO_ACT).filter(k=>['tnew','tsave','theme','toggle','tskip','tnoskip','tourstop'].includes(k)).length") == 0)
        for r in ["meer","lijsten","vorige-lijsten","producten","inzicht","instellingen","schappen"]:
            await ev(f"go('{r}')"); await w(120); ok("pagina " + r, await ev("$('page').innerText.length") > 20 and (r == "meer" or await pg.locator("#barIn .back").count() == 1))
        print("Todo"); pg = await pagina(b); alle.append(pg); ev = pg.evaluate; w = pg.wait_for_timeout
        O = lambda: ev("[...document.querySelectorAll('#topen .ttx')].map(e=>e.textContent).join()")
        await pg.tap("#tabs [data-k=todo]"); await w(300); await pg.fill("#tq", "ramen wassen"); await pg.press("#tq", "Enter"); await w(200)
        ok("taak onderaan, met hoofdletter, veld leeg", (await O()).endswith("Ramen wassen") and await pg.input_value("#tq") == "", await O())
        c0 = await ev("__db.commits"); await pg.tap("[data-a=tsort]"); await w(200); await pg.tap("[data-a=talpha]"); await w(200)
        ok("alfabetisch, in een bundel", await O() == "Auto,Muur,Ramen wassen,Zolder" and await ev("__db.commits") - c0 == 1, await O())
        await pg.tap(".toast button"); await w(200); ok("sorteren ongedaan maken", (await O()).startswith("Zolder,Auto"))
        await ev("ACT.treorder()"); await w(200); g = await ev("(()=>{const a=[...document.querySelectorAll('.tgrip')].map(e=>e.getBoundingClientRect());return [a[0].x+15,a[3].y+20,a[0].y+8]})()")
        c = await pg.context.new_cdp_session(pg); await c.send("Input.dispatchTouchEvent", {"type":"touchStart","touchPoints":[{"x":g[0],"y":g[1]}]}); y = g[1]
        while y > g[2]: y -= 12; await c.send("Input.dispatchTouchEvent", {"type":"touchMove","touchPoints":[{"x":g[0],"y":y}]}); await w(16)
        await c.send("Input.dispatchTouchEvent", {"type":"touchEnd","touchPoints":[]}); await w(400); ok("slepen", (await O()).startswith("Ramen wassen"), await O()); await ev("ACT.treorder()"); await w(100)
        await pg.tap(".trow[data-row='a'] .tck"); await w(500); ok("afvinken", await ev("S.todos.a.done") and await pg.locator(".trow.done").count() == 1)
        await veeg(pg, 700, 340, 40); ok("vegen, zonder toetsenbord", await ev("curTodo()") == "t2" and await ev("document.activeElement.id") != "tq")
        await pg.tap(".tbig"); await w(300); await pg.tap("[data-a=temotab][data-k='3']"); await w(150); await ev("document.querySelector('.temo').scrollTop=300"); await w(80)
        e = await ev("(()=>{const r=document.querySelector('.temo').getBoundingClientRect();return document.elementFromPoint(r.left+30,r.top+60).dataset.k})()"); await pg.tap(f"[data-a=temoji][data-k='{e}']"); await w(200)
        ok("emoji kiezen, raster blijft staan", await ev("S.todolists.t2.emoji") == e and await ev("document.querySelector('.temo').scrollTop") > 200)
        await pg.fill("#tdName", "Moestuin"); await ev("closeCard()"); await w(300); ok("naam bewaard bij sluiten", await ev("S.todolists.t2.name") == "Moestuin")
        await pg.tap("#barIn [data-a=lists]"); await w(200); await pg.tap("[data-a=tlnew]"); await w(400); ok("nieuwe todo-lijst", await ev("Object.keys(S.todolists).length") == 3); await ev("closeCard()"); await w(200)
        await ev("todoFlush()"); await w(200); s = [i["a"] for x in pg.api if x["soort"] == "todo" for i in x["items"]]; ok("melding met toevoegen, afronden en nieuwe lijst", {"add","done","newlist"} <= set(s), s)
        print("Robuustheid"); pg = await pagina(b, BASIS + "__db.data['lists/boodschappen/items'].x={checked:true};__db.data.xlists['s:plus']={known:{}};__db.data.todos.z={done:true};"); alle.append(pg)
        ok("half document legt de app niet plat", await pg.evaluate("ready&&!S.items.x&&document.querySelectorAll('#list .row').length===2"))
        pg = await pagina(b, BASIS + "__db.dubbel=true;__db.traag={todolists:4500};"); alle.append(pg); ok("wacht tot alles binnen is", not await pg.evaluate("ready")); await pg.wait_for_timeout(2400); ok("en start daarna", await pg.evaluate("ready"))
        pg = await pagina(b, pad="/?todo=t2"); alle.append(pg); ok("melding opent de juiste todo-lijst", await pg.evaluate("route==='todo'&&curTodo()==='t2'"))
        f = [x for q in alle for x in q.errs]; ok("geen fouten in de console", not f, f[:3]); await b.close()
    print("\n" + ("ALLES GOED" if not fout else str(len(fout)) + " FOUT: " + ", ".join(fout))); sys.exit(bool(fout))
asyncio.run(main())
