<?php
// SPDX-License-Identifier: Apache-2.0
// The shared approval page's mailboxes. A box's mailbox id (32 hex) is in its links. Approvals are signed, so a
// mailbox needs no password: it only holds them until the box collects them, and drops anything older than a day.
// It never overwrites, caps sizes and counts, and keeps nothing about anyone beyond the tokens themselves.
//   POST inbox.php?m=<id>            body: derpy-approval:...   -> kept for the box
//   POST inbox.php?m=<id>&enroll=1   body: {"owner","cred","pub"} -> a pairing, kept for the box (first one only)
//   GET  inbox.php?m=<id>&list=1     -> names waiting, oldest first
//   GET  inbox.php?m=<id>&get=<name> -> one item
header('Content-Type: text/plain; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
const KEEP_SECONDS = 86400;

function out($code, $text) { http_response_code($code); echo $text; exit; }

$m = isset($_GET['m']) ? $_GET['m'] : '';
if (!preg_match('/^[0-9a-f]{32}$/', $m)) out(400, 'bad mailbox');
$root = __DIR__ . '/data';
if (!is_dir($root)) { mkdir($root, 0700, true); file_put_contents($root . '/.htaccess', "Require all denied\n"); }
$dir = $root . '/' . $m;
if (!is_dir($dir)) mkdir($dir, 0700, true);
foreach (glob($dir . '/*') as $f) if (filemtime($f) < time() - KEEP_SECONDS) @unlink($f);   // a day at most

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
  $body = file_get_contents('php://input', false, null, 0, 8193);
  if ($body === false || strlen($body) > 8192) out(413, 'too large');
  if (isset($_GET['enroll'])) {
    $e = json_decode($body, true);
    if (!is_array($e) || !isset($e['owner'], $e['cred'], $e['pub']) || count($e) !== 3) out(400, 'not a pairing');
    $name = 'pair-' . hash('sha256', $body) . '.txt';
  } else {
    if (!preg_match('/^derpy-approval:[A-Za-z0-9_-]+$/', $body)) out(400, 'not an approval');
    $name = hash('sha256', $body) . '.txt';
  }
  if (count(glob($dir . '/*.txt')) >= 200) out(507, 'mailbox full');
  $h = @fopen($dir . '/' . $name, 'x');
  if ($h !== false) { fwrite($h, $body); fclose($h); }
  out(200, 'ok');
}
if (isset($_GET['list'])) {
  $files = glob($dir . '/*.txt');
  usort($files, function ($a, $b) { return filemtime($a) - filemtime($b); });
  out(200, implode("\n", array_map('basename', $files)));
}
if (isset($_GET['get'])) {
  if (!preg_match('/^(pair-)?[0-9a-f]{64}\.txt$/', $_GET['get'])) out(400, 'bad name');
  $f = $dir . '/' . $_GET['get'];
  if (!is_file($f)) out(404, 'none');
  out(200, file_get_contents($f));
}
out(400, 'nothing here');
