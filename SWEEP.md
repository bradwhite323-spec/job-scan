# Weekly wide sweep: instructions

You are running the weekly sweep for this repo. The daily scraper covers
every company in `companies.yaml`. Your job is to find matching roles at
companies **not** on that list, plus companies on the list whose boards it
can't read, verify each one, and leave them in
`state/sweep_inbox.json`, then start the daily run (step 6), which posts
them to Slack. You never post, message, or apply to anything yourself.

## 1. Read the repo

- `titles.yaml`: the title families and patterns. A role must be Director or
  Head level (not Associate, Assistant or Deputy Director), or Senior Manager
  level (Senior Manager / Sr. Manager; not plain Manager), in Solution
  Consulting, Product Support, or Forward Deployed Engineering.
- `companies.yaml`: the companies to **exclude**.
- `locations.yaml`: location tiers. Preferred: remote US, or remote/hybrid in
  Colorado, San Francisco, or New York. Other US locations are relocation
  options and are still worth reporting. Skip roles based outside the US
  (unless they are also open to remote work from the US).
- `state/seen.json`: entries with `"source": "sweep"` were already reported.
  Skip their URLs.
- `state/boards.json`: companies whose entry has `"ats": null` are on the list
  but the daily check can't read their job board. **Search these too**, by
  name (for example `"Leidos" "Director" "Solutions Engineering"` or the
  company's own careers site), and report matches the same way. Skip any
  company marked `skip: true` in `companies.yaml`.

## 2. Search

Your shell can't reach job sites. Use WebSearch and WebFetch only.
Run 25 to 40 searches that pair the titles with the job platforms, for example:

- `site:job-boards.greenhouse.io "Director of Solutions Engineering"`
- `site:jobs.ashbyhq.com "Head of Solutions Engineering"`
- `site:jobs.lever.co "Director, Sales Engineering"`
- `site:myworkdayjobs.com "Director of Presales"`
- `site:job-boards.greenhouse.io "Head of Technical Support"`
- `site:jobs.ashbyhq.com "Director of Customer Support"`
- `"Director of Forward Deployed Engineering"`
- Also: Head of Presales, Director of Solution Consulting, Director of Value
  Engineering, Director of Product Support, Head of Support, Director of
  Support Engineering.
- Senior Manager level, about a third of the searches, for example:
  `site:job-boards.greenhouse.io "Senior Manager, Solutions Engineering"`,
  `site:jobs.ashbyhq.com "Senior Manager, Technical Support"`,
  `"Senior Manager, Presales"`, `"Senior Manager, Solutions Consulting"`,
  `"Senior Manager, Customer Support"`, `"Senior Manager, Forward Deployed"`.

- Y Combinator startups, 4 to 6 of the searches: YC companies often post only
  on their YC page (`ycombinator.com/companies/<name>/jobs`) or on Work at a
  Startup, which the other platform searches miss. For example:
  `site:ycombinator.com/companies "jobs" "Head of Support"`,
  `site:ycombinator.com/companies "jobs" "Head of Solutions"`,
  `site:ycombinator.com/companies "jobs" "Director" "Solutions Engineering"`,
  `site:ycombinator.com/companies "jobs" "Forward Deployed"`,
  `site:workatastartup.com "Head of Customer Success" OR "Head of Support"`.
  Verify a YC role by fetching its `ycombinator.com/companies/<name>/jobs/...`
  page (it shows the title, location, pay and an Apply button) and use that
  page as the role's `url`. For a company with 2 or more matching roles, the
  `suggest_add` entry can note "YC page" so it can be added with
  `board: {ats: yc, slug: <name>}`.
- Focus industries, about a quarter of the searches: media monitoring and
  PR intelligence, social listening and consumer intelligence, narrative
  intelligence and disinformation, and AI search visibility (GEO / AEO). Pair
  the titles with those terms, for example
  `"Director of Solutions Engineering" "media intelligence"`,
  `"Head of Support" "social listening"`,
  `"Senior Manager, Solutions Consulting" "narrative intelligence"`,
  `"Director" "Solutions" "AI visibility" OR "answer engine optimization"`.
  Never include Cision or Zignal Labs, or companies Cision owns
  (Brandwatch, PR Newswire, Trajaan).

Favor results from the past two weeks. Stop when searches stop turning up
companies you haven't seen.

## 3. Verify each candidate

Open each candidate with WebFetch from a link that came back in a search or
page result. Include a role only when the fetched page shows the job title
and a way to apply. Take the title, location, workplace (remote, hybrid,
on-site) and pay from the page itself, never from a search snippet or the
URL. Skip anything you can't verify, and skip roles that say they're closed
or expired.

Note on the page, when present:
- a pay range (record it like `$180K–$240K`)
- remote roles limited to Pacific, Central or Eastern time hours
  (flag: `asks for PT/CT/ET hours`)
- remote roles that exclude Colorado (flag: `may exclude Colorado`) or list
  allowed states without Colorado (flag: `limited state list, Colorado not named`)

## 4. Write the inbox

Read `state/sweep_inbox.json` if it exists, keep any items still in it, and
add your verified roles. Format:

```json
{
  "updated": "YYYY-MM-DD",
  "items": [
    {
      "company": "Acme Robotics",
      "title": "Director of Solutions Engineering",
      "url": "https://job-boards.greenhouse.io/acme/jobs/123",
      "location": "Remote - US",
      "workplace": "Remote",
      "family": "Solution Consulting",
      "level": "Director",
      "pay": "$190K–$240K",
      "flags": [],
      "found": "YYYY-MM-DD",
      "focus": false
    }
  ],
  "suggest_add": ["Acme Robotics (2 roles)"]
}
```

`family` is one of `Solution Consulting`, `Product Support`, `Forward Deployed`.
`level` is `Director` (Director or Head titles) or `Senior Manager`; the digest
lists Senior Manager roles in their own section.
Set `focus` to `true` when the company's main business is in one of the focus
industries above; the digest lists those roles in their own section at the top.
Put a company in `suggest_add` when you verified 2 or more matching roles there.

Also append a short entry to `state/sweep_log.md`: the date, searches run,
candidates opened, roles verified (Director and Senior Manager counts), and
anything that didn't work.

## 5. Save

Commit only `state/sweep_inbox.json` and `state/sweep_log.md` with the message
`Weekly sweep YYYY-MM-DD`, pull with rebase, and push to the default branch.
If the push fails, say so plainly in your final message and include the
verified roles there instead.

## 6. Start the daily run

After a successful push, start the `Job watch` workflow yourself so the roles
post right away instead of waiting on GitHub's schedule (which sometimes skips
runs): `actions_run_trigger` with method `run_workflow`, workflow
`jobwatch.yml`, ref `main`. That run posts the digest; the scheduled runs later
that day see it already ran and skip, so nothing posts twice. Then check
`actions_list` (`list_workflow_runs` for `jobwatch.yml`) once or twice over the
next few minutes and report whether the run succeeded. Skip this step if the
push failed.

## Rules

- Never invent a posting, pay range, or location. If it wasn't on a page you
  fetched, it doesn't go in.
- Don't change any other file in the repo.
- Don't send messages, apply, or contact anyone. Starting the `Job watch`
  workflow in step 6 is the one allowed way the sweep leads to a Slack post.
