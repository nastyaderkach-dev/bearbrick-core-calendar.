"""Python twin of the page's I18N translator (index.html): same keys, same fallbacks. Used for EN .ics and coverage checks."""
import json, re, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CY = re.compile('[А-Яа-яЇїІіЄєҐґ]')
CYL = re.compile('[А-Яа-яЇїІіЄєҐґ]')
NUM = re.compile(r'\d+(?:[.,:]\d+)*')
MO = ['січ','лют','берез','квіт','трав','черв','лип','серп','верес','жовт','листопад','груд']
MEN = ['January','February','March','April','May','June','July','August','September','October','November','December']
MRE = re.compile(r"(?<![А-Яа-яЇїІіЄєҐґ’ʼ'])(січ(?:ень|ня|ні)|лют(?:ий|ого|ому)|берез(?:ень|ня|ні)|квіт(?:ень|ня|ні)|трав(?:ень|ня|ні)|черв(?:ень|ня|ні)|лип(?:ень|ня|ні)|серп(?:ень|ня|ні)|верес(?:ень|ня|ні)|жовт(?:ень|ня|ні)|листопад(?:а|і)?|груд(?:ень|ня|ні))(?![А-Яа-яЇїІіЄєҐґ])", re.I)
SEPS = [' · ', ' — ', '; ', ': ', ' | ', ', ', ' + ', ' / ']
class Tr:
    def __init__(self, path=os.path.join(ROOT, 'i18n', 'en.json')):
        self.d = json.load(open(path)); self.keys = list(self.d); self.miss = set()
    @staticmethod
    def key(s):
        n = []; mo = []
        k = NUM.sub(lambda m: (n.append(m.group(0)), '#')[1], s.replace('@', '＠'))
        k = MRE.sub(lambda m: (mo.append(MEN[next(i for i, x in enumerate(MO) if m.group(0).lower().startswith(x))]), '@')[1], k)
        return k, n, mo
    @staticmethod
    def fill(v, n, mo):
        dec = lambda x: '' if x is None else re.sub(r'^(\d+),(\d{1,2})$', r'\1.\2', x)
        it = iter(mo); v = re.sub('@', lambda m: next(it, ''), v).replace('＠', '@')
        if re.search(r'\{\d+\}', v): return re.sub(r'\{(\d+)\}', lambda m: dec(n[int(m.group(1)) - 1] if int(m.group(1)) - 1 < len(n) else None), v)
        it2 = iter(n); return re.sub('#', lambda m: dec(next(it2, None)), v)
    def exact(self, core):
        k, n, mo = self.key(core); v = self.d.get(k)
        return None if v is None else self.fill(v, n, mo)
    def tc(self, core, depth=0):
        v = self.exact(core)
        if v is not None: return v
        if depth > 2: return None
        m = re.match(r'^([^А-Яа-яЇїІіЄєҐґA-Za-z]+)([\s\S]+)$', core)
        if m:
            r = self.tc(m.group(2), depth + 1)
            if r is not None: return m.group(1) + r
        m = re.match(r'^([\s\S]+?)([^А-Яа-яЇїІіЄєҐґA-Za-z]+)$', core)
        if m and m.group(2).strip():
            r = self.tc(m.group(1), depth + 1)
            if r is not None: return r + m.group(2)
        for sep in SEPS:
            if sep in core:
                ps = core.split(sep); out = [self.tc(p.strip(), depth + 1) if CY.search(p) else p.strip() for p in ps]
                if all(x is not None for x in out): return sep.join(out)
                a, b = core.split(sep, 1)
                ra = self.tc(a.strip(), depth + 1) if CY.search(a) else a.strip()
                rb = self.tc(b.strip(), depth + 1) if CY.search(b) else b.strip()
                if ra is not None and rb is not None: return ra + sep + rb
        i = core.find('. ')
        if i > 0:
            ra = self.tc(core[:i + 1], depth + 1); rb = self.tc(core[i + 2:], depth + 1)
            if ra is not None and rb is not None: return ra + ' ' + rb
        return None
    def __call__(self, s):
        if not s or not CY.search(s): return s
        m = re.match(r'^(\s*)([\s\S]*?)(\s*)$', s)
        r = self.tc(m.group(2))
        if r is None: self.miss.add(self.key(m.group(2))[0]); return s
        return m.group(1) + r + m.group(3)
