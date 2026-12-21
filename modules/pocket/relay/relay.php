<?php
// SPDX-License-Identifier: Apache-2.0
// The pocket postbox in one PHP file, for ordinary shared hosting (e.g. pocket.derpybase.org on Hostinger).
// Same API as `pocket.py relay`. It stores sealed envelopes under random mailbox names for a day, hands them
// out, forgets them when acked, and remembers when each mailbox was last checked. It can't read anything.
//   POST /m/<mailbox>            an envelope {v,n,c,t}, at most 64 KB        -> {id}
//   GET  /m/<mb>[,<mb>...]?after=N&wait=S   envelopes after id N (waits up to 10 s here) -> {items:[{id,mb,e}]}
//   POST /ack/<mailbox> {upto:N} forget envelopes up to N
//   GET  /seen/<mb>[,<mb>...]    seconds since each mailbox was last checked
// Upload this file and the .htaccess beside it; the database goes in ./postbox-data (refused to the web).
// Postbox key: set POSTBOX_KEY below to a long random string before uploading. The postbox then answers only
// under https://HOST/relay.php/<key>/..., so it serves the phones you pair (the key rides in the pairing QR as
// part of the postbox address) and nobody else who finds the URL. Leave it '' only for a private test server.
// The caps bound what one sender can store: MAILBOX_BYTES per mailbox, NEW_MAILBOXES_PER_HOUR new mailboxes
// per sender address, and MAX_BYTES in all.

const ENVELOPE_BYTES = 65536, TTL = 86400, MAILBOX_ITEMS = 200, MAX_WAIT = 10, PER_MINUTE = 240;
// Shared-postbox caps: per mailbox, per sender address (hashed) and a high total ceiling, so one sender
// can't lock everyone else out. Self-hosters can lower MAX_BYTES.
const MAILBOX_BYTES = 1048576, NEW_MAILBOXES_PER_HOUR = 20, MAX_BYTES = 1073741824;
const POSTBOX_KEY = '';

header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');
header('Cache-Control: no-store');
header('Content-Type: application/json');

function out($code, $obj) { http_response_code($code); echo json_encode($obj); exit; }
function ok_mb($m) { return is_string($m) && preg_match('/^[0-9a-f]{32}$/', $m) === 1; }

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') out(204, new stdClass());

$dir = __DIR__ . '/postbox-data';
if (!is_dir($dir)) { mkdir($dir, 0700, true); file_put_contents("$dir/.htaccess", "Require all denied\nDeny from all\n"); }
// Several requests write at once (the phone's send, the PC's ack, every long poll's seen stamp):
// wait for the lock instead of failing with "database is locked".
$db = new PDO('sqlite:' . $dir . '/postbox.sqlite', null, null, [PDO::ATTR_TIMEOUT => 10]);
$db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
$db->exec('pragma busy_timeout=10000');
$db->exec('pragma journal_mode=wal');
$db->exec('create table if not exists env(id integer primary key autoincrement, mb text, at real, e text)');
$db->exec('create table if not exists seen(mb text primary key, at real)');
$db->exec('create table if not exists rate(k text primary key, n integer)');
// Mailboxes that have taken a post in the last day: a mailbox emptied by an ack is not new again.
$db->exec('create table if not exists boxes(mb text primary key, at real)');

// A light brake on floods: per address, per minute. The address is hashed, never stored.
$k = hash('sha256', ($_SERVER['REMOTE_ADDR'] ?? '') . '|' . floor(time() / 60));
$db->exec('delete from rate where rowid in (select rowid from rate order by rowid limit max(0, (select count(*) from rate) - 5000))');
$st = $db->prepare('insert into rate(k, n) values(?, 1) on conflict(k) do update set n = n + 1');
$st->execute([$k]);
$st = $db->prepare('select n from rate where k = ?'); $st->execute([$k]);
// Close the read at once: a statement left open holds an old snapshot, and SQLite refuses this
// connection's next write with "database is locked" without waiting (seen in the PHP end-to-end run).
$n = (int)$st->fetchColumn(); $st->closeCursor();
if ($n > PER_MINUTE) out(429, ['error' => 'slow down']);

$path = $_SERVER['PATH_INFO'] ?? ($_GET['p'] ?? parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH));
$parts = array_values(array_filter(explode('/', $path), 'strlen'));
if ($parts && substr($parts[0], -4) === '.php') array_shift($parts);
// Without the key a request looks exactly like a missing page, so the postbox doesn't reveal itself.
if (POSTBOX_KEY !== '') {
  if (!$parts || !hash_equals(POSTBOX_KEY, $parts[0])) out(404, ['error' => 'not found']);
  array_shift($parts);
}
$now = microtime(true);

if ($_SERVER['REQUEST_METHOD'] === 'GET') {
  if (!$parts) out(200, ['postbox' => 'pocket-seal-1', 'reads' => 'nothing', 'keeps_seconds' => TTL]);
  if (count($parts) === 2 && ($parts[0] === 'm' || $parts[0] === 'seen')) {
    $mbs = explode(',', $parts[1]);
    if (!$mbs || count($mbs) > 16) out(400, ['error' => 'bad mailbox']);
    foreach ($mbs as $m) if (!ok_mb($m)) out(400, ['error' => 'bad mailbox']);
    $in = implode(',', array_fill(0, count($mbs), '?'));
    if ($parts[0] === 'seen') {
      $st = $db->prepare("select mb, at from seen where mb in ($in)"); $st->execute($mbs);
      $res = new stdClass();
      foreach ($st->fetchAll(PDO::FETCH_NUM) as [$m, $at]) $res->$m = round($now - $at, 1);
      out(200, ['seen' => $res]);
    }
    $after = (int)($_GET['after'] ?? 0);
    $end = $now + min(max((float)($_GET['wait'] ?? 0), 0), MAX_WAIT);
    while (true) {
      $t = microtime(true);
      $up = $db->prepare('insert into seen(mb, at) values(?, ?) on conflict(mb) do update set at = excluded.at');
      foreach ($mbs as $m) $up->execute([$m, $t]);
      $st = $db->prepare("select id, mb, e from env where id > ? and at >= ? and mb in ($in) order by id");
      $st->execute(array_merge([$after, $t - TTL], $mbs));
      $items = [];
      foreach ($st->fetchAll(PDO::FETCH_NUM) as [$id, $m, $e]) $items[] = ['id' => (int)$id, 'mb' => $m, 'e' => json_decode($e)];
      if ($items || $t >= $end) out(200, ['items' => $items]);
      usleep(500000);
    }
  }
  out(404, ['error' => 'not found']);
}

if ($_SERVER['REQUEST_METHOD'] === 'POST' && count($parts) === 2) {
  $len = (int)($_SERVER['CONTENT_LENGTH'] ?? 0);
  if ($len > ENVELOPE_BYTES) out(413, ['error' => 'envelope too big']);
  $body = file_get_contents('php://input', false, null, 0, ENVELOPE_BYTES + 1);
  if (strlen($body) > ENVELOPE_BYTES) out(413, ['error' => 'envelope too big']);
  $mb = $parts[1];
  if (!ok_mb($mb)) out(400, ['error' => 'bad mailbox']);
  $j = json_decode($body, true);
  if ($parts[0] === 'm') {
    if (!is_array($j) || count($j) !== 4 || array_diff(['v', 'n', 'c', 't'], array_keys($j)))
      out(400, ['error' => 'not an envelope']);
    $db->prepare('delete from env where at < ?')->execute([$now - TTL]);
    $st = $db->prepare('select coalesce(sum(length(e)), 0) from env where mb = ?'); $st->execute([$mb]);
    $mbBytes = (int)$st->fetchColumn(); $st->closeCursor();
    if ($mbBytes + strlen($body) > MAILBOX_BYTES) out(507, ['error' => 'mailbox full']);
    $db->prepare('delete from boxes where at < ?')->execute([$now - TTL]);
    $st = $db->prepare('select 1 from boxes where mb = ?'); $st->execute([$mb]);
    $isNew = $st->fetchColumn() === false; $st->closeCursor();
    if ($isNew) {
      $nk = 'new|' . hash('sha256', ($_SERVER['REMOTE_ADDR'] ?? '') . '|' . floor(time() / 3600));
      $db->prepare('insert into rate(k, n) values(?, 1) on conflict(k) do update set n = n + 1')->execute([$nk]);
      $st = $db->prepare('select n from rate where k = ?'); $st->execute([$nk]);
      $made = (int)$st->fetchColumn(); $st->closeCursor();
      if ($made > NEW_MAILBOXES_PER_HOUR) out(429, ['error' => 'too many new mailboxes']);
    }
    $db->prepare('insert into boxes(mb, at) values(?, ?) on conflict(mb) do update set at = excluded.at')->execute([$mb, $now]);
    $st = $db->query('select coalesce(sum(length(e)), 0) from env');
    $all = (int)$st->fetchColumn(); $st->closeCursor();
    if ($all + strlen($body) > MAX_BYTES) out(507, ['error' => 'postbox full']);
    $db->prepare('insert into env(mb, at, e) values(?, ?, ?)')->execute([$mb, $now, json_encode($j)]);
    $id = (int)$db->lastInsertId();
    $db->prepare('delete from env where mb = ? and id not in (select id from env where mb = ? order by id desc limit ' . MAILBOX_ITEMS . ')')->execute([$mb, $mb]);
    out(200, ['id' => $id]);
  }
  if ($parts[0] === 'ack') {
    $db->prepare('delete from env where mb = ? and id <= ?')->execute([$mb, (int)($j['upto'] ?? 0)]);
    out(200, ['ok' => true]);
  }
}
out(404, ['error' => 'not found']);
