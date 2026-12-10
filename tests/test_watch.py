import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import watch  # noqa: E402

M = watch.TitleMatcher(watch.load_titles())

SHOULD_MATCH = {
    "Director of Solution Consulting": "Solution Consulting",
    "Director, Solutions Consulting - North America": "Solution Consulting",
    "Sr. Director, Solutions Engineering": "Solution Consulting",
    "Head of Pre-Sales": "Solution Consulting",
    "Director of Presales & Solutions": "Solution Consulting",
    "Head of Sales Engineering, EMEA": "Solution Consulting",
    "Director, Solutions Architecture": "Solution Consulting",
    "Director of Customer Engineering": "Solution Consulting",
    "Director, Value Engineering": "Solution Consulting",
    "Director of Business Value Consulting": "Solution Consulting",
    "Director, Global Solution Consultants": "Solution Consulting",
    "Head of Technical Sales": "Solution Consulting",
    "Senior Director of Product Support": "Product Support",
    "Head of Technical Support": "Product Support",
    "Director, Customer Support Operations": "Product Support",
    "Director of Support": "Product Support",
    "Head of Support, Americas": "Product Support",
    "Director, Support Engineering": "Product Support",
    "Director of Escalation Management": "Product Support",
    "Director, Premier Support": "Product Support",
    "Head of Customer Experience": "Product Support",
    "Director of Technical Services": "Product Support",
    "Director, Forward Deployed Engineering": "Forward Deployed",
    "Head of Deployment Engineering": "Forward Deployed",
    "Director of Solutions & Deployment": "Forward Deployed",
}

SHOULD_NOT_MATCH = [
    "Solutions Engineer",
    "Manager, Solutions Engineering",
    "Senior Manager, Product Marketing",
    "Senior Manager, Sales Support",
    "Associate Director, Technical Support",
    "Director of IT Support",
    "Director, Product Marketing",
    "Account Director",
    "Customer Support Specialist",
    "Head of Sales",
    "Director of Clinical Support Services",
    "Headset Support Engineer",
]


def test_matches():
    for title, fam in SHOULD_MATCH.items():
        assert M.family(title) == fam, title


SENIOR_MANAGER = {
    "Senior Manager, Solutions Consulting": "Solution Consulting",
    "Sr. Manager, Solutions Engineering": "Solution Consulting",
    "Senior Manager of Presales, North America": "Solution Consulting",
    "Senior Manager, Technical Support": "Product Support",
    "Senior Manager, Support": "Product Support",
    "Sr Manager - Customer Support Operations": "Product Support",
    "Senior Manager, Forward Deployed Engineering": "Forward Deployed",
}


def test_levels():
    for title, fam in SENIOR_MANAGER.items():
        assert M.match(title) == (fam, "senior_manager"), title
    assert M.match("Senior Director, Solutions Engineering") == ("Solution Consulting", "director")
    assert M.match("Head of Support") == ("Product Support", "director")


def test_senior_manager_section():
    roles = [
        {"company": "A", "title": "Director of Support", "url": "u1", "family": "Product Support",
         "location": "Remote - US", "tier": 0, "level": "director"},
        {"company": "B", "title": "Senior Manager, Solutions Engineering", "url": "u2",
         "family": "Solution Consulting", "location": "Remote - US", "tier": 0, "level": "senior_manager"},
    ]
    text = watch.build_digest(roles, [], [], [], 5, False, "Tue Dec 1", False, ["Remote (US) or Colorado"])
    assert text.index("Director of Support") < text.index("*Senior Manager roles* (1)") < text.index("u2")
    assert "_Remote (US) or Colorado_ (1)" in text


def test_non_matches():
    for title in SHOULD_NOT_MATCH:
        assert M.family(title) is None, title


def test_companies_load_and_dedupe():
    cos = watch.load_companies()
    names = [c["name"] for c in cos]
    assert len(names) == len(set(names))
    assert len(cos) > 190


def test_slug_candidates():
    assert watch.slug_candidates({"name": "Anysphere (Cursor)", "slugs": ["cursor"]})[:2] == ["cursor", "anysphere"]
    assert "scale-ai" in watch.slug_candidates({"name": "Scale AI"})


def test_name_matches():
    assert watch.name_matches("Glean", "Glean Technologies")
    assert watch.name_matches("Scale AI", "Scale")
    assert not watch.name_matches("Remote", "Acme Corp")


def test_greenhouse_parse(monkeypatch):
    def fake(url, *a, **k):
        if url.endswith("/jobs"):
            return {"jobs": [{"id": 1, "title": "Director of Sales Engineering",
                              "location": {"name": "Remote - US"},
                              "absolute_url": "https://x/1", "first_published": "2026-11-01"}]}
        return {"name": "Acme"}
    monkeypatch.setattr(watch, "fetch_json", fake)
    jobs, name = watch.read_greenhouse("acme")
    assert name == "Acme" and jobs[0]["id"] == "greenhouse:acme:1"
    assert jobs[0]["location"] == "Remote - US"


def test_lever_ashby_parse(monkeypatch):
    monkeypatch.setattr(watch, "fetch_json", lambda url, *a, **k: [
        {"id": "ab", "text": "Head of Support", "hostedUrl": "https://l/ab",
         "createdAt": 1762000000000, "categories": {"location": "NYC", "team": "Support"}}])
    jobs, _ = watch.read_lever("acme")
    assert jobs[0]["department"] == "Support" and jobs[0]["posted"].startswith("2025")

    monkeypatch.setattr(watch, "fetch_json", lambda url, *a, **k: {"jobs": [
        {"id": "z", "title": "Director", "jobUrl": "u", "isListed": False},
        {"id": "y", "title": "Head of Presales", "jobUrl": "u2", "location": "SF"}]})
    jobs, _ = watch.read_ashby("acme")
    assert [j["id"] for j in jobs] == ["ashby:acme:y"]


def test_workday_parse(monkeypatch):
    calls = []

    def fake(url, method="GET", body=None):
        calls.append((url, body["searchText"], body["offset"]))
        if body["offset"] == 0 and body["searchText"] == "director":
            return {"total": 1, "jobPostings": [{"title": "Director, Technical Support",
                                                 "externalPath": "/job/Remote/Dir_R1",
                                                 "locationsText": "Remote", "postedOn": "Posted Today"}]}
        return {"total": 0, "jobPostings": []}
    monkeypatch.setattr(watch, "fetch_json", fake)
    monkeypatch.setattr(watch.time, "sleep", lambda s: None)
    jobs, _ = watch.read_workday("https://acme.wd5.myworkdayjobs.com/en-US/External")
    assert calls[0][0] == "https://acme.wd5.myworkdayjobs.com/wday/cxs/acme/External/jobs"
    assert jobs[0]["url"] == "https://acme.wd5.myworkdayjobs.com/External/job/Remote/Dir_R1"


def test_discover_prefers_name_match(monkeypatch):
    def gh(slug):
        return ([{"id": "x"}], "Somebody Else") if slug == "acme" else (_ for _ in ()).throw(watch.NotFound())

    def ashby(slug):
        if slug == "acme":
            return [{"id": "y"}], None
        raise watch.NotFound()
    monkeypatch.setattr(watch, "READERS", {"greenhouse": gh, "ashby": ashby})
    e = watch.discover({"name": "Acme"})
    assert e["ats"] == "ashby" and not e.get("name_mismatch")


def test_diff():
    seen = {}
    m1 = {"id": "a", "company": "Acme", "title": "Head of Support", "url": "u",
          "family": "Product Support", "location": ""}
    m2 = {**m1, "id": "b", "company": "Beta"}
    new, closed = watch.diff_matches([m1, m2], seen, "2026-11-04", {"Acme", "Beta"})
    assert len(new) == 2 and not closed
    # Day 2: Acme's role gone; Beta's board failed (not checked) so it stays open.
    new, closed = watch.diff_matches([], seen, "2026-11-05", {"Acme"})
    assert not new and [c["company"] for c in closed] == ["Acme"]
    assert "closed" not in seen["b"]


S = watch.LocationSorter(watch.load_locations())


def test_location_tiers():
    cases = {
        ("Remote - US", None): 0,
        ("United States", "Remote"): 0,
        ("Denver, CO", None): 0,
        ("Boulder, Colorado (Hybrid)", None): 0,
        ("San Francisco, CA", "Hybrid"): 1,
        ("New York, NY; London, UK", None): 1,
        ("Austin, TX", None): 2,
        ("Seattle, WA", "OnSite"): 2,
        ("London, United Kingdom", None): 3,
        ("Remote - Canada", None): 3,
        ("Remote, EMEA", None): 3,
    }
    for (loc, wp), tier in cases.items():
        assert S.tier(loc, wp) == tier, (loc, wp)


def test_pay_extraction():
    assert watch.extract_pay({"pay_ranges": [(180000, 240000)]}) == "$180K–$240K"
    assert watch.extract_pay({"salary": {"min": 200000, "max": 260000, "currency": "USD",
                                         "interval": "per-year-salary"}}) == "$200K–$260K"
    assert watch.extract_pay({"pay_text": "$190K – $230K • Offers Equity"}) == "$190K–$230K"
    text = ("The base salary range is $176,000 - $220,000 in Colorado and "
            "$195,500 to $244,000 in San Francisco. Hourly support role $25 - $30.")
    assert watch.extract_pay({"text": text}) == "$176K–$244K (varies by location)"
    assert watch.extract_pay({"text": "Great benefits, 401k match"}) == ""


def test_location_flags():
    assert "asks for PT/CT/ET hours" in watch.location_flags(
        "Must be able to work Pacific Time hours.", remote=True)
    assert watch.location_flags("Core hours overlap Pacific or Mountain time zone.", remote=True) == []
    assert "may exclude Colorado" in watch.location_flags(
        "We are unable to hire in Colorado or Hawaii at this time.", remote=True)
    assert "limited state list, Colorado not named" in watch.location_flags(
        "We can hire in the following states: CA, NY, TX, WA.", remote=True)
    assert watch.location_flags("Must work Eastern Time hours.", remote=False) == []


def test_sweep_inbox(tmp_path, monkeypatch):
    monkeypatch.setattr(watch, "SWEEP_FILE", tmp_path / "sweep.json")
    watch.save_json(watch.SWEEP_FILE, {"items": [
        {"company": "Acme Robotics", "title": "Head of Solutions Engineering", "url": "https://a/1",
         "location": "Remote - US", "family": "Solution Consulting", "pay": "$200K–$250K"},
        {"company": "Stripe", "title": "Director of Support", "url": "https://s/9", "location": "NYC"},
    ], "suggest_add": ["Acme Robotics (2 roles)"]})
    seen = {}
    roles, sugg = watch.take_sweep(seen, [{"name": "Stripe"}], S, "2026-11-09")
    assert [r["company"] for r in roles] == ["Acme Robotics"] and roles[0]["tier"] == 0
    assert sugg == ["Acme Robotics (2 roles)"] and "sweep:https://a/1" in seen
    roles, _ = watch.take_sweep(seen, [{"name": "Stripe"}], S, "2026-11-10")
    assert roles == []  # already posted


def test_tiered_digest():
    roles = [
        {"company": "B", "title": "Head of Support", "url": "u1", "family": "Product Support",
         "location": "Austin, TX", "tier": 2, "pay": "", "flags": []},
        {"company": "A", "title": "Director, Sales Engineering", "url": "u2",
         "family": "Solution Consulting", "location": "Remote - US", "workplace": "Remote",
         "tier": 0, "pay": "$200K–$250K", "flags": ["asks for PT/CT/ET hours"]},
    ]
    names = [t["name"] for t in watch.load_locations()["tiers"]]
    text = watch.build_digest(roles, [], [], [], 10, False, "Mon Nov 9", False, names)
    assert text.index("Remote (US) or Colorado") < text.index("Relocation (other US)")
    assert "$200K–$250K" in text and ":warning: asks for PT/CT/ET hours" in text and "`SC`" in text


def test_digest_formatting():
    m = {"id": "a", "company": "A&B", "title": "Head of <Support>", "url": "https://u",
         "family": "Product Support", "location": "Denver"}
    text = watch.build_digest([m], [], ["Netflix"], [], 150, False, "Wed Nov 4", True)
    assert "1 new match*" in text and "A&amp;B" in text and "&lt;Support&gt;" in text
    assert "Not covered yet (1)" in text


def test_discover_marks_temporary_errors_for_retry(monkeypatch):
    def limited(slug):
        raise watch.requests.HTTPError("429 Too Many Requests")
    monkeypatch.setattr(watch, "READERS", {"greenhouse": limited})
    e = watch.discover({"name": "Hebbia"})
    assert e["ats"] is None and "error" in e
    assert watch.needs_discovery({"name": "Hebbia"}, e) is True
    assert watch.needs_discovery({"name": "Hebbia"}, {"ats": None, "tried": watch.dt.date.today().isoformat()}) is False


def test_sniff_careers(monkeypatch):
    pages = {
        "https://acme.com/careers": ("https://acme.com/careers",
            '<a href="/careers/open-roles">See openings</a> <a href="https://x.com">x</a>'),
        "https://acme.com/careers/open-roles": ("https://acme.com/careers/open-roles",
            '<script src="https://boards.greenhouse.io/embed/job_board/js?for=acmeinc"></script>'
            '<a href="https://acme.wd5.myworkdayjobs.com/en-US/AcmeCareers/job/123">x</a>'),
    }
    monkeypatch.setattr(watch, "fetch_page", lambda url: pages[url])
    found, unsupported = watch.sniff_careers("https://acme.com/careers")
    assert ("greenhouse", "acmeinc") in found
    assert ("workday", "https://acme.wd5.myworkdayjobs.com/en-US/AcmeCareers") in found
    assert unsupported is None

    monkeypatch.setattr(watch, "fetch_page", lambda url: (url, '<iframe src="https://careers-acme.icims.com/jobs"></iframe>'))
    found, unsupported = watch.sniff_careers("https://acme.com/jobs")
    assert found == [] and unsupported == "icims"


def test_discover_uses_careers_page(monkeypatch):
    monkeypatch.setattr(watch, "READERS", {"greenhouse": lambda s: ([{"id": 1}], "Acme") if s == "acmeinc"
                                           else (_ for _ in ()).throw(watch.NotFound())})
    monkeypatch.setattr(watch, "sniff_careers", lambda url: ([("greenhouse", "acmeinc")], None))
    e = watch.discover({"name": "Acme", "careers": "https://acme.com/careers"})
    assert e["ats"] == "greenhouse" and e["slug"] == "acmeinc" and e["via"] == "careers page"


def test_gem_and_rippling_parse(monkeypatch):
    monkeypatch.setattr(watch, "fetch_json", lambda url, *a, **k: [
        {"id": "4003629005", "title": "Director, Solutions Engineering", "absolute_url": "https://jobs.gem.com/acme/1",
         "location": {"name": "San Francisco, United States"}, "location_type": "hybrid",
         "departments": [{"name": "Sales"}], "first_published_at": "2026-10-01", "content_plain": "Pay $200,000 - $250,000"}])
    jobs, _ = watch.read_gem("acme")
    assert jobs[0]["id"] == "gem:acme:4003629005" and jobs[0]["department"] == "Sales"
    assert watch.extract_pay(jobs[0]["_src"]) == "$200K–$250K"

    pages = {0: {"items": [{"id": "a", "name": "Head of Support", "url": "https://ats.rippling.com/acme/jobs/a",
                            "department": {"name": "Support"}, "locations": [{"name": "Remote (United States)"}]}],
                 "totalPages": 2},
             1: {"items": [{"id": "b", "name": "Engineer", "url": "u", "department": {}, "locations": ["Denver, CO"]}],
                 "totalPages": 2}}
    monkeypatch.setattr(watch, "fetch_json", lambda url, *a, **k: pages[int(url.split("page=")[1].split("&")[0])])
    jobs, _ = watch.read_rippling("acme")
    assert [j["title"] for j in jobs] == ["Head of Support", "Engineer"]
    assert jobs[0]["_src"]["workplace"] == "Remote" and jobs[1]["location"] == "Denver, CO"


def test_sweep_keeps_uncovered_list_companies(tmp_path, monkeypatch):
    monkeypatch.setattr(watch, "SWEEP_FILE", tmp_path / "sweep.json")
    watch.save_json(watch.SWEEP_FILE, {"items": [
        {"company": "Leidos", "title": "Director, Solutions Engineering", "url": "https://l/1", "location": "Remote - US"},
        {"company": "Stripe", "title": "Head of Support", "url": "https://s/1", "location": "NYC"}]})
    roles, _ = watch.take_sweep({}, [{"name": "Leidos"}, {"name": "Stripe"}], S, "2026-11-09", {"Leidos"})
    assert [r["company"] for r in roles] == ["Leidos"]


def test_no_guess():
    assert watch.slug_candidates({"name": "Seismic", "no_guess": True}) == []


def test_connections_match_and_digest():
    import connections
    csv_text = (
        "Notes:\n\"export note\"\n\n"
        "First Name,Last Name,URL,Email Address,Company,Position,Connected On\n"
        "Ann,Lee,https://www.linkedin.com/in/ann,,Gong.io Inc.,VP Customer Support,01 Jan 2026\n"
        "Bo,Ray,https://www.linkedin.com/in/bo,,Gong,Account Executive,01 Jan 2026\n"
        "Cy,Dee,https://www.linkedin.com/in/cy,,Sana,Director,01 Jan 2026\n"
        "Di,Fox,https://www.linkedin.com/in/di,,ERGO NEXT Insurance,Head of CX,01 Jan 2026\n"
    )
    people = connections.parse(csv_text)
    cos = [{"name": "Gong", "aliases": ["Gong.io"]}, {"name": "Asana"},
           {"name": "Next Insurance", "aliases": ["ERGO NEXT Insurance"]}]
    idx = connections.index(people, cos)
    assert [p["name"] for p in idx["Gong"]] == ["Ann Lee", "Bo Ray"]   # senior + relevant first
    assert "Asana" not in idx                                          # no substring false positives
    assert idx["Next Insurance"][0]["name"] == "Di Fox"
    role = {"url": "https://x", "title": "Director, Support", "company": "Gong", "family": "Product Support"}
    with_c = watch.build_digest([role], [], [], [], 1, False, "Mon", False, contacts=idx)
    assert "Ann Lee" in with_c
    assert "Ann Lee" not in watch.build_digest([role], [], [], [], 1, False, "Mon", False)


def test_connections_pack_roundtrip(tmp_path, monkeypatch):
    import connections
    f = tmp_path / "c.csv"
    f.write_text("First Name,Last Name,URL,Email Address,Company,Position,Connected On\n"
                 "Ann,Lee,https://l/ann,a@b.c,Gong,VP,01 Jan 2026\n")
    blob = connections.pack(str(f))
    monkeypatch.delenv("CONNECTIONS_CSV", raising=False)
    monkeypatch.setenv("CONNECTIONS_B64", blob)
    people = connections.load()
    assert people[0]["company"] == "Gong" and "a@b.c" not in str(people)   # email dropped


def test_focus_companies_and_section():
    cos = {c["name"]: c for c in watch.load_companies()}
    assert cos["Meltwater"]["focus"] and cos["Profound"]["focus"] and not cos["Stripe"]["focus"]
    assert "Seismic" not in cos and "focus_sections" not in cos
    roles = [
        {"company": "Stripe", "title": "Director of Support", "url": "u1", "family": "Product Support",
         "location": "Remote - US", "tier": 0, "level": "director"},
        {"company": "Meltwater", "title": "Head of Solutions Engineering", "url": "u2",
         "family": "Solution Consulting", "location": "Remote - US", "tier": 0, "level": "director",
         "focus": True},
        {"company": "Muck Rack", "title": "Senior Manager, Customer Support", "url": "u3",
         "family": "Product Support", "location": "Remote - US", "tier": 0, "level": "senior_manager",
         "focus": True},
    ]
    text = watch.build_digest(roles, [], [], [], 5, False, "Fri Dec 4", False, ["Remote (US) or Colorado"])
    assert text.index("*Media intelligence and GEO* (2)") < text.index("u2") < text.index("u3") \
        < text.index("*Everything else* (1)") < text.index("u1")


def test_sweep_marks_focus(tmp_path, monkeypatch):
    monkeypatch.setattr(watch, "SWEEP_FILE", tmp_path / "sweep.json")
    watch.save_json(watch.SWEEP_FILE, {"items": [
        {"company": "Newco Listening", "title": "Director of Support", "url": "https://n/1",
         "location": "Remote - US", "focus": True},
        {"company": "Acme", "title": "Director of Support", "url": "https://a/1", "location": "Remote - US"},
    ]})
    roles, _ = watch.take_sweep({}, [], S, "2026-12-04")
    assert {r["company"]: r["focus"] for r in roles} == {"Newco Listening": True, "Acme": False}


def test_outside_us_dropped():
    names = [t["name"] for t in watch.load_locations()["tiers"]]
    last = len(names) - 1
    roles = [
        {"company": "A", "title": "Director of Support", "url": "u1", "family": "Product Support",
         "location": "Remote - US", "tier": 0, "level": "director"},
        {"company": "B", "title": "Head of Support", "url": "u2", "family": "Product Support",
         "location": "London, UK", "tier": last, "level": "director"},
    ]
    text = watch.build_digest(roles, [], [], [], 5, False, "Fri", False, names, show_outside_us=False,
                              sweep=[dict(roles[1], url="u3")])
    assert "1 new match*" in text and "u2" not in text and "u3" not in text and "Weekly sweep" not in text
    assert watch.load_locations()["show_outside_us"] is False


class _Resp:
    def __init__(self, text, status=200):
        self.text, self.status_code = text, status

    def raise_for_status(self):
        pass


def test_yc_reads_embedded_data(monkeypatch):
    import html as _html
    import json as _json
    data = {"props": {"company": {"name": "Terrakotta"}, "jobPostings": [
        {"id": 94328, "title": "Head of Support", "url": "/companies/terrakotta/jobs/bJuTBEu-head-of-support",
         "location": "Remote (US)", "salaryRange": "$150K - $190K"}]}}
    page = f'<div data-page="{_html.escape(_json.dumps(data))}"></div>'
    monkeypatch.setattr(watch.requests, "get", lambda *a, **k: _Resp(page))
    jobs, name = watch.read_yc("terrakotta")
    assert name == "Terrakotta"
    assert jobs[0]["title"] == "Head of Support"
    assert jobs[0]["url"] == "https://www.ycombinator.com/companies/terrakotta/jobs/bJuTBEu-head-of-support"
    assert watch.extract_pay(jobs[0]["_src"]) == "$150K–$190K"
    assert jobs[0]["_src"]["workplace"] == "Remote"


def test_yc_falls_back_to_links(monkeypatch):
    page = ('<a href="/companies/terrakotta">x</a>'
            '<a class="t" href="/companies/terrakotta/jobs/rYDqZJs-senior-full-stack-engineer">Senior Full-Stack Engineer</a>'
            '<a href="/companies/terrakotta/jobs/rYDqZJs-senior-full-stack-engineer">Apply</a>')
    monkeypatch.setattr(watch.requests, "get", lambda *a, **k: _Resp(page))
    jobs, _ = watch.read_yc("terrakotta")
    assert [j["title"] for j in jobs] == ["Senior Full-Stack Engineer"]


def test_terrakotta_pinned_to_yc():
    c = next(c for c in watch.load_companies() if c["name"] == "Terrakotta")
    assert watch.board_for(c, {}) == {"ats": "yc", "slug": "terrakotta"}
