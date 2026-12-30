#!/usr/bin/env python3
"""Builds the clean, trip-free template from the live app.

  python3 template/make_template.py

Reads   app.html (the live app, never changed here) and template/trip-data.js (the empty data block)
Writes  template/app.html

Every replacement asserts how many times it matched, so a change in app.html that moves trip-specific
code fails loudly instead of leaking. The last step scans the result and fails on any leftover detail.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', 'app.html'), encoding='utf-8').read()
data = open(os.path.join(HERE, 'trip-data.js'), encoding='utf-8').read()
parasha = json.load(open(os.path.join(HERE, 'parasha-il.json'), encoding='utf-8'))
errors = []


def sub(old, new, n=1):
    global src
    c = src.count(old)
    if c != n:
        errors.append(f'expected {n}, found {c}: {old[:110]!r}')
    src = src.replace(old, new)


def rx(pat, new, n=1, flags=0):
    global src
    src, c = re.subn(pat, new if callable(new) else (lambda m: new), src, flags=flags)
    if c != n:
        errors.append(f'expected {n}, found {c}: /{pat[:110]}/')


def stmt_end(s, i):
    """Index just after the `;` that ends the statement starting at i (string/template/bracket aware)."""
    depth, q = 0, ''
    while i < len(s):
        ch = s[i]
        if q:
            if ch == '\\':
                i += 1
            elif ch == q:
                q = ''
        elif ch in '\'"`':
            q = ch
        elif ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        elif ch == ';' and depth == 0:
            return i + 1
        i += 1
    raise ValueError('unterminated statement')


def const(name, new=''):
    """Replace a whole `const NAME=...;` statement."""
    global src
    hits = [m.start() for m in re.finditer(r'(?m:^)const ' + re.escape(name) + r'=', src)]
    if len(hits) != 1:
        errors.append(f'const {name}: found {len(hits)}')
        return
    a = hits[0]
    b = stmt_end(src, a)
    if not new and src[b:b + 1] == '\n':
        b += 1
    src = src[:a] + new + src[b:]


def block(start, end, new):
    """Replace from `start` up to (not including) `end`."""
    global src
    if src.count(start) != 1:
        errors.append(f'block start x{src.count(start)}: {start[:90]!r}')
        return
    a = src.index(start)
    b = src.find(end, a + len(start))
    if b < 0:
        errors.append(f'block end missing: {end[:90]!r}')
        return
    src = src[:a] + new + src[b:]


# ───────────────────────── page head and header ─────────────────────────
rx(r'<title>[^<]*</title>', '<title>הטיול שלנו</title>')
rx(r'<meta name="claude:search" content="[^"]*">', '<meta name="claude:search" content="אפליקציית טיול לקבוצה: לוח זמנים יום אחר יום, אישורי הזמנה, מקומות עם קישור למפות, מידע שימושי, טיפ יומי וגלריה. עיצוב כהה ויוקרתי בשחור, כחול נייבי וזהב.">')
sub("the trip's six stops over a navy night skyline of chedis", "the trip's stops over a navy night skyline")
rx(r'<h1>[^<]*</h1>(<div class="updl" id="updl" hidden></div>)<div class="sub">[^<]*</div>', lambda m: '<h1 id="trh1">הטיול שלנו</h1>' + m.group(1) + '<div class="sub" id="trsub"></div>')

# ───────────────────────── data block ─────────────────────────
for n in ('TZ', 'PEOPLE', 'SEATS', 'DOCS', 'P', 'DEST', 'DAYS', 'HOTELN', 'VISA', 'CHG', 'AMT', 'PAY', 'COST', 'PHR', 'PACK', 'TRANS', 'HOSP',
          'QRD', 'QRSRC', 'KOSH', 'WXG', 'BPF', 'FERL', 'HADR', 'CST', 'CBASE', 'DTIP', 'DGO', 'DPLAN', 'PREP', 'PREPX', 'PREPL', 'TCULT', 'PHS',
          'HDST', 'HTEL', 'APT', 'FLR', 'OFF_VER', 'OFF_TS', 'OFF_PDF', 'CO', 'TRI'):
    const(n)
const('UPD', 'const UPD={ts:Date.parse(TRIP.updTs)||0,tx:TRIP.updTx||[]};')
sub('/* places: m=in your itinerary, r=recommended */\n', '')
sub("const IMG='docs/';\n", "const IMG='docs/';\n" + data)
sub("/* route */\nfunction drawRoute(){", """/* header */
document.title=TNM;$('trh1').textContent=TNMD;
function drawSub(){const a=[DRNG,NMS(),DAYS.length?DAYS.length+' ימים'+(STOPS.length>1?', '+STOPS.length+' תחנות':''):''].filter(Boolean);$('trsub').textContent=a.join(' · ')||'הפרטים ייכנסו כשנבנה את הטיול'}
drawSub();
/* route */
function drawRoute(){""")


# ───────────────────────── time and zones ─────────────────────────
sub("return Date.UTC(y,m-1,dd,h-TZ[tz],mi)}", "const g=Date.UTC(y,m-1,dd,h,mi),z=zoneOf(tz);return g-tzOff(z,g-tzOff(z,g))}")
sub("function todayKey(){const n=new Date(Date.now()+7*36e5);return n.toISOString().slice(0,10)}", "function todayKey(){return dayAt(Date.now())}")
sub("const d=new Date(t+7*36e5).toISOString().slice(0,10)", "const d=dayAt(t)", 2)
sub("const t=new Date(Date.now()+7*3600e3).toISOString().slice(0,10);return DAYS.some(D=>D.d===t)?t:DAYS[0].d", "const t=todayKey();return DAYS.some(D=>D.d===t)?t:(DAYS[0]||{}).d")
sub("const ds=d.toLocaleDateString('en-CA',{timeZone:'Asia/Bangkok'})", "const ds=dayAt(+d)")
sub("<span><b>${n.toLocaleTimeString('he-IL',{...o,timeZone:'Asia/Bangkok'})}</b> תאילנד</span>", "${TRIP.main!=='IL'?`<span><b>${n.toLocaleTimeString('he-IL',{...o,timeZone:zoneDay(todayKey())})}</b> ${esc(TRIP.tzHe[(DAYS.find(D=>D.d===todayKey())||{}).tz||TRIP.main]||TRIP.place)}</span>`:''}")
sub("${e.tz==='IL'&&e.tm?' · שעון ישראל':e.tz==='AE'?' · שעון אבו דאבי':''}", "${e.tm&&tzNote(e.tz)?' · '+esc(tzNote(e.tz)):''}")
sub("(nx.tz==='IL'?' (שעון ישראל)':nx.tz==='AE'?' (שעון אבו דאבי)':' (שעון מקומי)')", "(tzNote(nx.tz)?' ('+esc(tzNote(nx.tz))+')':' (שעון מקומי)')")
sub("/^2027-\\d\\d-\\d\\d$/", "/^20\\d\\d-\\d\\d-\\d\\d$/", 3)
sub("${d.startsWith('2026')?'.26':''}", "${d.slice(0,4)!==T0.slice(0,4)&&d.slice(0,4)!==T9.slice(0,4)?'.'+d.slice(2,4):''}")
sub("${m===1?'ינואר':'פברואר'}", "${HEM[m-1]}")
sub("${Number(D.d.slice(8))}.${Number(D.d.slice(5,7))}.2027", "${dDM(D.d)}.${D.d.slice(0,4)}", 2)
sub("return `${mm>=6?2026:2027}-${String(mm).padStart(2,'0')}-${String(t[1]).padStart(2,'0')}`}const k=todayKey();return k<'2027-01-15'?'2027-01-15':k}",
    "const md='-'+String(mm).padStart(2,'0')+'-'+String(t[1]).padStart(2,'0');return (T0.slice(0,4)+md)<isoAdd(T0,-60)?T9.slice(0,4)+md:T0.slice(0,4)+md}const k=todayKey();return k<T0?T0:k}")
sub("r[3]||'2027')", "r[3]||T0.slice(0,4))")

# ───────────────────────── storage keys: unique per trip ─────────────────────────
rx(r"'th27-'\+", "KP+", 2)
rx(r"'th27-([a-z]+)'", lambda m: "KP+'" + m.group(1) + "'", src.count("'th27-") )
sub("'th27ppl|'", "'tripppl|'")
sub("'th27grp'", "'tripgrp'")
# passports are uploaded inside the app, so the template has no built-in passports.json to fetch
rx(r"async function pencLoad\(\)\{.*\}\n", "async function pencLoad(){return PENC||(PENC={salt:'dHJpcC10ZW1wbGF0ZS1zYWx0',iter:200000,items:{}})}\n")

# ───────────────────────── people and roles ─────────────────────────
sub("store.get('me','ronen')", "store.get('me',(PEOPLE[0]||{}).id||'')")
sub("const it=PENC.items.ronen;await", "const it=Object.values(PENC.items||{})[0];if(!it)return false;await")
sub("b.id==='ronen'?'a':'p'", "b===BASEN[0]?'a':'p'")
sub("return ADM.ppl.some(x=>x.id===m)?m:'ronen'}", "return ADM.ppl.some(x=>x.id===m)?m:(ADM.ppl[0]||{}).id||''}")
sub("if(v)o[k]=String(v);else{if(m.r1){o.ronen=m.r1;o.amit=m.r1}if(m.r2){o.gadi=m.r2;o.holly=m.r2}}return o}", "if(v)o[k]=String(v);return o}")
sub("store.get('me',''):'רונן'", "store.get('me',''):(PEOPLE[0]||{}).n||''")
sub("רונן, עמית, גדי או הולי", "שם מהרשימה", 2)
sub("כל הארבעה רואים", "כולם רואים")
sub("לקישור חדש פנו לרונן", "לקישור חדש פנו למנהל הטיול")
sub("קיבל מרונן הרשאת", "קיבל ממנהל הטיול הרשאת", src.count("קיבל מרונן הרשאת"))
sub("או רונן, יכולים", "או מנהל הטיול, יכולים", src.count("או רונן, יכולים"))
sub("כדי להוסיף לרשימה, רונן צריך", "כדי להוסיף לרשימה, מנהל הטיול צריך")
sub("ctx.fillText('רונן, עמית, גדי והולי',", "ctx.fillText(NMS(),", 2)
sub("c.fillText('רונן, עמית, גדי והולי',", "c.fillText(NMS(),", 2)

# ───────────────────────── route, status, days ─────────────────────────
rx(r" const st=\[\['בנגקוק'.*?\]\];\n", " const st=STOPS.map(x=>[x.n,dDM(x.d),x.id,x.d]);\n")
sub("step=(W-pad*2)/(st.length-1);", "step=(W-pad*2)/Math.max(1,st.length-1);")
sub("let path=`M${W-pad} ${y}`;const pts=st.map((p,i)=>[W-pad-i*step,", "const x0=st.length===1?W/2:W-pad;let path=`M${x0} ${y}`;const pts=st.map((p,i)=>[x0-i*step,")
sub("now>=at(st[i][3],'00:00','TH')", "now>=at(st[i][3],'00:00',TRIP.main)")
rx(r'aria-label="מסלול: [^"]*"', 'aria-label="מסלול: ${esc(st.map(p=>p[0]).join(\', \'))}"')
rx(r"start=at\('2027-01-15','\d\d:\d\d','IL'\),end=at\('2027-02-05','\d\d:\d\d','IL'\);", "start=at(T0,TRIP.startT||'08:00','IL'),end=at(T9,TRIP.endT||'22:00','IL'),TD=Math.round((Date.parse(T9)-Date.parse(T0))/864e5)+1;")
sub(" if(now<start){const ms=start-now;", " if(!TSET){$('cd').innerHTML=`<div class=\"l\"><strong>הטיול עוד לא הוגדר</strong>הספירה לאחור תתחיל כשנכניס את התאריכים</div>`}\n else if(now<start){const ms=start-now;")
rx(r"יציאה לשדה ביום שישי 15\.1\.2027[^<`$]*", "${esc(TRIP.startTxt||'יוצאים ב־'+dDM(T0)+'.'+T0.slice(0,4)+(TRIP.startT?' בשעה '+TRIP.startT:''))}")
sub("Math.min(22,Math.floor((now-at('2027-01-15','00:00','IL'))/864e5)+1)", "Math.min(TD,Math.floor((now-at(T0,'00:00','IL'))/864e5)+1)")
sub("יום ${dn} מתוך 22 · היום: ${esc(DAYS[dn-1].loc)} · נחיתה בארץ ב־5.2 בשעה 10:35", "יום ${dn} מתוך ${TD}${DAYS[dn-1]?' · היום: '+esc(DAYS[dn-1].loc):''} · ${esc(TRIP.endTxt||'חוזרים ב־'+dDM(T9)+(TRIP.endT?' בשעה '+TRIP.endT:''))}")
sub("doc:o.doc&&o.doc!=='north'?o.doc:''", "doc:o.doc||''")
sub("+' · '+AMT[c[1]],", "+(AMT[c[1]]?' · '+AMT[c[1]]:''),")
rx(r" out\.push\(\{t:at\('2027-01-17'.*?pay:1\}\);\n", " PAYX.forEach(x=>out.push({t:at(x.d,x.t||'09:00',x.tz||TRIP.main),x:x.x,d:x.d,tm:'',tz:x.tz||TRIP.main,doc:x.doc||'',pay:1}));\n")
const('EIR', "const EIR=[[/טיסה|נחיתה/,'plane'],[/רכבת|מטרו/,'train'],[/ספידבוט|מעבורת|שייט|סירה|סירות|הפלגה/,'boat'],[/הסעה|נסיעה|מונית|איסוף/,'car'],[/חב״ד/,'candle'],[/ארוח|צהריים|אוכל|מסעדה/,'food'],[/חיוב|תשלום/,'card'],[/צ׳ק־אין|לינה|מלון|Hotel|Resort/,'bed'],[/ג׳יפים/,'jeep'],[/פיל|ספארי/,'elephant'],[/מקדש|הארמון|העיר העתיקה|מוזיאון|מבצר|כנסייה|קתדרלה/,'temple'],[/שוק|קניון|קניות|Market|Mall/,'bag'],[/מסיבה|הופעה/,'music'],[/מפל|מעיינות|רפטינג/,'water'],[/חוף|שנירקול|יום חופשי/,'beach'],[/תצפית|הר |גני|פארק/,'mountain'],[/טיול יום|מסלול|רעיונות|תחנה/,'pin'],[/סיור/,'pin'],[/ערב/,'star']];")
rx(r"o\.fl\?\(o\.fl\.startsWith\('EY'\)\?.*?\+bpChips\(o\.fl\):o\.doc\?", "o.fl?(o.tk||(o.doc?[[o.doc,'כרטיס טיסה']]:[])).map(q=>`<button class=\"chip doc\" data-doc=\"${esc(q[0])}\">${esc(q[1])}</button>`).join('')+bpChips(o.fl):o.doc?")
sub("...(o.pl||[]).map(k=>`<button class=\"chip pl\"", "...(o.pl||[]).filter(k=>P[k]).map(k=>`<button class=\"chip pl\"")
sub("...(o.rec||[]).map(k=>`<button class=\"chip pl rec\"", "...(o.rec||[]).filter(k=>P[k]).map(k=>`<button class=\"chip pl rec\"")
sub("...(o.pl||[]).filter(k=>P[k].rl)", "...(o.pl||[]).filter(k=>P[k]&&P[k].rl)")
sub("esc(HOTELN[D.h])", "esc(HOTELN[D.h]||D.h)")
sub("<ul class=\"ev\">${ev}</ul></article>`}).join('');", "<ul class=\"ev\">${ev}</ul></article>`}).join('')||emptyBox('הלו״ז עוד ריק','כאן יופיע לוח הזמנים, יום אחר יום.');")


# ───────────────────────── docs ─────────────────────────
sub("['nor','טיול צפון']", "['tour','סיורים וכרטיסים']")
rx(r"(?<=[,{])nor:'<", "tour:'<", src.count(",nor:'<") + src.count("{nor:'<"))
sub("nor:'jeep',north:'jeep',", "tour:'jeep',")
const('payOf', "const payOf=id=>PAY[id]||PAY[(id.match(/^(?:en-)?hotel-(\\w+)$/)||[])[1]];")
sub("</div>`:''}</button>`).join('');\n}\n$('cats')", "</div>`:''}</button>`).join('')||emptyBox('אין כאן מסמכים עדיין','אישורי ההזמנה ייכנסו כאן כשנבנה את הטיול.');\n}\n$('cats')")
sub("טיול תאילנד ינואר 2027',APP_URL+'#doc-'", "'+TNM,APP_URL+'#doc-'")
rx(r"'https://claude\.ai/artifact/QDfJEr43dox9NRhsvyGp2C'", "(TRIP.url||location.href.split('#')[0])")
sub("const offNew=", "const OFF_PDF=TRIP.offPdf,OFF_VER=TRIP.offVer,OFF_TS=Date.parse(TRIP.offTs)||0;const offNew=")

# ───────────────────────── places ─────────────────────────
sub("let dest=store.get('dest','bkk');", "let dest=store.get('dest','');if(!DEST.some(d=>d.id===dest))dest=(DEST[0]||{}).id||'';")
sub("function renderPlaces(){\n", "function renderPlaces(){\n if(!DEST.length){$('dests').innerHTML='';$('pmode').innerHTML='';$('placelist').innerHTML=emptyBox('אין כאן מקומות עדיין','המקומות שבמסלול ועד 15 מקומות מומלצים לכל יעד ייכנסו כאן.');return}\n")
sub("${esc(D.n)} · ${p.m?'במסלול שלכם'", "${D?esc(D.n)+' · ':''}${p.m?'במסלול שלכם'")

# ───────────────────────── currency ─────────────────────────
sub("const RATE0={r:10.3528474,at:'2026-12-08T10:23:00Z'};", "const RATE0={r:+TRIP.rate||0,at:TRIP.rateAt||''};")
sub("let FX=FX0;\n", "let FX=FX0;\n/* בלי שער ידני: לפי טבלת השערים */\nfunction rateFx(){if(RATE.r&&!RATE.fx)return;const E=FX.e;RATE={r:CUR==='ILS'?1:E[CUR]&&E.ILS?E[CUR]/E.ILS:1,at:FX.d+'T12:00:00Z',fx:1}}\n")
sub("KP+'fx')||'null');if(c&&c.e&&c.e.ILS)FX=c}catch(e){}", "KP+'fx')||'null');if(c&&c.e&&c.e.ILS)FX=c}catch(e){}\nrateFx();")
sub("e:Object.assign({EUR:1},j.rates)};try{", "e:Object.assign({EUR:1},j.rates)};rateFx();try{")
sub("if(isec==='conv')renderInfo()}if(r>5&&r<20&&v.at)", "rateFx();if(isec==='conv')renderInfo()}if(r>0&&v.at)")
sub("?ADM.cur:'THB')", "?ADM.cur:CUR)")
sub("if(a==='THB'&&b==='ILS')return v/RATE.r;if(a==='ILS'&&b==='THB')return v*RATE.r;", "if(a===CUR&&b==='ILS')return v/RATE.r;if(a==='ILS'&&b===CUR)return v*RATE.r;")
sub("const pri=['ILS','THB','USD','EUR','GBP'];", "const pri=[...new Set(['ILS',CUR,'USD','EUR','GBP'])];")
sub("const thb=(A==='THB'&&B==='ILS')||(A==='ILS'&&B==='THB');", "const thb=!RATE.fx&&((A===CUR&&B==='ILS')||(A==='ILS'&&B===CUR));")
sub("function cstEst(c){return c.h?c.h*CBASE/RATE.r:c.b?c.b/RATE.r:c.v}", "const CBASE=+TRIP.rateBase||0;\nfunction cstEst(c){return c.h?(CBASE?c.h*CBASE/RATE.r:c.h):c.b?c.b/RATE.r:c.v}")
sub("else if(x.t==='h'){const thb=c.h*CBASE", "else if(x.t==='h'&&!CBASE)tag='<span class=\"ctag\">לא שולם</span>';\n  else if(x.t==='h'){const thb=c.h*CBASE")
sub("${Math.round(thb).toLocaleString('en-US')} באט בשער", "${Math.round(thb).toLocaleString('en-US')} ${CUN} בשער")
sub("${c.b.toLocaleString('en-US')} באט לפי שער", "${c.b.toLocaleString('en-US')} ${CUN} לפי שער")
sub(" return `<div class=\"box\" style=\"grid-column:1/-1\"><h3>${ico('coin','h')}עלויות לזוג</h3>", " if(!CST.length)return emptyBox(ico('coin','h')+'עלויות','כאן יופיעו העלויות לפי המסמכים: מה שולם ומה נשאר לשלם.');\n return `<div class=\"box\" style=\"grid-column:1/-1\"><h3>${ico('coin','h')}עלויות ${esc(TRIP.costUnit)}</h3>")
sub("טיסות, הסעות ומעבורות כבר שולמו. המלונות מחושבים מחדש כל יום לפי שער הבאט של היום (1 ₪ = ${R.toFixed(2)} באט, עודכן ${W}).", "${CBASE?'המלונות מחושבים מחדש כל יום לפי השער של היום':'סכומים במטבע המקומי מחושבים לפי השער של היום'} (1 ₪ = ${R.toFixed(R<1?4:2)} ${CUN}${W?', עודכן '+W:''}).")
sub("<b>סה״כ לזוג</b>", "<b>סה״כ ${esc(TRIP.costUnit)}</b>")
sub(" · לשני הזוגות כ־${nis(tot*2)}", "${TRIP.costUnits>1?' · לכל הקבוצה כ־'+nis(tot*TRIP.costUnits):''}")
sub("שדות לסכום (לזוג)", "שדות לסכום (${esc(TRIP.costUnit)})")
sub("['עלות משוערת לזוג',COST[0][1]+' (לא מחיר סופי)']", "...(CST.length?[['עלות משוערת '+TRIP.costUnit,nis(CST.reduce((a,c)=>a+cstVal(c).v,0))+' (לא מחיר סופי)']]:[])")
sub("<th>שער הבאט</th>", "<th>שער המטבע</th>")
sub("שער הבאט והגלריה", "שער המטבע והגלריה", 2)

# ───────────────────────── info sections ─────────────────────────
sub("'רשימת ציוד · טיול תאילנד ינואר 2027\\n'", "'רשימת ציוד · '+TNM+'\\n'")
sub("ביטויים בתאילנדית · ${n}", "ביטויים ב${esc(LANGH)} · ${n}")
sub("גבר מסיים משפט ב״קְרַפּ״ ואישה ב״קָה״, כדי להישמע מנומסים. אפשר להראות לנהג או למוכר את הכתב התאילנדי", "${TRIP.phrNote?esc(TRIP.phrNote)+' ':''}אפשר להראות לנהג או למוכר את הכתב המקומי")
sub("function secPhr(){", "function secPhr(){if(!PHR.length)return emptyBox(ico('phone')+'ביטויים בשפה המקומית','כאן יופיעו ביטויים שימושיים בשפת היעד, עם תעתיק והשמעה.');")
sub("if(isec==='phr'){const i=$('pq');", "if(isec==='phr'&&$('pq')){const i=$('pq');")
sub('lang="th"', 'lang="${esc(TRIP.lang)}"', 2)
sub("u.lang='th-TH'", "u.lang=TRIP.lang||'en-US'", 2)
sub("function secTrans(){return `", "function secTrans(){if(!TRANS.length)return emptyBox(ico('car','h')+'תחבורה ביעד','כאן יופיעו מוניות, אפליקציות, רכבות והשכרת רכב, עם מחירים משוערים.');return `")
sub("תחבורה בתאילנד</h3>", "תחבורה${esc(TIN)}</h3>")
sub("ico(TRI[g[0]]||'pin','h')", "ico(g[2]||'pin','h')")
rx(r"function hospNow\(\)\{.*\}\n", "function hospNow(){const t=todayKey();if(t<T0||t>T9)return '';const D=DAYS.find(x=>x.d===t);return D&&D.dest?D.dest:''}\n")
sub("function secHosp(){const now=hospNow();", "function secHosp(){if(!HOSP.length)return '';const now=hospNow();")
sub("(b.k===now)-(a.k===now)", "(b.d===now)-(a.d===now)")
sub("${g.k===now?", "${g.d===now?", 2)
sub("באמבולנס: 1669. בבתי", "${AMBUL?'אמבולנס: '+AMBUL+'. ':''}בבתי")
block("  ${R('משטרת תיירים (אנגלית)'", " <div class=\"box\"><h3>${ico('alert','h')}כרטיס רפואי", """  ${EMERG.map(r=>R(esc(r[0]),esc(r[1]),r[2],r[3]?esc(r[3]):'')).join('')}
  ${R('חמ״ל משרד החוץ','Israel MFA Situation Room','+972 2 530 3155')}${EMERG.length?'':'<p style="font-size:13px;color:var(--mu);margin:6px 0 0">מספרי החירום של היעד ייכנסו כאן כשנבנה את הטיול.</p>'}</div>
""")
sub("ויש תצוגה באנגלית ובתאילנדית להצגה", "ויש תצוגה באנגלית${TRIP.langHe?' וב'+esc(TRIP.langHe):''} להצגה")
block(" <div class=\"box\" style=\"grid-column:1/-1\"><h3>${ico('alert','h')}נציגות ישראל", "+secInsHot()+secHosp()}", """ ${EMB.note||EMB.rows.length||COMM.length?`<div class="box" style="grid-column:1/-1"><h3>${ico('alert','h')}נציגות ישראל${en('Embassy of Israel')}</h3>
  ${EMB.note?`<p style="font-size:14px;color:var(--mu);margin:0 0 8px">${esc(EMB.note)}</p>`:''}
  ${EMB.rows.length?`<div class="hgrp now"><b>בכל היעדים${en('All destinations')}</b>${EMB.rows.map(h=>R(esc(h[0]),esc(h[1]),h[2],(h[3]?esc(h[3]):'')+(h[4]?mp(h[4]).replace(/^ · /,h[3]?' · ':''):''))).join('')}</div>`:''}
  ${COMM.map(g=>`<div class="hgrp"><b>${esc(g[0])}${en(esc(g[1]))}</b>${g[2].map(h=>R(esc(h[0]),esc(h[1]),h[2],(h[3]?esc(h[3]):'')+(h[4]?mp(h[4]).replace(/^ · /,h[3]?' · ':''):''))).join('')}</div>`).join('')}</div>`:''}
 ${Object.keys(HTEL).length?`<div class="box"><h3>${ico('phone','h')}טלפוני המלונות${en('Hotels')}</h3>${Object.entries(HTEL).map(h=>`<div class="row"><div>${esc(HOTELN[h[0]]||h[0])}</div>${telA(h[1])}</div>`).join('')}</div>`:''}`""")
block("function secTips(){", "const SOSD=[", """function secTips(){const L=a=>'<ul>'+a.map(x=>`<li>${x}</li>`).join('')+'</ul>';return secTipArch()+(ALERTS.length?`<div class="box alert"><h3>${ico('alert','h')}לתשומת לב</h3>${L(ALERTS)}</div>`:'')+(TIPS.length?`<div class="box"><h3>${ico('bulb','h')}טיפים</h3>${L(TIPS)}</div>`:'')}
""")
const('SOSD', r"""const SOSD=[
 ['bag','מטענים, סוללות ומטען נייד בטיסה','Power banks & batteries on flights',[
  '<b>מטען נייד (פאוור בנק) וסוללות רזרביות רק בתיק היד</b>, אסור במזוודה שנשלחת לבטן המטוס.',
  '<b>הרבה חברות תעופה אוסרות להשתמש במטען נייד במהלך הטיסה</b>, לא להטעין איתו ולא להטעין אותו. בודקים את הכללים של החברה שלכם לפני הטיסה.',
  'בדרך כלל מותר עד 100Wh (בערך 27,000mAh). בין 100 ל־160Wh רק באישור מראש מחברת התעופה, ויש חברות שמגבילות גם את מספר המטענים לנוסע.',
  '<b>חייב להיות כתוב על המטען</b> הקיבולת (Wh או mAh). מטען בלי סימון ברור עלול להיות מוחרם בבידוק.',
  'בטיסה המטען נשאר בכיס המושב או עליכם, <b>לא בתא העליון</b>. אם משהו מתחמם או מעלה עשן, קוראים מיד לצוות.',
  'כדאי להטעין הכל עד הסוף לפני היציאה לשדה, ולהביא כבל ארוך ומטען קיר.']],
 ...SOSX,
 ['plane','עיכוב או ביטול בטיסות מישראל ואליה','Flights to and from Israel',[
  'על כל טיסה שיוצאת מישראל או נוחתת בה חל חוק שירותי תעופה הישראלי, גם בחברה זרה.',
  '<b>עיכוב של 2 שעות ומעלה:</b> מזון, שתייה ותקשורת.',
  '<b>עיכוב של 5 שעות ומעלה:</b> אפשר לבקש החזר מלא במקום לטוס. כשממשיכים לחכות, מגיעים גם מלון והסעות אם צריך לחכות ללילה.',
  '<b>עיכוב של יותר מ־8 שעות נחשב ביטול:</b> החזר או כרטיס חלופי, ופיצוי כספי לפי מרחק: 1,530 ₪ (עד 2,000 ק״מ), 2,450 ₪ (2,000 עד 4,500 ק״מ), 3,670 ₪ (מעל 4,500 ק״מ). הסכומים מתעדכנים, אז בודקים באתר כל זכות.',
  'אין פיצוי כספי בנסיבות מיוחדות שאינן בשליטת החברה, כמו סגירת שדה, מצב ביטחוני או מזג אוויר קיצוני.',
  'בכל עיכוב שגרם לכם הוצאות (מלון שהפסדתם, הסעה, מעבורת שפספסתם), שומרים קבלות. לפי אמנת מונטריאול, חברת התעופה אחראית לנזק מוכח של עד 6,303 SDR, בערך 8,500 דולר.']],
 ['bag','מזוודה שאבדה, התעכבה או ניזוקה','Lost, delayed or damaged baggage',[
  '<b>לא יוצאים מאזור המסועים בלי לדווח.</b> ניגשים לדלפק Lost &amp; Found של חברת התעופה ומקבלים טופס PIR עם מספר תיק. מצלמים אותו.',
  'בטופס הדיווח של האפליקציה ("המזוודה שלי" בחלון של כל שם) כבר יש תמונות, תווית, תיאור וכתובת למסירה. מציגים אותו לפקיד.',
  '<b>מזוודה שהתעכבה:</b> קונים רק מה שהכרחי (בגדים, היגיינה, מטען), ושומרים כל קבלה. מגישים תביעה בכתב עד 21 יום מהיום שהמזוודה הגיעה.',
  '<b>מזוודה שניזוקה:</b> מדווחים לפני היציאה מהשדה, מצלמים את הנזק, ומגישים תביעה בכתב עד 7 ימים.',
  '<b>מזוודה שלא נמצאה:</b> אחרי 21 יום היא נחשבת אבודה. מגישים רשימת תכולה עם קבלות או הערכות שווי.',
  '<b>תקרת הפיצוי</b> בטיסה בינלאומית (אמנת מונטריאול, מ־28.12.2024): עד 1,519 SDR לנוסע, בערך 2,000 דולר. על כל מה שמעבר, פונים לביטוח הנסיעות.',
  'בטיסה עם החלפת מטוס, מדווחים לחברה שהפעילה את הטיסה האחרונה.',
  'לביטוח שולחים: טופס PIR, כרטיס עלייה ותווית מזוודה, קבלות על הוצאות, ומכתב התשובה של חברת התעופה.']],
 ['anchor','מעבורות, רכבות והסעות','Ferries, trains and transfers',[
  'בעיה במזוודה במעבורת או ברכבת: מדווחים מיד במשרד החברה, עוד לפני היציאה מהמקום, ומבקשים אישור בכתב עם תאריך ומספר הכרטיס.',
  'נסיעה בוטלה: מבקשים מעבר ליציאה הבאה או החזר, ומעדכנים מיד את המלון ואת ההסעה ההמשכית.',
  'הסעה שהוזמנה לא הגיעה: מחכים 15 דקות, ופונים לשירות הלקוחות של מי שדרכו הזמנתם. מונית חלופית: שומרים קבלה, כדי לבקש החזר.']],
 ['alert','דרכון, טלפון או ארנק שאבדו','Lost passport, phone or wallet',[
  '<b>דרכון:</b> מדווחים במשטרה המקומית ומבקשים אישור דיווח. אחר כך פונים לנציגות ישראל (הפרטים ב"טלפונים וחירום") או לחמ״ל משרד החוץ, +972 2 530 3155. מביאים את אישור המשטרה, תמונות פספורט וצילום הדרכון (שמור באפליקציה).',
  '<b>כרטיס אשראי:</b> חוסמים מיד דרך אפליקציית חברת האשראי או במספר שבאתר שלה. אחר כך מדווחים לביטוח.',
  '<b>טלפון:</b> מסמנים אותו כאבוד ב־Find My או ב־Find My Device, ומבקשים מהספק לחסום את הסים.',
  'בכל אובדן או גניבה, הביטוח דורש אישור משטרה. בלעדיו לרוב אין תביעה.']],
 ['shield','ביטוח הנסיעות','Travel insurance',[
  'לפני טיפול רפואי, ואם אפשר, מתקשרים קודם למוקד של חברת הביטוח. המספר מופיע ב"טלפונים וחירום" ובחלון "ביטוח" של כל שם.',
  'שומרים כל קבלה, סיכום רפואי באנגלית ומרשמים. בלעדיהם קשה לקבל החזר.']]];""")
rx(r"(const SOSSRC=\[).*?(\['תקרות אמנת מונטריאול)", lambda m: m.group(1) + "...SOSXS," + m.group(2))
sub("המידע נכון לדצמבר 2026. בכל מקרה", "הכללים משתנים, אז בודקים שוב לפני הטיסה. בכל מקרה")
sub("function secQr(){return `", "function secQr(){if(!QRD.length)return emptyBox(ico('coin','h')+'תשלום בקוד QR','כאן יופיע איך משלמים ביעד בסריקת קוד, ומה עובד עם כרטיס ישראלי.');return `")
sub("איך משלמים בסריקת קוד בתאילנד, ומה עובד עם כרטיס ישראלי. המידע נכון לדצמבר 2026.", "איך משלמים בסריקת קוד${esc(TIN)}, ומה עובד עם כרטיס ישראלי.")
sub("['TKS','Thai Kashrut Services, ההשגחה המקומית בתאילנד (בפיקוח הרב יוסף כנטור)'],", "")
sub("כשר בתאילנד <span class=\"en\" dir=\"ltr\">Kosher in Thailand</span>", "כשר${esc(TIN)} <span class=\"en\" dir=\"ltr\">Kosher${TRIP.placeEn?' in '+esc(TRIP.placeEn):''}</span>")
sub("רוב המקומות הכשרים פועלים דרך בתי חב״ד, בהשגחת הרב יוסף כנטור. שעות", "${KINTRO?esc(KINTRO)+' ':''}שעות")
sub("<li>ברשתות Villa Market, Tops ו־Gourmet Market יש הרבה מוצרים מיובאים עם השגחה, וב־The Kosher Place ובבתי חב״ד יש מוצרים מישראל.</li>", "${KNOTES.map(x=>`<li>${x}</li>`).join('')}")
rx(r"<li>ל־Thai Kashrut יש.*?</li>", "")
sub("<li>זהירות ממוצרים מקומיים בלי סמל: הרבה מאוד מנות ורטבים בתאילנד מכילים רוטב דגים, רוטב צדפות או משחת שרימפס.</li>", "<li>זהירות ממוצרים מקומיים בלי סמל: בודקים את רשימת הרכיבים, גם ברטבים ובמאפים.</li>")
rx(r"\n <div class=\"box\"><h3>\$\{ico\('bulb'\)\}מקורות</h3><ul><li><a href=\"https://www\.jewishthailand.*?</ul></div>`\}", "\n ${KOSH.length?'':emptyBox('מקומות כשרים ביעד','מסעדות, חנויות ובתי חב״ד לפי יעד ייכנסו כאן.')}${KSRC.length?`<div class=\"box\"><h3>${ico('bulb')}מקורות</h3><ul>${KSRC.map(([t,u])=>`<li><a href=\"${u}\" target=\"_blank\" rel=\"noopener\">${esc(t)}</a></li>`).join('')}</ul></div>`:''}`}")

# ───────────────────────── weather, boarding passes ─────────────────────────
sub("return D&&D.dest?D.dest:'bkk'}", "return D&&D.dest?D.dest:(DEST[0]||{}).id}")
sub("DEST.find(d=>d.id===wxd);const rows=wxd==='me'?WXM.rows.slice(0,7):wxRows(wxd);", "DEST.find(d=>d.id===wxd);if(!D){$('wx').style.display='none';return}$('wx').style.display='';const rows=wxd==='me'?WXM.rows.slice(0,7):wxRows(wxd);")
sub("esc(d.id==='cnx'?'צ׳אנג מאי':d.n)", "esc(d.n)")
sub("WX.d[WXG[id]]", "WX.d[id]")
sub("(WXG[wxd]==='isl'?' (אזור קוסמוי)':'')+' · Met Office", "' · Met Office")
sub("BPF.forEach(f=>SK['bp'+f]=", "Object.keys(FLR).forEach(f=>SK['bp'+f]=")
sub("/^b(ey|pg)\\d+_[a-z]+$/", "/^b[a-z0-9]{3,8}_[a-z]+$/")
sub("${f.startsWith('EY')?' (באתיחאד נפתח 30 שעות לפני הטיסה)':' (בדרך כלל 24 שעות לפני הטיסה)'}", "${esc(' ('+(BPNOTE[f.slice(0,2)]||'בדרך כלל 24 שעות לפני הטיסה')+')')}")

# ───────────────────────── forms, OCR, examples ─────────────────────────
for a, b, n in [
    ("לדוגמה: 15.4.2027", "לדוגמה: 15.4.2031", 1), ("לדוגמה: 3.2.2027", "לדוגמה: 3.2.2031", 1), ("לדוגמה: ICONSIAM קומה 2", "לדוגמה: קניון, קומה 2", 1),
    ("'עיר · City','בנגקוק'", "'עיר · City',''", 1), ("לדוגמה: 29.1.2027 10:00", "לדוגמה: 29.1.2031 10:00", 1), ("לדוגמה: 31.1.2027 10:00", "לדוגמה: 31.1.2031 10:00", 1),
    ("לדוגמה: 250 באט ליום", "לדוגמה: 50 ליום", 1), ("לדוגמה: 3,000 באט מזומן", "לדוגמה: סכום במזומן", 1),
    ("'EY404 או Lomprayah'", "'XX123 או שם החברה'", 2), ("'16.1.2027'", "'16.1.2031'", 2), ("'AUH → BKK'", "'TLV → XXX'", 2),
    ("לא הגיעה למסוע ב־BKK, או במזח Mae Haad", "לא הגיעה למסוע בשדה, או נשארה במזח", 1), ("לא הגיעה למסוע ב־BKK, 16.1 בצהריים", "לא הגיעה למסוע בשדה, 16.1 בצהריים", 1),
    ("'EY 123456'", "'XX 123456'", 1), ('(e.g. "EY404", no space)', '(e.g. "XX123", no space)', 1), ('"EY 123456"', '"XX 123456"', 1),
    ("שעון תאילנד וישראל", "שעון היעד וישראל", 1), ("הרצאה של המדריך בצ'אנג מאי", "הרצאה של המדריך", 1), ("למשל: תאילנד ינואר 2027", "למשל: יוון מאי 2031", 1),
    ("בלתי נשכח בתאילנד 🎂", "בלתי נשכח${TIN} 🎂", 1), ("טרופי תאילנדי", "טרופי", 1),
    ("airport staff in Thailand.", "airport staff'+(TRIP.placeEn?' in '+TRIP.placeEn:' abroad')+'.", 1)]:
    sub(a, b, n)
sub("' · Thailand, January 2027'", "' · '+TEN")
sub("'קבלות להחזר מע״מ · Thailand, January 2027'", "'קבלות להחזר מע״מ · '+TEN")
sub("'תיעוד השכרה · Thailand, January 2027'", "'תיעוד השכרה · '+TEN")
sub("'Thailand · January 2027'", "TEN", 2)
sub("tax invoice from Thailand. Read it.", "tax invoice'+(TRIP.placeEn?' from '+TRIP.placeEn:'')+'. Read it.")
sub("rental contract or receipt from Thailand. Read it.", "rental contract or receipt'+(TRIP.placeEn?' from '+TRIP.placeEn:'')+'. Read it.")
sub("(convert Buddhist year 2570 to 2027)", "(convert a Buddhist-calendar year by subtracting 543)", 2)
sub("grand total in THB including VAT", "grand total in '+CUR+' including VAT")
sub("VAT amount in THB as", "VAT amount in '+CUR+' as")
const('AFCITY', "const AFCITY=DEST.map(d=>String(d.en||'').toUpperCase()).filter(Boolean);")
sub("(THB|BAHT|฿|บาท)", "([A-Z]{3}|BAHT|[฿€$£¥]|บาท)", 2)
sub("בתאילנד צריך גם את הרישיון המקומי וגם רישיון בינלאומי, ולקטנוע גם דרגת אופנוע.", "בהרבה מדינות צריך גם את הרישיון המקומי וגם רישיון בינלאומי, ולקטנוע גם דרגת אופנוע.")

# ───────────────────────── VAT ─────────────────────────
sub("סכום כולל מע״מ (באט) · Total THB", "סכום כולל מע״מ · Total")
sub("מע״מ בקבלה (באט) · VAT','אם לא כתוב, מחושב 7/107'", "מע״מ בקבלה · VAT','אם לא כתוב, מחושב לפי אחוז המע״מ'")
const('PP10', "const VR=VAT.pct?VAT.pct/(100+VAT.pct):0,VMIN=+VAT.min||0,VFORM=VAT.form||'החזר';\nconst PP10=['לא בדקתי','יש טופס '+VFORM,'טופס דיגיטלי','אין טופס'];")
sub("rNum(m.total)*7/107", "rNum(m.total)*VR")
sub("||0)>=2000}}", "||0)>=VMIN}}")
sub("(2,000 באט ומעלה בחנות ביום)", "${VMIN?'('+fmt(VMIN,0)+' '+CUN+' ומעלה בחנות ביום)':''}")
sub("${fmt(tot,0)} באט</div>", "${fmt(tot,0)} ${CUN}</div>")
sub("${fmt(okT,0)} באט", "${fmt(okT,0)} ${CUN}")
sub("${fmt(okV,0)} באט", "${fmt(okV,0)} ${CUN}")
sub("${okT&&okT<5000?'<p style=\"font-size:13px;color:var(--mu)\">מינימום לכל הטיול: 5,000 באט. עוד לא הגעתם אליו.</p>':''}", "${okT&&okT<VAT.minTrip?`<p style=\"font-size:13px;color:var(--mu)\">מינימום לכל הטיול: ${fmt(VAT.minTrip,0)} ${CUN}. עוד לא הגעתם אליו.</p>`:''}")
sub("<th>פריטים</th><th>באט</th>", "<th>פריטים</th><th>${CUN}</th>")
sub("'מתחת ל־2,000 באט בחנות ביום'", "'מתחת למינימום בחנות ביום'")
sub("עובר את מינימום 2,000 באט מאותה חנות באותו יום.", "עובר את המינימום מאותה חנות באותו יום.")
sub("fmt(rNum(m.total),0)+' באט'", "fmt(rNum(m.total),0)+' '+CUN")
sub("fmt(rVat(m),0)+' באט'", "fmt(rVat(m),0)+' '+CUN")
sub("['THB',120]", "[CUR,120]")
sub("${fmt(tot,0)} THB · VAT ${fmt(vat,0)} THB", "${fmt(tot,0)} ${CUR} · VAT ${fmt(vat,0)} ${CUR}")
sub("'✓ = at least 2,000 THB at the same store on the same day (eligible). Receipt photos on the following pages.'", "(VMIN?`✓ = at least ${fmt(VMIN,0)} ${CUR} at the same store on the same day (eligible). `:'')+'Receipt photos on the following pages.'")
sub("${fmt(rNum(r.total),0)} THB`", "${fmt(rNum(r.total),0)} ${CUR}`")
sub("'קבלות החזר מעמ - תאילנד 2027.pdf'", "`קבלות החזר מעמ - ${TNM}.pdf`")
block("function secVat(){", "function bindVat(){", """function secVat(){const li=a=>'<ul>'+a.map(x=>`<li>${x}</li>`).join('')+'</ul>';if(!VAT.on)return emptyBox(ico('coin','h')+'החזר מע״מ לתיירים','כאן יופיעו כללי ההחזר של היעד, אם יש, ומחשבון. קבלות אפשר לשמור כבר עכשיו במסמכים ← החזר מע״מ.');
 const B=(i,t,a)=>a.length?`<div class="box"><h3>${ico(i,'h')}${t}</h3>${li(a)}</div>`:'';
 return `<div class="box" style="grid-column:1/-1"><h3>${ico('coin','h')}החזר מע״מ לתיירים (VAT Refund)</h3>${VAT.src?`<span class="note">${esc(VAT.src)}</span>`:''}
 <p>${VAT.intro}</p>
 <div class="conv" style="display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end;margin-top:8px"><div style="flex:1 1 150px"><label for="vatin">סכום הקנייה (${CUN}, כולל מע״מ)</label><input id="vatin" type="number" inputmode="decimal" min="0" placeholder="לדוגמה: 1000"></div><div style="flex:1 1 150px" id="vatout" aria-live="polite"></div></div></div>
 ${B('bag','תנאים בזמן הקנייה',VAT.buy)}${B('plane','בשדה, ביום היציאה',VAT.exit)}${B('bulb','טיפים',VAT.tips)}`}
""")
sub("const r=v*7/107;o.innerHTML=v<2000?'<span style=\"font-size:14px;color:var(--mu)\">מתחת ל־2,000 באט מאותה חנות ביום, אין החזר.</span>'", "const r=v*VR;o.innerHTML=v<VMIN?`<span style=\"font-size:14px;color:var(--mu)\">מתחת ל־${fmt(VMIN,0)} ${CUN} מאותה חנות ביום, אין החזר.</span>`")
sub("${fmt(r,0)} באט · ₪", "${fmt(r,0)} ${CUN} · ₪")

# ───────────────────────── medical card ─────────────────────────
rx(r"\['nm','Name','ชื่อ'\].*?\['note','Notes','หมายเหตุ'\]\]", "['nm','Name'],['pno','Passport no.'],['pct','Country'],['blood','Blood type'],['allergy','Allergies'],['cond','Medical conditions'],['lim','Disabled'],['meds','Current medications'],['ice','Emergency contact'],['icet','Mobile'],['note','Notes']].map(l=>[l[0],l[1]+ML(l[0])])", 2)
sub("[l[1]+' · '+l[2],String(meta[l[0]])]", "[l[1],String(meta[l[0]])]")
sub("<span>${l[1]} · ${l[2]}</span>", "<span>${l[1]}</span>")
sub("'Medical / travel insurance · ประกันสุขภาพ / การเดินทาง'", "'Medical / travel insurance'+ML('ins')")
sub("'บัตรข้อมูลทางการแพทย์ · Israeli tourist · นักท่องเที่ยวชาวอิสราเอล'", "[TRIP.med.title,'Israeli tourist',TRIP.med.tourist].filter(Boolean).join(' · ')")
sub("'Disabled ID card · บัตรคนพิการ'", "'Disabled ID card'+ML('dis')")
sub("MEDICAL CARD · บัตรข้อมูลทางการแพทย์", "MEDICAL CARD${ML('title')}")
sub("Israeli tourist · นักท่องเที่ยวชาวอิสราเอล</div>", "Israeli tourist${ML('tourist')}</div>")
sub("Travel insurance · ประกันการเดินทาง", "Travel insurance${ML('ins')}")
sub("Medical insurance document · เอกสารประกันสุขภาพ</button></div>'", "Medical insurance document'+ML('insdoc')+'</button></div>'")
sub("Disabled ID card · บัตรคนพิการ</span><div id=\"disen\"", "Disabled ID card'+ML('dis')+'</span><div id=\"disen\"")
sub("'מרשמי תרופות · Prescriptions · ใบสั่งยา'", "'מרשמי תרופות · Prescriptions'+ML('rx')")
sub("להצגה בתאילנד (English)", "להצגה בחו״ל (English)")
sub("Disabled ID card · บัตรคนพิการ (", "Disabled ID card${ML('dis')} (")
sub("Medical insurance · ประกันสุขภาพ (", "Medical insurance${ML('ins')} (")
for th, k in [('ชื่อ', 'nm'), ('กรุ๊ปเลือด', 'blood'), ('ประวัติการแพ้', 'allergy'), ('โรคประจำตัว', 'cond'), ('ความพิการ', 'lim'), ('ยาที่ใช้ประจำ', 'meds'),
              ('ผู้ติดต่อกรณีฉุกเฉิน', 'ice'), ('มือถือ', 'icet'), ('หมายเหตุ', 'note')]:
    sub(" · " + th + "'", "'+ML('" + k + "')")

sub("d<DAYS[0].d||d>DAYS[DAYS.length-1].d", "d<T0||d>T9")
sub('min="${DAYS[0].d}" max="${DAYS[DAYS.length-1].d}" value="${DAYS[0].d}"', 'min="${T0}" max="${T9}" value="${T0}"')

# ───────────────────────── names of the trip in shares, files, pictures ─────────────────────────
sub("||'תאילנד ינואר 2027'", "||TNM", src.count("||'תאילנד ינואר 2027'"))
sub("ADM.trip.name:'תאילנד ינואר 2027'", "ADM.trip.name:TNM", 2)
sub("'תאילנד ינואר 2027 · תצוגה'", "TNM+' · תצוגה'")
sub("הטיול שלנו לתאילנד (צפייה", "הטיול שלנו${TRIP.place?' ל'+TRIP.place:''} (צפייה")
sub("' מהטיול לתאילנד · '", "' מהטיול · '")
sub("'thailand-'+g.id", "TFILE+'-'+g.id")
sub("`גיבוי גלריה תאילנד 2027 - ${stamp}", "`גיבוי גלריה ${TNM} - ${stamp}")
sub("app:'thailand-2027'", "app:TFILE")
sub("`טיול תאילנד ינואר 2027 - ${OFF_VER}.pdf`", "`${TNM} - ${OFF_VER}.pdf`")
sub("'thailand-2027-summary.'", "TFILE+'-summary.'")
sub("`thailand-2027-album-", "`${TFILE}-album-", src.count("`thailand-2027-album-"))
sub("fillText('תאילנד',", "fillText(TRIP.place||'הטיול שלנו',", src.count("fillText('תאילנד',"))
sub("fillText('ינואר 2027',", "fillText(TRIP.when,", src.count("fillText('ינואר 2027',"))
sub("'תאילנד 15.1 – 5.2.2027'", "[TRIP.place,DRNG].filter(Boolean).join(' ')", 2)
sub("fillText('15.1 – 5.2.2027',", "fillText(DRNG,")
sub("'רונן, עמית, גדי והולי · תאילנד 15.1 – 5.2.2027'", "[NMS(),TRIP.place,DRNG].filter(Boolean).join(' · ')")
sub("'תאילנד · ינואר 2027'", "TNMD")
sub("const dates='15.01.2027 – 05.02.2027';", "const dates=DRNG;")
rx(r"return `בין 15 בינואר ל־5 בפברואר 2027 יצאנו, \$\{nm\}, ל־\$\{s\.days\} ימים של הרפתקה בתאילנד\.\\n.*?לסיום מושלם\.\\n",
   "const sn=STOPS.map(x=>x.n);const nd=d=>Number(d.slice(8))+' ב'+HEM[+d.slice(5,7)-1];return `בין ${nd(T0)} ל־${nd(T9)} ${T9.slice(0,4)} יצאנו, ${nm}, ל־${s.days} ימים של הרפתקה${TIN}.\\n${sn.length>1?'התחלנו ב'+sn[0]+(sn.length>2?', המשכנו דרך '+sn.slice(1,-1).join(', '):'')+' וסיימנו ב'+sn[sn.length-1]+'.\\n':''}")
sub("'5 יעדים · 3 מדינות כולל מעבר'", "[DEST.length+' יעדים',TRIP.countries?TRIP.countries+' מדינות כולל מעבר':''].filter(Boolean).join(' · ')")
rx(r" const R=\[\['בנגקוק','16–17\.1'.*?\]\];\n", " const RK=['temple','mountain','beach','sunset','pin','star'];const R=STOPS.map((x,i)=>[x.n,dDM(x.d)+'–'+dDM(isoAdd(x.to,1)),RK[i%RK.length],x.id]);\n")
sub("step=(H-top-200)/(R.length-1),cx=W-M-70;", "step=Math.min(420,(H-top-200)/Math.max(1,R.length-1)),cx=W-M-70;")
sub("x.lineTo(cx,top+step*(R.length-1))", "x.lineTo(cx,top+step*Math.max(0,R.length-1))")

# ───────────────────────── daily tip ─────────────────────────
sub("const d0=new Date(Date.UTC(2026,11,10));", "if(!TSET)return [];const d0=new Date(T0A+'T00:00:00Z');")
sub("if(d>tk||d>'2027-02-05')break;", "if(d>tk||d>T9)break;")
sub("if(d<'2027-01-15'){const x=prepTip(d)", "if(d<T0){const x=prepTip(d)")
sub("c=TCULT[d]!=null?PREP[TCULT[d]]:null", "c=cultOf(d)")
rx(r"function prepTip\(tk\)\{.*\}\n", """/* היום הראשון של טיפי ההכנה: הטיפ האחרון ברשימה יוצא ביום שלפני הטיול */
const T0A=isoAdd(T0,-PREPX.length);
const dDiff=(a,b)=>Math.round((Date.parse(a)-Date.parse(b))/864e5);
function prepTip(tk){const n=PREPX.length;let i=dDiff(tk,T0A);if(i<0||!TSET)i=((i%n)+n)%n;const x=PREPX[Math.min(n-1,i)];return [x[1],x[2],x[0]]}
function cultOf(d){if(TCULT[d]!=null)return PREP[TCULT[d]]||null;const i=dDiff(d,T0);return PREP.length&&i>=0?PREP[i%PREP.length]:null}
const CO=COX||(()=>{const o=[];DAYS.forEach((D,i)=>{const p=DAYS[i-1];if(p&&p.h&&p.h!==D.h)o.push(D.d)});return o})();
""")
sub("'טיפ קטן לצוות הניקיון, 20–50 באט'", "'טיפ קטן לצוות הניקיון'+(TRIP.tipCash?', '+TRIP.tipCash:'')")
sub("const i=Math.round((Date.UTC(y,m-1,d)-Date.UTC(2026,11,9))/864e5);", "if(!all.length)return null;const i=Math.round((Date.UTC(y,m-1,d)-Date.parse(T0A))/864e5);")
sub("if(tk>='2027-01-15')return tk;", "if(TSET&&tk>=T0)return tk;")
sub("if(D)return {kind:'day',d:tk,D,", "if(D||TSET&&tk>=T0&&tk<=T9)return {kind:'day',d:tk,D:D||null,")
sub("if(tk>'2027-02-05')return", "if(TSET&&tk>T9)return")
sub(" <div class=\"tipt\"><div><span>${ico('alarm')}השכמה מומלצת", " ${D?`<div class=\"tipt\"><div><span>${ico('alarm')}השכמה מומלצת")
sub("<small>${esc(D.on)}</small></div></div>${DGO[T.d]", "<small>${esc(D.on)}</small></div></div>`:''}${DGO[T.d]")
sub("\n  <div class=\"box tipb\"><h3>${ico('bag','h')}לא לשכוח לקחת היום", "\n  ${D?`<div class=\"box tipb\"><h3>${ico('bag','h')}לא לשכוח לקחת היום")
sub("חשוב לזכור היום</h3>${li(D.x)}</div>`+(TCULT[T.d]!=null&&PREP[TCULT[T.d]]?", "חשוב לזכור היום</h3>${li(D.x)}</div>`:''}`+(cultOf(T.d)?")
sub("${esc(PREPL[TCULT[T.d]]||'הידעת?')}", "${esc(cultOf(T.d)[2]||'הידעת?')}")
sub("${esc(PREP[TCULT[T.d]][0])}", "${esc(cultOf(T.d)[0])}")
sub("${esc(PREP[TCULT[T.d]][1])}", "${esc(cultOf(T.d)[1])}")
sub("עד הטיול: כל יום טיפ להכנות לטיול. מ־15.1 הטיפ יהיה ליום הטיול עצמו, עם טיפ על תאילנד, התרבות והמנהגים.", "עד הטיול: כל יום טיפ להכנות לטיול. ${TSET?'מ־'+dDM(T0):'בזמן הטיול'} הטיפ יהיה ליום הטיול עצמו, עם טיפ על היעד, התרבות והמנהגים.")
sub("const W=thaiWord(tk);body+=`", "const W=dayWord(tk);if(W)body+=`")
sub("function thaiWord(", "function dayWord(")
sub("המילה התאילנדית היומית", "המילה היומית ב${esc(LANGH)}")

# ───────────────────────── sun, shabbat, parasha ─────────────────────────
const('PARASHA', '/* לוח ארץ ישראל, ' + min(parasha)[:4] + '–' + max(parasha)[:4] + ' */\nconst PARASHA=' + json.dumps(parasha, ensure_ascii=False, separators=(',', ':')) + ';')
sub("'הפרשה של השבת שלכם בבנגקוק, 16.1.'", "''")
rx(r"'שבת שירה, וב־23\.1 גם[^']*'", "'שבת שירה: שבת שבה קוראים את שירת הים.'")
sub("'הפרשה של השבת בקוסמוי, 30.1.'", "''")
sub("'השבת הראשונה אחרי החזרה הביתה.'", "''")
sub("בשבת חנוכה קוראים", "כשהפרשה יוצאת בשבת חנוכה קוראים")
sub("'בשלח · שבת שירה':[", "'בשלח':[")
sub("function openParasha(n){const P=PSUM[n]", "Object.assign(PSUM,PSUMX);\nfunction openParasha(n){const P=PSUM[n]")
sub("${S.p?`<button class=\"sunl psh\" data-par", "${S.p&&!PSUM[S.p]?`<span>פרשת השבוע: <b>${esc(S.p)}</b></span>`:S.p?`<button class=\"sunl psh\" data-par")
sub("if(tk>='2027-01-16'&&tk<='2027-02-05'){const d=DAYS.find(x=>x.d===tk);const id=d&&d.dest?d.dest:'bkk';const D=DEST.find(x=>x.id===id);return {n:D.n,lat:D.z,lon:D.x,tz:'Asia/Bangkok',c:18,th:1}}",
    "if(TSET&&tk>=T0&&tk<=T9){const d=DAYS.find(x=>x.d===tk);const D=d&&DEST.find(x=>x.id===d.dest);if(D)return {n:D.n,lat:D.z,lon:D.x,tz:zoneDay(tk),c:18,th:1}}")
sub("עד הטיול לפי העיר שתבחרו, ומ־16.1 אוטומטית לפי היעד של כל יום בתאילנד.", "עד הטיול לפי העיר שתבחרו, ובזמן הטיול אוטומטית לפי היעד של כל יום.")

# ───────────────────────── offline, stats ─────────────────────────
sub("function secOff(){offFetch();const SA=!!window.__SA;", "function secOff(){if(!OFF_PDF)return emptyBox(ico('alert')+'פרטים בלי אינטרנט','כאן יופיע קובץ PDF אחד עם כל הטיול, לשימוש בלי אינטרנט.');offFetch();const SA=!!window.__SA;")
sub("function offFetch(){if(!offPr)", "function offFetch(){if(!OFF_PDF)return Promise.reject();if(!offPr)")
sub("setTimeout(()=>{if(navigator.onLine)offFetch()},4000);", "setTimeout(()=>{if(OFF_PDF&&navigator.onLine)offFetch().catch(()=>{})},4000);")
sub("משפטים בתאילנדית", "ביטויים בשפה המקומית", 2)
sub("(PDF · 7MB)", "(PDF)")
sub("kmIn=fl.filter(x=>x.f.startsWith('EY'))", "intl=x=>(APT[x.r[0]]||[])[3]!==(APT[x.r[1]]||[])[3],nIn=fl.filter(intl).length,kmIn=fl.filter(intl)")
sub(".filter(x=>x.r);\n fl.forEach(", ".filter(x=>x.r&&APT[x.r[0]]&&APT[x.r[1]]);\n fl.forEach(")
sub("return {days:DAYS.length,", "return {nIn,days:DAYS.length,")
sub("['מדינות (כולל מעבר)',3],", "...(TRIP.countries?[['מדינות (כולל מעבר)',TRIP.countries]]:[]),")
sub("' ('+(s.fl.length-4)+' פנים, 4 בינלאומיות)'", "(s.fl.length?' ('+(s.fl.length-s.nIn)+' פנים, '+s.nIn+' בינלאומיות)':'')")
sub("'שבתות בתאילנד'", "'שבתות בטיול'")

sub("k.match(/^b(ey|pg)(\\d+)_([a-z]+)$/))t=`כרטיס עלייה ${mm[1].toUpperCase()}${mm[2]} · ${nm(mm[3])}`", "k.match(/^b([a-z0-9]{3,8})_([a-z]+)$/))t=`כרטיס עלייה ${mm[1].toUpperCase()} · ${nm(mm[2])}`")

# a new trip has no built-in passport file to test a code against: a participant's own code (shared or personal) opens
# the gallery, packing list and documents, mapped to the trip's documents code
sub("async function verifyCode(c){if(!c)return false;if(TCV&&c===TCV)return true;",
    "async function verifyCode(c){if(!c)return false;if(TCV&&c===TCV)return true;try{if(TCV&&await pVerify(curP(),c)){TMAP[c]=TCV;return true}}catch(e){}")

# ───────────────────────── check ─────────────────────────
if errors:
    sys.exit('template not written, app.html changed:\n  ' + '\n  '.join(errors))
LEAK = re.compile(r"ronen|רונן|עמית(?=[^ם])|amit|(?<!ב)גדי(?=[ ,׳'])|gadi|הולי|holly|חג׳ג׳|מלאכי|malachi|bao\.co|thai|תאילנד|תאילנדי|(?<![א-ת])באט(?![א-ת])|(?-i:THB)|BKK|CNX|USM|AUH|בנגקוק|bangkok|צ׳אנג|chiang|"
                  r"קופנגן|phangan|קו טאו|koh |קוסמוי|samui|אבו דאבי|אתיחאד|etihad|\bEY\d|\bPG\d|\bEY\b|טאנה|thana\b|hilton|pathum|duang|resotel|lomprayah|carzen|\+66|2027-0|2026-12-0|"
                  r"th27|QDfJ|supabase\.co|TDAC|promptpay|(?-i:LAYA)|[\u0e00-\u0e7f]", re.I)
ALLOW = re.compile(r"THAILAND'|THAILAND\||ประเทศไทย|תאילנד'\]|באט תאילנדי|THB:|Noto Sans Thai|Thai letters|'Thailand'|\?'Thailand|BAHT")
"""OCR parsers keep Thai receipt words and lists of all countries, currencies: general features, not trip data."""
left = []
for i, line in enumerate(src.split('\n'), 1):
    if re.match(r'\s*(rcp|rnt|med|dl):\(|\s*const (tot|br|d)=|\s*return \{co:\(L|.*const d=afDates\(t\);const inv=|const AFCC|const PARASHA=', line):
        continue
    for m in LEAK.finditer(line):
        w = line[max(0, m.start() - 22):m.end() + 22]
        if not ALLOW.search(w):
            left.append(f'{i}: …{w}…')
if left:
    sys.exit(f'{len(left)} trip details left:\n  ' + '\n  '.join(left[:80]))
out = os.path.join(HERE, 'app.html')
open(out, 'w', encoding='utf-8').write(src)
print('template/app.html written,', len(src) // 1024, 'KB')
