// E-mail reminders for «Календар маркетингу CORE» — a second file in the same Apps Script project as Code.gs
// (uses SS, sheet_ and esc_ from it). Nothing here changes the status sheet except creating the tab «Пошта».
//
// Setup, once (by the owner of the script):
//  1. In the Apps Script editor: + → Script → name it Reminders → paste this file → Save.
//  2. In the status sheet, tab «Пошта» (created on the first run): one row per person — name exactly as in the calendar
//     (Настя, Марія, Влад…), work e-mail, «так» in the third column to receive letters.
//  3. Select previewReminders → Run: the log shows who would get what today, nothing is sent.
//  4. Select installReminderTrigger → Run → allow access. From then on sendReminders runs every day at 9:00 Kyiv time
//     and sends letters on working days only.
//  To stop: select removeReminderTrigger → Run.
//
// The rules are the same as on the sprint page (sprints/index.html → «Як працюють нагадування»).

const REM_DATA_URL = 'https://nastyaderkach-dev.github.io/bearbrick-core-calendar./ics_src/full_data.json';
const REM_SPRINTS_URL = 'https://nastyaderkach-dev.github.io/bearbrick-core-calendar./sprints/';
const REM_TZ = 'Europe/Kiev';
const REM_LEAD = 3;                       // «start in 3 working days»
const REM_LEADS = ['Настя', 'Марія'];     // also get the team overview of overdue items
const REM_ALIAS = { val: /Валентин/, jun: /Літн(ій|ього|ім) кол[іо]р/, cny: /CNY 2028/, optB: /Перевипуск/, adv: /[Аа]двент/ };

function remDay_(s) { const p = s.split('-'); return Date.UTC(+p[0], +p[1] - 1, +p[2]); }
function remIso_(ms) { return new Date(ms).toISOString().slice(0, 10); }
function remFmt_(ms) { const d = new Date(ms); return ('0' + d.getUTCDate()).slice(-2) + '.' + ('0' + (d.getUTCMonth() + 1)).slice(-2); }
function remWd_(ms) { const g = new Date(ms).getUTCDay(); return g > 0 && g < 6; }
function remAddWork_(ms, n) { let d = ms, k = 0; const s = n < 0 ? -1 : 1; while (k < Math.abs(n)) { d += s * 864e5; if (remWd_(d)) k++; } return d; }
function remKind_(t) {
  const f = t.f || [];
  if (f.indexOf('send') >= 0) return 'send';
  if (f.indexOf('page') >= 0) return 'page';
  if (f.indexOf('launch') >= 0) return 'launch';
  if (f.indexOf('mt') >= 0 || f.indexOf('mtok') >= 0) return 'mt';
  if (f.indexOf('mailprep') >= 0 || f.indexOf('pageprep') >= 0) return 'prep';
  if (f.indexOf('dl') >= 0 || f.indexOf('decision') >= 0 || f.indexOf('cutoff') >= 0 || t.k === 'ms') return 'dl';
  return 'task';
}
function remIsPrep_(t) { const f = t.f || []; return f.indexOf('mailprep') >= 0 || f.indexOf('pageprep') >= 0 || (f.indexOf('dl') >= 0 && t.e > t.d) || f.indexOf('mt') >= 0; }
function remRemindable_(t) {
  if (t.k === 'hol' || (t.f || []).indexOf('weekly') >= 0) return false;
  return remIsPrep_(t) || ['send', 'page', 'launch', 'dl'].indexOf(remKind_(t)) >= 0;
}

// Tasks from the published snapshot + tasks the team added on the site + statuses from this sheet
function remLoad_() {
  const D = JSON.parse(UrlFetchApp.fetch(REM_DATA_URL + '?t=' + Date.now(), { muteHttpExceptions: true }).getContentText());
  const st = {}, cm = {};
  sheet_('Статуси', ['id', 'статус', 'хто', 'коли', 'задача']).getDataRange().getValues().slice(1)
    .forEach(r => { if (r[0]) st[r[0]] = String(r[1]); });
  sheet_('Коментарі', ['id', 'хто', 'коментар', 'коли', 'задача']).getDataRange().getValues().slice(1)
    .forEach(r => { if (r[0]) (cm[r[0]] = cm[r[0]] || []).push(String(r[2] || '')); });
  Object.keys(cm).forEach(id => {
    if (id.indexOf('u:') !== 0) return;
    let last = null;
    cm[id].forEach(s => { if (s.indexOf('#del') === 0) last = null; else if (s.indexOf('#task') === 0) { try { last = JSON.parse(s.slice(5).split('\n')[0]); } catch (e) {} } });
    if (!last || !last.t || !/^\d{4}-\d\d-\d\d$/.test(last.d || '') || D.people.indexOf(last.o) < 0) return;
    const e = /^\d{4}-\d\d-\d\d$/.test(last.e || '') && last.e >= last.d ? last.e : last.d;
    const f = ['user']; if (last.L) f.push('dl');
    D.tasks.push({ id: id, d: last.d, e: e, t: String(last.t), o: [last.o], L: last.L || '', f: f, k: 'task' });
  });
  const names = {}; D.launches.forEach(l => names[l.id] = l.short);
  return { D: D, st: st, names: names };
}
function remDrop_(t, X) {
  if (t.L) return X.names[t.L] || '';
  for (const l of X.D.launches) {
    if (l.grey || !l.t0) continue;
    const re = REM_ALIAS[l.id] || new RegExp(l.short.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    if (re.test(t.t)) return l.short;
  }
  return '';
}

// What each person should hear about today
function remCollect_(todayIso) {
  const X = remLoad_(), today = remDay_(todayIso), per = {}, overdueTeam = [];
  const push = (who, sec, t, extra) => { (per[who] = per[who] || {})[sec] = (per[who][sec] || []).concat([{ t: t, x: extra || '' }]); };
  X.D.tasks.forEach(t => {
    if (!t.id || !remRemindable_(t) || X.st[t.id] === 'done') return;
    const d = remDay_(t.d), e = remDay_(t.e), k = remKind_(t), who = (t.o || []).filter(o => o !== 'Medicom');
    const hits = [];
    if (remIsPrep_(t) && remAddWork_(d, -REM_LEAD) === today) hits.push(['1 Почати через 3 робочі дні', 'старт ' + remFmt_(d)]);
    if (remIsPrep_(t) && (remWd_(d) ? d : remAddWork_(d, 1)) === today) hits.push(['2 Старт сьогодні', 'дедлайн ' + remFmt_(e)]);
    if ((t.e > t.d || remIsPrep_(t) || k === 'dl') && remAddWork_(e, -1) === today) hits.push(['3 Дедлайн завтра', remFmt_(e)]);
    if (['send', 'page', 'launch'].indexOf(k) >= 0 && remAddWork_(d, -1) === today) hits.push(['4 Завтра: ' + (k === 'send' ? 'розсилка' : k === 'page' ? 'сторінка' : 'лонч'), remFmt_(d)]);
    if (remAddWork_(e, 1) === today) { hits.push(['5 Прострочено — відмітьте «виконано» або напишіть коментар', 'дедлайн був ' + remFmt_(e)]); overdueTeam.push(t); }
    hits.forEach(h => who.forEach(o => push(o, h[0], t, h[1])));
  });
  return { X: X, per: per, overdueTeam: overdueTeam };
}

function remEmails_() {
  const sh = sheet_('Пошта', ['людина (як у календарі)', 'робоча пошта', 'отримувати листи (так/ні)']);
  const m = {};
  sh.getDataRange().getValues().slice(1).forEach(r => {
    const name = String(r[0] || '').trim(), mail = String(r[1] || '').trim(), on = String(r[2] || 'так').trim().toLowerCase();
    if (name && /@/.test(mail) && on !== 'ні' && on !== 'no') m[name] = mail;
  });
  return m;
}

function remHtml_(name, secs, X, team) {
  let h = '<div style="font:15px/1.5 Arial,sans-serif;color:#111"><p>' + esc_(name) + ', нагадування з календаря CORE на сьогодні:</p>';
  Object.keys(secs).sort().forEach(sec => {
    h += '<h3 style="font-size:15px;margin:16px 0 4px">' + esc_(sec.slice(2)) + '</h3><ul style="margin:0;padding-left:18px">';
    secs[sec].forEach(it => {
      const dr = remDrop_(it.t, X);
      h += '<li>' + esc_(it.t.t) + (dr ? ' · <b>' + esc_(dr) + '</b>' : '') + ' <span style="color:#666">(' + esc_(it.x) + ')</span></li>';
    });
    h += '</ul>';
  });
  if (team && team.length) {
    h += '<h3 style="font-size:15px;margin:16px 0 4px">Команда: прострочено вчора без позначки «виконано»</h3><ul style="margin:0;padding-left:18px">';
    team.forEach(t => { h += '<li>' + esc_(t.t) + ' — ' + esc_((t.o || []).join(', ')) + '</li>'; });
    h += '</ul>';
  }
  h += '<p style="margin-top:18px"><a href="' + REM_SPRINTS_URL + '">Спринти</a> · <a href="' + CAL_URL + '">Календар</a> — галочку «виконано» ставимо в календарі.</p>' +
       '<p style="color:#888;font-size:12px">Не хочете листів — у таблиці статусів, вкладка «Пошта», поставте «ні».</p></div>';
  return h;
}

function remRun_(send) {
  const todayIso = Utilities.formatDate(new Date(), REM_TZ, 'yyyy-MM-dd');
  if (!remWd_(remDay_(todayIso))) { console.log('Вихідний — листів немає'); return; }
  const R = remCollect_(todayIso), mails = remEmails_();
  const people = Object.keys(R.per).concat(REM_LEADS.filter(p => R.overdueTeam.length && !R.per[p]));
  people.forEach(p => {
    const secs = R.per[p] || {}, team = REM_LEADS.indexOf(p) >= 0 ? R.overdueTeam : [];
    const n = Object.keys(secs).reduce((a, k) => a + secs[k].length, 0);
    if (!n && !team.length) return;
    const to = mails[p];
    console.log((to ? (send ? 'надсилаю ' : 'надіслав би ') + to : 'немає пошти') + ' — ' + p + ': ' + n + ' пункт(и)' + (team.length ? ', команда: ' + team.length : ''));
    if (send && to) MailApp.sendEmail({ to: to, subject: 'CORE: що почати і що здати — ' + remFmt_(remDay_(todayIso)), htmlBody: remHtml_(p, secs, R.X, team), name: 'CORE календар' });
  });
}

function sendReminders() { remRun_(true); }
function previewReminders() { remRun_(false); }
function installReminderTrigger() {
  removeReminderTrigger();
  ScriptApp.newTrigger('sendReminders').timeBased().everyDays(1).atHour(9).inTimezone(REM_TZ).create();
  remEmails_();
  console.log('Готово: нагадування щодня о 9:00 (Київ), у вихідні листів немає.');
}
function removeReminderTrigger() {
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'sendReminders').forEach(t => ScriptApp.deleteTrigger(t));
}
