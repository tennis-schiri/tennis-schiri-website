<?php
declare(strict_types=1);
/* Helpers for the public contact form; the endpoint controls all delivery. */
if (!defined('TS_CONTACT_MAIL')) { http_response_code(403); exit; }

function contactField(mixed $value, int $maxBytes): string {
 if (!is_string($value) || strlen($value) > $maxBytes) return '';
 return trim($value);
}
function contactValidName(string $name): bool {
 return strlen($name) >= 2 && strlen($name) <= 120 && !preg_match('/[\x00-\x1F\x7F]/', $name);
}
function contactValidSubject(string $subject): bool {
 return strlen($subject) >= 3 && strlen($subject) <= 150 && !preg_match('/[\x00-\x1F\x7F]/', $subject);
}
function contactValidEmail(string $email): bool {
 return strlen($email) <= 254
  && !preg_match('/[\r\n\x00]/', $email)
  && filter_var($email, FILTER_VALIDATE_EMAIL) !== false;
}
function contactValidMessage(string $message): bool {
 return strlen($message) >= 15 && strlen($message) <= 6000
  && !preg_match('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/', $message);
}
/** From remains local; user input is never used in envelope sender or headers except a validated Reply-To. */
function contactMailContent(string $name, string $email, string $subject, string $message): array {
 $text = "Neue Kontaktanfrage über tennis-schiri.de\n\n"
    . "Name: ".$name."\n"
    . "E-Mail: ".$email."\n"
    . "Betreff: ".$subject."\n\n"
    . "Nachricht:\n".str_replace(["\r\n","\r"],"\n",$message)."\n\n"
    . "— Automatisch weitergeleitet vom Kontaktformular.\n";
 $encodedSubject='=?UTF-8?B?'.base64_encode('Kontaktanfrage: '.$subject).'?=';
 $headers=[
   'From: Tennis-Schiri Kontakt <mw@tennis-schiri.de>',
   'Reply-To: '.$email,
   'MIME-Version: 1.0',
   'Content-Type: text/plain; charset=UTF-8',
   'X-Auto-Response-Suppress: All'
 ];
 return [$encodedSubject,$text,implode("\r\n",$headers)];
}
