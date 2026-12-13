// Backend for shared statuses and comments of «Календар маркетингу CORE».
// Paste into the Google Sheet: Extensions → Apps Script, save, Deploy → Manage deployments → edit (pencil) →
// Version: New version → Deploy. The Web app URL stays the same.
//
// Email notifications: a letter goes to NOTIFY_TO when someone writes a comment
// or sets the status «Заблоковано». Empty NOTIFY_TO = the Google account that owns this script.
const NOTIFY_TO = '';           // e.g. 'name@company.com'; several: 'a@x.com,b@y.com'
const CAL_URL = 'https://nastyaderkach-dev.github.io/bearbrick-core-calendar./';

const SS = SpreadsheetApp.getActiveSpreadsheet();
function sheet_(name, head) {
  let s = SS.getSheetByName(name);
  if (!s) { s = SS.insertSheet(name); s.appendRow(head); s.setFrozenRows(1); }
  return s;
}
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
function esc_(t) { return String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }

function notify_(subject, by, title, text) {
  try {
    const to = NOTIFY_TO || Session.getEffectiveUser().getEmail();
    if (!to) return;
    const html = '<p><b>' + esc_(title || 'Задача') + '</b></p>' +
      '<p>' + esc_(by || 'Хтось') + ': ' + esc_(text).replace(/\n/g, '<br>') + '</p>' +
      '<p><a href="' + CAL_URL + '">Відкрити календар</a> · <a href="' + SS.getUrl() + '">Таблиця статусів</a></p>';
    MailApp.sendEmail({ to: to, subject: 'CORE календар: ' + subject + ' — ' + (title || '').slice(0, 80), htmlBody: html, name: 'CORE календар' });
  } catch (err) { console.error(err); } // a failed letter never blocks saving
}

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
  let mail = null;
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    const now = new Date(), id = String(o.id || '').slice(0, 40), by = String(o.by || '').slice(0, 40), title = String(o.title || '').slice(0, 200);
    if (o.a === 'status' && id && ok.indexOf(o.s) >= 0) {
      sheet_('Статуси', ['id', 'статус', 'хто', 'коли', 'задача']).appendRow([id, o.s, by, now, title]);
      if (o.s === 'blocked') mail = ['заблоковано', by, title, 'поставив(ла) статус «Заблоковано». Подивіться коментар до задачі.'];
    }
    if (o.a === 'comment' && id && o.text) {
      const text = String(o.text).slice(0, 2000);
      sheet_('Коментарі', ['id', 'хто', 'коментар', 'коли', 'задача']).appendRow([id, by, text, now, title]);
      mail = ['новий коментар', by, title, text];
    }
  } finally { lock.releaseLock(); }
  if (mail) notify_(mail[0], mail[1], mail[2], mail[3]);
  return json_({ ok: true });
}

// Run once from the editor (select testNotify → Run) to grant the email permission and get a test letter.
function testNotify() {
  ScriptApp.requireScopes(ScriptApp.AuthMode.FULL, ['https://www.googleapis.com/auth/script.send_mail']);
  notify_('перевірка', 'Календар', 'Тестова задача', 'Якщо ви бачите цей лист — сповіщення працюють.');
}
