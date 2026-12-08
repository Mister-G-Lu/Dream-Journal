#!/usr/bin/env python3
"""Match 5-star dream rows from Google Spreadsheet `Five star dream's` to
`data/9spaceking-dreams-indexed.json`, label matched dreams with a `5/5` rating, and add
the spreadsheet-only 5/5 dreams as clearly marked draft entries.

Two passes, both idempotent:
  1. 59 spreadsheet dreams whose text is already in the dataset get `rating: "5/5"` plus a
     `five_star_spreadsheet` provenance block (see MATCHED_DREAMS).
  2. the 54 spreadsheet dreams with no counterpart in the dataset are added as entries with
     `content_status: "spreadsheet_events_draft"`, their `content` synthesised only from the
     spreadsheet's event outline / color-feel notes / one-line summaries / comments
     (see SPREADSHEET_DRAFT_DREAMS). These are drafts, not the author's original prose.

Spreadsheet ID: 1-P4MH3KED4iVHzKcUq0r7gmQEi-ryXYChI6OHCvLkjc
Sheets analyzed:
  - Events (104 dream rows, R002..R114)
  - colors, feels, labels (103 dream rows, R002..R104; note R095 'subcon. invites me...'
    is in `colors, feels, labels` while R104 'Gather End' and R114 'Ingenious' are in `Events`)
  - Overall, Theory (Rankings, Reoccurring characters, Grouping of 5/5 Dreams, monthly counts;
    note A23:I30 'Theoretical Dreams vs Events' are explicitly unwitnessed wish-list dreams)
  - calendar (monthly placements and Best/Runner-up of year for 2013-2022, adding 9 post-April-2021
    5-star dreams beyond the `Events` sheet's April 2021 cutoff)

Usage::

    python3 scripts/label_five_star_dreams.py                  # dry run: report only
    python3 scripts/label_five_star_dreams.py --apply          # write the dataset in place
    python3 scripts/label_five_star_dreams.py --check          # exit 1 if the labels are missing
    python3 scripts/label_five_star_dreams.py --apply --output /tmp/out.json

This used to rewrite ``data/9spaceking-dreams-indexed.json`` unconditionally on
every run -- including a bare ``--help``, because it took no arguments at all.
A no-argument run now reports what it *would* change and writes nothing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = REPO_ROOT / "data" / "9spaceking-dreams-indexed.json"

SPREADSHEET_ID = "1-P4MH3KED4iVHzKcUq0r7gmQEi-ryXYChI6OHCvLkjc"
SPREADSHEET_URL = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit"

# Wording used for the version-3 documentation blocks in the JSON.
SCOPE_V3 = (
    "Version 3 adds 113 five-star annotations from the author's public Google Sheets tracker "
    "\"Five star dream's\": 59 existing records labelled 5/5 with structured spreadsheet provenance, "
    "plus 54 draft entries (content_status='spreadsheet_events_draft') rebuilt from the tracker's event "
    "outlines for the 5/5 dreams that have no surviving dream text in this dataset."
)
DRAFT_LIMITATION = (
    "Entries with content_status='spreadsheet_events_draft' are NOT the author's original dream text. "
    "They are draft reconstructions of the spreadsheet's five-star dreams that have no counterpart in "
    "this dataset (54 were added; Demonstration and E N I G M A have since gained user-supplied text "
    "and is no longer a draft). Their `content` synthesises only the spreadsheet's Events outline, "
    "colors/feels/labels notes, Overall, Theory one-line summaries and rating-trend chart, and cell "
    "comments, so treat them as rough summaries (event categories such as 'Fight', 'Music', 'Kiss') "
    "rather than quotes or full narratives."
)

# Verified 1-to-1 matches between spreadsheet rows and `data/9spaceking-dreams-indexed.json`.
# Each entry maps `record_id` -> curated spreadsheet metadata & match rationale.
MATCHED_DREAMS: dict[str, dict[str, Any]] = {
    # --- Pre-2015 ---
    "dream_id_197694": {
        "spreadsheet_label": "Nice meal W sis",
        "inferred_title": "Nice Meal With Sister",
        "events_row": 2,
        "cfl_row": 2,
        "year_section": "pre-2015 (2013)",
        "calendar_slot": "July R02: Nice Meal (2013)",
        "lucid_in_sheet": False,
        "events_listed": [
            "Walking Outdoors (beach)",
            "interaction (Sister)",
            "Taste food (drink too)",
            "Music",
        ],
        "match_evidence": (
            "Walks onto sandy beach with sister, eats cotton candy + hamburger + sweet drink "
            "('el ultimo agua'), ends with ascending guitar strings melody; matches 'Nice Meal With Sister' "
            "in Overall, Theory M30."
        ),
    },
    "dream_id_198942": {
        "spreadsheet_label": "2 adventures",
        "inferred_title": "Two Great Adventures",
        "events_row": 3,
        "cfl_row": 3,
        "year_section": "pre-2015 (2014)",
        "calendar_slot": "November R02: 2 Great (2014, ld)",
        "lucid_in_sheet": True,
        "events_listed": [
            "LUCID Outdoors (no effect)",
            "Adventure",
            "Romance",
        ],
        "match_evidence": (
            "Slightly lucid monster-slaying quest ending with an old man/wizard lesson, followed by "
            "a second romantic story in a coffee shop and rose garden; explicitly cross-referenced in "
            "dream_id_199610 as 'the action romance two great adventures mix'."
        ),
    },
    # --- 2015 (Jan-May) ---
    "dream_id_198619": {
        "spreadsheet_label": "Garden and telek.",
        "inferred_title": "New Way of Telekinesis",
        "events_row": 5,
        "cfl_row": 4,
        "year_section": "2015",
        "calendar_slot": "March R02: Beaut Garden",
        "lucid_in_sheet": False,
        "events_listed": [
            "Walking Indoors (nature)",
            "Visual spectacle",
            "Power + Interaction",
        ],
        "match_evidence": (
            "Enters house with complex switches/gears, descends into astounding flower-filled garden, "
            "and uses new telekinesis powers on a black monolith with girl's friends; cross-referenced in "
            "dream_id_211120 as 'new way of telekinesis'."
        ),
    },
    "dream_id_199610": {
        "spreadsheet_label": "Grand Exploration",
        "inferred_title": "Grand Exploration",
        "events_row": 6,
        "cfl_row": 5,
        "year_section": "2015",
        "calendar_slot": "April R02: Grand Exp. (LD)",
        "lucid_in_sheet": True,
        "events_listed": [
            "Explore Outdoors (Underwater)",
            "Walking",
            "LUCID (no effect)",
            "Kiss",
        ],
        "match_evidence": (
            "Explores sunken ship underwater (blue-green seaweeds, anchor), walks through settings, "
            "becomes lucid without changing plot, and ends by kissing girl on the lips as dream fades."
        ),
    },
    "dream_id_200069": {
        "spreadsheet_label": "Turn around",
        "inferred_title": "Turn Around",
        "events_row": 7,
        "cfl_row": 6,
        "year_section": "2015",
        "calendar_slot": "May R02: turn-around (ld)",
        "lucid_in_sheet": True,
        "events_listed": [
            "LUCID Outdoors (nature)",
            "Fight",
            "Power",
        ],
        "match_evidence": (
            "Losing an unwinnable war, becomes lucid, snaps fingers to convert warriors, sets traps, "
            "and bullets bounce off a golden invincibility glow (matches CFL color=Gold, powerful moment='invincible')."
        ),
    },
    "dream_id_200080": {
        "spreadsheet_label": "No one Beats Me",
        "inferred_title": "No One Beats Me",
        "events_row": 8,
        "cfl_row": 7,
        "year_section": "2015",
        "calendar_slot": "May R03: no one beats",
        "lucid_in_sheet": False,
        "events_listed": [
            "Walking Outdoors (street)",
            "Action",
            "Romance (Ellen)",
            "Fly failure",
        ],
        "match_evidence": (
            "Brags 'nobody can beat <my first name> to the airplane' to crush Ellen Wray, races toward inferred "
            "airport, jumps/runs into a net (matches CFL notes on Ellen, airport?, and fly failure)."
        ),
    },
    # --- 2015 (JUNE) ---
    "dream_id_200326": {
        "spreadsheet_label": "Sport of sticks",
        "inferred_title": "Sport of Sticks",
        "events_row": 10,
        "cfl_row": 8,
        "year_section": "2015 (JUNE)",
        "calendar_slot": "June R02: sport of sticks",
        "lucid_in_sheet": False,
        "events_listed": [
            "Action Outdoors (nature)",
        ],
        "match_evidence": (
            "Plays an invented outdoor green-field sport hitting a ball with a stick and counter-attacks "
            "to win right before the alarm."
        ),
    },
    "dream_id_200362": {
        "spreadsheet_label": "SLEIGHT OF CARDS",
        "inferred_title": "Sleight of Cards",
        "events_row": 11,
        "cfl_row": 9,
        "year_section": "2015 (JUNE)",
        "calendar_slot": "June R03: SLEIGHT",
        "lucid_in_sheet": False,
        "events_listed": [
            "Tricks + Dark Indoors (Home)",
        ],
        "match_evidence": (
            "Performs card magic tricks in the darkness ending with a red-and-blue card twist involving "
            "grandpa; author comment explicitly states 'the title was changed to sleight of cards'."
        ),
    },
    "dream_id_200382": {
        "spreadsheet_label": "Chronantagonist",
        "inferred_title": "Chronantagonist",
        "events_row": 12,
        "cfl_row": 10,
        "year_section": "2015 (JUNE)",
        "calendar_slot": "June R04: chronan (LD)",
        "lucid_in_sheet": True,
        "events_listed": [
            "Problem + Run Indoors",
            "LUCID Outdoors",
            "Power",
            "Talk",
        ],
        "match_evidence": (
            "Tricked by gun-wielding businessman indoors, runs out of crumbling building, becomes semi-lucid "
            "outdoors, talks with future self about time travel/armies."
        ),
    },
    "dream_id_200434": {
        "spreadsheet_label": "Getting girl",
        "inferred_title": "Getting Girl",
        "events_row": 13,
        "cfl_row": 11,
        "year_section": "2015 (JUNE)",
        "calendar_slot": "June R05: get girl",
        "lucid_in_sheet": False,
        "events_listed": [
            "Look Indoors",
            "Power",
            "Tricks",
        ],
        "match_evidence": (
            "Turns hand invisible in piranha tank, performs coin sleight-of-hand, and wins over a girl via "
            "a sly planned phoenix-engraved gold/silver coin delivery."
        ),
    },
    "dream_id_200507": {
        "spreadsheet_label": "Getting lunch box",
        "inferred_title": "Getting Lunch Box",
        "events_row": 14,
        "cfl_row": 12,
        "year_section": "2015 (JUNE)",
        "calendar_slot": "June R06: lunch box (ld)",
        "lucid_in_sheet": True,
        "events_listed": [
            "Problem Outdoors (school)",
            "Interaction",
            "LUCID",
            "Solution",
        ],
        "match_evidence": (
            "Lunchbox disappears during wave-crashing school ceremony; becomes lucid and rewinds time to "
            "recover the lunchbox with the shy girl by his side."
        ),
    },
    "dream_id_200522": {
        "spreadsheet_label": "Art of monarchy",
        "inferred_title": "Art of Monarchy",
        "events_row": 15,
        "cfl_row": 13,
        "year_section": "2015 (JUNE)",
        "calendar_slot": "June R07: monarchy",
        "lucid_in_sheet": False,
        "events_listed": [
            "Problem  Outdoors (nature)",
            "Raise the stakes",
            "Moral lesson",
        ],
        "match_evidence": (
            "Crosses sticky swamp under a petrification timer and learns moral lesson about overthrowing "
            "an oppressive dictatorship ('it doesn't have to be this way' in author comment and CFL Z13)."
        ),
    },
    # --- 2015 (JULY AFTERWARDS) ---
    "dream_id_200690": {
        "spreadsheet_label": "Dream guide",
        "inferred_title": "The Dream Guide",
        "events_row": 17,
        "cfl_row": 14,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "July R03: Dream Guide (LD)",
        "lucid_in_sheet": True,
        "events_listed": [
            "LUCID  Outdoors (vague)",
            "Summon (DJ)",
            "Adventure",
        ],
        "match_evidence": (
            "Becomes lucid in vague bright environment, shouts 'where is my dream guide', first summons "
            "dream guide (DJ), and goes on an adventure involving Mastermind."
        ),
    },
    "dream_id_200771": {
        "spreadsheet_label": "SERENDIPITY ",
        "inferred_title": "SERENDIPITY",
        "events_row": 18,
        "cfl_row": 15,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "July R04: SERENDIPITY (LD) [2015 Runner-up]",
        "lucid_in_sheet": True,
        "events_listed": [
            "Set up  Outdoors (V's style)",
            "Problem (Jamie, Ellen)",
            "Solution",
            "problem",
            "solution",
            "LUCID",
            "V. Spectacle, Powers (summon)",
        ],
        "match_evidence": (
            "Exact match to Overall, Theory O6 summary: hypermodern/futuristic train station, choosing "
            "friend (Jamie) over crush (Ellen), saving a penguin, controlling weather/seeing sun & moon, "
            "and ending kiss."
        ),
    },
    "dream_id_200812": {
        "spreadsheet_label": "Inside and out",
        "inferred_title": "Inside and Out",
        "events_row": 19,
        "cfl_row": 16,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "July R05: inside out (ld)",
        "lucid_in_sheet": True,
        "events_listed": [
            "Problem Indoors (Riley)",
            "Dancing",
            "Solution",
            "LUCID",
        ],
        "match_evidence": (
            "Dream featuring Riley from Pixar's Inside Out (confirmed in author comment: 'inside out is "
            "my eighth most favorite film... and the only movie i ve dreamed about so far'), dancing, "
            "10-panel comic ending, and lucidity."
        ),
    },
    "dream_id_201092": {
        "spreadsheet_label": "DW KC CC",
        "inferred_title": "Doctor Who, Konami Code, Cloud Castle",
        "events_row": 20,
        "cfl_row": 17,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "August R02: dw kk cc",
        "lucid_in_sheet": True,
        "events_listed": [
            "Problem Outdoors (street)",
            "LUCID",
            "Powers",
            "Adventure",
        ],
        "match_evidence": (
            "Confirmed by user hint ('DW one was one of the doctor who Konami code') and author comment: "
            "'the title was changed from the discoveries to doctor who konami code cloud castle'."
        ),
    },
    "dream_id_201165": {
        "spreadsheet_label": "Villain of 3",
        "inferred_title": "Villain of 3",
        "events_row": 21,
        "cfl_row": 18,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "August R03: villain of 3",
        "lucid_in_sheet": False,
        "events_listed": [
            "Problem Indoors",
            "Raise the stakes",
            "Solution",
        ],
        "match_evidence": (
            "Three-story building showdown against a villain across 3 contests (storytelling, 3-round "
            "combat with a bloody foot/leg hit, and a diamond-suit dressing contest)."
        ),
    },
    "dream_id_201179": {
        "spreadsheet_label": "Insnow out",
        "inferred_title": "Insnow Out",
        "events_row": 22,
        "cfl_row": 19,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "August R04: insnow (ld)",
        "lucid_in_sheet": True,
        "events_listed": [
            "LUCID  Outdoors (Riley)",
            "Powers",
            "Interaction",
        ],
        "match_evidence": (
            "WILD lucid dream where dreamer creates snow everywhere ('clarity now'), summons Riley "
            "Anderson from Inside Out in winter gear, has a snowball fight, and ice skates."
        ),
    },
    "dream_id_201446": {
        "spreadsheet_label": "Space Adventure",
        "inferred_title": "Space Adventure",
        "events_row": 23,
        "cfl_row": 20,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "August R05: space adventure",
        "lucid_in_sheet": False,
        "events_listed": [
            "Set up (Dark) Outdoors",
            "Problem",
            "Moral lesson",
        ],
        "match_evidence": (
            "Opens with sleek black spaceship floating in dark space, rugged spaceship conflict, and "
            "concludes with a chilling moral lesson on needing a good friend despite all treasure/money."
        ),
    },
    "dream_id_201929": {
        "spreadsheet_label": "DJ deathbattle",
        "inferred_title": "DJ Deathbattle",
        "events_row": 24,
        "cfl_row": 21,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "September R02: dj death (ld)",
        "lucid_in_sheet": False,
        "events_listed": [
            "Summon Outdoors (DJ)",
            "Fight",
            "Solution",
        ],
        "match_evidence": (
            "Summons dream guide ('where s my dj'), challenges pacifist DJ to a battle, and ends with "
            "calming music and kissing brown-haired DJ (matches 'DJ Deathbattle' in Overall, Theory M28)."
        ),
    },
    "dream_id_202005": {
        "spreadsheet_label": "Cruise w sis",
        "inferred_title": "Cruise With Sis",
        "events_row": 25,
        "cfl_row": 22,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "September R03: cruise w sis",
        "lucid_in_sheet": False,
        "events_listed": [
            "Interaction Indoors (Sister)",
        ],
        "match_evidence": (
            "On a cruise ship eating at a buffet and playing ping pong with sister while shouting anime "
            "lines (matches 'Cruise With Sis' in Overall, Theory M30)."
        ),
    },
    "dream_id_202119": {
        "spreadsheet_label": "Of Mice and Women",
        "inferred_title": "Of Mice and Women",
        "events_row": 26,
        "cfl_row": 23,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "September R04: mice and women",
        "lucid_in_sheet": False,
        "events_listed": [
            "Romance  Outdoors (Jamie)",
        ],
        "match_evidence": (
            "Giggles, rolls over mats, and holds Jamie's hand as camera pans up to show the movie "
            "'Of Mice and Men' playing beside them (matches 'Of Mice and Women' in Overall, Theory M25)."
        ),
    },
    "dream_id_202369": {
        "spreadsheet_label": "Game against sub",
        "inferred_title": "Game Against Subcon.",
        "events_row": 27,
        "cfl_row": 24,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "October R02: game sub.",
        "lucid_in_sheet": True,
        "events_listed": [
            "Problem outdoors",
            "LUCID",
            "Raise the stakes",
            "Solution",
        ],
        "match_evidence": (
            "Wins a dance contest, uses reverse psychology ('the subconscious will not accept my game') "
            "to challenge the subconscious, and narrowly beats a nature god with Back to the Future music."
        ),
    },
    "dream_id_202465": {
        "spreadsheet_label": "Detective 9sk",
        "inferred_title": "Detective 9sk",
        "events_row": 28,
        "cfl_row": 25,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "October R03: detective (ld)",
        "lucid_in_sheet": True,
        "events_listed": [
            "LUCID Outdoors (street)",
            "Set the scene (Indoors)",
            "Music",
            "Problem",
            "Solution",
        ],
        "match_evidence": (
            "WBTB lucid dream achieving noir-style black-and-white/color detective film with jazz music "
            "and partner-in-crime case resolution."
        ),
    },
    "dream_id_202596": {
        "spreadsheet_label": "Helpful sub.",
        "inferred_title": "Helpful Subcon.",
        "events_row": 29,
        "cfl_row": 26,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "October R04: helpful",
        "lucid_in_sheet": False,
        "events_listed": [
            "Interaction Outdoors",
        ],
        "match_evidence": (
            "Asks the subconscious for a favor, clouds form 'OK', subconscious directly crafts an air-shooting "
            "lamp-gun prize on the shore at sunset (matches 'Helpful Subcon.' in Overall, Theory M29)."
        ),
    },
    "dream_id_202803": {
        "spreadsheet_label": "Oz&SHIOM",
        "inferred_title": "OZ&SHIOM",
        "events_row": 30,
        "cfl_row": 27,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "November R03: OZ & SHIOM (ld) [2015 Best of year]",
        "lucid_in_sheet": True,
        "events_listed": [
            "Problem Outdoors (V's style)",
            "Interaction",
            "LUCID",
            "Enjoyment (Summon)",
            "Visual spectacle (Dark)",
            "Touching story",
        ],
        "match_evidence": (
            "Exact match to #1 ranked dream in Overall, Theory O3: Land of Oz log house -> NYC -> "
            "humored by Lego figures, inspired by sun, 20,000 Leagues deep sea creatures, and asking "
            "Mastermind why he faked his death."
        ),
    },
    "dream_id_202823": {
        "spreadsheet_label": "Master of sports",
        "inferred_title": "Master of Sports",
        "events_row": 31,
        "cfl_row": 28,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "November R04: master of sports",
        "lucid_in_sheet": False,
        "events_listed": [
            "Set up Outdoors",
            "Action",
            "Action x2 (tougher)",
        ],
        "match_evidence": (
            "Interviewed outdoors about sports played and skill level, starting with long-range basketball "
            "shots and progressing through tougher sports."
        ),
    },
    "dream_id_203279": {
        "spreadsheet_label": "School of trees",
        "inferred_title": "School of Two Trees",
        "events_row": 32,
        "cfl_row": 29,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "Not placed in calendar grid (late Nov/Dec 2015)",
        "lucid_in_sheet": False,
        "events_listed": [
            "Problem Outdoors",
            "Solution",
            "Visual spectacle (nature)",
        ],
        "match_evidence": (
            "Summons marching band to cheer up bullied school and balances the school with two trees; "
            "author comment explicitly notes 'renamed from the tree in the school to school of two trees'."
        ),
    },
    "dream_id_203293": {
        "spreadsheet_label": "Ridiculous school",
        "inferred_title": "Ridiculous School",
        "events_row": 33,
        "cfl_row": 30,
        "year_section": "2015 (JULY AFTERWARDS)",
        "calendar_slot": "December R02: ridiculous school",
        "lucid_in_sheet": True,
        "events_listed": [
            "Set up Outdoors (school)",
            "LUCID",
            "Kiss (Jamie)",
        ],
        "match_evidence": (
            "Opens verbatim 'i m in this ridiculous school where there is a party', inanimate jade objects "
            "talk, becomes slightly lucid at end and summons/kisses Jamie."
        ),
    },
    # --- 2016 ---
    "dream_id_203873": {
        "spreadsheet_label": "Taste meat",
        "inferred_title": "The Grand Adventure / Taste Meat",
        "events_row": 35,
        "cfl_row": 31,
        "year_section": "2016",
        "calendar_slot": "January R03: grand adventure",
        "lucid_in_sheet": False,
        "events_listed": [
            "Music Outdoors (street)",
            "Taste food",
        ],
        "match_evidence": (
            "Opens with sheet music from dreamer's composition 'The Grand Adventure' (explaining calendar "
            "label 'grand adventure'), followed by vivid grilling and tasting of two distinct meats right "
            "before daring subconscious in dream_id_203872."
        ),
    },
    "dream_id_203872": {
        "spreadsheet_label": "Sub attempt",
        "inferred_title": "Subcon.'s Attempt",
        "events_row": 36,
        "cfl_row": 32,
        "year_section": "2016",
        "calendar_slot": "January R04: sub attempt (LD)",
        "lucid_in_sheet": True,
        "events_listed": [
            "LUCID indoors",
            "Interaction",
            "Adventure",
        ],
        "match_evidence": (
            "WILD lucid dream asking 'subconscious i want you to beat my favorite dream', train adventure, "
            "false awakening, and walk with family and Kathy (matches 'Subcon.'s Attempt' in Overall, Theory M29)."
        ),
    },
    "dream_id_204223": {
        "spreadsheet_label": "Fight and Bend",
        "inferred_title": "Fight and Bend",
        "events_row": 37,
        "cfl_row": 33,
        "year_section": "2016",
        "calendar_slot": "January R05: fight and bend (LD)",
        "lucid_in_sheet": True,
        "events_listed": [
            "Fight outdoors (vague)",
            "LUCID",
            "Raise the stakes",
            "Power",
            "Music",
        ],
        "match_evidence": (
            "Fights inhabitants on a field trip, challenges subconscious to a deathbattle, resolves revenge "
            "fight, and bends a realistic 'singing river' playing a beautiful song."
        ),
    },
    "dream_id_204326": {
        "spreadsheet_label": "Drive for science",
        "inferred_title": "Drive for Science",
        "events_row": 38,
        "cfl_row": 34,
        "year_section": "2016",
        "calendar_slot": "February R03: drive 4 sci",
        "lucid_in_sheet": False,
        "events_listed": [
            "Drive Outdoors (street)",
            "Romance",
            "Kiss",
        ],
        "match_evidence": (
            "Mother drives through U-turns to discuss a proposal with science teacher Mrs. Muto, followed "
            "by touching letters ('i love the way...') and a lingering kiss."
        ),
    },
    "dream_id_204471": {
        "spreadsheet_label": "DJ attempt",
        "inferred_title": "DJ's Attempt",
        "events_row": 39,
        "cfl_row": 35,
        "year_section": "2016",
        "calendar_slot": "February R04: dj attempt (LD)",
        "lucid_in_sheet": True,
        "events_listed": [
            "LUCID indoors",
            "Summon (DJ)",
            "Visual spectacle",
            "Interaction",
        ],
        "match_evidence": (
            "Opens 'after the mighty subsconsious s attempt to beat my favorite dream i decided as an "
            "experiment to see how dj my dream guide would react to the same problem' via WBTB."
        ),
    },
    "dream_id_204520": {
        "spreadsheet_label": "SOAR ",
        "inferred_title": "SOAR",
        "events_row": 40,
        "cfl_row": 36,
        "year_section": "2016",
        "calendar_slot": "February R05: SOAR (LD) [2016 Best of year]",
        "lucid_in_sheet": True,
        "events_listed": [
            "Interaction Outdoors",
            "LUCID",
            "Fly",
            "Music",
        ],
        "match_evidence": (
            "Exact match to #10 ranked dream in Overall, Theory O12 ('SOAR: My best flying dream'): "
            "outdoor task + sheet music interaction, becomes fully lucid, launches into blue sky with "
            "building soundtrack, exclaiming 'sugoi'."
        ),
    },
    "dream_id_204802": {
        "spreadsheet_label": "Fight for justice",
        "inferred_title": "Fight for Justice",
        "events_row": 41,
        "cfl_row": 37,
        "year_section": "2016",
        "calendar_slot": "March R03: fight for just",
        "lucid_in_sheet": False,
        "events_listed": [
            "Problem Outdoors",
            "Fight",
            "Raise the stakes",
            "Solution",
            "Music",
        ],
        "match_evidence": (
            "Defeats four men cornering a victim one-handed using wing chun, stops a couple's double-suicide "
            "mid-slice, and kicks down a white-statue cave boss."
        ),
    },
    "dream_id_205246": {
        "spreadsheet_label": "Romantic reunion",
        "inferred_title": "Romantic Reunion",
        "events_row": 42,
        "cfl_row": 38,
        "year_section": "2016",
        "calendar_slot": "April R03: romance reun",
        "lucid_in_sheet": False,
        "events_listed": [
            "Set up Outdoors",
            "Romance",
        ],
        "match_evidence": (
            "Tells backstory of dating a girl for years and reunites with dramatic music; author comment "
            "explicitly notes 'renamed from reunited with girl to romantic reunion'."
        ),
    },
    "dream_id_205501": {
        "spreadsheet_label": "DEJA VU",
        "inferred_title": "DEJA VU",
        "events_row": 43,
        "cfl_row": 39,
        "year_section": "2016",
        "calendar_slot": "April R04: DEJA VU",
        "lucid_in_sheet": False,
        "events_listed": [
            "Set up Outdoors (beach)",
            "Interaction (Jamie)",
            "Interaction  (same but better)",
        ],
        "match_evidence": (
            "Begins and ends with literal phrase 'deja vu'; sandy beach setup where physics teacher invites "
            "dreamer and Jamie to bounce through space/walls twice, the second ride faster with great music."
        ),
    },
    "dream_id_205626": {
        "spreadsheet_label": "RISING AGAINST",
        "inferred_title": "RISING AGAINST",
        "events_row": 44,
        "cfl_row": 40,
        "year_section": "2016",
        "calendar_slot": "April R05: RISING (LD)",
        "lucid_in_sheet": True,
        "events_listed": [
            "Problem (Dark) Indoors",
            "Solution",
            "Problem (minor)",
            "LUCID (no effect)",
            "Music",
        ],
        "match_evidence": (
            "Dark mahogany spider-web cavern where two pacifist creatures' projectiles fit like a puzzle "
            "piece (CFL Z40: 'puzzle piece', W40: 'transition dark to light'), emerging into streets/nature, "
            "recognizing false awakening, and improvising songs (inspired by Assassination Classroom ending)."
        ),
    },
    "dream_id_205642": {
        "spreadsheet_label": "X-rated Adventure",
        "inferred_title": "X-rated Adventure",
        "events_row": 45,
        "cfl_row": 41,
        "year_section": "2016",
        "calendar_slot": "April R06: X-Rate (LD)",
        "lucid_in_sheet": True,
        "events_listed": [
            "Music Outdoors (street)",
            "Romance (Sex)",
            "LUCID",
            "Music",
        ],
        "match_evidence": (
            "Musical dream singing on the streets, becomes lucid to fulfill NSFW online goal, and exits "
            "singing another verse."
        ),
    },
    "dream_id_206214": {
        "spreadsheet_label": "Sportsfection",
        "inferred_title": "Sportsfection",
        "events_row": 46,
        "cfl_row": 42,
        "year_section": "2016",
        "calendar_slot": "June R08: SPORTS (LD) [2016 Runner-up]",
        "lucid_in_sheet": True,
        "events_listed": [
            "Set up Outdoors",
            "Action",
            "LUCID",
            "Action (tougher)",
            "Power",
            "Interaction",
            "Music",
            "Kiss",
        ],
        "match_evidence": (
            "Exact match to #9 ranked dream in Overall, Theory O11: pitches curveballs in baseball, "
            "becomes lucid, beats an expert/pro at basketball, gives dream guide a girlfriend, sings a "
            "country song, and kisses Jamie at the end."
        ),
    },
    "dream_id_209086": {
        "spreadsheet_label": "to the sun",
        "inferred_title": "To the Sun",
        "events_row": 47,
        "cfl_row": 43,
        "year_section": "2016",
        "calendar_slot": "November R05: To the Sun",
        "lucid_in_sheet": False,
        "events_listed": [
            "Set up Outdoors (nature)",
            "Taste food",
            "Romance (Abby)",
            "Music",
            "Visual spectacle  (nature)",
        ],
        "match_evidence": (
            "Hikes green flowery hills to a lighthouse, drinks beer-like beverage from Irish storekeeper, "
            "and sits on lighthouse roof with Abby watching the sunset while 'To the Moon' ('For River') "
            "game soundtrack piano plays (matches CFL Z43='sunset', W43='game soundtrack'; rated 4 on DJ "
            "originally and elevated to 5/5 in the curated spreadsheet)."
        ),
    },
    "dream_id_209200": {
        "spreadsheet_label": "Haunting moonlit",
        "inferred_title": "Haunting Moonlight",
        "events_row": 48,
        "cfl_row": 44,
        "year_section": "2016",
        "calendar_slot": "November R06: Haunting",
        "lucid_in_sheet": False,
        "events_listed": [
            "Problem (Dark) Indoors (Home)",
            "Raise the stakes",
            "Music",
            "Visual spectacle (beach)",
            "Visual spectacle (space)",
            "Visual spectacle (nature)",
            "Solution",
            "Problem x2 (negligible)",
        ],
        "match_evidence": (
            "Dark living room encounter with Poll playing a haunting C# minor piano solo ('Moonlit Dance' "
            "on Noteflight) evoking waves/shore, space laser battles, and sunny forest, defeated by a two-finger "
            "poke, followed by negligible Phantom Troupe trap (matches Events A1 comment 'Haunting Moonlight')."
        ),
    },
    "dream_id_209306": {
        "spreadsheet_label": "CHARSMABBY ",
        "inferred_title": "Charismabby",
        "events_row": 49,
        "cfl_row": 45,
        "year_section": "2016",
        "calendar_slot": "November R07: CHARISMA (LD)",
        "lucid_in_sheet": True,
        "events_listed": [
            "Set up Indoors (V's style)",
            "Romance (Abby)",
            "LUCID (no effect)",
        ],
        "match_evidence": (
            "Giant building (Virsieras's style per Overall, Theory M31), Abby's dazzling laugh, country-pop "
            "song, remembers lucid goals as dream fades and kisses Abby; author comment notes 'change from "
            "charming to charismatic'."
        ),
    },
    # --- 2017 (Jan-Mar; machulsky61 ends mid-2017 before August's ACTION! ROMANCE!, except TRUE SYNTH) ---
    "dream_id_210297": {
        "spreadsheet_label": "Perfect PP",
        "inferred_title": "Perfect Past/Present (Looping Future Self)",
        "events_row": 51,
        "cfl_row": 46,
        "year_section": "2017",
        "calendar_slot": "January R06: PPP",
        "lucid_in_sheet": False,
        "events_listed": [
            "Set up (Dark)  Outdoors",
            "Tricks",
            "Solution (loop)",
        ],
        "match_evidence": (
            "In a dark area, watches calm future self bluff and trick threats with perfect plans before "
            "a time-loop portal opens so dreamer becomes that future self (matches CFL W46='looping dream')."
        ),
    },
    "dream_id_210776": {
        "spreadsheet_label": "Elements, ID",
        "inferred_title": "Elements, Invasion Defense",
        "events_row": 52,
        "cfl_row": 47,
        "year_section": "2017",
        "calendar_slot": "February R06: elements (LD)",
        "lucid_in_sheet": True,
        "events_listed": [
            "LUCID outdoors (vague)",
            "Powers",
            "Problem",
            "Powers x2",
        ],
        "match_evidence": (
            "Becomes lucid and visits Earth, Water, Fire, and Air elemental realms, escapes bridge-destroying "
            "giant suit, and plans a demon-castle invasion on a virtual map."
        ),
    },
    "dream_id_211120": {
        "spreadsheet_label": "Meticulous Plan",
        "inferred_title": "Meticulous Plan",
        "events_row": 53,
        "cfl_row": 48,
        "year_section": "2017",
        "calendar_slot": "March R04: Meticulous",
        "lucid_in_sheet": False,
        "events_listed": [
            "Interaction + Set Up",
            "Powers",
            "Visual spectacle",
        ],
        "match_evidence": (
            "Dated 2017-03-21 (March 2017); lays out an elaborate revenge trap for a black-haired girl "
            "and creates a gold-flower and green-grass garden with sweeping music (matches CFL colors "
            "Black, Gold, Green)."
        ),
    },
    # --- 2021 (from Wayback full-dream-list metadata rows in dataset) ---
    "dream_id_228202": {
        "spreadsheet_label": "LD",
        "inferred_title": "Lucid Dream",
        "events_row": 110,
        "cfl_row": 101,
        "year_section": "2021",
        "calendar_slot": "January R13: Lucid Dream (LD)",
        "lucid_in_sheet": False,
        "events_listed": [
            "Interaction Indoors (class)",
            "Outdoors",
            "Look x 3 (Problem)",
        ],
        "match_evidence": (
            "Exact title and date match: 'Lucid Dream' (2021-01-22), corresponding to Events R110 'LD' "
            "and calendar January R13 'Lucid Dream (LD)'."
        ),
    },
    "dream_id_228329": {
        "spreadsheet_label": "Miraculous Ladybug",
        "inferred_title": "Miraculous Ladybug",
        "events_row": 111,
        "cfl_row": 102,
        "year_section": "2021",
        "calendar_slot": "February R14: M. Ladybug (LD)",
        "lucid_in_sheet": False,
        "events_listed": [
            "Interaction indoors",
            "Flying outdoors (Power)",
            "V. spectacle (nature)",
        ],
        "match_evidence": (
            "Exact title and date match: 'Miraculous Ladybug' (2021-02-04), corresponding to Events R111 "
            "'Miraculous Ladybug' and calendar February R14 'M. Ladybug (LD)'."
        ),
    },
    "dream_id_228521": {
        "spreadsheet_label": "AQUARIUS",
        "inferred_title": "AQUARIUS",
        "events_row": 112,
        "cfl_row": 103,
        "year_section": "2021",
        "calendar_slot": "February R15: AQUARIUS [2021 Best of year]",
        "lucid_in_sheet": False,
        "events_listed": [
            "Set up Outdoors (nature)",
            "interaction indoors",
            "V. spectacle (space)",
            "Power",
        ],
        "match_evidence": (
            "Exact title and date match: 'AQUARIUS' (2021-02-18), corresponding to Events R112, "
            "Overall, Theory E58, and calendar 2021 Best of year."
        ),
    },
    "dream_id_228905": {
        "spreadsheet_label": "Alter Ego",
        "inferred_title": "Alter Ego",
        "events_row": 113,
        "cfl_row": 104,
        "year_section": "2021",
        "calendar_slot": "March R08: Alter Ego",
        "lucid_in_sheet": False,
        "events_listed": [
            "Set up Outdoors",
            "Problem",
            "Power",
            "Fight",
        ],
        "match_evidence": (
            "Exact title and date match: 'Alter Ego' (2021-03-22), corresponding to Events R113, "
            "CFL R104, and calendar March R08."
        ),
    },
    "dream_id_228987": {
        "spreadsheet_label": "Ingenious",
        "inferred_title": "Ingenious Gauntlet",
        "events_row": 114,
        "cfl_row": None,
        "year_section": "2021",
        "calendar_slot": "April R11: Ingenious (LD) [2021 Runner-up]",
        "lucid_in_sheet": True,
        "events_listed": [
            "LUCID Outdoors (streets)",
            "interaction indoors",
            "Problem",
            "Solution",
        ],
        "match_evidence": (
            "Title and date match: 'Ingenious Gauntlet' (2021-04-01), the only 'Ingenious' entry in "
            "April 2021, matching Events R114 'Ingenious' and calendar April R11 'Ingenious (LD)'."
        ),
    },
    # --- Post-April-2021 5/5 dreams recorded in the `calendar` sheet ---
    "dream_id_229499": {
        "spreadsheet_label": "True Sight (LD)",
        "inferred_title": "True Sight",
        "events_row": None,
        "cfl_row": None,
        "year_section": "2021 (calendar-only)",
        "calendar_slot": "May R13: True Sight (LD)",
        "lucid_in_sheet": True,
        "events_listed": None,
        "match_evidence": (
            "Exact title and month match to `calendar` sheet May R13 'True Sight (LD)' (dated 2021-05-20; "
            "recorded after `Events` sheet stopped at April 2021 R114)."
        ),
    },
    "dream_id_230020": {
        "spreadsheet_label": "D& D",
        "inferred_title": "Dungeon and Dragons",
        "events_row": None,
        "cfl_row": None,
        "year_section": "2021 (calendar-only)",
        "calendar_slot": "July R13: D& D",
        "lucid_in_sheet": None,
        "events_listed": None,
        "match_evidence": (
            "Exact title and month match to `calendar` sheet July R13 'D& D' ('Dungeon and Dragons', "
            "dated 2021-07-18)."
        ),
    },
    "dream_id_230379": {
        "spreadsheet_label": "Wuxia World",
        "inferred_title": "Wuxia World",
        "events_row": None,
        "cfl_row": None,
        "year_section": "2021 (calendar-only)",
        "calendar_slot": "September R14: Wuxia World",
        "lucid_in_sheet": None,
        "events_listed": None,
        "match_evidence": (
            "Exact title and month match to `calendar` sheet September R14 'Wuxia World' (dated 2021-09-04)."
        ),
    },
    "dream_id_231157": {
        "spreadsheet_label": "Under the Sea",
        "inferred_title": "Under the Sea",
        "events_row": None,
        "cfl_row": None,
        "year_section": "2021 (calendar-only)",
        "calendar_slot": "November R12: Under the Sea",
        "lucid_in_sheet": None,
        "events_listed": None,
        "match_evidence": (
            "Exact title and month match to `calendar` sheet November R12 'Under the Sea' (dated 2021-11-30)."
        ),
    },
    "dream_id_232113": {
        "spreadsheet_label": "Mischevious Hero",
        "inferred_title": "Mischievous Hero",
        "events_row": None,
        "cfl_row": None,
        "year_section": "2022 (calendar-only)",
        "calendar_slot": "February R16: Mischevious Hero",
        "lucid_in_sheet": None,
        "events_listed": None,
        "match_evidence": (
            "Exact title and month match to `calendar` sheet February R16 'Mischevious Hero' "
            "('Mischievous Hero', dated 2022-02-26)."
        ),
    },
    "dream_id_232554": {
        "spreadsheet_label": "Over the rainbow",
        "inferred_title": "Over the Rainbow",
        "events_row": None,
        "cfl_row": None,
        "year_section": "2022 (calendar-only)",
        "calendar_slot": "April R12: Over the rainbow [2022 Runner-up]",
        "lucid_in_sheet": None,
        "events_listed": None,
        "match_evidence": (
            "Exact title and month match to `calendar` sheet April R12 'Over the rainbow' and "
            "2022 Runner-up ('Over the Rainbow', dated 2022-04-11)."
        ),
    },
    "dream_id_233303": {
        "spreadsheet_label": "School of Lewd",
        "inferred_title": "School of Lewd",
        "events_row": None,
        "cfl_row": None,
        "year_section": "2022 (calendar-only)",
        "calendar_slot": "July R14: School of Lewd",
        "lucid_in_sheet": None,
        "events_listed": None,
        "match_evidence": (
            "Exact title and month match to `calendar` sheet July R14 'School of Lewd' (dated 2022-07-11)."
        ),
    },
}

# Note on the 10 upstream `machulsky61` entries that had `dreamjournal_metadata.rating == 5` on
# DreamJournal at scrape time but are NOT listed as rows in the curated `Five star dream's` workbook:
#   - dream_id_197633 (blond-haired girl pulls dreamer out of water)
#   - dream_id_198162 (mob leader defeated with dual golden guns backflip)
#   - dream_id_198890 (plaza black block telekinesis + future policies speech + blank Wikipedia)
#   - dream_id_199270 (black stairs secret agents + 'turn the tables' + eating chips w/ sister)
#   - dream_id_199552 (family vacation restaurant + stealable guard dance + high swing ride)
#   - dream_id_201852 (Beemo-voiced sister dream guide nature flight + failed car brakes)
#   - dream_id_202238 (escaping Antalica/Antarctica via GPS + peaceful scene)
#   - dream_id_203541 (singing MLP 'Equestria the Land I Love' with two programming class girls)
#   - dream_id_207701 ('subconscious of my subconscious' head explosion + skyscraper flight)
#   - dream_id_208843 (classroom oil/candle fire saving Jamie & Ellen + summoning Abby)
# Their upstream `dreamjournal_metadata.rating: 5` is preserved untouched, while `rating: "5/5"`
# and `five_star_spreadsheet` are applied specifically to dreams matched to the spreadsheet
# (plus `rating: "5/5"` is also noted clearly via `five_star_spreadsheet` vs `dreamjournal_metadata`).


# The 54 spreadsheet 5/5 dreams that have no counterpart in the dataset are added as *draft*
# entries.  The user explicitly asked for this: the spreadsheet's `Events` outline "at least
# somewhat gives a remote idea what's happening".  Each draft entry:
#   * keeps `content_status: "spreadsheet_events_draft"` so it can never be mistaken for the
#     author's original dream text;
#   * records the exact spreadsheet provenance (`events_row`, `colors_feels_labels_row`,
#     `calendar_slot`, and the raw `events` / `colors` / `genre` / `mood` / ... cell values);
#   * rebuilds a short rough summary from the event outline + color/feel notes + one-line
#     plot summaries + rating-trend chart + spreadsheet cell comments.
# The 10 upstream machulsky61 entries that carry `dreamjournal_metadata.rating == 5` but are not
# spreadsheet rows remain untouched and un-rated; the spreadsheet is the source of truth here.

SPREADSHEET_DRAFT_DREAMS: list[dict[str, Any]] = [
    {
        'record_id': 'spreadsheet_5star_2017_action_romance',
        'title': 'Action! Romance!',
        'also_known_as': None,
        'spreadsheet_label': 'ACTION! ROMANCE!',
        'date': '2017-08',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2017 section of `Events`',
        'events_row': 54,
        'colors_feels_labels_row': 49,
        'calendar_slot': "August R07: 'Action! R! (LD)'",
        'lucid_in_sheet': True,
        'events': ['Action Outdoors', 'LUCID', 'Interlude', 'Romance (Abby) Indoors', 'Music', 'Kiss'],
        'events_count_sheet': 6,
        'colors': ['Blue', 'Gold'],
        'genre': 'fantasy',
        'mood': 'AWESOME',
        'emotions': ['nervous', 'impressed', 'annoyed', 'touched'],
        'size_of_dream': 'street',
        'notable_feature': 'two genres combined',
        'powerful_moment': 'fight and end kiss',
        'want_to_redo': 'yes, but...',
        'inspiration': 'anime and irl',
        'dream_sign': 'fight (obvious)',
        'difference_from_previous': 'some',
        'sheet_notes': None,
        'cfl_record_label': 'ACTION! ROMANCE!',
        'plot_summary': 'Fight a ninja while river drains powers and then marry my crush',
        'grouping_of_5_of_5_dreams': '"Oddballs"',
        'rating_trend': [4.0, 5.0, 4.0, 5.0, 6.0],
        'gist': 'An outdoor action opener goes lucid, passes through an interlude, then turns into an indoor romance with Abby, music, and a kiss.',
        'spreadsheet_comments': ["A comment on the rating-trend row marks this as the 'step class' dream."],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2017_pawsitive',
        'title': 'Pawsitive',
        'also_known_as': None,
        'spreadsheet_label': 'Pawsitive',
        'date': '2017-10',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2017 section of `Events`',
        'events_row': 55,
        'colors_feels_labels_row': 50,
        'calendar_slot': "October R06: 'Pawsitive'",
        'lucid_in_sheet': False,
        'events': ['Set up Outdoors', 'Adventure', 'Interaction', 'Touching story', '*...inside a box'],
        'events_count_sheet': 5,
        'colors': ['Blue', 'Pink', 'Gold'],
        'genre': 'fantasy',
        'mood': 'sweet and nice',
        'emotions': ['intrigued', 'relaxing', 'touched'],
        'size_of_dream': 'town',
        'notable_feature': 'first time as animal in 5/5',
        'powerful_moment': 'ending',
        'want_to_redo': 'yes',
        'inspiration': 'n/a',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'huge',
        'sheet_notes': None,
        'cfl_record_label': 'Pawsitive',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'A five-beat fantasy that is set up outdoors and then plays out inside a box: adventure, interaction, and a touching story. The author marks it as his first five-star dream as an animal.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2017_critical_condition',
        'title': 'Critical Condition',
        'also_known_as': None,
        'spreadsheet_label': 'Critical condition',
        'date': '2017-10',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2017 section of `Events`',
        'events_row': 56,
        'colors_feels_labels_row': 51,
        'calendar_slot': "October R07: 'Critical C.'",
        'lucid_in_sheet': False,
        'events': ['Touching story indoors', 'Interlude Outdoors', 'Fight', 'Visual spectacle (science)'],
        'events_count_sheet': 4,
        'colors': ['Black'],
        'genre': 'MIXED',
        'mood': 'awesome',
        'emotions': ['touched', 'nervous', 'impressed'],
        'size_of_dream': 'city',
        'notable_feature': 'two other genres combined',
        'powerful_moment': 'begin and end',
        'want_to_redo': 'yes',
        'inspiration': 'irl and sci-fi',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'some',
        'sheet_notes': 'First part realistic, second part fantasy',
        'cfl_record_label': 'Critical condition',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Battle"',
        'rating_trend': None,
        'gist': 'A mixed realistic/fantasy dream: a touching story indoors, an interlude outdoors, a fight, and a science-flavoured visual spectacle. Black is the dominant color, and the author notes the first part is realistic while the second turns fantasy.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2017_simply_magical',
        'title': 'Simply Magical',
        'also_known_as': None,
        'spreadsheet_label': 'Simply magical',
        'date': '2017-11',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2017 section of `Events`',
        'events_row': 57,
        'colors_feels_labels_row': 52,
        'calendar_slot': "November R08: 'magical'",
        'lucid_in_sheet': False,
        'events': ['Fight outdoors', 'Story indoors', 'Visual spectacle'],
        'events_count_sheet': 3,
        'colors': ['White'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['nervous', 'impressed'],
        'size_of_dream': 'building',
        'notable_feature': 'lengthy and strange',
        'powerful_moment': 'end scene',
        'want_to_redo': 'yes',
        'inspiration': 'irl',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'huge',
        'sheet_notes': None,
        'cfl_record_label': 'Simply magical',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "A lengthy, strange fantasy built from a fight outdoors, a story indoors, and a visual spectacle. White dominates, the ending scene is the powerful moment, and the author describes the feel as 'smooth and cool'.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2017_true_synth',
        'title': 'TRUE SYNTH',
        'also_known_as': None,
        'spreadsheet_label': 'TRUE SYNTH',
        'date': '2017-12',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2017 section of `Events`',
        'events_row': 58,
        'colors_feels_labels_row': 53,
        'calendar_slot': "December R04: 'TRUE SYNTH (ld)'",
        'lucid_in_sheet': True,
        'events': ['LUCID outdoors', 'Power', 'Music + v. spectacle', 'Music + v. spectacle', 'Music + v. spectacle', 'Music + v. spectacle', 'Music + v. spectacle'],
        'events_count_sheet': 7,
        'colors': ['Grey', 'Black', 'Violet', 'Red', 'Blue', 'Silver', 'Orange'],
        'genre': 'Realistic',
        'mood': 'smooth and cool',
        'emotions': ['impressed (x5)'],
        'size_of_dream': 'room',
        'notable_feature': 'use a real life possible ability,',
        'powerful_moment': 'autumn',
        'want_to_redo': 'Yes (done)',
        'inspiration': 'irl',
        'dream_sign': 'darkness (tough)',
        'difference_from_previous': 'some',
        'sheet_notes': 'some people have this condition, I do not',
        'cfl_record_label': 'TRUE SYNTH',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Coolio"',
        'rating_trend': None,
        'gist': "A lucid, seven-beat synesthesia dream: one power beat followed by five straight music-plus-visual-spectacle beats, running through grey, black, violet, red, blue, silver and orange. 'Autumn' is the powerful moment.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_bittersweet',
        'title': 'Bittersweet',
        'also_known_as': None,
        'spreadsheet_label': 'Bittersweet',
        'date': '2018-01',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 60,
        'colors_feels_labels_row': 54,
        'calendar_slot': "January R07: 'Bittersweet'",
        'lucid_in_sheet': False,
        'events': ['Set up Outdoors (nature)', 'Problem', 'Solution', 'Problem x2 (tougher)', 'Downfall', 'Solution x2', 'Cliffhanger'],
        'events_count_sheet': 7,
        'colors': ['Gold'],
        'genre': 'realistic',
        'mood': 'sweet and nice',
        'emotions': ['touched', 'sad', 'intrigued'],
        'size_of_dream': 'city',
        'notable_feature': 'first "sad 5/5"',
        'powerful_moment': 'end scene',
        'want_to_redo': 'no',
        'inspiration': 'irl',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'none',
        'sheet_notes': None,
        'cfl_record_label': 'Bittersweet',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Oddballs"',
        'rating_trend': None,
        'gist': "A nature-set story with a problem, a solution, a tougher second problem, a downfall, a second solution, and a cliffhanger. The author calls it his first 'sad 5/5', driven by a relationship problem.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_gsp',
        'title': 'GSP',
        'also_known_as': None,
        'spreadsheet_label': 'GSP',
        'date': '2018-01',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 61,
        'colors_feels_labels_row': 55,
        'calendar_slot': "January R08: 'GSP (LD)'",
        'lucid_in_sheet': True,
        'events': ['LUCID Outdoors', 'Tricks', 'Move', 'Visual spectacle'],
        'events_count_sheet': 4,
        'colors': ['White', 'White'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['intrigued', 'impressed', 'very impressed'],
        'size_of_dream': 'town',
        'notable_feature': 'cool, cooler and coolest',
        'powerful_moment': 'end scene',
        'want_to_redo': 'no',
        'inspiration': 'online',
        'dream_sign': 'ghost (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'GSP',
        'plot_summary': 'I go on a ghost hunt against an intelligent spirit, then go to north pole to be Santa, and see a Chinese dragon performance',
        'grouping_of_5_of_5_dreams': '"Coolio"',
        'rating_trend': [3.0, 4.0, 4.0, 5.0, 6.0],
        'gist': 'A lucid ghost-hunting dream with tricks, movement and a white visual spectacle.',
        'spreadsheet_comments': ["A comment on the rating-trend row tags the North Pole scene: 'Santa'."],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_assassination',
        'title': 'Assassination',
        'also_known_as': None,
        'spreadsheet_label': 'Assassination',
        'date': '2018-02',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 62,
        'colors_feels_labels_row': 56,
        'calendar_slot': "February R07: 'assclass (ld)'",
        'lucid_in_sheet': True,
        'events': ['Set up Indoors (class)', 'Interaction', 'Touching story', 'LUCID (no effect)', 'Music'],
        'events_count_sheet': 5,
        'colors': [],
        'genre': 'fantasy',
        'mood': 'sweet and nice',
        'emotions': ['touched'],
        'size_of_dream': 'building',
        'notable_feature': 'anime character directly used',
        'powerful_moment': "Korosensei's lesson",
        'want_to_redo': 'no',
        'inspiration': 'anime',
        'dream_sign': 'anime (tough)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Assassination',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "A classroom-set touching story with an interaction, a lucid moment that has no effect, and music. An anime character is used directly and 'Korosensei's lesson' is the powerful moment.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_piano_battle',
        'title': 'Piano Battle of Fire and Ice',
        'also_known_as': 'Piano battle',
        'spreadsheet_label': 'Piano battle',
        'date': '2018-02',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 63,
        'colors_feels_labels_row': 57,
        'calendar_slot': "February R08: 'PIANO BATTLE (ld)'",
        'lucid_in_sheet': True,
        'events': ['LUCID (Dark) Indoors', 'Summon', 'Music + problem', 'Raise the stakes', 'Twist', 'Resolution'],
        'events_count_sheet': 6,
        'colors': ['Grey', 'Red', 'Blue', 'Gold'],
        'genre': 'fantasy',
        'mood': 'AWESOME',
        'emotions': ['intrigued', 'impressed', 'astonished'],
        'size_of_dream': 'room',
        'notable_feature': 'another ground-breaking dream,',
        'powerful_moment': 'end scene',
        'want_to_redo': 'no (done)',
        'inspiration': 'self (dreams)',
        'dream_sign': 'darkness (tough)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Piano battle',
        'plot_summary': "I challenge with ice against Dream Guide's fire, my sister and a vampire watch-- the most powerful character who helped us using portals",
        'grouping_of_5_of_5_dreams': '"Battle"',
        'rating_trend': [3.5, 4.0, 5.0, 5.5, 6.0],
        'gist': 'A dark, lucid indoor dream: a summon, music combined with a problem, raised stakes, a twist, and a resolution.',
        'spreadsheet_comments': ["Comments on the rating-trend row add 'Bunny appears' and, at the climax beat, 'Battle reaches the climax'; another notes 'piano playing' on the Haunting Moonlight row."],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_it_could_happen',
        'title': 'IT COULD HAPPEN',
        'also_known_as': None,
        'spreadsheet_label': 'IT COULD HAPPEN',
        'date': '2018-04',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 64,
        'colors_feels_labels_row': 58,
        'calendar_slot': "April R08: 'IT'",
        'lucid_in_sheet': False,
        'events': ['Walking Outdoors (vague)', 'Interaction', 'Music'],
        'events_count_sheet': 3,
        'colors': ['Gold'],
        'genre': 'MIXED',
        'mood': 'awesome',
        'emotions': ['touched'],
        'size_of_dream': 'room',
        'notable_feature': 'n/a',
        'powerful_moment': 'rub fingers',
        'want_to_redo': 'no',
        'inspiration': 'movie',
        'dream_sign': 'balloons (tough)',
        'difference_from_previous': 'some',
        'sheet_notes': 'Colorful balloons? *yawn* Contains soul of children? Consider me hooked',
        'cfl_record_label': 'IT COULD HAPPEN',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "A short mixed-genre dream: walking outdoors in a vague setting, an interaction, and music. Gold dominates, and 'rub fingers' is the powerful moment.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_concert',
        'title': 'Concert',
        'also_known_as': None,
        'spreadsheet_label': 'Concert',
        'date': '2018-06',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 65,
        'colors_feels_labels_row': 59,
        'calendar_slot': "June R10: 'CONCERT'",
        'lucid_in_sheet': False,
        'events': ['Music indoors', 'Interlude', 'Set the scene'],
        'events_count_sheet': 3,
        'colors': ['Black', 'White'],
        'genre': 'realistic',
        'mood': 'smooth and cool',
        'emotions': ['impressed'],
        'size_of_dream': 'room',
        'notable_feature': 'n/a (MUSIC)',
        'powerful_moment': 'begin scene',
        'want_to_redo': 'no',
        'inspiration': 'irl',
        'dream_sign': 'concert (obvious)',
        'difference_from_previous': 'some',
        'sheet_notes': None,
        'cfl_record_label': 'Concert',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'A realistic music dream: a concert indoors, an interlude, and the scene-setting beat, dominated by black and white. The opening scene is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_badass_soul_mate',
        'title': 'Badass Soul Mate',
        'also_known_as': None,
        'spreadsheet_label': 'Badass Soul Mate',
        'date': '2018-07',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 66,
        'colors_feels_labels_row': 60,
        'calendar_slot': "July R08: 'Badass (LD)'",
        'lucid_in_sheet': True,
        'events': ['Problem Indoors', 'Solution', 'Romance Outdoors (Clarity)', 'LUCID', 'Cool scene', 'Problem x2'],
        'events_count_sheet': 6,
        'colors': [],
        'genre': 'fantasy (ish)',
        'mood': 'smooth and cool',
        'emotions': ['intrigued', 'relaxing', 'impressed'],
        'size_of_dream': 'town',
        'notable_feature': 'soul mate interaction',
        'powerful_moment': 'ending',
        'want_to_redo': 'yes',
        'inspiration': 'self (dreams)',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': 'Only the ending is truly strange, and the rest is her doing regular activities',
        'cfl_record_label': 'Badass Soul Mate',
        'plot_summary': "I bowl with people pins in a comic fashion, and walk with my soul mate, who's revealed to be hunted down by a malicious shadow controlled by a sentient mirror",
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': [3.5, 4.0, 4.5, 5.0],
        'gist': 'A six-beat lucid romance: a problem indoors, its solution, an outdoor romance with Clarity, a cool scene, and a second problem. The author notes that only the ending is truly strange and the rest is her doing regular activities.',
        'spreadsheet_comments': ["A comment on the rating-trend row tags the romance beat 'talking w soul mate'."],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_cheat_fly',
        'title': 'Cheat Fly',
        'also_known_as': 'Cheat Flying',
        'spreadsheet_label': 'Cheat Fly',
        'date': '2018-07',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 67,
        'colors_feels_labels_row': 61,
        'calendar_slot': "July R09: 'cheat fly (ld)'",
        'lucid_in_sheet': True,
        'events': ['Problem Indoors', 'LUCID', 'Power solution', 'Fly Outdoors', 'Romance (Clarity)', 'Kiss'],
        'events_count_sheet': 6,
        'colors': [],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['annoyed', 'confident'],
        'size_of_dream': 'building',
        'notable_feature': 'n/a',
        'powerful_moment': 'flying',
        'want_to_redo': 'no',
        'inspiration': 'self (dreams)',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'some',
        'sheet_notes': None,
        'cfl_record_label': 'Cheat Fly',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An indoor problem goes lucid, is solved with a power, then moves outdoors into flight and a romance with Clarity ending in a kiss. Flying is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_fight_and_planets',
        'title': 'Fight and Planets',
        'also_known_as': None,
        'spreadsheet_label': 'Fight and planets',
        'date': '2018-08',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 68,
        'colors_feels_labels_row': 62,
        'calendar_slot': "August R08: 'fight and (ld)'",
        'lucid_in_sheet': True,
        'events': ['Fight Outdoors', 'Raise the stakes', 'LUCID', 'Solution'],
        'events_count_sheet': 4,
        'colors': [],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['confident', 'impressed'],
        'size_of_dream': 'planet',
        'notable_feature': 'n/a',
        'powerful_moment': 'planets',
        'want_to_redo': 'no',
        'inspiration': 'n/a',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'some',
        'sheet_notes': None,
        'cfl_record_label': 'Fight and planets',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "An outdoor fight, raised stakes, a lucid moment, and a solution, expanding to planet scale. 'Planets' is the powerful moment.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_ice_ice',
        'title': 'Ice, Ice',
        'also_known_as': None,
        'spreadsheet_label': 'Ice, ice',
        'date': '2018-08',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 69,
        'colors_feels_labels_row': 63,
        'calendar_slot': "August R09: 'ice ice (LD)'",
        'lucid_in_sheet': True,
        'events': ['LUCID Outdoors (nature)', 'Interaction', 'Powers', 'Music'],
        'events_count_sheet': 4,
        'colors': ['Blue', 'White'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['intrigued', 'impressed'],
        'size_of_dream': 'town',
        'notable_feature': '1st 5/5 where entirely alone',
        'powerful_moment': 'exploration',
        'want_to_redo': 'no (done)',
        'inspiration': 'movie',
        'dream_sign': 'ice (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Ice, ice',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Coolio"',
        'rating_trend': None,
        'gist': 'A lucid nature dream with an interaction, powers, and music in blue and white. The author marks it as his first five-star dream spent entirely alone, with the exploration as the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_between_worlds',
        'title': 'Between Worlds',
        'also_known_as': None,
        'spreadsheet_label': 'Between worlds',
        'date': '2018-08',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 70,
        'colors_feels_labels_row': 64,
        'calendar_slot': "August R10: 'between'",
        'lucid_in_sheet': False,
        'events': ['Interactions', 'Music'],
        'events_count_sheet': 2,
        'colors': ['White', 'Grey', 'Blue'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['intrigued', 'impressed'],
        'size_of_dream': 'planet',
        'notable_feature': 'n/a',
        'powerful_moment': 'visuals',
        'want_to_redo': 'no',
        'inspiration': 'n/a',
        'dream_sign': 'worlds (obvious)',
        'difference_from_previous': 'some',
        'sheet_notes': None,
        'cfl_record_label': 'Between worlds',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'A short two-beat fantasy of interactions and music, with white, grey and blue palettes. The visuals are the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_island',
        'title': 'Island',
        'also_known_as': None,
        'spreadsheet_label': 'Island',
        'date': '2018-09',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 71,
        'colors_feels_labels_row': 65,
        'calendar_slot': "September R07: 'island (LD)'",
        'lucid_in_sheet': True,
        'events': ['Set up Outdoors', 'LUCID (no effect)', 'Visual spectacle', 'Fight', 'Solution'],
        'events_count_sheet': 5,
        'colors': [],
        'genre': 'fantasy (ish)',
        'mood': 'awesome',
        'emotions': ['intrigued'],
        'size_of_dream': 'city',
        'notable_feature': 'n/a',
        'powerful_moment': 'n/a',
        'want_to_redo': 'no',
        'inspiration': 'show',
        'dream_sign': 'islane (tough)',
        'difference_from_previous': 'none',
        'sheet_notes': 'Some game show on an island is plausible, but the magic elements put it in this category',
        'cfl_record_label': 'Island',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An outdoor set-up goes lucid with no effect, followed by a visual spectacle, a fight, and a solution. The author notes a game-show-on-an-island premise is plausible but the magic elements make it fantasy.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_sleeping_beauty',
        'title': 'Sleeping Beauty',
        'also_known_as': None,
        'spreadsheet_label': 'Sleeping beauty',
        'date': '2018-09',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 72,
        'colors_feels_labels_row': 66,
        'calendar_slot': "September R08: 'sleeping (ld)'",
        'lucid_in_sheet': False,
        'events': ['Touching story', 'Touching story x2 (better)'],
        'events_count_sheet': 2,
        'colors': [],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['intrigued', 'impressed'],
        'size_of_dream': 'city',
        'notable_feature': 'same scene twice',
        'powerful_moment': 'second time',
        'want_to_redo': 'no',
        'inspiration': 'movie',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'huge',
        'sheet_notes': None,
        'cfl_record_label': 'Sleeping beauty',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'Two beats of touching story, the second better than the first, with the same scene played twice. The second pass is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_deja_vu_ii',
        'title': 'Deja Vu II',
        'also_known_as': None,
        'spreadsheet_label': 'DEJA VU II',
        'date': '2018-09',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 73,
        'colors_feels_labels_row': 67,
        'calendar_slot': "September R09: 'DEJA VU II (ld)'",
        'lucid_in_sheet': True,
        'events': ['set up Outdoors', 'LUCID', 'Romance', 'Romance x2 (countless)'],
        'events_count_sheet': 4,
        'colors': ['Gold'],
        'genre': 'fantasy (ish)',
        'mood': 'sweet and nice',
        'emotions': ['touched'],
        'size_of_dream': 'building',
        'notable_feature': 'n/a (ROMANCE)',
        'powerful_moment': 'end scene',
        'want_to_redo': 'yes',
        'inspiration': 'n/a',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'big',
        'sheet_notes': 'the "time loop" element is, but the interaction itself is not',
        'cfl_record_label': 'DEJA VU II',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Romance"',
        'rating_trend': None,
        'gist': 'An outdoor set-up goes lucid into romance, repeated countless times in a time loop. The ending scene is the powerful moment, and the author would happily redo the dream.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_renaissance',
        'title': 'Renaissance',
        'also_known_as': None,
        'spreadsheet_label': 'Renaissance',
        'date': '2018-09',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 74,
        'colors_feels_labels_row': 68,
        'calendar_slot': "September R10: 'renaissance'",
        'lucid_in_sheet': False,
        'events': ['Set up Outdoors', 'Interaction', 'Twist end'],
        'events_count_sheet': 3,
        'colors': ['Green'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['intrigued', 'enjoying', 'confident'],
        'size_of_dream': 'street',
        'notable_feature': '"The Great Game" used',
        'powerful_moment': 'end scene',
        'want_to_redo': 'no',
        'inspiration': 'self (dreams)',
        'dream_sign': 'powers (obvious)',
        'difference_from_previous': 'none',
        'sheet_notes': None,
        'cfl_record_label': 'Renaissance',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Chosen One"',
        'rating_trend': None,
        'gist': "An outdoor set-up, an interaction, and a twist ending, built on 'The Great Game'. Green dominates, and a spreadsheet comment notes he is 'considering use of 22/ Great Game'.",
        'spreadsheet_comments': ["A comment on the color/feel row reads 'considering use of 22/ Great Game'."],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2018_feelin_good',
        'title': "Feelin' Good",
        'also_known_as': None,
        'spreadsheet_label': "Feelin' Good",
        'date': '2018-09',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2018 section of `Events`',
        'events_row': 75,
        'colors_feels_labels_row': 69,
        'calendar_slot': "September R11: 'feelin good'",
        'lucid_in_sheet': False,
        'events': ['Interaction Outdoors', 'Romance'],
        'events_count_sheet': 2,
        'colors': [],
        'genre': 'realistic',
        'mood': 'sweet and nice',
        'emotions': ['confident'],
        'size_of_dream': 'building',
        'notable_feature': 'n/a (ROMANCE)',
        'powerful_moment': 'hug',
        'want_to_redo': 'no',
        'inspiration': 'irl',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'none',
        'sheet_notes': None,
        'cfl_record_label': "Feelin' Good",
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'A realistic two-beat dream, an outdoor interaction and a romance, with the hug as the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2019_true_ptv',
        'title': 'True Path to Victory',
        'also_known_as': 'True PTV',
        'spreadsheet_label': 'True PTV',
        'date': '2019-01',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2019 section of `Events`',
        'events_row': 77,
        'colors_feels_labels_row': 70,
        'calendar_slot': "January R09: 'True PTV (LD)'",
        'lucid_in_sheet': True,
        'events': ['Set up Indoors', 'walk Outdoors', 'Interaction', 'Failure', 'LUCID', 'power', 'Fight', 'Kiss (Jamie)'],
        'events_count_sheet': 3,
        'colors': ['Gold'],
        'genre': 'fantasy',
        'mood': 'sweet and nice',
        'emotions': ['annoyed', 'confident'],
        'size_of_dream': 'building',
        'notable_feature': 'PTV used',
        'powerful_moment': 'end kiss',
        'want_to_redo': 'yes (done)',
        'inspiration': 'irl and self (dreams)',
        'dream_sign': 'boat (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'True PTV',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "An indoor set-up, a walk outdoors, an interaction, a failure, then lucidity, a power, a fight, and a kiss with Jamie. 'PTV used' is the notable feature and the end kiss the powerful moment.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2019_flight',
        'title': 'Flight',
        'also_known_as': None,
        'spreadsheet_label': 'Flight',
        'date': '2019-02',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2019 section of `Events`',
        'events_row': 78,
        'colors_feels_labels_row': 71,
        'calendar_slot': "February R09: 'Flight (LD)'",
        'lucid_in_sheet': True,
        'events': ['Set up outdoors', 'Action', 'LUCID', 'Kiss'],
        'events_count_sheet': 4,
        'colors': [],
        'genre': 'fantasy',
        'mood': 'awesome',
        'emotions': ['enjoying'],
        'size_of_dream': 'street',
        'notable_feature': 'n/a (FLY)',
        'powerful_moment': 'flying',
        'want_to_redo': 'yes (done)',
        'inspiration': 'online',
        'dream_sign': 'fly (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Flight',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An outdoor set-up, action, lucidity, and a kiss. This is a flying dream, and the flight itself is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2019_incredible_hotel',
        'title': 'Incredible Hotel',
        'also_known_as': None,
        'spreadsheet_label': 'Incredible hotel',
        'date': '2019-02',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2019 section of `Events`',
        'events_row': 79,
        'colors_feels_labels_row': 72,
        'calendar_slot': "February R10: 'Hotel (LD)'",
        'lucid_in_sheet': True,
        'events': ["V. spectacle Indoors (V's style)", 'LUCID (no effect)', 'V. spectacle (same thing)'],
        'events_count_sheet': 3,
        'colors': ['Gold'],
        'genre': 'realistic',
        'mood': 'smooth and cool',
        'emotions': ['impressed', 'very impressed'],
        'size_of_dream': 'building',
        'notable_feature': 'n/a',
        'powerful_moment': 'two scenes',
        'want_to_redo': 'no',
        'inspiration': 'irl',
        'dream_sign': 'n/a',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Hotel',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Friends and Family"',
        'rating_trend': None,
        'gist': "A lucid indoor visual spectacle in Virsieras's style, played as two scenes, with gold as the dominant color.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2019_buddha',
        'title': 'Buddha',
        'also_known_as': None,
        'spreadsheet_label': 'Buddha',
        'date': '2019-03',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2019 section of `Events`',
        'events_row': 80,
        'colors_feels_labels_row': 73,
        'calendar_slot': "March R06: 'Buddha (LD)'",
        'lucid_in_sheet': True,
        'events': ['Interaction (ship)', 'LUCID Outdoors (no effect)', 'Interaction (better)'],
        'events_count_sheet': 3,
        'colors': [],
        'genre': 'realistic',
        'mood': 'sweet and nice',
        'emotions': ['enjoying'],
        'size_of_dream': 'street',
        'notable_feature': '"best friend" character',
        'powerful_moment': 'n/a',
        'want_to_redo': 'no',
        'inspiration': 'irl',
        'dream_sign': 'boat (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Buddha',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Friends and Family"',
        'rating_trend': None,
        'gist': "A realistic dream aboard a ship: an interaction, a lucid moment outside with no effect, and a better second interaction, with a 'best friend' character appearing.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2019_violin_fantasy',
        'title': 'Violin Fantasy',
        'also_known_as': None,
        'spreadsheet_label': 'Violin fantasy',
        'date': '2019-04',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2019 section of `Events`',
        'events_row': 81,
        'colors_feels_labels_row': 74,
        'calendar_slot': "April R09: 'Violin (LD)'",
        'lucid_in_sheet': True,
        'events': ['Interaction Indoors', 'Music', 'LUCID (no effect)'],
        'events_count_sheet': 3,
        'colors': [],
        'genre': 'realistic',
        'mood': 'sweet and nice',
        'emotions': ['enjoying'],
        'size_of_dream': 'street',
        'notable_feature': 'n/a',
        'powerful_moment': 'violin',
        'want_to_redo': 'no',
        'inspiration': 'n/a',
        'dream_sign': 'n/a',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Violin fantasy',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Friends and Family"',
        'rating_trend': None,
        'gist': 'An indoor interaction and music, going lucid with no effect. The violin is the powerful moment.',
        'spreadsheet_comments': ["A cell comment on the first event reads 'Inside a car'."],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2019_deja_vu_v',
        'title': 'Deja Vu V',
        'also_known_as': None,
        'spreadsheet_label': 'DEJA VU V',
        'date': '2019-05',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2019 section of `Events`',
        'events_row': 82,
        'colors_feels_labels_row': 75,
        'calendar_slot': "May R07: 'DEJA VU V (LD)'",
        'lucid_in_sheet': True,
        'events': ['Set up indoors', 'LUCID', 'Solution'],
        'events_count_sheet': 3,
        'colors': [],
        'genre': 'fantasy',
        'mood': 'sweet and nice',
        'emotions': ['nervous', 'touched'],
        'size_of_dream': 'building',
        'notable_feature': 'n/a',
        'powerful_moment': 'soul mate',
        'want_to_redo': 'maybe',
        'inspiration': 'self (dreams)',
        'dream_sign': 'clarity (obvious)',
        'difference_from_previous': 'none',
        'sheet_notes': None,
        'cfl_record_label': 'DEJA VU V',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Romance"',
        'rating_trend': None,
        'gist': 'An indoor set-up goes lucid into a solution, with Clarity (the soul mate) as the dream sign and the soul-mate beat as the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2019_hidden_falls',
        'title': 'Hidden Falls',
        'also_known_as': None,
        'spreadsheet_label': 'Hidden falls',
        'date': '2019-05',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2019 section of `Events`',
        'events_row': 83,
        'colors_feels_labels_row': 76,
        'calendar_slot': "May R08: 'Hidden Falls (LD)'",
        'lucid_in_sheet': True,
        'events': ['Set up Indoors', 'Action', 'LUCID', 'Interlude', 'Visual spectacle Outdoors'],
        'events_count_sheet': 5,
        'colors': ['Grey', 'Blue'],
        'genre': 'realistic (ish)',
        'mood': 'sweet and nice',
        'emotions': ['intrigued', 'impressed', 'very impressed'],
        'size_of_dream': 'building',
        'notable_feature': 'Water as a spectacle',
        'powerful_moment': 'end scene',
        'want_to_redo': 'yes (done)',
        'inspiration': 'irl',
        'dream_sign': 'water drop (obvious)',
        'difference_from_previous': 'some',
        'sheet_notes': 'The water leaking from ceiling is nearly impossible.',
        'cfl_record_label': 'Hidden falls',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "An indoor set-up, action, lucidity, an interlude, and an outdoor visual spectacle of water. The author names 'water as a spectacle' as the notable feature.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2019_dream_instructor',
        'title': 'Dream Instructor',
        'also_known_as': None,
        'spreadsheet_label': 'Dream Instructor',
        'date': '2019-08',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2019 section of `Events`',
        'events_row': 84,
        'colors_feels_labels_row': 77,
        'calendar_slot': "August R11: 'D. Instructor (LD)'",
        'lucid_in_sheet': True,
        'events': ['Problem Outdoors', 'LUCID', 'Fight', 'Problem x2 (FA)'],
        'events_count_sheet': 4,
        'colors': ['Blue'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['annoyed', 'angry', 'sad', '(confident after waking up)'],
        'size_of_dream': 'building',
        'notable_feature': 'n/a',
        'powerful_moment': 'fight middle',
        'want_to_redo': 'no',
        'inspiration': 'irl',
        'dream_sign': 'himself (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Dream Instructor',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An outdoor problem goes lucid into a fight, then a tougher second problem. The middle of the fight is the powerful moment, and the annoyance and anger give way to confidence on waking.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2019_purrfect',
        'title': 'Purrfect',
        'also_known_as': None,
        'spreadsheet_label': 'Purrfect',
        'date': '2019-09',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2019 section of `Events`',
        'events_row': 85,
        'colors_feels_labels_row': 78,
        'calendar_slot': "September R12: 'purrfect'",
        'lucid_in_sheet': False,
        'events': ['Problem Outdoors', 'Touching story', 'Solution'],
        'events_count_sheet': 3,
        'colors': ['Grey'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['anxious', 'confident'],
        'size_of_dream': 'town',
        'notable_feature': 'n/a',
        'powerful_moment': 'end scene',
        'want_to_redo': 'no',
        'inspiration': 'n/a',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Purrfect',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An outdoor problem with a touching story and a solution. Grey dominates, and the ending scene is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_mm_attempt',
        'title': 'MM Attempt',
        'also_known_as': None,
        'spreadsheet_label': 'MM attempt',
        'date': '2020-01',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 87,
        'colors_feels_labels_row': 79,
        'calendar_slot': "January R10: 'MM attempt (LD)'",
        'lucid_in_sheet': True,
        'events': ['Problem Outdoors', 'LUCID', 'Failure', 'Transported', 'Tricks', 'Taste food'],
        'events_count_sheet': 6,
        'colors': [],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['annoyed', 'confident'],
        'size_of_dream': 'city',
        'notable_feature': 'more lore on MM',
        'powerful_moment': 'end scene',
        'want_to_redo': 'no',
        'inspiration': 'self (dreams)',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'none',
        'sheet_notes': None,
        'cfl_record_label': 'MM attempt',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "An outdoor problem goes lucid, fails, and the dream moves into being transported, tricks, and tasting food. The author notes it as 'more lore on MM'.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_art_of_life',
        'title': 'Art of Life',
        'also_known_as': None,
        'spreadsheet_label': 'Art of life',
        'date': '2020-01',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 88,
        'colors_feels_labels_row': 80,
        'calendar_slot': "January R11: 'art of life (LD)'",
        'lucid_in_sheet': True,
        'events': ['Set up outdoors (vague)', 'LUCID', 'Taste food'],
        'events_count_sheet': 3,
        'colors': [],
        'genre': 'fantasy',
        'mood': 'awesome',
        'emotions': ['turned on'],
        'size_of_dream': 'room',
        'notable_feature': 'use of taste',
        'powerful_moment': 'taste',
        'want_to_redo': 'no',
        'inspiration': 'n/a',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'none',
        'sheet_notes': None,
        'cfl_record_label': 'Art of life',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'A vague outdoor set-up goes lucid into tasting food. The taste is the powerful moment, and its use of taste is the notable feature.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_virsieras_world',
        'title': "Virsieras's World",
        'also_known_as': "v's world",
        'spreadsheet_label': "v's world",
        'date': '2020-02',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 89,
        'colors_feels_labels_row': 81,
        'calendar_slot': "February R11: 'V world (LD)'",
        'lucid_in_sheet': True,
        'events': ["Interaction Indoors (V's style)", 'LUCID Sex', 'Unsettling end'],
        'events_count_sheet': 3,
        'colors': ['Red', 'White'],
        'genre': 'MIXED',
        'mood': 'sweet and nice',
        'emotions': ['enjoying', 'turned on', 'uncertain'],
        'size_of_dream': 'city',
        'notable_feature': 'Dream architect',
        'powerful_moment': 'red background',
        'want_to_redo': 'yes (done?)',
        'inspiration': 'self (dreams)',
        'dream_sign': 'herself (obvious)',
        'difference_from_previous': 'some',
        'sheet_notes': "Talking to a girl is no big deal. Big white worm, now we're in the weird zone.",
        'cfl_record_label': "v's world",
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "An indoor interaction in Virsieras's style, a lucid sex scene, and an unsettling end when a big white worm appears. The red background is the powerful moment, and the author calls the dream 'dream architect' work.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_world_two_two_worlds',
        'title': 'World Two: Two Worlds',
        'also_known_as': None,
        'spreadsheet_label': 'World Two: Two Worlds',
        'date': '2020-02',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 90,
        'colors_feels_labels_row': 82,
        'calendar_slot': "February R12: 'W2'",
        'lucid_in_sheet': False,
        'events': ['Set up Outdoors', 'Fly', 'Twist'],
        'events_count_sheet': 3,
        'colors': ['White'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['intrigued', 'impressed', 'bored'],
        'size_of_dream': 'city',
        'notable_feature': 'n/a (Suspense)',
        'powerful_moment': 'n/a',
        'want_to_redo': 'maybe',
        'inspiration': 'n/a',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'none',
        'sheet_notes': None,
        'cfl_record_label': 'World Two: Two Worlds',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An outdoor set-up, flight, and a twist. White dominates, the movement reads as left-and-right, and suspense is the intent.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_e_n_i_g_m_a',
        'title': 'E N I G M A',
        'also_known_as': None,
        'spreadsheet_label': 'E N I G M A',
        'date': '2020-02',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 91,
        'colors_feels_labels_row': 83,
        'calendar_slot': "February R13: 'E N I G M A (LD)'",
        'lucid_in_sheet': True,
        'events': ["Set up Outdoors (V's style)", 'Re-interaction', 'Re-interaction', 'Re-interaction', 'Re-interaction', 'Re-interaction', 'LUCID', 'Summon (DJ)', 'Nothingness'],
        'events_count_sheet': 6,
        'colors': ['Blue', 'Gold', 'Green', 'Black', 'Grey'],
        'genre': 'fantasy',
        'mood': 'AWESOME',
        'emotions': ['intrigued', 'impressed', 'very impressed', 'relaxing'],
        'size_of_dream': 'planet',
        'notable_feature': 'REVISIT past dreams is cool.',
        'powerful_moment': 'the entire thing',
        'want_to_redo': 'maybe? [META]',
        'inspiration': 'self (dreams)',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'none',
        'sheet_notes': None,
        'cfl_record_label': 'E N I G M A',
        'plot_summary': 'find easter eggs in my best flying dream; Taj Mahal; Antarctica; and see music as colors in the dark',
        'grouping_of_5_of_5_dreams': '"Coolio"',
        'rating_trend': [4.0, 4.0, 4.0, 5.0, 6.0, 6.0],
        'gist': 'Six re-interaction beats revisiting earlier dreams, then lucidity, a summon of DJ, and nothingness. Blue, gold, green, black and grey color the tour.',
        'spreadsheet_comments': ["Comments on the rating-trend row tag the revisits: 'charisma', 'ice ice' and 'true synth'."],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_dream_city',
        'title': 'Dream City',
        'also_known_as': None,
        'spreadsheet_label': 'Dream City',
        'date': '2020-03',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 92,
        'colors_feels_labels_row': 84,
        'calendar_slot': "March R07: 'Dream City (LD)'",
        'lucid_in_sheet': True,
        'events': ['LUCID Indoors (no effect)', 'Interaction Outdoors', 'Interaction'],
        'events_count_sheet': 3,
        'colors': ['White'],
        'genre': 'fantasy (ish)',
        'mood': 'smooth and cool',
        'emotions': ['enjoying', 'enjoying more'],
        'size_of_dream': 'city',
        'notable_feature': 'inception scene',
        'powerful_moment': 'end scene',
        'want_to_redo': 'yes',
        'inspiration': 'irl',
        'dream_sign': 'inception (obvious)',
        'difference_from_previous': 'n/a',
        'sheet_notes': 'the first interaction is very down-to-earth.',
        'cfl_record_label': 'Dream City',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "A lucid indoor opening with no effect, then interactions outdoors and indoors. White dominates, an 'inception scene' is the notable feature, and the ending scene is the powerful moment.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_ambition_deduction',
        'title': 'Ambition: Deduction!',
        'also_known_as': None,
        'spreadsheet_label': 'Ambition: Deduction!',
        'date': '2020-04',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 93,
        'colors_feels_labels_row': 85,
        'calendar_slot': "April R10: 'A: Deduction'",
        'lucid_in_sheet': False,
        'events': ['Set up indoors', 'interaction', 'interaction', 'talk (interaction)'],
        'events_count_sheet': 4,
        'colors': ['Tan', 'Gold', 'Grey', 'Blue'],
        'genre': 'realistic (ish)',
        'mood': 'smooth and cool',
        'emotions': ['Intrigued', 'fear', 'enjoying'],
        'size_of_dream': 'building',
        'notable_feature': 'comes from game',
        'powerful_moment': 'third scene',
        'want_to_redo': 'yes',
        'inspiration': 'game online',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'some',
        'sheet_notes': 'the places relatively so, plot no so much',
        'cfl_record_label': 'Ambition: Deduction!',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An indoor set-up followed by three interaction/talk beats, taking its premise from a game. The third scene is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_demonstration',
        'title': 'Demonstration',
        'also_known_as': 'The Demo',
        'spreadsheet_label': 'Demonstration',
        'date': '2020-05',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 94,
        'colors_feels_labels_row': 86,
        'calendar_slot': "May R09: 'Demo'",
        'lucid_in_sheet': False,
        'events': ['Interlude indoors', 'Problem', 'Solution'],
        'events_count_sheet': 3,
        'colors': ['Orange', 'Black', 'Orange'],
        'genre': 'realistic',
        'mood': 'smooth and cool',
        'emotions': ['relaxing', 'fear', 'relaxing'],
        'size_of_dream': 'building',
        'notable_feature': 'tells how nightmares formed',
        'powerful_moment': 'end scene',
        'want_to_redo': 'no',
        'inspiration': 'self (dreams)',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'some',
        'sheet_notes': None,
        'cfl_record_label': 'Demonstration',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Coolio"',
        'rating_trend': [3.0, 2.0, 1.0, 5.0],
        'gist': "An indoor interlude becomes a problem and then a solution. Orange and black dominate, and the dream 'tells how nightmares formed'; showing nightmares is listed as its related downside.",
        'spreadsheet_comments': ["A comment on the rating-trend row reads 'problem occurs'."],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_9sk_hypothesis',
        'title': '9sk - Hypothesis',
        'also_known_as': None,
        'spreadsheet_label': '9sk - Hypothesis',
        'date': '2020-05',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 95,
        'colors_feels_labels_row': 87,
        'calendar_slot': "May R10: 'Hypothesis (LD)'",
        'lucid_in_sheet': False,
        'events': ['Set up indoors', 'Interaction outdoors', 'False Awakening'],
        'events_count_sheet': 3,
        'colors': ['Grey', 'Black', 'light blue'],
        'genre': 'realistic',
        'mood': 'smooth and cool',
        'emotions': ['Intrigued', 'enjoying', 'impressed (eager)'],
        'size_of_dream': 'city',
        'notable_feature': 'like music video',
        'powerful_moment': 'begin (lower hands)',
        'want_to_redo': 'yes',
        'inspiration': 'songs online',
        'dream_sign': 'video (obvious)',
        'difference_from_previous': 'none',
        'sheet_notes': '(for a music video)',
        'cfl_record_label': '9sk - Hypothesis',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Chosen One"',
        'rating_trend': None,
        'gist': 'An indoor set-up, an outdoor interaction, and a false awakening, styled like a music video. Lowering his hands at the start is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_sanctuary',
        'title': 'Sanctuary',
        'also_known_as': None,
        'spreadsheet_label': 'Sanctuary',
        'date': '2020-05',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 96,
        'colors_feels_labels_row': 88,
        'calendar_slot': "May R11: 'Sanctuary (LD)'",
        'lucid_in_sheet': True,
        'events': ['LUCID Outdoors (nature)', 'V. spectacles outdoors', 'Interaction', 'interaction (scene change)', 'Problem', 'power', 'solution'],
        'events_count_sheet': 6,
        'colors': ['White', 'Grey'],
        'genre': 'realistic',
        'mood': 'sweet and nice',
        'emotions': ['impressed', 'relaxing', 'enjoying', 'surprised'],
        'size_of_dream': 'city',
        'notable_feature': 'conquer fear of bugs',
        'powerful_moment': 'begin',
        'want_to_redo': 'no',
        'inspiration': 'irl and self (dreams)',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'none',
        'sheet_notes': None,
        'cfl_record_label': 'Sanctuary',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'A lucid nature opening and outdoor visual spectacles, then interactions, a scene change, a problem, a power and a solution. The author notes the dream helped him conquer a fear of bugs.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_breaker',
        'title': 'Breaker',
        'also_known_as': None,
        'spreadsheet_label': 'Breaker',
        'date': '2020-05',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 97,
        'colors_feels_labels_row': 89,
        'calendar_slot': "May R12: 'Breaker'",
        'lucid_in_sheet': False,
        'events': ['Interlude indoors', 'Set up', 'action', 'raise the stakes outdoors', 'interaction', 'v. spectacle', 'solution', 'cliffhanger'],
        'events_count_sheet': 6,
        'colors': ['deep blue', 'gold'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['Intrigued', 'tense', 'relaxing (too much)', 'impressed'],
        'size_of_dream': 'town',
        'notable_feature': 'VR similar',
        'powerful_moment': 'sniper shot (middle)',
        'want_to_redo': 'no',
        'inspiration': 'game online, show',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Breaker',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Battle"',
        'rating_trend': None,
        'gist': 'An indoor interlude and set-up, outdoor action with raised stakes, an interaction, a visual spectacle, a solution and a cliffhanger. A sniper shot in the middle is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_princess_cliche',
        'title': 'Princess Cliche',
        'also_known_as': None,
        'spreadsheet_label': 'Princess Cliche',
        'date': '2020-06',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 98,
        'colors_feels_labels_row': 90,
        'calendar_slot': "June R12: 'Princess Cliche'",
        'lucid_in_sheet': False,
        'events': ['Set up indoors', 'V. spectacle (colors)', 'V. spectacle', 'solution'],
        'events_count_sheet': 4,
        'colors': ['green', 'yellow', 'violet', 'red'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['intrigued', 'impressed'],
        'size_of_dream': 'town',
        'notable_feature': 'neat TWIST on standard story',
        'powerful_moment': 'colorful climax',
        'want_to_redo': 'yes',
        'inspiration': 'shows',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'big*',
        'sheet_notes': None,
        'cfl_record_label': 'Princess',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An indoor set-up, two visual-spectacle beats full of color, and a solution, built as a twist on a standard princess story. The colorful climax is the powerful moment.',
        'spreadsheet_comments': ["A comment on the color/feel row notes that the dreams are individual stories, so the 'difference from previous' column can be read that way."],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_music_maestro',
        'title': 'Music Maestro',
        'also_known_as': None,
        'spreadsheet_label': 'Music Maestro',
        'date': '2020-06',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 99,
        'colors_feels_labels_row': 91,
        'calendar_slot': "June R13: 'Music Maestro'",
        'lucid_in_sheet': False,
        'events': ['Set up outdoors (streets)', 'Music + V. Spectacle', 'music', 'music'],
        'events_count_sheet': 4,
        'colors': ['black'],
        'genre': 'fantasy',
        'mood': 'smooth and cool',
        'emotions': ['impressed'],
        'size_of_dream': 'street',
        'notable_feature': '"musical" like',
        'powerful_moment': 'begin',
        'want_to_redo': 'yes',
        'inspiration': 'music',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'big*',
        'sheet_notes': None,
        'cfl_record_label': 'Music',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': '"Oddballs"',
        'rating_trend': None,
        'gist': 'An outdoor street set-up and three music beats, staged like a musical. The beginning is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_untitled',
        'title': 'Untitled',
        'also_known_as': None,
        'spreadsheet_label': 'Untitled',
        'date': '2020-06',
        'date_confidence': 'month only (June/July 2020), from the position of this row in the spreadsheet',
        'events_row': 100,
        'colors_feels_labels_row': 92,
        'calendar_slot': None,
        'lucid_in_sheet': True,
        'events': ['Set up indoors', 'interaction', 'LUCID', 'power (summon)'],
        'events_count_sheet': 4,
        'colors': ['blue', 'tan'],
        'genre': 'realistic',
        'mood': 'sweet and nice',
        'emotions': ['enjoying', 'enjoying more'],
        'size_of_dream': 'street',
        'notable_feature': 'n/a (ROMANCE)',
        'powerful_moment': 'water slide',
        'want_to_redo': 'no',
        'inspiration': 'irl',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'big',
        'sheet_notes': 'double water slide is weird',
        'cfl_record_label': 'untitled',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An indoor set-up and interaction go lucid into a power (summon). Blue and tan dominate, and a double water slide is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_sacrifice',
        'title': 'Sacrifice',
        'also_known_as': None,
        'spreadsheet_label': 'Sacrifice',
        'date': '2020-07',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 101,
        'colors_feels_labels_row': 93,
        'calendar_slot': "July R11: 'Sacrifice (LD)'",
        'lucid_in_sheet': True,
        'events': ['Set up outdoors', 'Lucid', 're-interaction'],
        'events_count_sheet': 3,
        'colors': [],
        'genre': 'fantasy',
        'mood': 'sad',
        'emotions': ['realization'],
        'size_of_dream': 'town',
        'notable_feature': 'sad can be crucial',
        'powerful_moment': 'girl death',
        'want_to_redo': 'no',
        'inspiration': 'shows',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': None,
        'cfl_record_label': 'Sacrifice',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "An outdoor set-up goes lucid into a re-interaction. The dream is sad, with a girl's death as the powerful moment and the realization that sad can be crucial.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_l',
        'title': 'L',
        'also_known_as': None,
        'spreadsheet_label': 'L',
        'date': '2020-07',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 102,
        'colors_feels_labels_row': 94,
        'calendar_slot': "July R12: 'L (LD)'",
        'lucid_in_sheet': True,
        'events': ['LUCID indoors', 'V. spectacle (nature)', 'interaction (taste)', 'Power'],
        'events_count_sheet': 4,
        'colors': ['Blue', 'Green', 'Yellow', 'White'],
        'genre': 'fantasy',
        'mood': 'intrigued',
        'emotions': ['impressed', 'very impressed'],
        'size_of_dream': 'room',
        'notable_feature': 'induce six star dream',
        'powerful_moment': 'clap hands',
        'want_to_redo': 'yes',
        'inspiration': 'self (dreams)',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'big',
        'sheet_notes': 'begin is realistic',
        'cfl_record_label': 'L',
        'plot_summary': 'In a dark aquarium, I take LSD, eat Lettuce, and have each clap of my hand change a fundamental Law of the universe.',
        'grouping_of_5_of_5_dreams': '"Chosen One"',
        'rating_trend': [4.0, 4.0, 5.0, 6.0, 6.0],
        'gist': 'A lucid indoor opening into a nature visual spectacle, a tasting interaction, and a power: in a dark aquarium the author takes LSD, eats lettuce, and each clap of his hands changes a fundamental law of the universe.',
        'spreadsheet_comments': ["Comments on the rating-trend row read 'lettuce and LSD' and, on the power beat, 'clap hands some more'."],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_subcon_invites_me',
        'title': 'Subcon. Invites Me...',
        'also_known_as': 'subcon. invites me...',
        'spreadsheet_label': 'subcon. invites me...',
        'date': '2020-07',
        'date_confidence': 'approximate month, from the position of this row in `colors, feels, labels` (between the July and August 2020 entries)',
        'events_row': None,
        'colors_feels_labels_row': 95,
        'calendar_slot': None,
        'lucid_in_sheet': None,
        'events': [],
        'events_count_sheet': None,
        'colors': ['red', 'blue', 'violet', 'black'],
        'genre': 'MIXED',
        'mood': 'intrigued',
        'emotions': ['bored', 'enjoying'],
        'size_of_dream': 'building',
        'notable_feature': 'n/a',
        'powerful_moment': 'beginning',
        'want_to_redo': 'no',
        'inspiration': 'anime',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'big',
        'sheet_notes': '1st half r, 2nd half f',
        'cfl_record_label': 'subcon. invites me...',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'Only the color/feel record survives: red, blue, violet and black, a mixed structure whose first half is realistic and second half fantasy, and the beginning as the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_tasty_dungeon',
        'title': 'Tasty Dungeon',
        'also_known_as': None,
        'spreadsheet_label': 'Tasty Dungeon',
        'date': '2020-08',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 103,
        'colors_feels_labels_row': 96,
        'calendar_slot': "August R12: 'Tasty Dungeon (LD)'",
        'lucid_in_sheet': True,
        'events': ['LUCID indoors', 'interaction (taste) (x5)'],
        'events_count_sheet': 2,
        'colors': ['violet', 'blue', 'white', 'red', 'black', 'pink'],
        'genre': 'Fantasy',
        'mood': 'smooth and cool',
        'emotions': ['relaxing', 'impressed'],
        'size_of_dream': 'street',
        'notable_feature': 'synesthesia',
        'powerful_moment': 'white and red',
        'want_to_redo': 'yes',
        'inspiration': 'irl',
        'dream_sign': 'situation (obvious)',
        'difference_from_previous': 'n/a',
        'sheet_notes': None,
        'cfl_record_label': 'Tasty Dungeon',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "A lucid indoor dream of five tasting interactions with a synesthesia flavour, running through violet, blue, white, red, black and pink. 'White and red' is the powerful moment.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_gather_end',
        'title': 'Gather End',
        'also_known_as': 'Getting an End',
        'spreadsheet_label': 'Gather End',
        'date': '2020-09',
        'date_confidence': "month only, from the spreadsheet `calendar` sheet ('Getting an End', September)",
        'events_row': 104,
        'colors_feels_labels_row': None,
        'calendar_slot': "September R13: 'Getting an End (LD)'",
        'lucid_in_sheet': True,
        'events': ['LUCID outdoors', 'interaction', 'Power', 'interaction (taste)'],
        'events_count_sheet': 4,
        'colors': [],
        'genre': None,
        'mood': None,
        'emotions': [],
        'size_of_dream': None,
        'notable_feature': None,
        'powerful_moment': None,
        'want_to_redo': None,
        'inspiration': None,
        'dream_sign': None,
        'difference_from_previous': None,
        'sheet_notes': None,
        'cfl_record_label': None,
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "A lucid outdoor opening, an interaction, a power, and a tasting interaction. The calendar lists this as September's 'Getting an End'.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_the_epic',
        'title': 'The Epic',
        'also_known_as': None,
        'spreadsheet_label': 'The Epic',
        'date': '2020-10',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 105,
        'colors_feels_labels_row': 97,
        'calendar_slot': "October R10: 'The Epic'",
        'lucid_in_sheet': False,
        'events': ['Set up indoors', 'interaction', 'interaction', 'interaction'],
        'events_count_sheet': 4,
        'colors': ['blue', 'red', 'blue', 'red'],
        'genre': 'Fantasy',
        'mood': 'smooth and cool',
        'emotions': ['intrigued', 'impressed'],
        'size_of_dream': 'street',
        'notable_feature': 'breakthrough 5/5',
        'powerful_moment': 'ending',
        'want_to_redo': 'yes',
        'inspiration': 'tv shows',
        'dream_sign': 'situation (tough)',
        'difference_from_previous': 'huge',
        'sheet_notes': None,
        'cfl_record_label': 'The Epic',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': "An indoor set-up and three interaction beats, marked as a 'breakthrough 5/5' after a stretch with no remembered dreams. The ending is the powerful moment.",
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_dream_competition',
        'title': 'Dream Competition',
        'also_known_as': None,
        'spreadsheet_label': 'Dream Competition',
        'date': '2020-11',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 106,
        'colors_feels_labels_row': 98,
        'calendar_slot': "November R11: 'Dream Comp [LD]'",
        'lucid_in_sheet': True,
        'events': ['Interlude outdoors (streets)', 'interaction indoors', 'LUCID interaction'],
        'events_count_sheet': 3,
        'colors': ['grey', 'rainbow', 'white'],
        'genre': 'Fantasy',
        'mood': 'awesome',
        'emotions': ['intrigued', 'intrigued', 'intrigued', 'relaxing'],
        'size_of_dream': 'town',
        'notable_feature': '"two scene comparison"',
        'powerful_moment': 'ending',
        'want_to_redo': 'yes',
        'inspiration': 'n/a',
        'dream_sign': 'sitatuion (obvious)',
        'difference_from_previous': 'none',
        'sheet_notes': None,
        'cfl_record_label': 'Dream competition',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An outdoor street interlude, an indoor interaction, and a lucid interaction, staged as a two-scene comparison. The ending is the powerful moment.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2020_nostalgia',
        'title': 'Nostalgia',
        'also_known_as': None,
        'spreadsheet_label': 'Nostalgia',
        'date': '2020-12',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2020 section of `Events`',
        'events_row': 107,
        'colors_feels_labels_row': 99,
        'calendar_slot': "December R07: 'Nostalgia'",
        'lucid_in_sheet': True,
        'events': ['LUCID outdoors', 'interaction', 'interaction'],
        'events_count_sheet': 3,
        'colors': [],
        'genre': None,
        'mood': None,
        'emotions': [],
        'size_of_dream': None,
        'notable_feature': None,
        'powerful_moment': None,
        'want_to_redo': None,
        'inspiration': None,
        'dream_sign': None,
        'difference_from_previous': None,
        'sheet_notes': None,
        'cfl_record_label': 'Nostalgia',
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'A lucid outdoor opening and two interactions, closing out 2020.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2021_sentinels_abyss',
        'title': "Sentinel's Abyss",
        'also_known_as': None,
        'spreadsheet_label': "Sentinel's Abyss",
        'date': '2021-01',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet and the 2021 section of `Events`',
        'events_row': 109,
        'colors_feels_labels_row': 100,
        'calendar_slot': 'January R12: "Sentinel\'s Abyss (LD)"',
        'lucid_in_sheet': False,
        'events': ['Interaction Outdoors (nature)', 'Interaction indoors', 'Solution'],
        'events_count_sheet': 3,
        'colors': [],
        'genre': None,
        'mood': None,
        'emotions': [],
        'size_of_dream': None,
        'notable_feature': None,
        'powerful_moment': None,
        'want_to_redo': None,
        'inspiration': None,
        'dream_sign': None,
        'difference_from_previous': None,
        'sheet_notes': None,
        'cfl_record_label': "Sentinel's Abyss",
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'An outdoor nature interaction, an indoor interaction, and a solution, early in 2021.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Falls in the Aug 2017 - Jan 2021 coverage gap: the machulsky61 scrape ends around June 2017 and Wayback dream-list chunks 2-27 (Sept 2017 - Jan 2021) were never transcribed.',
    },
    {
        'record_id': 'spreadsheet_5star_2022_futurama',
        'title': 'Futurama',
        'also_known_as': None,
        'spreadsheet_label': 'Futurama',
        'date': '2022-09',
        'date_confidence': 'month only, from the spreadsheet `calendar` sheet',
        'events_row': None,
        'colors_feels_labels_row': None,
        'calendar_slot': "September R15: 'Futurama' (the calendar's 2022 Best of year)",
        'lucid_in_sheet': None,
        'events': [],
        'events_count_sheet': None,
        'colors': [],
        'genre': None,
        'mood': None,
        'emotions': [],
        'size_of_dream': None,
        'notable_feature': None,
        'powerful_moment': None,
        'want_to_redo': None,
        'inspiration': None,
        'dream_sign': None,
        'difference_from_previous': None,
        'sheet_notes': None,
        'cfl_record_label': None,
        'plot_summary': None,
        'grouping_of_5_of_5_dreams': None,
        'rating_trend': None,
        'gist': 'Only the calendar placement survives: September 2022, where the author names it his 2022 Best of year. No event breakdown was recorded for it in the spreadsheet.',
        'spreadsheet_comments': [],
        'reason_unmatched': 'Post-dates the 2022-07-11 Wayback dream-list snapshot, so no record of this dream exists in the dataset.',
    },
]


_STAGE_NAMES = {1: "opening scene", 2: "following scene", 3: "further development"}
_MONTHS = {
    "01": "January", "02": "February", "03": "March", "04": "April", "05": "May", "06": "June",
    "07": "July", "08": "August", "09": "September", "10": "October", "11": "November", "12": "December",
}


def _dedupe(seq: list[str]) -> list[str]:
    out: list[str] = []
    for item in seq:
        if item not in out:
            out.append(item)
    return out


def _join(items: list[str]) -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def _month_label(date: str) -> str:
    year, _, month = date.partition("-")
    return f"{_MONTHS.get(month, '')} {year}".strip()


def _event_outline(events: list[str]) -> str:
    parts = []
    for index, event in enumerate(events, start=1):
        stage = _STAGE_NAMES.get(index)
        parts.append(f"{index}) {stage} - {event}" if stage else f"{index}) {event}")
    return "; ".join(parts)


def _compose_draft_content(item: dict[str, Any]) -> str:
    beats = len(item["events"])
    if item.get("lucid_in_sheet") is True:
        lucidity = "lucid"
    elif item.get("lucid_in_sheet") is False:
        lucidity = "non-lucid"
    else:
        lucidity = "lucidity not recorded"

    paragraphs = [
        (
            f"Draft reconstruction of a 5/5 dream ({_month_label(item['date'])}). The original dream text "
            "was not recovered, so this entry records only what the author's \"Five star dream's\" "
            "spreadsheet says happened: the event outline, the color/feel notes, and any one-line "
            "summary or comment he added."
        ),
        item["gist"],
    ]

    if item["events"]:
        paragraphs.append(
            f"Event outline ({beats} beats, {lucidity}): {_event_outline(item['events'])}."
        )
    else:
        paragraphs.append("No event outline was recorded for this dream in the spreadsheet.")

    notes: list[str] = []
    colors = [c for c in _dedupe(item["colors"]) if c.lower() not in {"n/a", "na"}]
    if colors:
        notes.append(f"dominant colors {_join(colors)}")
    if item.get("genre"):
        notes.append(f"genre {item['genre']}")
    if item.get("mood"):
        notes.append(f"mood \"{item['mood']}\"")
    if item["emotions"]:
        notes.append(f"emotions {_join(item['emotions'])}")
    if item.get("size_of_dream"):
        notes.append(f"size of dream \"{item['size_of_dream']}\"")
    notable = (item.get("notable_feature") or "").strip()
    if notable and notable.lower() not in {"n/a", "na"}:
        notes.append(f"notable feature \"{notable}\"")
    if item.get("powerful_moment"):
        notes.append(f"powerful moment \"{item['powerful_moment']}\"")
    redo = (item.get("want_to_redo") or "").strip()
    if redo:
        notes.append(f"would redo: \"{redo}\"")
    if notes:
        paragraphs.append("Author's notes: " + "; ".join(notes) + ".")

    if item.get("sheet_notes"):
        paragraphs.append(f"Spreadsheet note: \"{item['sheet_notes']}\"")
    if item.get("plot_summary"):
        summary = item["plot_summary"].strip().rstrip(".")
        paragraphs.append(f"Author's one-line summary: \"{summary}.\"")
    if item.get("rating_trend"):
        trend = " -> ".join(f"{value:g}" for value in item["rating_trend"])
        paragraphs.append(
            "Rating trend charted in \"Overall, Theory\" (stars accumulated as the events play out): "
            f"{trend}."
        )
    if item.get("spreadsheet_comments"):
        paragraphs.append("Spreadsheet comments: " + " ".join(item["spreadsheet_comments"]))
    grouping = (item.get("grouping_of_5_of_5_dreams") or "").strip().strip('"')
    if grouping:
        paragraphs.append(f"Grouped with the \"{grouping}\" 5/5 dreams in \"Overall, Theory\".")
    return "\n\n".join(paragraphs)


def _build_draft_entry(item: dict[str, Any]) -> dict[str, Any]:
    year = item["date"].split("-")[0]
    year_section = f"{year} (`Events` sheet)" if item.get("events_row") else f"{year} (`calendar` sheet)"
    entry: dict[str, Any] = {
        "record_id": item["record_id"],
        "title": item["title"],
    }
    if item.get("also_known_as"):
        entry["also_known_as"] = item["also_known_as"]
    entry.update(
        {
            "author": "9spaceking",
            "date": item["date"],
            "date_text": f"{_month_label(item['date'])} (month only)",
            "date_confidence": item["date_confidence"],
            "source_url": SPREADSHEET_URL,
            "source_type": (
                "Author's Google Sheets \"Five star dream's\" 5/5 tracker "
                "(draft reconstruction of the event outline)"
            ),
            "source_observed_at": "2026-12-06",
            "content_status": "spreadsheet_events_draft",
            "content": _compose_draft_content(item),
            "content_provenance": {
                "method": "synthesised by scripts/label_five_star_dreams.py from the spreadsheet only",
                "original_dream_text_recovered": False,
                "spreadsheet_id": SPREADSHEET_ID,
                "sheets_used": [
                    sheet
                    for sheet, used in (
                        ("Events", item.get("events_row") is not None),
                        ("colors, feels, labels", item.get("colors_feels_labels_row") is not None),
                        ("Overall, Theory", bool(item.get("plot_summary") or item.get("rating_trend") or item.get("grouping_of_5_of_5_dreams"))),
                        ("calendar", bool(item.get("calendar_slot"))),
                    )
                    if used
                ],
                "events_row": item.get("events_row"),
                "colors_feels_labels_row": item.get("colors_feels_labels_row"),
                "note": (
                    "Not the author's original prose. The summary is limited to what the tracker records, "
                    "so beats are named by category (e.g. 'Fight', 'Music', 'Kiss') rather than described."
                ),
            },
            "rating": "5/5",
            "five_star_spreadsheet": {
                "rating": "5/5",
                "content_source": "spreadsheet_events_draft",
                "spreadsheet_label": item["spreadsheet_label"],
                "inferred_title": item["title"],
                "also_known_as": item.get("also_known_as"),
                "events_row": item.get("events_row"),
                "colors_feels_labels_row": item.get("colors_feels_labels_row"),
                "year_section": year_section,
                "calendar_slot": item.get("calendar_slot"),
                "lucid_in_sheet": item.get("lucid_in_sheet"),
                "events_listed": item["events"],
                "events_count": len(item["events"]),
                "events_count_from_sheet_total_column": item.get("events_count_sheet"),
                "events_count_note": (
                    f"the sheet's Total Events column is a stale formula showing {item['events_count_sheet']}; "
                    f"{len(item['events'])} event cells are actually filled in"
                    if item.get("events_count_sheet") not in (None, len(item["events"]))
                    else None
                ),
                "colors": item["colors"],
                "genre": item.get("genre"),
                "mood": item.get("mood"),
                "emotions": item["emotions"],
                "size_of_dream": item.get("size_of_dream"),
                "notable_feature": item.get("notable_feature"),
                "powerful_moment": item.get("powerful_moment"),
                "want_to_redo": item.get("want_to_redo"),
                "inspiration": item.get("inspiration"),
                "dream_sign": item.get("dream_sign"),
                "difference_from_previous": item.get("difference_from_previous"),
                "sheet_notes": item.get("sheet_notes"),
                "plot_summary": item.get("plot_summary"),
                "grouping_of_5_of_5_dreams": (
                    (item.get("grouping_of_5_of_5_dreams") or "").strip().strip('"') or None
                ),
                "rating_trend": item.get("rating_trend"),
                "spreadsheet_comments": item.get("spreadsheet_comments"),
                "why_no_dataset_match": item.get("reason_unmatched"),
            },
        }
    )
    return entry


def apply_labels(raw: str) -> tuple[str, dict[str, int]]:
    """Return (rendered dataset, counts) with the spreadsheet labels applied."""
    dataset = json.loads(raw)
    entries = dataset["entries"]

    by_rid = {e.get("record_id"): e for e in entries if e.get("record_id")}
    missing_ids = [rid for rid in MATCHED_DREAMS if rid not in by_rid]
    if missing_ids:
        raise RuntimeError(f"Matched record_ids missing from dataset: {missing_ids}")

    # --- 1. label the 59 dreams whose text is already in the dataset -----------
    events_matched = 0
    calendar_only_matched = 0
    for rid, meta in MATCHED_DREAMS.items():
        entry = by_rid[rid]
        entry["rating"] = "5/5"
        entry["five_star_spreadsheet"] = {
            "rating": "5/5",
            "content_source": "existing_dataset_text",
            "spreadsheet_label": meta["spreadsheet_label"],
            "inferred_title": meta["inferred_title"],
            "events_row": meta["events_row"],
            "colors_feels_labels_row": meta["cfl_row"],
            "year_section": meta["year_section"],
            "calendar_slot": meta["calendar_slot"],
            "lucid_in_sheet": meta["lucid_in_sheet"],
            "events_listed": meta["events_listed"],
            "match_evidence": meta["match_evidence"],
        }
        if meta["events_row"] is not None:
            events_matched += 1
        else:
            calendar_only_matched += 1

    # --- 2. add/refresh the 54 spreadsheet-only dreams as draft entries -------
    drafts = sorted(
        (_build_draft_entry(item) for item in SPREADSHEET_DRAFT_DREAMS),
        key=lambda e: (e["date"], e["title"].lower()),
    )
    # A draft that has since gained a user-supplied recovered excerpt is never
    # rebuilt as a spreadsheet draft; the recovery and its preserved draft win.
    recovered = {
        entry["record_id"]: entry
        for entry in entries
        if entry.get("content_status") in {"user_supplied_excerpt", "user_supplied_restored_text"}
    }
    drafts = [recovered.get(draft["record_id"], draft) for draft in drafts]
    draft_ids = {entry["record_id"] for entry in drafts}
    if len(draft_ids) != len(drafts):
        raise RuntimeError("Duplicate draft record_ids in SPREADSHEET_DRAFT_DREAMS")
    kept = [e for e in entries if e.get("record_id") not in draft_ids]
    dataset["entries"] = kept + drafts

    dataset["dataset_version"] = 4
    dataset["scope"] = SCOPE_V3 if "five-star annotations" in dataset.get("scope", "") else (
        dataset.get("scope", "").rstrip() + " " + SCOPE_V3
    )

    limitations = dataset.setdefault("limitations", [])
    if not any("spreadsheet_events_draft" in str(line) for line in limitations):
        limitations.append(DRAFT_LIMITATION)

    dataset.setdefault("sources", {})["five_star_dreams_spreadsheet"] = {
        "title": "Five star dream's",
        "spreadsheet_id": SPREADSHEET_ID,
        "url": SPREADSHEET_URL,
        "sheets_analyzed": [
            "Events",
            "colors, feels, labels",
            "Overall, Theory",
            "calendar",
        ],
        "matched_entries_labeled_5_of_5": len(MATCHED_DREAMS),
        "matched_from_events_sheet": events_matched,
        "matched_from_calendar_sheet_post_april_2021": calendar_only_matched,
        "draft_entries_added_from_spreadsheet_events": len(drafts),
        "drafts_with_recovered_excerpts": sum(
            1 for entry in drafts if entry.get("content_status") == "user_supplied_excerpt"
        ),
        "drafts_with_recovered_restored_text": sum(
            1 for entry in drafts if entry.get("content_status") == "user_supplied_restored_text"
        ),
        "total_5_of_5_dreams_tracked": len(MATCHED_DREAMS) + len(drafts),
        "draft_entries": [
            {
                "record_id": entry["record_id"],
                "title": entry["title"],
                "date": entry["date"],
                "spreadsheet_label": entry["five_star_spreadsheet"]["spreadsheet_label"],
                "events_row": entry["five_star_spreadsheet"]["events_row"],
                "colors_feels_labels_row": entry["five_star_spreadsheet"]["colors_feels_labels_row"],
            }
            for entry in drafts
        ],
        "draft_content_policy": (
            "The 54 spreadsheet 5/5 dreams with no counterpart in the dataset were added as draft entries "
            "(content_status='spreadsheet_events_draft'). Their `content` is synthesised only from the "
            "spreadsheet: the Events outline, the colors/feels/labels notes, the Overall, Theory one-line "
            "summaries and rating-trend chart, and cell comments. No prose is invented beyond that. A "
            "draft that has since gained user-supplied restored text or an excerpt keeps that text "
            "and preserves the draft reconstruction in "
            "original_excerpt; it is not rebuilt as a draft."
        ),
        "unmatched_spreadsheet_dreams": len(drafts),
        "unmatched_reason_summary": (
            "The dataset covers dream_id 197621-213404 (2013 to ~June 2017 via machulsky61), "
            "10 Sept 2017 profile excerpts, 2021-01-22 to 2022-07-11 metadata rows (Wayback chunks 0-1), "
            "and 10 Mar-May 2023 profile excerpts. Dreams from Aug 2017 through Jan 21, 2021 (including "
            "'L' in July 2020) and after July 11, 2022 ('Futurama' in Sept 2022) fall outside that coverage "
            "window, so these entries originally relied on the spreadsheet; some have since received user-supplied text."
        ),
        "unmatched_rows": [
            {
                "record_id": entry["record_id"],
                "spreadsheet_label": entry["five_star_spreadsheet"]["spreadsheet_label"],
                "date": entry["date"],
                "reason": entry["five_star_spreadsheet"]["why_no_dataset_match"],
            }
            for entry in drafts
        ],
    }

    stats = {
        "matched": len(MATCHED_DREAMS),
        "from_events": events_matched,
        "from_calendar": calendar_only_matched,
        "drafts": len(drafts),
        "tracked": len(MATCHED_DREAMS) + len(drafts),
        "entries": len(dataset["entries"]),
    }
    return json.dumps(dataset, indent=2, ensure_ascii=False) + "\n", stats


def missing_labels(raw: str) -> list[str]:
    """record_ids that the spreadsheet says are 5/5 but the dataset has not marked."""
    dataset = json.loads(raw)
    by_rid = {e.get("record_id"): e for e in dataset["entries"]}
    missing = []
    for rid in MATCHED_DREAMS:
        entry = by_rid.get(rid)
        if entry is None or entry.get("rating") != "5/5" or "five_star_spreadsheet" not in entry:
            missing.append(rid)
    for item in SPREADSHEET_DRAFT_DREAMS:
        if item["record_id"] not in by_rid:
            missing.append(item["record_id"])
    return missing


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--dataset", type=Path, default=DATA_PATH,
                        help="dataset to read (default: %(default)s)")
    parser.add_argument("--output", type=Path,
                        help="write here instead of in place")
    parser.add_argument("--apply", action="store_true",
                        help="write the dataset; without this the run only reports")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if the dataset is missing the spreadsheet labels")
    args = parser.parse_args(argv)

    original = args.dataset.read_text(encoding="utf-8")

    if args.check:
        # Guard only what this script owns. Comparing the whole document would
        # report a false failure: entries added by later passes (direct
        # submissions, 4/5 stubs) live outside these constants.
        missing = missing_labels(original)
        if missing:
            print(f"Five-star spreadsheet labels missing for {len(missing)} records "
                  f"(e.g. {missing[0]}); run scripts/label_five_star_dreams.py --apply",
                  file=sys.stderr)
            return 1
        print("Five-star spreadsheet labels are applied.")
        return 0

    rendered, stats = apply_labels(original)
    summary = (
        f"label {stats['matched']} existing entries with rating='5/5' "
        f"({stats['from_events']} from Events sheet + {stats['from_calendar']} from calendar sheet) "
        f"and add {stats['drafts']} spreadsheet_events_draft entries "
        f"({stats['tracked']} spreadsheet 5/5 dreams tracked in total, "
        f"{stats['entries']} entries in the dataset)"
    )

    target = args.output or args.dataset
    if not args.apply:
        print(f"Dry run (nothing written): would {summary}.")
        print(f"Re-run with --apply to update {target}.")
        return 0

    target.write_text(rendered, encoding="utf-8")
    print(f"Updated {target}: {summary}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
