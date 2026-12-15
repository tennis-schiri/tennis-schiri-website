/* Detailseite: liest alle Angaben direkt aus der bestehenden Turnierliste.
   Es wird kein zweiter Turnierkatalog benötigt. */
(function(){
 'use strict';
 const $=id=>document.getElementById(id);
 const MONTHS={'januar':1,'februar':2,'märz':3,'maerz':3,'april':4,'mai':5,'juni':6,'juli':7,'august':8,'september':9,'oktober':10,'november':11,'dezember':12};
 const VALUE=el=>el?.textContent?.trim()||'';
 const newEl=(tag,text,className)=>{
  const el=document.createElement(tag);
  if(text!==undefined)el.textContent=text;
  if(className)el.className=className;
  return el;
 };
 function parseDate(label){
  const year=label.match(/\b(20\d{2})\b/);
  const matches=Array.from(label.matchAll(/(\d{1,2})\.\s+([a-zA-ZäöüÄÖÜß]+)/g));
  if(!year||!matches.length)return null;
  const parsed=matches.map(m=>{
   const month=MONTHS[m[2].toLocaleLowerCase('de-DE')];
   if(!month)return null;
   const day=Number(m[1]);
   const date=new Date(Date.UTC(Number(year[1]),month-1,day,12));
   if(date.getUTCDate()!==day||date.getUTCMonth()!==month-1)return null;
   return date.toISOString().slice(0,10);
  });
  if(parsed.some(x=>!x))return null;
  return {start:parsed[0],end:parsed[parsed.length-1],label};
 }
 function nextDay(date){
  const d=new Date(date+'T12:00:00Z');
  d.setUTCDate(d.getUTCDate()+1);
  return d.toISOString().slice(0,10);
 }
 function compact(date){return date.replaceAll('-','');}
 function safeIcs(value){return String(value).replace(/\\/g,'\\\\').replace(/\r?\n/g,'\\n').replace(/,/g,'\\,').replace(/;/g,'\\;');}
 function mapsUrl(address){return 'https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(address);}
 function officialLogo(venue,location){
  const label=venue+' '+location;
  if(/ahlbeck/i.test(label))return {src:'../assets/venues/tc-blau-weiss-ahlbeck.png',alt:'Original-Logo TC Blau-Weiß Ahlbeck'};
  if(/neuenhagen|ntc\s*93/i.test(label))return {src:'../assets/venues/ntc-93.png',alt:'Original-Logo Neuenhagener Tennisclub 93'};
  if(/rotation|friedrichsfelde/i.test(label))return {src:'../assets/venues/tc-rotation-friedrichsfelde.jpg',alt:'Vereinslogo TC Rotation Friedrichsfelde'};
  if(/bad saarow|sunball/i.test(label))return {src:'../assets/partner/sunball-tenniscenter.png',alt:'SUNBALL Tennis Center Bad Saarow'};
  return null;
 }
 function installBackLink(id){
  const link=$('event-back');
  if(!link)return;
  // Direct visitors land at the selected event in the overview.
  link.href='./#'+encodeURIComponent(id);
  let origin=null;
  try{if(document.referrer)origin=new URL(document.referrer);}catch(_){}
  if(origin?.origin===location.origin &&
     origin.pathname!==location.pathname){
    link.addEventListener('click',event=>{
      event.preventDefault();
      history.back();
    });
  }
 }
 function competitionEntry(item){
  const raw=String(item.name||'').trim();
  const grade=raw.match(/\((([ASJ])\s*-?\s*\d+)\)$/i)?.[1]?.replace(/\s|-/g,'')||'';
  const base=raw.replace(/\s*\((?:[ASJ]\s*-?\s*\d+|-)\)$/i,'').replace(/\s*\(LK\s+[^)]*\)$/i,'').trim();
  const type=item.type||(/\b(?:Doppel|Mixed)\b/i.test(base)?'teams':'singles');
  let label=base.replace(/\b(?:Einzel|Doppel)\b/gi,'').replace(/\s+/g,' ').trim();
  label=label.replace(/^U\s*(\d+)\s+(männlich|weiblich)$/i,(_,age,sex)=>(sex.toLowerCase()==='weiblich'?'Mädchen':'Jungen')+' U'+age)
             .replace(/^(Mädchen|Jungen)\s+U\s*(\d+)$/i,(_,sex,age)=>sex+' U'+age);
  if(!label)return null;
  const key=type+':'+label.toLocaleLowerCase('de-DE');
  const group=type==='teams'?'teams':/^(?:Damen|Mädchen|Juniorinnen)\b/i.test(label)?'women':/^(?:Herren|Jungen|Junioren)\b/i.test(label)?'men':'other';
  return {key,label,type,group,grade,lk:item.lk||'',count:null};
 }
 function catalogueCompetitions(details){
  const text=details.find(([name])=>name==='Konkurrenzen')?.[1]||'';
  if(!text||/^Noch nicht/i.test(text))return [];
  const items=[];
  for(const segment of text.split(/\s+·\s+/)){
   const prefix=segment.match(/^(Einzel|Doppel|Mixed):\s*(.+)$/i);
   if(prefix){
    for(const raw of prefix[2].split(/,\s*/)){
     const youth=raw.match(/^(U\s*\d+)\s+männlich\/weiblich$/i);
     for(const name of youth?[youth[1]+' männlich',youth[1]+' weiblich']:[raw]){
      items.push({name,type:prefix[1].toLowerCase()==='einzel'?'singles':'teams'});
     }
    }
   }else if(/^(?:Damen|Herren|Mixed|Senioren Mixed|Jungen|Mädchen|U\d+)\b/i.test(segment)){
    items.push({name:segment});
   }
  }
  return items;
 }
 function renderCompetitions(official,registrations,details,isLK){
  const panel=$('event-competitions-panel'),host=$('event-competitions-groups');
  if(!panel||!host)return false;
  const published=official?.competitions?.filter(c=>c&&typeof c.name==='string')||[];
  const counts=registrations?.status!=='unavailable'&&Array.isArray(registrations?.competitions)?registrations.competitions:[];
  const entries=new Map();
  for(const c of published.length?published:catalogueCompetitions(details)){
   const item=competitionEntry(c);
   if(item&&!entries.has(item.key))entries.set(item.key,item);
  }
  for(const c of counts){
   const item=competitionEntry(c);
   if(!item)continue;
   if(!entries.has(item.key))entries.set(item.key,item);
   entries.get(item.key).count=c;
  }
  host.replaceChildren();
  const note=$('event-registration-counts');
  if(!entries.size){
   host.append(newEl('p','Die Altersklassen sind noch nicht veröffentlicht.','tourney-competition-empty'));
   $('event-competitions-count').textContent='Noch offen';
  }else{
   const all=[...entries.values()];
   const groups=[
    [all.some(x=>x.group==='women'&&/^Mädchen|^Juniorinnen/i.test(x.label))?'Damen & Juniorinnen · Einzel':'Damen · Einzel','women'],
    [all.some(x=>x.group==='men'&&/^Jungen|^Junioren/i.test(x.label))?'Herren & Junioren · Einzel':'Herren · Einzel','men'],
    ['Doppel & Mixed','teams'],['Weitere Konkurrenzen','other']];
   for(const [heading,group] of groups){
    const members=all.filter(x=>x.group===group);
    if(!members.length)continue;
    const section=newEl('section',undefined,'tourney-competition-group');
    const title=newEl('h3',heading),list=newEl('ul');
    for(const entry of members){
     const item=newEl('li');
     const label=newEl('span',entry.label,'tourney-competition-name');
     if(entry.type==='teams'&&!/Mixed/i.test(entry.label))label.append(document.createTextNode(' Doppel'));
     const badges=newEl('span',undefined,'tourney-competition-badges');
     if(entry.grade)badges.append(newEl('span',entry.grade,'tourney-competition-grade'));
     if(entry.lk&&new Set(published.map(x=>x.lk).filter(Boolean)).size>1)badges.append(newEl('span','LK '+entry.lk,'tourney-competition-grade'));
     if(entry.count){
      const c=entry.count;
      const confirmed=Number.isSafeInteger(c.confirmed)?c.confirmed:null;
      const pending=Number.isSafeInteger(c.pending)?c.pending:0;
      const count=newEl('span',String(c.count)+(entry.type==='teams'?' Team'+(c.count===1?'':'s'):' Meld.'),'tourney-competition-count');
      if(confirmed!==null)count.title=confirmed+' bestätigt'+(pending?' · '+pending+' offen':'');
      if(c.count===0){
       count.classList.add('is-zero');
       count.title='Keine Meldungen';
      }else if(isLK){
       if(confirmed===null&&c.count>=3){
        count.classList.add('is-unverified');
        count.title='Zulassungen nicht ausgewiesen';
       }else{
        const playable=confirmed!==null&&confirmed>=3;
        count.classList.add(playable?'is-playable':'is-not-playable');
        count.title+=(count.title?' · ':'')+(playable?'Spielbar':'Noch nicht spielbar')+
         (confirmed===null?' (weniger als 3 Meldungen)':' (mind. 3 bestätigt)');
       }
      }
      if(count.title)count.setAttribute('aria-label',count.textContent+', '+count.title);
      badges.append(count);
     }else{
      const missing=newEl('span','–','tourney-competition-count is-unknown');
      missing.title='Meldestand nicht verfügbar';missing.setAttribute('aria-label',missing.title);
      badges.append(missing);
     }
     item.append(label,badges);list.append(item);
    }
    section.append(title,list);host.append(section);
   }
   $('event-competitions-count').textContent=all.length+' Konkurrenz'+(all.length===1?'':'en');
  }
  const source=window.TSNuLiga?.validSource(official?.source_url);
  if(source){const a=$('event-competitions-source');a.href=source;a.hidden=false;}
  if(note){
   const pieces=[];
   const manual=registrations?.capture==='manual';
   if(counts.length){
    const kinds=new Set(counts.map(c=>c.type));
    if(kinds.has('singles'))pieces.push(registrations.singles+' Einzelmeldungen');
    if(kinds.has('teams'))pieces.push(registrations.teams+' Teams');
    const checked=Date.parse(registrations.checked_at);
    if(Number.isFinite(checked)){
     const stale=registrations.status==='stale'||Date.now()-checked>36*60*60*1000;
     pieces.push((stale?(manual?'Letzter Meldestand: ':'Letzter erfolgreicher Abruf: '):'Stand: ')+new Intl.DateTimeFormat('de-DE',{timeZone:'Europe/Berlin',dateStyle:'short',timeStyle:'short'}).format(new Date(checked))+' Uhr');
    }
    pieces.push(manual?'Quelle: manuell aus nuTurnier übernommen; bestätigte Zulassungen nicht ausgewiesen':'Quelle: '+(registrations.source==='nuliga'?'nuLiga (bestätigte und offene Meldungen)':'NK4 Tour'));
   }else pieces.push('Meldestand noch nicht verfügbar');
   note.querySelector('[data-registration-summary]').textContent=pieces.join(' · ');
   const legend=note.querySelector('[data-registration-note]');
   const hasConfirmed=counts.some(c=>Number.isSafeInteger(c.confirmed));
   legend.hidden=!isLK||!counts.length;
   legend.replaceChildren();
   if(!legend.hidden){
    legend.append(newEl('span','Keine Meldungen','tourney-competition-count is-zero'),document.createTextNode(' · '),
      newEl('span','Noch nicht spielbar','tourney-competition-count is-not-playable'));
    if(hasConfirmed)legend.append(document.createTextNode(' · '),
      newEl('span','Spielbar','tourney-competition-count is-playable'),
      document.createTextNode(' ab 3 bestätigten Zulassungen bzw. Paarungen'));
   }
   note.hidden=false;
  }
  panel.hidden=false;
  return true;
 }
 function row(title,value){
  const wrap=document.createElement('div');
  wrap.append(newEl('dt',title),newEl('dd',value));
  $('event-facts').append(wrap);
 }
 function addAction(parent,href,label,light=false,external=false){
  const a=newEl('a',label,light?'tourney-detail-cta-light':'');
  a.href=href;
  if(external){a.target='_blank';a.rel='noopener noreferrer';}
  parent.appendChild(a);return a;
 }
 function renderMap(address){
  const gate=$('event-map-gate');
  const area=$('event-map');
  if(!address){
   gate.replaceChildren(newEl('p','Für diesen Termin liegt noch keine genaue Anschrift vor. Die Karte wird ergänzt, sobald der Veranstaltungsort bestätigt ist.'));
   return;
  }
  addAction($('event-directions'),mapsUrl(address),'Anfahrt mit Google Maps ↗',true,true);
  const loadMap=()=>{
   if(area.querySelector('iframe'))return;
   const iframe=document.createElement('iframe');
   iframe.title='Google-Maps-Karte: '+address;
   iframe.loading='lazy';
   iframe.referrerPolicy='no-referrer-when-downgrade';
   iframe.src='https://maps.google.com/maps?output=embed&q='+encodeURIComponent(address);
   iframe.setAttribute('allowfullscreen','');
   area.replaceChildren(iframe);
  };
  $('event-load-map').addEventListener('click',()=>{
   // Ohne Einwilligung ist ein explizites Einmal-Opt-in erforderlich.
   if(window.TSPrivacy?.requestMap)window.TSPrivacy.requestMap(loadMap);
   else gate.append(newEl('p','Datenschutzeinstellungen nicht geladen. Bitte die Seite aktualisieren.'));
  });
  window.addEventListener('ts:privacy-change',event=>{
   // Bei Widerruf eine bereits geladene externe Karte aus dem DOM entfernen.
   if(event.detail?.maps===false&&area.querySelector('iframe'))area.replaceChildren(gate);
  });
 }
 function installCalendar(event){
  const info=[event.date.label,event.venue,event.address,event.meta.join(' · '),...event.details.map(d=>d[0]+': '+d[1])].filter(Boolean).join('\n');
  const url='https://tennis-schiri.de/turniere/termin.html?id='+encodeURIComponent(event.id);
  const isWorkshop=event.type==='workshop';
  const hasTime=/^\d{2}:\d{2}$/.test(event.time||'');
  const hasEnd=hasTime&&/^\d{2}:\d{2}$/.test(event.endTime||'');
  const stamp=new Date().toISOString().replace(/[-:]/g,'').replace(/\.\d{3}/,'');
  const start=hasTime?
   'DTSTART;TZID=Europe/Berlin:'+compact(event.date.start)+'T'+event.time.replace(':','')+'00':
   'DTSTART;VALUE=DATE:'+compact(event.date.start);
  const end=hasEnd?
   'DTEND;TZID=Europe/Berlin:'+compact(event.date.end)+'T'+event.endTime.replace(':','')+'00':
   hasTime?'':'DTEND;VALUE=DATE:'+compact(nextDay(event.date.end));
  const lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Tennis-Schiri//Turnierkalender//DE','CALSCALE:GREGORIAN','METHOD:PUBLISH','BEGIN:VEVENT','UID:'+event.id+'@tennis-schiri.de','DTSTAMP:'+stamp,start];
  if(end)lines.push(end);
  lines.push('SUMMARY:'+safeIcs(event.title),'LOCATION:'+safeIcs(event.address||event.location),'DESCRIPTION:'+safeIcs(info+'\nAlle Angaben: '+url),'URL:'+url,'END:VEVENT','END:VCALENDAR');
  $('event-download-ics').addEventListener('click',()=>{
   const content=lines.join('\r\n')+'\r\n';
   const object=URL.createObjectURL(new Blob([content],{type:'text/calendar;charset=utf-8'}));
   const link=document.createElement('a');link.href=object;link.download='tennis-schiri-'+event.id+'.ics';
   document.body.appendChild(link);link.click();link.remove();
   setTimeout(()=>URL.revokeObjectURL(object),30000);
  });
  const google=$('event-google-calendar');
  if(hasTime&&!hasEnd){
   $('calendar-note').textContent=isWorkshop?
    'Beginn: '+event.time+' Uhr · Dauer: ca. 2–2,5 Stunden. Die Endzeit ist nicht verbindlich; die .ics-Datei übernimmt nur den Beginn.':
    'Beginn: '+event.time+' Uhr · Endzeit nicht veröffentlicht. Der .ics-Eintrag enthält nur den Beginn.';
   google.hidden=true; // Keine erfundene Endzeit
  }else{
   $('calendar-note').textContent=hasEnd?
    'Beginn: '+event.time+' Uhr · Ende: '+event.endTime+' Uhr (Ortszeit Neuenhagen).':
    'Keine Startzeit veröffentlicht – der Termin wird ganztägig übernommen.';
   const dates=hasEnd?
    compact(event.date.start)+'T'+event.time.replace(':','')+'00/'+compact(event.date.end)+'T'+event.endTime.replace(':','')+'00':
    compact(event.date.start)+'/'+compact(nextDay(event.date.end));
   const fields=new URLSearchParams({
    action:'TEMPLATE',text:event.title,dates,
    details:'Weitere Infos: '+url,
    location:event.address||event.location
   });
   if(hasEnd)fields.set('ctz','Europe/Berlin');
   google.href='https://calendar.google.com/calendar/render?'+fields.toString();
  }
 }
 async function showPublicInfo(id){
  try{
   const r=await fetch('../turnierinfos.php?status=1',{credentials:'omit'});
   if(!r.ok)return;
   const data=await r.json();
   if(Array.isArray(data.published)&&data.published.includes(id)){
    addAction($('event-registration'),'../turnierinfos.php?turnier='+encodeURIComponent(id),'Infos der Turnierleitung ↗',true);
   }
  }catch(_){}
 }
 async function start(){
  const id=new URLSearchParams(location.search).get('id')||'';
  if(!/^[a-z0-9-]{3,100}$/.test(id)){$('event-error').hidden=false;return;}
  try{
   const response=await fetch('./index.html',{credentials:'omit',cache:'no-store'});
   if(!response.ok)throw new Error('Katalog nicht verfügbar');
   const doc=new DOMParser().parseFromString(await response.text(),'text/html');
   if(window.TSNuLiga?.applyToCards)await window.TSNuLiga.applyToCards(doc);
   const card=Array.from(doc.querySelectorAll('#tourney-grid > .tourney-card')).find(c=>c.id===id);
   if(!card)throw new Error('Veranstaltung unbekannt');
   const title=VALUE(card.querySelector('h3'));
   const place=VALUE(card.querySelector('.where'));
   const aria=card.querySelector('.datebox')?.getAttribute('aria-label')||'';
   const date=parseDate(aria);
   if(!title||!date)throw new Error('Datumsangaben fehlen');
   const workshop=card.classList.contains('workshop-event');
   const venueCard=Array.from(doc.querySelectorAll('.venue-card')).find(v=>Array.from(v.querySelectorAll('.venue-event-list a')).some(a=>{const href=a.getAttribute('href')||'';return href==='#'+id||href==='termin.html?id='+id;}));
   const venue=venueCard?VALUE(venueCard.querySelector('h3')):place;
   const address=venueCard?VALUE(venueCard.querySelector('address')):'';
   const meta=Array.from(card.querySelectorAll('.meta-chip')).map(VALUE);
   const details=Array.from(card.querySelectorAll('.tournament-detail')).map(n=>[VALUE(n.querySelector('dt')),VALUE(n.querySelector('dd'))]).filter(pair=>pair[0]&&pair[1]);
   const description=VALUE(card.querySelector('.workshop-event-description,.tournament-data-note'));
   const time=workshop?(place.match(/(\d{1,2}:\d{2})\s*Uhr/)||[])[1]||'':(card.dataset.startTime||'');
   const endTime=workshop?'':(card.dataset.endTime||'');
   const event={id,title,location:place,date,venue,address,meta,details,type:workshop?'workshop':'turnier',time,endTime};
   installBackLink(id);
   if(workshop){
    document.body.classList.add('is-workshop-detail');
    $('event-workshop-spotlight').hidden=false;
    $('event-facts-title').textContent='Alles zum Workshop';
    $('event-my-day')?.closest('.tourney-detail-panel')?.setAttribute('hidden','');
   }
   const official=!workshop&&window.TSNuLiga?.get?await window.TSNuLiga.get(id):null;
   const registrations=!workshop&&window.TSNuLiga?.getRegistration?await window.TSNuLiga.getRegistration(id):null;
   const expanded=!workshop&&renderCompetitions(official,registrations,details,!!card.querySelector('.type-lk'));
   const myDay=$('event-my-day');
   if(myDay)myDay.href='../mein-turniertag/?turnier='+encodeURIComponent(id);
   document.title=title+' | Termine | Tennis-Schiri';
   $('event-name').textContent=title;
   $('event-subtitle').textContent=aria+' · '+venue;
   $('event-type').textContent=workshop?'REGELWORKSHOP · EVENT':'TURNIER · TERMINE';
   $('event-date').textContent=aria+(time?' · '+(endTime?time+'–'+endTime+' Uhr':'Beginn '+time+' Uhr'):'');
   for(const item of meta)$('event-chips').appendChild(newEl('span',item));
   row('Termin',aria);
   if(time)row('Beginn',time+' Uhr');
   if(endTime)row('Ende',endTime+' Uhr');
   row('Veranstaltungsort',venue);
   if(address)row('Anschrift',address);
   for(const pair of details){
    if(expanded&&pair[0]==='Konkurrenzen')continue;
    row(pair[0],pair[1]);
   }
   if(description){$('event-description').textContent=description;$('event-description').hidden=false;}
   $('event-venue').textContent=venue;
   $('event-address').textContent=address||'Anschrift noch nicht veröffentlicht';
   const img=officialLogo(venue,place);
   if(img){
    const image=document.createElement('img');image.src=img.src;image.alt=img.alt;image.loading='lazy';
    $('event-logo').replaceChildren(image);
    $('event-logo').hidden=false;
   }
   const registration=card.querySelector('.tournament-cta');
   if(registration){
    const destination=new URL(registration.getAttribute('href'),new URL('./index.html',location.href)).href;
    const external=destination.startsWith('https://')&&!destination.startsWith(location.origin+'/');
    addAction($('event-registration'),destination,VALUE(registration),false,external);
   }else{
    $('event-registration').appendChild(newEl('span',VALUE(card.querySelector('.tournament-soon'))||'Weitere Informationen folgen','tournament-soon'));
   }
   if(!workshop&&official){
    const source=window.TSNuLiga.validSource(official.source_url);
    if(source)addAction($('event-registration'),source,
      source.includes('tmv.liga.nu')?'Offizielle TMV-Daten ↗':'Offizielle TVBB-Daten ↗',true,true);
   }
   renderMap(address);
   installCalendar(event);
   $('event-content').hidden=false;
   if(!workshop)void showPublicInfo(id);
  }catch(err){
   console.warn('Turnierdetails nicht verfügbar',err);
   $('event-error').hidden=false;
  }
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else void start();
})();
