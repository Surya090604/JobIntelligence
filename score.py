"""Remote Teamcenter job scoring for the live dashboard. Re-run daily by the 7 AM refresh.
Input: jobs.json (list of postings found by web search). Output: dashboard-data.json {rows, meta}.
Only postings whose arrangement is "Remote" are kept.
Score /100 = Teamcenter relevance 35 + skills 25 + eligibility 20 + freshness 10 + apply link 10.
PROFILE below is the only personal input; edit it to change the ranking."""
import json, re, sys
from datetime import date, datetime

PROFILE = {"based_in": "India", "countries": ["India", "United States"],
           "skills": ["ITK", "BMIDE", "Active Workspace", "SOA", "RAC", "Workflow", "T4S", "NX", "Migration", "Upgrade", "Java", "C++"]}
SKILLS = {"ITK": r"\bitk\b", "BMIDE": r"\bbmide\b", "Active Workspace": r"active workspace|\bawc\b", "SOA": r"\bsoa\b",
          "RAC": r"\brac\b|rich client", "Workflow": r"workflow", "T4S": r"\bt4s\b|gateway", "NX": r"\bnx\b|\bcad\b",
          "Migration": r"migrat", "Upgrade": r"upgrade", "Java": r"\bjava\b", "C++": r"c\+\+|c/c\+\+",
          "Mendix": r"mendix", "Administration": r"administ|\badmin\b"}

def score(j, today):
    text = f"{j['title']} {j['summary']}".lower()
    skills = [k for k, rx in SKILLS.items() if re.search(rx, text)]
    rel = 35 if "teamcenter" in j["title"].lower() else 25 if "teamcenter" in text else 12
    mine = [s for s in skills if s in PROFILE["skills"]]
    sk = min(25, 5 * len(mine))
    # Eligibility for someone based in India: remote-in-India roles fit best; US remote roles usually need US work authorization.
    elig = (j.get("eligibility") or "").lower()
    if j["country"] == "India": loc, lr = 20, "remote in India"
    elif "worldwide" in elig or "anywhere" in elig: loc, lr = 18, "remote worldwide"
    elif "citizen" in elig or "green" in elig or "itar" in elig or "clearance" in elig: loc, lr = 6, "remote USA, citizenship or clearance required"
    else: loc, lr = 12, "remote USA, US work authorization likely needed"
    if j.get("posted_date"):
        age = (today - date.fromisoformat(j["posted_date"])).days
        fr = 10 if age <= 3 else 7 if age <= 14 else 5 if age <= 45 else 2
    else:
        fr = 4
    ap = 10 if j.get("direct_apply") else 8
    total = rel + sk + loc + fr + ap
    why = (f"Teamcenter {'in title' if rel == 35 else 'in description' if rel == 25 else 'peripheral'}; "
           f"skills {', '.join(mine) if mine else 'none listed'}; {lr}")
    return total, skills, why

def main():
    jobs = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "jobs.json"))
    today = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else date.today()
    rows = []
    for j in [x for x in jobs if x.get("arrangement") == "Remote"]:
        total, skills, why = score(j, today)
        rows.append({**{k: j.get(k, "") for k in ("id", "title", "company", "location", "city", "country", "arrangement",
                     "eligibility", "experience", "employment", "salary", "posted", "posted_date", "first_seen", "board", "url", "summary")},
                     "is_new": "yes" if j.get("first_seen") == today.isoformat() else "no",
                     "skills": ", ".join(skills), "score": total, "why": why})
    rows.sort(key=lambda r: -r["score"])
    code = open(__file__).read()
    out = {"rows": rows, "meta": [{"label": "score.py", "value": code, "type": "code", "lang": "python"},
                                  {"label": "jobs.json (input postings)", "value": json.dumps(jobs, indent=1), "type": "code", "lang": "json"},
                                  {"label": "Refreshed", "value": datetime.now().astimezone().isoformat(timespec="minutes")}]}
    json.dump(out, open("dashboard-data.json", "w"), indent=1, allow_nan=False)
    print(len(rows), "rows")

if __name__ == "__main__":
    main()
