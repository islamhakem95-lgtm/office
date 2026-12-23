#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builds site/status.json for the agent office page.

Inputs (dumped by the tools box, copied into /workspace/office/):
  tasks.json    - `tools tasks list --json --with-cost`
  reports.json  - last 5 `agent_message send` rows per agent: [agent_id, epoch, text]
  activity.json - {agent_id: last chat_events epoch}
  people.json   - curated Arabic roster (names, roles, one-liners)

The page (index.html) carries no data at all; status.json is the single source.
Nothing personal goes in: Arabic work descriptions only.
"""
import json, os, time, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "site", "status.json")
REFRESH_MINUTES = 45
ACTIVE_WINDOW = 30 * 60          # "بيشتغل" if it touched anything in the last 30 min
ORDER = {"working": 0, "blocked": 1, "waiting": 2, "scheduled": 3, "paused": 4, "done": 5}

def load(name, default):
    p = os.path.join(BASE, name)
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def epoch(v):
    try:
        return int(float(v))
    except Exception:
        return None

def parse_iso(s):
    if not s:
        return None
    try:
        return int(datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
    except Exception:
        return None

def main():
    people_doc = load("people.json", {})
    people = people_doc.get("people", {})
    depts = people_doc.get("departments", [])
    tasks = load("tasks.json", {}).get("task_agents", [])
    reports = load("reports.json", [])
    activity = load("activity.json", {})

    by_agent = {}
    for row in reports:
        aid = row[0]
        e = epoch(row[1])
        if aid is None or e is None:
            continue
        by_agent.setdefault(aid, []).append(e)
    for aid in by_agent:
        by_agent[aid].sort(reverse=True)

    now = int(time.time())
    agents = []
    for a in tasks:
        aid = a.get("agent_id")
        name = a.get("name") or aid
        cur = people.get(name, {})
        last_active = epoch(activity.get(aid)) or (by_agent.get(aid) or [None])[0]
        expires = parse_iso(a.get("expires_at"))
        wakes = len(a.get("wake_schedules") or [])
        subs = len(a.get("subscriptions") or [])

        if expires and expires < now:
            state = "paused"
        elif last_active and (now - last_active) <= ACTIVE_WINDOW:
            state = "working"
        elif cur.get("blocked"):
            state = "blocked"
        elif cur.get("waiting_on"):
            state = "waiting"
        elif wakes or subs:
            state = "scheduled"
        else:
            state = "paused"

        rep_epochs = by_agent.get(aid, [])
        curated = cur.get("results") or []
        results = []
        for i, text in enumerate(curated[:5]):
            results.append({"t": rep_epochs[i] if i < len(rep_epochs) else None, "text": text})

        dept = cur.get("dept", "general")
        agents.append({
            "id": aid,
            "name_ar": cur.get("name_ar") or name,
            "name_en": name,
            "role_ar": cur.get("role_ar") or "",
            "dept": dept,
            "color": next((d.get("color") for d in depts if d.get("id") == dept), "#6b7280"),
            "state": state,
            "doing": cur.get("doing") or "شغال على مهمته الحالية.",
            "waiting_on": cur.get("waiting_on"),
            "blocked_on": cur.get("blocked"),
            "direction": cur.get("direction") or ((cur.get("name_ar") or name) + "، كمّل على شغلك الحالي وابعتلي النتيجة."),
            "results": results,
            "last_active": last_active,
            "next_at": parse_iso((a.get("wake_schedules") or [{}])[0].get("next_fire_at")) if wakes else None,
            "wakes": wakes,
            "subscriptions": subs,
            "todos": len(a.get("linked_todos") or []),
            "expires_at": expires,
            "platform": bool(a.get("platform_owned")),
        })

    agents.sort(key=lambda x: (ORDER.get(x["state"], 9), -(x["last_active"] or 0)))
    counts = {s: sum(1 for x in agents if x["state"] == s) for s in ORDER}
    now_cairo = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2)))
    doc = {
        "generated_at": now_cairo.isoformat(timespec="seconds"),
        "generated_at_epoch": int(now_cairo.timestamp()),
        "refresh_minutes": REFRESH_MINUTES,
        "source": "قايمة الوكلاء الحيّة وآخر تقاريرهم",
        "counts": counts,
        "departments": depts,
        "agents": agents,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps({"ok": True, "agents": len(agents), "counts": counts,
                      "bytes": os.path.getsize(OUT)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
