#!/usr/bin/env python3
# Builds status.json for the agent office page from the live agent list + each agent's last report.
import json, subprocess, re, sys, time, datetime

OUT = '/tmp/office/status.json'
LOOKBACK_DAYS = 10

CFG = {
 "Arak UX reviewer": ("مراجعة تجربة أراك", "Arak UX reviewer", "pharmacy",
   "بيراجع أراك بعين صيدلي واقف مستعجل: إيد واحدة، شاشات كبيرة، وحاجات مدفونة — ويقول اللي يتصلّح."),
 "Arak full audit": ("اختبار أراك الشامل", "Arak full audit", "pharmacy",
   "بيختبر أراك من الأول للآخر: الكود والمنطق والحاجات الزايدة، وبيطلّع تقرير بالأخطاء."),
 "Arak: WhatsApp inbox module": ("وارد واتساب أراك", "Arak WhatsApp inbox", "pharmacy",
   "بيبني وارد واتساب جوّه أراك: الـWorker وقاعدة البيانات، وبعدها شاشة المحادثات للصيدلية."),
 "Arak: adopt shortages design": ("تصميم نواقص أراك", "Arak shortages design", "pharmacy",
   "بيحوّل تصميم النواقص الجديد لجوّه أراك نفسه، وبيبني الموديولات اللي تتدمج مع التطبيق."),
 "pharmacy software competitive analysis": ("تحليل منافسي برامج الصيدلية", "Pharmacy software rivals", "pharmacy",
   "بيحلّل برامج الصيدلية المنافسة (زي السهل) ويطلع اللي أراك ناقصه."),
 "pharmacy delivery plan v2": ("خطة التوصيل نسخة ٢", "Delivery plan v2", "pharmacy",
   "بيعيد كتابة خطة توصيل الصيدلية بصفحة واحدة بالمصري: الطلب، المناطق والرسم، مين يوصّل."),
 "Egypt e-invoicing for pharmacies": ("الفاتورة الإلكترونية", "Egypt e-invoicing", "pharmacy",
   "بيجاوب بمصادر حاليّة: الصيدلية في المنصورة ملزمة بالفاتورة الإلكترونية ولا الإيصال، وإيه الخطوات."),
 "pharmacy delivery setup": ("توصيل الصيدلية", "Pharmacy delivery", "pharmacy",
   "بيجهّز خطة توصيل حقيقية للصيدلية: إزاي الطلب يوصل، المناطق والسعر، مين يوصّل، وسجل للطلبات."),
 "Google verification outcome watch": ("توثيق فرع جوجل", "Google verification", "pharmacy",
   "بيراقب توثيق الفرع الجديد على جوجل كل ١٢ ساعة، ومش بيبلّغ غير لو اتأكد أو اترفض."),
 "arak app owner": ("تطبيق أراك", "Arak app owner", "pharmacy",
   "بيشتغل على بنود أراك اللي إسلام وافق عليها، وبيبعت نسخة جديدة كل ما بند يخلص."),
 "pharmacy weekly engine": ("محتوى صفحة الصيدلية", "Pharmacy content engine", "pharmacy",
   "بيجهّز محتوى صفحة الصيدلية الأسبوعي، وعرض الخميس، وحالة الواتساب الأسبوعية."),
 "Arak item card spec": ("كارت الصنف في أراك", "Arak item card spec", "pharmacy",
   "بيحدّد كل خانة في كارت الصنف جوّه أراك: الاسم، السعر، الباركود، التصنيف، وإزاي الإدخال يفضل سريع."),
 "Arak item card mockup": ("موك أب كارت الصنف", "Arak item card mockup", "pharmacy",
   "بيرسم شكل كارت الصنف الجديد جوه أراك (دارك، عربي، موبايل) عشان إسلام يشوفه قبل التنفيذ."),
 "Arak item data enrichment": ("تغذية بيانات الأصناف", "Arak item data enrichment", "pharmacy",
   "بيلمّ بيانات كل صنف من مصادر كتير على النت (مش توّريد بس): الاسم، المادة الفعّالة، الباركود، والسعر."),
 "Fulbright research and English test": ("فولبرايت: البحث واختبار الإنجليزي", "Fulbright research & English test", "masters",
   "بيدوّر على اختبار الإنجليزي اللي تقبله فولبرايت في جامعة المنصورة، وبيجهّز سؤال المجال للطلب."),
 "Mansoura English proficiency test": ("اختبار الإنجليزي في المنصورة", "Mansoura English test", "masters",
   "بيسأل مركز اللغات وUDC في جامعة المنصورة عن اختبار الإنجليزي اللي فولبرايت بتقبله (٥٥٠): الرسوم والمواعيد."),
 "world POS UI study": ("دراسة شاشات البيع العالمية", "World POS UI study", "pharmacy",
   "بيحلّل شاشات البيع في أقوى برامج الكاشير العالمية، وبيبني منها أحسن شاشة بيع جوّه أراك."),
 "Khloud Facebook recovery": ("استرجاع فيسبوك خلود", "Khloud Facebook recovery", "documents",
   "بيشوف حساب فيسبوك خلود اللي اتسرق، ويجهّز خطوات استرجاعه من غير ما يغيّر حاجة من غير موافقة."),
 "Fulbright field + English test": ("فولبرايت: المسار الإنجليزي والمجال", "Fulbright: field & English test", "masters",
   "مكمّل شغل فولبرايت: اختبار الإنجليزي في جامعة المنصورة، وسؤال تخصص Sport Management في أمريكا."),
 "Purchases and returns research": ("بحث المشتريات والمرتجعات", "Purchases & returns research", "pharmacy",
   "بيحلّل شاشة المشتريات والمرتجعات في أقوى برامج الصيدلية (Odoo، SAP، Dynamics، Lightspeed) ويطلّع أحسن تصميم لأراك."),
 "NetWatch continue": ("NetWatch: التطبيق نفسه", "NetWatch continue", "income",
   "بيكمّل برنامج NetWatch لشبكة البيت: اكتشاف الأجهزة، تنبيه الجديد، والدخول على راوتر TP-Link من جوه البرنامج."),
 "NetWatch dashboard design": ("داشبورد NetWatch", "NetWatch dashboard design", "income",
   "بيصمّم شاشة داشبورد عربية RTL لبرنامج إدارة الشبكة NetWatch: نظام تصميم كامل وشاشة رئيسية HTML بدون مكتبات."),
 "Home network app research": ("برنامج إدارة الشبكة", "Home network app research", "income",
   "بيخطّط لبرنامج إدارة شبكة النت في البيت زي Fing: اكتشاف الأجهزة، التنبيهات، وإيه اللي محتاج صلاحيات الراوتر."),
 "Facebook ads billing review": ("حساب الإعلانات الممولة", "Facebook ads billing", "pharmacy",
   "بيراجع حساب الإعلانات الممولة على فيسبوك: كل الحسابات، المستحق، طريقة الدفع، وأي إنذار — من غير أي دفع."),
 "Facebook page comments watch": ("تعليقات فيسبوك", "Page comments watch", "pharmacy",
   "بيرد على تعليقات صفحة الصيدلية كل ساعة، بأسلوب إنساني وباسم الشخص."),

 "job pipeline weekly ops": ("خط الوظايف الأسبوعي", "Job pipeline weekly", "jobs",
   "التقرير الأسبوعي بالأرقام: كام طلب، مين رد، ومين لسه مردّش، ومتابعات جاهزة."),
 "تقديم جامعة عجلون": ("تقديم جامعة عجلون", "Ajloun National University", "jobs",
   "بيقدّم على وظيفة تدريس تربية رياضية (ماجستير) في جامعة عجلون الوطنية بالأردن: النموذج والمستندات."),
 "Gulf schools applications": ("مدارس الخليج", "Gulf schools", "jobs",
   "بيبعت السيرة لمدارس الخليج اللي تقبل مدرّس تربية رياضية، وبيتابع الردود."),
 "inbox replies and follow-ups": ("ردود الإيميل والمتابعة", "Inbox replies", "jobs",
   "بيقرأ ردود الشركات في الجيميل ويجهّز متابعة للمهتمين، وبيبلّغ أول ما يتغير حاجة."),
 "LinkedIn dedicated applier": ("لينكدإن", "LinkedIn applier", "jobs",
   "بيقدّم على لينكدإن في الخليج بسيرة مخصّصة لكل وظيفة، وبيسجّل كل تقديم في التراكر."),
 "remote and Delta jobs": ("وظايف ريموت والدلتا", "Remote & Delta jobs", "jobs",
   "وظايف ريموت ووظايف المنصورة والدلتا، وكل تقديم بيتسجل في التراكر."),
 "tracker and daily picks": ("التراكر وأفضل ٣", "Tracker & daily picks", "jobs",
   "بيحدّث تراكر الطلبات وبيختار أفضل ٣ وظايف كل يوم."),
 "daily 10am summary": ("ملخص الصبح ١٠", "Daily 10am summary", "jobs",
   "ملخص يومي الساعة ١٠: الطلبات، الردود، إيميل الجامعة، والمواعيد."),
 "job applications submit": ("تقديم الطلبات", "Applications submit", "jobs",
   "بيقدّم الطلبات الجاهزة وبيتابع اللي وقف أو اترفض."),

 "study program": ("برنامج الماجستير", "Study program", "masters",
   "بيجهّز حزمة الماجستير: المراجع، الإطار النظري، خطة التحليل، وأسئلة المناقشة."),
 "Fulbright field and Infinite Sports": ("فولبرايت وإنفينيتي", "Fulbright & Infinite Sports", "masters",
   "اختار مجال فولبرايت ٢٠٢٧ وبدأ الطلب، وبيتواصل مع إنفينيتي سبورتس."),
 "funded sports courses watch": ("منح وكورسات رياضية", "Funded sports courses", "masters",
   "بيراقب المنح والكورسات الرياضية الممولة اللي تنفع مصري عنده ٣١ سنة."),
 "Uni portal watcher": ("بوابة الجامعة", "Uni portal watcher", "masters",
   "بيراقب بوابة جامعة المنصورة والإيميل الجامعي كل يوم، وبيبلّغ بأي جديد."),

 "income and town": ("الدخل وأفكار البلد", "Income & town", "income",
   "بينفّذ أفكار الدخل وأفكار البلد: عروض، صفحات، وخطط، من غير ما يصرف."),
 "freelance gigs Mostaql Khamsat": ("فريلانس مستقل وخمسات", "Freelance gigs", "income",
   "بيجهّز خدمات الفريلانس على مستقل وخمسات وأسعارها."),

 "life admin setup": ("أوراق الحياة اليومية", "Life admin", "documents",
   "بيجهّز سجل التواريخ المهمة، تذكير المناسبات، وفحص أمان الحسابات."),
 "Khloud accounts recovery": ("حسابات خلود", "Khloud accounts", "documents",
   "بيفحص حسابات خلود واحد واحد، من غير ما يغيّر باسورد لحد ما إسلام يوافق."),

 "Instinct-to-Instinct": ("التنسيق بين الإنستنكتس", "Instinct-to-Instinct", "general",
   "قناة التنسيق بين إنستنكت إسلام وإنستنكت أي حد تاني موثوق."),
 "Proactive value creation": ("اقتراحات استباقية", "Proactive value", "general",
   "بيقرأ اللي حواليك وبيطلع اقتراحات تفيدك من غير ما تطلبها."),
}

def run(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return p.stdout

def run_json(cmd, tries=3):
    # tolerate a leading notice line or transient empty output from the CLI
    out = ''
    for _ in range(tries):
        out = run(cmd)
        s = out.strip()
        i, j = s.find('{'), s.rfind('}')
        if i != -1 and j > i:
            try:
                return json.loads(s[i:j+1])
            except Exception:
                pass
        time.sleep(3)
    raise SystemExit('no JSON from: ' + cmd + ' | head=' + repr(out[:200]))

def sql(q):
    out = run("tools observations sql --json --query " + json.dumps(q))
    try:
        d = json.loads(out)
    except Exception:
        s = out.strip(); i, j = s.find('{'), s.rfind('}')
        if i == -1 or j <= i:
            return None
        try:
            d = json.loads(s[i:j+1])
        except Exception:
            return None
    return d.get('rows') or None

def cairo_literal(days_back):
    t = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))) - datetime.timedelta(days=days_back)
    return t.strftime('%Y-%m-%dT%H:%M:%S+02:00')

def body_from_tool_text(text):
    if not text:
        return None
    t = text.replace('\\n', '\n').replace('\\"', '"')
    m = re.search(r"--message-stdin\s*<<'EOF'[ \t]*\n(.*?)(?:\n\s*EOF\b|\Z)", t, re.S)
    if m:
        b = m.group(1)
    else:
        m2 = re.search(r"--message-file\s+(\S+)", t)
        if m2:
            return "تقرير في ملف مرفق (" + m2.group(1).split('/')[-1] + ")"
        return None
    b = re.sub(r'\*\*|__|`', '', b)
    b = re.sub(r'\s+', ' ', b).strip()
    b = b.lstrip('-• ').strip()
    if len(b) > 300:
        cut = b[:300]
        cut = cut[:cut.rfind(' ')] if ' ' in cut else cut
        b = cut + '…'
    return b or None

def main():
    agents_raw = run_json('tools tasks list --json').get('task_agents', [])
    since = cairo_literal(LOOKBACK_DAYS)
    agents = []
    for a in agents_raw:
        aid = a['agent_id']; name = a.get('name') or aid
        ar, en, track, doing = CFG.get(name, (name, name, 'general', 'مفيش وصف مسجّل للمهمة دي.'))
        rows = sql("SELECT extract(epoch from max(ts))::bigint AS act FROM chat_events "
                   "WHERE agent_id='%s' AND ts >= '%s'" % (aid, since))
        last_act = int(rows[0][0]) if rows and rows[0] and rows[0][0] else None
        rrows = sql("SELECT extract(epoch from ts)::bigint AS e, left(text,4000) AS t FROM chat_events "
                    "WHERE agent_id='%s' AND role='tool' AND text LIKE '%%agent_message send%%' "
                    "AND ts >= '%s' ORDER BY ts DESC LIMIT 1" % (aid, since))
        rep_epoch, body = None, None
        if rrows and rrows[0] and rrows[0][0]:
            rep_epoch = int(rrows[0][0]); body = body_from_tool_text(rrows[0][1] if len(rrows[0]) > 1 else None)
        wakes = len(a.get('wake_schedules') or []); subs = len(a.get('subscriptions') or [])
        now = time.time()
        age_min = (now - last_act) / 60.0 if last_act else 10**6
        if age_min <= 20:
            state = 'working'
        elif wakes or subs:
            state = 'waiting'
        else:
            state = 'finished'
        if name == 'Instinct-to-Instinct':
            state = 'waiting'
        agents.append({
            "id": aid, "name_ar": ar, "name_en": en, "track": track, "state": state,
            "working_on": doing, "last_output": body, "last_epoch": rep_epoch,
            "last_activity_epoch": last_act,
            "wakes": wakes, "subscriptions": subs,
            "todo_count": len(a.get('linked_todos') or []),
        })
    order = {'working': 0, 'waiting': 1, 'finished': 2}
    agents.sort(key=lambda x: (order.get(x['state'], 3), -(x['last_epoch'] or 0)))
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2)))
    doc = {
        "generated_at": now.isoformat(timespec='seconds'),
        "generated_at_epoch": int(now.timestamp()),
        "refresh_minutes": 15,
        "source": "live agent list + each agent's last report",
        "counts": {s: sum(1 for x in agents if x['state'] == s) for s in ('working','waiting','finished')},
        "agents": agents,
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": True, "agents": len(agents), "counts": doc["counts"]}, ensure_ascii=False))

if __name__ == '__main__':
    main()
