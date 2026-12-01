/* Tennis-Schiri contact form: CSRF token from the same webspace; no external service. */
(()=>{
 'use strict';
 const form=document.querySelector('[data-contact-form]');
 if(!form)return;
 const token=form.querySelector('input[name="csrf"]');
 const submit=form.querySelector('button[type="submit"]');
 const notice=document.getElementById('contact-form-status');
 if(!token || !submit || !notice)return;
 const setStatus=(message,type='info')=>{
   notice.textContent=message;
   notice.dataset.state=type;
 };
 const fallback='Das Formular ist gerade nicht verfügbar. Bitte nutze alternativ mw@tennis-schiri.de.';
 const ready=async()=>{
   try{
     const response=await fetch('../kontakt.php?token=1',{credentials:'same-origin',cache:'no-store',headers:{Accept:'application/json'}});
     const data=await response.json();
     if(!response.ok || !data.ok || !/^[a-f0-9]{64}$/.test(data.token))throw Error('token unavailable');
     token.value=data.token;
     submit.disabled=false;
     setStatus('Alle mit * gekennzeichneten Felder sind Pflichtfelder.');
   }catch(_err){
     submit.disabled=true;
     setStatus(fallback,'error');
   }
 };
 form.addEventListener('submit',async event=>{
   event.preventDefault();
   if(submit.disabled || !form.reportValidity())return;
   submit.disabled=true;
   form.setAttribute('aria-busy','true');
   setStatus('Deine Nachricht wird gesendet …');
   try{
     const response=await fetch(form.action,{
       method:'POST',
       credentials:'same-origin',
       cache:'no-store',
       headers:{Accept:'application/json'},
       body:new FormData(form)
     });
     const result=await response.json();
     if(!response.ok || !result.ok){
       if(response.status===403){
         await ready();
         if(!submit.disabled)setStatus('Die Sitzung wurde erneuert. Bitte sende deine Nachricht erneut.');
         return;
       }
       setStatus(result.message || fallback,'error');
       submit.disabled=false;
       return;
     }
     form.reset();
     token.value='';
     form.hidden=true;
     setStatus(result.message || 'Die Nachricht wurde zum Versand angenommen.','success');
     notice.focus();
   }catch(_err){
     setStatus(fallback,'error');
     submit.disabled=false;
   }finally{
     form.removeAttribute('aria-busy');
   }
 });
 ready();
})();
