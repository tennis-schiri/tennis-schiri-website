#!/usr/bin/env python3
"""Contact page: accessible form, working backend references and no external processor."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
html=(root/"public/kontakt/index.html").read_text(encoding="utf-8")
js=(root/"public/assets/contact-form.js").read_text(encoding="utf-8")
css=(root/"public/assets/contact-form.css").read_text(encoding="utf-8")
php=(root/"public/kontakt.php").read_text(encoding="utf-8")
privacy=(root/"public/datenschutz/index.html").read_text(encoding="utf-8")
assert 'method="post" data-contact-form' in html
assert 'action="../kontakt.php"' in html
for field in ('csrf','name','email','subject','message','privacy','website'):
 assert f'name="{field}"' in html, f"Formfield missing: {field}"
for marker in ('type="email"','required','id="contact-form-status"','role="status"','aria-live="polite"','mw@tennis-schiri.de'):
 assert marker in html, f"Accessibility/fallback: {marker}"
assert 'contact-form.js?v=1' in html and 'contact-form.css?v=1' in html
assert 'fetch(' in js and 'credentials:\'same-origin\'' in js
assert 'contact.php?token=1' in js and 'submit.disabled=false' in js
assert 'contactForm' not in js or 'querySelector' in js
assert '.ts-contact-layout' in css and '@media(max-width:560px)' in css
for check in ('hash_equals(', "session_set_cookie_params(", "'samesite'=>'Strict'", "contactValidEmail(", "contactValidMessage(", "mail('mw@tennis-schiri.de'", "if(!empty($_POST['website']))", "contactOriginAllowed()"):
 assert check in php, f"Backend protection missing: {check}"
assert 'ts_contact_session' in privacy and 'Kontaktformular:' in privacy
assert 'extern' in html.lower()
print("Kontaktseite: Formular, Responsiveness, PHP-Schutz, Datenschutz und Fallback geprüft.")
