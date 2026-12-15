#!/usr/bin/env python3
"""Regression check for clickable event cards and the shared event detail page."""
from pathlib import Path
import re

root=Path(__file__).resolve().parents[1]
public=root/"public"
calendar=(public/"turniere"/"index.html").read_text(encoding="utf-8")
home=(public/"index.html").read_text(encoding="utf-8")
detail=(public/"turniere"/"termin.html").read_text(encoding="utf-8")
script=(public/"assets"/"tournament-detail.js").read_text(encoding="utf-8")
css=(public/"assets"/"site.css").read_text(encoding="utf-8")
ids=re.findall(r'<article class="tourney-card[^"]*" id="([^"]+)"[^>]*>',calendar)
if not ids or len(set(ids))!=len(ids):
    raise SystemExit(f"Kalenderliste leer oder mit doppelten IDs: {len(ids)}")
for uid in ids:
    if f'href="termin.html?id={uid}"' not in calendar:
        raise SystemExit("Verlinkung in der Turnierliste fehlt: "+uid)
home_ids=re.findall(r'data-event-id="([^"]+)"',home)
for uid in home_ids:
    if uid not in ids or f'href="turniere/termin.html?id={uid}"' not in home:
        raise SystemExit("Startseitenverlinkung fehlt oder verweist auf alten Termin: "+uid)
for required in ["id=\"event-content\"","id=\"event-map\"","id=\"event-load-map\"","id=\"event-download-ics\"","id=\"event-registration\""]:
    if required not in detail:
        raise SystemExit("Baustein auf der Detailseite fehlt: "+required)
for feature in ["new DOMParser()","'./index.html'","maps.google.com/maps?output=embed","BEGIN:VCALENDAR","DTSTART;TZID=Europe/Berlin","calendar.google.com/calendar/render"]:
    if feature not in script:
        raise SystemExit("Funktion der Detailseite fehlt: "+feature)
if ".tennis-quote-line{border:" not in css:
    raise SystemExit("Dezenter Rahmen um Tenniszitate fehlt")
if "tourney-detail-link:after" not in css:
    raise SystemExit("Klickfläche für Termine fehlt")
extra=(public/"assets"/"tournament-detail.css").read_text(encoding="utf-8")
for marker in ['id="event-back"','id="event-competitions-panel"',
               'id="event-competitions-groups"','id="event-workshop-spotlight"',
               'tourney-workshop-price--members','tourney-workshop-price--guests']:
    if marker not in detail:
        raise SystemExit("Neuer Detailseiten-Baustein fehlt: "+marker)
for name in ["ntc-93.png","tc-blau-weiss-ahlbeck.png","tc-rotation-friedrichsfelde.jpg"]:
    image=public/"assets"/"venues"/name
    if not image.is_file() or image.stat().st_size<1000:
        raise SystemExit("Vereinslogo fehlt oder ist leer: "+name)
    if name not in script:
        raise SystemExit("Logo ist in der Detailseiten-Logik nicht eingebunden: "+name)
for marker in ["history.back()","renderCompetitions(official,registrations,details,","'is-workshop-detail'","'event-workshop-spotlight'"]:
    if marker not in script:
        raise SystemExit("Verhalten der Detailseite fehlt: "+marker)
for marker in [".tourney-workshop-prices",".tourney-workshop-price--members",
               ".tourney-detail-back",".tourney-competitions-groups"]:
    if marker not in extra:
        raise SystemExit("Gestaltung der Detailseite fehlt: "+marker)
print(f"Turnierdetails: {len(ids)} Termine verlinkt; Original-Vereinslogos, Zurück, Workshop-Preise und Konkurrenzen vorhanden.")

# The registration panel belongs to the upper competition overview, not the
# lower details column. Exercise actual rendering with a minimal DOM in Node.
assert detail.index('id="event-competitions-panel"') < detail.index('id="event-registration-counts"') < detail.index('class="tourney-detail-columns"')
assert detail.count('id="event-registration-counts"') == 1
assert ".tourney-competition-count.is-playable" in extra
assert ".tourney-competition-count.is-not-playable" in extra
import subprocess
node_test = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
class Element {
  constructor(tag) {
    this.tag=tag; this.children=[]; this.textContent=''; this.className='';
    this.hidden=true; this.attrs={};
    this.classList={add:(name)=>{this.className+=' '+name;}};
  }
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=children;}
  setAttribute(name,value){this.attrs[name]=value;}
  querySelector(name){return this.selectors?.[name]||null;}
}
const elements=Object.fromEntries(['event-competitions-panel','event-competitions-groups','event-competitions-count','event-competitions-source','event-registration-counts'].map(id=>[id,new Element('div')]));
const note=elements['event-registration-counts'];
note.selectors={'[data-registration-summary]':new Element('p'),'[data-registration-note]':new Element('p')};
const document={getElementById:id=>elements[id],createElement:tag=>new Element(tag),createTextNode:text=>({textContent:text}),readyState:'loading',addEventListener:()=>{}};
const window={TSNuLiga:{validSource:()=>''}};
const source=fs.readFileSync(process.argv[1],'utf8');
const instrumented=source.replace(" if(document.readyState==='loading')", " globalThis.testAPI={competitionEntry,catalogueCompetitions,renderCompetitions};\n if(document.readyState==='loading')");
assert.notEqual(instrumented,source);
new Function('document','window',instrumented)(document,window);
const api=globalThis.testAPI;
const badSaarow=[['Konkurrenzen','Einzel: Herren, Damen, Herren 30, Damen 30, U18 männlich/weiblich, U14 männlich/weiblich · Doppel: Mixed Aktive']];
assert.equal(api.catalogueCompetitions(badSaarow).length,9);
assert.equal(api.competitionEntry({name:'Damen 30 Einzel (S-4)'}).key,api.competitionEntry({name:'Damen 30',type:'singles'}).key);
assert.equal(api.competitionEntry({name:'U14 weiblich',type:'singles'}).label,'Mädchen U14');
const rows=[{name:'Damen',type:'singles',count:3,confirmed:2,pending:1},{name:'Herren',type:'singles',count:3,confirmed:3,pending:0},{name:'Mixed Aktive',type:'teams',count:0,confirmed:0,pending:0}];
const record={status:'current',source:'nuliga',checked_at:new Date().toISOString(),competitions:rows,singles:6,teams:0};
assert.equal(api.renderCompetitions(null,record,badSaarow,true),true);
assert.equal(elements['event-competitions-count'].textContent,'9 Konkurrenzen');
const flatten=e=>[e,...(e.children||[]).flatMap(flatten)];
let badges=flatten(elements['event-competitions-groups']).filter(e=>e.className?.includes('tourney-competition-count'));
assert.equal(badges.filter(e=>e.className.includes('is-playable')).length,1);
assert.equal(badges.filter(e=>e.className.includes('is-not-playable')).length,1);
assert.equal(badges.filter(e=>e.className.includes('is-zero')).length,1);
assert.equal(badges.filter(e=>e.className.includes('is-unknown')).length,6);
assert.match(note.selectors['[data-registration-summary]'].textContent,/6 Einzelmeldungen/);
const manualRows=[{name:'Damen',type:'singles',count:2},{name:'Herren',type:'singles',count:11},{name:'Mixed Aktive',type:'teams',count:0}];
api.renderCompetitions(null,{...record,capture:'manual',competitions:manualRows,singles:13},badSaarow,true);
badges=flatten(elements['event-competitions-groups']).filter(e=>e.className?.includes('tourney-competition-count'));
assert.equal(badges.filter(e=>e.className.includes('is-zero')).length,1);
assert.equal(badges.filter(e=>e.className.includes('is-not-playable')).length,1);
assert.equal(badges.filter(e=>e.className.includes('is-unverified')).length,1);
assert.equal(badges.filter(e=>e.className.includes('is-playable')).length,0);
assert.match(note.selectors['[data-registration-summary]'].textContent,/manuell aus nuTurnier/);
api.renderCompetitions({competitions:[{name:'Damen 30 Einzel (S-4)'},{name:'Damen 30 Doppel (-)'}]},null,[],false);
assert.equal(elements['event-competitions-count'].textContent,'2 Konkurrenzen');
badges=flatten(elements['event-competitions-groups']);
assert.ok(badges.some(e=>e.textContent==='S4'));
assert.equal(badges.filter(e=>e.className?.includes('is-unknown')).length,2);
assert.ok(note.selectors['[data-registration-note]'].hidden);
console.log('Gemeinsame Konkurrenzübersicht: Zuordnung, fehlende Meldungen, LK-Ampel und S4 geprüft.');
"""
subprocess.run(["node","-e",node_test,str(public/"assets/tournament-detail.js")],check=True)
