"""Check links, option coverage and expected outcomes in the draft menu reference."""

import json
import os
import re
from pathlib import Path
from urllib.parse import unquote

BASE = Path(os.environ["NEUROTHERAPY_SOURCE_DIR"]) if "NEUROTHERAPY_SOURCE_DIR" in os.environ else Path(__file__).resolve().parent
BANK = json.loads((BASE / "screening.json").read_text())
OPTIONS = set(BANK["options"])
QUESTIONS = {q["id"]: q for q in BANK["questions"]}
PRIORITY = BANK["precedence"]


def verify_links():
    for page in BASE.glob("*.md"):
        for link in re.findall(r'\]\((<[^>]+>|[^)\n]+)\)', page.read_text()):
            target = unquote(link.strip("<>").split("#", 1)[0])
            if target and not target.startswith(("https://", "http://")):
                assert (BASE / target).exists(), (page.name, target)
    for name, location in BANK["sources"].items():
        if not location.startswith("https://"):
            assert (BASE / location).exists(), (name, location)


def verify_coverage():
    assert len(QUESTIONS) == len(BANK["questions"])
    assert len(OPTIONS) == len(BANK["options"])
    cards = (BASE / "options.md").read_text()
    assert set(re.findall(r"Option ID `(\w+)`", cards)) == OPTIONS
    assert set(BANK["setting_by_option"]) == OPTIONS
    assert {o for group in BANK["interest_topics"].values() for o in group} == OPTIONS
    assert set(BANK["answer_handling"]) == set(BANK["responses"]) | {"missing", "conflicting"}
    assert set(BANK["action_meanings"]) == set(PRIORITY)
    assert set(BANK["model_scope"]) == set(BANK["default_model_by_option"]) <= OPTIONS
    for option, model in BANK["default_model_by_option"].items():
        assert model in BANK["model_scope"][option]
    for question in QUESTIONS.values():
        assert set(question["sources"]) <= BANK["sources"].keys()
        seen = set()
        for action, options in question["yes"].items():
            assert action in PRIORITY and set(options) <= OPTIONS
            assert not seen.intersection(options), question["id"]
            seen.update(options)
        assert seen and question["sources"] and question["basis"] and question["yes_next"]
        assert question.get("phase", "menu") in BANK["phases"]
        for option in seen:
            assert set(question.get("settings", [])) <= BANK["setting_by_option"][option].keys()
            assert set(question.get("models", [])) <= set(BANK["model_scope"].get(option, []))


def outcome(option, answers, setting="office", phase="menu", model=None):
    """Reference examples only. Answers apply to this option, including avoidance."""
    model = model or BANK["default_model_by_option"].get(option)
    actions = ["information_only"]
    if option in BANK["model_scope"] and model not in BANK["model_scope"][option]:
        actions.append("hold")
    for key, q in QUESTIONS.items():
        if "settings" in q and setting not in q["settings"]:
            continue
        if "models" in q and model not in q["models"]:
            continue
        if q.get("phase", "menu") == "before_use" and phase == "menu":
            continue
        for action, affected in q["yes"].items():
            if option not in affected:
                continue
            answer = answers.get(key)
            if answer == "yes":
                actions.append(action)
            elif answer != "no":
                actions.append("hold")
    if setting not in BANK["setting_by_option"][option]:
        actions.append("suppress")
    return min(actions, key=PRIORITY.index)


def verify_examples():
    negative = dict.fromkeys(QUESTIONS, "no")
    cases = [
        ("ave", "home", {"seizures": "yes"}, "hold"),
        ("ces", "home", {}, "suppress"),
        ("ces", "office", {"pacer": "yes"}, "suppress"),
        ("pulsetto", "home", {"pacer": "yes"}, "suppress"),
        ("heartmath", "office", {"pacer": "yes"}, "discuss"),
        ("ces", "office", {"ear_skin": "yes"}, "suppress"),
        ("ave", "office", {"ear_skin": "yes"}, "information_only"),
        ("tpbm", "office", {"cranial_hardware": "unsure"}, "hold"),
        ("tpbm", "office", {"cranial_hardware": "yes"}, "suppress"),
        ("tpbm", "office", {"photosensitizer": "skip"}, "hold"),
        ("inharmony", "office", {"clot": "yes"}, "hold"),
        ("pulsetto", "home", {"neck_metal": "yes"}, "suppress"),
        ("pulsetto", "home", {"minor": "yes"}, "suppress"),
        ("newmind", "office", {}, "information_only"),
        ("newmind", "home", {"home_setup": "yes"}, "hold"),
        ("newmind", "office", {"home_setup": "yes"}, "information_only"),
        ("myndlift", "home", {"training_reaction": "yes"}, "hold"),
        ("mendi", "office", {"forehead_skin": "yes"}, "suppress"),
        ("heartmath", "office", {"cardiac_implant_hrv": "yes"}, "discuss"),
        ("heartmath", "office", {"pacer": "yes", "faint": "yes"}, "hold"),
        ("heartmath", "office", {"uncontrolled_bp": "yes"}, "information_only"),
        ("ave", "office", {"ave_distress": "yes"}, "hold"),
        ("ave", "office", {"ave_low_pressure": "yes"}, "hold"),
        ("qeeg", "office", {"qeeg_diagnostic_goal": "yes"}, "hold"),
        ("qeeg", "office", {"qeeg_sleep": "skip"}, "information_only"),
        ("pulsetto", "home", {"other_stimulator": "yes"}, "suppress"),
        ("pulsetto", "home", {"uncontrolled_bp": "yes"}, "hold"),
        ("inharmony", "office", {"vibration": "yes"}, "hold"),
        ("tpbm", "office", {"metastasis": "yes"}, "suppress"),
        ("tpbm", "office", {"aneurysm_or_prior_bleed": "yes"}, "hold"),
        ("ces", "office", {"aneurysm_or_prior_bleed": "yes"}, "information_only"),
        ("ces", "home", {"pacer": "yes", "urgent_now": "yes"}, "urgent"),
    ]
    for option, setting, changes, expected in cases:
        assert outcome(option, negative | changes, setting) == expected, (option, changes)
    scoped_cases = [
        ("ces", {"delight_ces_restriction": "yes", "seizures": "yes"}, "menu", "premier", "hold"),
        ("ces", {"delight_ces_restriction": "yes", "seizures": "yes"}, "menu", "delight_pro", "suppress"),
        ("ces", {"delight_ces_restriction": "unsure"}, "menu", "delight_pro", "hold"),
        ("ces", {}, "menu", "unknown", "hold"),
        ("qeeg", {"qeeg_sleep": "yes"}, "before_use", None, "discuss"),
        ("qeeg", {"qeeg_sleep": "skip"}, "before_use", None, "hold"),
        ("ave", {"ave_impairment": "yes"}, "before_use", None, "suppress"),
        ("tpbm", {"helmet_equipment": "yes"}, "before_use", None, "suppress"),
    ]
    for option, changes, phase, model, expected in scoped_cases:
        assert outcome(option, negative | changes, phase=phase, model=model) == expected, (option, changes, phase, model)
    for option in OPTIONS:
        setting = next(iter(BANK["setting_by_option"][option]))
        assert outcome(option, negative, setting) == "information_only"
        assert outcome(option, {}, setting) == "hold"
    return len(cases) + len(scoped_cases) + 2 * len(OPTIONS)


if __name__ == "__main__":
    verify_links()
    verify_coverage()
    count = verify_examples()
    print(f"Checked {len(OPTIONS)} entries, {len(QUESTIONS)} questions, {count} routing examples and local links.")
