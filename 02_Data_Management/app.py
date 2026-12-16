import os, sqlite3, time, json
import streamlit as st
import thki_auth

def texteingabe(label, **kwargs):
    """Normale Sachdateneingabe, kein Anmeldefeld."""
    return st.text_input(label, autocomplete="off", **kwargs)

from database import DB, backup_ordner, connect, catalog, blank, sanitize_ai, save, load, set_status, quelle_bearbeiten, size_for, LOCATION_FIELDS, SOURCE_FIELDS, schema_erweitern, FELD_BEZEICHNUNGEN, ART_BEZEICHNUNGEN
from klassifikationen import aktualisiere_klassifikationen, groessen_migration, klassifikation_speichern, klassifikation_verwendungen, klassifikation_loeschen, entferne_entwurfsreferenzen
from rollen_migration import migriere_lieferkettenrollen
from modell_einstellungen import STANDARD_MODELL, lade_standardmodell, speichere_standardmodell, modelloptionen
from veroeffentlichung import sichere_datenbank
from research import research_thki, thki_models, pruefe_verbindung, rechercheauftrag, lade_rechercheanweisung, speichere_rechercheanweisung, STANDARD_RECHERCHEANWEISUNG

st.set_page_config(page_title='Unternehmensverwaltung',page_icon='🚗',layout='wide')
st.title('Unternehmenskarte · Unternehmensverwaltung')
st.caption('KI-gestützte Datenerfassung und menschliche Freigabe')
try:
    sicherung=schema_erweitern()
    if sicherung: st.success(f'Datenbank aktualisiert. Sicherung: {sicherung.name}')
    with connect() as c:
        alte_klassifikation='beschaeftigte_min' not in {r[1] for r in c.execute('PRAGMA table_info(unternehmensgroesse)')}
    if alte_klassifikation:
        klass_sicherung=aktualisiere_klassifikationen()
        if klass_sicherung: st.success(f"Klassifikationen ergänzt. Sicherung: {klass_sicherung.name}")
    groessen_sicherung=groessen_migration()
    if groessen_sicherung: st.success(f'Größenklassen aktualisiert. Sicherung: {groessen_sicherung.name}')
    rollen_sicherung=migriere_lieferkettenrollen()
    if rollen_sicherung: st.info(f"Lieferkettenrollen auf OEM/Tier umgestellt. Betroffene bisher freigegebene Unternehmen mit entfallenen Rollen bitte erneut prüfen. Sicherung: {rollen_sicherung.name}")
    with connect() as c:
        cat=catalog(c)
        companies=[dict(r) for r in c.execute('SELECT unternehmen_id,name,freigabestatus FROM unternehmen ORDER BY name')]
        source_rows=[dict(r) for r in c.execute('SELECT q.*, (SELECT count(*) FROM quellenverknuepfung v WHERE v.quellen_id=q.quellen_id) AS verwendungen FROM quelle q ORDER BY coalesce(q.titel,q.url),q.quellen_id')]
        source_by_id={r['quellen_id']:r for r in source_rows}
except (sqlite3.Error,OSError,ValueError) as e:
    st.error(f'Datenbank nicht lesbar: {DB}. Bitte die vollständige ZIP entpacken. Keine neue leere Datenbank anlegen. {e}')
    st.stop()
labels={k:{r[idcol]:r['name'] for r in cat[k]} for k,idcol in [('rollen','rollen_id'),('hauptkategorien','hauptkategorie_id'),('unterkategorien','unterkategorie_id'),('groessen','groessen_id')]}
statuses={'ausstehend':'Überprüfung ausstehend','freigegeben':'Freigegeben','abgelehnt':'Abgelehnt','gesperrt':'Gesperrt'}
name_by_id={x['unternehmen_id']:x['name'] for x in companies}
counts={s:sum(x['freigabestatus']==s for x in companies) for s in statuses}
verwaltung, veroeffentlichung, system = st.tabs(['Unternehmensverwaltung','Veröffentlichung','Systemverwaltung'])
with verwaltung:
    uebersicht, eingabe, freigabe, pflege, quellen = st.tabs(['Übersicht','Dateneingabe','Datenfreigabe','Datenpflege','Quellenübersicht'])
with system:
    ki, github, klassifikationen, datensicherung = st.tabs(['KI','GitHub','Klassifikationen','Datensicherung'])
# Alle Tab-Inhalte werden weiterhin pro Lauf erzeugt. Die KI-Einstellungen
# müssen vor dem Eingabeformular gelesen werden, auch wenn der KI-Tab verborgen ist.
with ki:
    st.subheader('KI-Einstellungen · THKI')
    if 'thki_auth' not in st.session_state:
        try:
            st.session_state.thki_auth=thki_auth.initialer_token()
        except (RuntimeError, ValueError) as e:
            st.warning(str(e)+' Bitte den Schlüssel neu eingeben.')
            st.session_state.thki_auth={'token':'','dauerhaft':False,'quelle':''}
    thki=st.session_state.thki_auth
    key=thki['token']
    tv=st.session_state.get('thki_auth_version',0)
    tp='thki_auth_'+str(tv)
    st.caption('THKI-Schlüssel: '+('Hinterlegt ('+thki['quelle']+')' if key else 'Nicht hinterlegt'))
    if st.session_state.get('thki_auth_meldung'):
        st.success(st.session_state.pop('thki_auth_meldung'))
    api_key=st.text_input('THKI-API-Schlüssel',type='password',autocomplete='new-password',key=tp+'_token',help='Leer lassen, um einen bereits aktiven Schlüssel beizubehalten.')
    dauerhaft=st.checkbox('THKI-Schlüssel im Windows-Anmeldeinformationsspeicher speichern',value=thki['dauerhaft'] or (not key and os.name=='nt'),disabled=os.name!='nt',key=tp+'_dauerhaft')
    st.caption('Ohne Häkchen nur für diese Sitzung. Keine Speicherung in Git, SQLite oder Klartextdateien.')
    speichern_col, loeschen_col=st.columns(2)
    if speichern_col.button('Schlüssel speichern',type='primary',key=tp+'_save',use_container_width=True,disabled=not (api_key.strip() or key)):
        try:
            neu=thki_auth.aktualisiere_token(thki,api_key,dauerhaft)
            if neu['token']!=key:
                st.session_state.pop('thki_model_list',None)
            st.session_state.thki_auth=neu
            st.session_state.thki_auth_version=tv+1
            st.session_state.thki_auth_meldung='THKI-Schlüssel gespeichert.'
            st.rerun()
        except (RuntimeError,ValueError) as e: st.error(str(e))
    if loeschen_col.button('Schlüssel löschen',key=tp+'_delete',use_container_width=True,disabled=not key):
        try:
            thki_auth.loesche_token()
            st.session_state.thki_auth={'token':'','dauerhaft':False,'quelle':''}
            st.session_state.pop('thki_model_list',None)
            st.session_state.thki_auth_version=tv+1
            st.session_state.thki_auth_meldung='THKI-Schlüssel entfernt. Eine extern gesetzte THKI_API_KEY-Variable bleibt unverändert.'
            st.rerun()
        except RuntimeError as e: st.error(str(e))
    st.link_button('THKI-API-Schlüssel erstellen','https://chat.kiconnect.nrw/app')
    st.caption('Im THKI-Chat auf Profil → API-Schlüsselverwaltung klicken. API-Berechtigung und Nutzungsgrenzen beachten.')
    if st.button('THKI-Verbindung testen / Modelle abrufen',disabled=not key):
        try:
            with st.spinner('Modellliste abrufen …'):
                st.session_state.thki_model_list=thki_models(key)
            st.success('API erreichbar. Modellliste abgerufen.')
        except (RuntimeError,ValueError) as e:
            st.session_state.pop('thki_model_list',None);st.error(str(e))
    try:
        standardmodell=lade_standardmodell()
    except (OSError,ValueError) as e:
        st.error(f'Standardmodell nicht lesbar: {e}'); standardmodell=STANDARD_MODELL
    models=st.session_state.get('thki_model_list',[])
    aktuelle_auswahl=st.session_state.setdefault('thki_aktive_auswahl',standardmodell)
    optionen=modelloptionen(standardmodell,models,aktuelle_auswahl)
    if st.session_state.pop('thki_sync_selection',False):
        st.session_state['thki_selection']=aktuelle_auswahl
    def modell_gewaehlt():
        st.session_state.thki_aktive_auswahl=st.session_state.thki_selection
    chosen=st.selectbox('Verfügbares Modell',optionen,index=optionen.index(aktuelle_auswahl),key='thki_selection',on_change=modell_gewaehlt)
    modell_ueberschreiben=st.checkbox('Modellauswahl manuell überschreiben',key='thki_model_override',value=False)
    model=chosen
    if modell_ueberschreiben:
        model=texteingabe('Modell-ID',value='',key='thki_model',help='Exakte Modell-ID der THKI API. Solange das Feld leer ist, wird das ausgewählte Modell verwendet.').strip() or chosen
    st.caption(f'Gespeichertes Standardmodell: {standardmodell}. Aktives Modell: {model}.')
    if models and model not in models:
        st.warning('Aktives Modell ist nicht in der abgerufenen Modellliste. Es wird nicht automatisch gewechselt. Bitte Modell-ID und Berechtigung prüfen.')
    if st.button('Als Standardmodell speichern',key='thki_standard_save',disabled=not model or model==standardmodell):
        try:
            speichere_standardmodell(model)
            st.session_state.thki_aktive_auswahl=model
            st.session_state.thki_sync_selection=True
            st.rerun()
        except (OSError,ValueError) as e: st.error(str(e))
    st.caption('KI-Wissensabfrage ohne Websuche; freiwillige ungeprüfte Quellenvorschläge. Für kürzere Antwortzeiten ein kleines, nicht auf langes Schlussfolgern ausgelegtes Chatmodell wählen.')
    wartezeit=st.selectbox('Zeitlimit je Netzwerkoperation (Sekunden)',[30,60,90,120],index=1,help='Keine automatischen Wiederholungen. Bei langsamen Modellen kann ein längeres Zeitlimit erforderlich sein.')
    if st.button('Kurze KI-Testanfrage',disabled=not (key and model)):
        start=time.monotonic()
        try:
            with st.spinner('KI-Testanfrage läuft …'):
                antwort=pruefe_verbindung(key,model,wartezeit)
            st.success(f'KI-Antwort erhalten nach {time.monotonic()-start:.1f} s.')
            st.text(antwort[:300])
        except (RuntimeError,ValueError) as e: st.error(f'{e} ({time.monotonic()-start:.1f} s)')
    st.divider()
    st.subheader('Systemanweisung')
    st.caption('Hier steht die vollständige Systemanweisung, einschließlich JSON-Ausgabeformat. Änderungen werden unverändert an die KI gesendet. Unternehmensname und aktuelle Klassifikationen werden separat automatisch übermittelt. Ausgabeformat beibehalten, damit die Eingabemaske befüllt werden kann. Keine Zugangsdaten in den Auftrag schreiben.')
    try:
        aktive_anweisung=lade_rechercheanweisung()
    except OSError as e:
        st.error(f'Rechercheanweisung nicht lesbar: {e}'); aktive_anweisung=STANDARD_RECHERCHEANWEISUNG
    if '0–9/10–49/50–249/ab 250' in aktive_anweisung:
        st.info('Die gespeicherte Anweisung enthält die früheren festen Größenklassen. Bei geänderten Grenzen bitte diesen Satz an den aktuellen Klassifikationskatalog anpassen. Die lokale Zuordnung nutzt bereits die Datenbankgrenzen.')
    with st.form('rechercheanweisung_form'):
        bearbeiteter_text=st.text_area('Vollständige aktive Systemanweisung',value=aktive_anweisung,height=540,max_chars=20000,key='rechercheanweisung_text')
        if st.form_submit_button('Systemanweisung speichern',type='primary'):
            try:
                aktive_anweisung=speichere_rechercheanweisung(bearbeiteter_text)
                st.success('Rechercheauftrag gespeichert. Er wird ab der nächsten KI-Abfrage verwendet.')
            except (OSError,ValueError) as e: st.error(str(e))
    if st.button('Standardanweisung wiederherstellen',key='prompt_reset'):
        st.session_state.prompt_reset_angefragt=True
    if st.session_state.get('prompt_reset_angefragt'):
        st.warning('Gespeicherten Rechercheauftrag durch die Standardanweisung ersetzen?')
        def prompt_zuruecksetzen():
            try:
                speichere_rechercheanweisung(STANDARD_RECHERCHEANWEISUNG)
                st.session_state['rechercheanweisung_text']=STANDARD_RECHERCHEANWEISUNG
                st.session_state['prompt_reset_angefragt']=False
                st.session_state['prompt_meldung']='Standardanweisung wiederhergestellt.'
            except (OSError,ValueError) as e: st.session_state['prompt_fehler']=str(e)
        pa,pb=st.columns(2)
        pa.button('Ja, Standard wiederherstellen',on_click=prompt_zuruecksetzen,key='prompt_reset_ja')
        if pb.button('Abbrechen',key='prompt_reset_nein'):
            st.session_state['prompt_reset_angefragt']=False;st.rerun()
    if st.session_state.get('prompt_meldung'): st.success(st.session_state.pop('prompt_meldung'))
    if st.session_state.get('prompt_fehler'): st.error(st.session_state.pop('prompt_fehler'))
    vorschau=rechercheauftrag(st.session_state.get('research_name','') or '[Unternehmensname]',cat,model,aktive_anweisung)
    with st.expander('Unternehmensname und übermittelte Klassifikationen'):
        st.json(json.loads(vorschau['messages'][1]['content']),expanded=False)
    if st.session_state.get('letzter_rechercheauftrag'):
        with st.expander('Zuletzt gesendeter Rechercheauftrag (auch bei einem Fehler)'):
            st.json(st.session_state['letzter_rechercheauftrag'],expanded=False)
            st.download_button('Rechercheauftrag herunterladen (JSON)',json.dumps(st.session_state['letzter_rechercheauftrag'],ensure_ascii=False,indent=2),'rechercheauftrag.json','application/json')
    else:st.caption('In dieser Sitzung wurde noch keine Unternehmensabfrage gesendet.')


ss=st.session_state
if ss.get('klass_entwurf_bereinigen'):
    art,ident_alt=ss.pop('klass_entwurf_bereinigen')
    entferne_entwurfsreferenzen(ss,art,ident_alt,widgets=True)
if 'draft' not in ss:
    ss.draft=blank();ss.version=0;ss.edit_id=None;ss.research_urls=[];ss.mode='manual'

def replace_draft(d,cid=None,urls=None,mode='manual'):
    ss.draft=d;ss.edit_id=cid;ss.version+=1;ss.research_urls=urls or [];ss.mode=mode
    st.rerun()

def unternehmensformular(initial,prefix,cid=None,mode="manual",lesemodus=False,pruefmodus=False):
    if mode=='ai': st.info('KI-Vorschläge ohne Webrecherche wurden übernommen. Bitte alle Angaben prüfen. Quellenvorschläge findest du direkt an den jeweiligen Feldern; übernimm sie nur nach Prüfung.')
    if cid is not None and not pruefmodus: st.info(f'Bearbeitung der Unternehmens-ID {cid}. Der bisherige Freigabestatus bleibt erhalten.')
    if initial.get('recherchehinweis'): st.warning(initial['recherchehinweis'])

    def txt(label,key,value=None,area=False,**kw):
        f=st.text_area if area else texteingabe
        return f(label,value='' if value is None else str(value),key=prefix+key,disabled=lesemodus,**kw)

    def select(label,key,options,value=None,formatter=str):
        if prefix+key in ss and ss[prefix+key] not in options: ss[prefix+key]=None if None in options else options[0]
        return st.selectbox(label,options,index=options.index(value) if value in options else 0,format_func=formatter,key=prefix+key,disabled=lesemodus)

    quellen=[]
    zugeordnete_alt=set()

    def quellenauswahl(art,feld=None,standort=None,klassifikation=None,titel=None):
        # Jede Belegstelle hat einen stabilen, eindeutigen Schlüssel. Alte allgemeine Belege
        # bleiben als solche erhalten; sie werden nicht willkürlich einzelnen Feldern zugeordnet.
        alt=[]
        for i,q in enumerate(initial['quellen']):
            if ((art=='standort' and feld is None and standort is not None and q.get('standortnummer')==standort and q.get('informationsart') in ('standort','beschaeftigte')) or (q.get('informationsart'),q.get('datenfeld'),q.get('standortnummer'),q.get('klassifikation_id'))==(art,feld,standort,klassifikation)):
                alt.append(q);zugeordnete_alt.add(i)
        k=f'beleg_{art}_{feld}_{standort}_{klassifikation}_'
        label=titel or FELD_BEZEICHNUNGEN.get(feld,ART_BEZEICHNUNGEN[art])
        vorschlaege=[q for q in initial.get('quellenvorschlaege',[]) if (q.get('informationsart'),q.get('datenfeld'),q.get('standortnummer'),q.get('klassifikation_id'))==(art,feld,standort,klassifikation)]
        anzahl=ss.get(prefix+k+'anzahl',len(alt))
        zusatz=f' · {len(vorschlaege)} KI-Vorschlag/Vorschläge' if vorschlaege else ''
        with st.popover(f'Quellen: {label} ({anzahl}){zusatz}',use_container_width=True):
            for i,q in enumerate(vorschlaege):
                pk=k+'ki_'+str(i)+'_'
                st.warning('KI-Quellenvorschlag – nicht im Internet überprüft.')
                url=txt('Vorgeschlagene URL (bei Bedarf korrigieren)',pk+'url',q.get('url'))
                titel_ki=txt('Vorgeschlagener Titel',pk+'titel',q.get('titel'))
                if st.checkbox('Quelle aufgerufen, Beleg überprüft und übernehmen',key=prefix+pk+'geprueft'):
                    quellen.append(dict(url=url,titel=titel_ki,informationsart=art,datenfeld=feld,standortnummer=standort,klassifikation_id=klassifikation,belegnotiz='KI-Quellenvorschlag; vom Anwender als geprüft übernommen.'))
                st.divider()
            st.caption('Freiwilliger Nachweis. Vorhandene Quelle wiederverwenden oder eine neue erfassen.')
            n=st.number_input('Anzahl Quellen',min_value=0,max_value=max(50,len(alt)),value=len(alt),step=1,key=prefix+k+'anzahl',disabled=lesemodus)
            for i in range(n):
                old=alt[i] if i<len(alt) else {}; sk=k+str(i)+'_'
                st.markdown(f'**Quelle {i+1}**')
                if art=='standort' and old.get('datenfeld'):
                    st.caption('Bisheriger Feldbezug: '+FELD_BEZEICHNUNGEN.get(old['datenfeld'],old['datenfeld']))
                opts=[None]+list(source_by_id)
                sid=select('Quelle auswählen',sk+'id',opts,old.get('quellen_id'),lambda x:'Neue Quelle eingeben' if x is None else f'{source_by_id[x]["titel"] or source_by_id[x]["url"]} · Nr. {x}')
                if sid is not None:
                    r={f:source_by_id[sid][f] for f in SOURCE_FIELDS};r['quellen_id']=sid
                    st.caption(r['url'])
                    if lesemodus: st.markdown(f"[Quelle öffnen](<{r['url']}>)")
                    if lesemodus:
                        st.caption(' · '.join(str(r[f]) for f in ('autor','herausgeber','veroeffentlicht_am') if r.get(f)))
                else:
                    r={f:txt(l,sk+f,old.get(f)) for f,l in [('url','Quellen-URL *'),('titel','Titel'),('autor','Autor'),('herausgeber','Herausgeber'),('veroeffentlicht_am','Veröffentlichungsdatum')]}
                r.update(informationsart=old.get('informationsart',art),datenfeld=old.get('datenfeld',feld),standortnummer=standort,klassifikation_id=klassifikation,belegnotiz=txt('Beleg / Anmerkung',sk+'notiz',old.get('belegnotiz'),area=True,height=75))
                quellen.append(r)

    st.divider()
    st.subheader('Unternehmensinformationen')
    col1,col2=st.columns(2)
    with col1:
        name=txt('Unternehmensname *','name',initial.get('name'))
        quellenauswahl('unternehmen','name')
    with col2:
        webseite=txt('Internetseite','webseite',initial.get('webseite'))
        quellenauswahl('unternehmen','webseite')
    beschreibung=txt('Beschreibung','beschreibung',initial.get('beschreibung'),area=True,height=100)
    quellenauswahl('unternehmen','beschreibung')
    quellenauswahl('unternehmen',titel='Allgemeine Unternehmensangaben')
    col1,col2=st.columns(2)
    with col1:
        beschaeftigte=txt('Beschäftigte (Gesamtunternehmen)','beschaeftigtenzahl',initial.get('beschaeftigtenzahl'))
        quellenauswahl('beschaeftigte','beschaeftigtenzahl')
        if any(q.get('informationsart')=='beschaeftigte' and q.get('datenfeld') is None and q.get('standortnummer') is None for q in initial['quellen']): quellenauswahl('beschaeftigte',titel='Bisherige Nachweise zur Beschäftigtenzahl')
    with col2:
        groesse=select('Unternehmensgröße','groesse',[None]+list(labels['groessen']),initial.get('groessen_id'),lambda i:'Unbekannt / automatisch aus Beschäftigtenzahl' if i is None else labels['groessen'][i])
        quellenauswahl('groesse','groessen_id',klassifikation=groesse)
        for g in dict.fromkeys(q.get('klassifikation_id') for q in initial['quellen'] if q.get('informationsart')=='groesse' and q.get('datenfeld') is None):
            if g is None or g==groesse: quellenauswahl('groesse',klassifikation=g,titel='Bisherige Nachweise zur Größe')
    st.caption('Automatische Größenklasse anhand der Beschäftigtengrenzen unter Systemverwaltung → Klassifikationen. Unbekannte Werte leer lassen.')

    st.divider()
    st.subheader('Klassifikation')
    for feld in ('rollen','hauptkategorien'):
        if prefix+feld in ss:
            ss[prefix+feld]=[i for i in ss[prefix+feld] if i in labels[feld]]
    rollen=st.multiselect('Lieferkettenrollen',list(labels['rollen']),default=[x for x in initial['rollen'] if x in labels['rollen']],format_func=labels['rollen'].get,key=prefix+'rollen',disabled=lesemodus)
    for x in rollen:
        quellenauswahl('rolle','rollen_id',klassifikation=x,titel=labels['rollen'][x])
        if any(q.get('informationsart')=='rolle' and q.get('klassifikation_id')==x and q.get('datenfeld') is None for q in initial['quellen']): quellenauswahl('rolle',klassifikation=x,titel='Bisherige Nachweise: '+labels['rollen'][x])
    hauptkategorien=st.multiselect('Hauptkategorien',list(labels['hauptkategorien']),default=[x for x in initial['hauptkategorien'] if x in labels['hauptkategorien']],format_func=labels['hauptkategorien'].get,key=prefix+'hauptkategorien',disabled=lesemodus)
    for x in hauptkategorien:
        quellenauswahl('hauptkategorie','hauptkategorie_id',klassifikation=x,titel=labels['hauptkategorien'][x])
        if any(q.get('informationsart')=='hauptkategorie' and q.get('klassifikation_id')==x and q.get('datenfeld') is None for q in initial['quellen']): quellenauswahl('hauptkategorie',klassifikation=x,titel='Bisherige Nachweise: '+labels['hauptkategorien'][x])
    subopts=[r['unterkategorie_id'] for r in cat['unterkategorien'] if r['hauptkategorie_id'] in hauptkategorien]
    subparent={r['unterkategorie_id']:r['hauptkategorie_id'] for r in cat['unterkategorien']}
    # Strip deselected parent hauptkategorien before widget creation.
    subkey=prefix+'subs'
    if subkey in ss: ss[subkey]=[i for i in ss[subkey] if i in subopts]
    subs=st.multiselect('Unterkategorien',subopts,default=[i for i in initial['unterkategorien'] if i in subopts] if subkey not in ss else None,format_func=lambda i:labels['hauptkategorien'][subparent[i]]+' / '+labels['unterkategorien'][i],key=subkey,disabled=lesemodus)

    for x in subs:
        quellenauswahl('unterkategorie','unterkategorie_id',klassifikation=x,titel=labels['unterkategorien'][x])
        if any(q.get('informationsart')=='unterkategorie' and q.get('klassifikation_id')==x and q.get('datenfeld') is None for q in initial['quellen']): quellenauswahl('unterkategorie',klassifikation=x,titel='Bisherige Nachweise: '+labels['unterkategorien'][x])

    st.divider()
    st.subheader('Standorte')
    nloc=st.number_input('Anzahl Standorte',min_value=0,max_value=max(100,len(initial['standorte'])),value=len(initial['standorte']),step=1,key=prefix+'nloc',disabled=lesemodus)
    locs=[]
    for i in range(nloc):
        old=initial['standorte'][i] if i<len(initial['standorte']) else {}
        with st.container(border=True):
            st.markdown(f"**Standort {i+1}**")
            k=f'loc{i}_';r={}
            cols=st.columns(3)
            with cols[0]:
                r['ort']=txt('Stadt *',k+'ort',old.get('ort'))

            with cols[1]:
                r['postleitzahl']=txt('Postleitzahl',k+'postleitzahl',old.get('postleitzahl'))

            with cols[2]:
                r['laendercode']=txt('Ländercode (ISO Alpha-2)',k+'laendercode',old.get('laendercode','DE'))

            r['strasse_hausnummer']=txt('Straße / Hausnummer',k+'strasse_hausnummer',old.get('strasse_hausnummer'))

            r['adresszusatz']=txt('Adresszusatz',k+'adresszusatz',old.get('adresszusatz'))

            cols=st.columns(2)
            with cols[0]:
                r['bundesland_region']=txt('Bundesland / Region',k+'state',old.get('bundesland_region','Nordrhein-Westfalen'))

            with cols[1]:
                r['beschaeftigtenzahl']=txt('Beschäftigte am Standort',k+'beschaeftigte',old.get('beschaeftigtenzahl'))

            cols=st.columns(2)
            with cols[0]:
                r['breitengrad']=txt('Breitengrad',k+'lat',old.get('breitengrad'))

            with cols[1]:
                r['laengengrad']=txt('Längengrad',k+'lon',old.get('laengengrad'))

            if old.get('standort_id'):r['standort_id']=old['standort_id']
            locs.append(r)
            quellenauswahl('standort',standort=i+1,titel=f'Standort {i+1} (gesamter Standort)')

    if st.checkbox('Kartenvorschau der eingetragenen Koordinaten',key=prefix+'map'):
        points=[]
        for r in locs:
            try:
                lat,lon=float(r['breitengrad'].replace(',','.')),float(r['laengengrad'].replace(',','.'))
                if -90<=lat<=90 and -180<=lon<=180:points.append({'lat':lat,'lon':lon})
            except ValueError:pass
        if points:st.map(points)
        else:st.info('Noch keine vollständigen gültigen Koordinaten.')

    if not lesemodus and len(zugeordnete_alt)<len(initial['quellen']):
        st.warning('Einige bisherige Quellenverknüpfungen passen nicht mehr zur aktuellen Auswahl. Bitte prüfen: Diese werden beim Speichern entfernt; die Quellen selbst bleiben erhalten.')
        st.dataframe([q for i,q in enumerate(initial['quellen']) if i not in zugeordnete_alt],hide_index=True)

    daten=dict(name=name,webseite=webseite,beschreibung=beschreibung,beschaeftigtenzahl=beschaeftigte,groessen_id=groesse,rollen=rollen,hauptkategorien=hauptkategorien,unterkategorien=subs,standorte=locs,quellen=quellen)
    if pruefmodus: return daten
    st.divider()
    st.subheader('Speichern')
    st.write(f'Unternehmen: {name or "Noch nicht angegeben"} · Standorte: {len(locs)} · Quellenverknüpfungen: {len(quellen)}')
    freigeben=False; pruefer=''; notiz=''; geprueft=False
    if cid is None and mode=='manual':
        freigeben=st.radio('Status beim Speichern',['ausstehend','freigegeben'],format_func=statuses.get,horizontal=True,key=prefix+'erststatus')=='freigegeben'
        if freigeben:
            pruefer=txt('Prüfende Person / Kürzel (öffentlich sichtbar)','erstpruefer')
            notiz=txt('Prüfnotiz (freiwillig)','erstnotiz',area=True)
            geprueft=st.checkbox('Ich habe die Angaben und Quellen tatsächlich überprüft.',key=prefix+'erstgeprueft')
            st.caption('Für eine Freigabe gelten weiterhin mindestens eine Quellenverknüpfung und ein Standort mit gültigen Koordinaten.')
    elif cid is None: st.caption('KI-gestützte Datensätze werden zur Überprüfung vorgemerkt.')
    else: st.caption('Der bisherige Freigabestatus und die Prüfvermerke bleiben bei der Datenpflege unverändert.')
    confirm=st.checkbox('Ich möchte die Angaben speichern.',key=prefix+'confirm')
    if st.button('Änderungen speichern' if cid is not None else 'Unternehmen speichern',key=prefix+'save',disabled=not confirm,type='primary'):
        try:
            with connect() as c:
                cid=save(c,daten,cid,status_beibehalten=mode=='existing')
                if freigeben:
                    if '(fiktive Demo)' in name: raise ValueError('Fiktive Beispieldaten dürfen nicht veröffentlicht werden.')
                    set_status(c,cid,'freigegeben',pruefer,notiz,geprueft)
                fresh=load(c,cid)
                gespeicherter_status=c.execute('SELECT freigabestatus FROM unternehmen WHERE unternehmen_id=?',(cid,)).fetchone()[0]
            ss.flash=f'Unternehmen #{cid} gespeichert. Status: {statuses[gespeicherter_status]}.'
            ss['review_reset']=cid
            if mode=='existing':
                ss.pflege_draft=fresh;ss.pflege_version+=1
                st.rerun()
            else: replace_draft(blank())
        except (ValueError,sqlite3.Error) as e:st.error(str(e))


# Die vollständige Dateneingabe liegt in einer Registerkarte; andere Register dienen der Verwaltung.
if ss.get('flash'): st.success(ss.pop('flash'))
with eingabe:
    st.subheader('KI-gestützte oder manuelle Dateneingabe')
    st.info('Nur Modellwissen: keine Websuche, keine automatisch verifizierten Quellen. Die KI kann veraltete oder falsche Angaben liefern.')
    # Zurücksetzen betrifft ausschließlich die Eingabemaske, niemals die Datenbank.
    _,rechts=st.columns([4,1])
    with rechts:
        if st.button('Alles löschen',use_container_width=True): ss['reset_requested']=True
    if ss.get('reset_requested'):
        st.warning('Alle ungespeicherten Eingaben verwerfen? Gespeicherte Unternehmen bleiben unverändert.')
        x,y=st.columns(2)
        if x.button('Eingaben wirklich löschen',type='primary'):
            ss['reset_requested']=False;ss['research_name']='';replace_draft(blank())
        if y.button('Abbrechen'):
            ss['reset_requested']=False;st.rerun()
    search_name=texteingabe('Name des zu recherchierenden Unternehmens',placeholder='z. B. DEUTZ AG',key='research_name')
    st.caption(f'KI-Modell: {model}')
    if not (key and model): st.caption('Bitte zuerst den API-Schlüssel unter Systemverwaltung → KI einrichten.')
    st.caption('Die KI-Befüllung ersetzt die aktuellen Formularangaben. Bitte vor einer neuen Abfrage benötigte Änderungen speichern.')
    if st.button('Mit KI ausfüllen',type='primary',disabled=not (search_name.strip() and key and model)):
        start=time.monotonic()
        try:
            with st.spinner('KI-Wissensabfrage läuft …'):
                result,urls=research_thki(search_name,cat,key,model,timeout=wartezeit,on_request=lambda auftrag:ss.__setitem__('letzter_rechercheauftrag',auftrag),anweisung=aktive_anweisung)
                result=sanitize_ai(result,cat)
            ss.flash=f'KI-Vorschlag erhalten nach {time.monotonic()-start:.1f} s. Eingaben weiter unten prüfen.'
            replace_draft(result,urls=urls,mode='ai')
        except (RuntimeError,ValueError,TypeError,KeyError,AttributeError) as e:
            st.error(f'{e} ({time.monotonic()-start:.1f} s). Der bisherige Entwurf bleibt erhalten.')

    unternehmensformular(ss.draft,f'draft_{ss.version}_',mode=ss.mode)

with freigabe:
    st.subheader('Datenfreigabe')
    st.caption('Nur nach tatsächlicher inhaltlicher Kontrolle. Statusänderungen gelten für das gesamte Unternehmen.')
    reset_ids=ss.pop('review_reset_ids',[])
    if ss.get('review_reset') is not None: reset_ids.append(ss.pop('review_reset'))
    for reset_id in reset_ids:
        for k in ('rcheck','rstatus','reviewer','note'): ss.pop(f'{k}{reset_id}',None)
    filter_status=st.multiselect('Nach Freigabestatus filtern',list(statuses),default=['ausstehend'],format_func=statuses.get,key='review_filter')
    suchbegriff=texteingabe('Unternehmen suchen',key='review_search').strip().casefold()
    review_ids=[x['unternehmen_id'] for x in companies if (not filter_status or x['freigabestatus'] in filter_status) and suchbegriff in x['name'].casefold()]
    st.caption(f'{len(review_ids)} passende Unternehmen. Ohne Statusauswahl werden alle angezeigt.')
    if review_ids:
        if ss.get('review_company') not in review_ids: ss.pop('review_company',None)
        rid=st.selectbox('Unternehmen zur Prüfung',review_ids,format_func=lambda x:name_by_id[x],key='review_company')
        with connect() as c:
            rd=load(c,rid); current=dict(c.execute('SELECT freigabestatus,geprueft_von,geprueft_am,pruefnotiz FROM unternehmen WHERE unternehmen_id=?',(rid,)).fetchone())
        st.write('Aktueller Status: **'+statuses[current['freigabestatus']]+'**')
        st.write(current.get('geprueft_von') or '',current.get('geprueft_am') or '',current.get('pruefnotiz') or '')
        # Eigener Formularzustand: Auswahlwechsel, neue Datenpflege/Quellenänderungen und
        # Umschalten des Modus laden den aktuellen Datenbankstand und neue Widget-Schlüssel.
        if ss.get('review_form_id')!=rid or rid in reset_ids:
            ss.review_form_id=rid;ss.review_form_version=ss.get('review_form_version',0)+1
            ss.review_edit=False
        def review_modus_wechsel():
            ss.review_edit=not ss.get('review_edit',False)
            ss.review_form_version=ss.get('review_form_version',0)+1
        edit=ss.get('review_edit',False)
        st.button('Bearbeitungsmodus verlassen (ungespeicherte Änderungen verwerfen)' if edit else 'Bearbeitungsmodus aktivieren',key=f'review_edit_{rid}',on_click=review_modus_wechsel)
        st.caption('Bearbeitungsmodus: Änderungen werden mit der Entscheidung gespeichert. Beim Wechsel des Unternehmens werden ungespeicherte Eingaben verworfen.' if edit else 'Ansichtsmodus: Daten und Quellen sind schreibgeschützt.')
        daten=unternehmensformular(rd,f'review_{rid}_{ss.review_form_version}_',cid=rid,mode='review',lesemodus=not edit,pruefmodus=True)
        st.divider()
        st.subheader('Prüfentscheidung')
        reviewer=texteingabe('Prüfende Person / Kürzel (öffentlich sichtbar)',value=current.get('geprueft_von') or '',key=f'reviewer{rid}')
        note=st.text_area('Prüfnotiz (öffentlich sichtbar; keine vertraulichen Angaben)',value=current.get('pruefnotiz') or '',key=f'note{rid}')
        checked=st.checkbox('Ich habe die Angaben, Standortkoordinaten, Klassifikationen und Quellen tatsächlich überprüft.',key=f'rcheck{rid}')
        st.caption('Eine Statusentscheidung speichert im Bearbeitungsmodus zugleich die geänderten Unternehmensdaten.')
        gewaehlt=None
        cols=st.columns(4)
        for col,status,button_label in zip(cols,statuses,['Zur Prüfung','Freigeben','Ablehnen','Sperren']):
            if col.button(button_label,key=f'review_action_{rid}_{status}',type='primary' if status=='freigegeben' else 'secondary',use_container_width=True): gewaehlt=status
        nur_speichern=edit and st.button('Nur Änderungen speichern (Status beibehalten)',key=f'review_save_{rid}')
        if gewaehlt is not None or nur_speichern:
            try:
                if gewaehlt=='freigegeben' and '(fiktive Demo)' in (daten['name'] if edit else rd['name']):raise ValueError('Fiktive Beispieldaten dürfen nicht veröffentlicht werden.')
                with connect() as c:
                    if edit: save(c,daten,rid,status_beibehalten=True)
                    if gewaehlt is not None: set_status(c,rid,gewaehlt,reviewer,note,checked)
                ss.flash='Änderungen gespeichert.' if nur_speichern else f'Prüfentscheidung gespeichert: {statuses[gewaehlt]}.'
                ss['review_reset']=rid
                # Falls dasselbe Unternehmen auch in der Datenpflege geöffnet ist, darf
                # der dortige alte Entwurf nicht unbemerkt über die neuen Daten schreiben.
                if ss.get('pflege_id')==rid and edit:
                    ss.pflege_veraltet=True
                st.rerun()
            except (ValueError,sqlite3.Error) as e:st.error(str(e))

    else: st.info('Keine Unternehmen entsprechen den gewählten Filtern.')

with pflege:
    st.subheader('Bestehende Unternehmen bearbeiten')
    st.caption('Die Bearbeitung erfolgt direkt hier. Ungespeicherte Eingaben in der Registerkarte Dateneingabe bleiben erhalten.')
    suchpflege=texteingabe('Unternehmen suchen',key='pflege_suche').strip().casefold()
    ids_pflege=[x for x in name_by_id if suchpflege in name_by_id[x].casefold()]
    sel=st.selectbox('Vorhandenes Unternehmen',options=[None]+ids_pflege,format_func=lambda x:'– auswählen –' if x is None else name_by_id[x],key='pflege_auswahl')
    if 'pflege_version' not in ss: ss.pflege_version=0;ss.pflege_id=None
    if st.button('Unternehmen zur Bearbeitung öffnen',disabled=sel is None,type='primary',key='pflege_load'):
        if ss.pflege_id is not None: ss.pflege_pending=sel
        else:
            with connect() as c: ss.pflege_draft=load(c,sel)
            ss.pflege_id=sel;ss.pflege_version+=1;ss.pflege_veraltet=False
            st.rerun()
    if ss.get('pflege_pending') is not None:
        st.warning('Aktuelle ungespeicherte Änderungen in der Datenpflege verwerfen und ausgewähltes Unternehmen öffnen?')
        a,b=st.columns(2)
        if a.button('Ja, Unternehmen öffnen',key='pflege_yes'):
            target=ss.pop('pflege_pending')
            with connect() as c: ss.pflege_draft=load(c,target)
            ss.pflege_id=target;ss.pflege_version+=1;ss.pflege_veraltet=False;st.rerun()
        if b.button('Abbrechen',key='pflege_no'):
            ss.pop('pflege_pending');st.rerun()
    if ss.pflege_id in name_by_id:
        st.divider()
        st.write('Geöffnet: **'+name_by_id[ss.pflege_id]+'**')
        if ss.get('pflege_veraltet',False):
            st.warning('Dieser Datensatz wurde in der Datenfreigabe geändert. Bitte öffne ihn erneut, bevor du weitere Änderungen speicherst.')
        else:
            unternehmensformular(ss.pflege_draft,f'pflege_{ss.pflege_version}_',cid=ss.pflege_id,mode='existing')
    else: st.info('Wähle ein Unternehmen aus, um alle Angaben zu bearbeiten.')

with quellen:
    st.subheader('Quellenübersicht')
    st.caption('Zentraler Quellenbestand einschließlich aller Informationsnachweise.')
    query=texteingabe('Quellen suchen (Titel, URL, Autor oder Herausgeber)',key='quellensuche').strip().casefold()
    nur_verwendet=st.checkbox('Nur verknüpfte Quellen anzeigen',key='nur_verwendete_quellen')
    gefiltert=[q for q in source_rows if (not nur_verwendet or q['verwendungen']) and query in ' '.join(str(q.get(f) or '') for f in ('titel','url','autor','herausgeber')).casefold()]
    st.metric('Quellen',len(gefiltert))
    st.dataframe([{'ID':q['quellen_id'],'Titel':q['titel'],'URL':q['url'],'Autor':q['autor'],'Herausgeber':q['herausgeber'],'Veröffentlicht am':q['veroeffentlicht_am'],'Abgerufen am':q['abgerufen_am'],'Verknüpfungen':q['verwendungen']} for q in gefiltert],hide_index=True,use_container_width=True,column_config={'URL':st.column_config.LinkColumn('URL')})
    if gefiltert:
        sid=st.selectbox('Quelle und Verknüpfungen im Detail', [q['quellen_id'] for q in gefiltert],format_func=lambda x:f'{source_by_id[x]["titel"] or source_by_id[x]["url"]} · Nr. {x}',key='quelle_detail')
        q=source_by_id[sid]
        st.write(q['titel'] or q['url']);st.write(q['url'])
        if q.get('notizen'): st.write(q['notizen'])
        with connect() as c:
            refs=[dict(r) for r in c.execute("""SELECT v.*,u.name AS unternehmen,l.ort AS ort,gr.name AS groesse,ro.name AS rolle,h.name AS hauptkategorie,sub.name AS unterkategorie
                FROM quellenverknuepfung v LEFT JOIN standort l ON l.standort_id=v.standort_id
                LEFT JOIN unternehmen u ON u.unternehmen_id=coalesce(v.unternehmen_id,l.unternehmen_id)
                LEFT JOIN unternehmensgroesse gr ON gr.groessen_id=v.groessen_id LEFT JOIN lieferkettenrolle ro ON ro.rollen_id=v.rollen_id
                LEFT JOIN hauptkategorie h ON h.hauptkategorie_id=v.hauptkategorie_id LEFT JOIN unterkategorie sub ON sub.unterkategorie_id=v.unterkategorie_id
                WHERE v.quellen_id=? ORDER BY u.name,l.ort,v.informationsart,v.datenfeld""",(sid,))]
        if refs:
            st.dataframe([{'Unternehmen':r['unternehmen'] or 'Stammdaten','Standort':r['ort'],'Informationsart':ART_BEZEICHNUNGEN[r['informationsart']], 'Datenfeld':FELD_BEZEICHNUNGEN.get(r['datenfeld'],'Allgemein'), 'Klassifikation':next((r[k] for k in ('groesse','rolle','hauptkategorie','unterkategorie') if r[k]),None),'Belegnotiz':r['belegnotiz']} for r in refs],hide_index=True,use_container_width=True)
        else: st.info('Diese Quelle ist derzeit nicht verknüpft.')
        st.divider()
        st.subheader('Quelle bearbeiten')
        st.caption('Änderungen gelten zentral für alle Verknüpfungen dieser Quelle. Bereits freigegebene betroffene Unternehmen werden erneut zur Prüfung vorgemerkt.')
        with st.form(f'quelle_bearbeiten_{sid}_{ss.get("quellen_version",0)}'):
            edited={}
            for f,l in [('url','Quellen-URL *'),('titel','Titel'),('autor','Autor'),('herausgeber','Herausgeber'),('veroeffentlicht_am','Veröffentlichungsdatum'),('abgerufen_am','Abrufdatum * (JJJJ-MM-TT)')]:
                edited[f]=texteingabe(l,value=q.get(f) or '')
            edited['notizen']=st.text_area('Notizen (öffentlich sichtbar)',value=q.get('notizen') or '')
            ok=st.checkbox('Ich möchte die zentrale Quelle für alle Verknüpfungen aktualisieren.')
            if st.form_submit_button('Quellenänderungen speichern',type='primary'):
                if not ok: st.error('Bitte die zentrale Änderung bestätigen.')
                else:
                    try:
                        with connect() as c: betroffen=quelle_bearbeiten(c,sid,edited)
                        ss['review_reset_ids']=betroffen
                        ss['quellen_version']=ss.get('quellen_version',0)+1
                        ss.flash=f'Quelle gespeichert. {len(betroffen)} Unternehmensfreigabe(n) zurückgesetzt.'
                        st.rerun()
                    except (ValueError,sqlite3.Error) as e: st.error(str(e))

    else: st.info('Keine passenden Quellen vorhanden.')

with uebersicht:
    st.subheader('Unternehmensbestand')
    cols=st.columns(5)
    cols[0].metric('Unternehmen',len(companies))
    for col,(status,label) in zip(cols[1:],statuses.items()):
        col.metric(label,counts[status])
    st.caption(f'Datenbank: {DB.name}')
    st.caption('Die Datenbank ist für das öffentliche Repository vorgesehen. Keine vertraulichen Angaben speichern.')
    st.dataframe([{'ID':x['unternehmen_id'],'Unternehmen':x['name'],'Freigabe':statuses[x['freigabestatus']]} for x in companies],hide_index=True,use_container_width=True)

with klassifikationen:
    st.subheader('Klassifikationen und Definitionen')
    st.caption('Stammdaten ergänzen, bearbeiten und ungenutzte Einträge löschen. Bestehende Unternehmenszuordnungen, Quellen und Freigabestatus bleiben erhalten. Die KI erhält den aktuellen Katalog.')
    if ss.get('klass_meldung'): st.success(ss.pop('klass_meldung'))
    typen={'rollen':('Lieferkettenrollen','rollen_id'),'hauptkategorien':('Hauptkategorien','hauptkategorie_id'),'unterkategorien':('Unterkategorien','unterkategorie_id'),'groessen':('Unternehmensgrößen','groessen_id')}
    klass_art=st.selectbox('Klassifikationsart',list(typen),format_func=lambda x:typen[x][0],key='klass_art')
    titel,idcol=typen[klass_art]
    eintraege={r[idcol]:r for r in cat[klass_art]}
    def klass_label(i):
        if i is None: return 'Neuen Eintrag anlegen'
        r=eintraege[i]
        return (labels['hauptkategorien'].get(r['hauptkategorie_id'],'')+' / ' if klass_art=='unterkategorien' else '')+r['name']
    rows=[{'ID':r[idcol],**({'Hauptkategorie':labels['hauptkategorien'].get(r['hauptkategorie_id'],'')} if klass_art=='unterkategorien' else {}),'Bezeichnung':r['name'],'Definition':r.get('definition'),**({'Beschäftigte ab':r.get('beschaeftigte_min'),'Beschäftigte bis':r.get('beschaeftigte_max')} if klass_art=='groessen' else {})} for r in eintraege.values()]
    if rows: st.dataframe(rows,hide_index=True,use_container_width=True,column_config={'Definition':st.column_config.TextColumn('Definition',width='large')})
    else: st.info('Noch keine Einträge vorhanden.')
    auswahl_key='klass_eintrag_'+klass_art
    if ss.get(auswahl_key) not in eintraege: ss.pop(auswahl_key,None)
    ident=st.selectbox('Eintrag bearbeiten, ergänzen oder löschen',[None]+list(eintraege),format_func=klass_label,key=auswahl_key)
    alt=eintraege.get(ident,{})
    kv=str(ss.get('klass_version',0)); kp=f'klass_{klass_art}_{ident}_{kv}'
    with st.form(kp):
        name=texteingabe('Bezeichnung *',value=alt.get('name',''),key=kp+'_name')
        definition=st.text_area('Definition *',value=alt.get('definition') or '',height=125,key=kp+'_def')
        parent=None; minimum=None; maximum=None
        if klass_art=='unterkategorien':
            opts=list(labels['hauptkategorien'])
            parent=st.selectbox('Zugehörige Hauptkategorie *',opts,index=opts.index(alt['hauptkategorie_id']) if alt.get('hauptkategorie_id') in opts else None,format_func=labels['hauptkategorien'].get,key=kp+'_parent')
            st.caption('Bereits verwendete Unterkategorien können nicht verschoben werden, solange Zuordnungen oder Quellen bestehen.')
        if klass_art=='groessen':
            c1,c2=st.columns(2)
            with c1: minimum=texteingabe('Beschäftigte ab (einschließlich)',value=str(alt['beschaeftigte_min']) if alt.get('beschaeftigte_min') is not None else '',key=kp+'_min')
            with c2: maximum=texteingabe('Beschäftigte bis (einschließlich)',value=str(alt['beschaeftigte_max']) if alt.get('beschaeftigte_max') is not None else '',key=kp+'_max')
            st.caption('Leere Obergrenze = unbegrenzt. Beide leer = nur manuelle Auswahl bei unbekannter oder nicht abgedeckter Beschäftigtenzahl. Bereiche dürfen sich nicht überschneiden; bestehende Unternehmenszuordnungen werden nicht automatisch verändert.')
        speichern_col, loeschen_col=st.columns(2)
        with speichern_col: speichern=st.form_submit_button('Klassifikation speichern',type='primary',use_container_width=True)
        with loeschen_col: loeschen=st.form_submit_button('Klassifikation löschen',disabled=ident is None,use_container_width=True)
        if speichern:
            ss.pop('klass_loeschanfrage',None)
            try:
                # Vor Änderung sichern; bei Validierungsfehler bleibt die DB unverändert.
                sicherung=sichere_datenbank(DB)
                with connect() as c: neu_id=klassifikation_speichern(c,klass_art,ident,name,definition,parent,minimum,maximum)
                ss['klass_version']=int(kv)+1
                ss['klass_meldung']=f'Klassifikation gespeichert (ID {neu_id}). Sicherung: {sicherung.name}'
                st.rerun()
            except (ValueError,OSError,sqlite3.Error,RuntimeError) as e: st.error(str(e))
    if loeschen and ident is not None:
        ss['klass_loeschanfrage']=(klass_art,ident,dict(alt))
    anfrage=ss.get('klass_loeschanfrage')
    if anfrage is not None and anfrage[:2]!=(klass_art,ident):
        ss.pop('klass_loeschanfrage',None); anfrage=None
    if anfrage is not None:
        try:
            with connect() as c: bezuege=klassifikation_verwendungen(c,klass_art,ident)
            if any(bezuege.values()):
                st.warning('Dieser Eintrag wird noch verwendet und kann nicht gelöscht werden. Bitte zuerst die folgenden Verknüpfungen klären.')
                for bezeichnung, verwendungen in bezuege.items():
                    if verwendungen:
                        st.write(f'**{bezeichnung} ({len(verwendungen)})**')
                        st.dataframe(verwendungen,hide_index=True,use_container_width=True)
                if st.button('Schließen',key=kp+'_close_delete'):
                    ss.pop('klass_loeschanfrage',None); st.rerun()
            else:
                st.warning(f'„{alt["name"]}“ endgültig löschen? Vorher wird die Datenbank gesichert. Andere gespeicherte Datensätze bleiben unverändert. Auswahlen und Quellen zu diesem Wert in ungespeicherten Entwürfen werden entfernt.')
                a,b=st.columns(2)
                if a.button('Endgültig löschen',key=kp+'_confirm_delete',type='primary',use_container_width=True):
                    sicherung=klassifikation_loeschen(klass_art,ident,DB,erwartet=anfrage[2])
                    # Alte ungespeicherte Auswahlen und KI-Quellenvorschläge nicht wiederverwenden.
                    ss['klass_entwurf_bereinigen']=(klass_art,ident)
                    ss.pop('klass_loeschanfrage',None)
                    ss['klass_version']=int(kv)+1
                    ss['klass_meldung']=f'„{alt["name"]}“ gelöscht. Sicherung: {sicherung.name}'
                    st.rerun()
                if b.button('Abbrechen',key=kp+'_cancel_delete',use_container_width=True):
                    ss.pop('klass_loeschanfrage',None); st.rerun()
        except (ValueError,OSError,sqlite3.Error,RuntimeError) as e: st.error(str(e))
    st.caption('Bei geänderten Definitionen betroffene Unternehmenszuordnungen fachlich überprüfen.')


# Lokale Git-Veröffentlichung; Netzwerkzugriffe nur nach Knopfdruck.
from veroeffentlichung import LokalesGit, GitFehler, sichere_datenbank, git_vorschau, ROOT

from github_auth import lade_token, speichere_token, loesche_token, pruefe_token

# Gemeinsame, pro Repository getrennte Authentifizierung für Einstellungen und Veröffentlichung.
git=None; info=None; git_fehler=None; auth={'token':'','dauerhaft':False}; token_ziel_ok=False
try:
    git=LokalesGit(); info=git.info()
except (GitFehler, OSError, ValueError) as e:
    git_fehler=str(e)
with github:
    st.subheader('GitHub-Einstellungen')
    if not info:
        st.warning(git_fehler or 'Lokales Git-Repository nicht gefunden.')
    else:
        repo=info['repository']; repo_key=repo.lower()
        st.write('**Repository:** '+repo+' · **Branch:** '+info['branch'])
        gespeicherte=ss.setdefault('github_auth_einstellungen',{})
        try:
            LokalesGit(token_repository=repo)._token_ziel()
            token_ziel_ok=True
        except (RuntimeError, ValueError, OSError) as e:
            st.warning(str(e))
        if repo_key not in gespeicherte:
            try:
                vorhandener_token=lade_token(repo)
                if vorhandener_token: vorhandener_token=pruefe_token(vorhandener_token)
            except (RuntimeError, ValueError) as e:
                st.warning(str(e)+' Token bei Bedarf neu eingeben.')
                vorhandener_token=''
            gespeicherte[repo_key]={'token':vorhandener_token,'dauerhaft':bool(vorhandener_token)}
        auth=gespeicherte[repo_key]
        version=ss.get('github_auth_version',0)
        prefix='github_auth_'+repo_key+'_'+str(version)
        st.caption('GitHub-Token: '+('Hinterlegt (Windows)' if auth['dauerhaft'] else 'Hinterlegt (Sitzung)') if auth['token'] else 'GitHub-Token: Nicht hinterlegt')
        eingetragener_token=st.text_input('GitHub Personal Access Token',type='password',autocomplete='new-password',key=prefix+'_pat',placeholder='github_pat_…',help='Leer lassen, um den bereits aktiven Token beizubehalten.')
        dauerhaft=st.checkbox('Token im Windows-Anmeldeinformationsspeicher speichern',value=auth['dauerhaft'] or (not auth['token'] and os.name=='nt'),disabled=os.name!='nt',key=prefix+'_dauerhaft')
        st.caption('Ohne Häkchen bleibt der Token nur für diese Streamlit-Sitzung aktiv. Kein Schlüssel wird in Git, Datenbank oder Konfigurationsdateien geschrieben.')
        st.link_button('GitHub-Token erstellen','https://github.com/settings/personal-access-tokens/new')
        st.caption('Fine-grained Token: Zugriff nur auf dieses Repository; Contents: Read and write. Actions-Berechtigung ist für den Push-Auslöser nicht erforderlich.')
        speichern_col, loeschen_col=st.columns(2)
        if speichern_col.button('Token speichern',type='primary',key=prefix+'_save',use_container_width=True,disabled=not (token_ziel_ok and (eingetragener_token.strip() or auth['token']))):
            try:
                token=pruefe_token(eingetragener_token or auth['token'])
                LokalesGit(token=token,token_repository=repo)._token_ziel()
                if dauerhaft: speichere_token(repo,token)
                elif auth['dauerhaft']: loesche_token(repo)
                gespeicherte[repo_key]={'token':token,'dauerhaft':bool(dauerhaft)}
                ss['github_auth_version']=version+1
                ss['github_auth_meldung']='GitHub-Token gespeichert.'
                st.rerun()
            except (RuntimeError, ValueError, OSError) as e: st.error(str(e))
        if loeschen_col.button('Token löschen',key=prefix+'_delete',use_container_width=True,disabled=not auth['token']):
            try:
                loesche_token(repo)
                gespeicherte[repo_key]={'token':'','dauerhaft':False}
                ss['github_auth_version']=version+1
                ss['github_auth_meldung']='GitHub-Token entfernt.'
                st.rerun()
            except RuntimeError as e: st.error(str(e))
        if ss.get('github_auth_meldung'): st.success(ss.pop('github_auth_meldung'))
        git=LokalesGit(token=auth['token'],token_repository=repo)
        if st.button('Verbindung überprüfen (Push-Trockenlauf)',key='github_connection_test',disabled=not (token_ziel_ok and auth['token'])):
            try:
                with st.spinner('GitHub-Verbindung prüfen …'): git.verbindung_pruefen()
                st.success('Push-Trockenlauf erfolgreich. Keine Remote-Daten geändert. Branch-Schutz und serverseitige Regeln können einen echten Push dennoch verhindern.')
            except (RuntimeError, ValueError, OSError) as e: st.error(str(e))
        st.caption('Bei einem öffentlichen Repository ist ein reiner Lesezugriff kein Nachweis der Schreibberechtigung. Der Trockenlauf prüft den Push-Weg ohne tatsächlichen Push.')

git_auth_bereit=bool(token_ziel_ok and auth['token'])
with veroeffentlichung:
    st.subheader('Unternehmenskarte veröffentlichen')
    st.caption('Nur freigegebene Standorte mit gültigen Koordinaten erscheinen auf der Karte. Nicht gespeicherte Eingaben bleiben unberücksichtigt.')
    if info:
        st.caption(f"Repository: {info['repository']} · Branch: {info['branch']} · Commit: {info['head'][:12]}")
        if not git_auth_bereit: st.warning('GitHub-Token unter Systemverwaltung → GitHub hinterlegen.')
        if info['branch']!='main': st.warning('Veröffentlichung nur auf main möglich.')
    else: st.warning((git_fehler or '')+' Anwendung im geklonten Repository starten.')
    bereit=bool(info and info['branch']=='main')
    # Nachricht und beide Hauptaktionen sind von Beginn an sichtbar.
    vorbereiten_col,nachricht_col,push_col=st.columns([1,2,1],vertical_alignment='bottom')
    with nachricht_col:
        nachricht=texteingabe('Commit-Nachricht',value='Unternehmenskarte aktualisieren',max_chars=200,key='git_message')
    if vorbereiten_col.button('Export vorbereiten',key='git_prepare',use_container_width=True,disabled=not bereit):
        ss.pop('git_vorbereitung',None); ss.pop('git_ergebnis',None)
        try:
            with st.spinner('Exportvorschau erzeugen …'):
                stand=git_vorschau(DB)
                ss['git_vorbereitung']={'info':info,'stand':stand,'version':time.time_ns()}
        except (RuntimeError, ValueError, OSError, sqlite3.Error) as e: st.error(str(e))
    vorr=ss.get('git_vorbereitung')
    gueltig=bool(vorr and bereit and vorr['info']['repository']==info['repository'] and vorr['info']['branch']==info['branch'])
    stand=vorr['stand'] if gueltig else None
    # Nur eine Bestätigung für den vorbereiteten Stand; ein Push-Versuch ist wiederholbar.
    ok=st.checkbox('Datenstand abgeglichen. Die vollständige Datenbank darf ins Repository übertragen werden.',key='git_confirm_'+str(vorr['version'] if gueltig else 'leer'),disabled=not gueltig)
    if push_col.button('Commit & Push',type='primary',key='git_publish',use_container_width=True,disabled=not (gueltig and git_auth_bereit and ok and stand['standorte'] and nachricht.strip())):
        try:
            with st.spinner('GitHub-Stand prüfen, sichern, committen und pushen …'):
                ergebnis=git.veroeffentlichen(stand,nachricht,vorr['info'])
            ss['git_ergebnis']=ergebnis
            ss.pop('git_vorbereitung',None)
            st.rerun()
        except (RuntimeError, ValueError, OSError, sqlite3.Error) as e: st.error(str(e))
    st.caption('Bei einem fehlgeschlagenen Push erneut denselben Knopf nutzen. Ein passender vorhandener Datenbank-Commit wird ohne neuen Commit übertragen.')
    st.caption('Bei einem öffentlichen Repository ist auch die ungefilterte Datenbank einsehbar. Keine vertraulichen Angaben speichern.')
    if stand is not None:
        st.caption('Export vorbereitet: '+stand['zeit'])
        a,b,c=st.columns(3)
        a.metric('Freigegebene Unternehmen',stand['status'].get('freigegeben',0))
        b.metric('Kartierbare Unternehmen',stand['kartierte_unternehmen'])
        c.metric('Standorte im Export',stand['standorte'])
        if not stand['standorte']: st.warning('Keine kartierbaren freigegebenen Standorte. Veröffentlichung gesperrt.')
        with st.expander('Exportdetails und GeoJSON'):
            if stand['standorte']:
                st.dataframe([{'Unternehmen':f['properties']['name'],'Standort':f['properties']['ort'],'Breitengrad':f['geometry']['coordinates'][1],'Längengrad':f['geometry']['coordinates'][0]} for f in json.loads(stand['geojson'])['features']],hide_index=True,use_container_width=True)
            st.download_button('GeoJSON-Vorschau herunterladen',stand['geojson'],'unternehmen.geojson','application/geo+json',key='git_preview_'+str(vorr['version']))
    else:
        st.caption(f"{counts['freigegeben']} freigegebene von {len(companies)} Unternehmen. Zuerst Export vorbereiten.")
    ergebnis=ss.get('git_ergebnis')
    if ergebnis and info and ergebnis['repository']==info['repository']:
        if ergebnis['kein_commit']: st.info('Keine Datenbankänderung vorhanden. Kein neuer Commit; für erneuten Export GitHub Actions manuell starten.')
        else:
            st.success('Datenbank erfolgreich übertragen. GitHub Actions veröffentlicht die Karte separat.')
            st.markdown(f"[Commit {ergebnis['commit'][:12]}](https://github.com/{info['repository']}/commit/{ergebnis['commit']}) · Sicherung: {ergebnis['sicherung']}")
    if info:
        besitzer,repo_name=info['repository'].split('/')
        st.markdown(f"[GitHub Actions](https://github.com/{info['repository']}/actions) · [Veröffentlichte GeoJSON-Datei](https://{besitzer}.github.io/{repo_name}/unternehmen.geojson)")
        with st.expander('Git-Status und Hinweise'):
            try:
                offen=git.ausstehende_commits()
                if offen is not None: st.write(f"Lokal bekannter Stand: {offen['voraus']} nicht übertragene / {offen['hinter']} fehlende Commits. Vor Push wird der aktuelle Stand geprüft.")
            except (RuntimeError, ValueError, OSError) as e: st.warning(str(e))
            st.caption('Nur die Datenbank wird committet. Kein erzwungener Push, keine automatische Konfliktlösung. GitHub Desktop muss nicht geöffnet sein. GitHub Actions und uMap benötigen unter Umständen Zeit für die Aktualisierung.')

with datensicherung:
    st.subheader('Datensicherung')
    st.write('Erstellt eine vollständige, konsistente SQLite-Sicherung einschließlich aller Unternehmen, Standorte, Klassifikationen, Quellen und Freigabestatus.')
    st.caption('Neue Sicherungen bleiben lokal in 01_Database/backups/ und werden nicht auf GitHub hochgeladen. Nicht gespeicherte Formulareingaben sind nicht Teil der Sicherung.')
    st.caption(f'Speicherort: {backup_ordner(DB)}')
    if st.button('Datenbank sichern',type='primary',key='backup_create'):
        try:
            with st.spinner('Datenbank sichern und Integrität prüfen …'):
                pfad=sichere_datenbank(DB)
            st.success('Sicherung erfolgreich erstellt: '+pfad.name)
        except (OSError,ValueError,sqlite3.Error) as e: st.error(f'Sicherung fehlgeschlagen: {e}')
    st.divider()
    st.subheader('Vorhandene Sicherungen')
    # Frühere Sicherungen bleiben am bisherigen Ort, werden aber weiterhin angezeigt.
    dateien=sorted([p for ordner in (backup_ordner(DB),ROOT/'backups') for p in ordner.glob('*.db') if p.is_file()],key=lambda p:p.stat().st_mtime,reverse=True)
    if dateien:
        st.dataframe([{'Datei':p.name,'Ordner':str(p.parent.relative_to(ROOT)),'Erstellt/geändert':time.strftime('%d.%m.%Y %H:%M:%S',time.localtime(p.stat().st_mtime)),'Größe (KiB)':round(p.stat().st_size/1024,1)} for p in dateien],hide_index=True,use_container_width=True)
        gewaehlt=st.selectbox('Sicherung zum Herunterladen auswählen',dateien,format_func=lambda p:str(p.relative_to(ROOT)),key='backup_select')
        try:
            st.download_button('Sicherung herunterladen',gewaehlt.read_bytes(),gewaehlt.name,'application/octet-stream',key='backup_download')
        except OSError as e: st.error(f'Sicherung nicht lesbar: {e}')
    else: st.info('Noch keine Sicherungen vorhanden.')
    st.caption('Wiederherstellung: Anwendung und DB Browser schließen, aktuelle Datenbank separat sichern, gewünschte Sicherung nach 01_Database kopieren und in unternehmen_automobilbranche.db umbenennen. Keine automatische Wiederherstellung in der Oberfläche.')
