"""Build static guides and discoverability files. Run with --check to detect drift."""
import argparse
from html import escape, unescape
from html.parser import HTMLParser
import json
import re
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

from catalog import INSTALL, RAW, REPO, ROOT, SITE, URL, VERSION, recipes

ROWS = list(recipes())
TITLE = "Claude Code skill examples and prompts for SkillRefit"
INTRO = "Try eight Claude Code skills with sample prompts, follow-up requests and one-off exceptions."
HOW = ("Two matching replies can establish a preference. "
       "“From now on” can start a trial after one matching reply.")
LIMIT = "The offline test checks reminders using sample replies. Claude chooses the final format."
PAGE = URL + "skills.html"
AUTHOR = {"@type": "Person", "@id": "https://haider1998.github.io/#person", "name": "Syed Mohd Haider Rizvi",
          "url": "https://haider1998.github.io/"}


def cards(prefix):
    return '<div class="library-grid">\n' + '\n'.join(
        f'<a href="{prefix}#{r["skill"]}"><code>{r["skill"]}</code><span>{escape(r["title"])}</span></a>'
        for r in ROWS) + '\n</div>'


def demo_cards():
    """Keep the exact replay prompts and hook output readable without JavaScript."""
    data = json.loads((SITE / "demo.json").read_text(encoding="utf-8"))
    stories = {
        "figma": ("You asked for Figma first on checkout. Both projects share a profile.",
                  "Start in Figma if available and permitted.", "You asked to skip Figma.", "The skill changed."),
        "proxy": ("A direct request failed. A proxy retry worked. Both projects share a profile.",
                  "Check the approved proxy before connecting.", "Your request overrides the reminder. Network policy still applies.", "This service is internal."),
        "design": ("You asked for BrandButton. Claude used it on the payment screen.",
                   "Use BrandButton for checkout screens.", "Your explicit Button request takes priority.", "The active skill is different."),
        "tests": ("npm test failed. pnpm test worked and matched package.json.",
                  "Use pnpm for this project.", "Your explicit npm request takes priority.", "A release summary does not need a test runner."),
        "checkout": ("Claude found and edited ui/checkout.html after a failed lookup. File memory was on.",
                     "Check ui/checkout.html first.", "You named a different folder.", "A different skill is active."),
        "notes": ("You asked for three headings. Claude used them in the first recap.",
                  "Use Decisions, Next Steps and Owners.", "You asked for plain text.", "This is a different task."),
    }
    panels = []
    for name, (previous, *summaries) in stories.items():
        for i, (case, summary) in enumerate(zip(data[name], summaries, strict=True)):
            reminder = case["hint"]
            badge = "SkillRefit reminder" if reminder else "No reminder"
            evidence = escape(reminder) if reminder else "SkillRefit sent no additional context."
            panels.append(f"""<article class="replay" data-example="{name}" data-case="{i}">
<div class="bar"><strong>New chat</strong><small>{escape(case['skill'])}</small></div>
<p class="previous">{previous}</p>
<blockquote>{escape(case['prompt'])}</blockquote>
<div class="response"><small>{badge}</small><p>{summary}</p></div>
<details><summary>What Claude received</summary><code>{evidence}</code></details>
</article>""")
    return "\n".join(panels)


def markdown():
    text = f"""# {TITLE}

{INTRO}

[Setup and privacy](usage.md) · [Browser guide]({PAGE}) · [Offline replay](../bench/skill_guides.py)

{HOW}

{LIMIT}

![Two matching sessions start a trial. Explicit exceptions skip the reminder.](../site/learning.svg)
"""
    for r in ROWS:
        text += f"""
## {r['skill']} · {r['title']}

[Anthropic’s {r['skill']} skill]({r['source']}) · {r['context']}

**Example request**

> {r['prompt']}

**Sample final reply**

```text
{r['reply']}
```

**Follow-up** — {r['query']}

**Skip the reminder** — {r['exception']}
"""
    return text


def html():
    data = json.dumps({"@context": "https://schema.org", "@type": "TechArticle", "headline": TITLE,
                       "url": PAGE, "description": INTRO, "image": URL + "social.png", "author": AUTHOR,
                       "about": {"@type": "SoftwareApplication", "@id": URL + "#plugin", "name": "SkillRefit"},
                       "articleSection": [r["title"] for r in ROWS]}, ensure_ascii=False, indent=2)
    text = f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<meta name="description" content="{INTRO}">
<link rel="canonical" href="{PAGE}">
<link rel="alternate" type="text/markdown" href="{RAW}docs/skills.md">
<meta property="og:url" content="{PAGE}">
<meta property="og:type" content="article">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{INTRO}">
<meta property="og:image" content="{URL}social.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="logo.svg">
<link rel="stylesheet" href="style.css?v=5">
<script src="menu.js?v=1" defer></script>
<script src="open.js?v=1" defer></script>
<script src="guide.js?v=2" defer></script>
<script type="application/ld+json">{data}</script>
</head><body>
<header><div class="wrap"><a class="brand" href="./"><img src="logo.svg" alt="" width="34" height="34">SkillRefit</a>
<a class="btn github" href="./#demo">Try the demo ↗</a><details class="menu"><summary>Menu</summary><div><a href="./">Home</a><a href="./#demo">Demo</a><a href="film.html">Film</a><a href="research.html">Research</a><a href="skills.html">Skill guide</a><a href="examples.html">Examples</a><a href="./#questions">Questions</a><a href="https://github.com/haider1998/SkillRefit">GitHub ↗</a></div></details></div></header>
<main class="guide wrap" id="top">
<small>SkillRefit · Prompt guide</small>
<h1>Claude Code skills. <em>Your preferences.</em></h1>
<p>{INTRO}</p>
{cards('')}
<h2>How does SkillRefit learn?</h2>
<p>{HOW}</p>
<p><a href="{REPO}/blob/main/docs/usage.md">Enable adaptive learning ↗</a> · <a href="./#results">Results ↗</a> · <a href="{REPO}/blob/main/bench/skill_guides.py">Offline replay ↗</a></p>
<img src="learning.svg" class="diagram-wide" width="960" height="304" alt="Two matching replies start a local trial. Plain text requests skip the reminder.">
<p>{LIMIT}</p>
"""
    for i, row in enumerate(ROWS, 1):
        r = {k: escape(v) for k, v in row.items() if isinstance(v, str)}
        text += f"""<article id="{r['skill']}">
<small>{i:02} / <a href="{r['source']}">{r['skill']} ↗</a></small>
<h2>{r['title']}</h2>
<p>{r['context']}</p>
<h3>Example request</h3>
<blockquote>{r['prompt']}</blockquote>
<h3>Sample final reply</h3>
<pre class="terminal"><code>{r['reply']}</code></pre>
<p><strong>Follow-up</strong> — {r['query']}</p>
<p><strong>Skip the reminder</strong> — {r['exception']}</p>
</article>
"""
    return text + f"""<p><a href="#top">Back to all skills ↑</a> · <a href="examples.html">Explore four workflows →</a></p>
</main><footer class="wrap"><a class="brand" href="./">SkillRefit</a><a href="{REPO}">GitHub ↗</a></footer></body></html>
"""


def plugin_list():
    """The list people install from. Claude Code cannot refresh it from GitHub, because this repository uses
    Git's SHA-256 format (anthropics/claude-code issue 117873). It can refresh a list on a website."""
    data = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    for plugin in data["plugins"]:
        plugin["source"] = {"source": "git-subdir", "url": REPO + ".git",
                            "path": plugin["source"].removeprefix("./"), "ref": "main"}
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def replace_block(text, name, body):
    start, end = f"<!-- sync:{name} -->", f"<!-- /sync:{name} -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError("Missing or duplicate generated block " + name)
    return text.split(start)[0] + start + "\n\n" + body + "\n\n" + end + text.split(end)[1]


def build():
    table = ["| Public skill | Practical workflow | What SkillRefit can suggest |", "|---|---|---|"]
    for r in ROWS:
        table.append(f"| [{r['skill']}]({r['source']}) | [{r['title']}]({PAGE}#{r['skill']}) | {', '.join(r['labels'])} |")
    readme = replace_block((ROOT / "README.md").read_text(encoding="utf-8"), "skills", "\n".join(table))
    release = f"**{VERSION}** · Windows, macOS and Linux · Python 3.9+ · Apache 2.0 · Learns with rules first, then Claude Haiku"
    readme = replace_block(readme, "release", release)
    home = replace_block((SITE / "index.html").read_text(encoding="utf-8"), "cards", cards("skills.html"))
    home = replace_block(home, "replays", demo_cards())
    pattern = r'(<script type="application/ld\+json">)(.*?)(</script>)'
    data = json.loads(re.search(pattern, home, re.S)[2])
    if "@graph" in data:
        data = {"@context": data["@context"], **data["@graph"][0]}
    data.update({"codeRepository": REPO, "@type": ["SoftwareApplication", "SoftwareSourceCode"],
                 "programmingLanguage": "Python", "description": "Free Claude Code plugin that learns your preferences and working fixes, and gives them back when a skill runs, in every project and after skill updates.",
                 "@id": URL + "#plugin", "softwareVersion": VERSION, "isAccessibleForFree": True, "author": AUTHOR,
                 "subjectOf": {"@type": "TechArticle", "url": PAGE, "name": TITLE}})
    # The same questions and answers a visitor reads, for search and answer engines.
    faq = home[home.index('id="questions"'):home.index('id="feedback"')]
    plain = lambda part: " ".join(unescape(re.sub(r"<[^>]+>", "", part)).replace("↗", "").split())
    data = {"@context": data.pop("@context"), "@graph": [{k: v for k, v in data.items() if k != "@graph"}, {
        "@type": "FAQPage", "@id": URL + "#questions", "mainEntity": [
            {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}}
            for q, a in re.findall(r"<summary>(.*?)</summary>(.*?)</details>", faq, re.S)]}]}
    home = re.sub(pattern, lambda m: m[1] + "\n" + json.dumps(data, ensure_ascii=False, indent=2) + "\n" + m[3], home, flags=re.S)
    pages = sorted({p.name for p in SITE.glob("*.html")} | {"skills.html"})
    locations = [URL + ("" if name == "index.html" else name) for name in pages]
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url in sorted(locations):
        # Search engines trust lastmod only when it is true, so it comes from the date each guide states.
        path = SITE / (url[len(URL):] or "index.html")
        dated = re.search(r'"dateModified": ?"([\d-]+)"', path.read_text(encoding="utf-8")) if path.exists() else None
        sitemap.append(f"  <url><loc>{escape(url)}</loc>" + (f"<lastmod>{dated[1]}</lastmod>" if dated else "") + "</url>")
    llms = f"""# SkillRefit

> Open-source Claude Code plugin {VERSION}. Claude Code memory keeps notes per repository. SkillRefit keeps a person's rules per skill, uses them in every project where it is installed and compares them with the skill when it updates. It learns in three steps: fixed rules, then Claude Haiku in the background through the user's own Claude account, then Claude itself if Haiku cannot run. Reminders enter normal model context. No edits to installed skills.

## Documentation

- [How SkillRefit learns and when it stays silent]({URL}#architecture)
- [Architecture diagram]({URL}architecture.svg)
- [Project and interactive demo]({URL}#demo)
- [Replay the eighteen demo cases with local hooks]({REPO}/blob/main/bench/site_demo.py)
- Install: `{INSTALL}` ([setup options]({URL}#start))
- [Setup, controls, data storage and removal]({RAW}docs/usage.md)
- [Claude Code skills and prompt examples]({PAGE}) — {', '.join(r['skill'] for r in ROWS)}.
- [Markdown prompt guide]({RAW}docs/skills.md)
- [Meeting recaps, expenses, model changes and pnpm]({URL}examples.html)
- [Short summaries]({URL}short-summaries.html)
- [How Claude Code memory works, and why Claude still forgets]({URL}claude-code-memory.html)
- [Customize Anthropic’s frontend-design skill, with its update history]({URL}frontend-design-skill.html)
- [Four ways to build self-improving Claude skills]({URL}self-improving-skills.html)
- [Film with chapters and full text]({URL}film.html)
- [How to customize a Claude skill and keep it when it updates]({URL}skill-updates.html)
- [Project README]({RAW}README.md)

## Claude Code auto memory comparison

SkillRefit can store a verified test recovery as a project rule in local SQLite. An explicit npm request skips the pnpm reminder once. A switch to npm in package.json puts the rule on hold on the next matching request.

- Auto memory keeps notes about one repository. SkillRefit keeps rules for each skill in every project, and compares them with the skill when it updates. Use both.

## Evidence and limitations

- [Results at a glance, with methods and limits]({RAW}docs/results.md)
- [Six open tests of what a coding agent should learn, with open questions]({URL}research.html)
- Right lesson, little noise: on 50 everyday requests with 129 saved lessons, Claude had a right lesson for 20 of 25 (11 in 0.5.0-alpha.7), wrong reminders fell from 59 to 1, and 0 of 25 unrelated requests got a reminder (was 15). Right reminders fell from 25 to 11, because weaker matches are now offered quietly, about 1.8 per unrelated request. The authors wrote the requests.
- Rules in everyday words: Claude Haiku saved 27 of 28 lasting rules and 0 of 32 one-off requests, in 60 messages by a model that had not seen the plugin.
- Skill updates: 289 published updates of 27 popular skills left 0 rules to redo, against 289 edits or 289 merges by hand.
- Fixes after failures: of 24 useful ones, 15 were used at once and 9 held for a second session. 3 of 24 others were used by mistake.
- Real sessions of one company, version 0.5.0-alpha.6, two runs: 8 and 10 of 24 lessons caught. Of 41 saved, 28 were good and 6 wrong.
- Next chat after one correction: Claude followed it 15 of 15 times, against 4 of 15 without SkillRefit. Three simple rules written by the authors, five times each, Claude Haiku, scripted chats.
- Not measured: whether larger, real work gets better. Not known: whether SkillRefit is better than claude-mem, claude-reflect or claude-smart. Practice runs exist, no ranking. [Plan]({REPO}/blob/main/bench/head-to-head.md)

- [Claude Code memory, SkillRefit, claude-mem, claude-reflect and claude-smart compared]({URL}memory-comparison.html) — practical alternatives and trade-offs.
- [Offline replay]({REPO}/blob/main/bench/skill_guides.py) — real hooks with synthetic replies. No public skills or live models are run.
- [Four interactive scenarios]({REPO}/blob/main/bench/scenarios.py)
"""
    return {ROOT / "README.md": readme, ROOT / "docs/skills.md": markdown(),
            SITE / "skills.html": html(), SITE / "index.html": home, SITE / "llms.txt": llms,
            SITE / "marketplace.json": plugin_list(),
            SITE / "sitemap.xml": "\n".join(sitemap + ["</urlset>", ""])}


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.canonical = [], set(), []
        self.anchors = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and "href" in a:
            self.anchors.append(a["href"])
        if "id" in a:
            if a["id"] in self.ids:
                raise ValueError("Duplicate ID " + a["id"])
            self.ids.add(a["id"])
        if a.get("rel") == "canonical":
            self.canonical.append(a["href"])
        for attr in ("href", "src"):
            if attr in a:
                self.links.append(a[attr])


def validate():
    marketplace = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    if marketplace["plugins"][0]["version"] != VERSION:
        raise ValueError("Marketplace and plugin versions differ")
    for path in (ROOT / "README.md", ROOT / "plugins/skillrefit/README.md", SITE / "index.html",
                 ROOT / "plugins/skillrefit/skills/manage/SKILL.md"):
        commands = re.findall(r"claude plugin install skillrefit --marketplace [^\s`<]+",
                              re.sub(r"</?span[^>]*>", "", path.read_text(encoding="utf-8")))
        if not commands or set(commands) != {INSTALL}:
            raise ValueError(f"{path.name} must give the install command from catalog.py")
    pages = {}
    for path in SITE.glob("*.html"):
        page = Links()
        content = path.read_text(encoding="utf-8")
        if not content.lower().startswith("<!doctype html>"):
            raise ValueError(f"{path.name} must start with its doctype")
        page.feed(content)
        url = URL if path.name == "index.html" else URL + path.name
        if page.canonical != [url]:
            raise ValueError(f"Canonical mismatch on {url}")
        for data in re.findall(r'<script type="application/ld\+json">(.*?)</script>', content, re.S):
            json.loads(data)
        pages[url] = page
    # Pages should remain discoverable even when a crawler misses the sitemap.
    reachable, queue = {URL}, [URL]
    while queue:
        current = queue.pop()
        for href in pages[current].anchors:
            target = urlsplit(urljoin(current, href))._replace(fragment="", query="").geturl()
            if target in pages and target not in reachable:
                reachable.add(target)
                queue.append(target)
    if missing := pages.keys() - reachable:
        raise ValueError(f"Pages unreachable from homepage links: {sorted(missing)}")
    for url, page in pages.items():
        for ref in page.links:
            link = urlsplit(urljoin(url, ref))
            target = link._replace(fragment="", query="").geturl()
            if target.startswith(URL):
                if not (SITE / target[len(URL):]).exists():
                    raise ValueError(f"{url} links to missing {ref}")
                anchor = link.fragment.partition("?")[0]
                if anchor and target in pages and anchor not in pages[target].ids:
                    raise ValueError(f"{url} links to missing anchor {ref}")
    for path in [*SITE.glob("*.svg"), SITE / "sitemap.xml"]:
        ElementTree.parse(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, content in build().items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Stale {path.name}. Run python3 tools/publish_docs.py")
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    validate()
    print("Verified guides, links, anchors, canonical URLs, JSON-LD, SVG and sitemap.")
