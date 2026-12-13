// Backend for shared statuses and comments of «Календар маркетингу CORE».
// Standalone script; data lives in the Google Sheet «CORE календар — статуси і коментарі».
// Deploy → New deployment → Web app, Execute as: Me, Who has access: Anyone.
const SS = SpreadsheetApp.openById('1j5-_fVzKGvwUToZIxibLthodywDD0Rynf5NZAt0KzzY');
function sheet_(name, head) {
  let s = SS.getSheetByName(name);
  if (!s) { s = SS.insertSheet(name); s.appendRow(head); s.setFrozenRows(1); }
  return s;
}
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
function doGet() {
  const st = {}, cm = {};
  sheet_('Статуси', ['id', 'статус', 'хто', 'коли', 'задача']).getDataRange().getValues().slice(1)
    .forEach(r => { if (r[0]) st[r[0]] = { s: r[1], by: r[2], at: r[3] }; });
  sheet_('Коментарі', ['id', 'хто', 'коментар', 'коли', 'задача']).getDataRange().getValues().slice(1)
    .forEach(r => { if (r[0]) (cm[r[0]] = cm[r[0]] || []).push({ by: r[1], text: r[2], at: r[3] }); });
  return json_({ statuses: st, comments: cm });
}
function doPost(e) {
  const o = JSON.parse(e.postData.contents || '{}');
  const ok = ['todo', 'doing', 'done', 'blocked'];
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    const now = new Date(), id = String(o.id || '').slice(0, 40), by = String(o.by || '').slice(0, 40), title = String(o.title || '').slice(0, 200);
    if (o.a === 'status' && id && ok.indexOf(o.s) >= 0) sheet_('Статуси', ['id', 'статус', 'хто', 'коли', 'задача']).appendRow([id, o.s, by, now, title]);
    if (o.a === 'comment' && id && o.text) sheet_('Коментарі', ['id', 'хто', 'коментар', 'коли', 'задача']).appendRow([id, by, String(o.text).slice(0, 2000), now, title]);
  } finally { lock.releaseLock(); }
  return json_({ ok: true });
}
