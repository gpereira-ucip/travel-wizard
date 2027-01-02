import json, re, base64, sys, os, urllib.parse as up
# Uso: python3 tests.py [live|offline] [ruta/a/index.html]   (capturas en ./shots)
HTML=os.path.abspath(sys.argv[2] if len(sys.argv)>2 else 'index.html'); os.makedirs('shots',exist_ok=True)
from playwright.sync_api import sync_playwright
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
CITIES={'praga':('Praga','Chequia','CZ',50.0875,14.4214),'viena':('Viena','Austria','AT',48.2085,16.3721),'buenos aires':('Buenos Aires','Argentina','AR',-34.61,-58.38),'roma':('Roma','Italia','IT',41.9,12.5),'rio de janeiro':('Río de Janeiro','Brasil','BR',-22.9068,-43.1729)}
# v0.33: Río de prueba = muchas iglesias y museos grandes (como en la prueba real) y dos playas
RIO=[('Cristo Redentor','estatua monumento en Río',120000),('Catedral Metropolitana de Río','catedral',40000),('Iglesia de la Candelaria','iglesia barroca',30000),('Monasterio de São Bento','monasterio',35000),('Museo del Mañana','museo de ciencias',45000),('Theatro Municipal','teatro de ópera',38000),('Museo Nacional de Bellas Artes','museo de arte',30000),('Iglesia de Nuestra Señora de la Gloria','iglesia',20000),('Praia de Copacabana','playa de Río',90000),('Praia de Ipanema','playa',70000),('Pan de Azúcar','cerro con teleférico',60000),('Jardín Botánico de Río','jardín botánico',25000)]
PLACES=[('Castillo de Praga','castillo en Praga',90000),('Puente de Carlos','puente medieval',60000),('Museo Nacional','museo en Praga',50000),('Jardín Botánico de Praga','jardín botánico',20000),('Zoológico de Praga','zoológico',40000),('Mercado de Havelská','mercado',8000),('Catedral de San Vito','catedral gótica',70000),('Torre de Petřín','torre mirador',30000),('Estación central','estación de tren',30000),('Galería Nacional','galería de arte',35000),('Teatro Nacional','teatro',30000),('Palladium','centro comercial',9000),('Isla de Kampa','isla en el Moldava',15000),('Plaza de la Ciudad Vieja','plaza',80000),('Universidad Carolina','universidad',90000)]
def handle(route, req):
    u=req.url; q=dict(up.parse_qsl(up.urlparse(u).query))
    if 'geocoding-api' in u:
        n=q.get('name','').lower(); res=[]
        for k,(a,b,c,la,lo) in CITIES.items():
            if k.startswith(n[:4]): res.append(dict(name=a,country=b,country_code=c,admin1='',latitude=la,longitude=lo))
        return route.fulfill(json={'results':res})
    if 'api.php' in u and 'geosearch' in u:
        if 'null' in q.get('ggscoord',''): return route.fulfill(json={'query':{'pages':{}}})
        lat,lon=map(float,q['ggscoord'].split('|')); pages={}
        for i,(t,d,l) in enumerate(RIO if lat<-20 else PLACES):
            pages[str(i)]=dict(pageid=i,title=t,description=d,length=l,thumbnail={'source':'https://upload.wikimedia.org/x%d.png'%i},coordinates=[{'lat':lat+(i%5-2)*.01,'lon':lon+(i%3-1)*.01}],fullurl='https://es.wikipedia.org/wiki/'+t)
        return route.fulfill(json={'query':{'pages':pages}})
    if 'api.php' in u and 'extracts' in u:
        ts=q['titles'].split('|'); return route.fulfill(json={'query':{'pages':{str(i):{'title':t,'extract':t+' es uno de los sitios más visitados de la ciudad. Tiene mucha historia.'} for i,t in enumerate(ts)}}})
    if 'rest_v1/page/summary' in u:
        return route.fulfill(json={'extract':'Ciudad hermosa con siglos de historia. Su casco antiguo es Patrimonio de la Humanidad desde hace varias décadas. Tiene más de cien torres y campanarios que se ven desde los miradores.','originalimage':{'source':'https://upload.wikimedia.org/hero.png'}})
    if 'open-meteo.com' in u:
        if q.get('latitude') in (None,'null','undefined'): return route.fulfill(status=400, json={'error':True})
        from datetime import date, timedelta
        s=date.fromisoformat(q['start_date']); e=date.fromisoformat(q['end_date']); n=(e-s).days+1
        t=[str(s+timedelta(i)) for i in range(n)]
        return route.fulfill(json={'daily':{'time':t,'weather_code':[(0,2,61,3)[i%4] for i in range(n)],'temperature_2m_max':[(31 if float(q['latitude'])<-20 else 16)+i%4 for i in range(n)],'temperature_2m_min':[(23 if float(q['latitude'])<-20 else 5)+i%3 for i in range(n)],'precipitation_sum':[(0,0,8,1)[i%4] for i in range(n)]}})
    if 'leaflet.js' in u:  # Leaflet de prueba: registra qué mapas y teselas se piden
        return route.fulfill(content_type='application/javascript', body="window.__lf={maps:[],tiles:[]};window.__lf.icons=0;const _o={addTo(){return this},bindPopup(){return this},setIcon(){window.__lf.icons++;return this},setZIndexOffset(){return this}};window.L={map:(el)=>{window.__lf.maps.push(el.id);const m={fitBounds(){window.__lf.fits=(window.__lf.fits||0)+1;return m},setView(){return m},invalidateSize(){},remove(){}};return m},tileLayer:(u)=>{window.__lf.tiles.push(u);return {addTo(){return this}}},marker:()=>_o,polyline:()=>_o,divIcon:()=>({})};")
    if 'leaflet.css' in u: return route.fulfill(content_type='text/css', body='')
    if 'upload.wikimedia' in u or 'cartocdn' in u or 'tile.openstreetmap' in u: return route.fulfill(body=PNG, content_type='image/png')
    return route.abort()
mode=sys.argv[1] if len(sys.argv)>1 else 'live'
# v0.14 (mejora 15): contraste AA del texto sobre fondos lisos (claro y oscuro); los textos sobre fotos se miran en las capturas
AAJS=r"""(() => {const P=s=>{const m=s.match(/rgba?\(([^)]+)\)/);if(!m)return null;const a=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);return [a[0],a[1],a[2],a.length>3?a[3]:1]};
 const L=c=>{const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])};
 const ov=(t,b)=>[0,1,2].map(i=>t[i]*t[3]+b[i]*(1-t[3])).concat(1);const out=[];const seen=new Set();
 const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
 while(n=w.nextNode()){const t=n.textContent.trim();if(!/[A-Za-zÁÉÍÓÚáéíóúñÑ0-9]/.test(t))continue;const el=n.parentElement;if(!el||seen.has(el))continue;seen.add(el);
  const r=el.getBoundingClientRect();if(r.width<1||r.height<1||r.bottom<0||r.top>innerHeight)continue;const cs=getComputedStyle(el);if(cs.visibility=='hidden')continue;
  if(el.closest('svg,[aria-hidden=true],.leaflet-container,:disabled,.toast,.modal-bg,.sheet'))continue;
  let op=1,img=false,st=[];for(let e=el;e&&e.nodeType==1;e=e.parentElement){const c2=getComputedStyle(e);op*=+c2.opacity;if(c2.backgroundImage!='none')img=true;const c=P(c2.backgroundColor);if(c&&c[3]>0&&!(st.length&&st[st.length-1][3]>=1))st.push(c)}
  if(img||op==0)continue;let bg=[255,255,255,1];for(let i=st.length-1;i>=0;i--)bg=ov(st[i],bg);let fg=P(cs.color);fg[3]*=op;const f=ov(fg,bg);
  const a=L(f),b=L(bg),ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);const fs=parseFloat(cs.fontSize),big=fs>=24||(fs>=18.66&&+cs.fontWeight>=700);
  if(ratio<(big?3:4.5))out.push(t.slice(0,30)+' · '+ratio.toFixed(2)+' · '+cs.color+' sobre rgb('+bg.slice(0,3).map(Math.round)+')')}
 return out})()"""
# v0.16: el numerito de Alertas depende de la fecha; se fuerza uno (y una píldora «en viaje») para medir su contraste siempre
BADGE="(()=>{const t=document.querySelector('.tab[data-t=alertas]');if(t&&!t.querySelector('.badge')){const b=document.createElement('span');b.className='badge';b.textContent='3';t.appendChild(b)}const h=document.querySelector('.tab[data-t=alertas]')||document.body;if(!document.querySelector('.when-pill.now')){const w=document.createElement('span');w.className='when-pill now';w.textContent='En viaje';w.style.cssText='position:fixed;top:120px;left:10px;z-index:99';document.body.appendChild(w)}return !!document.querySelector('.tab .badge')})()"
def aa(pg,name):
    bad=[]
    for th in ['light','dark']:
        pg.evaluate(f"setTheme('{th}')"); pg.wait_for_timeout(350); h=pg.evaluate('document.documentElement.scrollHeight'); y=0
        while y<h:
            pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(60); bad+=[th+' · '+x for x in pg.evaluate(AAJS)]; y+=700
    pg.evaluate("setTheme('light')"); pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(200)
    bad=sorted(set(bad)); assert not bad, ('contraste AA en '+name, bad); return 0
AASHEET=AAJS.replace(",.modal-bg,.sheet'","'").replace("if(el.closest('svg","if(!el.closest('.sheet')||el.closest('svg"); assert AASHEET!=AAJS
def aaSheet(pg,name): # contraste de lo que está dentro de la ventana abierta
    bad=[]
    for th in ['light','dark']:
        pg.evaluate(f"setTheme('{th}')"); pg.wait_for_timeout(350); bad+=[th+' · '+x for x in pg.evaluate(AASHEET)]
    pg.evaluate("setTheme('light')"); pg.wait_for_timeout(200); assert not bad, ('contraste AA en '+name, bad)
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}, geolocation={'latitude':-34.60333,'longitude':-58.38167,'accuracy':12}, permissions=['geolocation']); pg=ctx.new_page()
    errs=[]; pg.on('console', lambda m: errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None); pg.on('pageerror', lambda e: errs.append(str(e)))
    if mode=='live': pg.route('**/*', lambda r,req: r.continue_() if req.url.startswith('file:') else handle(r,req))
    else: pg.route('**/*', lambda r,req: r.continue_() if req.url.startswith('file:') else r.abort())
    pg.goto('file://'+HTML); pg.wait_for_timeout(600)
    # v0.18 (mejora 18): tutorial de 3 tarjetas la primera vez
    assert pg.query_selector('#tour') and len(pg.query_selector_all('.tour-sl'))==3, 'tutorial la primera vez'
    assert pg.evaluate("localStorage.getItem('tw.tour')")=='1' and pg.evaluate("document.body.classList.contains('touring')")
    assert pg.inner_text('#tourNext').startswith('Siguiente') and pg.evaluate("document.querySelector('#tourAlt').hidden")
    print('scrollWidthTour', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.wait_for_timeout(1700); pg.screenshot(path=f'shots/{mode}_t1.png')
    # el fondo es un degradé: se mide contra su tono más claro (#3b5998), el peor caso
    pg.evaluate("document.querySelector('#tour').style.background='#3b5998'"); aa_tour=pg.evaluate(AAJS); pg.evaluate("document.querySelector('#tour').style.background=''")
    assert not aa_tour, ('contraste AA tutorial', aa_tour)
    pg.click('#tourNext'); pg.wait_for_timeout(900)
    assert pg.evaluate("TOUR.i")==1 and pg.evaluate("Math.round(document.querySelector('#tourTrk').scrollLeft)")==390, 'Siguiente pasa a la 2'
    assert pg.evaluate("document.querySelector('[data-tdot=\"1\"]').getAttribute('aria-current')")=='step'
    pg.wait_for_timeout(900); pg.screenshot(path=f'shots/{mode}_t2.png')
    pg.evaluate("document.querySelector('#tourTrk').scrollTo({left:780})"); pg.wait_for_timeout(500)
    assert pg.evaluate("TOUR.i")==2 and 'primer viaje' in pg.inner_text('#tourNext') and not pg.evaluate("document.querySelector('#tourAlt').hidden"), 'deslizar a la 3'
    pg.wait_for_timeout(1300); pg.screenshot(path=f'shots/{mode}_t3.png')
    pg.keyboard.press('ArrowLeft'); pg.wait_for_timeout(700); assert pg.evaluate("TOUR.i")==1, 'flecha izquierda'
    pg.click('[data-tdot="0"]'); pg.wait_for_timeout(700); assert pg.evaluate("TOUR.i")==0, 'puntito'
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(200); pg.evaluate("document.querySelector('#tour').style.background='#3b5998'")
    assert not pg.evaluate(AAJS); pg.evaluate("document.querySelector('#tour').style.background=''"); pg.evaluate("setTheme('light')")
    pg.go_back(); pg.wait_for_timeout(400)
    assert not pg.query_selector('#tour') and not pg.evaluate("document.body.classList.contains('touring')") and pg.query_selector('.hero'), 'atrás cierra el tutorial'
    pg.reload(); pg.wait_for_timeout(600); assert not pg.query_selector('#tour'), 'la segunda vez no aparece'
    pg.click('#goTour'); pg.wait_for_selector('#tour'); pg.click('#tourSkip'); pg.wait_for_timeout(300)
    assert not pg.query_selector('#tour'), 'Saltar cierra'
    pg.click('#goTour'); pg.wait_for_selector('#tour'); pg.keyboard.press('Escape'); pg.wait_for_timeout(300); assert not pg.query_selector('#tour'), 'Escape cierra'
    pg.click('#goTour'); pg.wait_for_selector('#tour'); pg.click('[data-tdot="2"]'); pg.wait_for_timeout(700); pg.click('#tourNext'); pg.wait_for_timeout(600)
    assert pg.query_selector('[data-mode=varios]') and not pg.query_selector('#tour'), 'Armar mi primer viaje abre el asistente'
    pg.go_back(); pg.wait_for_timeout(400); assert pg.query_selector('.hero') and not pg.query_selector('#tour'), 'del asistente vuelve al inicio'
    pg.screenshot(path=f'shots/{mode}_0home.png')
    # v0.6: logo, favicon e ícono
    assert pg.evaluate("document.querySelector('#favIcon').href.startsWith('data:image/svg+xml')"), 'favicon'
    assert pg.query_selector('.brand svg.twlogo') and pg.query_selector('.hero .hero-logo'), 'logo'
    assert pg.query_selector('#nextFeat') is None
    # v0.12 (mejora 13): estado vacío ilustrado sin viajes
    assert pg.query_selector('.tripsempty svg') and pg.query_selector('#esNew') and len(pg.query_selector_all('.tripsempty .es-steps li'))==3, 'inicio sin viajes ilustrado'
    pg.click('#esIdeas'); pg.wait_for_timeout(500); assert pg.query_selector('.ideas.pulse'), 'ver ideas'
    pg.query_selector('.tripsempty').scroll_into_view_if_needed(); pg.query_selector('.tripsempty').screenshot(path=f'shots/{mode}_0empty.png')
    pg.click('#esNew'); assert pg.query_selector('[data-mode=varios]'), 'armar mi primer viaje abre el asistente'
    pg.go_back(); pg.wait_for_timeout(300)
    pg.click('#newTrip')
    # v0.7: primero se elige uno o varios lugares; con varios hay recorridos sugeridos
    assert pg.query_selector('#orig') is None, 'el destino aparece antes de elegir uno o varios'
    pg.click('[data-mode=varios]'); pg.click('[data-reg="Europa"]'); pg.wait_for_timeout(150)
    assert len(pg.query_selector_all('.route'))>=5, 'recorridos sugeridos de Europa'
    pg.screenshot(path=f'shots/{mode}_1routes.png'); pg.click('[data-reg="Europa"]')
    pg.fill('#orig','Buenos'); pg.wait_for_timeout(900); pg.click('#origS li')
    for c in ['Praga','Viena']:
        pg.fill('#dest',c); pg.wait_for_timeout(900); pg.click('#destS li'); pg.wait_for_timeout(200)
    pg.click('#stops [data-d="1"]'); pg.wait_for_timeout(100)
    pg.screenshot(path=f'shots/{mode}_1dest.png'); pg.click('#wNext')
    pg.screenshot(path=f'shots/{mode}_2dates.png'); pg.click('#wNext')
    pg.click('[data-g=familia]'); pg.fill('[data-tn="0"]','Gonzalo'); pg.fill('[data-tn="1"]','Daniela'); pg.fill('[data-tn="2"]','Joaquín')
    pg.screenshot(path=f'shots/{mode}_3trav.png'); pg.click('#wNext')
    for i in ['historia','cultura','ninos','gastronomia','naturaleza']: pg.click(f'[data-i={i}]')
    pg.screenshot(path=f'shots/{mode}_4int.png'); pg.click('#wNext')
    pg.fill('#bamt','6000'); pg.screenshot(path=f'shots/{mode}_5budget.png'); pg.click('#wNext')
    # v0.6: pantalla de carga del mago
    pg.wait_for_selector('#genScr', timeout=5000); pg.wait_for_timeout(450); pg.screenshot(path=f'shots/{mode}_5bgen.png')
    assert 'Praga y Viena' in pg.inner_text('#genScr h2'); assert pg.inner_text('#gtx').strip(), 'tip'
    if mode=='live': print('facts', pg.evaluate("document.querySelector('#gk').textContent"))
    pg.wait_for_selector('.thero', timeout=30000); pg.wait_for_timeout(800)
    pg.screenshot(path=f'shots/{mode}_6plan.png'); pg.screenshot(path=f'shots/{mode}_6planfull.png', full_page=True)
    # v0.12: viaje sin clima → estado vacío con «Buscar el clima»
    if mode=='live':
        assert not pg.query_selector('.wxempty') and pg.query_selector('.wxd'), 'con clima no hay estado vacío'
        pg.evaluate("cur.weather={}; renderPlan()"); assert pg.query_selector('.wxempty #wxRetry'), 'sin clima'
        pg.query_selector('.wxempty').screenshot(path=f'shots/{mode}_6wxempty.png')
        pg.click('#wxRetry'); pg.wait_for_selector('.wxd', timeout=8000); assert not pg.query_selector('.wxempty'), 'el clima se recupera'
        assert pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('tw.trips'))[0].weather).length")>0, 'clima guardado'
    else:
        assert pg.query_selector('.wxempty') and 'sin conexión' in pg.inner_text('.wxempty'), 'sin clima offline'
        pg.query_selector('.wxempty').screenshot(path=f'shots/{mode}_6wxempty.png')
        pg.click('#wxRetry'); pg.wait_for_function("document.querySelector('#wxRetry') && document.querySelector('#wxRetry').textContent.includes('Reintentar')", timeout=15000)
    if mode=='live':
        pg.wait_for_timeout(1200)
        assert pg.query_selector('#lm-all') and pg.query_selector('#lm-0') and pg.query_selector('#lm-1'), 'mapa del recorrido y uno por destino'
        assert len(pg.query_selector_all('#maps .legs li'))==1 and 'Praga → Viena' in pg.inner_text('#maps .legs'), 'tramos del recorrido'
        lf=pg.evaluate('window.__lf'); print('mapas', lf)
        assert len(pg.query_selector_all('details.lng'))==2, 'idioma y costumbres de Chequia y Austria'
        pg.click('details.lng >> nth=0 >> summary'); pg.wait_for_timeout(200)
        assert len(pg.query_selector_all('details.lng[open] .ph'))==12 and 'Děkuji' in pg.inner_text('details.lng[open]'), 'frases en checo'
        pg.query_selector('details.lng[open]').screenshot(path=f'shots/{mode}_6lang.png')
        assert set(lf['maps'])>={'lm-all','lm-0','lm-1'} and all('tile.openstreetmap.org' in t for t in lf['tiles']), 'mapas por destino con teselas de OSM'
        el=pg.query_selector('#maps'); el.scroll_into_view_if_needed(); pg.wait_for_timeout(300); el.screenshot(path=f'shots/{mode}_6maps.png')
    # swap & add booking
    pg.click('[data-swap]'); 
    for t in ['reservas','valijas','plata','alertas']:
        pg.click(f'.tab[data-t={t}]'); pg.wait_for_timeout(400)
        if t=='reservas':
            assert pg.query_selector('.bkempty #esMail') and pg.query_selector('.bkempty #esAdd'), 'reservas vacías ilustradas'
            pg.screenshot(path=f'shots/{mode}_7bkempty.png')
            pg.click('#esMail'); pg.wait_for_timeout(200); assert pg.query_selector('#mailTxt'), 'subir mail desde el estado vacío'; pg.click('.modal [data-close] >> nth=0'); pg.wait_for_timeout(200)
            pg.click('#esAdd'); pg.fill('#b_title','Aerolíneas AR1132'); pg.fill('#b_from','EZE'); pg.fill('#b_to','PRG'); pg.fill('#b_time','22:30'); pg.fill('#b_code','abc123')
            pg.screenshot(path=f'shots/{mode}_7bkform.png'); pg.click('#b_save'); pg.wait_for_timeout(300)
            pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(300)
            assert not pg.query_selector('.bkempty') and pg.query_selector('.card.list .bk'), 'con una reserva ya no está vacío'
            pg.click('#addBk'); pg.click('[data-bt=hotel]'); pg.fill('#b_title','Hotel Golden Well'); pg.fill('#b_endDate', pg.eval_on_selector('#b_date','e=>e.value')); pg.click('#b_save'); pg.wait_for_timeout(300); pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(300)
        pg.screenshot(path=f'shots/{mode}_8{t}.png', full_page=True)
    ow=pg.evaluate('document.documentElement.scrollWidth'); print('scrollWidth',ow)
    for t in ['plan','reservas','valijas','plata','alertas']:
        pg.click(f'.tab[data-t={t}]'); pg.wait_for_timeout(500); assert pg.evaluate(BADGE), 'numerito de alertas'; aa(pg,t)
    assert pg.evaluate("(()=>{const b=document.querySelector('.tab .badge');return getComputedStyle(b).backgroundColor})()")=='rgb(176, 66, 42)', 'numerito de alertas en coral firme'
    assert pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--teal-ink').trim()")=='#1b7268', 'tokens de texto AA'
    print('contraste AA ok (5 pestañas, claro y oscuro)')
    # v0.9: buscador global (mejora 10)
    pg.click('#searchBtn'); pg.wait_for_selector('#sq'); pg.wait_for_timeout(150)
    assert len(pg.query_selector_all('[data-sv]'))>=1, 'viajes sugeridos con la búsqueda vacía'
    pg.screenshot(path=f'shots/{mode}_8bsearch0.png')
    pg.fill('#sq','ABC123'); pg.wait_for_timeout(150)
    assert 'Aerolíneas AR1132' in pg.inner_text('#sOut') and pg.query_selector('#sOut mark'), 'reserva por código'
    pg.screenshot(path=f'shots/{mode}_8csearch.png')
    pg.keyboard.press('Enter'); pg.wait_for_timeout(500)
    assert pg.query_selector('.tab.on[data-t=reservas]') and pg.query_selector('.bk.hit'), 'lleva a la reserva resaltada'
    pg.screenshot(path=f'shots/{mode}_8dhit.png')
    pg.click('#searchBtn'); pg.fill('#sq','praga castillo'); pg.wait_for_timeout(150)
    if mode=='live':
        assert 'Castillo de Praga' in pg.inner_text('#sOut'), 'actividad'
        pg.click('#sOut [data-si]:has-text("Castillo de Praga") >> nth=0'); pg.wait_for_timeout(500)
        assert pg.query_selector('.tab.on[data-t=plan]') and pg.query_selector('.it.hit'), 'lleva a la actividad'
    else: pg.keyboard.press('Escape')
    pg.click('#searchBtn'); pg.fill('#sq','cargador'); pg.wait_for_timeout(150)
    assert 'valija' in pg.inner_text('#sOut').lower(), 'ítem de valija'
    pg.keyboard.press('Enter'); pg.wait_for_timeout(500); assert pg.query_selector('label.hit'), 'valija resaltada'
    pg.click('#searchBtn'); pg.fill('#sq','zzqx'); pg.wait_for_timeout(150); assert 'No encontré' in pg.inner_text('#sOut')
    pg.fill('#sq','día 2'); pg.wait_for_timeout(150); assert 'Día 2' in pg.inner_text('#sOut'); pg.keyboard.press('Enter'); pg.wait_for_timeout(500)
    assert pg.query_selector('article.day.hit'), 'día resaltado'
    print('scrollWidthSearch', pg.evaluate('document.documentElement.scrollWidth'))
    pg.click('.tab[data-t=plan]'); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_9planbk.png', full_page=True)
    pg.click('#themeBtn'); pg.wait_for_timeout(400); pg.screenshot(path=f'shots/{mode}_10dark.png')
    pg.click('#themeBtn'); pg.evaluate('window.scrollTo(0,0)')
    # v0.5: resumen, editar, duplicar
    pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_11summary.png')
    pg.click('#editTrip'); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_12edit.png')
    pg.click('[data-en="0"][data-d="-1"]'); pg.fill('#e_name','Europa en familia'); pg.click('[data-ei=shopping]'); pg.click('#e_save'); pg.wait_for_timeout(1200)
    assert 'Europa en familia' in pg.inner_text('.thero h1')
    nd=pg.evaluate('cur.days.length'); print('days after edit',nd)
    # v0.15 (mejora 16): color de acento por viaje
    NIGHT="getComputedStyle(document.documentElement).getPropertyValue('--night').trim()"
    assert pg.evaluate(NIGHT)=='#14213d' and not pg.evaluate("document.documentElement.classList.contains('acc')"), 'viaje sin color = noche y dorado'
    pg.click('#editTrip'); pg.wait_for_timeout(300); assert len(pg.query_selector_all('[data-eacc]'))==6 and pg.query_selector('[data-eacc=clasico].on'), 'selector de 6 colores'
    pg.click('[data-eacc=lavanda]'); assert pg.evaluate(NIGHT)=='#2a1f4a', 'vista previa al tocar'
    pg.query_selector('.accs').scroll_into_view_if_needed(); pg.screenshot(path=f'shots/{mode}_12bacc.png')
    pg.click('.modal [data-close] >> nth=0'); pg.wait_for_timeout(200); assert pg.evaluate(NIGHT)=='#14213d', 'cancelar vuelve al color guardado'
    pg.click('#editTrip'); pg.wait_for_timeout(300); pg.click('[data-eacc=selva]'); pg.click('#e_save'); pg.wait_for_timeout(600)
    assert pg.evaluate("cur.accent")=='selva' and pg.evaluate("JSON.parse(localStorage.getItem('tw.trips')).find(t=>t.id===cur.id).accent")=='selva', 'color guardado'
    assert pg.evaluate(NIGHT)=='#12372a', 'el viaje se tiñe de Selva'
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_12cselva.png')
    pg.evaluate(BADGE); aa(pg,'viaje con color Selva'); pg.click('.tab[data-t=valijas]'); pg.wait_for_timeout(400); aa(pg,'valijas Selva'); pg.click('.tab[data-t=plan]'); pg.wait_for_timeout(300)
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_12dselvadark.png'); pg.evaluate("setTheme('light')")
    # v0.17 (mejora 17): modo presentación
    pg.evaluate('window.scrollTo(0,0)'); pg.click('#presTrip'); pg.wait_for_timeout(700)
    nd=pg.evaluate('cur.days.length'); info=pg.evaluate("({n:document.querySelectorAll('#pres .ps').length,on:document.querySelector('#pres .ps.on').dataset.pi,c:document.querySelector('#pCount').textContent,bars:document.querySelectorAll('.pbars button').length,body:document.body.classList.contains('presing')})")
    print('pres', info); assert info['n']==nd+2 and info['on']=='0' and info['bars']==nd+2 and info['body'], 'presentación abre en la portada'
    pg.screenshot(path=f'shots/{mode}_23pcover.png')
    pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(650)
    d1=pg.evaluate("({on:document.querySelector('#pres .ps.on').dataset.pi,c:document.querySelector('#pCount').textContent,h:document.querySelector('#pres .ps.on h2').textContent,bg:getComputedStyle(document.querySelector('#pres .ps.on .pbg')).backgroundImage,li:document.querySelectorAll('#pres .ps.on .pl li').length})")
    print('pres day1', d1); assert d1['on']=='1' and d1['c']==f'Día 1 de {nd}' and d1['li']>=1, 'flecha → día 1'
    if mode=='live': assert 'url(' in d1['bg'], 'foto grande del día'
    pg.screenshot(path=f'shots/{mode}_23pday.png')
    assert not pg.evaluate(AAJS), 'contraste de la presentación'
    pg.click('#pres .ptap.nx'); pg.wait_for_timeout(300); assert pg.evaluate("PRES.i")==2, 'tocar a la derecha avanza'
    pg.click('#pres .ptap.pv'); pg.wait_for_timeout(300); assert pg.evaluate("PRES.i")==1, 'tocar a la izquierda retrocede'
    pg.mouse.move(320,500); pg.mouse.down(); pg.mouse.move(200,505); pg.mouse.move(60,510); pg.mouse.up(); pg.wait_for_timeout(300); assert pg.evaluate("PRES.i")==2, 'deslizar avanza'
    pg.mouse.move(60,500); pg.mouse.down(); pg.mouse.move(320,505); pg.mouse.up(); pg.wait_for_timeout(300); assert pg.evaluate("PRES.i")==1, 'deslizar retrocede'
    pg.click(f'.pbars [data-pgo="{nd+1}"]'); pg.wait_for_timeout(700); assert pg.evaluate("PRES.i")==nd+1 and pg.is_visible('#pres .ps.on [data-pgo="0"]'), 'saltar al final'
    pg.screenshot(path=f'shots/{mode}_23pend.png')
    pg.click('#pres .ps.on [data-pgo="0"]'); pg.wait_for_timeout(300); assert pg.evaluate("PRES.i")==0, 'ver de nuevo'
    pg.evaluate('PRES.dur=250'); pg.click('#pPlay'); pg.wait_for_timeout(700); pl=pg.evaluate("({i:PRES.i,play:document.querySelector('#pres').classList.contains('play'),b:document.querySelector('#pPlay').textContent})")
    print('pres play', pl); assert pl['i']>=2 and pl['play'] and pl['b']=='⏸', 'pasa solo'
    pg.click('#pPlay'); i0=pg.evaluate('PRES.i'); pg.wait_for_timeout(600); assert pg.evaluate('PRES.i')==i0, 'pausa'
    pg.evaluate('PRES.dur=7000'); pg.keyboard.press('End'); pg.wait_for_timeout(200); assert pg.evaluate('PRES.i')==nd+1; pg.keyboard.press('Home'); pg.wait_for_timeout(200); assert pg.evaluate('PRES.i')==0
    assert pg.evaluate('document.documentElement.scrollWidth')==390, 'presentación sin desborde'
    pg.evaluate("setTheme('dark')"); pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(650); pg.screenshot(path=f'shots/{mode}_23pdaydark.png'); pg.evaluate("setTheme('light')")
    h0=pg.evaluate('location.hash'); pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    assert not pg.query_selector('#pres') and not pg.evaluate("document.body.classList.contains('presing')") and pg.evaluate('location.hash')==h0, 'Escape cierra la presentación'
    pg.click('#presTrip'); pg.wait_for_timeout(400); pg.go_back(); pg.wait_for_timeout(500)
    assert not pg.query_selector('#pres') and pg.query_selector('.thero') and pg.evaluate('location.hash')==h0, 'atrás cierra la presentación y queda en el viaje'
    pg.click('#presTrip'); pg.wait_for_timeout(400); pg.click('#pres [data-pclose] >> nth=-1'); pg.wait_for_timeout(400); assert not pg.query_selector('#pres') and pg.evaluate('location.hash')==h0, 'botón cerrar'
    pg.click('#dupTrip'); pg.wait_for_timeout(700); pg.screenshot(path=f'shots/{mode}_13dup.png'); pg.click('[data-close]')
    pg.click('#goHome'); pg.wait_for_timeout(400); pg.screenshot(path=f'shots/{mode}_14home.png', full_page=True)
    assert not pg.evaluate("document.documentElement.classList.contains('acc')") and pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--night').trim()")=='#14213d', 'el inicio vuelve a noche y dorado'
    assert pg.evaluate("[...document.querySelectorAll('.tripcard')].every(e=>getComputedStyle(e).getPropertyValue('--tacc').trim()=='#9fd36b' && getComputedStyle(e).boxShadow.includes('159, 211, 107'))"), 'tarjetas del viaje con su color'
    aa(pg,'inicio'); pg.emulate_media(contrast='more'); pg.wait_for_timeout(200)
    assert pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--muted').trim()")=='#3a4654', 'más contraste si el sistema lo pide'
    pg.emulate_media(contrast='no-preference')
    pg.click('#goNews'); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_15news.png', full_page=True)
    pg.click('#backHome'); pg.click('#goBrands'); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_16brands.png', full_page=True)
    # v0.6: logo en Para marcas + descarga
    assert len(pg.query_selector_all('.logos .twlogo'))==3
    with pg.expect_download() as dl: pg.click('[data-logo=icon]')
    assert dl.value.suggested_filename=='travel-wizard-icono.svg'
    pg.click('#backHome'); pg.wait_for_timeout(1200)
    assert pg.query_selector('#nextFeat'), 'proximo viaje destacado'
    pg.screenshot(path=f'shots/{mode}_16bhero.png')
    pg.click('#nextFeat'); pg.wait_for_selector('.thero'); pg.click('#goHome'); pg.wait_for_timeout(300)
    pg.click('[data-idea="2"]'); pg.wait_for_timeout(1500); pg.screenshot(path=f'shots/{mode}_17idea.png')
    print('idea stops', pg.evaluate('wz.stops.map(s=>s.name+":"+s.nights+":"+s.lat)'))
    ow2=pg.evaluate('document.documentElement.scrollWidth'); print('scrollWidth2',ow2)
    # v0.10: navegación por la URL y botón atrás (mejora 11)
    H=lambda: pg.evaluate('location.hash')
    assert H()=='#/nuevo/0', 'hash del asistente'
    pg.click('#wNext'); pg.wait_for_timeout(150); pg.click('#wNext'); pg.wait_for_timeout(150)
    assert H()=='#/nuevo/2', H()
    pg.go_back(); pg.wait_for_timeout(300)
    assert H()=='#/nuevo/1' and pg.evaluate('wz.step')==1, 'atrás vuelve al paso anterior'
    pg.click('#wBack'); pg.wait_for_timeout(300)
    assert H()=='#/nuevo/0' and pg.evaluate('wz.step')==0, 'botón atrás del asistente'
    pg.go_back(); pg.wait_for_timeout(300)
    assert H()=='#/' and pg.query_selector('#newTrip'), 'atrás sale del asistente al inicio'
    pg.click('.tripcard >> nth=0'); pg.wait_for_selector('.thero'); tid=pg.evaluate('cur.id')
    assert H()==f'#/viaje/{tid}/plan', H()
    pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(200); pg.click('.tab[data-t=valijas]'); pg.wait_for_timeout(200)
    assert H()==f'#/viaje/{tid}/valijas', H()
    pg.go_back(); pg.wait_for_timeout(300)
    assert H()==f'#/viaje/{tid}/plan' and pg.query_selector('.tab.on[data-t=plan]'), 'de una pestaña, atrás vuelve al itinerario'
    pg.click('#searchBtn'); pg.wait_for_selector('#sq'); pg.go_back(); pg.wait_for_timeout(300)
    assert not pg.query_selector('#sq') and pg.query_selector('.thero'), 'atrás cierra el buscador sin salir del viaje'
    pg.click('#editTrip'); pg.wait_for_timeout(200); pg.click('.modal [data-close] >> nth=0'); pg.wait_for_timeout(300)
    assert not pg.query_selector('.modal') and H()==f'#/viaje/{tid}/plan', 'cerrar la ventana no deja entradas de más'
    pg.click('#searchBtn'); pg.fill('#sq','cargador'); pg.wait_for_timeout(150); pg.keyboard.press('Enter'); pg.wait_for_timeout(500)
    t1=pg.evaluate('cur.id'); assert H()==f'#/viaje/{t1}/valijas', ('el buscador lleva a la pestaña con su dirección', H())
    pg.go_back(); pg.wait_for_timeout(300); assert H()==f'#/viaje/{tid}/plan' and pg.evaluate('cur.id')==tid, H()
    pg.go_back(); pg.wait_for_timeout(300)
    assert H()=='#/' and pg.query_selector('#newTrip'), 'del viaje, atrás vuelve al inicio'
    pg.go_forward(); pg.wait_for_timeout(300); assert pg.query_selector('.thero') and pg.evaluate('cur.id')==tid, 'adelante'
    pg.click('#goHome'); pg.wait_for_timeout(300); pg.click('#goNews'); pg.wait_for_timeout(200); assert H()=='#/novedades'
    pg.go_back(); pg.wait_for_timeout(300); assert H()=='#/' and pg.query_selector('#newTrip'), 'atrás desde novedades'
    base=pg.evaluate("location.href.split('#')[0]")
    pg.goto(base+f'#/viaje/{tid}/plata'); pg.reload(); pg.wait_for_selector('.thero'); pg.wait_for_timeout(300)
    assert pg.query_selector('.tab.on[data-t=plata]') and pg.evaluate('cur.id')==tid, 'enlace directo a una pestaña'
    pg.screenshot(path=f'shots/{mode}_17bdeeplink.png')
    pg.goto(base+'#/viaje/noexiste/plan'); pg.reload(); pg.wait_for_timeout(500)
    assert H()=='#/' and pg.query_selector('#newTrip'), 'viaje inexistente vuelve al inicio'
    # v0.11 (mejora 12): transiciones entre pestañas y aparición escalonada
    pg.click(f'.tripcard[data-id="{tid}"]'); pg.wait_for_selector('.thero')
    assert pg.evaluate("document.querySelectorAll('.stg').length")>0, 'tarjetas escalonadas al entrar al viaje'
    pg.wait_for_timeout(1400); assert pg.evaluate("document.querySelectorAll('.stg,.tb-in').length")==0, 'las clases de animación se limpian'
    pg.click('.tab[data-t=valijas]')
    st=pg.evaluate("(()=>{const b=document.querySelector('#tabBody');return [b.classList.contains('tb-in'), b.style.getPropertyValue('--dir'), document.querySelector('.tind').style.getPropertyValue('--ti')]})()")
    assert st==[True,'1','2'], ('pestaña hacia la derecha', st)
    pg.wait_for_timeout(120); pg.screenshot(path=f'shots/{mode}_17cmid.png'); pg.wait_for_timeout(1300)
    pg.click('.tab[data-t=reservas]'); assert pg.evaluate("document.querySelector('#tabBody').style.getPropertyValue('--dir')")=='-1', 'pestaña hacia la izquierda'
    pg.wait_for_timeout(1300); pg.click('.tab[data-t=plan]'); pg.wait_for_timeout(1300)
    pg.click('[data-done="1:0"]'); assert pg.evaluate("document.querySelectorAll('.stg,.tb-in').length")==0, 'redibujar la misma pestaña no anima'
    pg.click('[data-done="1:0"]')
    pg.emulate_media(reduced_motion='reduce'); pg.click('.tab[data-t=alertas]')
    assert pg.evaluate("document.querySelectorAll('.stg,.tb-in').length")==0, 'reducir movimiento: sin animaciones'
    assert pg.evaluate("document.querySelector('.tind').style.getPropertyValue('--ti')")=='4'
    pg.emulate_media(reduced_motion='no-preference')
    pg.click('#goHome'); pg.click('#newTrip'); pg.click('[data-mode=uno]'); pg.wait_for_timeout(600); pg.go_back(); pg.wait_for_timeout(300)
    # v0.13 (mejora 14): escritorio / tablet horizontal en dos columnas con el mapa fijo
    pg.set_viewport_size({'width':1280,'height':900}); pg.click('#goHome'); pg.wait_for_timeout(300)
    pg.click(f'.tripcard[data-id="{tid}"]'); pg.wait_for_selector('#plan2'); pg.wait_for_timeout(1500)
    lay=pg.evaluate("(()=>{const d=document.querySelector('#days').getBoundingClientRect(),p=document.querySelector('#pside').getBoundingClientRect();return {cols:getComputedStyle(document.querySelector('#plan2')).gridTemplateColumns.split(' ').length,dr:d.right,pl:p.left,pos:getComputedStyle(document.querySelector('#pside')).position,nomap:document.querySelector('#plan2').classList.contains('nomap')}})()")
    print('desk layout', lay)
    if mode=='live':
        assert lay['cols']==2 and lay['dr']<=lay['pl'] and lay['pos']=='sticky' and not lay['nomap'], ('dos columnas', lay)
        assert len(pg.query_selector_all('.mapsw [data-msec]'))==3, 'selector de mapas: recorrido + 2 ciudades'
        pg.screenshot(path=f'shots/{mode}_19desk2col.png')
        pg.evaluate("window.scrollTo(0, document.querySelector('#days .day[data-di=\"2\"]').getBoundingClientRect().top+scrollY-200)"); pg.wait_for_timeout(500)
        st=pg.evaluate("[...document.querySelectorAll('#days .day.act')].map(a=>a.dataset.di).join(','), document.querySelector('#pside').getBoundingClientRect().top")
        st=pg.evaluate("({act:[...document.querySelectorAll('#days .day.act')].map(a=>a.dataset.di).join(','),top:Math.round(document.querySelector('#pside').getBoundingClientRect().top),sec:document.querySelector('.mapc.on').dataset.sec,lab:(document.querySelector('.mapc.on .mapday')||{}).textContent,icons:window.__lf.icons})")
        print('desk scroll', st)
        assert st['act']=='2' and st['sec']=='0' and 'Día 3' in st['lab'] and st['icons']>0 and st['top']<120, ('el mapa sigue al día', st)
        pg.screenshot(path=f'shots/{mode}_20deskscroll.png')
        last=pg.evaluate("cur.days.length-1"); lastStop=pg.evaluate("String(cur.days[cur.days.length-2].stop)")
        pg.evaluate(f"document.querySelector('#days .day[data-di=\"{last-1}\"] .dayh').click()"); pg.wait_for_timeout(200)
        assert pg.evaluate("document.querySelector('.mapc.on').dataset.sec")==lastStop, 'tocar un día cambia el mapa a su ciudad'
        pg.click('[data-msec=all]'); assert pg.evaluate("document.querySelector('.mapc.on').dataset.sec")=='all', 'chip Recorrido'
        pg.set_viewport_size({'width':1024,'height':768}); pg.wait_for_timeout(300)
        assert pg.evaluate("getComputedStyle(document.querySelector('#plan2')).gridTemplateColumns.split(' ').length")==2, 'tablet horizontal en dos columnas'
        print('scrollWidthTablet', pg.evaluate('document.documentElement.scrollWidth')); pg.screenshot(path=f'shots/{mode}_21tablet.png')
        pg.set_viewport_size({'width':390,'height':844}); pg.wait_for_timeout(300)
        mob=pg.evaluate("({cols:getComputedStyle(document.querySelector('#plan2')).display,maps:[...document.querySelectorAll('.mapc')].filter(s=>s.offsetHeight>0).length,chips:document.querySelector('.mapsw').offsetHeight})")
        assert mob['cols']=='block' and mob['maps']==3 and mob['chips']==0, ('en el celular todo sigue en una columna', mob)
        pg.set_viewport_size({'width':1280,'height':900}); pg.wait_for_timeout(300)
    else:
        pg.screenshot(path=f'shots/{mode}_19desk2col.png')
    pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(900); pg.screenshot(path=f'shots/{mode}_22deskres.png')
    print('scrollWidthDesk2', pg.evaluate('document.documentElement.scrollWidth'))
    pg.click('#goHome'); pg.wait_for_timeout(500); pg.screenshot(path=f'shots/{mode}_18desk.png')
    print('scrollWidthDesk', pg.evaluate('document.documentElement.scrollWidth'))
    # v0.19 (mejora 19): atajos de teclado en escritorio
    kb=pg.keyboard; pg.evaluate('document.activeElement&&document.activeElement.blur()')
    assert pg.is_visible('#goKeys'), 'enlace Atajos de teclado al pie (mouse)'
    h0=pg.evaluate('location.hash'); kb.press('Shift+Slash'); pg.wait_for_timeout(300)
    assert pg.query_selector('.keysm') and len(pg.query_selector_all('.keysm .kbg'))==3 and len(pg.query_selector_all('.keysm .kbr.off'))==7, '? abre la ayuda (pestañas apagadas en el inicio)'
    pg.screenshot(path=f'shots/{mode}_24keys.png')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(200); pg.screenshot(path=f'shots/{mode}_24keysdark.png'); pg.evaluate("setTheme('light')")
    kb.press('Escape'); pg.wait_for_timeout(400); assert not pg.evaluate("document.querySelector('#modalRoot').innerHTML.trim()") and pg.evaluate('location.hash')==h0, 'Esc cierra la ayuda'
    pg.click('#goKeys'); pg.wait_for_timeout(300); assert pg.query_selector('.keysm'); pg.click('.keysm [data-close]'); pg.wait_for_timeout(300)
    kb.press('/'); pg.wait_for_timeout(300)
    assert pg.evaluate("document.activeElement&&document.activeElement.id")=='sq', '/ abre el buscador con el cursor en el campo'
    kb.type('nh'); pg.wait_for_timeout(200); assert pg.input_value('#sq')=='nh' and pg.query_selector('#sq'), 'escribiendo no se disparan atajos'
    kb.press('Escape'); pg.wait_for_timeout(300); assert not pg.query_selector('#sq')
    kb.press('Control+k'); pg.wait_for_timeout(300); assert pg.query_selector('#sq'), 'Ctrl+K abre el buscador'
    kb.press('Escape'); pg.wait_for_timeout(300)
    th=pg.evaluate('document.documentElement.dataset.theme'); kb.press('t'); pg.wait_for_timeout(150)
    assert pg.evaluate('document.documentElement.dataset.theme')!=th, 'T cambia el tema'; kb.press('t'); pg.wait_for_timeout(150)
    kb.press('2'); pg.wait_for_timeout(200); assert pg.query_selector('.toast') and pg.query_selector('.hero'), '1–5 en el inicio avisa'
    pg.click('.tripcard'); pg.wait_for_selector('.thero'); pg.evaluate('document.activeElement&&document.activeElement.blur()')
    for n,t in [('3','valijas'),('5','alertas'),('2','reservas'),('4','plata'),('1','plan')]:
        kb.press(n); pg.wait_for_timeout(350)
        assert pg.evaluate("document.querySelector('.tab.on').dataset.t")==t, ('tecla',n,t)
        if t!='plan': assert pg.evaluate('location.hash').endswith('/'+t), ('URL con la pestaña',n)
    assert pg.get_attribute('.tab[data-t=valijas]','title')=='Valijas (tecla 3)'
    kb.press('3'); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_24tabkey.png')
    kb.press('Shift+Slash'); pg.wait_for_timeout(300); assert not pg.query_selector_all('.keysm .kbr.off'), 'en un viaje las pestañas se ven activas'
    kb.press('Escape'); pg.wait_for_timeout(300)
    kb.press('e'); pg.wait_for_timeout(300); assert pg.query_selector('.accs'), 'E abre Editar'
    kb.press('3'); pg.wait_for_timeout(200); assert pg.query_selector('.accs') and pg.evaluate("document.querySelector('.tab.on').dataset.t")=='valijas', 'con una ventana abierta no cambia de pestaña'
    kb.press('Escape'); pg.wait_for_timeout(400); assert not pg.query_selector('.accs') and pg.evaluate("document.documentElement.classList.contains('acc')"), 'Esc cierra Editar y el color sigue'
    kb.press('p'); pg.wait_for_timeout(400); assert pg.query_selector('#pres'), 'P presenta'
    kb.press('h'); pg.wait_for_timeout(200); assert pg.query_selector('#pres'), 'H no actúa dentro de la presentación'
    kb.press('Escape'); pg.wait_for_timeout(400); assert not pg.query_selector('#pres')
    kb.press('n'); pg.wait_for_timeout(500); assert pg.evaluate('location.hash').startswith('#/nuevo'), 'N abre el asistente'
    kb.press('n'); pg.wait_for_timeout(300); assert pg.evaluate('wz.step')==0
    inp=pg.query_selector('#sec input, .wz input, main input')
    if inp: inp.focus(); kb.type('h'); pg.wait_for_timeout(200); assert pg.evaluate('location.hash').startswith('#/nuevo'), 'escribir h en el asistente no sale'; pg.evaluate('document.activeElement.blur()')
    kb.press('h'); pg.wait_for_timeout(500); assert pg.query_selector('.hero'), 'H vuelve al inicio'
    kb.press('Escape'); pg.wait_for_timeout(200); assert pg.query_selector('.hero'), 'Esc sin ventana no hace nada'
    # v0.20 (mejora 20): ajustes
    pg.set_viewport_size({'width':390,'height':844}); pg.wait_for_timeout(300)
    assert pg.is_visible('#setBtn') and pg.evaluate('document.documentElement.scrollWidth')==390, 'engranaje en la barra sin desborde'
    kb.press('a'); pg.wait_for_timeout(300); assert pg.query_selector('.setm'), 'A abre Ajustes'
    kb.press('Escape'); pg.wait_for_timeout(300); assert not pg.query_selector('.setm')
    pg.click('#goSet'); pg.wait_for_timeout(300); assert pg.query_selector('.setm'), 'Ajustes desde el pie'
    pg.click('.modal [data-close]'); pg.wait_for_timeout(300)
    pg.click('#setBtn'); pg.wait_for_timeout(300)
    assert len(pg.query_selector_all('.setm .seg'))==4 and pg.query_selector('.setm #setCur')
    pg.screenshot(path=f'shots/{mode}_25ajustes.png')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(200); pg.screenshot(path=f'shots/{mode}_25ajustesdark.png'); pg.evaluate("setTheme('light')"); pg.wait_for_timeout(100)
    # tema automático sigue al sistema
    pg.click('[data-pref=theme] [data-v=auto]'); pg.wait_for_timeout(100)
    assert pg.evaluate('PREFS.theme')=='auto'
    pg.emulate_media(color_scheme='dark'); pg.wait_for_timeout(200); assert pg.evaluate('document.documentElement.dataset.theme')=='dark', 'automático → oscuro'
    pg.emulate_media(color_scheme='light'); pg.wait_for_timeout(200); assert pg.evaluate('document.documentElement.dataset.theme')=='light', 'automático → claro'
    pg.click('[data-pref=theme] [data-v=light]'); assert pg.evaluate('PREFS.theme')=='light'
    # unidades y hora
    pg.click('[data-pref=temp] [data-v=F]'); pg.click('[data-pref=dist] [data-v=mi]'); pg.click('[data-pref=clock] [data-v="12"]'); pg.wait_for_timeout(200)
    assert pg.get_attribute('[data-pref=clock] [data-v="12"]','aria-pressed')=='true'
    assert pg.evaluate("[deg(20),dist(100),hm('15:30'),hm('00:05'),hm('12:00'),hm('')]")==['68°F','62 mi','3:30 p. m.','12:05 a. m.','12:00 p. m.',''], 'formatos'
    pg.select_option('#setCur','EUR'); pg.wait_for_timeout(100); assert pg.evaluate('PREFS.cur')=='EUR'
    pg.click('.modal [data-close]'); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_selector('.hero'); pg.wait_for_timeout(300)
    assert pg.evaluate('[PREFS.temp,PREFS.dist,PREFS.clock,PREFS.cur,PREFS.theme]')==['F','mi','12','EUR','light'], 'los ajustes quedan guardados'
    pg.click('.tripcard'); pg.wait_for_selector('.thero'); pg.wait_for_timeout(500)
    if pg.evaluate("Object.keys(cur.weather||{}).length"):
        txt=pg.inner_text('#tabBody'); assert '°F' in txt and not re.search(r'\d°(?!F)',txt), 'temperaturas en °F'
    if pg.query_selector('#days .it .tm'): assert pg.query_selector('#days .it .tm .ap'), 'horas en 12 h en el itinerario'
    pg.screenshot(path=f'shots/{mode}_25plan12h.png')
    if pg.query_selector('#days .day'): pg.query_selector('#days .day').screenshot(path=f'shots/{mode}_25dia12h.png')
    pg.click('.tab[data-t=alertas]'); pg.wait_for_timeout(400)
    if pg.query_selector('.al .when'): assert 'm.' in pg.inner_text('.al .when'), 'alertas en 12 h'
    pg.click('#goHome'); pg.wait_for_timeout(400)
    kb.press('n'); pg.wait_for_timeout(400); assert pg.evaluate('wz.budget.cur')=='EUR', 'moneda por defecto en el asistente'
    kb.press('h'); pg.wait_for_timeout(400)
    # migración: quien tenía solo tw.theme conserva su tema
    pg.evaluate("localStorage.removeItem('tw.prefs'); localStorage.setItem('tw.theme','\"dark\"')"); pg.reload(); pg.wait_for_selector('.hero'); pg.wait_for_timeout(300)
    assert pg.evaluate('[PREFS.theme,document.documentElement.dataset.theme,PREFS.temp,PREFS.cur]')==['dark','dark','C','USD'], 'migración del tema viejo'
    pg.evaluate("setTheme('light')")
    # copia de todo, borrar todo y recuperar
    n=pg.evaluate('trips.length'); assert n>=1
    pg.click('#setBtn'); pg.wait_for_timeout(300)
    with pg.expect_download() as dl: pg.click('#setBak')
    bak=dl.value.path(); j=json.load(open(bak)); assert j['app']=='travelwizard' and len(j['trips'])==n and dl.value.suggested_filename.startswith('travel-wizard-copia-'), 'copia completa'
    pg.click('#dzGo'); pg.wait_for_timeout(200); assert pg.is_disabled('#dzOk'), 'borrar pide confirmar'
    pg.fill('#dzIn','borra'); assert pg.is_disabled('#dzOk'); pg.fill('#dzIn','BORRAR'); assert not pg.is_disabled('#dzOk')
    pg.screenshot(path=f'shots/{mode}_25borrar.png')
    pg.click('#dzNo'); pg.wait_for_timeout(200); assert pg.query_selector('#dzGo') and pg.evaluate('trips.length')==n, 'cancelar no borra'
    pg.click('#dzGo'); pg.fill('#dzIn','borrar'); kb.press('Enter'); pg.wait_for_timeout(800)
    assert pg.evaluate('trips.length')==0 and pg.query_selector('.tripsempty') and not pg.query_selector('#tour') and not pg.query_selector('.setm'), 'borrado total'
    assert pg.evaluate("localStorage.getItem('tw.trips')") is None and pg.evaluate("PREFS.temp")=='C'
    assert 'travelwizard' not in pg.evaluate("indexedDB.databases().then(d=>d.map(x=>x.name))"), 'adjuntos borrados'
    pg.screenshot(path=f'shots/{mode}_25vacio.png')
    pg.set_input_files('#impFile', bak); pg.wait_for_timeout(600)
    assert pg.evaluate('trips.length')==n and len(pg.query_selector_all('.tripcard'))>=1, 'la copia se recupera'
    pg.reload(); pg.wait_for_selector('.hero'); assert pg.evaluate('trips.length')==n and not pg.query_selector('#tour')
    pg.click('#searchBtn'); pg.fill('#sq','ajustes'); pg.wait_for_timeout(300); assert 'Ajustes' in pg.inner_text('.sheet'), 'Ajustes en el buscador'
    kb.press('Escape'); pg.wait_for_timeout(200)
    print('scrollWidthAjustes', pg.evaluate('document.documentElement.scrollWidth'))
    # v0.39 (mejora 37): sin permiso, los avisos no miran el viaje; tarjeta del inicio, ventana, Ajustes y cambio de idea
    pg.evaluate("cur=null; renderHome()"); pg.wait_for_timeout(300)
    assert pg.evaluate("PREFS.ads")=='' and pg.query_selector('#adAsk') and len(pg.query_selector_all('#adAsk [data-adset]'))==2, 'pregunta en el inicio'
    assert pg.evaluate("new Set([...document.querySelectorAll('#adAsk [data-adset]')].map(b=>{const c=getComputedStyle(b);return [c.backgroundColor,c.color,c.borderColor,c.fontSize].join()})).size")==1, 'las dos respuestas pesan lo mismo'
    T=pg.inner_text('.sponbox'); assert 'Llegá a familias y viajeros' in T and 'Chequia' not in T and 'Praga' not in T, ('sin permiso: texto general', T)
    pg.evaluate("""SPONSORS.push({id:'cs',title:'Solo CZ',text:'x',url:'https://example.com/1',where:['home','reservas','itinerario'],dest:['CZ','Praga']},{id:'cg',title:'Para todos',text:'x',url:'https://example.com/2',where:['home','reservas','itinerario']},{id:'cp',title:'Enchufe',text:'x',url:'https://example.com/3',where:['valijas'],pack:['adaptador','seguro','protector','powerbank']})""")
    PJ="""(()=>{const t=JSON.parse(JSON.stringify(trips[0])); t.recHide=[]; t.packHide=[]; const o={home:activeSponsors('home').map(x=>x.s.id), rec:Object.values(dayRecs(t)).map(x=>x.house?'house':x.s.id).sort(), pack:Object.values(packSpons(t)).length}; return o})()"""
    x=pg.evaluate(PJ); assert x=={'home':['cg'],'rec':['cg'],'pack':0}, ('sin respuesta = generales', x)
    assert 'no mira nada de tu viaje' in pg.evaluate("sponWhy([])") and 'data-adprefs' in pg.evaluate("sponWhy([])")
    pg.query_selector('#adAsk').scroll_into_view_if_needed(); pg.wait_for_timeout(200); pg.screenshot(path=f'shots/{mode}_50adask.png'); aa(pg,'tarjeta de avisos')
    print('scrollWidthAvisos', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.click('#adAsk [data-adprefs]'); pg.wait_for_timeout(300); T=pg.inner_text('.sheet')
    assert 'Todavía no elegiste' in T and 'viaje en familia' in T and 'presupuesto moderado' in T and 'ítems de la valija' in T and not pg.query_selector('[name=adpref]:checked'), ('muestra qué se usaría, sin nada premarcado', T)
    assert not any(n and n in T for n in pg.evaluate("trips[0].travelers.map(x=>x.name)")), 'sin nombres'
    pg.check('[name=adpref][value=trip]'); pg.wait_for_timeout(400)
    P=json.loads(pg.evaluate("localStorage.getItem('tw.prefs')")); assert P['ads']=='trip' and P['adsV']==1 and P['adsAt'], P
    assert 'según tu viaje' in pg.inner_text('#adState') and not pg.query_selector('#adAsk'), 'aplica al instante'
    pg.wait_for_timeout(3000); pg.screenshot(path=f'shots/{mode}_50adprefs.png'); pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(400); pg.screenshot(path=f'shots/{mode}_50adprefsD.png'); pg.evaluate("setTheme('light')")
    assert pg.evaluate("(()=>{const s=document.querySelector('.sheet');return s.scrollWidth<=s.clientWidth})()"), 'la ventana no desborda'
    x=pg.evaluate(PJ); assert x['home']==['cs','cg'] and 'cs' in x['rec'] and x['pack']==1, ('con permiso', x)
    pg.click('.sheet [data-close]'); pg.wait_for_timeout(300); pg.reload(); pg.wait_for_selector('.hero'); pg.wait_for_timeout(300); assert pg.evaluate("adsTrip()") and not pg.query_selector('#adAsk'), 'queda guardado'
    # si cambian los datos que se usan, se vuelve a preguntar; con «generales» no se insiste
    pg.evaluate("PREFS.adsV=0; renderHome()"); assert pg.evaluate("!adsTrip()") and pg.query_selector('#adAsk'), 'permiso viejo no vale'
    pg.click('#adAsk [data-adset=gen]'); pg.wait_for_timeout(300); assert pg.evaluate("PREFS.ads")=='gen' and not pg.query_selector('#adAsk')
    pg.evaluate("PREFS.adsV=0; renderHome()"); assert not pg.query_selector('#adAsk'), 'el no se respeta'
    # señal de privacidad del navegador: no pregunta y queda en generales
    pg.evaluate("PREFS.ads=''; Object.defineProperty(navigator,'globalPrivacyControl',{value:true,configurable:true}); renderHome()"); assert not pg.query_selector('#adAsk') and pg.evaluate("!adsTrip()")
    pg.evaluate("Object.defineProperty(navigator,'globalPrivacyControl',{value:undefined,configurable:true})")
    # Ajustes, buscador, aviso legal y dentro de un viaje
    pg.click('#setBtn'); pg.wait_for_timeout(300); assert 'Avisos generales' in pg.inner_text('.setm'); pg.click('#setAds'); pg.wait_for_timeout(300); pg.check('[name=adpref][value=gen]'); pg.wait_for_timeout(200); assert 'generales el' in pg.inner_text('#adState')
    pg.click('.sheet [data-legal]'); pg.wait_for_timeout(600); assert pg.evaluate('location.hash')=='#/legal/publicidad' and 'Elegiste avisos generales' in pg.inner_text('#lgBody')
    pg.click('#lgBody [data-adprefs]'); pg.wait_for_timeout(300); pg.check('[name=adpref][value=trip]'); pg.wait_for_timeout(200); assert 'Elegiste avisos según tu viaje' in pg.inner_text('#lgBody'), 'la página legal se actualiza'
    assert 'Elegiste avisos' not in pg.evaluate('lgDocHTML()'), 'la elección no va en la descarga'
    pg.click('.sheet [data-close]'); pg.wait_for_timeout(300); pg.evaluate("cur=null; renderHome(); openSearch()"); pg.wait_for_timeout(300); pg.fill('#sq','desactivar publicidad'); pg.wait_for_timeout(400); assert 'Elegir mis avisos' in pg.inner_text('#sOut'); pg.evaluate('closeModal()'); pg.wait_for_timeout(300)
    pg.click('.tripcard'); pg.wait_for_selector('.thero'); pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(500); pg.click('#tabBody .sponbox .sponwhy'); pg.click('#tabBody .sponbox [data-adprefs]'); pg.wait_for_timeout(300); pg.check('[name=adpref][value=gen]'); pg.wait_for_timeout(500)
    assert pg.query_selector('.tab.on[data-t=reservas]') and 'Llegá a' not in pg.inner_text('#tabBody .sponbox') and pg.query_selector('[name=adpref]'), 'cambia sin salir de la pestaña ni cerrar la ventana'
    pg.click('.sheet [data-close]'); pg.wait_for_timeout(300); pg.evaluate("PREFS.ads='trip'; PREFS.adsV=ADS_V; savePrefs(); SPONSORS.length=0; cur=null; renderHome()"); pg.wait_for_timeout(400)
    # v0.21 (mejora 23): sponsors segmentados por contexto (viaje de prueba: Praga + Viena, familia con un niño, historia/cultura/ninos/gastronomia/naturaleza, moderado)
    seg=pg.evaluate("(()=>{const t=trips[0];const g=tripSeg(t);return [g.kind,g.kids,g.level,g.month>0,g.places.length]})()")
    assert seg[:4]==['familia',True,'moderado',True] and seg[4]==2, ('contexto del viaje', seg)
    assert pg.evaluate("[travelKind({travelers:[{age:'adulto'}]}),travelKind({travelers:[{age:'adulto'},{age:'mayor'}]}),travelKind({travelers:[{age:'adulto'},{age:'adulto'},{age:'adolescente'}]})]")==['solo','pareja','amigos']
    # aviso propio con texto según el próximo viaje + «¿Por qué veo esto?»
    home=pg.inner_text('.sponbox'); assert 'familias con chicos que viajan a' in home and ('Chequia' in home or 'Praga' in home), ('aviso propio contextual', home)
    assert pg.evaluate("document.querySelector('.sponbox .sponwhyt').hidden")
    pg.click('.sponbox .sponwhy'); assert not pg.evaluate("document.querySelector('.sponbox .sponwhyt').hidden") and pg.get_attribute('.sponbox .sponwhy','aria-expanded')=='true'
    assert 'no usamos tu nombre' in pg.inner_text('.sponwhyt'), 'aclara que no usa datos personales'
    pg.query_selector('.sponbox').scroll_into_view_if_needed(); pg.query_selector('.sponbox').screenshot(path=f'shots/{mode}_26house.png')
    assert 'Gonzalo' not in pg.inner_text('.sponbox') and 'Joaquín' not in pg.inner_text('.sponbox'), 'sin nombres'
    # catálogo de prueba: uno coincide en mucho, otro no corresponde, otro general
    pg.evaluate('''SPONSORS.push(
      {id:'fam',title:'Seguro familiar',text:'Cobertura para toda la familia.',url:'https://example.com/a',emoji:'🛡️',where:['home','reservas'],dest:['CZ','Austria','Praga'],kind:['familia'],ints:['historia','playa'],level:['moderado','confort']},
      {id:'lujo',title:'Spa 5 estrellas',text:'Solo para lujo.',url:'https://example.com/b',level:['lujo']},
      {id:'solo',title:'Hostel',text:'Para viajar solo.',url:'https://example.com/c',kind:['solo']},
      {id:'mar',title:'Playa',text:'Solo Brasil.',url:'https://example.com/d',dest:['BR']},
      {id:'gen',title:'eSIM',text:'Para cualquier viaje.',url:'https://example.com/e',where:['reservas']})''')
    pg.click('.tripcard'); pg.wait_for_selector('.thero'); pg.wait_for_timeout(400)
    ids=pg.evaluate("activeSponsors('reservas').map(x=>x.s.id)"); assert ids==['fam','gen'], ('filtra y ordena por relevancia', ids)
    w=pg.evaluate("activeSponsors('reservas')[0].why"); assert w[0] in ('destino: Chequia','destino: Praga') and 'viaje en familia' in w and 'interés: historia' in w and 'presupuesto moderado' in w, w
    assert pg.evaluate("activeSponsors('valijas').length")==0, 'where respeta el lugar de la app'
    assert pg.evaluate("(()=>{const t=JSON.parse(JSON.stringify(trips[0]));t.travelers=[{name:'',age:'adulto'}];const g=tripSeg(t);return SPONSORS.filter(s=>sponsorMatch(s,g,'reservas',D.today())).map(s=>s.id)})()")==['solo','gen'], 'cambia con quiénes viajan'
    pg.evaluate("SPONSORS.push({id:'old',title:'Vencido',text:'x',url:'https://example.com/f',to:'2020-01-01'},{id:'mes',title:'Mes',text:'x',url:'https://example.com/g',months:[((+trips[0].start.slice(5,7))%12)+1]})")
    assert pg.evaluate("activeSponsors('alertas').map(x=>x.s.id)")==[], 'fechas de campaña y mes del viaje'
    cnt=pg.evaluate("(()=>{const c={};for(let i=0;i<400;i++){const k=pickSponsor(activeSponsors('reservas')).s.id;c[k]=(c[k]||0)+1}return c})()")
    assert cnt.get('fam',0)>cnt.get('gen',0)*5, ('el más relevante sale más', cnt)
    pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(500)
    box=pg.query_selector('#tabBody .sponbox'); assert box and 'Patrocinado' in box.text_content(), 'aviso marcado como Patrocinado'
    assert pg.get_attribute('#tabBody .sponbox a.spon','rel')=='noopener sponsored'
    pg.click('#tabBody .sponwhy'); t=pg.inner_text('#tabBody .sponwhyt')
    assert t.startswith('Lo ves por:') or 'aviso general' in t, t
    box.scroll_into_view_if_needed(); pg.wait_for_timeout(200); box.screenshot(path=f'shots/{mode}_26reservas.png')
    aa(pg,'sponsor con ¿por qué veo esto?')
    assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.click('.tab[data-t=valijas]'); pg.wait_for_timeout(400); assert 'Tu marca acá' in pg.inner_text('#tabBody .sponbox'), 'sin coincidencias queda el aviso propio'
    pg.click('#goHome'); pg.wait_for_timeout(400); pg.click('#goBrands'); pg.wait_for_timeout(400)
    assert len(pg.query_selector_all('.segs .seg1'))==6, 'segmentación explicada en Para marcas'
    pg.screenshot(path=f'shots/{mode}_26marcas.png', full_page=True)
    print('scrollWidthSponsors', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    # v0.22 (mejora 24): «Recomendado por» dentro del itinerario
    assert 'Sumar al día' in pg.inner_text('.fmts'), 'Para marcas ya no dice próximamente'
    pg.click('#backHome'); pg.wait_for_timeout(500); pg.click('.tripcard'); pg.wait_for_selector('.thero'); pg.click('.tab[data-t=plan]'); pg.wait_for_timeout(500)
    pg.evaluate("cur.recHide=[]; saveCur(); renderPlan()"); pg.wait_for_timeout(200)
    hs=pg.query_selector_all('#days .it.rec'); assert len(hs)==1 and hs[0].get_attribute('data-rec')=='house' and 'ESPACIO DISPONIBLE' in hs[0].inner_text().upper(), 'sin sponsors del itinerario: un solo espacio propio'
    hs[0].scroll_into_view_if_needed(); hs[0].screenshot(path=f'shots/{mode}_27house.png')
    pg.click('#days [data-rechide=house]'); pg.wait_for_timeout(300)
    assert not pg.query_selector('#days .it.rec') and pg.evaluate("cur.recHide")==['house'], 'ocultar el espacio propio'
    pg.evaluate("""cur.recHide=[]; SPONSORS.push(
      {id:'r1',brand:'Trattoria Moldava',title:'Cena bohemia junto al río',text:'Cocina checa de autor con menú para chicos.',url:'https://example.com/r1',cta:'Reservar mesa',cat:'restaurante',time:'20:00',address:'Malá Strana',where:['itinerario'],dest:['Praga'],kind:['familia']},
      {id:'r2',brand:'Danubio Tours',title:'Paseo en barco por el Danubio',text:'Salida de 2 horas con audioguía en español.',url:'https://example.com/r2',cat:'excursion',where:['itinerario'],dest:['Viena']},
      {id:'r3',brand:'Cristal de Bohemia',title:'Taller de cristal',text:'Mirá cómo se sopla el vidrio.',url:'https://example.com/r3',cat:'tienda',where:['itinerario'],dest:['CZ']},
      {id:'r4',brand:'Playa Sol',title:'Solo Brasil',text:'x',url:'https://example.com/r4',cat:'tienda',where:['itinerario'],dest:['BR']},
      {id:'r5',brand:'Lujo',title:'Solo lujo',text:'x',url:'https://example.com/r5',cat:'restaurante',where:['itinerario'],level:['lujo']}); saveCur(); renderPlan()""")
    pg.wait_for_timeout(300)
    R=pg.evaluate("(()=>{const r=dayRecs(cur);return Object.entries(r).map(([di,x])=>[+di,x.house?'house':x.s.id,cur.stops[cur.days[di].stop].name,cur.days[di].kind])})()")
    print('recs', R)
    assert R and all(x[1] in ('r1','r2','r3') for x in R), ('solo las que corresponden', R)
    for di,i,city,kind in R: assert (i in ('r1','r3') and city=='Praga') or (i=='r2' and city=='Viena'), ('en la ciudad del día', R)
    assert len(set(x[1] for x in R))==len(R) and all(b[0]-a[0]>=2 for a,b in zip(R,R[1:])) and len(R)<=-(-pg.evaluate('cur.days.length')//3) and all(x[3]!='regreso' for x in R), ('frecuencia', R)
    assert pg.evaluate("JSON.stringify(Object.values(dayRecs(cur)).map(x=>x.s.id))===JSON.stringify(Object.values(dayRecs(cur)).map(x=>x.s.id))"), 'elección fija'
    els=pg.query_selector_all('#days .it.rec'); assert len(els)==len(R)
    e=els[0]; tx=e.inner_text(); assert 'RECOMENDADO POR' in tx.upper() and 'PATROCINADO' in tx.upper(), tx
    assert e.query_selector('a[rel="noopener sponsored"]'), 'enlace marcado como sponsored'
    di0=int(e.evaluate("el=>el.closest('.day').dataset.di")); rid=e.get_attribute('data-rec')
    e.query_selector('.sponwhy').click(); assert 'Lo ves por:' in e.inner_text() and 'destino:' in e.inner_text(), 'por qué veo esto en el itinerario'
    e.scroll_into_view_if_needed(); pg.wait_for_timeout(200); e.screenshot(path=f'shots/{mode}_27rec.png')
    aa(pg,'recomendado en el itinerario')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(300); pg.query_selector('#days .it.rec').scroll_into_view_if_needed(); pg.query_selector('#days .it.rec').screenshot(path=f'shots/{mode}_27recDark.png'); pg.evaluate("setTheme('light')")
    # sumar al día
    n0=pg.evaluate(f"cur.days[{di0}].items.length"); pg.click(f'#days .it.rec[data-rec={rid}] [data-recadd]'); pg.wait_for_timeout(300)
    assert pg.evaluate(f"cur.days[{di0}].items.length")==n0+1 and not pg.query_selector(f'#days .it.rec[data-rec={rid}]'), 'se suma y deja de recomendarse'
    spn=pg.query_selector(f'#days .day[data-di="{di0}"] .tag.spn'); assert spn and 'Patrocinado' in spn.inner_text(), 'la actividad sumada queda marcada'
    assert pg.evaluate(f"(()=>{{const p=cur.pool[cur.days[{di0}].stop].find(p=>p.spon==='{rid}');return !!p&&p.cost===null&&cur.days[{di0}].items.some(x=>x.ref===p.id)}})()"), 'guardada en el día'
    assert 'undefined' not in pg.inner_text(f'#days .day[data-di="{di0}"]')
    assert not pg.query_selector(f'#days .day[data-di="{di0}"] .it.rec'), 'un día con una sumada no recibe otra'
    pg.query_selector(f'#days .day[data-di="{di0}"]').scroll_into_view_if_needed(); pg.query_selector(f'#days .day[data-di="{di0}"]').screenshot(path=f'shots/{mode}_27sumado.png')
    # no me interesa
    if pg.query_selector('#days .it.rec'):
        r2=pg.get_attribute('#days .it.rec','data-rec'); pg.click('#days .it.rec [data-rechide]'); pg.wait_for_timeout(300)
        assert r2 in pg.evaluate('cur.recHide') and not pg.query_selector(f'#days .it.rec[data-rec={r2}]'), 'no me interesa'
    assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.reload(); pg.wait_for_selector('#days .day'); pg.wait_for_timeout(300)
    assert pg.query_selector(f'#days .day[data-di="{di0}"] .tag.spn') and not pg.query_selector(f'#days .it.rec[data-rec={rid}]'), 'queda guardado al recargar'
    assert pg.evaluate(f"cur.days.some(d=>d.items.some(x=>(cur.pool[d.stop]||[]).some(p=>p.id===x.ref&&p.spon==='{rid}')))")
    t0=pg.evaluate("(()=>{const t=JSON.parse(JSON.stringify(cur));t.days=schedule(t);return t.days.some(d=>d.items.some(x=>(t.pool[d.stop]||[]).some(p=>p.id===x.ref&&p.spon)))})()"); assert not t0, 'rearmar no agrega patrocinados solos'
    print('scrollWidthRec', pg.evaluate('document.documentElement.scrollWidth'))
    # v0.23 (mejora 25): ítems patrocinados en la valija, al lado del ítem que corresponde
    pg.click('.tab[data-t=valijas]'); pg.wait_for_timeout(400)
    pg.evaluate("cur.packHide=[]; saveCur(); renderPacking()"); pg.wait_for_timeout(200)
    assert pg.evaluate("[packKeyOf('Protector solar'),packKeyOf('Adaptador de enchufe universal'),packKeyOf('Seguro de viaje impreso / en el celular'),packKeyOf('Power bank'),packKeyOf('Pijama')]")==['protector','adaptador','seguro','powerbank',None]
    hs=pg.query_selector_all('#tabBody .pkspon'); assert len(hs)==1 and hs[0].get_attribute('data-pkspon')=='house' and 'ESPACIO DISPONIBLE' in hs[0].inner_text().upper(), 'sin sponsors de la valija: un solo espacio propio'
    assert pg.query_selector('#tabBody .sponbox'), 'el aviso de la pestaña sigue'
    hs[0].scroll_into_view_if_needed(); hs[0].screenshot(path=f'shots/{mode}_28house.png')
    pg.click('#tabBody [data-pkhide=house]'); pg.wait_for_timeout(300)
    assert not pg.query_selector('#tabBody .pkspon') and pg.evaluate("cur.packHide")==['house'], 'ocultar el espacio propio de la valija'
    pg.evaluate("""cur.packHide=[]; SPONSORS.push(
      {id:'p1',brand:'Enchufá',title:'Adaptador universal con USB-C',text:'Sirve en más de 150 países.',url:'https://example.com/p1',cta:'Ver adaptador',where:['valijas'],pack:'adaptador',dest:['CZ']},
      {id:'p2',brand:'Cubrí',title:'Seguro de viaje familiar',text:'Una sola póliza para toda la familia.',url:'https://example.com/p2',where:['valijas'],pack:['seguro'],kind:['familia']},
      {id:'p3',brand:'Sol',title:'Solo Brasil',text:'x',url:'https://example.com/p3',where:['valijas'],pack:'protector',dest:['BR']},
      {id:'p4',brand:'Carga',title:'Power bank 20.000 mAh',text:'Carga dos celulares.',url:'https://example.com/p4',where:['valijas'],pack:'powerbank'},
      {id:'p5',brand:'Lujo',title:'Solo lujo',text:'x',url:'https://example.com/p5',where:['valijas'],pack:'tarjeta',level:['lujo']},
      {id:'p6',brand:'Otro',title:'Otro adaptador',text:'x',url:'https://example.com/p6',where:['valijas'],pack:'adaptador'},
      {id:'p7',brand:'Pies',title:'Zapatillas',text:'x',url:'https://example.com/p7',where:['valijas'],pack:'calzado'}); saveCur(); renderPacking()""")
    pg.wait_for_timeout(300)
    S=pg.evaluate("(()=>{const r=packSpons(cur);return Object.entries(r).map(([id,x])=>[id,x.key,x.item,x.house?'house':x.s.id])})()")
    print('pack', S)
    assert 0<len(S)<=3 and all(x[3] not in ('p3','p5','house') for x in S), ('solo los que corresponden', S)
    assert len(set(x[1] for x in S))==len(S) and len(set(x[3] for x in S))==len(S), ('uno por ítem y por marca', S)
    assert pg.evaluate("activeSponsors('valijas').every(x=>!x.s.pack)"), 'los de ítem no van a la tarjeta de la pestaña'
    if any(x[1]=='adaptador' for x in S):
        cnt=pg.evaluate("(()=>{const c={},t=JSON.parse(JSON.stringify(cur));for(let i=0;i<300;i++){t.id='x'+i;const r=Object.values(packSpons(t)).find(x=>x.key==='adaptador');c[r.s.id]=(c[r.s.id]||0)+1}return c})()")
        print('adaptador', cnt); assert cnt.get('p1',0)>cnt.get('p6',0)*5, ('el más relevante sale más', cnt)
    assert S==pg.evaluate("(()=>{const r=packSpons(cur);return Object.entries(r).map(([id,x])=>[id,x.key,x.item,x.house?'house':x.s.id])})()"), 'elección fija'
    els=pg.query_selector_all('#tabBody .pkspon'); assert len(els)==len(S)
    for e in els:
        prev=e.evaluate("el=>el.previousElementSibling.querySelector('span').textContent"); sid=e.get_attribute('data-pkspon')
        assert any(x[3]==sid and x[2]==prev for x in S), ('al lado de su ítem', sid, prev)
    e=els[0]; tx=e.inner_text(); assert 'SUGERIDO POR' in tx.upper() and 'PATROCINADO' in tx.upper(), tx
    assert e.query_selector('a[rel="noopener sponsored"]'), 'enlace a la marca marcado como sponsored'
    e.query_selector('.sponwhy').click(); assert 'en tu lista:' in e.inner_text(), 'por qué veo esto en la valija'
    e.scroll_into_view_if_needed(); pg.wait_for_timeout(200); e.screenshot(path=f'shots/{mode}_28item.png')
    aa(pg,'sugerido en la valija')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(300); pg.query_selector('#tabBody .pkspon').scroll_into_view_if_needed(); pg.query_selector('#tabBody .pkspon').screenshot(path=f'shots/{mode}_28itemDark.png'); aa(pg,'sugerido en la valija oscuro'); pg.evaluate("setTheme('light')"); pg.wait_for_timeout(200)
    # tildar el ítem lo saca
    first=S[0]; pg.click(f'#tabBody input[data-pk$="|{first[0]}"]'); pg.wait_for_timeout(300)
    assert not pg.query_selector(f'#tabBody .pkspon[data-pkspon={first[3]}]'), 'tildado: ya no se sugiere'
    pg.click(f'#tabBody input[data-pk$="|{first[0]}"]'); pg.wait_for_timeout(300)
    assert pg.query_selector(f'#tabBody .pkspon[data-pkspon={first[3]}]'), 'destildado: vuelve'
    # no me interesa
    r2=pg.get_attribute('#tabBody .pkspon','data-pkspon'); pg.click('#tabBody .pkspon [data-pkhide]'); pg.wait_for_timeout(300)
    assert r2 in pg.evaluate('cur.packHide') and not pg.query_selector(f'#tabBody .pkspon[data-pkspon={r2}]'), 'no me interesa en la valija'
    assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.reload(); pg.wait_for_selector('.thero'); pg.click('.tab[data-t=valijas]'); pg.wait_for_timeout(400)
    assert r2 in pg.evaluate('cur.packHide') and not pg.query_selector(f'#tabBody .pkspon[data-pkspon={r2}]'), 'queda oculto al recargar'
    pg.click('#goHome'); pg.wait_for_timeout(400); pg.click('#goBrands'); pg.wait_for_timeout(400)
    assert 'Sugerido en la valija' in pg.inner_text('.fmts'), 'formato en Para marcas'
    print('scrollWidthPack', pg.evaluate('document.documentElement.scrollWidth'))
    # v0.24 (mejora 26): medición propia y anónima de vistas y clics por aviso
    assert pg.query_selector('#adRep'), 'sección Medición en Para marcas'
    pg.evaluate("localStorage.removeItem('tw.adstats'); AD_SEEN.clear()")
    assert pg.evaluate("SPONSORS.length")==0  # se recargó: catálogo de prueba de nuevo
    pg.evaluate("""SPONSORS.push({id:'m1',brand:'Carga',title:'Power bank 20.000 mAh',text:'Carga dos celulares.',url:'https://example.com/m1',where:['valijas'],pack:'powerbank'},
      {id:'m2',brand:'Trattoria Moldava',title:'Cena bohemia',text:'Cocina checa.',url:'https://example.com/m2',cat:'restaurante',where:['itinerario'],dest:['CZ']}); cur&&(cur.recHide=[],cur.packHide=[])""")
    pg.click('#backHome'); pg.wait_for_timeout(500); pg.click('.tripcard'); pg.wait_for_selector('.thero'); pg.click('.tab[data-t=valijas]'); pg.wait_for_timeout(400)
    el=pg.query_selector('#tabBody .pkspon'); sid=el.get_attribute('data-adid'); assert el.get_attribute('data-adplace')=='valija'
    el.scroll_into_view_if_needed(); pg.wait_for_timeout(400)
    assert not pg.evaluate(f"(adLoad().s['{sid}']||{{p:{{}}}}).p.valija"), 'menos de 1 segundo a la vista: no cuenta'
    pg.wait_for_timeout(1000)
    assert pg.evaluate(f"adLoad().s['{sid}'].p.valija.imp")==1, 'vista contada después de 1 s'
    assert pg.evaluate(f"adLoad().s['{sid}'].d[D.today()].imp")==1 and pg.evaluate(f"adLoad().s['{sid}'].brand")
    pg.evaluate("renderPacking()"); pg.wait_for_timeout(300); pg.query_selector(f'#tabBody .pkspon[data-adid={sid}]').scroll_into_view_if_needed(); pg.wait_for_timeout(1300)
    assert pg.evaluate(f"adLoad().s['{sid}'].p.valija.imp")==1, 'una vez cada 30 minutos'
    pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(1300)
    bx=pg.query_selector('#tabBody .sponbox'); top=bx.evaluate("e=>e.getBoundingClientRect().top")
    if top>900: assert not pg.evaluate("Object.values(adLoad().s).some(r=>r.p.valijas)"), 'fuera de pantalla no cuenta'
    pg.evaluate(f"(()=>{{const a=document.querySelector('#tabBody .pkspon[data-adid={sid}] a[data-spon]');a.addEventListener('click',e=>e.preventDefault());a.click()}})()")
    assert pg.evaluate(f"adLoad().s['{sid}'].p.valija.clk")==1, 'clic contado'
    pg.click(f'#tabBody .pkspon[data-adid={sid}] [data-pkhide]'); pg.wait_for_timeout(300)
    assert pg.evaluate(f"adLoad().s['{sid}'].p.valija.hide")==1, 'ocultado contado'
    assert pg.evaluate("document.cookie")=='' and pg.evaluate("AD_ENDPOINT===''&&AD_PEND.length===0"), 'sin cookies y nada sale del teléfono'
    raw=pg.evaluate("localStorage.getItem('tw.adstats')"); assert 'Gonzalo' not in raw and 'Joaqu' not in raw and pg.evaluate("cur.id") not in raw, 'sin nombres ni ids del viaje'
    # itinerario: sumar al día cuenta
    pg.click('.tab[data-t=plan]'); pg.wait_for_timeout(500)
    rec=pg.query_selector('#days .it.rec[data-adid]:not([data-adid=house])')
    if rec:
        rid=rec.get_attribute('data-adid'); pg.click(f'#days .it.rec[data-adid={rid}] [data-recadd]'); pg.wait_for_timeout(300)
        assert pg.evaluate(f"adLoad().s['{rid}'].p.itinerario.add")==1, 'sumado contado'
    # reporte en Para marcas
    pg.click('#goHome'); pg.wait_for_timeout(500); pg.click('#goBrands'); pg.wait_for_timeout(400)
    pg.query_selector('#adRep').scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    row=pg.query_selector(f'#adRep tr[data-adrow={sid}]'); assert row, 'fila del aviso en el reporte'
    tds=[x.inner_text() for x in row.query_selector_all('td')]; assert tds[1:]==['1','1','100 %'], tds
    assert 'Valija (al lado del ítem) 1/1' in tds[0] and 'ocultado 1' in tds[0], tds[0]
    pg.query_selector('#adRep').screenshot(path=f'shots/{mode}_29report.png')
    aa(pg,'reporte de medición')
    with pg.expect_download() as dl: pg.click('#adCsv')
    csv=open(dl.value.path(),encoding='utf-8-sig').read(); assert csv.startswith('tipo,aviso_id,marca') and sid in csv and dl.value.suggested_filename.startswith('travel-wizard-medicion-todos-'), csv[:200]
    pg.select_option('#adWho', sid); pg.wait_for_timeout(200)
    assert len(pg.query_selector_all('#adRep tbody tr'))==1, 'reporte de un solo anunciante'
    with pg.expect_download() as dl: pg.click('#adCsv')
    csv=open(dl.value.path(),encoding='utf-8-sig').read(); ids={l.split(',')[1] for l in csv.strip().split('\n')[1:]}
    assert ids=={sid} and f'lugar,{sid}' in csv and f'dia,{sid}' in csv, ('CSV solo de ese anunciante', ids)
    with pg.expect_download() as dl: pg.click('#adJson')
    j=json.load(open(dl.value.path())); assert [x['id'] for x in j['avisos']]==[sid] and j['avisos'][0]['total']['imp']==1 and 'criterio_vista' in j
    pg.evaluate("document.documentElement.setAttribute('data-theme','dark')"); pg.wait_for_timeout(200); pg.query_selector('#adRep').screenshot(path=f'shots/{mode}_29reportDark.png'); aa(pg,'reporte de medición oscuro'); pg.evaluate("setTheme('light')")
    pg.click('#adReset'); pg.wait_for_timeout(200); pg.click('#cfOk'); pg.wait_for_timeout(300)
    assert pg.query_selector('#adEmpty') and pg.evaluate("localStorage.getItem('tw.adstats')") is None, 'reiniciar contadores'
    print('scrollWidthMedicion', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    # v0.25 (mejora 27): enlaces de afiliado configurables desde un solo lugar (AFFILIATES)
    assert len(pg.query_selector_all('#affSec tr[data-affrow]'))==7, 'tabla de programas en Para marcas'
    assert 'Sin código' in pg.inner_text('#affSec tr[data-affrow=booking]') and 'Falta empresa' in pg.inner_text('#affSec tr[data-affrow=seguro]')
    pg.evaluate("localStorage.removeItem('tw.affstats')")
    pg.click('#backHome'); pg.wait_for_timeout(500); pg.click('.tripcard'); pg.wait_for_selector('.thero'); pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(400)
    h=pg.get_attribute('#tabBody a[data-aff=booking]','href'); assert 'booking.com/searchresults' in h and 'aid=' not in h, h
    assert pg.get_attribute('#tabBody a[data-aff=booking]','rel')=='noopener' and 'comisión' not in pg.inner_text('#tabBody'), 'sin código: enlace común y sin aviso'
    assert not pg.query_selector('#tabBody a[data-aff=skyscanner]') and pg.query_selector('#bkMore a[data-aff=rentalcars]'), 'autos sí, Skyscanner solo con código'
    assert not pg.query_selector('#tabBody a[data-aff=seguro]'), 'seguro sin empresa no aparece'
    pg.evaluate("""AFFILIATES.booking.id='TEST123'; AFFILIATES.skyscanner.id='SKY9'; AFFILIATES.getyourguide.id='GYG7';
      Object.assign(AFFILIATES.seguro,{name:'Seguros Prueba',tpl:'https://seguros.example.com/cotizar?destino={q}&desde={a}&hasta={b}',param:'ref',id:'TW'}); renderBookings()""")
    pg.wait_for_timeout(300)
    h=pg.get_attribute('#tabBody a[data-aff=booking]','href'); assert 'aid=TEST123' in h and 'checkin=' in h, h
    assert 'sponsored' in pg.get_attribute('#tabBody a[data-aff=booking]','rel') and 'comisión, sin costo extra' in pg.inner_text('#tabBody .srcnote')
    assert 'associateid=SKY9' in pg.get_attribute('#tabBody a[data-aff=skyscanner]','href')
    if pg.evaluate('!!isIntl(cur)'):
        hs=pg.get_attribute('#bkCmp a[data-aff=seguro]','href'); assert 'ref=TW' in hs and 'destino=' in hs and 'desde=' in hs, hs
    elif pg.evaluate('cmpIntl(cur)===false'): assert not pg.query_selector('#tabBody a[data-aff=seguro]'), 'seguro solo en viajes internacionales'
    assert pg.get_attribute('#tabBody a[data-aff=airbnb]','rel')=='noopener', 'Airbnb sin programa: nunca sponsored'
    assert 'partner_id=GYG7' in pg.evaluate("affAttrs('https://www.getyourguide.com/s/?q=Praga%20tour','itinerario')"), 'URLs guardadas suman el código al mostrarse'
    assert 'data-aff' not in pg.evaluate("affAttrs('https://es.wikipedia.org/wiki/Praga','itinerario')")
    pg.query_selector('#bkMore').scroll_into_view_if_needed(); pg.wait_for_timeout(200)
    pg.screenshot(path=f'shots/{mode}_30affReservas.png'); aa(pg,'reservas con afiliados')
    pg.evaluate("(()=>{const a=document.querySelector('#tabBody a[data-aff=booking]'); a.addEventListener('click',e=>e.preventDefault()); a.click(); a.click();})()")
    st=json.loads(pg.evaluate("localStorage.getItem('tw.affstats')")); assert st['k']['booking']['reservas']==2, st
    raw=json.dumps(st); assert 'Praga' not in raw and 'Gonzalo' not in raw, 'sin datos del viaje'
    pg.click('#goHome'); pg.wait_for_timeout(500); pg.click('#goBrands'); pg.wait_for_timeout(400)
    row=pg.inner_text('#affSec tr[data-affrow=booking]'); assert 'Activo' in row and 'Reservas 2' in row and row.strip().endswith('2'), row
    pg.query_selector('#affSec').screenshot(path=f'shots/{mode}_31affMarcas.png'); aa(pg,'programas de afiliados')
    pg.evaluate("document.documentElement.setAttribute('data-theme','dark')"); pg.wait_for_timeout(200); pg.query_selector('#affSec').screenshot(path=f'shots/{mode}_31affMarcasDark.png'); aa(pg,'programas de afiliados oscuro'); pg.evaluate("setTheme('light')")
    print('scrollWidthAfiliados', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    # v0.26 (pedido de Gonzalo): botón para instalar y brújula interactiva
    pg.click('#goHome'); pg.wait_for_timeout(500)
    assert pg.is_visible('#instHero') and pg.is_visible('#instBtn'), 'botón instalar visible (no instalada, fuera de Claude)'
    pg.click('#instHero'); pg.wait_for_timeout(300)
    assert len(pg.query_selector_all('#instSteps li'))==3, 'sin aviso del navegador: pasos para instalar'
    pg.screenshot(path=f'shots/{mode}_32install.png'); aa(pg,'ayuda para instalar'); pg.click('[data-close]'); pg.wait_for_timeout(200)
    pg.evaluate("""(()=>{const e=new Event('beforeinstallprompt',{cancelable:true}); window.__pr=0; e.prompt=()=>{window.__pr++}; e.userChoice=Promise.resolve({outcome:'accepted'}); dispatchEvent(e);})()""")
    pg.click('#instBtn'); pg.wait_for_timeout(300)
    assert pg.evaluate('window.__pr')==1 and not pg.query_selector('#instSteps'), 'con aviso del navegador: lo abre'
    pg.click('#setBtn'); pg.wait_for_timeout(300); assert pg.query_selector('#setInst'), 'instalar en Ajustes'; pg.click('.modal [data-close]'); pg.wait_for_timeout(300)
    pg.screenshot(path=f'shots/{mode}_33hero.png')
    pg.click('.hero-logo'); pg.wait_for_timeout(2600)
    assert pg.query_selector('#cmpRose'), 'brújula grande'
    lat=pg.inner_text('#cmpLat'); lon=pg.inner_text('#cmpLon'); assert lat=='34°36′12″ S' and lon=='58°22′54″ O', (lat,lon)
    assert 'precisión ±12 m' in pg.inner_text('#cmpCoord') and 'mlat=-34.60333' in pg.get_attribute('#cmpMap','href')
    assert 'Sin sensor' in pg.inner_text('#cmpHead'), 'sin sensor: aviso'
    pg.evaluate("dispatchEvent(Object.assign(new Event('deviceorientationabsolute'),{alpha:270,absolute:true}))"); pg.wait_for_timeout(400)
    assert pg.inner_text('#cmpHead').startswith('Mirás hacia el E · 90°'), pg.inner_text('#cmpHead')
    assert 'rotate(-90' in pg.get_attribute('#cmpRose','style')
    pg.evaluate("dispatchEvent(Object.assign(new Event('deviceorientationabsolute'),{alpha:20,absolute:true}))"); pg.wait_for_timeout(400)
    assert 'el N · 340°' in pg.inner_text('#cmpHead') and 'rotate(20' in pg.get_attribute('#cmpRose','style'), ('gira por el camino corto', pg.get_attribute('#cmpRose','style'))
    pg.screenshot(path=f'shots/{mode}_34compass.png')
    pg.evaluate("document.documentElement.setAttribute('data-theme','dark')"); pg.wait_for_timeout(200); pg.screenshot(path=f'shots/{mode}_34compassDark.png'); pg.evaluate("setTheme('light')")
    print('scrollWidthBrujula', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.click('.modal [data-close]'); pg.wait_for_timeout(300); assert not pg.query_selector('#cmpRose')

    # v0.27 (mejora 28): comparador de seguros de viaje y eSIM en Reservas
    pg.click('#goHome'); pg.wait_for_timeout(500); pg.click('.tripcard'); pg.wait_for_selector('.thero'); pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(400)
    pg.evaluate("Object.assign(AFFILIATES.seguro,{name:'',tpl:'',param:'',id:''}); cur.bookings=(cur.bookings||[]).filter(b=>b.type!=='seguro'); delete cur.cmp; saveCur(); renderBookings()"); pg.wait_for_timeout(300)
    assert pg.query_selector('#bkCmp') and pg.query_selector('#bkCmp .czempty'), 'comparador vacío'
    days=pg.evaluate('tripDays(cur)'); n=pg.evaluate('cur.travelers.length'); intl=pg.evaluate('cmpIntl(cur)')
    assert f'{days} días' in pg.inner_text('#bkCmp .czneed'), pg.inner_text('#bkCmp .czneed')
    assert pg.query_selector('#bkCmp .czhouse[data-adid=house][data-adplace=comparador]'), 'espacio propio sin sponsors'
    if pg.evaluate('cmpSchengen(cur)'): assert 'Schengen' in pg.inner_text('#bkCmp') and pg.query_selector('#bkCmp a[href*="home-affairs.ec.europa.eu"]'), 'aviso Schengen con enlace oficial'
    def addq(co,price,cur_=None,med=None,mcur=None,perks=(),gb=None,dd=None):
        pg.click('#cmpAdd'); pg.wait_for_timeout(200); pg.fill('#cq_co',co); pg.fill('#cq_price',price)
        if cur_: pg.select_option('#cq_cur',cur_)
        if med is not None: pg.fill('#cq_med',med)
        if mcur: pg.select_option('#cq_mcur',mcur)
        for k in perks: pg.click(f'[data-cpk={k}]')
        if gb is not None: pg.fill('#cq_gb',gb)
        if dd is not None: pg.fill('#cq_days',dd)
        pg.click('#cq_ok'); pg.wait_for_timeout(250)
    bc=pg.evaluate('cur.budget.cur')
    pg.click('#cmpAdd'); pg.wait_for_timeout(200); pg.click('#cq_ok'); pg.wait_for_timeout(200); assert pg.query_selector('#cq_co'), 'sin empresa no guarda'; pg.click('.modal [data-close]'); pg.wait_for_timeout(200)
    addq('Asistencia Uno','300',bc,'60000','USD',('pre',)); addq('Asistencia Dos','450',bc,'150000','USD',('pre','dep','eq')); addq('Asistencia Tres','20000','ARS' if bc!='ARS' else 'EUR','25000','EUR')
    rows=pg.query_selector_all('#bkCmp .czq'); assert len(rows)==3
    t1=pg.inner_text('#bkCmp .czq >> nth=0'); t2=pg.inner_text('#bkCmp .czq >> nth=1'); t3=pg.inner_text('#bkCmp .czq >> nth=2')
    assert 'Más barato' in t1 and 'Más cobertura' not in t1 and 'Más cobertura' not in t2, (t1,t2)
    pd=round(300/(days*n),2); assert 'por persona y día' in t1 and 'Preexistencias' in t1, t1
    assert 'no se compara' in t3 and 'Más barato' not in t3, t3
    if pg.evaluate('cmpSchengen(cur)'): assert 'menos de €30.000' in t3, t3
    pg.query_selector('#bkCmp').scroll_into_view_if_needed(); pg.screenshot(path=f'shots/{mode}_35cmpSeguro.png'); aa(pg,'comparador de seguros')
    pg.click('#bkCmp [data-cpick] >> nth=0'); pg.wait_for_timeout(400)
    bk=pg.evaluate("cur.bookings.filter(b=>b.cmp==='seguro')"); assert len(bk)==1 and bk[0]['type']=='seguro' and bk[0]['title']=='Asistencia Uno' and bk[0]['price']=='300', bk
    assert 'Ya tenés cargado' in pg.inner_text('#bkCmp') and 'Elegido' in pg.inner_text('#bkCmp .czq.on'), 'elegido'
    assert 'Asistencia Uno' in pg.inner_text('#tabBody .list'), 'aparece en la lista de reservas'
    pg.click('#bkCmp [data-cpick] >> nth=0'); pg.wait_for_timeout(400)
    bk=pg.evaluate("cur.bookings.filter(b=>b.cmp==='seguro')"); assert len(bk)==1 and bk[0]['title']=='Asistencia Dos', ('elegir otra reemplaza la misma reserva', bk)
    pg.click('#bkCmp [data-cedit] >> nth=0'); pg.wait_for_timeout(200); assert pg.input_value('#cq_co')=='Asistencia Uno'; pg.fill('#cq_plan','Plan Europa'); pg.click('#cq_ok'); pg.wait_for_timeout(250)
    assert 'Plan Europa' in pg.inner_text('#bkCmp .czq >> nth=0')
    pg.click('#bkCmp [data-cdel] >> nth=2'); pg.wait_for_timeout(200); pg.click('#cfOk'); pg.wait_for_timeout(300); assert len(pg.query_selector_all('#bkCmp .czq'))==2
    pg.reload(); pg.wait_for_timeout(900)
    if not pg.query_selector('#bkCmp'): pg.click('.tripcard'); pg.wait_for_selector('.thero'); pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(400)
    assert len(pg.query_selector_all('#bkCmp .czq'))==2, 'las cotizaciones quedan guardadas'
    if intl is not False:
        pg.click('#bkCmp [data-ctab=esim]'); pg.wait_for_timeout(300)
        assert pg.query_selector('#bkCmp [data-cuse=normal][aria-pressed=true]') and pg.query_selector('#bkCmp .czempty')
        need=days*1
        addq('eSIM Corta','10',bc,gb=str(max(1,need-3)),dd=str(days)); addq('eSIM Justa','25',bc,gb=str(need+2),dd=str(days+5)); addq('eSIM Breve','12',bc,gb=str(need+5),dd=str(max(1,days-2)))
        e1=pg.inner_text('#bkCmp .czq >> nth=0'); e2=pg.inner_text('#bkCmp .czq >> nth=1'); e3=pg.inner_text('#bkCmp .czq >> nth=2')
        assert 'quedar corto' in e1 and 'Mejor opción' in e2 and 'Dura' in e3 and 'Mejor opción' not in e1+e3, (e1,e2,e3)
        pg.click('#bkCmp [data-cuse=poco]'); pg.wait_for_timeout(250); assert 'quedar corto' not in pg.inner_text('#bkCmp .czq >> nth=0'), 'uso poco: ya alcanza'
        pg.click('#bkCmp [data-cuse=normal]'); pg.wait_for_timeout(250)
        pg.query_selector('#bkCmp').scroll_into_view_if_needed(); pg.screenshot(path=f'shots/{mode}_36cmpEsim.png'); aa(pg,'comparador de eSIM')
        pg.click('#bkCmp [data-cpick] >> nth=1'); pg.wait_for_timeout(400)
        bk=pg.evaluate("cur.bookings.filter(b=>b.cmp==='esim')"); assert len(bk)==1 and bk[0]['title']=='eSIM eSIM Justa' and bk[0]['type']=='otro', bk
        assert pg.evaluate('cur.cmp.tab')=='esim'
    # oferta patrocinada desde SPONSORS (catálogo de prueba)
    pg.evaluate("""SPONSORS.length=0; SPONSORS.push({id:'tcmp', brand:'Asistencia Patro', plan:'Global', text:'Asistencia 24 h', url:'https://example.com/seg', where:['comparador'], cmp:'seguro', price:200, cur:cur.budget.cur, med:100000, mcur:'USD', perks:['pre']}); cur.cmp.tab='seguro'; renderBookings()"""); pg.wait_for_timeout(300)
    off=pg.inner_text('#bkCmp .czoff'); assert 'patrocinado' in off.lower() and 'Asistencia Patro' in off and '¿Por qué veo esto?' in off, off
    assert pg.get_attribute('#bkCmp .czoff a[data-spon]','rel')=='noopener sponsored' and not pg.query_selector('#bkCmp .czhouse')
    pg.click('#bkCmp [data-coff=tcmp]'); pg.wait_for_timeout(300)
    assert not pg.query_selector('#bkCmp .czoff'), 'ya sumada a la comparación'
    q=pg.inner_text('#bkCmp .czlist'); assert 'Asistencia Patro' in q and 'informados por Asistencia Patro (patrocinado)' in q, q
    st=json.loads(pg.evaluate("localStorage.getItem('tw.adstats')") or '{}'); assert st and st['s']['tcmp']['p']['comparador'].get('add')==1, st
    pg.evaluate("document.documentElement.setAttribute('data-theme','dark')"); pg.wait_for_timeout(200); pg.query_selector('#bkCmp').screenshot(path=f'shots/{mode}_35cmpDark.png'); aa(pg,'comparador oscuro'); pg.evaluate("setTheme('light')")
    pg.evaluate("SPONSORS.length=0")
    # v0.28 (mejora 29): pantalla de Planes
    pg.evaluate("renderHome()"); pg.wait_for_timeout(400); pg.click('#goPlans'); pg.wait_for_timeout(500)
    assert pg.evaluate('location.hash')=='#/planes' and len(pg.query_selector_all('.plan'))==2
    assert 'tu plan' in pg.inner_text('#planFree').lower() and 'Precio a definir' in pg.inner_text('#plPrice') and pg.evaluate('isPremium()')==False
    assert len(pg.query_selector_all('.pltab tbody tr'))==pg.evaluate('PLAN_FEATS.length') and 'próximamente' in pg.inner_text('.pltab').lower()
    assert 'Viaje compartido' not in pg.inner_text('#planFree') and 'Viaje compartido' in pg.inner_text('#planPre')
    pg.screenshot(path=f'shots/{mode}_37plans.png', full_page=True); aa(pg,'planes')
    pg.click('#plWait'); pg.wait_for_timeout(300)
    assert json.loads(pg.evaluate("localStorage.getItem('tw.plan')"))['wait'] and pg.get_attribute('#plWait','aria-pressed')=='true' and 'Anotado' in pg.inner_text('#plCta')
    pg.evaluate("PLANS.premium.month=5; PLANS.premium.year=48; PLAN_BILL='year'; renderPlans()"); pg.wait_for_timeout(300)
    pr=pg.inner_text('#plPrice'); assert 'USD 48' in pr and 'por año' in pr and 'USD 4 por mes' in pr, pr
    pg.click('[data-bill=month]'); pg.wait_for_timeout(200); pr=pg.inner_text('#plPrice'); assert 'USD 5' in pr and 'por mes' in pr, pr
    pg.query_selector('#planPre').screenshot(path=f'shots/{mode}_37planPre.png')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_37plansDark.png'); pg.evaluate("setTheme('light')")
    pg.evaluate("PLANS.premium.month=null; PLANS.premium.year=null; PLAN_BILL='year'")
    pg.reload(); pg.wait_for_timeout(800); assert pg.query_selector('#plansPg') and pg.get_attribute('#plWait','aria-pressed')=='true', 'la ruta y el aviso sobreviven al recargar'
    pg.click('#plWait'); pg.wait_for_timeout(200); assert not json.loads(pg.evaluate("localStorage.getItem('tw.plan')"))['wait']
    pg.go_back(); pg.wait_for_timeout(500); assert not pg.query_selector('#plansPg'), 'atrás sale de planes'
    pg.evaluate("renderHome()"); pg.wait_for_timeout(300); pg.click('#goSet'); pg.wait_for_timeout(300)
    assert 'Gratis' in pg.inner_text('.setplan'); pg.click('#setPlan'); pg.wait_for_timeout(700)
    assert pg.query_selector('#plansPg') and not pg.query_selector('.modal') and pg.evaluate('location.hash')=='#/planes', 'Ajustes → Ver planes'
    pg.go_back(); pg.wait_for_timeout(600); assert not pg.query_selector('#plansPg'), 'atrás desde planes (vía ajustes)'
    pg.evaluate("openSearch()"); pg.wait_for_timeout(300); pg.fill('#sq','premium'); pg.wait_for_timeout(400)
    assert 'Planes' in pg.inner_text('#sOut'), 'buscador encuentra Planes'
    pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    pg.evaluate("renderPlans()"); pg.wait_for_timeout(300)
    print('scrollWidthPlanes', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    # v0.29 (mejora 30): límite gratuito amable (3 viajes activos) con invitación a Premium
    pg.evaluate("""(()=>{ const base=JSON.parse(JSON.stringify(trips.find(t=>t.days&&t.days.length)||trips[0])); const keep=JSON.stringify(trips); window.__keep=keep;
      trips.length=0; const mk=(n,off)=>{ const c=JSON.parse(JSON.stringify(base)); c.id=uid(); c.name=n; c.start=D.add(D.today(),off); delete c.archived; delete c.end; return c; };
      trips.push(mk('Viaje Uno',10), mk('Viaje Dos',40), mk('Pasado',-90)); saveTrips(); const p=planGet(); p.tier='free'; planSave(p); renderHome(); })()""")
    pg.wait_for_timeout(400)
    assert '2 de 3 viajes activos' in pg.inner_text('.plmeter'), pg.inner_text('.plmeter')
    pg.click('#newTrip'); pg.wait_for_timeout(400); assert not pg.query_selector('.lim') and pg.evaluate('location.hash').startswith('#/nuevo'), 'con lugar no hay aviso'
    pg.evaluate("trips.push(Object.assign(JSON.parse(JSON.stringify(trips[0])),{id:uid(),name:'Viaje Tres',start:D.add(D.today(),70),end:undefined})); saveTrips(); renderHome()"); pg.wait_for_timeout(400)
    assert 'Llegaste a los 3' in pg.inner_text('.plmeter') and pg.query_selector('.plmeter.full')
    pg.query_selector('.plmeter').screenshot(path=f'shots/{mode}_38meter.png')
    pg.click('#newTrip'); pg.wait_for_timeout(400)
    assert pg.query_selector('.lim') and 'Ya tenés 3 viajes en marcha' in pg.inner_text('.lim') and len(pg.query_selector_all('[data-arch]'))==3, 'aviso al tope'
    assert 'Pasado' not in pg.inner_text('.limlist') and pg.query_selector('#limGo') and 'versión de prueba' in pg.inner_text('#limGo')
    assert pg.get_attribute('.modal .sheet','role')=='dialog'
    pg.screenshot(path=f'shots/{mode}_38limit.png'); aa(pg,'límite')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(250); pg.screenshot(path=f'shots/{mode}_38limitDark.png'); aa(pg,'límite oscuro'); pg.evaluate("setTheme('light')")
    print('scrollWidthLimite', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    n0=pg.evaluate('trips.length'); pg.click('[data-arch]'); pg.wait_for_timeout(700)
    assert not pg.query_selector('.lim') and pg.evaluate('location.hash').startswith('#/nuevo') and pg.evaluate('!!wz'), 'archivar abre el asistente'
    st=json.loads(pg.evaluate("localStorage.getItem('tw.trips')")); assert len(st)==n0 and sum(1 for t in st if t.get('archived'))==1, 'archivar no borra'
    pg.evaluate("wz=null; renderHome()"); pg.wait_for_timeout(400)
    tl=pg.text_content('#tripList'); assert 'Archivados' in tl and 'Archivado' in tl and '2 de 3' in pg.inner_text('.plmeter'), tl
    assert pg.evaluate("nextTripFeature().indexOf('Viaje Uno')")<0 or pg.evaluate("trips.find(t=>t.name==='Viaje Uno').archived")==None
    pg.screenshot(path=f'shots/{mode}_38archived.png', full_page=True)
    pg.click('[data-unarch]'); pg.wait_for_timeout(400)
    assert not pg.query_selector('.lim') and 'Archivados' not in pg.text_content('#tripList') and pg.evaluate("trips.filter(t=>t.archived).length")==0, 'reactivar con lugar'
    pg.click('#newTrip'); pg.wait_for_timeout(400); pg.click('#limGo'); pg.wait_for_timeout(600)
    assert pg.evaluate('location.hash').startswith('#/nuevo') and not pg.query_selector('.lim'), 'crear igual (versión de prueba)'
    pg.evaluate("wz=null; renderHome()"); pg.wait_for_timeout(300)
    pg.click('#pmPlans'); pg.wait_for_timeout(300); assert pg.query_selector('.lim'), 'Ver opciones abre el aviso'
    pg.click('#limPlans'); pg.wait_for_timeout(700); assert pg.query_selector('#plansPg') and not pg.query_selector('.modal') and 'activos a la vez' in pg.text_content('.plfaq')
    pg.evaluate("PLANS.free.strict=true; renderHome()"); pg.wait_for_timeout(300); pg.click('#newTrip'); pg.wait_for_timeout(400)
    assert pg.query_selector('.lim') and not pg.query_selector('#limGo'), 'estricto: sin crear igual'
    pg.click('.lim [data-close]'); pg.wait_for_timeout(400); assert not pg.query_selector('.modal') and not pg.evaluate('!!wz')
    pg.evaluate("openTrip(trips.find(t=>t.name==='Viaje Dos').id)"); pg.wait_for_timeout(500); pg.evaluate("duplicateTrip()"); pg.wait_for_timeout(400)
    assert 'Duplicar igual' not in pg.inner_text('.lim') and len(pg.query_selector_all('[data-arch]'))==3, 'duplicar también avisa'
    n1=pg.evaluate('trips.length'); pg.click('[data-arch]'); pg.wait_for_timeout(900)
    assert pg.evaluate('trips.length')==n1+1 and pg.evaluate("cur.name").endswith('(copia)') and not pg.evaluate("cur.archived"), 'duplicar tras archivar'
    pg.evaluate("closeModal(); PLANS.free.strict=false; const p=planGet(); p.tier='premium'; planSave(p); renderHome()"); pg.wait_for_timeout(300)
    assert not pg.query_selector('.plmeter'); pg.click('#newTrip'); pg.wait_for_timeout(400); assert not pg.query_selector('.lim'), 'Premium sin límite'
    pg.evaluate("wz=null; const p=planGet(); p.tier='free'; planSave(p); trips.length=0; trips.push(...JSON.parse(window.__keep)); saveTrips(); renderHome()"); pg.wait_for_timeout(300)
    print('scrollWidthComparador', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    # v0.30 (mejora 31): código de descuento / cupón de lanzamiento
    pg.evaluate("""(()=>{ window.__cps=JSON.stringify(COUPONS); COUPONS.length=0; const t=D.today();
      COUPONS.push({code:'LANZAMIENTO',pct:20,months:12,bills:['month','year'],from:D.add(t,-1),to:D.add(t,60),public:true},
        {code:'VIEJO',pct:50,months:3,from:D.add(t,-90),to:D.add(t,-2)},{code:'FUTURO',pct:10,months:null,from:D.add(t,10),to:D.add(t,40)},
        {code:'ANUAL-15',pct:15,months:12,bills:['year']});
      const p=planGet(); p.tier='free'; p.coupon=null; p.wait=null; planSave(p); PLAN_BILL='year'; renderPlans(); })()"""); pg.wait_for_timeout(400)
    L=pg.inner_text('#cpLaunch'); assert 'cupón de lanzamiento' in L.lower() and '20 % off el primer año' in L and 'LANZAMIENTO' in L, L
    pg.screenshot(path=f'shots/{mode}_39cupon.png', full_page=True); aa(pg,'cupón')
    pg.click('#cpUse'); pg.wait_for_timeout(300)
    assert json.loads(pg.evaluate("localStorage.getItem('tw.plan')"))['coupon']['code']=='LANZAMIENTO' and not pg.query_selector('#cpLaunch .cpt')
    assert 'LANZAMIENTO' in pg.inner_text('.cpchip') and 'para cuando salga' in pg.inner_text('#plPrice'), pg.inner_text('#plPrice')
    assert pg.evaluate('document.activeElement.id')=='cpDel'
    pg.evaluate("PLANS.premium.month=5; PLANS.premium.year=48; PLANS.premium.checkout='https://pago.example/x'; PLANS.premium.couponParam='prefilled_promo_code'; renderPlans()"); pg.wait_for_timeout(300)
    pr=pg.inner_text('#plPrice'); assert 'USD 48' in pr and 'USD 38,40' in pr and 'ahorrás USD 9,60' in pr and pg.query_selector('#plPrice s.plold'), pr
    assert pg.get_attribute('#plBuy','href').endswith('?prefilled_promo_code=LANZAMIENTO')
    pg.query_selector('#planPre').screenshot(path=f'shots/{mode}_39planCupon.png'); aa(pg,'precio con cupón')
    pg.click('[data-bill=month]'); pg.wait_for_timeout(200); pr=pg.inner_text('#plPrice'); assert 'USD 4' in pr and 'los primeros 12 meses' in pr and 'por mes' in pr, pr
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(250); pg.query_selector('#planPre').screenshot(path=f'shots/{mode}_39planCuponDark.png'); aa(pg,'cupón oscuro'); pg.evaluate("setTheme('light')")
    pg.click('#cpDel'); pg.wait_for_timeout(300)
    assert not json.loads(pg.evaluate("localStorage.getItem('tw.plan')"))['coupon'] and pg.query_selector('#cpLaunch') and pg.evaluate('document.activeElement.id')=='cpIn'
    for code,txt in [('xx','No encontramos «XX»'),('viejo','venció'),('futuro','empieza a valer'),('',' tal como te llegó')]:
        pg.fill('#cpIn',code); pg.click('#cpForm button'); pg.wait_for_timeout(200)
        m=pg.inner_text('#cpMsg'); assert txt in m and pg.get_attribute('#cpIn','aria-invalid')=='true', (code,m)
    assert not json.loads(pg.evaluate("localStorage.getItem('tw.plan')"))['coupon']
    pg.screenshot(path=f'shots/{mode}_39cuponError.png'); aa(pg,'cupón error')
    pg.fill('#cpIn',' anual 15 '); pg.click('#cpForm button'); pg.wait_for_timeout(300)
    assert json.loads(pg.evaluate("localStorage.getItem('tw.plan')"))['coupon']['code']=='ANUAL-15'
    pr=pg.inner_text('#plPrice'); assert 'vale en el plan anual' in pr and 'USD 5' in pr and 'prefilled' not in pg.get_attribute('#plBuy','href'), pr
    pg.click('[data-billgo]'); pg.wait_for_timeout(200); assert 'USD 40,80' in pg.inner_text('#plPrice') and pg.get_attribute('[data-bill=year]','aria-pressed')=='true'
    pg.evaluate("PLANS.premium.month=null; PLANS.premium.year=null; PLANS.premium.checkout=''; PLANS.premium.couponParam=''")
    # enlace con el código (?cupon= y #/cupon/)
    url=pg.url.split('?')[0].split('#')[0]
    pg.goto(url+'?cupon=lanzamiento'); pg.wait_for_timeout(900)
    assert pg.query_selector('#plansPg') and pg.evaluate('location.hash')=='#/planes' and 'cupon' not in pg.url, pg.url
    if pg.evaluate("cpCheck('LANZAMIENTO').ok"):   # el cupón real vence el 31/03/2027: después solo se prueba el mensaje
        assert json.loads(pg.evaluate("localStorage.getItem('tw.plan')"))['coupon']['code']=='LANZAMIENTO' and 'quedó guardado' in pg.inner_text('#cpBox')
        pg.goto(url+'#/cupon/NOEXISTE'); pg.wait_for_timeout(900)
        assert pg.query_selector('#plansPg') and json.loads(pg.evaluate("localStorage.getItem('tw.plan')"))['coupon']['code']=='LANZAMIENTO', 'un código malo no pisa el bueno'
    else: assert pg.inner_text('#cpMsg')
    pg.evaluate("cpSet('LANZAMIENTO'); renderPlans()"); pg.wait_for_timeout(200)
    pg.click('#cpDel'); pg.wait_for_timeout(200); pg.goto(url+'#/cupon/NOEXISTE'); pg.wait_for_timeout(900)
    assert pg.evaluate("document.querySelector('#cpDet').open") and 'No encontramos' in pg.inner_text('#cpMsg') and pg.input_value('#cpIn')=='NOEXISTE'
    pg.evaluate("cpSet('LANZAMIENTO'); renderHome()"); pg.wait_for_timeout(300); pg.click('#goSet'); pg.wait_for_timeout(300)
    assert 'LANZAMIENTO guardado' in pg.inner_text('.setplan'); pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    pg.evaluate("openSearch()"); pg.wait_for_timeout(300); pg.fill('#sq','cupon'); pg.wait_for_timeout(400); assert 'Planes' in pg.inner_text('#sOut'); pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    pg.evaluate("(()=>{ const p=planGet(); p.tier='premium'; planSave(p); renderPlans(); })()"); pg.wait_for_timeout(300)
    assert not pg.query_selector('#cpLaunch') and not pg.query_selector('.cpchip') and 'Ya tenés Premium' in pg.inner_text('#plCta'), 'Premium no ve cupones'
    pg.evaluate("localStorage.setItem('tw.plan', JSON.stringify({tier:'free',wait:'2026-11-30'})); renderPlans()"); pg.wait_for_timeout(300)
    assert pg.evaluate('planGet().coupon')==None and pg.evaluate('planGet().wait')=='2026-11-30', 'tw.plan viejo sin cupón sigue andando'
    pg.evaluate("if(window.__cps){ COUPONS.length=0; COUPONS.push(...JSON.parse(window.__cps)); } renderPlans()"); pg.wait_for_timeout(300)
    print('scrollWidthCupon', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    # v0.31 (mejora 32): «Invitá a un amigo» con enlace propio
    pg.evaluate("localStorage.removeItem('tw.ref'); renderHome()"); pg.wait_for_timeout(300)
    assert not pg.query_selector('#rfWel'), 'sin invitación no hay bienvenida'
    if pg.evaluate('trips.length'): assert pg.query_selector('#rfPromo')
    pg.click('#goInvite'); pg.wait_for_timeout(400)
    assert pg.query_selector('#invitePg') and pg.evaluate('location.hash')=='#/invitar'
    code=pg.inner_text('#rfCode'); assert re.fullmatch(r'[A-HJKMNP-Z2-9]{6}',code), code
    lk=pg.inner_text('#rfLink'); assert lk=='https://gpereira-ucip.github.io/travel-wizard/?amigo='+code, lk
    pg.evaluate("renderHome()"); pg.wait_for_timeout(200); pg.evaluate("renderInvite()"); pg.wait_for_timeout(300)
    assert pg.inner_text('#rfCode')==code, 'el código no cambia'
    assert not pg.query_selector('#rfShare') or pg.evaluate("typeof navigator.share==='function'")
    wa=pg.get_attribute('#rfWa','href'); assert wa.startswith('https://wa.me/?text=') and up.quote(code) in wa and pg.get_attribute('#rfWa','target')=='_blank', wa
    pg.fill('#rfName','Gonza <b>'); pg.wait_for_timeout(200)
    lk=pg.inner_text('#rfLink'); assert lk.endswith('&de=Gonza%20b'), lk
    assert json.loads(pg.evaluate("localStorage.getItem('tw.ref')"))['name']=='Gonza b'
    pg.fill('#rfName','Gonza'); pg.wait_for_timeout(200); assert pg.inner_text('#rfLink').endswith('&de=Gonza')
    pg.evaluate("navigator.clipboard.writeText=async t=>{ window.__clip=t; }"); pg.click('#rfCopy'); pg.wait_for_timeout(300)
    assert pg.evaluate('window.__clip').endswith('?amigo='+code+'&de=Gonza') and '1 vez' in pg.inner_text('#rfStat'), pg.inner_text('#rfStat')
    pg.evaluate("document.querySelector('#rfMail').addEventListener('click',e=>e.preventDefault())"); pg.click('#rfMail'); pg.wait_for_timeout(200); assert '2 veces' in pg.inner_text('#rfStat')
    pg.screenshot(path=f'shots/{mode}_40invitar.png', full_page=True); aa(pg,'invitar')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(250); pg.screenshot(path=f'shots/{mode}_40invitarDark.png', full_page=True); pg.evaluate("setTheme('light')")
    print('scrollWidthInvitar', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    # el amigo abre el enlace (otro teléfono: se simula borrando tw.ref)
    pg.evaluate("localStorage.removeItem('tw.ref')")
    pg.goto(url+'?amigo=k7q2mx&de=Dani'); pg.wait_for_timeout(900)
    assert 'amigo' not in pg.url, pg.url
    r=json.loads(pg.evaluate("localStorage.getItem('tw.ref')")); assert r['by']['code']=='K7Q2MX' and r['by']['name']=='Dani', r
    assert 'Dani te invitó' in pg.inner_text('#rfWel'), 'bienvenida'
    pg.screenshot(path=f'shots/{mode}_40bienvenida.png'); aa(pg,'bienvenida')
    pg.goto(url+'?amigo=OTRO99&de=Otro'); pg.wait_for_timeout(900)
    assert json.loads(pg.evaluate("localStorage.getItem('tw.ref')"))['by']['code']=='K7Q2MX', 'el primero que invita queda'
    pg.click('#rfWelX'); pg.wait_for_timeout(200); assert not pg.query_selector('#rfWel')
    pg.evaluate("renderHome()"); pg.wait_for_timeout(200); assert not pg.query_selector('#rfWel'), 'cerrada no vuelve'
    pg.evaluate("renderInvite()"); pg.wait_for_timeout(300); assert 'te invitó Dani' in pg.inner_text('#rfBy')
    mine=pg.inner_text('#rfCode'); pg.evaluate(f"(()=>{{const r=rfGet(); r.by=null; rfSave(r);}})()")
    pg.goto(url+'?amigo='+mine+'&cupon=lanzamiento'); pg.wait_for_timeout(900)
    assert not json.loads(pg.evaluate("localStorage.getItem('tw.ref')"))['by'], 'tu propio enlace no cuenta'
    assert pg.query_selector('#plansPg') and 'amigo' not in pg.url, 'amigo + cupón juntos'
    pg.evaluate("renderHome()"); pg.wait_for_timeout(200); pg.click('#goSet'); pg.wait_for_timeout(300); pg.click('#setInv'); pg.wait_for_timeout(400); assert pg.query_selector('#invitePg')
    pg.evaluate("openSearch()"); pg.wait_for_timeout(300); pg.fill('#sq','invitar'); pg.wait_for_timeout(400); assert 'Invitá a un amigo' in pg.inner_text('#sOut'); pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    pg.evaluate("localStorage.setItem('tw.ref','{\"code\":\"<x>\",\"shares\":\"no\"}'); renderInvite()"); pg.wait_for_timeout(300)
    assert re.fullmatch(r'[A-Z0-9]{6}',pg.inner_text('#rfCode')) and not pg.inner_text('#rfStat'), 'tw.ref dañado se rehace'
    pg.evaluate("renderHome()"); pg.wait_for_timeout(300)
    # v0.32 (mejora 33): marca blanca para agencias
    pg.evaluate("localStorage.removeItem('tw.agency'); renderHome()"); pg.wait_for_timeout(300)
    assert pg.inner_text('#brandName').replace('\n','')=='TravelWizard' and not pg.query_selector('#app .agcard'), 'sin agencia no cambia nada'
    pg.click('#goAgency'); pg.wait_for_timeout(400)
    assert pg.query_selector('#agencyPg') and pg.evaluate('location.hash')=='#/agencia'
    assert 'apagada' in pg.inner_text('#agStat')
    pg.check('#agOn'); pg.wait_for_timeout(150); assert 'nombre' in pg.inner_text('#agStat') and pg.inner_text('#brandName').replace('\n','')=='TravelWizard', 'sin nombre no se activa'
    pg.fill('#agName','Rumbo Sur Viajes'); pg.fill('#agTag','Viajes a medida desde 1998'); pg.fill('#agTel','+54 9 11 5555-1234')
    pg.fill('#agMail','hola@rumbosur.com.ar'); pg.fill('#agWeb','rumbosur.com.ar'); pg.fill('#agLeg','Legajo 12345'); pg.click('[data-agacc=mar]'); pg.wait_for_timeout(300)
    ag=json.loads(pg.evaluate("localStorage.getItem('tw.agency')")); assert ag['on'] and ag['name']=='Rumbo Sur Viajes' and ag['color']=='mar' and ag['tel']=='+54 9 11 5555-1234', ag
    assert 'Rumbo Sur Viajes' in pg.inner_text('#brandName') and 'con travel wizard' in pg.inner_text('#brandName').lower() and pg.query_selector('#goHome .agmono')
    assert pg.evaluate("document.documentElement.dataset.acc")=='mar', 'colores de la agencia'
    assert 'activa' in pg.inner_text('#agStat')
    assert pg.get_attribute('#agPrev a[href^="https://wa.me/"]','href')=='https://wa.me/5491155551234' and pg.get_attribute('#agPrev a[href^="tel:"]','href')=='tel:+5491155551234'
    assert pg.get_attribute('#agPrev a[href^="https://rumbo"]','href')=='https://rumbosur.com.ar/' and pg.query_selector('#agPrev a[href="mailto:hola@rumbosur.com.ar"]')
    pg.set_input_files('#agFile', os.path.join(os.path.dirname(os.path.abspath(__file__)),'icon-192.png')); pg.wait_for_timeout(900)
    lg=pg.evaluate("agGet().logo"); assert lg.startswith('data:image/png;base64,'), lg[:40]
    assert pg.query_selector('#goHome img.aglg') and pg.query_selector('#agPh img') and pg.query_selector('#agDelLogo')
    pg.screenshot(path=f'shots/{mode}_41agencia.png', full_page=True); aa(pg,'agencia')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(250); pg.screenshot(path=f'shots/{mode}_41agenciaDark.png', full_page=True); pg.evaluate("setTheme('light')")
    print('scrollWidthAgencia', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.evaluate("renderHome()"); pg.wait_for_timeout(300)
    assert 'viajás con' in pg.inner_text('#app .agcard').lower() and pg.evaluate("document.documentElement.dataset.acc")=='mar'
    pg.screenshot(path=f'shots/{mode}_41agenciaInicio.png'); aa(pg,'inicio con agencia')
    if pg.evaluate('trips.length'):
        pg.evaluate("cur=trips[0]; cur.accent=undefined; tab='plan'; renderTrip()"); pg.wait_for_timeout(600)
        assert 'tu viaje lo organiza' in pg.inner_text('#tabBody .agcard').lower() and pg.evaluate("document.documentElement.dataset.acc")=='mar'
        tt=pg.evaluate("tripText(cur)"); assert 'Organiza: *Rumbo Sur Viajes*' in tt and 'https://rumbosur.com.ar/' in tt and '+5491155551234' in tt and tt.endswith('Armado con Travel Wizard'), tt[-300:]
        pg.evaluate("document.querySelector('#tabBody .agcard').scrollIntoView()"); pg.wait_for_timeout(200); pg.screenshot(path=f'shots/{mode}_41agenciaViaje.png')
        print('scrollWidthAgViaje', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
        pg.evaluate("cur.accent='selva'; renderTrip()"); pg.wait_for_timeout(300); assert pg.evaluate("document.documentElement.dataset.acc")=='selva', 'el color propio del viaje manda'
        pg.evaluate("delete cur.accent; saveTrips(); renderHome()"); pg.wait_for_timeout(300)
    pg.click('#goSet'); pg.wait_for_timeout(300); assert 'Rumbo Sur Viajes' in pg.inner_text('.modal'); pg.click('#setAg'); pg.wait_for_timeout(400); assert pg.query_selector('#agencyPg')
    pg.evaluate("openSearch()"); pg.wait_for_timeout(300); pg.fill('#sq','agencia'); pg.wait_for_timeout(400); assert 'Marca blanca' in pg.inner_text('#sOut'); pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    pg.evaluate("renderAgency()"); pg.wait_for_timeout(300); pg.fill('#agName','Agencia de Viajes y Turismo Internacional del Sur Argentino'); pg.wait_for_timeout(200)
    print('scrollWidthAgLargo', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.uncheck('#agOn'); pg.wait_for_timeout(200)
    assert pg.inner_text('#brandName').replace('\n','')=='TravelWizard' and pg.evaluate("document.documentElement.dataset.acc")=='clasico' and pg.evaluate("agGet().name").startswith('Agencia de Viajes'), 'apagada: vuelve todo y guarda los datos'
    pg.evaluate("""localStorage.setItem('tw.agency','{"on":true,"name":"<b>X</b>","logo":"javascript:1","color":"zzz","web":"javascript:alert(1)","mail":"no"}'); renderHome()"""); pg.wait_for_timeout(300)
    h=pg.inner_html('#app .agcard'); assert 'javascript' not in h and '<img' not in h and 'mailto' not in h and '<b>X' not in h, h
    pg.evaluate("localStorage.removeItem('tw.agency'); applyAgencyBrand(); renderHome()"); pg.wait_for_timeout(300)
    # v0.33 (pedido de Gonzalo): intereses que se respetan, playa automática y fiestas por fecha — Río en carnaval + vida nocturna
    assert pg.evaluate("[easter(2026),easter(2027),easter(2028)].join()")=='2026-04-05,2027-03-28,2028-04-16', 'Pascua'
    RIOJS="""async(o)=>{ const t={id:'rio'+o.tag,createdAt:Date.now(),name:'Río de Janeiro',origin:{name:'Buenos Aires',cc:'AR'},stops:[{name:'Río de Janeiro',nights:o.n||6,cc:'BR',country:'Brasil',lat:-22.9068,lon:-43.1729}],start:o.start,travelers:[{name:'Caro',age:'adulto'},{name:'Lu',age:'adulto'}],interests:o.ints,pace:'moderado',budget:{level:'moderado',amount:'',cur:'USD'},bookings:[]};
      await generate(t,()=>{}); const P=t.pool[0], g=x=>P.find(p=>p.id===x.ref); const norm=t.days.filter(d=>d.kind==='normal');
      const all=t.days.flatMap(d=>d.items.map(x=>({d:d.date,p:g(x)})));
      window.__rio=t; return {beach:t.stops[0].beach, ev:tripEvents(t).map(e=>e.ev.id+'|'+e.from+'|'+e.to), nightEvery:norm.every(d=>d.items.some(x=>g(x).cats.includes('nocturna'))),
        playa:all.filter(x=>x.p.cats.includes('playa')).length, evs:all.filter(x=>x.p.ev).map(x=>x.d+'|'+x.p.title), relig:all.filter(x=>/iglesia|catedral|monasterio|museo|theatro/i.test(x.p.title)).length, fun:all.filter(x=>x.p.cats.some(c=>['nocturna','playa','evento'].includes(c))).length, lastNight:t.days[t.days.length-1].items.some(x=>g(x).slot==='noche'), total:all.length,
        titles:all.map(x=>x.d+' '+x.p.title)} }"""
    r=pg.evaluate(RIOJS,{'tag':'c','start':'2027-02-04','ints':['nocturna']}); print('rio', json.dumps(r,ensure_ascii=False)[:900])
    assert r['ev']==['carnaval-rio|2027-02-05|2027-02-09'], r['ev']
    assert r['beach'] and r['playa']>=3, ('vida de playa en Río aunque no la marque', r)
    assert r['nightEvery'], ('vida nocturna todos los días', r['titles'])
    assert len(r['evs'])==2 and all('2027-02-05'<=x[:10]<='2027-02-09' for x in r['evs']), ('carnaval en sus días', r['evs'])
    assert r['fun']>=2*r['relig'] and not r['lastNight'], ('lo que eligió manda sobre iglesias y museos; nada de noche el día del regreso', r['titles'])
    # sin fiesta en julio; con interés historia vuelven las iglesias; en invierno frío no hay playa automática
    r2=pg.evaluate(RIOJS,{'tag':'j','start':'2027-07-10','ints':['nocturna']}); assert r2['ev']==[] and not r2['evs'], r2
    r3=pg.evaluate(RIOJS,{'tag':'h','start':'2027-07-10','ints':['historia']}); assert mode!='live' or r3['relig']>=3, r3['titles']
    r4=pg.evaluate(RIOJS,{'tag':'a','start':'2027-12-29','n':4,'ints':['nocturna']}); assert r4['ev']==['reveillon-rio|2027-12-31|2027-12-31'] and any(x.startswith('2027-12-31|Réveillon') for x in r4['evs']), r4
    ev=pg.evaluate("""(()=>{const mk=(n,cc,st,ni)=>tripEvents({start:st,stops:[{name:n,cc,nights:ni}]}).map(e=>e.ev.id).join();
      return [mk('Múnich','DE','2027-09-25',4),mk('Sevilla','ES','2027-03-24',5),mk('Valencia','VE','2027-03-15',3),mk('Valencia','ES','2027-03-15',3),mk('Viena','AT','2027-12-05',3),mk('Praga','CZ','2027-06-01',3),mk('Roma','IT','2027-12-30',3)]})()""")
    assert ev==['oktoberfest','semana-santa','','fallas','navidad','','anio-nuevo'], ev
    # el viaje se abre: aviso arriba del itinerario y la fiesta en su día
    pg.evaluate("""(async()=>{ const t={id:'rioC',createdAt:Date.now(),name:'Río en carnaval',origin:{name:'Buenos Aires',cc:'AR'},stops:[{name:'Río de Janeiro',nights:6,cc:'BR',country:'Brasil',lat:-22.9068,lon:-43.1729}],start:'2027-02-04',travelers:[{name:'Caro',age:'adulto'}],interests:['nocturna'],pace:'moderado',budget:{level:'moderado',amount:'',cur:'USD'},bookings:[]};
      await generate(t,()=>{}); trips=trips.filter(x=>!String(x.id).startsWith('rio')); trips.unshift(t); saveTrips(); cur=t; tab='plan'; renderTrip(); })()"""); pg.wait_for_timeout(1500)
    assert pg.query_selector('#tabBody .evc') and 'Carnaval de Río' in pg.inner_text('#tabBody .evc'), 'aviso de carnaval'
    eh=pg.inner_html('#tabBody .evc'); assert 'programaci' in eh.lower() and 'wikipedia.org' in eh and 'google.com/search' in eh
    assert 'Fiesta del lugar' in pg.inner_text('#days'), 'la fiesta aparece en el día'
    pg.evaluate("document.querySelector('#tabBody .evc').scrollIntoView({block:'start'}); window.scrollBy(0,-80)"); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_42carnaval.png')
    pg.evaluate("[...document.querySelectorAll('#days .day')].find(d=>d.innerText.includes('Sambódromo')||d.innerText.includes('Blocos')).scrollIntoView()"); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_42carnavalDia.png')
    aa(pg,'carnaval'); print('scrollWidthCarnaval', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(250); pg.evaluate("document.querySelector('#tabBody .evc').scrollIntoView({block:'start'}); window.scrollBy(0,-80)"); pg.wait_for_timeout(200); pg.screenshot(path=f'shots/{mode}_42carnavalDark.png'); pg.evaluate("setTheme('light')")
    # cambiar una actividad nunca trae la fiesta fuera de sus fechas; editar las fechas a julio la saca sin borrar nada
    pg.evaluate("cur.start='2027-07-10'; cur.days=schedule(cur); saveCur(); renderTrip()"); pg.wait_for_timeout(500)
    assert not pg.query_selector('#tabBody .evc') and 'Fiesta del lugar' not in pg.inner_text('#days'), 'en julio no hay carnaval'
    assert pg.evaluate("cur.pool[0].filter(p=>p.ev).every(p=>p.on[0]==='0')"), 'las fiestas quedan guardadas pero apagadas'
    pg.evaluate("trips=trips.filter(x=>x.id!=='rioC'); saveTrips(); renderHome()"); pg.wait_for_timeout(300)
    # v0.34 (pedido 2 de Gonzalo · mejora 164): compartir el viaje armado (enlace de solo lectura, texto y archivo)
    assert pg.evaluate('trips.length')>0, 'hay un viaje para compartir'
    pg.evaluate("""(()=>{ cur=trips[0]; cur.bookings=(cur.bookings||[]).filter(b=>b.id!=='shx'); cur.bookings.push({id:'shx',type:'hotel',title:'Hotel Secreto Prueba',address:'Calle Falsa 123',date:cur.start,time:'15:00',endDate:cur.days[2].date,code:'ZXQ987',price:'777',cur:'USD',link:'https://pago.example/token=SECRETO',notes:'nota privada PIN 4321',file:'f1'});
      cur.days[1].items[0]&&(cur.days[1].items[0].done=true); const pk=Object.values(cur.packing)[0]; pk[0].on=true; saveCur(); tab='plan'; renderTrip(); })()"""); pg.wait_for_timeout(500)
    pg.click('#shareTrip'); pg.wait_for_timeout(900)
    lk=pg.evaluate('SH.link'); print('shareLen', len(lk))
    assert lk.startswith('https://gpereira-ucip.github.io/travel-wizard/#/ver/'), lk[:80]
    assert pg.inner_text('#shLink')==lk and 'caracteres' in pg.inner_text('#shSize') and pg.query_selector('#shCopy')
    assert up.quote(lk,safe='') in pg.get_attribute('#shActs a[href^="https://wa.me/"]','href'), 'WhatsApp con el enlace'
    code=lk.split('#/ver/')[1]; dec=json.dumps(pg.evaluate("c=>shUnpack(c)", code), ensure_ascii=False)
    for bad in ['ZXQ987','SECRETO','PIN 4321','"file"','"777"','"notes"','"link"']: assert bad not in dec, ('no se comparte', bad)
    assert 'Hotel Secreto Prueba' in dec and 'Calle Falsa 123' in dec, 'la reserva sí va (sin datos sensibles)'
    n0=pg.evaluate('trips[0].travelers[0].name'); assert n0 in dec
    pg.screenshot(path=f'shots/{mode}_43compartir.png')
    pg.check('[data-sho=money]'); pg.wait_for_timeout(500); assert '"777"' in json.dumps(pg.evaluate("c=>shUnpack(c)", pg.evaluate('SH.link').split('#/ver/')[1])), 'con montos va el precio'
    pg.uncheck('[data-sho=money]'); pg.uncheck('[data-sho=names]'); pg.wait_for_timeout(500)
    d2=pg.evaluate("c=>shUnpack(c)", pg.evaluate('SH.link').split('#/ver/')[1]); assert d2['travelers'][0]['name']=='Viajero 1' and n0 not in json.dumps(d2,ensure_ascii=False), 'sin nombres'
    assert all(k=='Para todo el grupo' or k.startswith('Viajero') for k in d2['packing']), d2['packing'].keys()
    pg.check('[data-sho=names]'); pg.uncheck('[data-sho=pk]'); pg.uncheck('[data-sho=bk]'); pg.wait_for_timeout(500)
    d3=pg.evaluate("c=>shUnpack(c)", pg.evaluate('SH.link').split('#/ver/')[1]); assert d3['bookings']==[] and d3['packing']=={}, 'sin reservas ni valijas'
    pg.check('[data-sho=pk]'); pg.check('[data-sho=bk]'); pg.wait_for_timeout(500); l1=len(pg.evaluate('SH.link'))
    pg.uncheck('[data-sho=rich]'); pg.wait_for_timeout(500); l2=len(pg.evaluate('SH.link')); assert l2<=l1, ('sin fotos es más corto', l1, l2)
    pg.check('[data-sho=rich]'); pg.wait_for_timeout(500)
    tx=pg.evaluate('shareText(SH.clean)'); assert all(x in tx for x in ['ITINERARIO','RESERVAS','VALIJAS','PRESUPUESTO','Hotel Secreto Prueba','☑','Día 1']) and 'ZXQ987' not in tx and 'PIN' not in tx, tx[:400]
    assert pg.evaluate("shClean(SH.clean).days.length")==pg.evaluate("cur.days.length"), 'el viaje entero'
    pg.screenshot(path=f'shots/{mode}_43compartirB.png', full_page=True); pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    code=pg.evaluate('SH.link').split('#/ver/')[1]; ntr=pg.evaluate('trips.length')
    # quien recibe el enlace: vista de solo lectura
    pg.goto('about:blank'); pg.goto('file://'+HTML+'#/ver/'+code); pg.wait_for_timeout(1500)
    assert pg.query_selector('#sharedPg .shbar') and 'Te compartieron este viaje' in pg.inner_text('.shbar'), 'vista compartida'
    assert len(pg.query_selector_all('#sharedPg .day'))==pg.evaluate('SH.view.days.length') and pg.evaluate('location.hash')=='#/ver/'+code
    body=pg.inner_text('#app'); assert 'Hotel Secreto Prueba' in body and 'ZXQ987' not in body and 'Valijas' in body and 'Presupuesto' in body and '✓ hecho' in body
    assert not pg.query_selector('#sharedPg [data-done], #sharedPg [data-swap], #sharedPg input'), 'solo lectura'
    print('scrollWidthCompartido', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.screenshot(path=f'shots/{mode}_44visto.png'); aa(pg,'viaje compartido')
    pg.evaluate("document.querySelector('#shBk').scrollIntoView()"); pg.wait_for_timeout(200); pg.screenshot(path=f'shots/{mode}_44vistoB.png')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(250); pg.evaluate("window.scrollTo(0,0)"); pg.screenshot(path=f'shots/{mode}_44vistoDark.png'); pg.evaluate("setTheme('light')")
    pg.click('#shSave'); pg.wait_for_timeout(700)
    assert pg.evaluate('trips.length')==ntr+1 and pg.evaluate('location.hash').startswith('#/viaje/') and pg.evaluate('!!cur.shareKey'), 'guardar una copia'
    assert pg.evaluate("cur.bookings.every(b=>!b.code&&!b.notes&&!b.link)") and pg.query_selector('#days .day [data-done]'), 'la copia se puede editar'
    pg.goto('about:blank'); pg.goto('file://'+HTML+'#/ver/'+code); pg.wait_for_timeout(1200)
    assert 'Ya tenés una copia' in pg.inner_text('.shbar') and pg.query_selector('#shOpen'), 'reconoce la copia'
    pg.click('#shOpen'); pg.wait_for_timeout(500); assert pg.evaluate('cur.shareKey') and pg.evaluate('trips.length')==ntr+1
    # enlace malicioso: javascript: y HTML no pasan
    evil=pg.evaluate("""shPack({name:'<img src=x onerror=alert(1)>Malo',start:'2027-03-01',stops:[{name:'X<b>',nights:1,img:'javascript:alert(1)'}],days:[{date:'2027-03-01',stop:0,kind:'llegada',items:[{ref:'a',time:'10:00'}]},{date:'2027-03-02',stop:7,items:[]}],
      pool:{0:[{id:'a',title:'<script>alert(1)</script>',url:'javascript:alert(2)',img:'x" onerror="alert(3)',cats:['zzz'],cost:9}]},travelers:[{name:'<i>Z</i>',age:'robot'}],budget:{level:'zz'},bookings:[{type:'malo'},{type:'vuelo',title:'<b>V</b>',date:'x'}],accent:'zz',packing:{'<i>Z</i>':[{item:'<b>a</b>'}]}})""")
    pg.goto('about:blank'); pg.goto('file://'+HTML+'#/ver/'+evil); pg.wait_for_timeout(1200)
    h=pg.inner_html('#app'); assert pg.query_selector('#sharedPg .shbar') and 'javascript:' not in h and '<script' not in h and '<img src="x"' not in h and 'onerror="alert' not in h and '<b>V' not in h, h[:600]
    assert len(pg.query_selector_all('#sharedPg .day'))==1 and pg.evaluate("SH.view.budget.level")=='moderado' and pg.evaluate("SH.view.bookings.length")==1
    pg.goto('about:blank'); pg.goto('file://'+HTML+'#/ver/zAAAAAAAAAAAAAAAAAAAA'); pg.wait_for_timeout(1200)
    assert 'No pude abrir este viaje' in pg.inner_text('#app'), 'enlace dañado'
    pg.screenshot(path=f'shots/{mode}_45roto.png'); pg.click('#shHome'); pg.wait_for_timeout(400); assert pg.evaluate('location.hash') in ('#/','')
    pg.evaluate("openSearch()"); pg.wait_for_timeout(300); pg.fill('#sq','compartir'); pg.wait_for_timeout(400); assert 'Compartir un viaje' in pg.inner_text('#sOut'); pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    pg.evaluate("trips=trips.filter(x=>!x.shareKey); trips.forEach(t=>{ t.bookings=(t.bookings||[]).filter(b=>b.id!=='shx'); }); saveTrips(); renderHome()"); pg.wait_for_timeout(300)
    # v0.35 (pedido 3 de Gonzalo · mejora 151): gastos compartidos tipo Splitwise
    pg.evaluate("""(()=>{ const c=JSON.parse(JSON.stringify(trips[0])); c.id='gstest'; c.name='Prueba gastos'; c.travelers=[{name:'Ana',age:'adulto'},{name:'Beto',age:'adulto'},{name:'Caro',age:'adulto'}]; delete c.gastos; delete c.archived;
      trips.unshift(c); saveTrips(); cur=c; BTAB=null; tab='plata'; renderTrip(); })()"""); pg.wait_for_timeout(500)
    assert pg.query_selector('#tabBody .bseg [data-bt=est][aria-pressed=true]') and pg.query_selector('#tabBody .money'), 'viaje sin gastos abre en el estimado (viajes viejos sin migración)'
    pg.click('[data-bt=gas]'); pg.wait_for_timeout(300); assert pg.query_selector('.gsempty') and pg.evaluate('Array.isArray(cur.gastos)')
    # el algoritmo: menos pagos que el método «el que más debe paga al que más recibe»
    assert len(pg.evaluate("gsSettle({A:500,B:400,C:-400,D:-300,E:-200})"))==3, pg.evaluate("gsSettle({A:500,B:400,C:-400,D:-300,E:-200})")
    assert len(pg.evaluate("gsSettle({A:3000,B:-1000,C:-2000})"))==2 and pg.evaluate("gsSettle({A:0,B:0})")==[]
    big=pg.evaluate("(()=>{ const b={}; let s=0; for(let i=0;i<20;i++){ const v=i<19?((i*7919)%5000-2500):0; b['P'+i]=v; s+=v; } b.P19=-s; const M=gsSettle(b); const r={...b}; M.forEach(m=>{ r[m.from]+=m.cents; r[m.to]-=m.cents; }); return [M.length, Object.values(r).every(v=>v===0)]; })()")
    assert big[1] and big[0]<=19, ('20 personas: cierra', big)
    def gs_add(amt, what=None, by=None, among_off=(), parts=None, cur_=None, kind=None, to=None):
        pg.click('#gsAdd'); pg.wait_for_timeout(250)
        if kind: pg.click(f'.gsm [data-gk={kind}]')
        if what is not None: pg.fill('#gs_what', what)
        pg.fill('#gs_amt', amt)
        if cur_: pg.select_option('#gs_cur', cur_)
        if by is not None: pg.click(f'.gsm [data-gby="{by}"]')
        if to is not None: pg.click(f'.gsm [data-gto="{to}"]')
        for i in among_off: pg.click(f'.gsm [data-gam="{i}"]')
        if parts:
            pg.click('.gsm [data-gsp=amt]')
            for i,v in parts.items(): pg.fill(f'.gsm [data-gpart="{i}"]', v)
        pg.click('#gs_ok'); pg.wait_for_timeout(300)
    pg.click('#gsAdd'); pg.wait_for_timeout(250); pg.click('#gs_ok'); pg.wait_for_timeout(150)
    assert 'mayor que cero' in pg.inner_text('#gs_err'), 'sin monto no guarda'
    pg.fill('#gs_amt','9000'); assert 'Le toca a cada uno' in pg.inner_text('#gs_hint') and '3.000' in pg.inner_text('#gs_hint'), pg.inner_text('#gs_hint')
    pg.click('#gs_all'); pg.click('#gs_ok'); pg.wait_for_timeout(150); assert 'al menos una persona' in pg.inner_text('#gs_err')
    pg.click('#gs_all'); assert pg.inner_text('#gs_err')=='', 'el error se borra al corregir'; pg.fill('#gs_what','Cena'); pg.screenshot(path=f'shots/{mode}_46gastoForm.png'); pg.click('#gs_ok'); pg.wait_for_timeout(300)
    cc=pg.evaluate('cur.budget.cur')
    gs_add('3000','Taxi', by=1, among_off=(0,))
    # montos distintos: primero mal (no suma), después bien
    pg.click('#gsAdd'); pg.wait_for_timeout(250); pg.fill('#gs_what','Helados'); pg.fill('#gs_amt','1000'); pg.click('.gsm [data-gby="2"]'); pg.click('.gsm [data-gam="2"]')
    pg.click('.gsm [data-gsp=amt]'); pg.fill('.gsm [data-gpart="0"]','600'); pg.fill('.gsm [data-gpart="1"]','300')
    assert 'Faltan repartir' in pg.inner_text('#gs_hint'); pg.click('#gs_ok'); pg.wait_for_timeout(150); assert 'tienen que sumar' in pg.inner_text('#gs_err')
    assert not pg.is_visible('.gsm [data-gpart="2"]'), 'quien no participa no tiene casillero'
    pg.fill('.gsm [data-gpart="1"]','400'); assert 'cierran justo' in pg.inner_text('#gs_hint'); pg.click('#gs_ok'); pg.wait_for_timeout(300)
    R=pg.evaluate('gsCalc(cur)')[cc]
    assert R['spent']==1300000 and R['bal']=={'Ana':540000,'Beto':-190000,'Caro':-350000}, R
    assert sorted((m['from'],m['to'],m['cents']) for m in R['moves'])==[('Beto','Ana',190000),('Caro','Ana',350000)], R['moves']
    txt=pg.inner_text('.gscur'); assert 'Caro le paga a Ana' in txt and 'Beto le paga a Ana' in txt and 'tiene que recibir' in txt and '13.000' in txt, txt
    assert len(pg.query_selector_all('.gslist .gsrow'))==3 and 'Gastos · 3' in pg.inner_text('.bseg')
    print('scrollWidthGastos', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.screenshot(path=f'shots/{mode}_46gastos.png', full_page=True); aa(pg,'gastos compartidos')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(250); pg.screenshot(path=f'shots/{mode}_46gastosDark.png'); pg.evaluate("setTheme('light')")
    # «Ya se lo pagó»: queda un solo pago
    pg.click('[data-gspay] >> nth=0'); pg.wait_for_timeout(300)
    R=pg.evaluate('gsCalc(cur)')[cc]; assert len(R['moves'])==1 and R['spent']==1300000 and pg.query_selector('.gsrow.pago'), R
    # pago manual entre ustedes (el que falta) → a mano
    m=R['moves'][0]; ppl=pg.evaluate('gsPeople(cur)')
    gs_add(str(m['cents']//100), kind='pago', by=ppl.index(m['from']), to=ppl.index(m['to']))
    assert 'Están a mano' in pg.inner_text('.gscur'), pg.inner_text('.gscur')
    # otra moneda: se cuenta aparte
    other='EUR' if cc!='EUR' else 'USD'
    gs_add('90','Museo', cur_=other)
    assert len(pg.query_selector_all('.gscur'))==2 and pg.evaluate(f"gsCalc(cur)['{other}'].moves.length")==2
    # copiar las cuentas
    tx=pg.evaluate('gsText(cur)'); assert 'Gastos compartidos · Prueba gastos' in tx and 'le paga a' in tx and f'En {other}' in tx, tx
    # editar y borrar
    pg.click('.gsrow:has-text("Museo") [data-gsed]'); pg.wait_for_timeout(250); assert pg.input_value('#gs_what')=='Museo' and pg.input_value('#gs_amt')=='90'
    pg.click('#gs_del'); pg.wait_for_timeout(200); pg.click('#cfOk'); pg.wait_for_timeout(300); assert len(pg.query_selector_all('.gscur'))==1
    pg.click('.gsrow:has-text("Taxi") [data-gsed]'); pg.wait_for_timeout(250); pg.fill('#gs_amt','3.000,50'); pg.click('#gs_ok'); pg.wait_for_timeout(300)
    assert pg.evaluate("cur.gastos.find(g=>g.what==='Taxi').amt")==3000.5 and pg.evaluate(f"Object.values(gsCalc(cur)['{cc}'].bal).reduce((a,b)=>a+b,0)")==0, 'centavos'
    # renombrar un viajero en Editar: sus gastos lo siguen
    pg.evaluate("applyTripEdit({accent:cur.accent||'clasico', name:cur.name, start:cur.start, stops:cur.stops.map(s=>({...s})), travelers:[{name:'Anita',age:'adulto'},{name:'Beto',age:'adulto'},{name:'Caro',age:'adulto'}], interests:[...cur.interests], pace:cur.pace, budget:{...cur.budget}})"); pg.wait_for_timeout(900)
    js=pg.evaluate('JSON.stringify(cur.gastos)'); assert 'Anita' in js and '"Ana"' not in js and pg.evaluate('gsPeople(cur)')==['Anita','Beto','Caro'], js
    assert pg.query_selector('.bseg [data-bt=gas][aria-pressed=true]'), 'vuelve a Gastos'
    # los gastos no viajan en «Compartir» y la copia duplicada sale sin gastos
    assert 'Taxi' not in json.dumps(pg.evaluate("shClean(cur,{bk:true,pk:true,money:true,names:true,rich:true})"), ensure_ascii=False)
    pg.reload(); pg.wait_for_timeout(900); assert pg.evaluate("trips.find(t=>t.id==='gstest').gastos.length")==5, 'quedan guardados'
    pg.evaluate("cur=trips.find(t=>t.id==='gstest'); BTAB=null; tab='plata'; renderTrip()"); pg.wait_for_timeout(400); assert pg.query_selector('.bseg [data-bt=gas][aria-pressed=true]') and pg.query_selector('.gscur')
    pg.click('[data-bt=est]'); pg.wait_for_timeout(250); assert pg.query_selector('#tabBody .money') and pg.query_selector('#tabBody [data-l]')
    pg.evaluate("trips=trips.filter(x=>x.id!=='gstest'); saveTrips(); cur=null; renderHome()"); pg.wait_for_timeout(300)
    # v0.36 (mejora 34): modo agencia: cliente por viaje y «📘 Entregar al cliente» (bitácora .html con la marca)
    pg.evaluate("""localStorage.setItem('tw.agency', JSON.stringify({on:true,name:'Rumbo Sur Viajes',tag:'Viajes a medida',color:'mar',tel:'+54 9 11 5555-1234',mail:'hola@rumbosur.com',web:'rumbosur.com',leg:'Legajo 1234'}));
      (()=>{ const c=JSON.parse(JSON.stringify(trips[0])); c.id='bttest'; c.name='Prueba bitácora'; delete c.client; delete c.archived; delete c.accent;
        c.bookings=[{id:'btb1',type:'vuelo',title:'Vuelo de ida',date:c.start,time:'08:15',code:'ABC123',notes:'NOTA SECRETA',link:'https://pago.example/x',price:'500',cur:'USD',from:'EZE',to:'MAD'}];
        trips.unshift(c); saveTrips(); applyAgencyBrand(); cur=c; tab='plan'; renderTrip(); })()"""); pg.wait_for_timeout(700)
    assert 'Entregar al cliente' in pg.inner_text('#bitaTrip'), 'con agencia el botón dice Entregar al cliente'
    pg.click('#editTrip'); pg.wait_for_timeout(300); assert pg.query_selector('#e_clName'), 'Editar tiene Cliente con agencia'
    pg.fill('#e_clName','Familia Gómez'); pg.fill('#e_clTel','+54 9 11 4444-0000'); pg.click('#e_save'); pg.wait_for_timeout(700)
    assert pg.evaluate('cur.client')=={'name':'Familia Gómez','tel':'+54 9 11 4444-0000','mail':''}, pg.evaluate('cur.client')
    pg.click('#bitaTrip'); pg.wait_for_timeout(900)
    assert pg.query_selector('.modal #btFrame') and pg.evaluate("document.querySelector('#btFrame').srcdoc.length")>2000, 'vista previa'
    H=pg.evaluate('BT.html')
    for k in ['Preparada para <b>Familia Gómez</b>','Rumbo Sur Viajes','ABC123','Día 1','Vuelo de ida','https://wa.me/5491155551234','Legajo 1234','Bitácora de viaje','sitios oficiales']: assert k in H, k
    for k in ['NOTA SECRETA','pago.example','4444','<script','USD 500']: assert k not in H, ('no debe ir', k)
    assert '#/ver/' in H or pg.evaluate('typeof CompressionStream')!='function', 'enlace para abrirlo en la app'
    print('scrollWidthBitacoraModal', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.screenshot(path=f'shots/{mode}_47bitacoraModal.png')
    pg.click('[data-bto=codes]'); pg.wait_for_timeout(600); assert 'ABC123' not in pg.evaluate('BT.html'), 'sin códigos'
    pg.click('[data-bto=money]'); pg.wait_for_timeout(600); assert 'USD 500' in pg.evaluate('BT.html') and 'Presupuesto' in pg.evaluate('BT.html'), 'con montos'
    pg.click('[data-bto=codes]'); pg.click('[data-bto=money]'); pg.wait_for_timeout(600)
    with pg.expect_download() as dl: pg.click('#btDl')
    assert dl.value.suggested_filename=='bitacora-prueba-bitacora.html', dl.value.suggested_filename
    bh=open(dl.value.path(),encoding='utf-8').read(); assert 'Familia Gómez' in bh and 'ABC123' in bh
    p2=ctx.new_page(); p2.route('**/*', lambda r,req: r.abort()); p2.set_content(bh); p2.wait_for_timeout(300)
    print('scrollWidthBitacora', p2.evaluate('document.documentElement.scrollWidth')); assert p2.evaluate('document.documentElement.scrollWidth')==390
    p2.screenshot(path=f'shots/{mode}_47bitacora.png', full_page=True); assert not p2.evaluate(AAJS), ('contraste bitácora', p2.evaluate(AAJS))
    p2.emulate_media(color_scheme='dark'); p2.wait_for_timeout(200); p2.screenshot(path=f'shots/{mode}_47bitacoraDark.png'); assert not p2.evaluate(AAJS), ('contraste bitácora oscura', p2.evaluate(AAJS))
    p2.close(); pg.evaluate('closeModal()'); pg.wait_for_timeout(300)
    # nombre del cliente con HTML: escapado
    pg.evaluate("cur.client={name:'<img src=x onerror=alert(1)>'}; saveCur()"); assert '<img src=x' not in pg.evaluate("bitacoraHTML(cur,{})") and '<img src=x' not in pg.evaluate("tripCardHTML(cur)")
    pg.evaluate("cur.client={name:'Familia Gómez',tel:'1',mail:''}; saveCur(); cur=null; renderHome()"); pg.wait_for_timeout(400)
    assert '👤 Familia Gómez' in pg.inner_text('#app'), 'la tarjeta del inicio muestra el cliente'
    pg.evaluate("renderAgency()"); pg.wait_for_timeout(400); assert pg.query_selector('[data-cltrip=bttest]') and 'Entregar al cliente' in pg.text_content('#agencyPg')
    pg.click('[data-cltrip=bttest]'); pg.wait_for_timeout(500); assert pg.evaluate('cur&&cur.id')=='bttest', 'abre el viaje desde la lista de clientes'
    pg.evaluate("openSearch()"); pg.wait_for_timeout(300); pg.fill('#sq','Gómez'); pg.wait_for_timeout(400); assert 'Prueba bitácora' in pg.inner_text('#sOut'); pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    # duplicar: la copia sale sin cliente; sin agencia el botón es «Bitácora» y no aparece Cliente si el viaje no tiene
    pg.evaluate("cur=trips.find(t=>t.id==='bttest'); renderTrip(); duplicateTrip(true)"); pg.wait_for_timeout(700); pg.evaluate("closeModal()"); assert pg.evaluate("cur.client===undefined && cur.name==='Prueba bitácora (copia)'")
    pg.evaluate("trips=trips.filter(x=>x.id!==cur.id); saveTrips(); localStorage.removeItem('tw.agency'); applyAgencyBrand(); cur=trips.find(t=>t.id==='bttest'); delete cur.client; saveCur(); tab='plan'; renderTrip()"); pg.wait_for_timeout(500)
    assert pg.inner_text('#bitaTrip').strip()=='📘 Bitácora'; pg.click('#editTrip'); pg.wait_for_timeout(300); assert not pg.query_selector('#e_clName'); pg.evaluate('closeModal()')
    pg.click('#bitaTrip'); pg.wait_for_timeout(800); H=pg.evaluate('BT.html'); assert pg.query_selector('#btAg') and 'Armada con Travel Wizard' in H and 'Preparada' not in H and 'Rumbo' not in H
    pg.screenshot(path=f'shots/{mode}_47bitacoraSola.png'); pg.evaluate('closeModal()')
    pg.evaluate("trips=trips.filter(x=>x.id!=='bttest'); saveTrips(); cur=null; renderHome()"); pg.wait_for_timeout(300)
    # v0.37 (mejora 35): página de venta #/conoce
    pg.evaluate("cur=null; renderHome()"); pg.wait_for_timeout(300); pg.click('#goLand'); pg.wait_for_timeout(500)
    assert pg.query_selector('#landPg') and pg.evaluate('location.hash')=='#/conoce', 'abre la página de venta'
    T=pg.inner_text('#app')
    for k in ['Todo tu viaje','En tres pasos','Lo que hace por vos','Así se ve','Lo que dicen','Preguntas frecuentes','Las primeras opiniones','Pantallas de ejemplo']: assert k in T, k
    assert len(pg.query_selector_all('.lnb'))==8 and len(pg.query_selector_all('.lnshot'))==4 and len(pg.query_selector_all('#lnFaq details'))==7
    assert '%d\nmejoras hechas'%pg.evaluate('ROADMAP.done.length') in pg.inner_text('.lnstats'), 'cifra real de mejoras'
    print('scrollWidthLanding', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.screenshot(path=f'shots/{mode}_48landing.png'); pg.screenshot(path=f'shots/{mode}_48landingFull.png', full_page=True)
    aa(pg,'página de venta')
    pg.evaluate("document.querySelector('#lnShots').scrollIntoView()"); pg.wait_for_timeout(200)
    pg.click('[data-lnd="2"]'); pg.wait_for_timeout(900)
    assert pg.evaluate("document.querySelector('[data-lnd=\"2\"]').getAttribute('aria-current')")=='true' and pg.evaluate("document.querySelector('#lnShots').scrollLeft")>200, 'los puntos mueven las pantallas'
    pg.evaluate("document.querySelector('#lnShots').scrollTo({left:0})"); pg.wait_for_timeout(400); assert pg.evaluate('LN.i')==0, 'deslizar marca el punto'
    pg.screenshot(path=f'shots/{mode}_48landingShots.png')
    pg.click('#lnFaq details:nth-child(4) summary'); pg.wait_for_timeout(200); assert 'En tu dispositivo' in pg.inner_text('#lnFaq')
    pg.click('#lnTell'); pg.wait_for_timeout(300); assert 'Gracias' in pg.inner_text('body'), 'sin contacto: aviso amable'
    # testimonios: solo los que tienen permiso (ok:true), escapados
    pg.evaluate("TESTIMONIALS.push({q:'Nos ordenó el viaje <b>entero</b>',who:'Mariana',trip:'Roma 2027',ok:true},{q:'Sin permiso',who:'X'}); renderLanding()"); pg.wait_for_timeout(400)
    T=pg.inner_text('#app'); assert 'Nos ordenó el viaje <b>entero</b>' in T and 'Mariana · Roma 2027' in T and 'Sin permiso' not in T and not pg.query_selector('#lnNoQuotes')
    pg.evaluate("TESTIMONIALS.length=0")
    # desde el buscador, por URL, y el botón arma un viaje
    pg.evaluate("renderHome(); openSearch()"); pg.wait_for_timeout(300); pg.fill('#sq','preguntas frecuentes'); pg.wait_for_timeout(400); assert 'Conocé Travel Wizard' in pg.inner_text('#sOut'); pg.evaluate('closeModal()'); pg.wait_for_timeout(300)
    pg.evaluate("location.hash='#/conoce'"); pg.wait_for_timeout(500); assert pg.query_selector('#landPg'), 'abre por URL'
    pg.click('#lnGo'); pg.wait_for_timeout(500); assert pg.evaluate('!!wz') or pg.query_selector('.modal'), 'el botón arranca el asistente (o avisa el límite)'
    pg.evaluate("closeModal(); wz=null; cur=null; renderHome()"); pg.wait_for_timeout(300)
    # v0.38 (mejora 36): términos, privacidad y aviso de publicidad #/legal/<sección>
    pg.evaluate("closeModal(); cur=null; renderHome()"); pg.wait_for_timeout(300)
    pg.click('.foot [data-legal="terminos"]'); pg.wait_for_timeout(500)
    assert pg.query_selector('#legalPg') and pg.evaluate('location.hash')=='#/legal/terminos', 'abre términos desde el pie'
    T=pg.inner_text('#app')
    for k in ['Términos, privacidad y publicidad','Borrador en revisión','En pocas palabras','no vende','requisitos de entrada','Descargar una copia','hasta %d viajes activos'%pg.evaluate('PLANS.free.trips'),'Ley aplicable','Todavía no hay una dirección de contacto']: assert k.lower() in T.lower(), k
    assert len(pg.query_selector_all('.lgsec'))==13 and len(pg.query_selector_all('[data-lgto]'))==13
    print('scrollWidthLegal', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.screenshot(path=f'shots/{mode}_49legal.png'); aa(pg,'términos')
    pg.click('[data-lgto="terminos-12"]'); pg.wait_for_timeout(900); y=pg.evaluate("document.getElementById('lg-terminos-12').getBoundingClientRect().top"); assert 60<y<220, ('el índice lleva a la sección', y)
    pg.click('[data-lgt="privacidad"]'); pg.wait_for_timeout(400)
    assert pg.evaluate('location.hash')=='#/legal/privacidad' and pg.evaluate("document.querySelector('[data-lgt=privacidad]').getAttribute('aria-pressed')")=='true', 'pestaña privacidad'
    T=pg.inner_text('#app')
    for k in ['Política de privacidad','este dispositivo','IndexedDB','Wikipedia','Open-Meteo','OpenStreetMap','Anthropic','Tu ubicación','después del signo «#»','Borrar todos los datos','No usamos cookies propias','viajes guardados' if pg.evaluate('trips.length')!=1 else 'viaje guardado']: assert k in T, k
    assert pg.evaluate("[...document.querySelectorAll('.lgsec a[target=_blank]')].every(a=>a.rel.includes('noopener')&&a.href.startsWith('https://'))"), 'enlaces externos seguros'
    print('scrollWidthLegalPriv', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.screenshot(path=f'shots/{mode}_49legalPriv.png', full_page=True); aa(pg,'privacidad')
    pg.click('[data-lgt="publicidad"]'); pg.wait_for_timeout(400); assert pg.evaluate('location.hash')=='#/legal/publicidad'
    T=pg.inner_text('#app')
    for k in ['Aviso de publicidad','«Patrocinado»','¿Por qué veo esto?','sin costo extra','Hoy ningún enlace lleva código','no se mandan a ningún lado','No me interesa']: assert k in T, k
    aa(pg,'publicidad'); pg.screenshot(path=f'shots/{mode}_49legalPub.png')
    # afiliados y medición reales: el texto sigue a la configuración
    assert 'Hoy llevan código: Booking.com' in pg.evaluate("(()=>{const o=AFFILIATES.booking.id;AFFILIATES.booking.id='T1';const r=lgBodyHTML('publicidad');AFFILIATES.booking.id=o;return r})()")
    pg.click('#lgBrands'); pg.wait_for_timeout(400); assert pg.evaluate('location.hash')=='#/marcas', 'para marcas desde publicidad'
    pg.go_back(); pg.wait_for_timeout(500); assert pg.query_selector('#legalPg') and pg.evaluate('location.hash')=='#/legal/publicidad', 'atrás vuelve a la sección'
    pg.go_back(); pg.wait_for_timeout(500); assert pg.query_selector('#tripList'), 'atrás vuelve al inicio (las pestañas no apilan historial)'
    # descarga para el abogado: sin botones, con notas y las tres partes
    d=pg.evaluate('lgDocHTML()'); assert d.startswith('<!DOCTYPE html>') and 'Borrador para revisión legal' in d and '<button' not in d and '<script' not in d
    for k in ['Términos de uso','Política de privacidad','Aviso de publicidad','CONTACT_EMAIL','Ley aplicable']: assert k in d, k
    # por URL, sección desconocida, Ajustes, buscador y «¿Por qué veo esto?»
    pg.evaluate("location.hash='#/legal/privacidad'"); pg.wait_for_timeout(500); assert pg.query_selector('#legalPg') and 'Política de privacidad' in pg.inner_text('#lgBody'), 'abre por URL'
    pg.evaluate("location.hash='#/legal/xx'"); pg.wait_for_timeout(500); assert 'Términos de uso' in pg.inner_text('#lgBody') and pg.evaluate('location.hash')=='#/legal/terminos', 'sección desconocida → términos'
    pg.evaluate("renderHome(); openSettings()"); pg.wait_for_timeout(400); pg.click('.modal [data-legal="privacidad"]'); pg.wait_for_timeout(600)
    assert not pg.evaluate("$('#modalRoot').innerHTML.trim()") and pg.query_selector('#legalPg') and pg.evaluate('location.hash')=='#/legal/privacidad', 'desde Ajustes'
    pg.evaluate("renderHome(); openSearch()"); pg.wait_for_timeout(300); pg.fill('#sq','privacidad'); pg.wait_for_timeout(400); assert 'Términos y privacidad' in pg.inner_text('#sOut'); pg.evaluate('closeModal()'); pg.wait_for_timeout(300)
    assert 'data-legal="publicidad"' in pg.evaluate("sponWhy([],true)"), '¿por qué veo esto? lleva al aviso'
    pg.evaluate("renderLanding()"); pg.wait_for_timeout(300); assert len(pg.query_selector_all('#landPg [data-legal]'))==3, 'pie de la página de venta'
    pg.evaluate("cur=null; renderHome()"); pg.wait_for_timeout(300)
    # v0.40 (mejora 38): kit de prensa #/prensa
    import zipfile, io, struct
    pg.evaluate("cur=null; renderHome()"); pg.wait_for_timeout(300); pg.click('#goPress'); pg.wait_for_timeout(500)
    assert pg.query_selector('#pressPg') and pg.evaluate('location.hash')=='#/prensa', 'abre el kit de prensa'
    pg.wait_for_function("document.querySelectorAll('[data-prcv][data-ok]').length===5 && document.querySelectorAll('[data-prwm][data-ok]').length===2", timeout=30000)
    T=pg.inner_text('#app')
    for k in ['En una frase','Descripción corta','Descripción larga','Gonzalo Gabriel Pereira','viaje inventado','Muy pronto','Versión de prueba '+pg.evaluate('VERSION')]: assert k in T, k
    L=pg.evaluate('prTexts().map(x=>x.x.length)'); assert L[0]<=160 and L[1]<=350 and 700<L[2]<1500, L
    print('scrollWidthPrensa', pg.evaluate('document.documentElement.scrollWidth')); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.screenshot(path=f'shots/{mode}_50prensa.png', full_page=True); aa(pg,'kit de prensa')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_50prensaDark.png', full_page=True); pg.evaluate("setTheme('light')")
    with pg.expect_download(timeout=60000) as dl: pg.click('#prZip')
    assert dl.value.suggested_filename=='travel-wizard-kit-de-prensa-v%s.zip'%pg.evaluate('VERSION')
    z=zipfile.ZipFile(dl.value.path()); assert z.testzip() is None; N=z.namelist(); assert len(N)==18 and len(set(N))==18, N
    dim=lambda n: struct.unpack('>II', z.read(n)[16:24])
    for n in N:
        assert z.getinfo(n).file_size>60, n
        if n.endswith('.png'): assert z.read(n)[:8]==b'\x89PNG\r\n\x1a\n', n
        if n.startswith('capturas/'): open(f'shots/{mode}_kit_'+n.split('/')[1],'wb').write(z.read(n)); assert dim(n)==((1920,1080) if 'portada' in n else (1080,1920)), (n,dim(n))
        if n.startswith('logo/logotipo'): open(f'shots/{mode}_kit_'+n.split('/')[1],'wb').write(z.read(n))
    assert dim('logo/icono-app.png')==(1024,1024) and '<svg xmlns' in z.read('logo/simbolo-fondo-claro.svg').decode() and 'LEEME.txt' in N
    tx=' '.join(z.read(n).decode('utf-8') for n in N if n.endswith('.txt')); assert 'Cómo usarlo' in tx and not any(x and x in tx for x in pg.evaluate('trips.map(t=>t.name)')), 'sin datos de los viajes'
    print('kit KB', os.path.getsize(dl.value.path())//1024); pg.wait_for_timeout(200); assert not pg.is_disabled('#prZip') and 'Bajar todo' in pg.inner_text('#prZip')
    for sel,fn in [('[data-prdl=itinerario]','travel-wizard-captura-1-itinerario.png'),('[data-prsvg=icon]','travel-wizard-icono-app.svg'),('[data-prpng=dark]','travel-wizard-simbolo-fondo-oscuro.png'),('[data-prwd="1"]','travel-wizard-logotipo-fondo-oscuro.png')]:
        with pg.expect_download(timeout=30000) as dl: pg.click(sel)
        assert dl.value.suggested_filename==fn, dl.value.suggested_filename
    pg.evaluate("window.__cp=[]; Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async t=>{window.__cp.push(t)}}})")
    pg.click('[data-prcopy="1"]'); pg.click('[data-prhex="#e0a84f"]'); pg.click('#prFact'); pg.wait_for_timeout(200)
    c=pg.evaluate('window.__cp'); assert len(c)==3 and c[0]==pg.evaluate('prTexts()[1].x') and c[1]=='#e0a84f' and 'Creador: Gonzalo' in c[2], c
    # buscador, URL, Para marcas, página de venta y «atrás»
    pg.evaluate("renderHome(); openSearch()"); pg.wait_for_timeout(300); pg.fill('#sq','prensa'); pg.wait_for_timeout(400); assert 'Kit de prensa' in pg.inner_text('#sOut'); pg.evaluate('closeModal()'); pg.wait_for_timeout(300)
    pg.evaluate("renderBrands()"); pg.wait_for_timeout(300); pg.click('#brPress'); pg.wait_for_timeout(400); assert pg.query_selector('#pressPg'); pg.go_back(); pg.wait_for_timeout(400); assert pg.evaluate('location.hash')=='#/marcas', 'atrás vuelve a Para marcas'
    pg.evaluate("renderLanding()"); pg.wait_for_timeout(300); pg.click('#lnPress'); pg.wait_for_timeout(300); assert pg.query_selector('#pressPg')
    pg.evaluate("renderHome()"); pg.wait_for_timeout(300); pg.evaluate("location.hash='#/prensa'"); pg.wait_for_timeout(500); assert pg.query_selector('#pressPg'), 'abre por URL'
    pg.evaluate("cur=null; renderHome()"); pg.wait_for_timeout(300)
    # v0.41 (mejora 39): sponsor del viaje en la bitácora («Este viaje te lo acerca…») y ejemplo para marcas
    LOGO='data:image/png;base64,'+base64.b64encode(PNG).decode()
    pg.evaluate("""(()=>{ PREFS.ads='gen'; PREFS.adsV=ADS_V; savePrefs(); localStorage.removeItem('tw.agency'); localStorage.removeItem('tw.adstats'); AD_SEEN.clear(); applyAgencyBrand(); SPONSORS.length=0;
      const c=JSON.parse(JSON.stringify(trips[0])); c.id='sptest'; c.name='Prueba sponsor'; delete c.client; delete c.archived; delete c.btSpon; trips.unshift(c); saveTrips(); cur=c; tab='plan'; renderTrip(); })()"""); pg.wait_for_timeout(500)
    pg.click('#bitaTrip'); pg.wait_for_timeout(800); assert not pg.query_selector('#btSpon') and 'te lo acerca' not in pg.evaluate('BT.html') and 'disponible' not in pg.evaluate('BT.html'), 'sin sponsors no va nada'; pg.evaluate('closeModal()'); pg.wait_for_timeout(200)
    # sin where o con otro lugar no entra; con criterios necesita permiso; vencido no
    pg.evaluate("SPONSORS.push({id:'sin',brand:'SinLugar',url:'https://example.com/a'},{id:'otro',brand:'Otro',where:['home'],url:'https://example.com/b'},{id:'venc',brand:'Vencido',where:['bitacora'],to:'2020-01-01'},{id:'seg',brand:'Segmentado',where:['bitacora'],dest:[cur.stops[0].name],weight:500,url:'https://example.com/s'})")
    assert pg.evaluate('btSponFor(cur)') is None, 'con generales no mira el viaje'
    pg.evaluate("PREFS.ads='trip'; savePrefs()"); assert pg.evaluate('btSponFor(cur).s.id')=='seg' and 'destino' in ' '.join(pg.evaluate('btSponFor(cur).why'))
    pg.evaluate("PREFS.ads='gen'; savePrefs()")
    pg.evaluate("l=>SPONSORS.push({id:'gral',brand:'Valijas <b>Norte</b>',where:['bitacora'],text:'Equipaje liviano <script>x</script> para viajes largos.',url:'https://www.example.com/promo?utm_campaign=tw',cta:'Ver valijas',logo:l})", LOGO)
    assert pg.evaluate("[1,2,3].map(()=>btSponFor(cur).s.id).join()")=='gral,gral,gral', 'elección fija'
    pg.click('#bitaTrip'); pg.wait_for_timeout(1900); H=pg.evaluate('BT.html')
    assert pg.is_checked('#btSpon') and 'Patrocinado' in pg.inner_text('#btSponBox') and 'Es un aviso general' in pg.text_content('#btSponBox')
    for k in ['Este viaje te lo acerca','<span class="spl">Patrocinado</span>','rel="noopener sponsored"','utm_campaign=tw','Ver valijas','<small class="spu">example.com</small>',LOGO]: assert k in H, k
    assert '<script' not in H and '<b>Norte' not in H and H.count('class="sp"')==1 and H.index('class="sp"')<H.index('class="toc"')
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aaSheet(pg,'modal bitácora con sponsor'); pg.screenshot(path=f'shots/{mode}_51sponModal.png')
    with pg.expect_download() as dl: pg.click('#btDl')
    bh=open(dl.value.path(),encoding='utf-8').read(); assert 'te lo acerca' in bh; pg.wait_for_timeout(200)
    st=pg.evaluate("adLoad().s.gral.p.bitacora"); assert st['add']==1 and st['imp']==1, st
    p2=ctx.new_page(); reqs=[]; p2.route('**/*', lambda r,req: (reqs.append(req.url), r.abort())); p2.set_content(bh); p2.wait_for_timeout(300)
    assert not [u for u in reqs if 'example.com' in u], 'abrir el archivo no contacta a la marca'
    assert p2.evaluate('document.documentElement.scrollWidth')==390; assert not p2.evaluate(AAJS), ('contraste sponsor', p2.evaluate(AAJS)); p2.screenshot(path=f'shots/{mode}_51spon.png')
    p2.emulate_media(color_scheme='dark'); p2.wait_for_timeout(200); assert not p2.evaluate(AAJS), ('contraste sponsor oscuro', p2.evaluate(AAJS)); p2.screenshot(path=f'shots/{mode}_51sponDark.png')
    p2.emulate_media(media='print',color_scheme='light'); p2.wait_for_timeout(200); assert p2.is_visible('.spu') and p2.is_visible('.sp'); p2.screenshot(path=f'shots/{mode}_51sponPrint.png'); p2.close()
    # destildar: sale sin aviso, queda guardado en ese viaje y la copia arranca de nuevo
    pg.click('#btSpon'); pg.wait_for_timeout(600); assert 'te lo acerca' not in pg.evaluate('BT.html') and pg.evaluate('adLoad().s.gral.p.bitacora.hide')==1
    with pg.expect_download(): pg.click('#btDl')
    pg.wait_for_timeout(200); assert pg.evaluate('adLoad().s.gral.p.bitacora.add')==1, 'sin aviso no suma'
    pg.evaluate('closeModal()'); pg.wait_for_timeout(200); pg.click('#bitaTrip'); pg.wait_for_timeout(700); assert not pg.is_checked('#btSpon') and pg.evaluate("JSON.parse(localStorage.getItem('tw.trips')).find(t=>t.id==='sptest').btSpon")==False
    assert 'btSpon' not in json.dumps(pg.evaluate('shClean(cur)')); pg.evaluate('closeModal()')
    # agencia: solo si lo tilda
    pg.evaluate("delete cur.btSpon; saveCur(); localStorage.setItem('tw.agency', JSON.stringify({on:true,name:'Rumbo Sur Viajes',color:'mar'})); applyAgencyBrand(); renderTrip()"); pg.wait_for_timeout(400)
    pg.click('#bitaTrip'); pg.wait_for_timeout(700); assert not pg.is_checked('#btSpon') and 'te lo acerca' not in pg.evaluate('BT.html') and 'agencia va solo' in pg.inner_text('#btSponBox')
    pg.click('#btSpon'); pg.wait_for_timeout(600); assert 'te lo acerca' in pg.evaluate('BT.html') and 'Rumbo Sur' in pg.evaluate('BT.html'); pg.evaluate('closeModal()')
    # ejemplo para marcas (con agencia activa no toma su marca)
    pg.evaluate("trips=trips.filter(x=>x.id!=='sptest'); saveTrips(); SPONSORS.length=0; renderBrands()"); pg.wait_for_timeout(400); n0=pg.evaluate('trips.length')
    pg.click('#brDemo'); pg.wait_for_timeout(600); assert 'Tu marca' in pg.evaluate('SD.html') and 'Ejemplo para marcas' in pg.evaluate('SD.html') and 'Rumbo Sur' not in pg.evaluate('SD.html')
    pg.fill('#sdB','Café del Puerto'); pg.fill('#sdT','Tostado en origen.'); pg.wait_for_timeout(700); assert 'Café del Puerto' in pg.evaluate("document.querySelector('#sdFrame').srcdoc") and 'Tostado en origen.' in pg.evaluate('SD.html')
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aaSheet(pg,'ejemplo para marcas'); pg.screenshot(path=f'shots/{mode}_51demo.png')
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(300); pg.screenshot(path=f'shots/{mode}_51demoDark.png'); pg.evaluate("setTheme('light')")
    with pg.expect_download() as dl: pg.click('#sdDl')
    assert dl.value.suggested_filename=='ejemplo-bitacora-cafe-del-puerto.html', dl.value.suggested_filename
    p2=ctx.new_page(); p2.set_content(open(dl.value.path(),encoding='utf-8').read()); p2.wait_for_timeout(300); assert p2.evaluate('document.documentElement.scrollWidth')==390 and not p2.evaluate(AAJS); p2.screenshot(path=f'shots/{mode}_51demoFile.png', full_page=True); p2.close()
    pg.evaluate('closeModal()'); pg.wait_for_timeout(200); assert pg.evaluate('trips.length')==n0 and pg.evaluate("Object.keys(adLoad().s).includes('demo')")==False
    pg.evaluate("localStorage.removeItem('tw.agency'); applyAgencyBrand(); renderLegal('publicidad')"); pg.wait_for_timeout(300); assert 'te lo acerca' in pg.inner_text('#lgBody')
    pg.evaluate("PREFS.ads=''; savePrefs(); cur=null; renderHome()"); pg.wait_for_timeout(300)
    # mejora 40: panel interno de sponsors (#/sponsors)
    pg.evaluate("SPONSORS.length=0; localStorage.removeItem('tw.spadmin'); spApply(); renderBrands()"); pg.wait_for_timeout(300)
    pg.click('#brPanel'); pg.wait_for_timeout(400); assert pg.evaluate('location.hash')=='#/sponsors' and 'Todavía no hay sponsors' in pg.inner_text('#spList')
    pg.click('#spNew'); pg.wait_for_timeout(300); assert 'Falta la marca' in pg.inner_text('#spErr')
    pg.click('#spOk'); pg.wait_for_timeout(200); assert 'nombre de la marca' in pg.inner_text('#spErr') and pg.evaluate("spLoad().list.length")==0
    pg.fill('#spf_brand','Café del Puerto'); pg.fill('#spf_title','El mejor café'); pg.fill('#spf_text','Tostado en origen.'); pg.fill('#spf_url','javascript:alert(1)')
    pg.wait_for_timeout(100); assert 'Falta el enlace' in pg.inner_text('#spErr')
    pg.fill('#spf_url','https://example.com/?utm_source=tw'); pg.click('[data-spa=where][data-v=valijas]'); pg.wait_for_timeout(100)
    assert pg.is_visible('[data-spfor=valijas]') and not pg.is_visible('[data-spfor=itinerario]') and 'qué ítem' in pg.inner_text('#spErr')
    pg.click('[data-spa=pack][data-v=protector]'); pg.click('[data-spa=ints][data-v=gastronomia]'); pg.click('[data-spa=months][data-v="2"]'); pg.fill('#spf_dest','Italia, IT')
    pg.fill('#spf_from','2026-01-01'); pg.fill('#spf_to','2099-12-31'); pg.select_option('#spf_weight','2'); pg.wait_for_timeout(150)
    assert 'Listo para salir' in pg.inner_text('#spErr') and 'El mejor café' in pg.inner_text('#spPrev') and 'Protector' in pg.inner_text('#spPrev')
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aaSheet(pg,'editor de sponsor'); pg.screenshot(path=f'shots/{mode}_52spEdit.png')
    pg.click('#spOk'); pg.wait_for_timeout(300); s=pg.evaluate('spLoad().list[0]')
    assert s['brand']=='Café del Puerto' and s['where']==['home','valijas'] and s['pack']==['protector'] and s['ints']==['gastronomia'] and s['months']==[2] and s['dest']==['Italia','IT'] and s['weight']==2 and s['id'].startswith('cafe-del-puerto-'), s
    assert '1' in pg.inner_text('.spn.on') and 'Activo' in pg.inner_text('.spc .spst'); aa(pg,'panel sponsors'); pg.screenshot(path=f'shots/{mode}_52spPanel.png', full_page=True)
    # probar en este teléfono: entra a SPONSORS marcado, sin medir; al apagarlo sale
    assert pg.evaluate('SPONSORS.length')==0; pg.check('#spTest'); pg.wait_for_timeout(200)
    assert pg.evaluate("SPONSORS.length===1&&SPONSORS[0]._src==='test'&&document.body.classList.contains('sptest')")
    pg.evaluate("adLog(SPONSORS[0].id,'home','imp')"); assert pg.evaluate("!adLoad().s[SPONSORS[0].id]")
    pg.uncheck('#spTest'); pg.wait_for_timeout(200); assert pg.evaluate("SPONSORS.length===0&&!document.body.classList.contains('sptest')")
    # estados: programado, vencido, pausado, incompleto
    pg.evaluate("""(()=>{ const a=spLoad(); a.list.push({id:'prog',brand:'Prog',title:'t',text:'x',url:'https://a.com',from:'2099-01-01'},{id:'venc',brand:'Venc',title:'t',text:'x',url:'https://a.com',to:'2001-01-01'},{id:'inc',brand:'Inc'}); spSave(a); spDraw(); })()""")
    pg.wait_for_timeout(200); assert [pg.inner_text(f'.spn.{k} b') for k in ['on','next','old','off','inc']]==['1','1','1','0','1']
    pg.click('[data-spoff=prog]'); pg.wait_for_timeout(150); assert pg.inner_text('.spn.off b')=='1' and pg.evaluate("spLoad().list.find(x=>x.id==='prog').off")==True
    pg.click('[data-spdup=venc]'); pg.wait_for_timeout(150); assert pg.evaluate('spLoad().list.length')==5
    pg.click('[data-spdel=inc]'); pg.wait_for_timeout(200); pg.click('#cfOk'); pg.wait_for_timeout(200); assert pg.evaluate("!spLoad().list.some(x=>x.id==='inc')")
    # editar conserva campos que no están en el formulario
    pg.evaluate("(()=>{ const a=spLoad(); a.list[0].perks=['Asistencia 24 h']; a.list[0].lat=-34.6; a.list[0].lon=-58.4; spSave(a); spDraw(); })()")
    pg.click('[data-sped="'+s['id']+'"]'); pg.wait_for_timeout(300); pg.fill('#spf_title','Otro título'); pg.click('#spOk'); pg.wait_for_timeout(200)
    s2=pg.evaluate("spLoad().list.find(x=>x.brand==='Café del Puerto')"); assert s2['title']=='Otro título' and s2['perks']==['Asistencia 24 h'] and s2['lat']==-34.6 and s2['id']==s['id'], s2
    # el archivo: descargar, editar a mano, importar
    with pg.expect_download() as dl: pg.click('#spDl')
    assert dl.value.suggested_filename=='sponsors.json'; J=json.load(open(dl.value.path(),encoding='utf-8'))
    assert J['formato']=='travel-wizard-sponsors' and len(J['sponsors'])==4 and not any('_src' in x for x in J['sponsors'])
    pg.click('#spJson'); pg.wait_for_timeout(300); pg.fill('#spJsonTx','{malo'); pg.click('#spJsonOk'); pg.wait_for_timeout(100); assert 'error de formato' in pg.inner_text('#spJsonErr')
    pg.fill('#spJsonTx', json.dumps([{'id':'x1','brand':'Uno','title':'T','text':'X','url':'https://u.com','where':['home','nada'],'kind':['familia','raro'],'img':'javascript:1','evil':'<script>'}, 3]))
    pg.click('#spJsonOk'); pg.wait_for_timeout(100); assert 'descartar' in pg.inner_text('#spJsonErr'); pg.click('#spJsonOk'); pg.wait_for_timeout(300)
    L=pg.evaluate('spLoad().list'); assert len(L)==1 and L[0]=={'id':'x1','brand':'Uno','title':'T','text':'X','url':'https://u.com','where':['home'],'kind':['familia']}, L
    pg.set_input_files('#spFile', files=[{'name':'sponsors.json','mimeType':'application/json','buffer':json.dumps(J).encode()}]); pg.wait_for_timeout(500)
    assert pg.evaluate('spLoad().list.length')==5
    # sponsors.json del sitio: entra a la app sin tocar el código (solo los listos); el del archivo manda sobre el del código con el mismo id
    pg.evaluate("SPONSORS.push({id:'x1',brand:'Código',title:'C',text:'c',url:'https://c.com'})")
    assert pg.evaluate("spIngest({sponsors:[{id:'x1',brand:'Archivo',title:'A',text:'a',url:'https://a.com'},{id:'p',brand:'P',off:true,title:'t',text:'x',url:'https://a.com'},{brand:'Inc'}]})")
    assert pg.evaluate("SPONSORS.map(s=>s.brand+':'+(s._src||''))")==['Archivo:json'], pg.evaluate('SPONSORS.map(s=>s.brand)')
    assert pg.evaluate("activeSponsors('home').map(x=>x.s.brand)")==['Archivo']
    pg.evaluate("spIngest([])"); assert pg.evaluate("SPONSORS.map(s=>s.brand)")==['Código'] and pg.evaluate("spIngest('nada')")==False
    pg.evaluate("SPONSORS.length=0; SP_REMOTE=[]; spApply(); renderSpAdmin()"); pg.wait_for_timeout(300); assert pg.evaluate('document.documentElement.scrollWidth')==390
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(300); aa(pg,'panel sponsors oscuro'); pg.screenshot(path=f'shots/{mode}_52spPanelDark.png', full_page=True)
    pg.click('[data-sped]'); pg.wait_for_timeout(300); aaSheet(pg,'editor oscuro'); pg.screenshot(path=f'shots/{mode}_52spEditDark.png'); pg.evaluate("closeModal(); setTheme('light')")
    # buscador y atrás
    pg.evaluate('renderHome()'); pg.wait_for_timeout(300); pg.evaluate('openSearch()'); pg.wait_for_timeout(200); pg.fill('#sq','panel de sponsors'); pg.wait_for_timeout(300)
    assert 'Panel de sponsors' in pg.inner_text('#sOut'); pg.evaluate("localStorage.removeItem('tw.spadmin'); spApply(); closeModal()")
    # mejora 41: fechas flexibles («en marzo, 10 días», «finde largo»)
    P=lambda t: pg.evaluate(f"fxParse({json.dumps(t)},'2026-12-21')")
    assert P('en marzo, 10 días')=={'month':'2027-03','nights':9,'kind':None}, P('en marzo, 10 días')
    assert P('Finde largo de abril')=={'month':'2027-04','nights':3,'kind':'largo'}
    assert P('dos semanas en diciembre')=={'month':'2026-12','nights':14,'kind':None}
    assert P('julio 2028, una semana')=={'month':'2028-07','nights':7,'kind':None}
    assert P('el mes que viene 5 noches')=={'month':'2027-01','nights':5,'kind':None}
    assert P('un finde en setiembre')=={'month':'2027-09','nights':2,'kind':'finde'}
    assert P('semana santa')['nights'] is None and P('qwerty')=={'month':None,'nights':None,'kind':None} and P('al mar en enero')['month']=='2027-01'
    assert pg.evaluate("fxStarts('2027-03','largo').every(d=>D.parse(d).getUTCDay()===5) && fxStarts('2027-03',null).every(d=>D.parse(d).getUTCDay()===6) && fxStarts('2027-03','largo')[0]==='2027-03-05'")
    assert pg.evaluate("fxStarts('2020-01',null).length")==0
    pg.evaluate("cur=null; startWizard(null,true); wz.mode='varios'; wz.stops=[{name:'Praga',country:'',cc:'',admin:'',lat:null,lon:null,manual:true,nights:4},{name:'Viena',country:'',cc:'',admin:'',lat:null,lon:null,manual:true,nights:2}]; wz.step=1; renderWizard()")
    pg.wait_for_timeout(200); assert pg.query_selector('#start') and not pg.query_selector('#fxTxt'), 'por defecto, fecha exacta'
    pg.click('[data-fm="1"]'); pg.wait_for_timeout(200); assert pg.query_selector('#fxTxt') and pg.query_selector('.fxres') and len(pg.query_selector_all('[data-fxm]'))==12
    pg.fill('#fxTxt','en marzo, 10 días'); pg.wait_for_timeout(700)
    W=pg.evaluate("({s:wz.start, n:wz.stops.map(x=>x.nights), d:D.parse(wz.start).getUTCDay()})"); assert W['s'].startswith('2027-03') and W['n']==[6,3] and W['d']==6, W
    assert 'sábado' in pg.inner_text('.fxres') and pg.evaluate("document.activeElement.id")=='fxTxt', 'el texto no pierde el foco'
    assert pg.query_selector('[data-fxm="2027-03"].on') and pg.query_selector('[data-fxl="10d"].on')
    alt=pg.get_attribute('[data-fxp]:nth-child(2)','data-fxp'); pg.click(f'[data-fxp="{alt}"]'); pg.wait_for_timeout(150); assert pg.evaluate('wz.start')==alt
    pg.click('[data-fxl=largo]'); pg.wait_for_timeout(150); W=pg.evaluate("({n:wz.stops.map(x=>x.nights), d:D.parse(wz.start).getUTCDay()})")
    assert sum(W['n'])==3 and min(W['n'])>=1 and W['d']==5 and 'feriado' in pg.inner_text('#fxDyn'), W
    assert pg.evaluate('document.documentElement.scrollWidth')==390; pg.screenshot(path=f'shots/{mode}_53flex.png', full_page=True); aa(pg,'fechas flexibles')
    pg.click('[data-fxl=base]'); pg.wait_for_timeout(150); assert pg.evaluate('wz.stops.map(x=>x.nights)')==[4,2], 'como lo armé'
    pg.fill('#fxTxt','qwerty zzz'); pg.wait_for_timeout(700); assert pg.query_selector('.fxmiss')
    pg.click('[data-fxm="2027-03"]'); pg.wait_for_timeout(150); assert not pg.query_selector('.fxmiss')
    pg.click('[data-fxl="2sem"]'); pg.wait_for_timeout(150); assert sum(pg.evaluate('wz.stops.map(x=>x.nights)'))==14
    # volver al destino y tocar las noches deja de imponer la duración elegida
    pg.click('#wBack'); pg.wait_for_timeout(150); pg.click('#stops [data-n="0"][data-d="-1"]'); pg.wait_for_timeout(100); n1=pg.evaluate('wz.stops.map(x=>x.nights)'); pg.click('#wNext'); pg.wait_for_timeout(150)
    assert pg.evaluate('wz.stops.map(x=>x.nights)')==n1 and pg.query_selector('[data-fxl=base].on'), 'respeta el cambio manual'
    pg.click('[data-fm="0"]'); pg.wait_for_timeout(150); assert pg.query_selector('#start') and pg.evaluate('wz.start').startswith('2027-03'); pg.click('[data-fm="1"]'); pg.wait_for_timeout(150)
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(250); pg.screenshot(path=f'shots/{mode}_53flexDark.png'); pg.evaluate("setTheme('light')")
    for _ in range(4): pg.click('#wNext'); pg.wait_for_timeout(150)
    pg.wait_for_selector('.thero', timeout=30000); pg.wait_for_timeout(500)
    F=pg.evaluate('cur.flex'); assert F['month']=='2027-03' and F['nights'] is None and 'qwerty' in F['text'], F
    assert 'Fecha tentativa' in pg.inner_text('.thero .pills') and pg.evaluate("JSON.parse(localStorage.getItem('tw.trips'))[0].flex.month")=='2027-03'
    pg.screenshot(path=f'shots/{mode}_53flexTrip.png')
    pg.click('#editTrip'); pg.wait_for_timeout(300); assert 'Fecha tentativa' in pg.inner_text('.sheet') or 'Fecha tentativa' in pg.inner_text('body')
    pg.click('#e_save'); pg.wait_for_timeout(400); assert pg.evaluate('!!cur.flex'), 'guardar sin cambiar la fecha la deja tentativa'
    pg.click('#editTrip'); pg.wait_for_timeout(300); pg.fill('#e_start','2027-03-20'); pg.click('#e_save'); pg.wait_for_timeout(600)
    assert pg.evaluate('cur.flex') is None and pg.evaluate('cur.start')=='2027-03-20' and 'Fecha tentativa' not in pg.inner_text('.thero .pills')
    pg.evaluate("trips=trips.filter(x=>x.id!==cur.id); saveTrips(); cur=null; renderHome()"); pg.wait_for_timeout(200)
    # mejora 42: calendario visual para elegir salida y vuelta
    pg.evaluate("cur=null; startWizard(null,true); wz.mode='varios'; wz.stops=[{name:'Praga',country:'',cc:'',admin:'',lat:null,lon:null,manual:true,nights:4},{name:'Viena',country:'',cc:'',admin:'',lat:null,lon:null,manual:true,nights:2}]; wz.start='2027-03-10'; wz.cal=null; wz.step=1; renderWizard()")
    pg.wait_for_timeout(200); C=lambda sel: pg.query_selector(sel).get_attribute('data-cd')
    assert pg.query_selector('.cal') and 'marzo' in pg.inner_text('.calh').lower() and len(pg.query_selector_all('#calDyn [data-cd]'))==31
    assert C('.cd.s')=='2027-03-10' and C('.cd.e')=='2027-03-16' and len(pg.query_selector_all('.cd.in'))==5 and C('.cd.chg')=='2027-03-14'
    assert 'salida' in pg.inner_text('.calhint') and 'cambio de ciudad' in pg.inner_text('.callg') and pg.query_selector('#start')
    pg.click('[data-cd="2027-03-12"]'); pg.wait_for_timeout(120)
    assert pg.evaluate('wz.start')=='2027-03-12' and 'vuelta' in pg.inner_text('.calhint') and C('.cd.e')=='2027-03-18', 'la salida mueve la vuelta'
    assert pg.evaluate("document.activeElement.dataset.cd")=='2027-03-12', 'el foco queda en el día'
    pg.click('[data-cd="2027-03-24"]'); pg.wait_for_timeout(120)
    assert pg.evaluate('wz.stops.map(x=>x.nights)')==[8,4] and pg.evaluate('wz.cal.phase')=='dep' and pg.input_value('#start')=='2027-03-12', pg.evaluate('wz.stops.map(x=>x.nights)')
    assert '12' in pg.inner_text('.calsum') and '24' in pg.inner_text('.calsum') and len(pg.query_selector_all('.cd.in'))==11
    pg.click('[data-cd="2027-03-05"]'); pg.click('[data-cd="2027-03-03"]'); pg.wait_for_timeout(100)
    assert pg.evaluate('wz.start')=='2027-03-03' and pg.evaluate('wz.cal.phase')=='ret', 'un día anterior pasa a ser la salida'
    pg.click('[data-cd="2027-03-04"]'); pg.wait_for_timeout(100)
    assert sum(pg.evaluate('wz.stops.map(x=>x.nights)'))==2 and pg.query_selector('.calwarn'), 'mínimo una noche por destino'
    pg.click('[data-cm="1"]'); pg.wait_for_timeout(100); assert 'abril' in pg.inner_text('.calh').lower() and len(pg.query_selector_all('#calDyn [data-cd]'))==30
    pg.click('[data-cm="-1"]'); pg.wait_for_timeout(100)
    pg.focus('[data-cd="2027-03-10"]'); pg.keyboard.press('ArrowRight'); assert pg.evaluate("document.activeElement.dataset.cd")=='2027-03-11'
    pg.keyboard.press('ArrowDown'); assert pg.evaluate("document.activeElement.dataset.cd")=='2027-03-18'
    pg.focus('[data-cd="2027-03-29"]'); pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(100)
    assert pg.evaluate("document.activeElement.dataset.cd")=='2027-04-05' and 'abril' in pg.inner_text('.calh').lower(), 'las flechas pasan de mes'
    pg.evaluate("wz.cal.ym=D.today().slice(0,7); calRender()"); pg.wait_for_timeout(100)
    assert pg.query_selector('[data-cm="-1"]').is_disabled(), 'no se va a meses pasados'
    if pg.evaluate("D.today().slice(8)")!='01': assert pg.query_selector(f'[data-cd="{pg.evaluate("D.add(D.today(),-1)")}"]').is_disabled(), 'días pasados deshabilitados'
    pg.fill('#start','2027-05-02'); pg.dispatch_event('#start','change'); pg.wait_for_timeout(150)
    assert pg.evaluate('wz.cal.ym')=='2027-05' and C('.cd.s')=='2027-05-02' and pg.evaluate('wz.cal.phase')=='ret', 'escribir la fecha mueve el calendario'
    pg.evaluate("wz.cal.ym='2027-07'; calRender()"); pg.wait_for_timeout(100)
    assert not pg.query_selector('[data-cd="2027-07-01"]').is_disabled() and pg.query_selector('[data-cd="2027-07-02"]').is_disabled(), 'tope de 30 noches por destino'
    pg.evaluate("wz.cal.ym='2027-05'; calRender()"); pg.click('[data-cd="2027-05-11"]'); pg.wait_for_timeout(100)
    W=pg.evaluate('wz.stops.map(x=>x.nights)'); assert sum(W)==9 and min(W)>=1, W
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aa(pg,'calendario'); pg.screenshot(path=f'shots/{mode}_54cal.png', full_page=True)
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(250); pg.screenshot(path=f'shots/{mode}_54calDark.png'); pg.evaluate("setTheme('light')")
    pg.click('[data-fm="1"]'); pg.wait_for_timeout(150); pg.click('[data-fxm="2027-03"]'); pg.wait_for_timeout(150); pg.click('[data-fm="0"]'); pg.wait_for_timeout(150)
    assert 'marzo' in pg.inner_text('.calh').lower() and pg.evaluate('wz.cal.phase')=='dep', 'al volver de flexibles el calendario muestra la fecha nueva'
    pg.click('#wBack'); pg.wait_for_timeout(120); pg.click('#wNext'); pg.wait_for_timeout(120); assert pg.query_selector('.cal')
    st=pg.evaluate('wz.start'); n=pg.evaluate('wz.stops.map(x=>x.nights)')
    for _ in range(4): pg.click('#wNext'); pg.wait_for_timeout(150)
    pg.wait_for_selector('.thero', timeout=30000); pg.wait_for_timeout(400)
    assert pg.evaluate('cur.start')==st and pg.evaluate('cur.stops.map(x=>x.nights)')==n and pg.evaluate('!cur.flex'), 'el viaje usa las fechas del calendario'
    pg.evaluate("trips=trips.filter(x=>x.id!==cur.id); saveTrips(); cur=null; renderHome()"); pg.wait_for_timeout(200)
    # mejora 43: edad exacta de cada chico
    assert pg.evaluate("yrsOf({age:'nino',years:8})")==8 and pg.evaluate("yrsOf({age:'nino',years:1})") is None and pg.evaluate("yrsOf({age:'adulto',years:8})") is None and pg.evaluate("yrsOf({age:'nino'})") is None
    assert pg.evaluate("ageLabel({age:'nino',years:8})")=='Niño, 8 años' and pg.evaluate("ageLabel({age:'bebe',years:0})")=='Bebé, menos de 1 año' and pg.evaluate("ageLabel({age:'nino'})")=='Niño (3–12)'
    assert pg.evaluate("youngestKid({travelers:[{age:'adulto'},{age:'nino',years:9},{age:'nino',years:4}]})")==4 and pg.evaluate("youngestKid({travelers:[{age:'nino'}]})") is None and pg.evaluate("youngestKid({travelers:[{age:'bebe'}]})")==1
    assert pg.evaluate("kidAges({travelers:[{age:'adulto'},{age:'nino',years:9},{age:'bebe',years:1}]})")==[9,1] and pg.evaluate("kidAges({travelers:[{age:'nino',years:9},{age:'nino'}]})")==[]
    u=pg.evaluate("affUrl('booking',{q:'Praga',a:'2027-03-10',b:'2027-03-14',adults:2,kids:2,ages:[9,4]})"); assert u.endswith('&age=9&age=4') or '&age=9&age=4' in u, u
    assert '&age=' not in pg.evaluate("affUrl('booking',{q:'Praga',a:'2027-03-10',b:'2027-03-14',adults:2,kids:1,ages:[]})")
    pg.evaluate("cur=null; startWizard(null,true); wz.mode='uno'; wz.stops=[{name:'Praga',country:'Chequia',cc:'CZ',admin:'',lat:50.0875,lon:14.4214,nights:4}]; wz.start='2027-03-10'; wz.step=2; renderWizard()")
    pg.wait_for_timeout(200); assert pg.query_selector('.tyhint') and pg.query_selector('[data-ty="0"]').is_hidden(), 'adulto: sin selector de años'
    assert not pg.evaluate("document.querySelector('[data-ty=\"0\"]').closest('.trav').classList.contains('kid')")
    pg.click('[data-g=familia]'); pg.wait_for_timeout(200)
    pg.fill('[data-tn="2"]','Joaco'); assert pg.query_selector('[data-ty="2"]').is_visible() and len(pg.query_selector_all('[data-ty="2"] option'))==11
    pg.select_option('[data-ty="2"]','4'); assert pg.evaluate('wz.travelers[2].years')==4
    pg.select_option('[data-ta="2"]','bebe'); pg.wait_for_timeout(100)
    assert pg.evaluate("'years' in wz.travelers[2]")==False and len(pg.query_selector_all('[data-ty="2"] option'))==4 and pg.input_value('[data-tn="2"]')=='Joaco', 'cambiar de grupo borra la edad y conserva el nombre'
    pg.select_option('[data-ta="2"]','adulto'); pg.wait_for_timeout(80); assert pg.query_selector('[data-ty="2"]').is_hidden() and not pg.evaluate("document.querySelector('[data-ty=\"2\"]').closest('.trav').classList.contains('kid')")
    pg.select_option('[data-ta="2"]','nino'); pg.select_option('[data-ty="2"]','4'); pg.click('#addTrav'); pg.wait_for_timeout(150)
    pg.select_option('[data-ta="3"]','nino'); pg.select_option('[data-ty="3"]','10'); pg.fill('[data-tn="3"]','Sofi')
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aa(pg,'viajeros con edad'); pg.screenshot(path=f'shots/{mode}_55edad.png', full_page=True)
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(350); pg.screenshot(path=f'shots/{mode}_55edadDark.png'); pg.evaluate("setTheme('light')")
    for _ in range(3): pg.click('#wNext'); pg.wait_for_timeout(150)
    pg.wait_for_selector('.thero', timeout=30000); pg.wait_for_timeout(500)
    T=pg.evaluate('cur.travelers'); assert T[2]=={'name':'Joaco','age':'nino','years':4} and T[3]=={'name':'Sofi','age':'nino','years':10} and 'years' not in T[0], T
    assert pg.evaluate("JSON.parse(localStorage.getItem('tw.trips')).find(x=>x.id===cur.id).travelers[3].years")==10
    PK=pg.evaluate("Object.fromEntries(Object.entries(cur.packing).map(([k,v])=>[k,v.map(x=>x.item)]))")
    assert 'Cochecito paraguas liviano' in PK['Joaco'] and 'Peluche o juguete de apego' in PK['Joaco'] and any('Pulsera' in x for x in PK['Joaco']), PK['Joaco']
    assert 'Mochila chica propia' in PK['Sofi'] and 'Cochecito paraguas liviano' not in PK['Sofi'] and any('tablet' in x for x in PK['Sofi']), PK['Sofi']
    sc=pg.evaluate("(()=>{ const it={cats:['ninos'],len:20000}, a=scoreItem(it,{...cur,interests:[]},cur.stops[0]), b=scoreItem(it,{...cur,interests:[],travelers:[{age:'adulto'},{age:'nino',years:11}]},cur.stops[0]); return [a,b]; })()")
    assert sc[0]>sc[1], sc
    pg.click('.tab[data-t=valijas]'); pg.wait_for_timeout(500)
    assert '4 años' in pg.inner_text('#tabBody') and '10 años' in pg.inner_text('#tabBody'); pg.screenshot(path=f'shots/{mode}_55edadValija.png')
    pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(500)
    hb=pg.get_attribute('a[data-aff=booking]','href'); assert '&age=4&age=10' in hb or 'age=4&age=10' in hb, hb
    # Editar: cambiar la edad rearma el itinerario y la valija; un viaje viejo sin edades sigue igual
    pg.click('#editTrip'); pg.wait_for_timeout(300); assert pg.query_selector('[data-ety="3"]').is_visible() and pg.input_value('[data-ety="3"]')=='10' and pg.query_selector('[data-ety="0"]').is_hidden()
    pg.select_option('[data-ety="2"]','8'); pg.click('#e_save'); pg.wait_for_timeout(700)
    assert pg.evaluate('cur.travelers[2].years')==8 and 'Cochecito paraguas liviano' not in pg.evaluate("cur.packing['Joaco'].map(x=>x.item)")
    pg.click('#editTrip'); pg.wait_for_timeout(300); pg.select_option('[data-ety="2"]',''); pg.click('#e_save'); pg.wait_for_timeout(500); assert pg.evaluate("'years' in cur.travelers[2]")==False
    C2=pg.evaluate("shClean({...cur, travelers:[{name:'A',age:'nino',years:7},{name:'B',age:'nino',years:40},{name:'C',age:'adulto',years:5}]},{names:true}).travelers")
    assert C2[0].get('years')==7 and 'years' not in C2[1] and 'years' not in C2[2], C2
    pg.click('.tab[data-t=plan]'); pg.wait_for_timeout(300)
    pg.evaluate("trips=trips.filter(x=>x.id!==cur.id); saveTrips(); cur=null; renderHome()"); pg.wait_for_timeout(200)
    # mejora 44: necesidades especiales
    assert pg.evaluate("needsOf({needs:['celiaco','x','celiaco',3,'volar']})")==['celiaco','volar'] and pg.evaluate("needsOf({})")==[] and pg.evaluate("needsOf(null)")==[]
    assert pg.evaluate("legMode(1200,true)[0]")=='🚆' and pg.evaluate("legMode(1200,false)[0]")=='✈️' and pg.evaluate("legMode(300,true)[0]")=='🚆' and 'escalas' in pg.evaluate("legMode(3000,true)[1]")
    sc=pg.evaluate("""(()=>{ const T={interests:['aventura'],travelers:[{age:'adulto'}]}, it={cats:['aventura'],len:20000}, mu={cats:['cultura'],len:20000}, pk={cats:['naturaleza'],len:20000};
       return [scoreItem(it,T,{}), scoreItem(it,{...T,needs:['movilidad']},{}), scoreItem(mu,T,{}), scoreItem(mu,{...T,needs:['mascota']},{}), scoreItem(pk,T,{}), scoreItem(pk,{...T,needs:['mascota']},{}), scoreItem(it,{...T,needs:['cochecito']},{})]; })()""")
    assert sc[1]<sc[0]-3 and sc[3]<sc[2] and sc[5]>sc[4] and sc[1]<sc[6]<sc[0], sc
    pg.evaluate("cur=null; startWizard(null,true); wz.mode='varios'; wz.origin={name:'Buenos Aires',cc:'AR',lat:-34.6,lon:-58.4}; wz.originText='Buenos Aires'; wz.stops=[{name:'Roma',country:'Italia',cc:'IT',admin:'',lat:41.9,lon:12.5,nights:3},{name:'París',country:'Francia',cc:'FR',admin:'',lat:48.85,lon:2.35,nights:3}]; wz.start='2027-05-10'; wz.step=2; renderWizard()")
    pg.wait_for_timeout(200); assert len(pg.query_selector_all('[data-nd]'))==6 and not pg.query_selector('[data-nd].on')
    for k in ['movilidad','mascota','celiaco','volar','vegetariano','vegetariano']: pg.click(f'[data-nd={k}]')
    assert sorted(pg.evaluate('wz.needs'))==['celiaco','mascota','movilidad','volar'] and pg.get_attribute('[data-nd=celiaco]','aria-pressed')=='true' and pg.get_attribute('[data-nd=vegetariano]','aria-pressed')=='false'
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aa(pg,'necesidades'); pg.screenshot(path=f'shots/{mode}_56necesidades.png', full_page=True)
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(350); pg.screenshot(path=f'shots/{mode}_56necesidadesDark.png', full_page=True); pg.evaluate("setTheme('light')")
    for _ in range(3): pg.click('#wNext'); pg.wait_for_timeout(150)
    pg.wait_for_selector('.thero', timeout=30000); pg.wait_for_timeout(600)
    assert sorted(pg.evaluate('cur.needs'))==['celiaco','mascota','movilidad','volar'] and sorted(pg.evaluate("JSON.parse(localStorage.getItem('tw.trips')).find(x=>x.id===cur.id).needs"))==['celiaco','mascota','movilidad','volar']
    G=pg.evaluate("cur.packing['Para todo el grupo'].map(x=>x.item)")
    assert 'Carnet de vacunas de la mascota' in G and any('sin TACC' in x for x in G) and any('Auriculares' in x for x in G) and any('Certificado de discapacidad' in x for x in G) and any('Soy celíaco' in x for x in G) and not any('vegetarianos' in x for x in G), G
    assert pg.evaluate("Math.max(...cur.days.filter(d=>d.kind==='normal').map(d=>d.items.length))")<=pg.evaluate("PACE[cur.pace].n-1"), 'movilidad: un día más tranquilo'
    assert pg.query_selector('.ndcard'); txt=pg.inner_text('#tabBody')
    assert 'Para tener en cuenta' in txt and 'Wheelmap' in txt and 'SENASA' in txt and 'Find Me Gluten Free' in txt and 'HappyCow' not in txt and 'sin volar' in txt and 'Por tierra' in txt, 'tarjeta, traslado y recorrido'
    assert pg.evaluate("[...document.querySelectorAll('.ndcard a')].every(a=>a.target==='_blank'&&a.rel.includes('noopener')&&a.href.startsWith('https://'))")
    html=pg.inner_html('#tabBody'); assert 'senza glutine' in html and 'sans gluten' in html and 'data-say="it:dcel"' in html and 'niente carne' not in html, 'frases para pedir la comida'
    pg.evaluate("document.querySelectorAll('details.lng').forEach(d=>d.open=true)"); pg.evaluate("sayPhrase('it:dcel'); sayPhrase('xx:dcel'); sayPhrase('it:dzzz')")
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aa(pg,'tarjeta necesidades'); pg.screenshot(path=f'shots/{mode}_56plan.png', full_page=True)
    assert pg.evaluate("'needs' in shClean({...cur},{names:true})")==False and 'celiaco' not in pg.evaluate("JSON.stringify(tripSeg(cur))"), 'privado: ni en el enlace ni en avisos'
    pg.click('#editTrip'); pg.wait_for_timeout(300); assert len(pg.query_selector_all('[data-end]'))==6 and pg.get_attribute('[data-end=celiaco]','aria-pressed')=='true'
    pg.click('[data-end=volar]'); pg.click('[data-end=vegetariano]'); pg.click('#e_save'); pg.wait_for_timeout(700)
    assert sorted(pg.evaluate('cur.needs'))==['celiaco','mascota','movilidad','vegetariano']
    G=pg.evaluate("cur.packing['Para todo el grupo'].map(x=>x.item)"); assert any('vegetarianos' in x for x in G) and not any('Auriculares' in x for x in G), G
    html=pg.inner_html('#tabBody'); assert 'niente carne' in html and 'HappyCow' in html and 'sin volar' not in html
    pg.click('#editTrip'); pg.wait_for_timeout(300)
    for k in ['celiaco','mascota','movilidad','vegetariano']: pg.click(f'[data-end={k}]')
    pg.click('#e_save'); pg.wait_for_timeout(600)
    assert pg.evaluate("'needs' in cur")==False and not pg.query_selector('.ndcard') and 'Carnet de vacunas de la mascota' not in pg.evaluate("cur.packing['Para todo el grupo'].map(x=>x.item)")
    pg.evaluate("trips=trips.filter(x=>x.id!==cur.id); saveTrips(); cur=null; renderHome()"); pg.wait_for_timeout(200)
    # mejora 45: alojamiento preferido y zona
    assert pg.evaluate("stayOf({stay:{type:'camping',zone:'x'}})")=={'type':'camping','zone':''} and pg.evaluate("stayOf({})")=={'type':'','zone':''} and pg.evaluate("stayOf(null)")=={'type':'','zone':''} and pg.evaluate("stayKeep({type:'',zone:''})") is None and pg.evaluate("stayKeep({type:'hotel',zone:'centro'})")=={'type':'hotel','zone':'centro'}
    assert 'centro de Roma' in pg.evaluate("stayQuery({type:'hotel',zone:'centro'},'Roma')") and 'campings' in pg.evaluate("stayQuery({type:'camping',zone:''},'Bariloche')")
    pg.evaluate("cur=null; startWizard(null,true); wz.mode='uno'; wz.stops=[{name:'Bariloche',country:'Argentina',cc:'AR',admin:'Río Negro',lat:-41.13,lon:-71.3,nights:4}]; wz.start='2027-02-10'; wz.step=4; renderWizard()")
    pg.wait_for_timeout(200); assert len(pg.query_selector_all('[data-wst]'))==5 and len(pg.query_selector_all('[data-wsz]'))==2 and not pg.query_selector('.stays .on')
    pg.click('[data-wst=hotel]'); pg.click('[data-wst=camping]'); pg.click('[data-wsz=tranquila]'); pg.click('[data-wsz=centro]'); pg.click('[data-wsz=centro]')
    assert pg.evaluate('wz.stay')=={'type':'camping','zone':''} and pg.get_attribute('[data-wst=camping]','aria-checked')=='true' and pg.get_attribute('[data-wst=hotel]','aria-checked')=='false'
    pg.click('[data-wsz=tranquila]'); assert pg.evaluate('wz.stay.zone')=='tranquila'
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aa(pg,'alojamiento'); pg.screenshot(path=f'shots/{mode}_57alojamiento.png', full_page=True)
    pg.click('#wNext'); pg.wait_for_selector('.thero', timeout=30000); pg.wait_for_timeout(600)
    assert pg.evaluate('cur.stay')=={'type':'camping','zone':'tranquila'} and pg.evaluate("JSON.parse(localStorage.getItem('tw.trips')).find(x=>x.id===cur.id).stay")=={'type':'camping','zone':'tranquila'}
    G=pg.evaluate("cur.packing['Para todo el grupo'].map(x=>x.item)"); assert any('Linterna frontal' in x for x in G) and any('Bolsa de dormir' in x for x in G) and not any('Candado' in x for x in G), G
    pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(300); assert pg.query_selector('.staycard'); txt=pg.inner_text('#tabBody')
    assert 'Dónde preferís dormir' in txt and 'alquilan carpa' in txt and 'cuadras de la zona de bares' in txt and 'Camping o cabaña en el mapa' in txt
    assert 'campings' in pg.get_attribute('a.stmap','href') and pg.get_attribute('a.stmap','target')=='_blank'
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aa(pg,'reservas alojamiento'); pg.screenshot(path=f'shots/{mode}_57reservas.png', full_page=True)
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(350); pg.screenshot(path=f'shots/{mode}_57reservasDark.png', full_page=True); pg.evaluate("setTheme('light')")
    assert pg.evaluate("shClean({...cur},{names:true}).stay")=={'type':'camping','zone':'tranquila'}
    # cambiar desde la tarjeta: depto -> Airbnb primero
    pg.click('#stEdit'); pg.wait_for_timeout(200); pg.click('[data-mst=depto]'); pg.click('[data-msz=tranquila]'); pg.click('#msSave'); pg.wait_for_timeout(400)
    assert pg.evaluate('cur.stay')=={'type':'depto'}; G=pg.evaluate("cur.packing['Para todo el grupo'].map(x=>x.item)"); assert not any('Linterna frontal' in x for x in G), G
    assert pg.evaluate("(()=>{ const c=[...document.querySelectorAll('#tabBody .links')][0]; const hs=[...c.querySelectorAll('a')].map(a=>a.href); return hs.findIndex(h=>h.includes('airbnb')) < hs.findIndex(h=>h.includes('booking')); })()"), 'depto: Airbnb primero'
    # editar: all inclusive -> días más livianos; sacar todo
    n0=pg.evaluate("Math.max(...cur.days.filter(d=>d.kind==='normal').map(d=>d.items.length))")
    pg.click('#editTrip'); pg.wait_for_timeout(300); assert pg.get_attribute('[data-est=depto]','aria-checked')=='true'
    pg.click('[data-est=allinc]'); pg.click('#e_save'); pg.wait_for_timeout(700)
    assert pg.evaluate('cur.stay')=={'type':'allinc'} and pg.evaluate("Math.max(...cur.days.filter(d=>d.kind==='normal').map(d=>d.items.length))")<=pg.evaluate("Math.max(2,PACE[cur.pace].n-1)")
    pg.click('#editTrip'); pg.wait_for_timeout(300); pg.click('[data-est=allinc]'); pg.click('#e_save'); pg.wait_for_timeout(600)
    assert pg.evaluate("'stay' in cur")==False; pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(300); assert not pg.query_selector('.staycard') and pg.query_selector('.stadd')
    pg.evaluate("trips=trips.filter(x=>x.id!==cur.id); saveTrips(); cur=null; renderHome()"); pg.wait_for_timeout(200)
    # mejora 46: medio de transporte preferido entre ciudades
    assert pg.evaluate("moveOf({move:'tren'})")=='tren' and pg.evaluate("moveOf({move:'cohete'})")=='' and pg.evaluate("moveOf(null)")=='' and pg.evaluate("moveOf({move:3})")==''
    assert 'salí temprano' in pg.evaluate("legMode(500,false,'auto')[1]") and pg.evaluate("legMode(1500,false,'micro')[0]")=='✈️' and pg.evaluate("legMode(1500,true,'micro')[0]")=='🚌'
    assert 'no conviene' in pg.evaluate("legMode(200,false,'avion')[1]") and pg.evaluate("legMode(900,true,'avion')")==pg.evaluate("legMode(900,true)") and pg.evaluate("legMode(20,false,'auto')[0]")=='🚶' and pg.evaluate("legMode(900,false,'')")==pg.evaluate("legMode(900,false)")
    assert 'etapas' in pg.evaluate("legMode(1100,false,'alquiler')[1]")
    pg.evaluate("cur=null; startWizard(null,true); wz.mode='varios'; wz.stops=[{name:'Lisboa',country:'Portugal',cc:'PT',admin:'',lat:38.72,lon:-9.14,nights:2},{name:'Madrid',country:'España',cc:'ES',admin:'',lat:40.42,lon:-3.70,nights:2},{name:'Barcelona',country:'España',cc:'ES',admin:'',lat:41.39,lon:2.17,nights:2}]; wz.start='2027-04-10'; wz.step=0; renderWizard()")
    pg.wait_for_timeout(250); assert len(pg.query_selector_all('[data-wmv]'))==5 and not pg.query_selector('.moves .on')
    pg.click('[data-wmv=tren]'); assert pg.evaluate('wz.move')=='tren' and pg.get_attribute('[data-wmv=tren]','aria-checked')=='true' and 'Tren' in pg.inner_text('#wzLegs')
    pg.click('[data-wmv=alquiler]'); assert pg.get_attribute('[data-wmv=tren]','aria-checked')=='false' and 'Auto alquilado' in pg.inner_text('#wzLegs')
    pg.click('[data-wmv=alquiler]'); assert pg.evaluate('wz.move')=='' and 'Auto alquilado' not in pg.inner_text('#wzLegs')
    pg.click('[data-wmv=alquiler]')
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aa(pg,'transporte'); pg.screenshot(path=f'shots/{mode}_58transporte.png', full_page=True)
    pg.evaluate("wz.step=4; renderWizard()"); pg.wait_for_timeout(150); pg.click('#wNext'); pg.wait_for_selector('.thero', timeout=30000); pg.wait_for_timeout(600)
    assert pg.evaluate('cur.move')=='alquiler' and pg.evaluate("JSON.parse(localStorage.getItem('tw.trips')).find(x=>x.id===cur.id).move")=='alquiler'
    G=pg.evaluate("cur.packing['Para todo el grupo'].map(x=>x.item)"); assert any('Licencia de conducir' in x for x in G) and any('Tarjeta de crédito a nombre' in x for x in G) and not any('Almohadita' in x for x in G), G
    txt=pg.inner_text('#tabBody'); assert 'Con tu preferencia: auto alquilado' in txt, 'texto del día de traslado'
    hs=pg.evaluate("[...document.querySelectorAll('#days .travel a')].map(a=>a.href)"); assert any('google.com/maps/dir/' in h and 'travelmode=driving' in h for h in hs) and any('rome2rio' in h for h in hs), hs
    assert pg.evaluate('document.documentElement.scrollWidth')==390; pg.screenshot(path=f'shots/{mode}_58plan.png', full_page=True)
    pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(300); assert pg.query_selector('.mvcard'); txt=pg.inner_text('#tabBody')
    assert 'Cómo te movés' in txt and 'franquicia' in txt and 'Ruta en auto' in txt
    assert pg.evaluate("(()=>{ const c=[...document.querySelectorAll('#tabBody .card')].find(x=>x.innerText.includes('Traslados')); const a=c.querySelector('.links a'); return a.classList.contains('mvroute') && a.target==='_blank' && a.rel.includes('noopener'); })()"), 'auto: ruta primero'
    assert pg.evaluate("!!document.querySelector('#bkMore') && document.querySelector('#bkMore').innerHTML.includes('rentalcars')"), 'alquiler: rentalcars a mano'
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aa(pg,'reservas transporte'); pg.screenshot(path=f'shots/{mode}_58reservas.png', full_page=True)
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(350); pg.screenshot(path=f'shots/{mode}_58reservasDark.png', full_page=True); pg.evaluate("setTheme('light')")
    assert pg.evaluate("shClean({...cur},{names:true}).move")=='alquiler' and pg.evaluate("'move' in shClean({...cur,move:'x'},{names:true})")==False
    pg.click('#mvEdit'); pg.wait_for_timeout(200); assert pg.get_attribute('[data-mmv=alquiler]','aria-checked')=='true'
    pg.click('[data-mmv=micro]'); pg.click('#mvSave'); pg.wait_for_timeout(400)
    assert pg.evaluate('cur.move')=='micro'; G=pg.evaluate("cur.packing['Para todo el grupo'].map(x=>x.item)"); assert any('Almohadita' in x for x in G) and not any('Licencia de conducir' in x for x in G), G
    assert not pg.query_selector('.mvroute') and 'semicama' in pg.inner_text('#tabBody')
    pg.click('#editTrip'); pg.wait_for_timeout(300); assert pg.get_attribute('[data-emv=micro]','aria-checked')=='true' and len(pg.query_selector_all('[data-emv]'))==5
    pg.click('[data-emv=micro]'); pg.click('#e_save'); pg.wait_for_timeout(600)
    assert pg.evaluate("'move' in cur")==False and not any('Almohadita' in x for x in pg.evaluate("cur.packing['Para todo el grupo'].map(x=>x.item)"))
    pg.click('.tab[data-t=reservas]'); pg.wait_for_timeout(300); assert not pg.query_selector('.mvcard') and pg.query_selector('.mvadd')
    pg.evaluate("trips=trips.filter(x=>x.id!==cur.id); saveTrips(); cur=null; renderHome()"); pg.wait_for_timeout(200)
    # mejora 47: peso de cada interés (un poco / normal / mucho)
    assert pg.evaluate("JSON.stringify(iwOf({interests:['cultura','gastronomia','nocturna'],iw:{cultura:3,gastronomia:1,nocturna:2,playa:3,x:3}}))")=='{"cultura":3,"gastronomia":1}'
    assert pg.evaluate("iwKeep({interests:['cultura'],iw:[3]})") is None and pg.evaluate("iwKeep(null)") is None and pg.evaluate("iwGet({interests:['cultura'],iw:{cultura:'3'}},'cultura')")==3 and pg.evaluate("iwGet({interests:['cultura']},'cultura')")==2
    assert pg.evaluate("(()=>{const it={cats:['gastronomia'],len:20000}; const t={interests:['gastronomia','cultura'],travelers:[{age:'adulto'}]}; const a=scoreItem(it,t), m=scoreItem(it,{...t,iw:{gastronomia:3}}), p=scoreItem(it,{...t,iw:{gastronomia:1}}), o=scoreItem({cats:['shopping'],len:20000},t); return m>a && a>p && p>o; })()")
    CNT="""((iw)=>{ const mk=(id,c,i)=>({id,title:id,desc:'',cats:[c],cost:0,slot:'',lat:50+i*.001,lon:14,len:30000-i*100});
      const pool=[]; for(let i=0;i<14;i++){ pool.push(mk('g'+i,'gastronomia',i)); pool.push(mk('c'+i,'cultura',i)); pool.push(mk('h'+i,'historia',i)); }
      const t={id:'x',start:'2027-03-01',stops:[{name:'Praga',nights:6,lat:50,lon:14}],travelers:[{name:'A',age:'adulto'}],interests:['gastronomia','cultura'],pace:'intenso',budget:{level:'lujo'},pool:{0:pool},iw};
      const d=schedule(t), ids=d.flatMap(x=>x.items.map(i=>i.ref)), by=id=>pool.find(p=>p.id===id)||(t.pool[0].find(p=>p.id===id));
      const n=c=>ids.filter(id=>{const p=by(id);return p&&p.cats.includes(c)}).length; return [n('gastronomia'),n('cultura')]; })"""
    base=pg.evaluate(CNT+"(null)"); gm=pg.evaluate(CNT+"({gastronomia:3,cultura:1})"); cm=pg.evaluate(CNT+"({gastronomia:1,cultura:3})")
    print('pesos', base, gm, cm); assert gm[0]>gm[1] and cm[1]>cm[0] and gm[0]>base[0] and cm[1]>base[1] and gm[1]>0 and cm[0]>0, (base,gm,cm)
    pg.evaluate("cur=null; startWizard(null,true); wz.mode='uno'; wz.stops=[{name:'Praga',country:'Chequia',cc:'CZ',admin:'',lat:50.0875,lon:14.4214,nights:3}]; wz.start='2027-03-10'; wz.interests=[]; wz.step=3; renderWizard()")
    pg.wait_for_timeout(200); assert not pg.query_selector('[data-wiw]') and 'Cuando elijas intereses' in pg.inner_text('#wzIw')
    pg.click('[data-i=gastronomia]'); pg.click('[data-i=cultura]'); pg.click('[data-i=nocturna]'); assert len(pg.query_selector_all('[data-wiw]'))==3
    pg.fill('[data-wiw=gastronomia]','3'); pg.fill('[data-wiw=nocturna]','1')
    assert pg.evaluate("JSON.stringify(wz.iw)")=='{"gastronomia":3,"nocturna":1}' and pg.get_attribute('[data-wiw=gastronomia]','aria-valuetext')=='Mucho' and pg.inner_text('#wzIw .iw:first-child output')=='Mucho'
    pg.click('[data-i=nocturna]'); assert len(pg.query_selector_all('[data-wiw]'))==2
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aa(pg,'pesos'); pg.screenshot(path=f'shots/{mode}_59pesos.png', full_page=True)
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(350); pg.screenshot(path=f'shots/{mode}_59pesosDark.png', full_page=True); pg.evaluate("setTheme('light')")
    pg.evaluate("wz.step=4; renderWizard()"); pg.wait_for_timeout(150); pg.click('#wNext'); pg.wait_for_selector('.thero', timeout=30000); pg.wait_for_timeout(600)
    assert pg.evaluate("JSON.stringify(cur.iw)")=='{"gastronomia":3}' and pg.evaluate("JSON.parse(localStorage.getItem('tw.trips')).find(x=>x.id===cur.id).iw.gastronomia")==3
    assert pg.evaluate("shClean({...cur},{names:true}).iw.gastronomia")==3 and pg.evaluate("'iw' in shClean({...cur,iw:{x:3}},{names:true})")==False
    pg.click('#editTrip'); pg.wait_for_timeout(300); assert pg.input_value('[data-eiw=gastronomia]')=='3' and pg.input_value('[data-eiw=cultura]')=='2'
    pg.click('[data-ei=aventura]'); assert pg.query_selector('[data-eiw=aventura]')
    assert pg.evaluate('document.documentElement.scrollWidth')==390; pg.screenshot(path=f'shots/{mode}_59editar.png', full_page=True)
    pg.fill('[data-eiw=gastronomia]','2'); pg.fill('[data-eiw=aventura]','1'); pg.click('#e_save'); pg.wait_for_timeout(800)
    assert pg.evaluate("JSON.stringify(cur.iw)")=='{"aventura":1}', pg.evaluate("JSON.stringify(cur.iw)")
    pg.click('#editTrip'); pg.wait_for_timeout(300); pg.fill('[data-eiw=aventura]','2'); pg.click('#e_save'); pg.wait_for_timeout(800); assert pg.evaluate("'iw' in cur")==False
    pg.evaluate("trips=trips.filter(x=>x.id!==cur.id); saveTrips(); cur=null; renderHome()"); pg.wait_for_timeout(200)
    # mejora 48: «Sorprendeme» (destinos según fecha, duración, presupuesto, intereses y distancia)
    assert pg.evaluate("spMonths([12,1,2,3])")=='dic a mar' and pg.evaluate("spMonths([1,2,3,7,8,12])")=='jul a ago y dic a mar' and pg.evaluate("spMonths([1,2,3,4,5,6,7,8,9,10,11,12])")=='todo el año' and pg.evaluate("spMonths([5])")=='may'
    assert pg.evaluate("SURP.every(d=>d.stops.every(x=>SP_LL[x[0]]))")
    assert pg.evaluate("SURP.every(d=>d.id&&d.cc&&SP_CONT[d.cc]&&d.stops.length&&d.ints.every(k=>CAT[k])&&d.cost>=1&&d.cost<=4&&d.good.length&&!d.good.some(m=>d.bad.includes(m)))")
    near=pg.evaluate("spRank({month:'2027-07',nights:7,level:'moderado',ints:['naturaleza'],iw:{},scope:'near',cc:'AR',kids:false}).map(x=>x.d.id)")
    assert near and all(pg.evaluate(f"SURP.find(d=>d.id==='{i}').cc")=='AR' for i in near) and near.index('calafate')>near.index('norte'), near
    far=pg.evaluate("spRank({month:'',nights:14,level:'confort',ints:['cultura'],iw:{},scope:'far',cc:'AR',kids:false}).map(x=>SP_CONT[x.d.cc])"); assert far and 'sa' not in far
    r=pg.evaluate("spRank({month:'2027-02',nights:2,level:'mochilero',ints:['playa'],iw:{},scope:'any',cc:'AR',kids:false})")
    print('sorprendeme', [x['d']['id'] for x in r[:3]]); assert r[0]['d']['cc'] in ('AR','UY','BR') and 'japon' not in [x['d']['id'] for x in r[:5]]
    assert any('Rinde más' in w for x in r if x['d']['id']=='japon' for w in x['warn'])
    pg.evaluate("cur=null; renderHome()"); pg.wait_for_timeout(300); assert pg.query_selector('#ideaSurp')
    pg.click('#ideaSurp'); pg.wait_for_timeout(400); assert pg.evaluate("WSTEPS[wz.step]")=='destino' and pg.query_selector('.spsheet') and len(pg.query_selector_all('.spr'))==3
    m=pg.evaluate("document.querySelectorAll('[data-spm]')[5].dataset.spm"); pg.click(f'[data-spm="{m}"]'); pg.click('[data-spl=finde]'); pg.click('[data-spb=mochilero]'); pg.click('[data-spi=naturaleza]')
    assert pg.evaluate("wz.sp.month")==m and pg.evaluate("wz.sp.ints.join()")=='naturaleza' and pg.get_attribute('[data-spl=finde]','aria-pressed')=='true' and pg.evaluate("document.activeElement.dataset.spi")=='naturaleza'
    assert pg.evaluate('document.documentElement.scrollWidth')==390; aaSheet(pg,'sorprendeme'); pg.screenshot(path=f'shots/{mode}_60sorprendeme.png', full_page=True)
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(350); pg.screenshot(path=f'shots/{mode}_60sorprendemeDark.png', full_page=True); pg.evaluate("setTheme('light')")
    pg.click('[data-sps=far]'); assert pg.query_selector('.spr') and 'Sin ideas' in pg.inner_text('#spRes') or len(pg.query_selector_all('.spr'))>0
    pg.click('[data-sps=any]'); first=pg.get_attribute('.spr [data-spgo]','data-spgo')
    if pg.query_selector('#spMore'): pg.click('#spMore'); assert pg.get_attribute('.spr [data-spgo]','data-spgo')!=first and '2/' in pg.inner_text('#spMore')
    pg.click('[data-spl=sem]'); go=pg.get_attribute('.spr [data-spgo]','data-spgo'); pg.click(f'[data-spgo="{go}"]'); pg.wait_for_timeout(500)
    assert not pg.query_selector('.modal') and pg.evaluate("wz.stops.reduce((a,x)=>a+x.nights,0)")==7 and pg.evaluate("wz.flex.on&&wz.flex.month")==m and pg.evaluate("wz.start.slice(0,7)")==m
    assert pg.evaluate("wz.mode")==('varios' if pg.evaluate(f"SURP.find(d=>d.id==='{go}').stops.length")>1 else 'uno') and pg.evaluate("wz.interests.join()")=='naturaleza' and pg.evaluate("wz.budget.level")=='mochilero'
    assert pg.query_selector('#wzSurp') and pg.query_selector('#stops .stop'); pg.screenshot(path=f'shots/{mode}_60cargado.png', full_page=True)
    pg.click('#wzSurp'); pg.wait_for_timeout(300); assert pg.evaluate("wz.sp.month")==m and pg.get_attribute('[data-spl=sem]','aria-pressed')=='true'; pg.click('.modal [data-close]')
    pg.evaluate("wz.step=1; renderWizard()"); pg.wait_for_timeout(200); assert pg.query_selector('#fxDyn') and pg.evaluate('wz.stops.every(x=>x.lat!=null)')
    pg.evaluate("wz.step=4; renderWizard()"); pg.wait_for_timeout(150); pg.click('#wNext'); pg.wait_for_selector('.thero', timeout=30000); pg.wait_for_timeout(600)
    assert pg.evaluate("'sp' in cur")==False and pg.evaluate("cur.stops.reduce((a,x)=>a+x.nights,0)")==7 and pg.evaluate("cur.start.slice(0,7)")==m
    pg.evaluate("trips=trips.filter(x=>x.id!==cur.id); saveTrips(); cur=null; startWizard(null,true)"); pg.wait_for_timeout(200)
    assert pg.query_selector('#wzSurp') and not pg.query_selector('#orig'); pg.click('#wzSurp'); pg.wait_for_timeout(300); pg.click('[data-sps=near]')
    assert 'tomo la Argentina' in pg.inner_text('.spsheet'); pg.click('.modal [data-close]'); pg.evaluate("wz=null; renderHome()"); pg.wait_for_timeout(200)
    # mejora 49: orden de ciudades arrastrable (dedo/mouse/teclado/tocar + flechas) y orden sugerido por distancia
    ST4="[{name:'Roma',country:'Italia',cc:'IT',admin:'Lacio',lat:41.9,lon:12.5,nights:3},{name:'Praga',country:'Chequia',cc:'CZ',admin:'',lat:50.0875,lon:14.4214,nights:4},{name:'Florencia',country:'Italia',cc:'IT',admin:'Toscana',lat:43.77,lon:11.25,nights:2},{name:'Viena',country:'Austria',cc:'AT',admin:'',lat:48.2085,lon:16.3721,nights:1}]"
    assert pg.evaluate(f"routeSug({ST4}.slice(0,2),null)") is None and pg.evaluate(f"routeSug([{{...{ST4}[0]}},{{name:'X',lat:null,lon:null}},{ST4}[2]],null)") is None
    r=pg.evaluate(f"routeSug({ST4},null)"); assert r['save']>300 and abs(r['cur']-r['best']-r['save'])<0.01 and [x['name'] for x in r['order']] in (['Roma','Florencia','Viena','Praga'],['Praga','Viena','Florencia','Roma']), r
    assert pg.evaluate(f"routeSug({ST4}.slice(0,2),{{name:'Buenos Aires',lat:-34.61,lon:-58.38}})") is not None
    pg.evaluate(f"cur=null; startWizard(null,true); wz.mode='varios'; wz.origin={{name:'Buenos Aires',cc:'AR',lat:-34.61,lon:-58.38}}; wz.originText='Buenos Aires'; wz.stops={ST4}; wz.step=0; renderWizard()"); pg.wait_for_timeout(250)
    names=lambda: pg.evaluate("wz.stops.map(s=>s.name).join()")
    assert len(pg.query_selector_all('#stops [data-drag]'))==4 and not pg.query_selector('#stops [data-up]') and pg.query_selector('#routeSug') and 'Roma → Florencia → Viena → Praga' in pg.inner_text('#routeSug') and 'Buenos Aires' in pg.inner_text('#routeSug')
    assert 'Parada 3 de 4: Florencia' in pg.get_attribute('[data-drag="2"]','aria-label')
    pg.query_selector('#routeSug').scroll_into_view_if_needed(); assert pg.evaluate('document.documentElement.scrollWidth')==390; aa(pg,'orden'); pg.screenshot(path=f'shots/{mode}_61orden.png', full_page=True)
    pg.evaluate("setTheme('dark')"); pg.wait_for_timeout(350); pg.screenshot(path=f'shots/{mode}_61ordenDark.png', full_page=True); pg.evaluate("setTheme('light')")
    # arrastrar Florencia (3) arriba de Praga (2), sin que la página salte arriba
    pg.query_selector('#stops').scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0,120)"); y0=pg.evaluate('window.scrollY')
    h=pg.query_selector('[data-drag="2"]').bounding_box(); t=pg.query_selector('[data-drag="1"]').bounding_box()
    pg.mouse.move(h['x']+20,h['y']+17); pg.mouse.down(); pg.mouse.move(h['x']+20,h['y']+8,steps=3); pg.mouse.move(h['x']+20,t['y']+4,steps=8)
    assert pg.query_selector('#stops.drag .stop.dragging'); pg.mouse.up(); pg.wait_for_timeout(250)
    assert names()=='Roma,Florencia,Praga,Viena', names(); assert pg.evaluate("wz.mv") is None and abs(pg.evaluate('window.scrollY')-y0)<30 and pg.evaluate("document.activeElement.dataset.drag")=='1'
    assert pg.evaluate("wz.stops.map(s=>s.nights).join()")=='3,2,4,1' and not pg.query_selector('#stops.drag,.stop.dragging')
    # un toque sin mover no reordena: entra en modo mover; tocar y soltar casi sin mover tampoco
    pg.mouse.move(h['x']+20,t['y']+17); pg.mouse.down(); pg.mouse.move(h['x']+22,t['y']+19); pg.mouse.up(); pg.wait_for_timeout(150); assert names()=='Roma,Florencia,Praga,Viena' and pg.evaluate("wz.mv")==1
    # teclado
    pg.focus('[data-drag="1"]'); pg.keyboard.press('ArrowDown'); assert names()=='Roma,Praga,Florencia,Viena' and pg.evaluate("document.activeElement.dataset.drag")=='2' and 'Florencia ahora es la parada 3 de 4' in pg.inner_text('#stopLive')
    pg.keyboard.press('Home'); assert names()=='Florencia,Roma,Praga,Viena'; pg.keyboard.press('End'); assert names()=='Roma,Praga,Viena,Florencia'; pg.keyboard.press('ArrowDown'); assert names()=='Roma,Praga,Viena,Florencia'
    # tocar el número → flechas ↑ ↓ y Listo
    pg.evaluate("wz.mv=null; renderWizard()"); pg.click('[data-drag="0"]'); assert pg.evaluate("wz.mv")==0 and pg.query_selector('.stop.moving [data-mvu][disabled]') and pg.get_attribute('[data-drag="0"]','aria-pressed')=='true'
    pg.screenshot(path=f'shots/{mode}_61mover.png'); aa(pg,'mover')
    pg.click('[data-mvd]'); pg.click('[data-mvd]'); assert names()=='Praga,Viena,Roma,Florencia' and pg.evaluate("wz.mv")==2
    pg.click('[data-mvok]'); assert pg.evaluate("wz.mv") is None and pg.query_selector('[data-rm]') and pg.evaluate("document.activeElement.dataset.drag")=='2'
    # «Dejar el mío» oculta la sugerencia hasta que cambie el orden; «Usar este orden» la aplica
    pg.evaluate(f"wz.stops={ST4}; renderWizard()"); assert pg.query_selector('#routeSug'); pg.click('#rsNo'); assert not pg.query_selector('#routeSug') and 'Dejaste tu orden' in pg.inner_text('#routeOk')
    pg.focus('[data-drag="3"]'); pg.keyboard.press('ArrowUp'); assert 'Dejaste' not in pg.inner_text('#stops ~ *:not(#stopLive)') if pg.query_selector('#routeOk') else pg.query_selector('#routeSug')
    pg.evaluate(f"wz.stops={ST4}; wz.rsNo=null; wz.flex={{on:true,base:wz.stops.map(s=>s.name.length)}}; renderWizard()"); pg.click('#rsUse'); pg.wait_for_timeout(100)
    assert names()=='Roma,Florencia,Viena,Praga' and not pg.query_selector('#routeSug') and 'lo menos posible' in pg.inner_text('#routeOk')
    assert pg.evaluate("wz.flex.base.join()")=='4,9,5,5', pg.evaluate("wz.flex.base.join()")
    pg.evaluate("wz.flex={on:false}")
    # quitar una ciudad mantiene el resto; con 2 ciudades y origen sigue comparando; sin coordenadas, el botón de siempre
    pg.click('[data-rm="1"]'); assert names()=='Roma,Viena,Praga'; pg.evaluate("wz.stops.push({name:'Sin ubicar',manual:true,lat:null,lon:null,nights:2}); renderWizard()")
    assert pg.query_selector('#optRoute') and not pg.query_selector('#routeSug,#routeOk'); pg.click('[data-rm="3"]'); pg.click('[data-mode=uno]'); assert not pg.query_selector('[data-drag]') and pg.query_selector('#stops .num')
    pg.evaluate(f"wz.mode='varios'; wz.stops={ST4}; renderWizard()"); pg.evaluate("wz.step=1; renderWizard()"); pg.evaluate("wz.step=4; renderWizard()"); pg.wait_for_timeout(150); pg.click('#wNext'); pg.wait_for_selector('.thero', timeout=30000); pg.wait_for_timeout(600)
    assert pg.evaluate("cur.stops.map(s=>s.name).join()")=='Roma,Praga,Florencia,Viena' and pg.evaluate("['mv','rsNo'].some(k=>k in cur)")==False
    pg.evaluate("trips=trips.filter(x=>x.id!==cur.id); saveTrips(); cur=null; wz=null; renderHome()"); pg.wait_for_timeout(200)
    print('ERRORS',errs)
    b.close()
