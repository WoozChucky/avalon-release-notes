"""The `Player note:` line every pull request carries (bots excepted)."""
import re

_COMMENT = re.compile(r"<!--.*?-->", re.S)
_NOTE = re.compile(r"^[ \t>*-]*player note:\**[ \t]*(?P<text>.*)$", re.I | re.M)


def player_note(body: str | None) -> str | None:
    match = _NOTE.search(_COMMENT.sub("", body or ""))
    if not match:
        return None
    text = match["text"].strip().strip("*").strip()
    return text or None


# Patch notes speak about the game, not the author: "Fixed an issue where…", never "I fixed…".
# Quoted text (a menu name, a quest title) is not the author speaking. "us" and "me" count only in lower
# case ("the US realm"), and a Roman numeral I after Rank/Tier/Phase, or in "I/O", is not a pronoun.
_QUOTED = re.compile(r'"[^"]*"|“[^”]*”')
_PRONOUN_I = re.compile(r"(?<![\w/])I(?:'m|'ve|'d|'ll)?(?![\w/])")
_NUMERAL_BEFORE = re.compile(r"\b(?:Rank|Tier|Phase|Act|Part|Chapter|Wave|Mark|Level)\s+$")
_OTHER = re.compile(r"\b(?:us|me)\b|\b(?i:we|we're|we've|we'll|we'd|our|ours|my)\b")


def first_person(note: str) -> bool:
    text = _QUOTED.sub(" ", note)
    if _OTHER.search(text):
        return True
    return any(not _NUMERAL_BEFORE.search(text[:m.start()]) for m in _PRONOUN_I.finditer(text))


# How a note says that players will notice nothing: "No gameplay changes: ...", colon and all. The changelog hides
# this form only, and the check refuses other wordings, "No gameplay changes yet: ..." too: guessing what one means
# would either hide a change from players or show them internal work.
_NO_GAMEPLAY = re.compile(r"no gameplay changes:\s*\S", re.I)
_OTHER_WORDS = re.compile(
    r"(?:\w+ )?nothing visible\b(?=\s*(?:[:.,;–—-]|$|to players|for players))|no (?:gameplay|visible|player[- ]facing) changes?\b"
    r"|nothing changes for players\b", re.I)


def internal(note: str) -> bool:
    return _NO_GAMEPLAY.match(note) is not None


def internal_in_other_words(note: str) -> bool:
    return not internal(note) and _OTHER_WORDS.match(note) is not None


# "Highlight: Added waypoints." marks one of a release's most important changes: the launcher shows those first.
_HIGHLIGHT = re.compile(r"highlight:\s*(?P<text>\S.*)", re.I)
_NEARLY_HIGHLIGHT = re.compile(r"highlights?\s*(?:[:,;–—-]|$)", re.I)


def highlighted(note: str) -> tuple[bool, str]:
    """Whether a note carries the mark, and the note without it."""
    match = _HIGHLIGHT.match(note)
    return (True, match["text"]) if match else (False, note)


def nearly_highlighted(note: str) -> bool:
    return not highlighted(note)[0] and _NEARLY_HIGHLIGHT.match(note) is not None


def is_bot(login: str | None) -> bool:
    return (login or "").endswith("[bot]")
