import os, sqlite3
import streamlit as st
from database import DB, connect, catalog, blank, sanitize_ai, save, load, set_status, size_for, LOCATION_FIELDS
from research import research

st.set_page_config(page_title='Automotive | Prototyp 01',page_icon='🚗',layout='wide')
st.title('Automotive · Unternehmensverwaltung')
st.caption('Prototyp 01 | KI-gestützte Datenerfassung und menschliche Freigabe')
try:
    with connect() as c:
        cat=catalog(c)
        companies=[dict(r) for r in c.execute('SELECT company_id,name,review_status FROM company ORDER BY name')]
except (sqlite3.Error,OSError):
    st.error(f'Datenbank nicht lesbar: {DB}. Bitte die vollständige ZIP entpacken. Keine neue leere Datenbank anlegen.')
    st.stop()
labels={k:{r[idcol]:r['name'] for r in cat[k]} for k,idcol in [('roles','role_id'),('categories','maincategory_id'),('subcategories','subcategory_id'),('sizes','size_id')]}
statuses={'pending':'Überprüfung ausstehend','approved':'Freigegeben','rejected':'Abgelehnt','blocked':'Gesperrt'}
name_by_id={x['company_id']:x['name'] for x in companies}
counts={s:sum(x['review_status']==s for x in companies) for s in statuses}
with st.sidebar:
    st.header('Datenbestand')
    st.metric('Unternehmen',len(companies))
    st.metric('Zur Prüfung',counts['pending'])
    st.metric('Freigegeben',counts['approved'])
    st.caption('Die Datenbank ist für das öffentliche Repository vorgesehen. Keine vertraulichen Angaben speichern.')
    st.divider()
    st.header('OpenAI API')
    api_key=st.text_input('API-Schlüssel',type='password',placeholder='sk-…',help='Nur für diese Browsersitzung. Nicht in der Datenbank oder im Repository gespeichert.')
    model=st.text_input('API-Modell',value='gpt-5-mini',help='Ein verfügbares Modell wählen, das Websuche und Structured Outputs unterstützt.')
    st.caption('Alternativ OPENAI_API_KEY als lokale Umgebungsvariable setzen. API-Aufrufe sind kostenpflichtig.')
    st.caption('Schlüssel: platform.openai.com/api-keys')
    st.divider()
    st.code(str(DB),language=None)

ss=st.session_state
if 'draft' not in ss:
    ss.draft=blank();ss.version=0;ss.edit_id=None;ss.research_urls=[];ss.mode='manual'

def replace_draft(d,cid=None,urls=None,mode='manual'):
    ss.draft=d;ss.edit_id=cid;ss.version+=1;ss.research_urls=urls or [];ss.mode=mode
    st.rerun()

# All edit widgets are below these buttons. Versioned keys ensure replacement on rerun.
with st.container(border=True):
    st.subheader('1 · Unternehmen auswählen oder recherchieren')
    search_name=st.text_input('Name des zu recherchierenden Unternehmens',placeholder='z. B. DEUTZ AG',key='research_name')
    overwrite=st.checkbox('Aktuellen Entwurf durch Recherche / Demo / neuen Entwurf ersetzen',value=False,key='allow_replace')
    a,b,d=st.columns(3)
    if a.button('KI-Recherche starten',type='primary',disabled=not (search_name.strip() and overwrite),use_container_width=True):
        key=(api_key or os.getenv('OPENAI_API_KEY','')).strip()
        if not key: st.error('Bitte zuerst einen OpenAI API-Schlüssel in der Seitenleiste eingeben.')
        else:
            try:
                with st.spinner('Webrecherche und strukturierte Datenaufbereitung …'):
                    result,urls=research(search_name,cat,key,model)
                    result=sanitize_ai(result,cat)
                replace_draft(result,urls=urls,mode='ai')
            except (RuntimeError,ValueError,TypeError,KeyError) as e:
                st.error(str(e))
    if b.button('Demo ohne API',disabled=not overwrite,use_container_width=True):
        demo=blank('Muster Automotive GmbH (fiktive Demo)')
        demo.update(website='https://example.org/',description='Fiktiver Datensatz zur Erprobung der automatischen Eingabe. Nicht veröffentlichen.',employee_count=80,size_id=3,roles=[2],categories=[2,4],subcategories=[202,402],research_note='Offline-Demo. Alle Angaben und Quellen sind fiktiv.')
        demo['locations']=[dict(city='Köln',address_line_1=None,address_line_2=None,postal_code=None,state_province_region='Nordrhein-Westfalen',country_code='DE',latitude=50.94,longitude=6.96,employee_count=None)]
        demo['sources']=[dict(url='https://example.org/',title='Fiktive Demoquelle',author=None,publisher=None,published_on=None,information_type='company',location_number=None,classification_id=None,evidence_note='Nur zur Funktionsprüfung, kein Beleg.')]
        replace_draft(demo,mode='demo')
    if d.button('Neue leere Eingabe',disabled=not overwrite,use_container_width=True):replace_draft(blank(search_name))
    sel=st.selectbox('Vorhandenes Unternehmen bearbeiten',options=[None]+list(name_by_id),format_func=lambda x:'– auswählen –' if x is None else name_by_id[x])
    if st.button('Datensatz laden',disabled=sel is None or not overwrite):
        with connect() as c: existing=load(c,sel)
        replace_draft(existing,cid=sel,mode='existing')

initial=ss.draft; prefix=f'draft_{ss.version}_'
if ss.mode=='ai': st.info('KI-Vorschläge wurden in die Eingabefelder übernommen. Bitte alle Angaben und Quellen prüfen.')
if ss.mode=='demo': st.warning('Fiktive Offline-Demo; nicht als tatsächliche Recherche verwenden.')
if ss.edit_id is not None: st.info(f'Bearbeitung der Unternehmens-ID {ss.edit_id}. Änderungen setzen eine Freigabe zurück.')
if initial.get('research_note'): st.warning(initial['research_note'])
if ss.research_urls:
    with st.expander('Vom API-Suchwerkzeug gemeldete URLs (noch nicht inhaltlich verifiziert)'):
        for url in ss.research_urls: st.text(url)

def txt(label,key,value=None,area=False,**kw):
    f=st.text_area if area else st.text_input
    return f(label,value='' if value is None else str(value),key=prefix+key,**kw)

def select(label,key,options,value=None,formatter=str):
    return st.selectbox(label,options,index=options.index(value) if value in options else 0,format_func=formatter,key=prefix+key)

st.subheader('2 · Unternehmensinformationen')
col1,col2=st.columns(2)
with col1: name=txt('Unternehmensname *','name',initial.get('name'))
with col2: website=txt('Website','website',initial.get('website'))
description=txt('Beschreibung','description',initial.get('description'),area=True,height=100)
col1,col2=st.columns(2)
with col1: employees=txt('Beschäftigte (Gesamtunternehmen)','employee_count',initial.get('employee_count'))
with col2: size=select('Unternehmensgröße','size',[None]+list(labels['sizes']),initial.get('size_id'),lambda i:'Unbekannt / automatisch aus Beschäftigtenzahl' if i is None else labels['sizes'][i])
st.caption('Größenklasse nach Beschäftigtenzahl: 0–9 / 10–49 / 50–249 / ab 250. Unbekannte Werte leer lassen.')
st.subheader('3 · Klassifikation')
roles=st.multiselect('Lieferkettenrollen',list(labels['roles']),default=[x for x in initial['roles'] if x in labels['roles']],format_func=labels['roles'].get,key=prefix+'roles')
categories=st.multiselect('Hauptkategorien',list(labels['categories']),default=[x for x in initial['categories'] if x in labels['categories']],format_func=labels['categories'].get,key=prefix+'categories')
subopts=[r['subcategory_id'] for r in cat['subcategories'] if r['maincategory_id'] in categories]
subparent={r['subcategory_id']:r['maincategory_id'] for r in cat['subcategories']}
# Strip deselected parent categories before widget creation.
subkey=prefix+'subs'
if subkey in ss: ss[subkey]=[i for i in ss[subkey] if i in subopts]
subs=st.multiselect('Unterkategorien',subopts,default=[i for i in initial['subcategories'] if i in subopts] if subkey not in ss else None,format_func=lambda i:labels['categories'][subparent[i]]+' / '+labels['subcategories'][i],key=subkey)

st.subheader('4 · Standorte')
nloc=st.number_input('Anzahl Standorte',min_value=0,max_value=max(100,len(initial['locations'])),value=len(initial['locations']),step=1,key=prefix+'nloc')
locs=[]
for i in range(nloc):
    old=initial['locations'][i] if i<len(initial['locations']) else {}
    with st.expander(f'Standort {i+1} · {old.get("city") or "neu"}',expanded=True):
        k=f'loc{i}_';r={}
        cols=st.columns(3)
        with cols[0]:r['city']=txt('Stadt *',k+'city',old.get('city'))
        with cols[1]:r['postal_code']=txt('Postleitzahl',k+'postal_code',old.get('postal_code'))
        with cols[2]:r['country_code']=txt('Ländercode (ISO Alpha-2)',k+'country_code',old.get('country_code','DE'))
        r['address_line_1']=txt('Straße / Hausnummer',k+'address_line_1',old.get('address_line_1'))
        r['address_line_2']=txt('Adresszusatz',k+'address_line_2',old.get('address_line_2'))
        cols=st.columns(2)
        with cols[0]:r['state_province_region']=txt('Bundesland / Region',k+'state',old.get('state_province_region','Nordrhein-Westfalen'))
        with cols[1]:r['employee_count']=txt('Beschäftigte am Standort',k+'employees',old.get('employee_count'))
        cols=st.columns(2)
        with cols[0]:r['latitude']=txt('Breitengrad',k+'lat',old.get('latitude'))
        with cols[1]:r['longitude']=txt('Längengrad',k+'lon',old.get('longitude'))
        if old.get('location_id'):r['location_id']=old['location_id']
        locs.append(r)
if st.checkbox('Kartenvorschau der eingetragenen Koordinaten',key=prefix+'map'):
    points=[]
    for r in locs:
        try:
            lat,lon=float(r['latitude'].replace(',','.')),float(r['longitude'].replace(',','.'))
            if -90<=lat<=90 and -180<=lon<=180:points.append({'lat':lat,'lon':lon})
        except ValueError:pass
    if points:st.map(points)
    else:st.info('Noch keine vollständigen gültigen Koordinaten.')

st.subheader('5 · Quellen und Informationsnachweise')
st.caption('Eine Quelle kann mehrfach mit verschiedenen Informationen verknüpft werden. Gleiche Quellenmetadaten werden zentral wiederverwendet.')
ns=st.number_input('Anzahl Quellenverknüpfungen',min_value=0,max_value=max(250,len(initial['sources'])),value=len(initial['sources']),step=1,key=prefix+'ns')
kindnames={'company':'Unternehmen','location':'Standort','size':'Unternehmensgröße','employees':'Beschäftigte','role':'Lieferkettenrolle','category':'Hauptkategorie','subcategory':'Unterkategorie'}
sources=[]
for i in range(ns):
    old=initial['sources'][i] if i<len(initial['sources']) else {};k=f'src{i}_'
    with st.expander(f'Nachweis {i+1} · {old.get("title") or kindnames.get(old.get("information_type"),"neu")}',expanded=(i<5)):
        r={}
        r['url']=txt('Quellen-URL *',k+'url',old.get('url'))
        r['title']=txt('Titel',k+'title',old.get('title'))
        cols=st.columns(3)
        for j,(field,label) in enumerate([('author','Autor'),('publisher','Herausgeber'),('published_on','Veröffentlichungsdatum')]):
            with cols[j]:r[field]=txt(label,k+field,old.get(field))
        kind=select('Informationsart',k+'kind',list(kindnames),old.get('information_type','company'),kindnames.get);r['information_type']=kind
        r['location_number']=None;r['classification_id']=None
        if kind in ('location','employees'):
            r['location_number']=select('Standortbezug',k+'loc',[None]+list(range(1,nloc+1)),old.get('location_number'),lambda v:'Gesamtunternehmen / kein Standort' if v is None else f'{v} · {locs[v-1]["city"] or "Standort"}')
        if kind in ('role','category','subcategory','size'):
            opts,lk={'role':(roles,'roles'),'category':(categories,'categories'),'subcategory':(subs,'subcategories'),'size':([size] if size is not None else [],'sizes')}[kind]
            r['classification_id']=select('Belegte Klassifikation',k+'class_'+kind,[None]+opts,old.get('classification_id'),lambda v:'– auswählen –' if v is None else labels[lk][v])
        r['evidence_note']=txt('Beleg / Anmerkung',k+'note',old.get('evidence_note'),area=True,height=75)
        sources.append(r)

st.subheader('6 · Speichern')
st.caption('Speichert alle Angaben und Verknüpfungen gemeinsam. Keine automatische Freigabe und kein Upload.')
confirm=st.checkbox('Ich möchte diesen Entwurf als ungeprüften Datensatz speichern.',key=prefix+'confirm')
if st.button('Unternehmen speichern (pending)',disabled=not confirm,type='primary'):
    try:
        with connect() as c:
            cid=save(c,dict(name=name,website=website,description=description,employee_count=employees,size_id=size,roles=roles,categories=categories,subcategories=subs,locations=locs,sources=sources),ss.edit_id)
        with connect() as c: fresh=load(c,cid)
        ss.draft=fresh;ss.edit_id=cid;ss.version+=1;ss.mode='existing';ss.flash=f'Unternehmen #{cid} gespeichert. Status: Überprüfung ausstehend.'
        st.rerun()
    except (ValueError,sqlite3.Error) as e:st.error(str(e))
if ss.get('flash'):st.success(ss.pop('flash'))

st.divider()
st.header('Datenfreigabe · einfacher Prototyp')
st.caption('Nur nach tatsächlicher inhaltlicher Kontrolle. Statusänderungen gelten für das gesamte Unternehmen.')
if companies:
    rid=st.selectbox('Unternehmen zur Prüfung',list(name_by_id),format_func=lambda x:name_by_id[x],key='review_company')
    with connect() as c:
        rd=load(c,rid); current=dict(c.execute('SELECT review_status,reviewed_by,reviewed_at,review_note FROM company WHERE company_id=?',(rid,)).fetchone())
    st.write('Aktueller Status: **'+statuses[current['review_status']]+'**')
    st.write(current.get('reviewed_by') or '',current.get('reviewed_at') or '',current.get('review_note') or '')
    with st.expander('Daten und Quellen vollständig einsehen'):
        st.write({k:rd[k] for k in ['name','website','description','employee_count']})
        st.write({k:[labels[k][x] for x in rd[k]] for k in ['roles','categories','subcategories']})
        st.write(rd['locations']);st.write(rd['sources'])
    status=st.selectbox('Neuer Status',list(statuses),format_func=statuses.get,key=f'rstatus{rid}')
    reviewer=st.text_input('Prüfende Person / Kürzel (öffentlich sichtbar)',key=f'reviewer{rid}')
    note=st.text_area('Prüfnotiz (öffentlich sichtbar; keine vertraulichen Angaben)',key=f'note{rid}')
    checked=st.checkbox('Ich habe die Angaben, Standortkoordinaten, Klassifikationen und Quellen tatsächlich überprüft.',key=f'rcheck{rid}')
    if st.button('Prüfentscheidung speichern'):
        try:
            if '(fiktive Demo)' in rd['name'] and status=='approved':raise ValueError('Fiktive Demo darf nicht veröffentlicht werden.')
            with connect() as c:set_status(c,rid,status,reviewer,note,checked)
            ss.flash='Prüfentscheidung gespeichert.';st.rerun()
        except (ValueError,sqlite3.Error) as e:st.error(str(e))
st.subheader('Unternehmensbestand')
st.dataframe([{'ID':x['company_id'],'Unternehmen':x['name'],'Freigabe':statuses[x['review_status']]} for x in companies],hide_index=True,use_container_width=True)
