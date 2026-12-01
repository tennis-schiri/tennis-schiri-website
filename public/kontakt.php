<?php
declare(strict_types=1);
/* Contact form: site-local PHP mail only; no external form provider. */
define('TS_CONTACT_MAIL', true);
require_once __DIR__.'/kontakt-mail-lib.php';

header('Content-Type: application/json; charset=UTF-8');
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');
header('X-Robots-Tag: noindex, nofollow');
header('Cache-Control: no-store');
header('X-Frame-Options: DENY');
header("Content-Security-Policy: default-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'");

function contactJson(int $status, string $message, array $extras=[]): never {
 http_response_code($status);
 echo json_encode(array_merge(['ok'=>$status >= 200 && $status < 300, 'message'=>$message],$extras), JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
 exit;
}
function contactOriginAllowed(): bool {
 $origin=trim((string)($_SERVER['HTTP_ORIGIN'] ?? ''));
 if($origin !== '' && !in_array($origin,['https://tennis-schiri.de','https://www.tennis-schiri.de'],true)) return false;
 $site=(string)($_SERVER['HTTP_SEC_FETCH_SITE'] ?? '');
 if($site !== '' && !in_array($site,['same-origin','none'],true)) return false;
 return true;
}
if (!in_array(strtolower((string)($_SERVER['HTTPS'] ?? '')),['on','1'],true) && (string)($_SERVER['SERVER_PORT'] ?? '') !== '443') {
 // The live website is HTTPS-only; do not allow insecure submissions.
 contactJson(403,'Bitte öffne tennis-schiri.de über HTTPS.');
}
session_name('ts_contact_session');
session_set_cookie_params(['lifetime'=>0,'path'=>'/','secure'=>true,'httponly'=>true,'samesite'=>'Strict']);
ini_set('session.gc_maxlifetime','3600');
if (!session_start()) contactJson(503,'Das Kontaktformular ist vorübergehend nicht verfügbar. Bitte nutze die direkte E-Mail-Adresse.');

$method=(string)($_SERVER['REQUEST_METHOD'] ?? 'GET');
if($method==='GET' && ($_GET['token'] ?? '')==='1'){
 if(!contactOriginAllowed()) contactJson(403,'Ungültiger Seitenaufruf.');
 $_SESSION['contact_csrf']=bin2hex(random_bytes(32));
 $_SESSION['contact_issued']=time();
 contactJson(200,'Formular bereit.',['token'=>$_SESSION['contact_csrf']]);
}
if($method!=='POST') contactJson(405,'Bitte das Formular auf der Kontaktseite verwenden.');
if(!contactOriginAllowed()) contactJson(403,'Ungültige Anfrage. Bitte nutze das Formular auf tennis-schiri.de.');
if((int)($_SERVER['CONTENT_LENGTH'] ?? 0)>16000) contactJson(413,'Die Nachricht ist zu lang.');
if(!is_array($_POST)) contactJson(400,'Ungültige Anfrage.');

$token=is_string($_POST['csrf'] ?? null) ? $_POST['csrf'] : '';
$expected=(string)($_SESSION['contact_csrf'] ?? '');
if($expected==='' || !preg_match('/^[a-f0-9]{64}$/D',$token) || !hash_equals($expected,$token)){
 contactJson(403,'Das Formular ist abgelaufen. Bitte lade die Kontaktseite neu und versuche es erneut.');
}
if(!empty($_POST['website'])) contactJson(200,'Vielen Dank. Deine Nachricht wurde entgegengenommen.');
$now=time();
$issued=(int)($_SESSION['contact_issued'] ?? 0);
if($issued<=0 || $now-$issued<2 || $now-$issued>3600){
 contactJson(422,'Bitte lade das Formular neu und fülle es anschließend aus.');
}
$sent=array_values(array_filter(
 (array)($_SESSION['contact_sends'] ?? []),
 static fn($time): bool => is_int($time) && $time > $now-3600
));
$_SESSION['contact_sends']=$sent;
if(count($sent)>=4 || (count($sent)>0 && $now-end($sent)<45)){
 contactJson(429,'Es wurden bereits mehrere Nachrichten verschickt. Bitte versuche es später erneut oder schreibe direkt per E-Mail.');
}
$name=contactField($_POST['name'] ?? null,120);
$email=contactField($_POST['email'] ?? null,254);
$subject=contactField($_POST['subject'] ?? null,150);
$message=contactField($_POST['message'] ?? null,6000);
if(!contactValidName($name) || !contactValidEmail($email) || !contactValidSubject($subject) || !contactValidMessage($message)){
 contactJson(422,'Bitte prüfe deinen Namen, die E-Mail-Adresse, den Betreff und deine Nachricht (mindestens 15 Zeichen).');
}
if(($_POST['privacy'] ?? '')!=='yes'){
 contactJson(422,'Bitte bestätige, dass du die Datenschutzhinweise zur Kenntnis genommen hast.');
}
[$mailSubject,$body,$headers]=contactMailContent($name,$email,$subject,$message);
$delivered=false;
try{
 $delivered=mail('mw@tennis-schiri.de',$mailSubject,$body,$headers,'-fmw@tennis-schiri.de');
}catch(Throwable $e){
 error_log('Contact form mail transport error: '.$e->getMessage());
}
if(!$delivered){
 error_log('Contact form: local mail transport did not accept submission.');
 contactJson(503,'Die Nachricht konnte gerade nicht versendet werden. Bitte schreibe direkt an mw@tennis-schiri.de.');
}
$_SESSION['contact_sends'][]=$now;
unset($_SESSION['contact_csrf'],$_SESSION['contact_issued']);
contactJson(200,'Danke! Deine Nachricht wurde zum Versand angenommen. Ich melde mich bei dir per E-Mail.');
