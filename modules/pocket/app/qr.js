// drawQR(canvas, text): the pairing QR code, drawn with the vendored qrcode-generator (MIT, vendor/qrcode.js).
function drawQR(canvas, text) {
  var q = qrcode(0, 'L');
  q.addData(text);
  q.make();
  var n = q.getModuleCount(), quiet = 2, cell = Math.floor(canvas.width / (n + quiet * 2));
  var ctx = canvas.getContext('2d');
  ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = '#000';
  for (var r = 0; r < n; r++) for (var c = 0; c < n; c++)
    if (q.isDark(r, c)) ctx.fillRect((c + quiet) * cell, (r + quiet) * cell, cell, cell);
}
