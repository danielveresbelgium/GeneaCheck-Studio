"""Core research policy. No changes to the project or its records."""
from dataclasses import dataclass
from datetime import date
from pathlib import Path
import json
import os
import tempfile
from .check import span

MODES = ("strict", "historical", "unrestricted")
STATES = ("deceased", "presumed_deceased", "potentially_living", "unknown")


@dataclass(frozen=True)
class Policy:
    mode: str = "strict"
    age: int = 120

    def __post_init__(self):
        if self.mode not in MODES or type(self.age) is not int or not 1 <= self.age <= 999:
            raise ValueError("Invalid privacy policy")

    def classify(self, n, today=None):
        today = today or date.today()
        deaths = n.all("DEAT")
        negative = any(e.value.strip().upper() == "N" for e in deaths)
        for e in deaths + n.all("BURI"):
            if negative or e.value.strip().upper() == "N":
                continue
            if e.tag == "BURI" and not (e.value.upper() == "Y" or e.val("DATE") or e.val("PLAC")):
                continue
            d = span(e.val("DATE"))
            if not d or d[0] <= today:
                return STATES[0]
        if negative:
            return STATES[2]
        if deaths:
            return STATES[3]
        dates = [d.value for e in n.kids if e.tag in ("BIRT", "BAPM", "CHR")
                 for d in e.all("DATE")]
        ranges = [span(s) for s in dates]
        if not ranges or any(not r or r[1] > today for r in ranges):
            return STATES[3]
        latest = max(r[1] for r in ranges)
        years = today.year - latest.year - ((today.month, today.day) < (latest.month, latest.day))
        return STATES[1 if years >= self.age else 2]

    def allows(self, n):
        return self.mode == MODES[2] or self.classify(n) in STATES[:1 + (self.mode == MODES[1])]


def location():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "GeneaCheck" / "privacy.json"


def load():
    try:
        data = json.loads(location().read_text("utf8"))
        return Policy(data["mode"], data["age"])
    except (OSError, ValueError, TypeError, KeyError):
        return Policy()


def save(policy):
    p = location()
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=p.parent, delete=False) as f:
        json.dump(vars(policy), f)
    os.replace(f.name, p)


def initialize(settings):
    # Only a first Studio launch with an empty profile qualifies.
    if not location().exists():
        settings.sync()
        try:
            if not settings.status().value:
                save(Policy("strict" if settings.allKeys() else "historical"))
        except OSError:
            pass


def effective(living=False, mode=None):
    saved = load()
    return Policy("unrestricted" if living else mode or saved.mode, saved.age)
