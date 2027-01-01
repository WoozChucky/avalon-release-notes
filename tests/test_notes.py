from avalon_release_notes.notes import is_bot, player_note

TEMPLATE = """## What

Player note: <!-- Required. One plain sentence a player would understand. -->
"""


def test_reads_the_note():
    assert player_note("## What\nx\n\nPlayer note: Heals no longer lower health.\n") == "Heals no longer lower health."


def test_the_template_hint_alone_is_not_a_note():
    assert player_note(TEMPLATE) is None


def test_a_filled_template_counts():
    body = TEMPLATE.replace("<!-- Required. One plain sentence a player would understand. -->", "<!-- hint -->Faster builds.")
    assert player_note(body) == "Faster builds."


def test_missing_or_empty_is_none():
    assert player_note(None) is None
    assert player_note("no note here") is None
    assert player_note("Player note:   \n") is None


def test_accepts_bold_and_list_forms():
    assert player_note("**Player note:** Faster builds.") == "Faster builds."
    assert player_note("- Player note: Faster builds.") == "Faster builds."
    assert player_note("player NOTE: x") == "x"


def test_the_first_note_wins():
    assert player_note("Player note: a\nPlayer note: b") == "a"


def test_bots():
    assert is_bot("renovate[bot]") and is_bot("dependabot[bot]")
    assert not is_bot("WoozChucky") and not is_bot(None)


def test_first_person_is_spotted():
    from avalon_release_notes.notes import first_person
    for note in ("I fixed the heals.", "We now cap health.", "Fixed my mistake in the loot table.",
                 "Our servers restart faster.", "Heals no longer confuse us.", "I've added a launcher setting."):
        assert first_person(note), note
    for note in ("Fixed an issue where heals could raise health above the maximum.",
                 "Added browser sign-in to the launcher.", "The US realm list loads faster.",
                 "Improved world server start-up time.", "No gameplay changes: CI now checks pull request titles."):
        assert not first_person(note), note


def test_a_note_that_begins_with_no_gameplay_changes_is_internal_or_refused():
    from avalon_release_notes.notes import internal, internal_in_other_words
    assert internal("No gameplay changes: faster builds.")
    assert not internal_in_other_words("No gameplay changes: faster builds.")
    for rest in (" yet: the farmland gets its wolves.", ".", "", ":", ": ", ", faster builds.", " to Fury were kept."):
        note = f"No gameplay changes{rest}"
        assert not internal(note) and internal_in_other_words(note), note


def test_patch_note_words_that_look_like_first_person_are_fine():
    from avalon_release_notes.notes import first_person
    for note in ("Improved disk I/O during loading.", "Fixed Rank I of Frostbolt dealing no damage.",
                 "Added a new gold mine to Elwynn Forest.", 'Fixed a typo in "My Account".',
                 "Tier I talents now unlock at level 10."):
        assert not first_person(note), note
    assert first_person("I improved disk I/O.")


def test_the_word_highlight_in_front_marks_a_note_and_is_taken_off():
    from avalon_release_notes.notes import highlighted
    assert highlighted("Highlight: Added waypoints.") == (True, "Added waypoints.")
    assert highlighted("highlight:Added waypoints.") == (True, "Added waypoints.")
    for note in ("Added waypoints.", "Highlight colors can be chosen.", "Added a list. Highlight: waypoints.", "Highlight:"):
        assert highlighted(note) == (False, note), note
