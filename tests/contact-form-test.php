<?php
declare(strict_types=1);
define('TS_CONTACT_MAIL',true);
require dirname(__DIR__).'/public/kontakt-mail-lib.php';
function contactAssert(bool $ok,string $description): void {
 if(!$ok){fwrite(STDERR,"Kontaktformular-Test fehlgeschlagen: ".$description."\n");exit(1);}
}
contactAssert(contactValidName('Max Muster'),'normaler Name');
contactAssert(!contactValidName('M'),'zu kurzer Name');
contactAssert(!contactValidName("Max\r\nBcc:spam"),'Header-Injection in Name');
contactAssert(contactValidEmail('spieler@example.com'),'normale E-Mail');
contactAssert(!contactValidEmail("spieler@example.com\r\nBcc:someone@example.com"),'Header-Injection in E-Mail');
contactAssert(!contactValidEmail('invalid-address'),'ungültige E-Mail');
contactAssert(contactValidSubject('Anfrage zur Turnierleitung'),'normaler Betreff');
contactAssert(!contactValidSubject("Betreff\nBcc:test"),'Header-Injection in Betreff');
contactAssert(contactValidMessage("Hallo, ich habe eine Frage zu einem Tennisturnier."),'normale Nachricht');
contactAssert(!contactValidMessage('zu kurz'),'zu kurze Nachricht');
contactAssert(!contactValidMessage(str_repeat('a',6001)),'zu lange Nachricht');
contactAssert(contactField(['array'],120)==='','Array-Postwert zurückweisen');
contactAssert(contactField(str_repeat('a',121),120)==='','zu langen Formwert zurückweisen');
[$subject,$body,$headers]=contactMailContent('Max Muster','spieler@example.com','Regelworkshop',"Hallo!\r\nTestnachricht zur Anmeldung.");
contactAssert(str_contains($subject,'=?UTF-8?B?'),'UTF-8-Betreff codiert');
contactAssert(str_contains($body,"Name: Max Muster\n"),'Name im Mailtext');
contactAssert(str_contains($body,"Hallo!\nTestnachricht"),'Zeilenenden normalisiert');
contactAssert(str_contains($headers,'From: Tennis-Schiri Kontakt <mw@tennis-schiri.de>'),'fester Absender');
contactAssert(str_contains($headers,'Reply-To: spieler@example.com'),'Antwortadresse');
contactAssert(!str_contains($headers,'Bcc:'),'keine Bcc-Header');
print("Kontaktformular: Validierung, Header-Sicherheit und Mailaufbau geprüft.\n");
