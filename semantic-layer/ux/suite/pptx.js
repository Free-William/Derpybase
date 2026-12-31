/* A minimal valid .pptx, built in the browser with no library and no network: a zip written by hand (stored entries, no
   compression, CRC-32), one slide per picture. SUITE_PPTX.build([{title, png: Uint8Array, w, h}]) returns the file's bytes.
   (dashplus.js draws the pictures and wires the export behavior.) */
(function () {
  'use strict';
  var T = null;
  function crc32(u8) {
    if (!T) { T = new Uint32Array(256); for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; T[n] = c >>> 0; } }
    var x = 0xFFFFFFFF; for (var i = 0; i < u8.length; i++) x = T[(x ^ u8[i]) & 255] ^ (x >>> 8); return (x ^ 0xFFFFFFFF) >>> 0;
  }
  var enc = function (s) { return new TextEncoder().encode(s); };
  function zip(files) {   /* files: [{name, data: Uint8Array}] -> Uint8Array, every entry stored */
    var parts = [], central = [], off = 0, DATE = ((2026 - 1980) << 9) | (1 << 5) | 1;
    files.forEach(function (f) {
      var nm = enc(f.name), crc = crc32(f.data), lh = new DataView(new ArrayBuffer(30));
      lh.setUint32(0, 0x04034b50, true); lh.setUint16(4, 20, true); lh.setUint16(6, 0x0800, true); lh.setUint16(8, 0, true); lh.setUint16(10, 0, true); lh.setUint16(12, DATE, true);
      lh.setUint32(14, crc, true); lh.setUint32(18, f.data.length, true); lh.setUint32(22, f.data.length, true); lh.setUint16(26, nm.length, true); lh.setUint16(28, 0, true);
      var ch = new DataView(new ArrayBuffer(46));
      ch.setUint32(0, 0x02014b50, true); ch.setUint16(4, 20, true); ch.setUint16(6, 20, true); ch.setUint16(8, 0x0800, true); ch.setUint16(10, 0, true); ch.setUint16(12, 0, true); ch.setUint16(14, DATE, true);
      ch.setUint32(16, crc, true); ch.setUint32(20, f.data.length, true); ch.setUint32(24, f.data.length, true); ch.setUint16(28, nm.length, true); ch.setUint32(42, off, true);
      parts.push(new Uint8Array(lh.buffer), nm, f.data); central.push(new Uint8Array(ch.buffer), nm); off += 30 + nm.length + f.data.length;
    });
    var csize = central.reduce(function (s, a) { return s + a.length; }, 0), end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true); end.setUint32(12, csize, true); end.setUint32(16, off, true);
    var all = parts.concat(central, [new Uint8Array(end.buffer)]), out = new Uint8Array(off + csize + 22), p = 0; all.forEach(function (a) { out.set(a, p); p += a.length; }); return out;
  }
  function unzip(u8) {   /* reads the central directory back and checks every CRC: [{name, data}] (used by the checks) */
    var dv = new DataView(u8.buffer, u8.byteOffset, u8.length), e = u8.length - 22; while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50) e--;
    if (e < 0) throw new Error('not a zip'); var n = dv.getUint16(e + 10, true), p = dv.getUint32(e + 16, true), out = [];
    for (var i = 0; i < n; i++) {
      if (dv.getUint32(p, true) !== 0x02014b50) throw new Error('bad central directory');
      var crc = dv.getUint32(p + 16, true), size = dv.getUint32(p + 24, true), nl = dv.getUint16(p + 28, true), el = dv.getUint16(p + 30, true), cl = dv.getUint16(p + 32, true), lo = dv.getUint32(p + 42, true), method = dv.getUint16(p + 10, true);
      var name = new TextDecoder().decode(u8.subarray(p + 46, p + 46 + nl)), ln = dv.getUint16(lo + 26, true), le = dv.getUint16(lo + 28, true), data = u8.subarray(lo + 30 + ln + le, lo + 30 + ln + le + size);
      if (method !== 0) throw new Error(name + ' is compressed'); if (crc32(data) !== crc) throw new Error('bad CRC in ' + name);
      out.push({ name: name, data: data }); p += 46 + nl + el + cl;
    }
    return out;
  }

  var NS_A = 'http://schemas.openxmlformats.org/drawingml/2006/main', NS_R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships', NS_P = 'http://schemas.openxmlformats.org/presentationml/2006/main', REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/';
  var X = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n', esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  var ROOT = 'xmlns:a="' + NS_A + '" xmlns:r="' + NS_R + '" xmlns:p="' + NS_P + '"';
  var GRP = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>';
  var rels = function (list) { return X + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + list.map(function (r, i) { return '<Relationship Id="rId' + (i + 1) + '" Type="' + REL + r[0] + '" Target="' + r[1] + '"/>'; }).join('') + '</Relationships>'; };
  var clr = ['dk1', 'lt1', 'dk2', 'lt2', 'accent1', 'accent2', 'accent3', 'accent4', 'accent5', 'accent6', 'hlink', 'folHlink'], hex = ['000000', 'FFFFFF', '1F2937', 'F3F4F6', '2563EB', 'DB2777', '059669', 'D97706', '7C3AED', '0891B2', '2563EB', '7C3AED'];
  var THEME = X + '<a:theme xmlns:a="' + NS_A + '" name="Studio"><a:themeElements><a:clrScheme name="Studio">' + clr.map(function (c, i) { return '<a:' + c + '><a:srgbClr val="' + hex[i] + '"/></a:' + c + '>'; }).join('') + '</a:clrScheme>' +
    '<a:fontScheme name="Studio"><a:majorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>' +
    '<a:fmtScheme name="Studio"><a:fillStyleLst>' + [1, 2, 3].map(function () { return '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'; }).join('') + '</a:fillStyleLst><a:lnStyleLst>' + [6350, 12700, 19050].map(function (w) { return '<a:ln w="' + w + '"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'; }).join('') + '</a:lnStyleLst><a:effectStyleLst>' + [1, 2, 3].map(function () { return '<a:effectStyle><a:effectLst/></a:effectStyle>'; }).join('') + '</a:effectStyleLst><a:bgFillStyleLst>' + [1, 2, 3].map(function () { return '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'; }).join('') + '</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>';
  var MASTER = X + '<p:sldMaster ' + ROOT + '><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree>' + GRP + '</p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle><a:lvl1pPr><a:defRPr sz="2800"/></a:lvl1pPr></p:titleStyle><p:bodyStyle><a:lvl1pPr><a:defRPr sz="1800"/></a:lvl1pPr></p:bodyStyle><p:otherStyle><a:lvl1pPr><a:defRPr sz="1800"/></a:lvl1pPr></p:otherStyle></p:txStyles></p:sldMaster>';
  var LAYOUT = X + '<p:sldLayout ' + ROOT + ' type="blank" preserve="1"><p:cSld name="Blank"><p:spTree>' + GRP + '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>';
  var CX = 12192000, CY = 6858000, MARGIN = 182880, TITLE_H = 480060;   /* r3: slim margins and title, so a 16:9 picture takes about 88% of the slide's width (it was 77%) */
  function slide(s, i) {   /* a title across the top, the picture fitted under it, centred */
    var aw = CX - 2 * MARGIN, ah = CY - TITLE_H - 2 * MARGIN, k = Math.min(aw / s.w, ah / s.h), w = Math.round(s.w * k), h = Math.round(s.h * k), x = Math.round((CX - w) / 2), y = TITLE_H + MARGIN + Math.round((ah - h) / 2);
    return X + '<p:sld ' + ROOT + '><p:cSld><p:spTree>' + GRP +
      '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="' + MARGIN + '" y="' + (MARGIN / 2) + '"/><a:ext cx="' + aw + '" cy="' + TITLE_H + '"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr wrap="square" anchor="ctr"/><a:lstStyle/><a:p><a:r><a:rPr lang="en-US" sz="2000" b="1"/><a:t>' + esc(s.title || 'Slide ' + (i + 1)) + '</a:t></a:r></a:p></p:txBody></p:sp>' +
      '<p:pic><p:nvPicPr><p:cNvPr id="3" name="Picture ' + (i + 1) + '" descr="' + esc(s.alt || s.title || '') + '"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="' + x + '" y="' + y + '"/><a:ext cx="' + w + '" cy="' + h + '"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>' +
      '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>';
  }
  function build(slides) {
    var n = slides.length, F = [], f = function (name, text) { F.push({ name: name, data: typeof text === 'string' ? enc(text) : text }); };
    var ct = X + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="png" ContentType="image/png"/>' +
      '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/><Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/><Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/><Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>' +
      slides.map(function (_, i) { return '<Override PartName="/ppt/slides/slide' + (i + 1) + '.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'; }).join('') + '</Types>';
    f('[Content_Types].xml', ct);
    f('_rels/.rels', rels([['officeDocument', 'ppt/presentation.xml']]));
    f('ppt/presentation.xml', X + '<p:presentation ' + ROOT + '><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>' + slides.map(function (_, i) { return '<p:sldId id="' + (256 + i) + '" r:id="rId' + (i + 2) + '"/>'; }).join('') + '</p:sldIdLst><p:sldSz cx="' + CX + '" cy="' + CY + '"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>');
    f('ppt/_rels/presentation.xml.rels', rels([['slideMaster', 'slideMasters/slideMaster1.xml']].concat(slides.map(function (_, i) { return ['slide', 'slides/slide' + (i + 1) + '.xml']; }), [['theme', 'theme/theme1.xml']])));
    f('ppt/slideMasters/slideMaster1.xml', MASTER); f('ppt/slideMasters/_rels/slideMaster1.xml.rels', rels([['slideLayout', '../slideLayouts/slideLayout1.xml'], ['theme', '../theme/theme1.xml']]));
    f('ppt/slideLayouts/slideLayout1.xml', LAYOUT); f('ppt/slideLayouts/_rels/slideLayout1.xml.rels', rels([['slideMaster', '../slideMasters/slideMaster1.xml']]));
    f('ppt/theme/theme1.xml', THEME);
    slides.forEach(function (s, i) { f('ppt/slides/slide' + (i + 1) + '.xml', slide(s, i)); f('ppt/slides/_rels/slide' + (i + 1) + '.xml.rels', rels([['slideLayout', '../slideLayouts/slideLayout1.xml'], ['image', '../media/image' + (i + 1) + '.png']])); f('ppt/media/image' + (i + 1) + '.png', s.png); });
    return zip(F);
  }
  window.SUITE_PPTX = { build: build, zip: zip, unzip: unzip, crc32: crc32 };
})();
