from avalon_release_notes.entry import PullRequest, build_entry, make_item, render_text


def pr(n, title, body="Player note: Note %d.", author="WoozChucky", merged="2026-09-27T12:00:0%dZ"):
    return PullRequest(n, title, body % n if "%d" in body else body, author, merged % (n % 10), f"https://gh/pull/{n}")


def test_kinds_follow_the_title_type():
    kinds = [make_item(pr(n, t), public=False)["kind"] for n, t in [
        (1, "feat: a"), (2, "perf(world): b"), (3, "fix: c"), (5, "Auth: old style")]]
    assert kinds == ["new", "improved", "fixed", "changed"]


def test_another_type_is_shown_as_changed_only_when_its_note_says_something_to_players():
    kinds = [make_item(pr(n, "refactor(world): x", body), public=False)["kind"] for n, body in [
        (1, "Player note: Renamed the Healer class to Cleric."),
        (2, "Player note: No gameplay changes: smaller functions."),
        (3, "no note at all"), (4, "")]]
    assert kinds == ["changed", "internal", "internal", "internal"]


def test_bot_prs_are_dependencies_titled_by_their_summary():
    item = make_item(pr(6, "chore(deps): update xunit to v3", body="", author="renovate[bot]"), public=False)
    assert item == {"kind": "dependencies", "text": "update xunit to v3"}


def test_the_note_is_the_text_and_a_breaking_title_leaves_no_mark():
    item = make_item(pr(7, "feat(api)!: drop v1"), public=False)
    assert item == {"kind": "new", "text": "Note 7."}


def test_a_note_without_gameplay_changes_is_internal_whatever_the_title_type():
    kinds = [make_item(pr(n, title, f"Player note: {note}"), public=False)["kind"] for n, title, note in [
        (1, "feat: a", "No gameplay changes: faster builds."),
        (2, "perf: b", "no gameplay changes: fewer allocations."),
        (3, "Auth: old style", "No gameplay changes: a new table."),
        # These do say what players notice.
        (4, "fix: c", "Fixed a failed teleport going unlogged; no gameplay changes otherwise."),
        (5, "feat: d", "No gameplay changes to Fury were kept: it is gone.")]]
    assert kinds == ["internal", "internal", "internal", "fixed", "new"]


def test_a_highlight_is_marked_and_loses_the_word():
    item = make_item(pr(1, "feat: a", "Player note: Highlight: Added [item:14]."), public=False,
                     lookup=lambda kind, id, world: "Barkplate Helm")
    assert item == {"kind": "new", "text": "Added [item:14|Barkplate Helm].", "highlight": True}


def test_internal_work_is_never_a_highlight():
    item = make_item(pr(1, "feat: a", "Player note: Highlight: No gameplay changes: faster builds."), public=False)
    assert item == {"kind": "internal", "text": "No gameplay changes: faster builds."}


def test_a_missing_note_falls_back_to_the_summary():
    assert make_item(pr(8, "fix(world): heals cap at max", body="no note"), public=False)["text"] == "heals cap at max"


def test_public_items_link_their_pr_private_ones_do_not():
    assert make_item(pr(9, "fix: x"), public=True)["prUrl"] == "https://gh/pull/9"
    assert "pr" not in make_item(pr(9, "fix: x"), public=False)


def test_build_entry_orders_items_by_merge_time_and_hides_release_url_for_private():
    e = build_entry(product="client", channel="ptr", version="0.1.0", build="0.1.0+5.abc", commit="c" * 40,
                    published_at="2026-09-27T18:00:00Z", release_url="https://x", public=False,
                    prs=[pr(2, "fix: b"), pr(1, "feat: a")])
    assert [i["text"] for i in e["items"]] == ["Note 1.", "Note 2."]
    assert e["releaseUrl"] is None and e["schema"] == 1 and e["channel"] == "ptr"


def test_render_text_groups_and_sums_up_internal_changes_in_one_line():
    e = build_entry(product="client", channel="ptr", version="v", build="b", commit="c", published_at="t",
                    release_url=None, public=False,
                    prs=[pr(1, "feat: a"), pr(2, "fix(x)!: b"), pr(3, "ci: c", "Player note: No gameplay changes: c."), pr(4, "chore(deps): d", body="", author="renovate[bot]")])
    assert render_text(e) == "New:\n- Note 1.\n\nFixed:\n- Note 2.\n\nBehind-the-scenes improvements."


def test_render_text_without_player_facing_changes():
    e = build_entry(product="server", channel=None, version="v", build=None, commit="c", published_at="t",
                    release_url=None, public=True, prs=[pr(3, "ci: c", "Player note: No gameplay changes: c.")])
    assert render_text(e) == "Behind-the-scenes improvements."
    empty = dict(e, items=[])
    assert render_text(empty) == "No player-facing changes."


def test_make_item_resolves_the_note_through_the_lookup():
    item = make_item(pr(1, "feat: a", "Player note: Added [item:14]."), public=False,
                     lookup=lambda kind, id, world: "Barkplate Helm")
    assert item["text"] == "Added [item:14|Barkplate Helm]."


def test_make_item_without_a_lookup_resolves_nothing():
    assert make_item(pr(1, "feat: a", "Player note: Added [item:14]."), public=False)["text"] == "Added [item:14]."


def test_build_entry_threads_the_lookup_and_warnings():
    warnings = []
    entry = build_entry(product="server", channel=None, version="1", build=None, commit="c", published_at="t",
                        release_url=None, prs=[pr(1, "feat: a", "Player note: Added [item:14].")], public=False,
                        lookup=lambda k, i, w: None, warn=warnings.append)
    assert entry["items"][0]["text"] == "Added [item:14]." and len(warnings) == 1


def test_render_text_prints_plain_names():
    entry = {"items": [{"kind": "new", "text": "Added [item:14|Barkplate Helm] and [ability:2]."}]}
    assert render_text(entry) == "New:\n- Added Barkplate Helm and ability #2."


def test_render_text_leaves_the_mark_out_of_older_entries_too():
    assert render_text({"items": [{"kind": "new", "text": "Added a thing.", "breaking": True}]}) == "New:\n- Added a thing."
