"""A changelog entry (spec section 4) and its plain-text rendering for the client manifest."""
from dataclasses import dataclass

from avalon_release_notes.gamelinks import plain, resolve
from avalon_release_notes.notes import highlighted, internal, is_bot, player_note
from avalon_release_notes.titles import Title, parse_title

_KIND_BY_TYPE = {"feat": "new", "perf": "improved", "fix": "fixed"}
_SECTIONS = [("new", "New"), ("improved", "Improved"), ("fixed", "Fixed"), ("changed", "Changed")]
_HIDDEN = ("internal", "dependencies")


@dataclass(frozen=True)
class PullRequest:
    number: int
    title: str
    body: str | None
    author: str
    merged_at: str
    url: str


def kind_for(title: Title, bot: bool, note: str | None) -> str:
    if bot:
        return "dependencies"
    if note and internal(note):
        return "internal"  # a feat or a fix can be internal work too: the note says whether players notice it
    if title.type is None:
        return "changed"  # a title from before the convention (backfill)
    # A chore or a refactor whose note does say something to players is shown; without a note it is internal.
    return _KIND_BY_TYPE.get(title.type, "changed" if note else "internal")


def make_item(pr: PullRequest, *, public: bool, lookup=None, warn=None) -> dict:
    title = parse_title(pr.title)
    bot = is_bot(pr.author)
    # pr-check requires the note before merge; a PR from before the rollout falls back to its title.
    note = None if bot else player_note(pr.body)
    highlight, note = highlighted(note) if note else (False, note)
    text = note or title.summary
    if lookup is not None:
        text, warnings = resolve(text, lookup)
        for w in warnings:
            if warn:
                warn(w)
    # A breaking title (feat!) concerns developers; what it means for players is in the note.
    item = {"kind": kind_for(title, bot, note), "text": text}
    if highlight and item["kind"] not in _HIDDEN:
        item["highlight"] = True
    if public:
        item["pr"] = pr.number
        item["prUrl"] = pr.url
    return item


def build_entry(*, product, channel, version, build, commit, published_at, release_url, prs, public, lookup=None, warn=None) -> dict:
    ordered = sorted(prs, key=lambda p: (p.merged_at, p.number))
    return {
        "schema": 1,
        "product": product,
        "channel": channel,
        "version": version,
        "build": build,
        "commit": commit,
        "publishedAt": published_at,
        "releaseUrl": release_url if public else None,
        "items": [make_item(p, public=public, lookup=lookup, warn=warn) for p in ordered],
    }


def render_text(entry: dict) -> str:
    lines: list[str] = []
    for kind, label in _SECTIONS:
        items = [i for i in entry["items"] if i["kind"] == kind]
        if items:
            lines += [f"{label}:"] + [f"- {plain(i['text'])}" for i in items] + [""]
    if any(i["kind"] in _HIDDEN for i in entry["items"]):
        lines.append("Behind-the-scenes improvements.")
    elif not lines:
        lines.append("No player-facing changes.")
    return "\n".join(lines).strip()
