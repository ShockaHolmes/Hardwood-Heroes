#!/usr/bin/env python3
"""
HARDWOOD HEROES — Basketball Dynasty Simulator
================================================
- Custom league size & divisions
- Animated court with live play-by-play
- Draft, trades, free agency, release
- Multi-season careers with aging & retirement
- Career stats & records

Run:  python hardwood_heroes.py
"""

import random
import json
import os
import sys
import time
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Tuple, Any

# =====================================================================
# TERMINAL SETUP
# =====================================================================
if os.name == "nt":
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleMode(
            ctypes.windll.kernel32.GetStdHandle(-11), 7)
    except Exception:
        pass

COLORS = {
    "red":     "\033[38;5;196m",
    "orange":  "\033[38;5;208m",
    "yellow":  "\033[38;5;226m",
    "green":   "\033[38;5;46m",
    "teal":    "\033[38;5;44m",
    "blue":    "\033[38;5;33m",
    "purple":  "\033[38;5;129m",
    "pink":    "\033[38;5;213m",
    "gold":    "\033[38;5;220m",
    "silver":  "\033[38;5;247m",
    "crimson": "\033[38;5;124m",
    "navy":    "\033[38;5;21m",
    "lime":    "\033[38;5;82m",
    "cyan":    "\033[38;5;51m",
    "magenta": "\033[38;5;201m",
    "brown":   "\033[38;5;130m",
}
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
UL = "\033[4m"

SAVE_FILE = "hardwood_save.json"

def c(color_key: str, text: str) -> str:
    return f"{COLORS.get(color_key, '')}{text}{RESET}"

def clear():
    sys.stdout.write("\033[H\033[2J\033[3J")
    sys.stdout.flush()

def cursor_home():
    sys.stdout.write("\033[H\033[J")
    sys.stdout.flush()

def hide_cursor():
    sys.stdout.write("\033[?25l"); sys.stdout.flush()

def show_cursor():
    sys.stdout.write("\033[?25h"); sys.stdout.flush()

# =====================================================================
# NON-BLOCKING KEY INPUT (for mid-game "skip to sim" feature)
# =====================================================================
_input_state = {"old_attrs": None, "raw": False}

def setup_raw_input():
    """Put stdin in cbreak mode so we can poll keys without blocking."""
    if _input_state["raw"]:
        return
    if os.name == "nt":
        _input_state["raw"] = True
        return
    try:
        import termios, tty
        fd = sys.stdin.fileno()
        _input_state["old_attrs"] = termios.tcgetattr(fd)
        tty.setcbreak(fd)
        _input_state["raw"] = True
    except Exception:
        _input_state["raw"] = False

def restore_input():
    """Restore normal line-buffered input."""
    if not _input_state["raw"]:
        return
    if os.name != "nt":
        try:
            import termios
            fd = sys.stdin.fileno()
            if _input_state["old_attrs"]:
                termios.tcsetattr(fd, termios.TCSADRAIN, _input_state["old_attrs"])
        except Exception:
            pass
    _input_state["raw"] = False
    _input_state["old_attrs"] = None

def poll_key() -> Optional[str]:
    """Return a pending key press (1 char) or None. Non-blocking."""
    if os.name == "nt":
        try:
            import msvcrt
            if msvcrt.kbhit():
                ch = msvcrt.getch()
                try:
                    return ch.decode("utf-8", errors="ignore")
                except Exception:
                    return ""
        except Exception:
            pass
        return None
    try:
        import select
        dr, _, _ = select.select([sys.stdin], [], [], 0)
        if dr:
            return sys.stdin.read(1)
    except Exception:
        pass
    return None

def sleep_interruptible(total: float, skip_state: Optional[dict] = None,
                        skip_keys: Tuple[str, ...] = ("s", "q", " ")) -> bool:
    """Sleep for `total` seconds, checking for skip keys periodically.
    If a skip key is pressed and skip_state is provided, sets skip_state['skip']=True
    and returns True."""
    if total <= 0:
        return False
    slice_dur = 0.02
    slices = max(1, int(total / slice_dur))
    real_slice = total / slices
    for _ in range(slices):
        time.sleep(real_slice)
        k = poll_key()
        if k and k.lower() in skip_keys:
            if skip_state is not None:
                skip_state["skip"] = True
            return True
    return False

def header(text: str, color: str = "gold"):
    bar = "═" * 66
    print(c(color, f"\n{bar}"))
    print(c(color, f"{BOLD}  {text}{RESET}"))
    print(c(color, f"{bar}{RESET}"))

def subheader(text: str):
    print(f"\n{BOLD}{UL}{text}{RESET}")

def pause(msg: str = "Press Enter to continue..."):
    input(f"\n{DIM}{msg}{RESET}")

def prompt(msg: str) -> str:
    return input(f"{c('yellow', '>')} {msg}: ").strip()

def prompt_int(msg: str, lo: int, hi: int, default: Optional[int] = None) -> int:
    dstr = f" [{default}]" if default is not None else ""
    while True:
        raw = prompt(f"{msg}{dstr}")
        if not raw and default is not None:
            return default
        try:
            v = int(raw)
            if lo <= v <= hi:
                return v
            print(c("red", f"  Enter a number between {lo} and {hi}."))
        except ValueError:
            print(c("red", "  Enter a valid number."))

def yn(msg: str, default_yes: bool = True) -> bool:
    suffix = "(Y/n)" if default_yes else "(y/N)"
    raw = prompt(f"{msg} {suffix}").lower()
    if not raw:
        return default_yes
    return raw.startswith("y")

# =====================================================================
# NAME & TEAM DATA
# =====================================================================
FIRST_NAMES = [
    "Marcus","Jalen","DeAndre","Malik","Tyrese","Darius","Kareem","Jamal","Chris","Kevin",
    "Derek","Reggie","Tyler","Zach","Trae","Luka","Jordan","Anthony","James","LeBron",
    "Dwayne","Paul","Damian","Klay","Devin","Bradley","Kyrie","Russell","Stephen","Kawhi",
    "Giannis","Nikola","Joel","Bam","Pascal","Franz","Fred","Scottie","Dejounte","Desmond",
    "RJ","Cade","Paolo","Evan","Jaren","Bennedict","Keegan","Shai","Josh","Lu",
    "Isaiah","Jaylen","Jayson","Derrick","Mike","Kyle","Bogdan","Buddy","Harrison","Tobias",
    "Khris","Gordon","Terry","Julius","Andre","Deni","Cam","Isaac","Coby","Ayo",
    "Jonas","Ricky","Patrick","Justin","Caleb","Herb","Norman","Tari","Quentin","Saddiq",
    "Elijah","Xavier","Tristan","Amari","Zion","Trevon","Kendrick","Demarcus","Terrance","Marcus",
    "Dante","Damien","Vince","Carmelo","Blake","Shawn","Spencer","Grayson","Nikola","Donovan",
    "Bruce","Austin","Jabari","Jerami","Kentavious","Rudy","Thaddeus","Montrezl","Dillon","Bobby"
]

LAST_NAMES = [
    "Johnson","Williams","Brown","Jones","Davis","Miller","Wilson","Moore","Taylor","Anderson",
    "Thomas","Jackson","White","Harris","Martin","Thompson","Garcia","Robinson","Clark","Lewis",
    "Walker","Allen","Young","King","Wright","Scott","Green","Baker","Hill","Carter",
    "Phillips","Evans","Parker","Edwards","Collins","Stewart","Morris","Murphy","Rogers","Cook",
    "Bailey","Cooper","Richardson","Howard","Ward","Cox","Diaz","Reed","Bell","Foster",
    "Powell","Bryant","Russell","Griffin","Hayes","Myers","Ford","Hamilton","Graham","Sullivan",
    "Wallace","Woods","Cole","West","Holmes","Patterson","Perry","Butler","Barnes","Coleman",
    "Jenkins","Simmons","Ramsey","Blackwell","Sanders","Fletcher","Henderson","Porter","Booker","Ellis",
    "Hardaway","Beasley","Irving","Durant","Curry","Westbrook","Leonard","Antetokounmpo","Jokic","Embiid",
    "Mitchell","Edwards","Towns","Lillard","Morant","Booker","Beal","Brunson","Haliburton","Markkanen"
]

TEAM_NAMES = [
    ("Boston", "Blazers"), ("Miami", "Hurricanes"), ("Denver", "Avalanche"),
    ("Chicago", "Thunder"), ("Phoenix", "Flames"), ("Dallas", "Wranglers"),
    ("Seattle", "Storm"), ("Atlanta", "Falcons"), ("Portland", "Pioneers"),
    ("Detroit", "Steel"), ("Houston", "Rockets"), ("Memphis", "Grizzlies"),
    ("New York", "Knights"), ("Brooklyn", "Waves"), ("Philadelphia", "Founders"),
    ("Toronto", "Raptors"), ("Cleveland", "Guardians"), ("Milwaukee", "Brewers"),
    ("Minnesota", "Timberwolves"), ("Oklahoma City", "Tornados"),
    ("San Antonio", "Cavaliers"), ("New Orleans", "Pelicans"), ("Orlando", "Magic"),
    ("Charlotte", "Hornets"), ("Washington", "Monuments"), ("Indianapolis", "Pacers"),
    ("Sacramento", "Kings"), ("Las Vegas", "Aces"), ("Vancouver", "Wolves"),
    ("Montreal", "Mounties"),
]

POSITIONS = ["PG", "SG", "SF", "PF", "C"]
MIN_ROSTER = 8
MAX_ROSTER = 12
POSSESSIONS_PER_GAME = 95

# =====================================================================
# DATA CLASSES
# =====================================================================
@dataclass
class SeasonStats:
    season: int = 0
    team: str = ""
    age: int = 0
    gp: int = 0
    pts: int = 0
    reb: int = 0
    ast: int = 0
    stl: int = 0
    blk: int = 0
    fgm: int = 0
    fga: int = 0
    tpm: int = 0
    tpa: int = 0
    ftm: int = 0
    fta: int = 0
    champion: bool = False
    mvp: bool = False
    roy: bool = False
    dpoy: bool = False
    sixth_man: bool = False
    mip: bool = False
    all_league: bool = False
    all_rookie: bool = False
    games_missed: int = 0  # from injuries

    @property
    def ppg(self): return self.pts / self.gp if self.gp else 0.0
    @property
    def rpg(self): return self.reb / self.gp if self.gp else 0.0
    @property
    def apg(self): return self.ast / self.gp if self.gp else 0.0
    @property
    def fg_pct(self): return (self.fgm / self.fga * 100) if self.fga else 0.0
    @property
    def tp_pct(self): return (self.tpm / self.tpa * 100) if self.tpa else 0.0


@dataclass
class Player:
    id: int
    name: str
    position: str
    age: int
    # Skills (35-99)
    shooting: int
    three_point: int
    passing: int
    rebounding: int
    defense: int
    speed: int
    # Meta
    years_pro: int = 0
    retired: bool = False
    hof: bool = False
    jersey: int = 0  # jersey number (0-99)
    injured_games_left: int = 0  # if > 0, player is out
    injury_description: str = ""  # e.g., "Sprained ankle"
    prev_season_overall: int = 0  # for Most Improved Player detection
    is_rookie: bool = True  # True during first pro season
    # Current season stats
    current: SeasonStats = field(default_factory=SeasonStats)
    # History of past seasons (one entry per season)
    history: List[SeasonStats] = field(default_factory=list)
    # Career achievements
    championships: int = 0
    mvp_awards: int = 0
    roy_awards: int = 0
    dpoy_awards: int = 0
    sixth_man_awards: int = 0
    mip_awards: int = 0
    all_league_selections: int = 0

    @property
    def overall(self) -> int:
        w = {
            "PG": (0.15, 0.20, 0.25, 0.05, 0.15, 0.20),
            "SG": (0.20, 0.25, 0.15, 0.05, 0.15, 0.20),
            "SF": (0.20, 0.20, 0.15, 0.15, 0.15, 0.15),
            "PF": (0.20, 0.10, 0.10, 0.25, 0.20, 0.15),
            "C":  (0.20, 0.05, 0.10, 0.30, 0.25, 0.10),
        }[self.position]
        v = (self.shooting, self.three_point, self.passing,
             self.rebounding, self.defense, self.speed)
        return round(sum(a*b for a, b in zip(w, v)))

    @property
    def potential(self) -> int:
        """Rough future ceiling for young players."""
        if self.age >= 27:
            return self.overall
        boost = (27 - self.age) * 2
        return min(99, self.overall + boost)

    def career_totals(self) -> Dict[str, Any]:
        """Sum current + history."""
        all_seasons = self.history + [self.current]
        gp = sum(s.gp for s in all_seasons)
        pts = sum(s.pts for s in all_seasons)
        reb = sum(s.reb for s in all_seasons)
        ast = sum(s.ast for s in all_seasons)
        stl = sum(s.stl for s in all_seasons)
        blk = sum(s.blk for s in all_seasons)
        fgm = sum(s.fgm for s in all_seasons)
        fga = sum(s.fga for s in all_seasons)
        tpm = sum(s.tpm for s in all_seasons)
        tpa = sum(s.tpa for s in all_seasons)
        return {
            "gp": gp, "pts": pts, "reb": reb, "ast": ast, "stl": stl, "blk": blk,
            "fgm": fgm, "fga": fga, "tpm": tpm, "tpa": tpa,
            "ppg": pts/gp if gp else 0, "rpg": reb/gp if gp else 0,
            "apg": ast/gp if gp else 0,
            "fg_pct": fgm/fga*100 if fga else 0, "tp_pct": tpm/tpa*100 if tpa else 0,
            "champs": self.championships, "seasons": len(self.history) + (1 if self.current.gp > 0 else 0),
        }

    def to_dict(self):
        d = {
            "id": self.id, "name": self.name, "position": self.position, "age": self.age,
            "shooting": self.shooting, "three_point": self.three_point,
            "passing": self.passing, "rebounding": self.rebounding,
            "defense": self.defense, "speed": self.speed,
            "years_pro": self.years_pro, "retired": self.retired, "hof": self.hof,
            "jersey": self.jersey, "injured_games_left": self.injured_games_left,
            "injury_description": self.injury_description,
            "prev_season_overall": self.prev_season_overall,
            "is_rookie": self.is_rookie,
            "current": asdict(self.current),
            "history": [asdict(h) for h in self.history],
            "championships": self.championships, "mvp_awards": self.mvp_awards,
            "roy_awards": self.roy_awards, "dpoy_awards": self.dpoy_awards,
            "sixth_man_awards": self.sixth_man_awards, "mip_awards": self.mip_awards,
            "all_league_selections": self.all_league_selections,
        }
        return d

    @classmethod
    def from_dict(cls, d):
        cur = SeasonStats(**d["current"]) if d.get("current") else SeasonStats()
        hist = [SeasonStats(**h) for h in d.get("history", [])]
        return cls(
            id=d["id"], name=d["name"], position=d["position"], age=d["age"],
            shooting=d["shooting"], three_point=d["three_point"],
            passing=d["passing"], rebounding=d["rebounding"],
            defense=d["defense"], speed=d["speed"],
            years_pro=d.get("years_pro", 0), retired=d.get("retired", False),
            hof=d.get("hof", False),
            jersey=d.get("jersey", 0),
            injured_games_left=d.get("injured_games_left", 0),
            injury_description=d.get("injury_description", ""),
            prev_season_overall=d.get("prev_season_overall", 0),
            is_rookie=d.get("is_rookie", False),
            current=cur, history=hist,
            championships=d.get("championships", 0),
            mvp_awards=d.get("mvp_awards", 0),
            roy_awards=d.get("roy_awards", 0),
            dpoy_awards=d.get("dpoy_awards", 0),
            sixth_man_awards=d.get("sixth_man_awards", 0),
            mip_awards=d.get("mip_awards", 0),
            all_league_selections=d.get("all_league_selections", 0),
        )


@dataclass
class Team:
    id: int
    name: str
    city: str
    color: str
    division_id: int = 0
    roster: List[Player] = field(default_factory=list)
    wins: int = 0
    losses: int = 0
    points_for: int = 0
    points_against: int = 0
    is_user: bool = False
    # Historical record
    championships: int = 0
    playoff_appearances: int = 0
    all_time_wins: int = 0
    all_time_losses: int = 0
    # ASCII logo (list of lines)
    logo: List[str] = field(default_factory=list)

    @property
    def full_name(self) -> str: return f"{self.city} {self.name}"
    @property
    def win_pct(self) -> float:
        t = self.wins + self.losses
        return self.wins / t if t else 0.0

    @property
    def overall(self) -> int:
        if not self.roster:
            return 0
        sr = sorted(self.roster, key=lambda p: p.overall, reverse=True)
        starters = sr[:5]
        bench = sr[5:]
        s = sum(p.overall for p in starters) / len(starters)
        b = sum(p.overall for p in bench) / len(bench) if bench else 0
        return round(s * 0.75 + b * 0.25)

    def colored(self) -> str:
        return f"{COLORS.get(self.color, '')}{BOLD}{self.full_name}{RESET}"

    def short_colored(self) -> str:
        return f"{COLORS.get(self.color, '')}{BOLD}{self.name}{RESET}"

    def get_logo(self) -> List[str]:
        """Return logo lines — custom or auto-generated."""
        if self.logo:
            return self.logo
        abbr = self.abbr()
        return [
            "╔═══════╗",
            f"║  {abbr}  ║",
            "║   ★   ║",
            "╚═══════╝",
        ]

    def abbr(self) -> str:
        """Short 3-letter abbreviation for the team."""
        city_words = self.city.split()
        name_word = self.name.split()[0] if self.name else ""
        if len(city_words) == 1:
            city = city_words[0]
            # Single-word city: use up to 3 chars; fill from team name if short
            if len(city) >= 3:
                a = city[:3]
            else:
                a = city + name_word[:3 - len(city)]
        else:
            # Multi-word city: first letter of each word, pad with team name
            a = "".join(w[:1] for w in city_words[:3])
            if len(a) < 3:
                a = a + name_word[:3 - len(a)]
        return a.upper().ljust(3)[:3]

    def print_logo(self, indent: str = "  "):
        """Print the logo in team color."""
        for line in self.get_logo():
            print(f"{indent}{COLORS.get(self.color, '')}{BOLD}{line}{RESET}")

    def available_players(self) -> List[Player]:
        """Roster minus anyone currently injured."""
        return [p for p in self.roster if p.injured_games_left <= 0]

    def starters(self) -> List[Player]:
        """Best starting lineup from players currently healthy."""
        healthy = self.available_players()
        # If we don't have enough healthy players, fall back to full roster
        pool = healthy if len(healthy) >= 5 else self.roster
        sr = sorted(pool, key=lambda p: p.overall, reverse=True)
        out: List[Player] = []
        filled = set()
        for p in sr:
            if p.position not in filled and len(out) < 5:
                out.append(p); filled.add(p.position)
        for p in sr:
            if p not in out and len(out) < 5:
                out.append(p)
        return out

    def position_needs(self) -> Dict[str, int]:
        counts = {pos: 0 for pos in POSITIONS}
        for p in self.roster:
            counts[p.position] += 1
        return counts

    def reset_season_record(self):
        self.all_time_wins += self.wins
        self.all_time_losses += self.losses
        self.wins = 0
        self.losses = 0
        self.points_for = 0
        self.points_against = 0

    def to_dict(self):
        return {
            "id": self.id, "name": self.name, "city": self.city, "color": self.color,
            "division_id": self.division_id,
            "roster": [p.to_dict() for p in self.roster],
            "wins": self.wins, "losses": self.losses,
            "points_for": self.points_for, "points_against": self.points_against,
            "is_user": self.is_user,
            "championships": self.championships,
            "playoff_appearances": self.playoff_appearances,
            "all_time_wins": self.all_time_wins,
            "all_time_losses": self.all_time_losses,
            "logo": self.logo,
        }

    @classmethod
    def from_dict(cls, d):
        roster = [Player.from_dict(p) for p in d.get("roster", [])]
        return cls(
            id=d["id"], name=d["name"], city=d["city"], color=d["color"],
            division_id=d.get("division_id", 0), roster=roster,
            wins=d.get("wins", 0), losses=d.get("losses", 0),
            points_for=d.get("points_for", 0),
            points_against=d.get("points_against", 0),
            is_user=d.get("is_user", False),
            championships=d.get("championships", 0),
            playoff_appearances=d.get("playoff_appearances", 0),
            all_time_wins=d.get("all_time_wins", 0),
            all_time_losses=d.get("all_time_losses", 0),
            logo=d.get("logo", []),
        )


@dataclass
class GameResult:
    week: int
    home_idx: int
    away_idx: int
    home_score: int = 0
    away_score: int = 0
    played: bool = False
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d): return cls(**d)


@dataclass
class Division:
    id: int
    name: str
    team_ids: List[int] = field(default_factory=list)

    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d): return cls(**d)


@dataclass
class HallOfFameEntry:
    name: str
    position: str
    seasons: int
    ppg: float
    rpg: float
    apg: float
    championships: int
    mvp_awards: int
    career_points: int
    retired_season: int
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls, d): return cls(**d)


@dataclass
class League:
    teams: List[Team]
    divisions: List[Division] = field(default_factory=list)
    schedule: List[GameResult] = field(default_factory=list)
    free_agents: List[Player] = field(default_factory=list)
    current_season: int = 1
    current_week: int = 1
    season_complete: bool = False
    user_idx: int = 0
    next_player_id: int = 1000
    champion_idx: Optional[int] = None
    hall_of_fame: List[HallOfFameEntry] = field(default_factory=list)
    training_used_this_week: bool = False

    def user_team(self) -> Team:
        return self.teams[self.user_idx]

    def total_weeks(self) -> int:
        return max((g.week for g in self.schedule), default=0)

    def team_division(self, team: Team) -> Optional[Division]:
        for d in self.divisions:
            if team.id in d.team_ids:
                return d
        return None

    def next_id(self) -> int:
        self.next_player_id += 1
        return self.next_player_id

# =====================================================================
# PLAYER GENERATION
# =====================================================================
def assign_jersey(player: Player, team: Optional[Team] = None) -> int:
    """Pick a jersey number 0-99, unique per team if team given."""
    if team is None:
        return random.randint(0, 99)
    used = {p.jersey for p in team.roster if p is not player}
    candidates = [n for n in range(0, 100) if n not in used]
    if not candidates:
        return random.randint(0, 99)
    # Bias toward classic/single-digit numbers slightly
    weights = [3 if n < 10 else (2 if n < 35 else 1) for n in candidates]
    return random.choices(candidates, weights=weights, k=1)[0]


def ensure_unique_jerseys(team: Team):
    """Make sure every player on the team has a unique jersey number."""
    used = set()
    for p in team.roster:
        if p.jersey in used or p.jersey is None:
            p.jersey = assign_jersey(p, team)
        used.add(p.jersey)


def gen_player(league: "League", min_age: int = 19, max_age: int = 35) -> Player:
    position = random.choice(POSITIONS)
    tier = random.choices(["star", "starter", "role", "bench"],
                          weights=[8, 22, 40, 30])[0]
    ranges = {
        "star":    (78, 95),
        "starter": (68, 82),
        "role":    (58, 72),
        "bench":   (48, 65),
    }[tier]

    def roll(boost=0):
        lo, hi = ranges
        return max(35, min(99, random.randint(lo, hi) + boost))

    shooting = roll()
    three_point = roll(-5 if position in ("C", "PF") else 0)
    passing = roll(8 if position == "PG" else -3 if position == "C" else 0)
    rebounding = roll(12 if position == "C" else 5 if position == "PF" else -5)
    defense = roll(5 if position in ("C", "PF") else 0)
    speed = roll(8 if position == "PG" else 5 if position == "SG" else -5 if position == "C" else 0)

    name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
    age = random.randint(min_age, max_age)
    p = Player(
        id=league.next_id(), name=name, position=position, age=age,
        shooting=shooting, three_point=three_point, passing=passing,
        rebounding=rebounding, defense=defense, speed=speed,
        years_pro=max(0, age - 19),
        is_rookie=False,
    )
    p.jersey = random.randint(0, 99)
    return p


def gen_rookie(league: "League") -> Player:
    """Young player aged 19-22 with room to grow.
    Small chance of generational talent; small chance of sleeper."""
    position = random.choice(POSITIONS)
    # 4% chance of generational prospect (huge ceiling, maybe even starts elite)
    # 8% chance of "hyped" (top of normal range, high)
    # 20% prospect / 30% solid / 25% mid / 13% fringe
    tier = random.choices(
        ["generational", "hyped", "prospect", "solid", "mid", "fringe"],
        weights=[4, 8, 20, 30, 25, 13],
    )[0]
    ranges = {
        "generational": (82, 93),   # immediate star
        "hyped":        (75, 86),   # rising star
        "prospect":     (68, 82),
        "solid":        (60, 73),
        "mid":          (52, 66),
        "fringe":       (45, 58),
    }[tier]

    def roll(boost=0):
        lo, hi = ranges
        return max(35, min(95, random.randint(lo, hi) + boost))

    shooting = roll()
    three_point = roll(-5 if position in ("C", "PF") else 0)
    passing = roll(8 if position == "PG" else -3 if position == "C" else 0)
    rebounding = roll(10 if position == "C" else 5 if position == "PF" else -5)
    defense = roll(5 if position in ("C", "PF") else 0)
    speed = roll(8 if position == "PG" else 5 if position == "SG" else -5 if position == "C" else 0)

    # Generational rookies get an extra polish bump on their signature skill
    if tier == "generational":
        sig_stat = random.choice(["shooting", "three_point", "passing",
                                  "rebounding", "defense", "speed"])

    name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
    age = random.randint(19, 22)
    p = Player(
        id=league.next_id(), name=name, position=position, age=age,
        shooting=shooting, three_point=three_point, passing=passing,
        rebounding=rebounding, defense=defense, speed=speed,
        years_pro=0,
        is_rookie=True,
    )
    p.jersey = random.randint(0, 99)
    # Tag generational prospects so they can be flagged in draft view
    if tier == "generational":
        p._draft_tag = "GENERATIONAL"
    elif tier == "hyped":
        p._draft_tag = "HYPED"
    return p

# =====================================================================
# GAME SIMULATION
# =====================================================================
def simulate_possession_detailed(offense: Team, defense: Team, box,
                                  home_team: Optional[Team] = None) -> Dict[str, Any]:
    """Returns dict with: points, shooter, action, assister (optional), injury (optional).
    If home_team is given, that team gets a small shooting advantage."""
    off_players = offense.starters()
    def_players = defense.starters()

    weights = [(p.overall ** 2.2) for p in off_players]
    shooter = random.choices(off_players, weights=weights, k=1)[0]
    def_rating = sum(p.defense for p in def_players) / len(def_players)

    # Home court bonus: +3% shooting for home team
    home_bonus = 0.03 if (home_team is not None and offense is home_team) else 0.0

    # Injury check — very rare, roughly 1 in 400 possessions (so ~0.5 per game)
    injury_result = None
    if random.random() < 0.0025:
        all_court = off_players + def_players
        # Weight toward older players
        inj_weights = [max(1, (p.age - 22) * 2 + (100 - p.speed) / 10) for p in all_court]
        injured = random.choices(all_court, weights=inj_weights, k=1)[0]
        # Severity
        severity = random.choices(["minor", "moderate", "major"], weights=[55, 30, 15])[0]
        games_out = {"minor": random.randint(1, 3),
                     "moderate": random.randint(4, 10),
                     "major": random.randint(12, 25)}[severity]
        desc_pool = {
            "minor": ["Tweaked ankle", "Sore knee", "Hamstring tightness",
                      "Bruised hip", "Jammed finger"],
            "moderate": ["Sprained ankle", "Strained hamstring",
                          "Ankle sprain", "Wrist sprain", "Calf strain"],
            "major": ["Torn meniscus", "Stress fracture", "High ankle sprain",
                       "Broken hand", "Torn ligament"],
        }[severity]
        injured.injured_games_left = games_out
        injured.injury_description = random.choice(desc_pool)
        injury_result = {"player": injured, "severity": severity,
                         "games": games_out, "desc": injured.injury_description}

    # Turnover
    to_prob = 0.13 - (shooter.passing - 60) / 600
    to_prob = max(0.04, min(0.20, to_prob))
    if random.random() < to_prob:
        stealer = None
        if random.random() < 0.55:
            stealer = random.choices(def_players, weights=[p.defense for p in def_players])[0]
            box[stealer.id]["stl"] += 1
        return {"points": 0, "action": "turnover", "shooter": shooter,
                "stealer": stealer, "injury": injury_result}

    three_tendency = 0.22 + (shooter.three_point - 60) / 250
    if shooter.position in ("C", "PF"):
        three_tendency *= 0.5
    is_three = random.random() < three_tendency

    # Block
    blk_prob = 0.045 + (def_rating - 60) / 1500
    if random.random() < blk_prob and not is_three:
        blocker = random.choices(def_players, weights=[p.defense + p.rebounding for p in def_players])[0]
        box[blocker.id]["blk"] += 1
        box[shooter.id]["fga"] += 1
        reb_player = rebound(off_players, def_players, box, made=False)
        return {"points": 0, "action": "blocked", "shooter": shooter,
                "blocker": blocker, "rebounder": reb_player, "injury": injury_result}

    if is_three:
        skill = shooter.three_point
        box[shooter.id]["tpa"] += 1
        box[shooter.id]["fga"] += 1
        base_make = 0.34
        points = 3
    else:
        skill = shooter.shooting
        box[shooter.id]["fga"] += 1
        base_make = 0.50
        points = 2

    make_prob = base_make + (skill - 60) / 250 - (def_rating - 60) / 400 + home_bonus
    make_prob = max(0.20, min(0.72, make_prob))

    if random.random() < make_prob:
        box[shooter.id]["fgm"] += 1
        if is_three:
            box[shooter.id]["tpm"] += 1
        box[shooter.id]["pts"] += points

        # Assist
        assister = None
        if random.random() < 0.58:
            cands = [p for p in off_players if p is not shooter]
            if cands:
                assister = random.choices(cands, weights=[p.passing for p in cands])[0]
                box[assister.id]["ast"] += 1

        # And-one
        and_one_points = 0
        if random.random() < 0.07 and not is_three:
            box[shooter.id]["fta"] += 1
            ft_prob = 0.65 + (shooter.shooting - 60) / 300
            if random.random() < max(0.4, min(0.95, ft_prob)):
                box[shooter.id]["ftm"] += 1
                box[shooter.id]["pts"] += 1
                and_one_points = 1
        return {"points": points + and_one_points, "action": "three" if is_three else "score",
                "shooter": shooter, "assister": assister, "and_one": and_one_points > 0,
                "injury": injury_result}
    else:
        if random.random() < 0.10:
            shots = 3 if is_three else 2
            ft_made = 0
            for _ in range(shots):
                box[shooter.id]["fta"] += 1
                ft_prob = 0.65 + (shooter.shooting - 60) / 300
                if random.random() < max(0.4, min(0.95, ft_prob)):
                    box[shooter.id]["ftm"] += 1
                    box[shooter.id]["pts"] += 1
                    ft_made += 1
            return {"points": ft_made, "action": "foul_ft", "shooter": shooter,
                    "ft_attempts": shots, "injury": injury_result}
        reb_player = rebound(off_players, def_players, box, made=False)
        return {"points": 0, "action": "miss_three" if is_three else "miss",
                "shooter": shooter, "rebounder": reb_player, "injury": injury_result}


def rebound(off_players, def_players, box, made: bool):
    if made:
        return None
    off_weights = [p.rebounding * 0.55 for p in off_players]
    def_weights = [p.rebounding * 1.45 for p in def_players]
    all_p = off_players + def_players
    all_w = off_weights + def_weights
    reb = random.choices(all_p, weights=all_w)[0]
    box[reb.id]["reb"] += 1
    return reb


def empty_box_score(home: Team, away: Team):
    box = {}
    for p in home.roster + away.roster:
        box[p.id] = {"pts":0,"reb":0,"ast":0,"stl":0,"blk":0,
                     "fgm":0,"fga":0,"tpm":0,"tpa":0,"ftm":0,"fta":0}
    return box


def simulate_game_fast(home: Team, away: Team) -> Tuple[int, int, Dict]:
    """No animation, no display. Return (home_score, away_score, box).
    Applies home court advantage and rolls injury chances."""
    box = empty_box_score(home, away)
    home_score, away_score = 0, 0
    injuries: List[Dict] = []

    # Each team gets POSSESSIONS_PER_GAME possessions
    for _ in range(POSSESSIONS_PER_GAME):
        r = simulate_possession_detailed(home, away, box, home_team=home)
        home_score += r["points"]
        if r.get("injury"): injuries.append(r["injury"])
        r = simulate_possession_detailed(away, home, box, home_team=home)
        away_score += r["points"]
        if r.get("injury"): injuries.append(r["injury"])

    # OT
    ot = 0
    while home_score == away_score and ot < 3:
        ot += 1
        for _ in range(12):
            r = simulate_possession_detailed(home, away, box, home_team=home)
            home_score += r["points"]
            if r.get("injury"): injuries.append(r["injury"])
            r = simulate_possession_detailed(away, home, box, home_team=home)
            away_score += r["points"]
            if r.get("injury"): injuries.append(r["injury"])

    box["__injuries__"] = injuries
    return home_score, away_score, box

# =====================================================================
# ANIMATED COURT
# =====================================================================
COURT_WIDTH = 62
COURT_HEIGHT = 13

# On-court position markers (jersey-number style)
POS_MARKERS = {"PG": "1", "SG": "2", "SF": "3", "PF": "4", "C": "5"}

# Offense player positions when attacking the RIGHT basket (basket at x~58)
# Court mid_x=31, right_basket_x=3 from right edge
# Positions are typical NBA-style spacing in the half court
OFFENSE_RIGHT = {
    "PG": (40, 6),   # top of the key, middle
    "SG": (50, 3),   # right wing, upper
    "SF": (48, 9),   # right wing, lower
    "PF": (54, 4),   # right elbow / high post
    "C":  (54, 8),   # right block / low post
}
# Defense positions when defending the RIGHT basket
DEFENSE_RIGHT = {
    "PG": (38, 6),
    "SG": (48, 3),
    "SF": (46, 9),
    "PF": (52, 4),
    "C":  (52, 8),
}
# Mirror for attacking / defending the LEFT basket
OFFENSE_LEFT = {pos: (COURT_WIDTH - 1 - x, y) for pos, (x, y) in OFFENSE_RIGHT.items()}
DEFENSE_LEFT = {pos: (COURT_WIDTH - 1 - x, y) for pos, (x, y) in DEFENSE_RIGHT.items()}

HYPE_WORDS = {
    "three_make": ["BANG! 🔥", "DRAINS IT!", "FROM DOWNTOWN! 💦", "LETS IT FLY... GOOD!",
                   "WET! Nothing but net", "CORNER THREE! 💧", "PULLS UP... GOT IT!"],
    "two_make": ["Scores!", "Finishes at the rim!", "Layup is GOOD!", "Pull-up jumper... good!",
                 "Mid-range J... yes!", "Slams it home! 💥", "And the finish!"],
    "and_one": ["AND THE FOUL!", "THE AND-ONE! 💪", "THROUGH CONTACT!"],
    "three_miss": ["...iron.", "rattles out.", "no good.", "just short.", "clangs off."],
    "two_miss": ["missed the shot.", "can't get it to fall.", "off the rim.", "blocked by the glass."],
    "block": ["SWATTED!", "REJECTED! 🚫", "GETS ALL BALL!", "SENDS IT BACK!"],
    "steal": ["PICKED OFF! 🪝", "Steal!", "GREAT READ!", "Jumps the passing lane!"],
    "turnover": ["loses the handle.", "turns it over.", "travels.", "throws it away."],
    "drive": ["drives the lane", "attacks the paint", "blows past his man", "splits the defense"],
    "bring_up": ["brings it up the floor", "crosses half court", "pushes the pace", "sets up the offense"],
    "pass": ["swings it", "kicks it out", "finds", "dimes up", "hits"],
}


def _render_court(home: Team, away: Team, home_score: int, away_score: int,
                  quarter: int, q_time: str,
                  home_has_ball: bool, ball_x: int, ball_y: int,
                  play_log: List[str], quarters_line: List[List[int]],
                  ball_holder: Optional[Player] = None):
    """Draw one animation frame showing all 10 players on the floor."""
    cursor_home()

    # Scoreboard
    title_bar = "═" * (COURT_WIDTH + 8)
    print(c("gold", title_bar))
    left = f"  {home.colored()}  {c('yellow', str(home_score).rjust(3))}"
    right = f"{c('yellow', str(away_score).ljust(3))}  {away.colored()}  "
    spacing = (COURT_WIDTH + 8) - len(_strip_ansi(left)) - len(_strip_ansi(right))
    print(left + " " * max(1, spacing) + right)
    q_line = f"Q{quarter}   {q_time}"
    print(c("silver", q_line.center(COURT_WIDTH + 8)))
    print(c("gold", title_bar))

    # Quarter-by-quarter scoreboard
    qlbls = "      " + "".join(f" Q{i+1} " for i in range(len(quarters_line)))
    hline = (home.short_colored() + " ").ljust(25) + " ".join(
        f"{q[0]:>3}" for q in quarters_line)
    aline = (away.short_colored() + " ").ljust(25) + " ".join(
        f"{q[1]:>3}" for q in quarters_line)
    print(qlbls)
    print(hline)
    print(aline)

    # Lineup legend: position marker + last name, colored by team
    print()
    h_legend = f"  {c(home.color, BOLD + home.name[:14] + RESET)}: "
    h_legend += "  ".join(
        f"{c(home.color, POS_MARKERS[p.position])}·#{p.jersey:<2} {p.name.split()[-1][:8].upper()}"
        for p in sorted(home.starters(), key=lambda p: POSITIONS.index(p.position))
    )
    print(h_legend)
    a_legend = f"  {c(away.color, BOLD + away.name[:14] + RESET)}: "
    a_legend += "  ".join(
        f"{c(away.color, POS_MARKERS[p.position])}·#{p.jersey:<2} {p.name.split()[-1][:8].upper()}"
        for p in sorted(away.starters(), key=lambda p: POSITIONS.index(p.position))
    )
    print(a_legend)

    # Court
    print()
    grid = _build_court_grid(home, away, home_has_ball, ball_x, ball_y, ball_holder)
    for row_cells in grid:
        print("   " + _render_row(row_cells))

    # Direction of play
    if home_has_ball:
        arrow = c(home.color, f"  {home.name[:14]} ") + c("silver", "ATTACKING ") + \
                c("gold", "───────────►") + c("silver", " DEFENDING ") + \
                c(away.color, f"{away.name[:14]}")
    else:
        arrow = c(home.color, f"  {home.name[:14]} ") + c("silver", "DEFENDING ") + \
                c("gold", "◄───────────") + c("silver", " ATTACKING ") + \
                c(away.color, f"{away.name[:14]}")
    print(arrow)
    print(f"   {DIM}{COLORS['silver']}(Press S to switch to quick sim){RESET}")

    # Play log
    print()
    print(c("gold", "  PLAY LOG"))
    recent = play_log[-5:] if len(play_log) > 5 else play_log
    for line in recent:
        print(f"   {line}")
    for _ in range(5 - len(recent)):
        print("")


def _build_court_grid(home: Team, away: Team, home_has_ball: bool,
                      ball_x: int, ball_y: int, ball_holder: Optional[Player]):
    """Build 2D grid of (char, color) cells for the court.
    Layout (13 × 62): sidelines, baselines, paint/key boxes, 3-pt arcs,
    center circle, midcourt line, two rim hoops."""
    grid = [[(" ", None) for _ in range(COURT_WIDTH)] for _ in range(COURT_HEIGHT)]

    # Boundaries
    for x in range(COURT_WIDTH):
        grid[0][x] = ("═", "silver")
        grid[COURT_HEIGHT - 1][x] = ("═", "silver")
    for y in range(1, COURT_HEIGHT - 1):
        grid[y][0] = ("║", "silver")
        grid[y][COURT_WIDTH - 1] = ("║", "silver")
    grid[0][0] = ("╔", "silver")
    grid[0][COURT_WIDTH - 1] = ("╗", "silver")
    grid[COURT_HEIGHT - 1][0] = ("╚", "silver")
    grid[COURT_HEIGHT - 1][COURT_WIDTH - 1] = ("╝", "silver")

    mid_x = COURT_WIDTH // 2
    mid_y = COURT_HEIGHT // 2

    # Midcourt line
    for y in range(1, COURT_HEIGHT - 1):
        grid[y][mid_x] = ("┊", "silver")

    # Center circle (3 rows tall)
    grid[mid_y][mid_x] = ("◉", "gold")
    grid[mid_y - 1][mid_x - 1] = ("╭", "silver")
    grid[mid_y - 1][mid_x + 1] = ("╮", "silver")
    grid[mid_y + 1][mid_x - 1] = ("╰", "silver")
    grid[mid_y + 1][mid_x + 1] = ("╯", "silver")

    # LEFT SIDE — paint (key) box
    # Basket at x=2, paint extends x=2..8, y=mid_y-2..mid_y+2
    _draw_paint(grid, left_x=2, right_x=9, top_y=mid_y - 2, bot_y=mid_y + 2,
                color=home.color)
    # Free throw line arc (top of the key)
    grid[mid_y - 1][10] = (".", "silver")
    grid[mid_y][10] = (".", "silver")
    grid[mid_y + 1][10] = (".", "silver")
    # Left 3-point arc — dotted arc from (2, mid_y-5) curving to (16, mid_y) to (2, mid_y+5)
    _draw_left_arc(grid, basket_x=2, mid_y=mid_y, color="silver")

    # RIGHT SIDE — paint box (mirror)
    r_left = COURT_WIDTH - 10  # 52
    r_right = COURT_WIDTH - 3  # 59
    _draw_paint(grid, left_x=r_left, right_x=r_right, top_y=mid_y - 2,
                bot_y=mid_y + 2, color=away.color)
    # FT line for right side
    grid[mid_y - 1][r_left - 1] = (".", "silver")
    grid[mid_y][r_left - 1] = (".", "silver")
    grid[mid_y + 1][r_left - 1] = (".", "silver")
    # Right 3-point arc
    _draw_right_arc(grid, basket_x=COURT_WIDTH - 3, mid_y=mid_y, color="silver")

    # Baskets (both ends)
    # Backboard on line before basket
    grid[mid_y - 1][1] = ("┃", "silver")
    grid[mid_y][1] = ("┃", "silver")
    grid[mid_y + 1][1] = ("┃", "silver")
    grid[mid_y][2] = ("◯", "gold")  # left rim

    grid[mid_y - 1][COURT_WIDTH - 2] = ("┃", "silver")
    grid[mid_y][COURT_WIDTH - 2] = ("┃", "silver")
    grid[mid_y + 1][COURT_WIDTH - 2] = ("┃", "silver")
    grid[mid_y][COURT_WIDTH - 3] = ("◯", "gold")  # right rim

    # Determine offensive/defensive layouts
    if home_has_ball:
        off_team, def_team = home, away
        off_layout, def_layout = OFFENSE_RIGHT, DEFENSE_RIGHT
    else:
        off_team, def_team = away, home
        off_layout, def_layout = OFFENSE_LEFT, DEFENSE_LEFT

    # Place defenders first so offense overlays if collision
    for p in def_team.starters():
        if p.position in def_layout:
            x, y = def_layout[p.position]
            if 0 <= x < COURT_WIDTH and 0 <= y < COURT_HEIGHT:
                grid[y][x] = (POS_MARKERS[p.position], def_team.color)
    for p in off_team.starters():
        if p.position in off_layout:
            x, y = off_layout[p.position]
            if 0 <= x < COURT_WIDTH and 0 <= y < COURT_HEIGHT:
                grid[y][x] = (POS_MARKERS[p.position], off_team.color)

    # Ball (overwrites whatever's there, but keeps it visible)
    if 0 <= ball_x < COURT_WIDTH and 0 <= ball_y < COURT_HEIGHT:
        grid[ball_y][ball_x] = ("●", "yellow")

    return grid


def _draw_paint(grid, left_x, right_x, top_y, bot_y, color):
    """Draw a paint/key rectangle with tinted floor."""
    # Only draw on empty cells (don't overwrite sidelines)
    for y in range(top_y, bot_y + 1):
        for x in range(left_x, right_x + 1):
            if 0 <= x < COURT_WIDTH and 0 <= y < COURT_HEIGHT:
                cur_char, cur_color = grid[y][x]
                if cur_char == " ":
                    # Light shading — use ░ for paint area
                    grid[y][x] = ("░", color)
    # Paint border
    for x in range(left_x, right_x + 1):
        if grid[top_y][x][0] == "░":
            grid[top_y][x] = ("╌", "silver")
        if grid[bot_y][x][0] == "░":
            grid[bot_y][x] = ("╌", "silver")


def _draw_left_arc(grid, basket_x, mid_y, color):
    """Draw dotted 3-pt arc for the left basket."""
    # Arc points: from (2, mid_y-5) sweeping out to (15, mid_y) back to (2, mid_y+5)
    arc_points = [
        (10, mid_y - 5), (14, mid_y - 3), (15, mid_y - 1),
        (15, mid_y), (15, mid_y + 1), (14, mid_y + 3),
        (10, mid_y + 5),
    ]
    for x, y in arc_points:
        if 0 <= x < COURT_WIDTH and 0 <= y < COURT_HEIGHT:
            if grid[y][x][0] == " ":
                grid[y][x] = (".", color)


def _draw_right_arc(grid, basket_x, mid_y, color):
    """Draw dotted 3-pt arc for the right basket."""
    arc_points = [
        (basket_x - 8, mid_y - 5), (basket_x - 12, mid_y - 3),
        (basket_x - 13, mid_y - 1), (basket_x - 13, mid_y),
        (basket_x - 13, mid_y + 1), (basket_x - 12, mid_y + 3),
        (basket_x - 8, mid_y + 5),
    ]
    for x, y in arc_points:
        if 0 <= x < COURT_WIDTH and 0 <= y < COURT_HEIGHT:
            if grid[y][x][0] == " ":
                grid[y][x] = (".", color)


def _render_row(row_cells) -> str:
    """Convert a row of (char, color) tuples to a colored string."""
    out = ""
    cur_color = None
    for ch, color in row_cells:
        if color != cur_color:
            if cur_color is not None:
                out += RESET
            if color:
                out += COLORS.get(color, "") + BOLD
            cur_color = color
        out += ch
    if cur_color is not None:
        out += RESET
    return out


def _strip_ansi(s: str) -> str:
    import re
    return re.sub(r"\033\[[0-9;]*m", "", s)


def simulate_game_animated(home: Team, away: Team, speed: str = "medium") -> Tuple[int, int, Dict]:
    """Animated game. speed: 'fast', 'medium', 'slow', 'quick' (no animation).
    Press S/Q/Space during game to skip the rest to fast-sim."""
    if speed == "quick":
        return simulate_game_fast(home, away)

    frame_delay = {"fast": 0.04, "medium": 0.08, "slow": 0.16}.get(speed, 0.08)
    possession_frames = {"fast": 3, "medium": 4, "slow": 6}.get(speed, 4)

    box = empty_box_score(home, away)
    home_score, away_score = 0, 0
    play_log: List[str] = []
    quarters_line: List[List[int]] = [[0,0],[0,0],[0,0],[0,0]]
    skip_state = {"skip": False}

    clear()
    hide_cursor()
    setup_raw_input()

    try:
        for q in range(4):
            possessions_in_q = POSSESSIONS_PER_GAME // 4
            time_per_poss = 12 * 60 / POSSESSIONS_PER_GAME
            for pi in range(possessions_in_q):
                sec_left = 12 * 60 - int((pi + 1) * time_per_poss)
                if sec_left < 0: sec_left = 0
                q_time = f"{sec_left // 60:02d}:{sec_left % 60:02d}"

                # Home possession
                h_result = simulate_possession_detailed(home, away, box, home_team=home)
                home_score += h_result["points"]
                quarters_line[q][0] += h_result["points"]
                if not skip_state["skip"]:
                    _animate_possession(home, away, h_result, box,
                                        home_score, away_score,
                                        q + 1, q_time, play_log, quarters_line,
                                        frame_delay, possession_frames,
                                        home_has_ball=True, skip_state=skip_state)

                # Away possession
                a_result = simulate_possession_detailed(away, home, box, home_team=home)
                away_score += a_result["points"]
                quarters_line[q][1] += a_result["points"]
                if not skip_state["skip"]:
                    _animate_possession(home, away, a_result, box,
                                        home_score, away_score,
                                        q + 1, q_time, play_log, quarters_line,
                                        frame_delay, possession_frames,
                                        home_has_ball=False, skip_state=skip_state)

                # If skip got triggered this possession, announce and continue quickly
                if skip_state["skip"] and not skip_state.get("announced"):
                    skip_state["announced"] = True
                    clear()
                    print()
                    print(c("gold", "  ⏩  SWITCHED TO QUICK SIM MODE  ⏩"))
                    print(c("silver", "  Simulating the rest of the game..."))
                    print()
                    time.sleep(0.6)

            # End of quarter
            play_log.append(c("orange", f"━━━ End of Q{q+1}: "
                             f"{home.name} {home_score} — {away.name} {away_score} ━━━"))
            if not skip_state["skip"]:
                _render_court(home, away, home_score, away_score, q + 1, "00:00",
                              True, COURT_WIDTH // 2, COURT_HEIGHT // 2,
                              play_log, quarters_line)
                sleep_interruptible(frame_delay * 8, skip_state)

        # OT
        ot_count = 0
        while home_score == away_score and ot_count < 3:
            ot_count += 1
            play_log.append(c("orange", f"━━━ OVERTIME #{ot_count}! ━━━"))
            for _ in range(12):
                h_result = simulate_possession_detailed(home, away, box, home_team=home)
                home_score += h_result["points"]
                if not skip_state["skip"]:
                    _animate_possession(home, away, h_result, box,
                                        home_score, away_score,
                                        4 + ot_count, "OT", play_log, quarters_line,
                                        frame_delay, possession_frames,
                                        home_has_ball=True, skip_state=skip_state)
                a_result = simulate_possession_detailed(away, home, box, home_team=home)
                away_score += a_result["points"]
                if not skip_state["skip"]:
                    _animate_possession(home, away, a_result, box,
                                        home_score, away_score,
                                        4 + ot_count, "OT", play_log, quarters_line,
                                        frame_delay, possession_frames,
                                        home_has_ball=False, skip_state=skip_state)

        # Final
        winner = home if home_score > away_score else away
        play_log.append(c("gold", f"🏆 FINAL: {winner.name} win! "
                                   f"{home.name} {home_score} — {away.name} {away_score}"))
        if not skip_state["skip"]:
            _render_court(home, away, home_score, away_score, 4, "FINAL",
                          True, COURT_WIDTH // 2, COURT_HEIGHT // 2,
                          play_log, quarters_line)
            time.sleep(1.0)
    finally:
        restore_input()
        show_cursor()

    return home_score, away_score, box


def _animate_possession(home: Team, away: Team, result: Dict, box,
                        home_score: int, away_score: int,
                        quarter: int, q_time: str,
                        play_log: List[str], quarters_line: List[List[int]],
                        frame_delay: float, num_frames: int,
                        home_has_ball: bool,
                        skip_state: Optional[dict] = None):
    # Which layout to pull from
    if home_has_ball:
        off_layout = OFFENSE_RIGHT
        basket_x = COURT_WIDTH - 3
    else:
        off_layout = OFFENSE_LEFT
        basket_x = 2
    basket_y = COURT_HEIGHT // 2
    mid_x = COURT_WIDTH // 2
    mid_y = COURT_HEIGHT // 2

    shooter = result["shooter"]
    action = result["action"]
    off_color = home.color if home_has_ball else away.color
    def_color = away.color if home_has_ball else home.color

    # PG's position (ball handler brings it up to here)
    pg_pos = off_layout.get("PG", (mid_x, mid_y))
    # Shooter's spot (where the shot is actually taken)
    shooter_pos = off_layout.get(shooter.position, pg_pos)
    # Three-point shots show the ball a bit further from basket
    if action in ("three", "miss_three"):
        if shooter.position in ("PG", "SG", "SF"):
            shooter_pos = (shooter_pos[0] - 1 if home_has_ball else shooter_pos[0] + 1,
                           shooter_pos[1])

    verb_bring = random.choice(HYPE_WORDS["bring_up"])
    play_log.append(f"{c(off_color, shooter.name)} {verb_bring}")

    # Frame 1-N: ball moves from midcourt toward the PG, then to the shooter
    # Path waypoints: mid -> PG -> shooter
    waypoints = [(mid_x, mid_y), pg_pos, shooter_pos]
    steps_per_leg = max(1, num_frames // 2)
    for leg in range(len(waypoints) - 1):
        sx, sy = waypoints[leg]
        ex, ey = waypoints[leg + 1]
        for i in range(steps_per_leg):
            t = (i + 1) / steps_per_leg
            bx = int(sx + (ex - sx) * t)
            by = int(sy + (ey - sy) * t)
            _render_court(home, away, home_score, away_score, quarter, q_time,
                          home_has_ball, bx, by, play_log, quarters_line)
            sleep_interruptible(frame_delay, skip_state)
            if skip_state and skip_state.get("skip"):
                return

    # Build commentary lines for the action
    if action == "score":
        phrase = random.choice(HYPE_WORDS["two_make"])
        if result.get("assister"):
            play_log.append(f"  ▸ {c(off_color, result['assister'].name)} "
                            f"{random.choice(HYPE_WORDS['pass'])} "
                            f"{c(off_color, shooter.name)}")
        play_log.append(f"  ▸ {c('green', phrase)} {c(off_color, shooter.name)} (+2)")
        if result.get("and_one"):
            play_log.append(f"  ▸ {c('orange', random.choice(HYPE_WORDS['and_one']))} (+1)")
    elif action == "three":
        phrase = random.choice(HYPE_WORDS["three_make"])
        if result.get("assister"):
            play_log.append(f"  ▸ {c(off_color, result['assister'].name)} kicks to "
                            f"{c(off_color, shooter.name)}")
        play_log.append(f"  ▸ {c('gold', phrase)} {c(off_color, shooter.name)} (+3)")
    elif action == "miss":
        phrase = random.choice(HYPE_WORDS["two_miss"])
        play_log.append(f"  ▸ {c(off_color, shooter.name)} {phrase}")
        if result.get("rebounder"):
            reb_on_off = (result["rebounder"] in home.roster) if home_has_ball \
                else (result["rebounder"] in away.roster)
            reb_color = off_color if reb_on_off else def_color
            play_log.append(f"  ▸ Rebound: {c(reb_color, result['rebounder'].name)}")
    elif action == "miss_three":
        phrase = random.choice(HYPE_WORDS["three_miss"])
        play_log.append(f"  ▸ {c(off_color, shooter.name)} from three... {phrase}")
        if result.get("rebounder"):
            reb_on_off = (result["rebounder"] in home.roster) if home_has_ball \
                else (result["rebounder"] in away.roster)
            reb_color = off_color if reb_on_off else def_color
            play_log.append(f"  ▸ Rebound: {c(reb_color, result['rebounder'].name)}")
    elif action == "blocked":
        phrase = random.choice(HYPE_WORDS["block"])
        blocker = result["blocker"]
        play_log.append(f"  ▸ {c('red', phrase)} by {c(def_color, blocker.name)}")
    elif action == "turnover":
        phrase = random.choice(HYPE_WORDS["turnover"])
        play_log.append(f"  ▸ {c(off_color, shooter.name)} {phrase}")
        if result.get("stealer"):
            sphrase = random.choice(HYPE_WORDS["steal"])
            play_log.append(f"  ▸ {c(def_color, result['stealer'].name)}: {c('red', sphrase)}")
    elif action == "foul_ft":
        fts = result.get("ft_attempts", 2)
        made = result["points"]
        play_log.append(f"  ▸ Fouled! {c(off_color, shooter.name)} goes to the line")
        play_log.append(f"  ▸ Makes {made} of {fts} free throws")

    # Result frame: ball shown at basket for makes, bouncing for misses/blocks
    if action in ("score", "three"):
        _render_court(home, away, home_score, away_score, quarter, q_time,
                      home_has_ball, basket_x, basket_y, play_log, quarters_line)
    elif action in ("miss", "miss_three"):
        bounce_x = basket_x - 2 if home_has_ball else basket_x + 2
        _render_court(home, away, home_score, away_score, quarter, q_time,
                      home_has_ball, bounce_x, basket_y + 1, play_log, quarters_line)
    elif action == "blocked":
        swat_x = basket_x - 6 if home_has_ball else basket_x + 6
        _render_court(home, away, home_score, away_score, quarter, q_time,
                      home_has_ball, swat_x, basket_y, play_log, quarters_line)
    elif action == "turnover":
        _render_court(home, away, home_score, away_score, quarter, q_time,
                      home_has_ball, mid_x - 3, mid_y, play_log, quarters_line)
    elif action == "foul_ft":
        ft_x = basket_x - 4 if home_has_ball else basket_x + 4
        _render_court(home, away, home_score, away_score, quarter, q_time,
                      home_has_ball, ft_x, basket_y, play_log, quarters_line)

    # Injury notification (dramatic pause)
    if result.get("injury"):
        inj = result["injury"]
        p = inj["player"]
        p_color = off_color if p in (home.roster if home_has_ball else away.roster) \
                  and home_has_ball == (p in home.roster) else def_color
        # Simpler color rule: home team players get home color, away gets away
        p_color = home.color if p in home.roster else away.color
        play_log.append(c("red", f"  ⚠️  INJURY: {c(p_color, p.name)} "
                                  f"— {inj['desc']} (out {inj['games']} games)"))
        _render_court(home, away, home_score, away_score, quarter, q_time,
                      home_has_ball, basket_x, basket_y, play_log, quarters_line)
        sleep_interruptible(frame_delay * 6, skip_state)

    sleep_interruptible(frame_delay * 3, skip_state)


def apply_box_score(team: Team, box, season_num: int):
    """Credit stats only to players who actually played (not injured).
    Injured players sit out and get games_missed incremented."""
    for p in team.roster:
        if p.injured_games_left > 0:
            # Sitting out this game
            p.injured_games_left -= 1
            if p.current.season != season_num:
                p.current.season = season_num
                p.current.team = team.full_name
                p.current.age = p.age
            p.current.games_missed += 1
            if p.injured_games_left == 0:
                p.injury_description = ""  # healed
            continue
        b = box.get(p.id)
        if b is None:
            continue
        p.current.season = season_num
        p.current.team = team.full_name
        p.current.age = p.age
        p.current.gp += 1
        p.current.pts += b["pts"]
        p.current.reb += b["reb"]
        p.current.ast += b["ast"]
        p.current.stl += b["stl"]
        p.current.blk += b["blk"]
        p.current.fgm += b["fgm"]; p.current.fga += b["fga"]
        p.current.tpm += b["tpm"]; p.current.tpa += b["tpa"]
        p.current.ftm += b["ftm"]; p.current.fta += b["fta"]


def play_game(league: League, game: GameResult, mode: str = "quick"):
    """mode: 'watch' (animated), 'sim' (no display, slight pause), 'quick' (instant)."""
    home = league.teams[game.home_idx]
    away = league.teams[game.away_idx]

    if mode == "watch":
        # Ask speed
        subheader("Choose viewing speed")
        print("   1) Fast")
        print("   2) Medium (recommended)")
        print("   3) Slow (enjoy every play)")
        sp_choice = prompt_int("Speed", 1, 3, default=2)
        speed = {1: "fast", 2: "medium", 3: "slow"}[sp_choice]
        hs, as_, box = simulate_game_animated(home, away, speed=speed)
    else:
        hs, as_, box = simulate_game_fast(home, away)

    game.home_score, game.away_score, game.played = hs, as_, True
    home.points_for += hs; home.points_against += as_
    away.points_for += as_; away.points_against += hs
    if hs > as_:
        home.wins += 1; away.losses += 1
    else:
        away.wins += 1; home.losses += 1

    apply_box_score(home, box, league.current_season)
    apply_box_score(away, box, league.current_season)

    if mode == "watch":
        _show_post_game_summary(home, away, hs, as_, box)

    return hs, as_, box


def _show_post_game_summary(home: Team, away: Team, hs: int, as_: int, box):
    header("POST-GAME", "gold")
    winner = home if hs > as_ else away
    loser = away if hs > as_ else home
    print(f"\n   {away.colored():<40}  {c('yellow', str(as_))}")
    print(f"   {home.colored():<40}  {c('yellow', str(hs))}")

    for t in (winner, loser):
        subheader(f"Box — {t.full_name}")
        print(f"  {'NAME':<22} {'PTS':>4} {'REB':>4} {'AST':>4} {'STL':>4} {'BLK':>4} {'FG':>6} {'3P':>6}")
        sorted_r = sorted(t.roster, key=lambda p: box[p.id]["pts"], reverse=True)
        for p in sorted_r:
            b = box[p.id]
            fg = f"{b['fgm']}/{b['fga']}"
            tp = f"{b['tpm']}/{b['tpa']}"
            print(f"  {p.name:<22} {b['pts']:>4} {b['reb']:>4} {b['ast']:>4} "
                  f"{b['stl']:>4} {b['blk']:>4} {fg:>6} {tp:>6}")
    pause()

# =====================================================================
# SCHEDULE
# =====================================================================
def generate_schedule(league: League) -> List[GameResult]:
    """Division-aware schedule. Pack games into weeks (1 game per team per week)."""
    n = len(league.teams)
    if n <= 6:
        games_div = 4
        games_non = 4
    elif n <= 10:
        games_div = 4
        games_non = 2
    elif n <= 16:
        games_div = 3
        games_non = 2
    else:
        games_div = 3
        games_non = 1

    games: List[Tuple[int, int]] = []
    team_divs = {t.id: league.team_division(t).id if league.team_division(t) else 0
                 for t in league.teams}

    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            ti, tj = league.teams[i], league.teams[j]
            same_div = team_divs[ti.id] == team_divs[tj.id]
            total = games_div if same_div else games_non
            home_games = total // 2 + (total % 2 if i < j else 0)
            for _ in range(home_games):
                games.append((i, j))  # i hosts j

    random.shuffle(games)

    # Pack into weeks
    schedule: List[GameResult] = []
    week = 1
    remaining = games[:]
    max_iter = 1000
    it = 0
    while remaining and it < max_iter:
        it += 1
        used = set()
        leftovers = []
        for g in remaining:
            if g[0] not in used and g[1] not in used:
                schedule.append(GameResult(week=week, home_idx=g[0], away_idx=g[1]))
                used.add(g[0]); used.add(g[1])
            else:
                leftovers.append(g)
        remaining = leftovers
        week += 1
    return schedule


# =====================================================================
# DRAFT
# =====================================================================
def run_expansion_draft(league: League):
    """First-year draft: fill each team's roster from scratch. Leftover players
    populate the free agent pool — roughly half as many FAs as drafted players."""
    header("EXPANSION DRAFT", "gold")
    print("  Generate a pool of prospects and build your roster!\n")

    n_teams = len(league.teams)
    picks_per_team = MIN_ROSTER
    drafted_total = n_teams * picks_per_team
    # 1.5x drafted total → leaves ~50% additional as free agents
    pool_size = int(drafted_total * 1.5)
    pool = [gen_player(league, min_age=19, max_age=33) for _ in range(pool_size)]
    pool.sort(key=lambda p: p.overall, reverse=True)
    print(c("silver",
            f"  Pool size: {pool_size} players  "
            f"({drafted_total} will be drafted, ~{pool_size - drafted_total} → Free Agents)\n"))

    # Worst-to-best is random in year 1
    order = list(range(n_teams))
    random.shuffle(order)
    user_pick_num = order.index(league.user_idx) + 1
    print(f"  Draft order (round 1):")
    for i, t_idx in enumerate(order, 1):
        t = league.teams[t_idx]
        marker = c("gold", " ← YOU") if t_idx == league.user_idx else ""
        print(f"    {i}. {t.colored()}{marker}")
    pause()

    # Snake draft
    for rnd in range(picks_per_team):
        draft_order = order if rnd % 2 == 0 else list(reversed(order))
        for pick_team_idx in draft_order:
            team = league.teams[pick_team_idx]
            if not pool:
                break
            if team.is_user:
                user_draft_pick(team, pool, rnd + 1, is_rookie_draft=False)
            else:
                ai_draft_pick(team, pool)

    # Leftover pool becomes free agents
    league.free_agents.extend(pool)

    # Make jersey numbers unique per team
    for t in league.teams:
        ensure_unique_jerseys(t)

    header("DRAFT COMPLETE", "gold")
    for t in league.teams:
        print(f"\n{t.colored()}  (OVR {t.overall})")
        for p in sorted(t.roster, key=lambda x: x.overall, reverse=True):
            star = "★" if p.overall >= 80 else " "
            print(f"  {star} {p.position:<2}  {p.name:<22} age {p.age}  OVR {p.overall}")
    print(c("green", f"\n  {len(league.free_agents)} undrafted players added to the "
                    "Free Agent pool."))
    pause()


def run_draft_lottery(league: League, non_playoff_idxs: List[int]) -> List[int]:
    """Return an order for the first N picks using weighted probabilities.
    Worst team has highest odds; best non-playoff team has lowest."""
    if not non_playoff_idxs:
        return []

    # Sort non-playoff teams worst-to-best by record
    non_playoff_idxs = sorted(
        non_playoff_idxs,
        key=lambda i: league.teams[i].win_pct
    )
    n = len(non_playoff_idxs)
    # Weighted odds: worst team gets ~25%, scales down
    weights_table = [25, 19, 15, 12, 10, 8, 6, 5, 4, 3, 2, 1.5, 1, 0.5, 0.3]
    weights = [weights_table[i] if i < len(weights_table) else 0.2
               for i in range(n)]

    # Drama: number of picks to lottery = up to 4, or all if fewer
    lottery_picks = min(4, n)

    header("🎲  DRAFT LOTTERY  🎲", "gold")
    print(c("silver", "\n  Non-playoff teams entered into the lottery.\n"))
    print(f"  {'TEAM':<32} {'RECORD':<10} {'ODDS':<6}")
    total_weight = sum(weights)
    for i, tidx in enumerate(non_playoff_idxs):
        t = league.teams[tidx]
        pct = weights[i] / total_weight * 100
        marker = c("gold", " ← YOU") if tidx == league.user_idx else ""
        print(f"  {t.colored():<42} {t.wins}-{t.losses:<5}  "
              f"{pct:>4.1f}%{marker}")
    print(c("silver", f"\n  Drawing for the top {lottery_picks} picks...\n"))
    time.sleep(1.2)

    # Run the weighted draws
    available = non_playoff_idxs[:]
    available_weights = weights[:]
    lottery_order: List[int] = []
    for pick_num in range(1, lottery_picks + 1):
        chosen = random.choices(available, weights=available_weights, k=1)[0]
        idx = available.index(chosen)
        available.pop(idx)
        available_weights.pop(idx)
        lottery_order.append(chosen)
        t = league.teams[chosen]
        time.sleep(0.7)
        print(c("gold", f"  🎯 PICK #{pick_num}: {t.colored()}"))
    # Remaining non-playoff teams go after lottery picks in reverse-record order
    lottery_order.extend(available)
    pause()
    return lottery_order


def run_rookie_draft(league: League):
    """Annual rookie draft with weighted lottery for non-playoff teams."""
    header(f"ROOKIE DRAFT — Season {league.current_season}", "gold")
    n_teams = len(league.teams)
    num_rounds = 2
    pool_size = n_teams * num_rounds + 8
    pool = [gen_rookie(league) for _ in range(pool_size)]
    pool.sort(key=lambda p: p.overall, reverse=True)

    # Build draft order. Season 1 has no records, so do random lottery.
    if league.current_season == 1:
        order = list(range(n_teams))
        random.shuffle(order)
    else:
        # Figure out which teams made the playoffs last year
        n_playoff = num_playoff_teams(league)
        by_record = sorted(league.teams,
                           key=lambda t: (t.win_pct, t.points_for - t.points_against),
                           reverse=True)
        playoff_teams = by_record[:n_playoff]
        non_playoff_teams = by_record[n_playoff:]

        non_playoff_idxs = [league.teams.index(t) for t in non_playoff_teams]
        playoff_idxs_sorted = sorted(
            [league.teams.index(t) for t in playoff_teams],
            key=lambda i: league.teams[i].win_pct
        )  # worst playoff team picks first among playoff teams

        lottery_order = run_draft_lottery(league, non_playoff_idxs)
        # Then playoff teams in reverse record order
        order = lottery_order + playoff_idxs_sorted

    user_pick_num = order.index(league.user_idx) + 1
    header(f"DRAFT ORDER — ROUND 1", "gold")
    print(f"\n  Your pick: {user_pick_num} of {n_teams}\n")
    for i, t_idx in enumerate(order, 1):
        t = league.teams[t_idx]
        marker = c("gold", " ← YOU") if t_idx == league.user_idx else ""
        rec = f"({t.wins}-{t.losses})" if league.current_season > 1 else ""
        tag = c("gold", " [LOTT]") if league.current_season > 1 and i <= min(4, n_teams) else ""
        print(f"    {i}. {t.colored()} {rec}{tag}{marker}")
    pause()

    for rnd in range(num_rounds):
        draft_order = order if rnd % 2 == 0 else list(reversed(order))
        for pick_team_idx in draft_order:
            team = league.teams[pick_team_idx]
            if not pool:
                break
            if len(team.roster) >= MAX_ROSTER:
                print(c("silver", f"  {team.full_name} passes (roster full)"))
                time.sleep(0.5)
                continue
            if team.is_user:
                user_draft_pick(team, pool, rnd + 1, is_rookie_draft=True)
            else:
                ai_draft_pick(team, pool)

    # Leftover rookies become free agents
    league.free_agents.extend(pool)

    # Make jersey numbers unique per team
    for t in league.teams:
        ensure_unique_jerseys(t)

    print(c("green", "\n  ✓ Draft complete. Leftover rookies added to free agency pool."))
    pause()


def ai_draft_pick(team: Team, pool: List[Player]):
    needs = team.position_needs()

    def score(p: Player) -> float:
        s = p.overall + (p.potential - p.overall) * 0.5
        count = needs.get(p.position, 0)
        if count == 0: s += 6
        elif count == 1: s += 3
        elif count >= 3: s -= 4
        return s
    pool.sort(key=score, reverse=True)
    pick = pool.pop(0)
    team.roster.append(pick)


def user_draft_pick(team: Team, pool: List[Player], round_num: int, is_rookie_draft: bool):
    clear()
    title = f"ROOKIE DRAFT" if is_rookie_draft else f"EXPANSION DRAFT"
    header(f"{title} — Round {round_num}", team.color)
    print(f"  Your roster ({len(team.roster)}/{MAX_ROSTER}):")
    if team.roster:
        for p in sorted(team.roster, key=lambda x: x.overall, reverse=True):
            print(f"    {p.position:<2}  {p.name:<22} age {p.age}  OVR {p.overall}")
    else:
        print(c("silver", "    (empty)"))

    pos_counts = team.position_needs()
    print(f"\n  Positions: " + "  ".join(
        f"{pos}:{pos_counts[pos]}" for pos in POSITIONS))

    subheader(f"Available {'Rookies' if is_rookie_draft else 'Players'} (top 15)")
    if is_rookie_draft:
        print(f"  {'#':<3} {'POS':<4} {'NAME':<22} {'AGE':<4} {'OVR':<4} {'POT':<4}  SHT 3PT PAS REB DEF SPD")
    else:
        print(f"  {'#':<3} {'POS':<4} {'NAME':<22} {'AGE':<4} {'OVR':<4}  SHT 3PT PAS REB DEF SPD")
    for i, p in enumerate(pool[:15], 1):
        star = c("gold", "★") if p.overall >= 82 else " "
        # Show generational/hyped tag
        tag = ""
        dt = getattr(p, "_draft_tag", None)
        if dt == "GENERATIONAL":
            tag = c("gold", " GEN")
        elif dt == "HYPED":
            tag = c("orange", " HYPE")
        if is_rookie_draft:
            print(f"  {i:<3} {p.position:<4} {p.name:<22} {p.age:<4} "
                  f"{star}{p.overall:<3} {p.potential:<3}  {p.shooting:>3} {p.three_point:>3} "
                  f"{p.passing:>3} {p.rebounding:>3} {p.defense:>3} {p.speed:>3}{tag}")
        else:
            print(f"  {i:<3} {p.position:<4} {p.name:<22} {p.age:<4} "
                  f"{star}{p.overall:<3}  {p.shooting:>3} {p.three_point:>3} "
                  f"{p.passing:>3} {p.rebounding:>3} {p.defense:>3} {p.speed:>3}{tag}")

    while True:
        raw = prompt("Pick number (1-15), 'list N', 'search NAME'")
        if not raw:
            continue
        if raw.lower().startswith("list"):
            try:
                n = int(raw.split()[1])
                for i, p in enumerate(pool[:n], 1):
                    print(f"  {i:<3} {p.position:<4} {p.name:<22} age {p.age} OVR {p.overall}")
            except Exception:
                print(c("red", "  Usage: list 30"))
            continue
        if raw.lower().startswith("search"):
            q = raw.split(maxsplit=1)[1].lower() if len(raw.split()) > 1 else ""
            matches = [(i, p) for i, p in enumerate(pool) if q in p.name.lower()]
            for i, p in matches[:10]:
                print(f"  {i+1:<3} {p.position:<4} {p.name:<22} OVR {p.overall}")
            continue
        try:
            n = int(raw)
            if 1 <= n <= len(pool):
                pick = pool.pop(n - 1)
                team.roster.append(pick)
                print(c("green", f"\n  ✓ Drafted: {pick.name} ({pick.position}, OVR {pick.overall})"))
                time.sleep(1.2)
                return
        except ValueError:
            pass
        print(c("red", "  Invalid input."))

# =====================================================================
# TRADES
# =====================================================================
def trade_value(p: Player) -> float:
    val = max(0, p.overall - 55)
    if p.age < 28:
        val += (28 - p.age) * 0.4
    elif p.age > 32:
        val -= (p.age - 32) * 1.5
    return max(0.5, val)


def ai_eval_trade(team: Team, giving: List[Player], receiving: List[Player]) -> Tuple[bool, str]:
    """AI decides whether to accept a trade. Returns (accept, reason)."""
    new_size = len(team.roster) - len(giving) + len(receiving)
    if new_size < MIN_ROSTER:
        return False, "Roster would be too small"
    if new_size > MAX_ROSTER:
        return False, "Roster would be too big"

    v_give = sum(trade_value(p) for p in giving)
    v_recv = sum(trade_value(p) for p in receiving)

    # Position need boost
    needs = team.position_needs()
    # After trade positions
    for p in giving: needs[p.position] -= 1
    for p in receiving: needs[p.position] += 1
    # Penalty for empty positions
    for pos, cnt in needs.items():
        if cnt == 0:
            v_recv -= 5
        if cnt >= 4:
            v_recv -= 3

    if v_recv >= v_give * 0.95:
        return True, f"Accepted (value check: {v_recv:.1f} ≥ {v_give*0.95:.1f})"
    elif v_recv >= v_give * 0.80:
        if random.random() < 0.25:
            return True, "Accepted (want to shake things up)"
        return False, f"Rejected: value too low ({v_recv:.1f} vs {v_give:.1f})"
    else:
        return False, f"Rejected: way too one-sided ({v_recv:.1f} vs {v_give:.1f})"


def propose_trade_ui(league: League):
    header("PROPOSE TRADE", "teal")
    user = league.user_team()

    # Pick team to trade with
    print("\n  Select a team to trade with:")
    others = [t for t in league.teams if not t.is_user]
    for i, t in enumerate(others, 1):
        print(f"    {i}. {t.colored()} (OVR {t.overall}, {t.wins}-{t.losses})")
    choice = prompt_int("Team", 1, len(others))
    partner = others[choice - 1]

    # Choose players to offer (from user)
    subheader(f"Your roster — Pick players to OFFER")
    sorted_roster = sorted(user.roster, key=lambda p: p.overall, reverse=True)
    for i, p in enumerate(sorted_roster, 1):
        print(f"    {i}. {p.position:<2} {p.name:<22} age {p.age}  OVR {p.overall}  "
              f"val {trade_value(p):.1f}")
    raw = prompt("Enter player numbers separated by commas (e.g., '1,3')")
    try:
        idxs = [int(x.strip()) - 1 for x in raw.split(",") if x.strip()]
        giving = [sorted_roster[i] for i in idxs if 0 <= i < len(sorted_roster)]
    except Exception:
        print(c("red", "Invalid input."))
        pause(); return
    if not giving or len(giving) > 3:
        print(c("red", "Must select 1-3 players to offer."))
        pause(); return

    # Choose players to request
    subheader(f"{partner.full_name} roster — Pick players to REQUEST")
    their_sorted = sorted(partner.roster, key=lambda p: p.overall, reverse=True)
    for i, p in enumerate(their_sorted, 1):
        print(f"    {i}. {p.position:<2} {p.name:<22} age {p.age}  OVR {p.overall}  "
              f"val {trade_value(p):.1f}")
    raw = prompt("Enter player numbers (e.g., '1,3')")
    try:
        idxs = [int(x.strip()) - 1 for x in raw.split(",") if x.strip()]
        receiving = [their_sorted[i] for i in idxs if 0 <= i < len(their_sorted)]
    except Exception:
        print(c("red", "Invalid input."))
        pause(); return
    if not receiving or len(receiving) > 3:
        print(c("red", "Must request 1-3 players."))
        pause(); return

    # Review
    subheader("Trade proposal")
    v_give = sum(trade_value(p) for p in giving)
    v_recv = sum(trade_value(p) for p in receiving)
    print(f"\n  {user.colored()} sends:")
    for p in giving:
        print(f"    {p.position:<2} {p.name} (OVR {p.overall}, val {trade_value(p):.1f})")
    print(f"  {c('silver', 'Total value offered:')} {v_give:.1f}\n")
    print(f"  {partner.colored()} sends:")
    for p in receiving:
        print(f"    {p.position:<2} {p.name} (OVR {p.overall}, val {trade_value(p):.1f})")
    print(f"  {c('silver', 'Total value received:')} {v_recv:.1f}")

    # Check user roster size
    new_user_size = len(user.roster) - len(giving) + len(receiving)
    if new_user_size < MIN_ROSTER or new_user_size > MAX_ROSTER:
        print(c("red", f"\n  Your roster would be {new_user_size} ({MIN_ROSTER}-{MAX_ROSTER} required)."))
        pause(); return

    if not yn("Submit this offer?"):
        return

    # Evaluate
    accept, reason = ai_eval_trade(partner, receiving, giving)  # from partner's POV: giving=receiving
    time.sleep(1.0)
    print(c("silver", "\n  Evaluating..."))
    time.sleep(1.0)
    if accept:
        print(c("green", f"  ✓ {partner.full_name} ACCEPTS the trade!"))
        # Execute
        for p in giving:
            user.roster.remove(p); partner.roster.append(p)
            p.current.team = partner.full_name
        for p in receiving:
            partner.roster.remove(p); user.roster.append(p)
            p.current.team = user.full_name
        # Traded players might collide on jersey numbers
        ensure_unique_jerseys(user)
        ensure_unique_jerseys(partner)
    else:
        print(c("red", f"  ✗ {partner.full_name} REJECTS: {reason}"))
    pause()


def ai_auto_trades(league: League):
    """AI teams occasionally propose/accept internal trades during offseason."""
    trades_done = 0
    ai_teams = [t for t in league.teams if not t.is_user]
    for _ in range(3):
        if random.random() > 0.5:
            continue
        a, b = random.sample(ai_teams, 2)
        # a offers a low-OVR player, b offers comparable
        a_candidates = sorted(a.roster, key=lambda p: p.overall)[:3]
        b_candidates = sorted(b.roster, key=lambda p: p.overall)[:3]
        if not a_candidates or not b_candidates:
            continue
        give = random.choice(a_candidates)
        recv = random.choice(b_candidates)
        if abs(give.overall - recv.overall) > 8:
            continue
        ok_a, _ = ai_eval_trade(a, [give], [recv])
        ok_b, _ = ai_eval_trade(b, [recv], [give])
        if ok_a and ok_b:
            a.roster.remove(give); b.roster.append(give); give.current.team = b.full_name
            b.roster.remove(recv); a.roster.append(recv); recv.current.team = a.full_name
            trades_done += 1
    return trades_done

# =====================================================================
# FREE AGENCY
# =====================================================================
def view_free_agents_ui(league: League):
    user = league.user_team()
    if not league.free_agents:
        clear()
        header("FREE AGENTS", "teal")
        print("\n  No free agents currently available.")
        pause(); return

    current_sort = "o"
    while True:
        clear()
        header("FREE AGENTS", "teal")
        fas, sort_label = sort_players(league.free_agents, current_sort)
        display_count = min(30, len(fas))
        subheader(f"Available ({len(fas)}) — showing top {display_count}")
        print(f"  {'#':<4} {'POS':<4} {'NAME':<22} {'AGE':<4} {'OVR':<4}  "
              f"SHT 3PT PAS REB DEF SPD  {'PPG':>5} {'RPG':>5} {'APG':>5}")
        for i, p in enumerate(fas[:display_count], 1):
            star = c("gold", "★") if p.overall >= 78 else " "
            print(f"  {i:<4} {p.position:<4} {p.name:<22} {p.age:<4} "
                  f"{star}{p.overall:<3}  {p.shooting:>3} {p.three_point:>3} "
                  f"{p.passing:>3} {p.rebounding:>3} {p.defense:>3} {p.speed:>3}  "
                  f"{p.current.ppg:>5.1f} {p.current.rpg:>5.1f} {p.current.apg:>5.1f}")

        print(f"\n  Your roster: {len(user.roster)}/{MAX_ROSTER}")
        print(f"  Sorted by: {c('gold', sort_label)}")
        print(f"  Sort: {sort_menu_str()}")

        if len(user.roster) >= MAX_ROSTER:
            print(c("orange", "\n  Roster full — release a player first to sign."))
            raw = prompt("Enter letter to re-sort, or Q to return").strip().lower()
            if raw in ("q", ""): return
            if raw in SORT_FUNCS: current_sort = raw
            continue

        raw = prompt("Enter # to sign, letter to re-sort, or Q to return").strip().lower()
        if raw in ("q", ""):
            return
        if raw in SORT_FUNCS:
            current_sort = raw
            continue
        try:
            n = int(raw)
            if 1 <= n <= display_count:
                pick = fas[n - 1]
                if yn(f"Sign {pick.name} ({pick.position}, OVR {pick.overall})?",
                      default_yes=True):
                    league.free_agents.remove(pick)
                    user.roster.append(pick)
                    pick.current.team = user.full_name
                    ensure_unique_jerseys(user)
                    print(c("green", f"\n  ✓ Signed: {pick.name}"))
                    time.sleep(1.1)
            else:
                print(c("red", "  Number out of range."))
                time.sleep(0.7)
        except ValueError:
            print(c("red", "  Invalid input."))
            time.sleep(0.7)


def release_player_ui(league: League):
    user = league.user_team()
    if len(user.roster) <= MIN_ROSTER:
        clear()
        header("RELEASE PLAYER", "crimson")
        print(c("red", f"\n  Cannot release — roster is at minimum ({MIN_ROSTER})."))
        pause(); return

    current_sort = "o"
    while True:
        clear()
        header("RELEASE PLAYER", "crimson")

        sorted_roster, sort_label = sort_players(user.roster, current_sort)
        print(f"\n  {'#':<4} {'POS':<4} {'NAME':<22} {'AGE':<4} {'OVR':<4}  "
              f"{'PPG':>5} {'RPG':>5} {'APG':>5}")
        for i, p in enumerate(sorted_roster, 1):
            print(f"  {i:<4} {p.position:<4} {p.name:<22} {p.age:<4} {p.overall:<4}  "
                  f"{p.current.ppg:>5.1f} {p.current.rpg:>5.1f} {p.current.apg:>5.1f}")
        print(f"\n  Roster: {len(user.roster)}/{MAX_ROSTER}")
        print(f"  Sorted by: {c('gold', sort_label)}")
        print(f"  Sort: {sort_menu_str()}")

        raw = prompt("Enter # to release, letter to re-sort, or Q to cancel").strip().lower()
        if raw in ("q", ""):
            return
        if raw in SORT_FUNCS:
            current_sort = raw
            continue
        try:
            n = int(raw)
            if 1 <= n <= len(sorted_roster):
                pick = sorted_roster[n - 1]
                if not yn(f"Confirm release of {pick.name}?", default_yes=False):
                    continue
                user.roster.remove(pick)
                league.free_agents.append(pick)
                print(c("crimson", f"\n  {pick.name} has been released."))
                time.sleep(1.0)
                if len(user.roster) <= MIN_ROSTER:
                    return
            else:
                print(c("red", "  Number out of range."))
                time.sleep(0.7)
        except ValueError:
            print(c("red", "  Invalid input."))
            time.sleep(0.7)


def ai_fill_rosters(league: League):
    """After offseason, AI teams sign FAs to get back to at least MIN_ROSTER."""
    for t in league.teams:
        if t.is_user:
            continue
        while len(t.roster) < MIN_ROSTER and league.free_agents:
            # Pick best FA, preferring needed positions
            needs = t.position_needs()
            missing_pos = [pos for pos, c in needs.items() if c == 0]
            if missing_pos:
                cands = [p for p in league.free_agents if p.position in missing_pos]
                if not cands:
                    cands = league.free_agents
            else:
                cands = league.free_agents
            best = max(cands, key=lambda p: p.overall)
            league.free_agents.remove(best)
            t.roster.append(best)
            best.current.team = t.full_name
        ensure_unique_jerseys(t)

# =====================================================================
# ROSTER EDITING / CUSTOM PLAYERS
# =====================================================================
def edit_player_name_ui(league: League):
    header("EDIT PLAYER NAMES", "teal")
    user = league.user_team()
    sorted_roster = sorted(user.roster, key=lambda p: p.overall, reverse=True)
    print()
    for i, p in enumerate(sorted_roster, 1):
        print(f"  {i:<3} {p.position:<2}  {p.name:<22} age {p.age}  OVR {p.overall}")

    while True:
        raw = prompt("Pick a player number to rename (or 'q' to quit)")
        if raw.lower() in ("q", "quit", ""):
            return
        try:
            n = int(raw)
            if 1 <= n <= len(sorted_roster):
                pick = sorted_roster[n - 1]
                new_name = prompt(f"Current name: '{pick.name}'\n  > New name").strip()
                if new_name and len(new_name) >= 2:
                    old = pick.name
                    pick.name = new_name[:30]
                    # Update team on current season stats
                    pick.current.team = user.full_name
                    print(c("green", f"  ✓ Renamed '{old}' → '{pick.name}'"))
                    time.sleep(0.9)
                else:
                    print(c("red", "  Name must be at least 2 characters."))
            else:
                print(c("red", "  Invalid number."))
        except ValueError:
            print(c("red", "  Enter a number or 'q'."))


def create_custom_player_ui(league: League):
    header("CREATE CUSTOM PLAYER", "teal")
    user = league.user_team()
    if len(user.roster) >= MAX_ROSTER:
        print(c("red", f"\n  Roster is full ({MAX_ROSTER}/{MAX_ROSTER}). Release a player first."))
        pause(); return

    name = prompt("Player name").strip()
    if not name or len(name) < 2:
        print(c("red", "  Name required (min 2 chars)."))
        pause(); return

    print("\n  Position: 1=PG  2=SG  3=SF  4=PF  5=C")
    pos_idx = prompt_int("Position", 1, 5, default=1)
    position = POSITIONS[pos_idx - 1]

    age = prompt_int("Age", 19, 40, default=22)

    print(c("silver", "\n  Skill ratings range 35-95. Typical star = ~85, bench = ~60."))
    print(c("silver", "  Press Enter to accept defaults.\n"))
    shooting    = prompt_int("Shooting",   35, 95, default=70)
    three_point = prompt_int("3-Point",    35, 95, default=65)
    passing     = prompt_int("Passing",    35, 95, default=70)
    rebounding  = prompt_int("Rebounding", 35, 95, default=65)
    defense     = prompt_int("Defense",    35, 95, default=70)
    speed       = prompt_int("Speed",      35, 95, default=70)

    p = Player(
        id=league.next_id(), name=name, position=position, age=age,
        shooting=shooting, three_point=three_point, passing=passing,
        rebounding=rebounding, defense=defense, speed=speed,
        years_pro=max(0, age - 19),
    )
    print(f"\n  {c('gold', 'PREVIEW:')}")
    print(f"    {p.name} ({p.position}, age {p.age})")
    print(f"    Ratings: SHT {p.shooting}  3PT {p.three_point}  PAS {p.passing}  "
          f"REB {p.rebounding}  DEF {p.defense}  SPD {p.speed}")
    print(f"    Overall: {c('gold', str(p.overall))}   Potential: {p.potential}")

    if yn("\n  Add this player to your roster?", default_yes=True):
        user.roster.append(p)
        p.current.team = user.full_name
        print(c("green", f"  ✓ {p.name} joined the {user.name}!"))
    else:
        print(c("silver", "  Cancelled."))
    pause()


def edit_team_logo_ui(league: League):
    user = league.user_team()
    while True:
        clear()
        header(f"EDIT TEAM LOGO — {user.full_name}", user.color)
        print("\n  Current logo preview:\n")
        user.print_logo("     ")
        print("\n  1) Type a custom logo (line by line)")
        print("  2) Import from a text file")
        print("  3) Revert to auto-generated default")
        print("  4) Back")
        ch = prompt("Choose").strip()

        if ch == "1":
            _logo_from_typed_input(user)
        elif ch == "2":
            _logo_from_file(user)
        elif ch == "3":
            user.logo = []
            print(c("green", "\n  ✓ Reverted to default logo."))
            time.sleep(0.8)
        elif ch == "4":
            return
        else:
            print(c("red", "  Invalid choice."))
            time.sleep(0.5)


def _logo_from_typed_input(user: Team):
    print(c("silver", "\n  Enter your logo one line at a time."))
    print(c("silver", "  Max 8 lines, 24 characters each."))
    print(c("silver", "  Type END on an empty line when done, or CANCEL to abort.\n"))
    lines = []
    for i in range(8):
        line = input(f"    Line {i+1}: ")
        if line.strip().upper() == "END":
            break
        if line.strip().upper() == "CANCEL":
            print(c("orange", "  Cancelled."))
            time.sleep(0.7); return
        lines.append(line[:24])
    # Trim trailing blank lines
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        print(c("orange", "\n  No logo entered."))
        time.sleep(0.8); return
    user.logo = lines
    print(c("green", f"\n  ✓ Logo saved ({len(lines)} line(s)). Preview:\n"))
    user.print_logo("     ")
    pause()


def _logo_from_file(user: Team):
    path = prompt("Enter file path (e.g., /path/to/logo.txt)").strip()
    if not path:
        return
    if not os.path.exists(path):
        print(c("red", f"  File not found: {path}"))
        pause(); return
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            raw_lines = f.readlines()
    except Exception as e:
        print(c("red", f"  Couldn't read file: {e}"))
        pause(); return

    # Clean and cap
    lines = [l.rstrip("\r\n") for l in raw_lines][:8]
    lines = [l[:24] for l in lines]
    # Drop trailing blank lines
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        print(c("orange", "  File was empty."))
        pause(); return
    user.logo = lines
    print(c("green", f"\n  ✓ Imported logo ({len(lines)} line(s)):\n"))
    user.print_logo("     ")
    pause()


# =====================================================================
# TRAINING / PRACTICE
# =====================================================================
TRAINABLE_STATS = ["shooting", "three_point", "passing", "rebounding", "defense", "speed"]
STAT_LABEL = {
    "shooting": "Shooting", "three_point": "3-Point", "passing": "Passing",
    "rebounding": "Rebounding", "defense": "Defense", "speed": "Speed",
}


def weekly_practice(league: League):
    """Called after each week's games — small stat drift (simulates practice).
    Young players tend to improve; veterans tend to decline."""
    for t in league.teams:
        for p in t.roster:
            # Base chances depend on age
            if p.age <= 22:
                plus_chance, minus_chance = 0.32, 0.03
            elif p.age <= 25:
                plus_chance, minus_chance = 0.22, 0.05
            elif p.age <= 28:
                plus_chance, minus_chance = 0.12, 0.08
            elif p.age <= 31:
                plus_chance, minus_chance = 0.08, 0.14
            elif p.age <= 34:
                plus_chance, minus_chance = 0.05, 0.22
            else:
                plus_chance, minus_chance = 0.03, 0.30

            r = random.random()
            if r < plus_chance:
                stat = random.choice(TRAINABLE_STATS)
                val = getattr(p, stat)
                if val < 95:
                    setattr(p, stat, val + 1)
            elif r < plus_chance + minus_chance:
                stat = random.choice(TRAINABLE_STATS)
                val = getattr(p, stat)
                if val > 35:
                    setattr(p, stat, val - 1)


def train_player_ui(league: League):
    header("FOCUS TRAINING", "teal")
    user = league.user_team()
    if league.training_used_this_week:
        print(c("orange", "\n  You've already ran a focused training session this week."))
        print(c("silver", "  Focused training refreshes when you advance to the next week."))
        pause(); return

    print(c("silver", "\n  Pick a player to focus on. They'll get a boost to the chosen skill."))
    sorted_roster = sorted(user.roster, key=lambda p: p.overall, reverse=True)
    print()
    print(f"  {'#':<3} {'POS':<4} {'NAME':<22} {'AGE':<4} {'OVR':<4}  "
          f"SHT 3PT PAS REB DEF SPD")
    for i, p in enumerate(sorted_roster, 1):
        print(f"  {i:<3} {p.position:<4} {p.name:<22} {p.age:<4} {p.overall:<4}  "
              f"{p.shooting:>3} {p.three_point:>3} {p.passing:>3} "
              f"{p.rebounding:>3} {p.defense:>3} {p.speed:>3}")

    n = prompt_int("Train which player?", 1, len(sorted_roster))
    pick = sorted_roster[n - 1]

    print(f"\n  Focus training for {c(user.color, pick.name)}:")
    for i, stat in enumerate(TRAINABLE_STATS, 1):
        val = getattr(pick, stat)
        cap_note = c("red", " (MAX)") if val >= 95 else ""
        print(f"    {i}) {STAT_LABEL[stat]:<12} currently {val}{cap_note}")
    s = prompt_int("Skill to train", 1, len(TRAINABLE_STATS))
    stat = TRAINABLE_STATS[s - 1]
    old = getattr(pick, stat)

    if old >= 95:
        print(c("orange", f"\n  {pick.name}'s {STAT_LABEL[stat]} is already at max (95)."))
        pause(); return

    # Outcome: weighted by age — younger players gain more reliably
    if pick.age <= 24:
        outcomes = [(3, 0.15), (2, 0.50), (1, 0.30), (0, 0.05)]
    elif pick.age <= 29:
        outcomes = [(3, 0.05), (2, 0.30), (1, 0.50), (0, 0.15)]
    elif pick.age <= 33:
        outcomes = [(2, 0.10), (1, 0.45), (0, 0.40), (-1, 0.05)]
    else:
        outcomes = [(2, 0.05), (1, 0.30), (0, 0.50), (-1, 0.15)]

    gain = random.choices([g for g, _ in outcomes],
                          weights=[w for _, w in outcomes])[0]
    new_val = max(35, min(95, old + gain))
    setattr(pick, stat, new_val)
    league.training_used_this_week = True

    # Report
    print()
    if gain > 1:
        print(c("green", f"  🔥 BREAKTHROUGH! {pick.name}'s {STAT_LABEL[stat]}: "
                          f"{old} → {new_val}  (+{gain})"))
    elif gain == 1:
        print(c("green", f"  ✓ Good session. {pick.name}'s {STAT_LABEL[stat]}: "
                          f"{old} → {new_val}  (+1)"))
    elif gain == 0:
        print(c("silver", f"  No change this session. {pick.name} held steady at "
                           f"{STAT_LABEL[stat]} {new_val}."))
    else:
        print(c("red", f"  Tough session — {pick.name}'s {STAT_LABEL[stat]}: "
                        f"{old} → {new_val}  (-1). Age is catching up."))

    print(c("silver", f"\n  {pick.name} is now OVR {pick.overall}."))
    pause()


# =====================================================================
# OFFSEASON
# =====================================================================
def age_and_develop(player: Player):
    """Age player by 1 year, apply stat changes."""
    player.age += 1
    player.years_pro += 1
    stats = ["shooting", "three_point", "passing", "rebounding", "defense", "speed"]

    if player.age <= 24:
        # Young: 2-3 stats get +1 to +3
        improving = random.sample(stats, random.randint(2, 4))
        for s in improving:
            delta = random.randint(1, 3)
            setattr(player, s, min(99, getattr(player, s) + delta))
    elif player.age <= 28:
        # Peak: small fluctuation
        for s in random.sample(stats, 2):
            delta = random.choice([-1, 0, 1, 1])
            setattr(player, s, max(35, min(99, getattr(player, s) + delta)))
    elif player.age <= 31:
        # Mild decline
        for s in random.sample(stats, random.randint(2, 3)):
            delta = random.choice([-2, -1, -1, 0])
            setattr(player, s, max(35, getattr(player, s) + delta))
        # Speed declines faster for older players
        player.speed = max(35, player.speed - random.randint(0, 1))
    else:
        # Significant decline
        for s in random.sample(stats, random.randint(3, 5)):
            delta = random.randint(-3, -1)
            setattr(player, s, max(35, getattr(player, s) + delta))


def retirement_chance(player: Player) -> float:
    age = player.age
    ovr = player.overall
    if age < 32:
        return 0.0
    base = (age - 32) * 0.12
    if ovr >= 80: base *= 0.3
    elif ovr >= 70: base *= 0.6
    if age >= 40: base = max(base, 0.80)
    if age >= 42: base = 0.99
    return min(0.98, base)


def maybe_retire(player: Player) -> bool:
    return random.random() < retirement_chance(player)


def archive_season_stats(league: League):
    """Move each active player's current stats to history, start fresh."""
    for t in league.teams:
        for p in t.roster:
            if p.current.gp > 0:
                # Mark if champion
                if league.champion_idx is not None and t is league.teams[league.champion_idx]:
                    p.current.champion = True
                    p.championships += 1
                p.history.append(p.current)
            p.current = SeasonStats()


def process_retirements(league: League) -> List[Tuple[Team, Player]]:
    """Process retirements across all teams AND free agents. Returns list of retirees."""
    retirees = []
    for t in league.teams:
        to_retire = []
        for p in t.roster:
            if maybe_retire(p):
                to_retire.append(p)
        for p in to_retire:
            t.roster.remove(p)
            p.retired = True
            retirees.append((t, p))
            # HOF check
            maybe_hall_of_fame(league, p)
    # Retire old FAs too
    still_fa = []
    for p in league.free_agents:
        if maybe_retire(p):
            p.retired = True
            retirees.append((None, p))
            maybe_hall_of_fame(league, p)
        else:
            still_fa.append(p)
    league.free_agents = still_fa
    return retirees


def maybe_hall_of_fame(league: League, p: Player):
    tot = p.career_totals()
    # HOF criteria: 3+ championships OR (career ppg >= 20 AND seasons >= 8) OR career points >= 15000
    is_hof = False
    if p.championships >= 3:
        is_hof = True
    elif tot["seasons"] >= 8 and tot["ppg"] >= 20:
        is_hof = True
    elif tot["pts"] >= 12000:
        is_hof = True
    elif p.mvp_awards >= 2:
        is_hof = True
    if is_hof:
        p.hof = True
        league.hall_of_fame.append(HallOfFameEntry(
            name=p.name, position=p.position, seasons=tot["seasons"],
            ppg=tot["ppg"], rpg=tot["rpg"], apg=tot["apg"],
            championships=p.championships, mvp_awards=p.mvp_awards,
            career_points=tot["pts"], retired_season=league.current_season,
        ))


def age_all_players(league: League):
    for t in league.teams:
        for p in t.roster:
            age_and_develop(p)
    for p in league.free_agents:
        age_and_develop(p)


def award_mvp(league: League) -> Optional[Player]:
    """Best regular season player based on stats."""
    all_players = []
    for t in league.teams:
        for p in t.roster:
            if p.current.gp > 0:
                mvp_score = (p.current.ppg * 1.0 + p.current.rpg * 0.7 +
                             p.current.apg * 0.9 + p.current.stl / max(1, p.current.gp) * 2 +
                             p.current.blk / max(1, p.current.gp) * 2)
                team_boost = t.win_pct * 8
                all_players.append((p, t, mvp_score + team_boost))
    if not all_players:
        return None
    all_players.sort(key=lambda x: x[2], reverse=True)
    mvp, team, _ = all_players[0]
    mvp.current.mvp = True
    mvp.mvp_awards += 1
    return mvp


def award_rookie_of_year(league: League) -> Optional[Tuple[Player, Team]]:
    """Best rookie based on stats (must have played at least 10 games)."""
    candidates = []
    for t in league.teams:
        for p in t.roster:
            if p.is_rookie and p.current.gp >= 10:
                score = (p.current.ppg * 1.0 + p.current.rpg * 0.6 +
                         p.current.apg * 0.8)
                candidates.append((p, t, score))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[2], reverse=True)
    p, t, _ = candidates[0]
    p.current.roy = True
    p.roy_awards += 1
    return p, t


def award_dpoy(league: League) -> Optional[Tuple[Player, Team]]:
    """Defensive Player of the Year: best steals+blocks+defense rating player."""
    candidates = []
    for t in league.teams:
        for p in t.roster:
            if p.current.gp >= 10:
                gp = p.current.gp
                def_score = ((p.current.stl / gp) * 3 + (p.current.blk / gp) * 3 +
                             (p.defense / 10) + t.win_pct * 2)
                candidates.append((p, t, def_score))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[2], reverse=True)
    p, t, _ = candidates[0]
    p.current.dpoy = True
    p.dpoy_awards += 1
    return p, t


def award_sixth_man(league: League) -> Optional[Tuple[Player, Team]]:
    """Best non-starter (based on current OVR ranking on their team)."""
    candidates = []
    for t in league.teams:
        starter_ids = {p.id for p in t.starters()}
        for p in t.roster:
            if p.id not in starter_ids and p.current.gp >= 10:
                score = p.current.ppg + p.current.rpg * 0.5 + p.current.apg * 0.7
                candidates.append((p, t, score))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[2], reverse=True)
    p, t, _ = candidates[0]
    p.current.sixth_man = True
    p.sixth_man_awards += 1
    return p, t


def award_most_improved(league: League) -> Optional[Tuple[Player, Team, int]]:
    """Player with the largest OVR jump year-over-year (min 5 points).
    Only among players who also played last year."""
    candidates = []
    for t in league.teams:
        for p in t.roster:
            if p.current.gp >= 10 and p.prev_season_overall >= 55:
                improvement = p.overall - p.prev_season_overall
                if improvement >= 5:
                    candidates.append((p, t, improvement))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[2], reverse=True)
    p, t, imp = candidates[0]
    p.current.mip = True
    p.mip_awards += 1
    return p, t, imp


def award_all_league_team(league: League) -> List[Tuple[Player, Team]]:
    """Best player at each of the 5 positions."""
    selections = []
    for pos in POSITIONS:
        best = None
        best_score = -1
        for t in league.teams:
            for p in t.roster:
                if p.position != pos or p.current.gp < 10:
                    continue
                score = (p.current.ppg * 1.0 + p.current.rpg * 0.5 +
                         p.current.apg * 0.7 + t.win_pct * 5)
                if score > best_score:
                    best_score = score
                    best = (p, t)
        if best:
            best[0].current.all_league = True
            best[0].all_league_selections += 1
            selections.append(best)
    return selections


def display_season_awards(league: League, mvp, roy, dpoy, sixth_man, mip, all_league):
    clear()
    header(f"🏆  SEASON {league.current_season} AWARDS  🏆", "gold")
    print()
    if mvp:
        print(f"   {c('gold', '★ MOST VALUABLE PLAYER ★')}")
        t_match = next((t for t in league.teams if mvp in t.roster), None)
        team_str = t_match.colored() if t_match else mvp.current.team
        print(f"     {c('gold', mvp.name):<30}  {team_str}")
        print(f"     {mvp.current.ppg:.1f} PPG  {mvp.current.rpg:.1f} RPG  "
              f"{mvp.current.apg:.1f} APG  —  OVR {mvp.overall}")

    if roy:
        p, t = roy
        print(f"\n   {c('teal', '☆ ROOKIE OF THE YEAR ☆')}")
        print(f"     {c('teal', p.name):<30}  {t.colored()}")
        print(f"     {p.current.ppg:.1f} PPG  {p.current.rpg:.1f} RPG  "
              f"{p.current.apg:.1f} APG  —  OVR {p.overall}")

    if dpoy:
        p, t = dpoy
        gp = max(1, p.current.gp)
        print(f"\n   {c('crimson', '🛡️  DEFENSIVE PLAYER OF THE YEAR 🛡️')}")
        print(f"     {c('crimson', p.name):<30}  {t.colored()}")
        print(f"     {p.current.stl/gp:.1f} SPG  {p.current.blk/gp:.1f} BPG  —  "
              f"DEF {p.defense}")

    if sixth_man:
        p, t = sixth_man
        print(f"\n   {c('purple', '💺 SIXTH MAN OF THE YEAR')}")
        print(f"     {c('purple', p.name):<30}  {t.colored()}")
        print(f"     {p.current.ppg:.1f} PPG  {p.current.rpg:.1f} RPG  "
              f"{p.current.apg:.1f} APG")

    if mip:
        p, t, imp = mip
        print(f"\n   {c('green', '📈 MOST IMPROVED PLAYER')}")
        print(f"     {c('green', p.name):<30}  {t.colored()}")
        print(f"     OVR {p.prev_season_overall} → {p.overall}  (+{imp})")

    if all_league:
        print(f"\n   {c('gold', '★ ALL-LEAGUE TEAM ★')}")
        for p, t in all_league:
            print(f"     {p.position}  {c('gold', p.name):<24}  {t.colored():<30}  "
                  f"{p.current.ppg:.1f} PPG")

    pause()


def release_before_draft_ui(league: League):
    """Let the user release players to make room before the rookie draft."""
    user = league.user_team()
    while True:
        clear()
        header("PRE-DRAFT ROSTER MANAGEMENT", "teal")
        user.print_logo("   ")
        print(f"\n  Your roster: {len(user.roster)}/{MAX_ROSTER}")
        if len(user.roster) >= MAX_ROSTER:
            print(c("orange", f"  Roster is FULL — you won't be able to draft "
                              "rookies until you release players."))
        else:
            slots_left = MAX_ROSTER - len(user.roster)
            print(c("green", f"  You have {slots_left} roster spot(s) "
                             "available for rookies."))

        print(c("silver", "\n  This is your chance to release players before "
                           "the rookie draft."))
        print(c("silver", "  Rookies typically need 1-2 roster spots per team.\n"))

        sorted_roster, sort_label = sort_players(user.roster, "o")
        print(f"  {'#':<3} {'POS':<4} {'#JRSY':<5} {'NAME':<22} {'AGE':<4} {'OVR':<4}  "
              f"{'PPG':>5} {'RPG':>5}")
        for i, p in enumerate(sorted_roster, 1):
            print(f"  {i:<3} {p.position:<4} #{p.jersey:<4} "
                  f"{p.name:<22} {p.age:<4} {p.overall:<4}  "
                  f"{p.current.ppg:>5.1f} {p.current.rpg:>5.1f}")

        print(f"\n  1) Release a player")
        print(f"  2) Done — proceed to rookie draft")
        ch = prompt("Choose").strip()
        if ch == "1":
            if len(user.roster) <= MIN_ROSTER:
                print(c("red", f"\n  Cannot release — roster is at minimum ({MIN_ROSTER})."))
                time.sleep(1.1)
                continue
            n = prompt_int("Enter player number to release", 1, len(sorted_roster))
            pick = sorted_roster[n - 1]
            if yn(f"Confirm release of {pick.name} (OVR {pick.overall})?",
                  default_yes=False):
                user.roster.remove(pick)
                league.free_agents.append(pick)
                print(c("crimson", f"\n  {pick.name} has been released."))
                time.sleep(1.0)
        elif ch == "2":
            return


def run_offseason(league: League):
    """Full offseason: awards → retirements → aging → pre-draft release → draft → FA."""
    header(f"OFFSEASON — After Season {league.current_season}", "gold")
    time.sleep(0.6)

    # Save previous overall for MIP detection BEFORE aging
    for t in league.teams:
        for p in t.roster:
            p.prev_season_overall = p.overall

    # Awards
    mvp = award_mvp(league)
    roy = award_rookie_of_year(league)
    dpoy = award_dpoy(league)
    sixth = award_sixth_man(league)
    mip = award_most_improved(league)
    all_league = award_all_league_team(league)
    display_season_awards(league, mvp, roy, dpoy, sixth, mip, all_league)

    # Archive season stats (including champion flag)
    archive_season_stats(league)

    # Retirements
    retirees = process_retirements(league)
    clear()
    header(f"RETIREMENTS", "gold")
    if retirees:
        print(f"\n   {len(retirees)} player(s) retired this season:\n")
        for team, p in retirees:
            tot = p.career_totals()
            tag = c("gold", "HOF") if p.hof else ""
            team_str = team.short_colored() if team else c("silver", "(FA)")
            print(f"   {p.name:<22} age {p.age}  from {team_str}  —  "
                  f"{tot['seasons']} seasons, {tot['ppg']:.1f} ppg, "
                  f"{p.championships} rings  {tag}")
    else:
        print(c("silver", "\n   No retirements this year."))
    pause()

    # Age all remaining players (rookies lose their "is_rookie" flag after 1 season)
    for t in league.teams:
        for p in t.roster:
            p.is_rookie = False
    for p in league.free_agents:
        p.is_rookie = False
    age_all_players(league)
    print(c("silver", "\n  Players aged up and developed..."))
    time.sleep(0.7)

    # Reset team records
    for t in league.teams:
        t.reset_season_record()

    # Advance to new season
    league.current_season += 1
    league.current_week = 1
    league.season_complete = False
    league.champion_idx = None

    # Pre-draft roster management for the user
    release_before_draft_ui(league)

    # Rookie draft (with lottery)
    run_rookie_draft(league)

    # AI trades
    n_trades = ai_auto_trades(league)
    if n_trades:
        print(c("silver", f"  AI teams completed {n_trades} trade(s) during offseason."))
        time.sleep(1.0)

    # AI fills rosters
    ai_fill_rosters(league)

    # Generate new schedule
    league.schedule = generate_schedule(league)
    print(c("green", f"\n  ✓ New season schedule generated: {len(league.schedule)} games "
                    f"over {league.total_weeks()} weeks."))
    pause()

# =====================================================================
# STANDINGS & VIEWS
# =====================================================================
def view_schedule(league: League):
    header("SCHEDULE", "teal")
    user_idx = league.user_idx
    weeks = {}
    for g in league.schedule:
        weeks.setdefault(g.week, []).append(g)

    for wk in sorted(weeks.keys()):
        marker = c("gold", " ← NEXT") if wk == league.current_week and not league.season_complete else ""
        print(f"\n{BOLD}Week {wk}{RESET}{marker}")
        for g in weeks[wk]:
            home = league.teams[g.home_idx]
            away = league.teams[g.away_idx]
            you = "  ★" if user_idx in (g.home_idx, g.away_idx) else ""
            if g.played:
                print(f"   {away.short_colored()} {g.away_score:>3} @ {home.short_colored()} {g.home_score:>3}{you}")
            else:
                flag = c("gold", "  ★ YOUR GAME") if user_idx in (g.home_idx, g.away_idx) else ""
                print(f"   {away.short_colored()} @ {home.short_colored()}{flag}")
    pause()


def view_standings(league: League):
    header(f"STANDINGS — Season {league.current_season}", "teal")

    for div in league.divisions:
        print(f"\n{BOLD}{div.name}{RESET}")
        div_teams = [t for t in league.teams if t.id in div.team_ids]
        div_teams.sort(key=lambda t: (t.win_pct, t.points_for - t.points_against),
                       reverse=True)
        print(f"  {'#':<3} {'TEAM':<30} {'W':>3} {'L':>3} {'PCT':>6} {'PF':>5} {'PA':>5} {'DIFF':>6}")
        for i, t in enumerate(div_teams, 1):
            diff = t.points_for - t.points_against
            gp = t.wins + t.losses
            ppg = t.points_for / gp if gp else 0
            papg = t.points_against / gp if gp else 0
            marker = c("gold", " ★") if t.is_user else ""
            print(f"  {i:<3} {t.colored():<40} {t.wins:>3} {t.losses:>3} "
                  f"{t.win_pct:>6.3f} {ppg:>5.1f} {papg:>5.1f} {diff:>+6}{marker}")

    subheader("Overall")
    all_teams = sorted(league.teams,
                       key=lambda t: (t.win_pct, t.points_for - t.points_against),
                       reverse=True)
    num_playoff = min(8, max(4, len(league.teams) // 2))
    for i, t in enumerate(all_teams, 1):
        p_mark = c("gold", " [P]") if i <= num_playoff else ""
        u_mark = c("gold", " ★") if t.is_user else ""
        print(f"  {i:<3} {t.colored():<40} {t.wins:>3}-{t.losses:<3} "
              f"({t.win_pct:.3f}){p_mark}{u_mark}")
    print(f"\n  [P] = top {num_playoff} teams make the playoffs")
    pause()


# =====================================================================
# PLAYER SORTING
# =====================================================================
# Map: letter -> (label, key_fn, descending?)
SORT_FUNCS: Dict[str, Tuple[str, Any, bool]] = {
    "o": ("OVR",  lambda p: p.overall,                                         True),
    "p": ("PPG",  lambda p: p.current.ppg,                                     True),
    "r": ("RPG",  lambda p: p.current.rpg,                                     True),
    "a": ("APG",  lambda p: p.current.apg,                                     True),
    "s": ("STL",  lambda p: p.current.stl,                                     True),
    "b": ("BLK",  lambda p: p.current.blk,                                     True),
    "f": ("FG%",  lambda p: p.current.fg_pct if p.current.fga >= 5 else -1,    True),
    "3": ("3P%",  lambda p: p.current.tp_pct if p.current.tpa >= 5 else -1,    True),
    "t": ("PTS",  lambda p: p.current.pts,                                     True),
    "g": ("AGE",  lambda p: p.age,                                             False),
    "n": ("NAME", lambda p: p.name.lower(),                                    False),
    "x": ("POS",  lambda p: (POSITIONS.index(p.position), -p.overall),         False),
}


def sort_players(players: List[Player], key_letter: str) -> Tuple[List[Player], str]:
    """Return (sorted_list, label). Defaults to OVR if key not recognized."""
    info = SORT_FUNCS.get((key_letter or "o").lower())
    if not info:
        info = SORT_FUNCS["o"]
    label, fn, desc = info
    return sorted(players, key=fn, reverse=desc), label


def sort_menu_str() -> str:
    """Formatted one-line menu of sort options."""
    parts = []
    for k, (label, _, _) in SORT_FUNCS.items():
        parts.append(f"{c('yellow', '['+k.upper()+']')}{label}")
    return "  ".join(parts)


def view_roster(league: League):
    t = league.user_team()
    current_sort = "o"
    while True:
        clear()
        header(f"{t.full_name} — Roster", t.color)
        t.print_logo("   ")
        injured_count = sum(1 for p in t.roster if p.injured_games_left > 0)
        health_note = ""
        if injured_count:
            health_note = c("red", f"   ({injured_count} injured)")
        print(f"\n  Team Overall: {c('gold', str(t.overall))}   "
              f"Record: {t.wins}-{t.losses} ({t.win_pct:.3f})   "
              f"Roster: {len(t.roster)}/{MAX_ROSTER}{health_note}\n")

        sorted_roster, sort_label = sort_players(t.roster, current_sort)
        starters = t.starters()

        print(f"    {'POS':<4} {'#':<3} {'NAME':<22} {'AGE':<4} {'OVR':<4}  "
              f"{'PPG':>5} {'RPG':>5} {'APG':>5} {'STL':>4} {'BLK':>4} "
              f"{'FG%':>5} {'3P%':>5}")
        print("  " + "-" * 90)
        for p in sorted_roster:
            role = c("gold", "S") if p in starters else " "
            if p.injured_games_left > 0:
                role = c("red", "🩹")
            star = c("gold", "★") if p.overall >= 85 else " "
            rookie_tag = c("teal", " R") if p.is_rookie else ""
            print(f"{role}{p.position:<4} #{p.jersey:<2} {p.name:<22}{rookie_tag} "
                  f"{p.age:<4} {star}{p.overall:<3}  "
                  f"{p.current.ppg:>5.1f} {p.current.rpg:>5.1f} {p.current.apg:>5.1f} "
                  f"{p.current.stl:>4} {p.current.blk:>4} "
                  f"{p.current.fg_pct:>5.1f} {p.current.tp_pct:>5.1f}")
            if p.injured_games_left > 0:
                print(f"      {c('red', f'OUT {p.injured_games_left} games — {p.injury_description}')}")

        print(f"\n  {c('gold', 'S')} = Starter   {c('gold', '★')} = Star (OVR 85+)   "
              f"{c('red', '🩹')} = Injured   {c('teal', 'R')} = Rookie")

        subheader("Detailed Ratings")
        print(f"  {'NAME':<22} {'SHT':>4} {'3PT':>4} {'PAS':>4} {'REB':>4} "
              f"{'DEF':>4} {'SPD':>4} {'POT':>4}")
        for p in sorted_roster:
            print(f"  {p.name:<22} {p.shooting:>4} {p.three_point:>4} "
                  f"{p.passing:>4} {p.rebounding:>4} {p.defense:>4} {p.speed:>4} "
                  f"{p.potential:>4}")

        print(f"\n  Sorted by: {c('gold', sort_label)}")
        print(f"  Sort: {sort_menu_str()}")
        raw = prompt("Enter letter to re-sort, or Q to return").strip().lower()
        if raw in ("q", "quit", ""):
            return
        if raw in SORT_FUNCS:
            current_sort = raw


def view_player_detail_ui(league: League):
    header("PLAYER DETAIL", "teal")
    user = league.user_team()
    sorted_roster = sorted(user.roster, key=lambda p: p.overall, reverse=True)
    for i, p in enumerate(sorted_roster, 1):
        print(f"  {i}. {p.position:<2} {p.name:<22} age {p.age}  OVR {p.overall}")
    n = prompt_int("Pick a player", 1, len(sorted_roster))
    p = sorted_roster[n - 1]
    view_player_detail(p)
    pause()


def view_player_detail(p: Player):
    print()
    print(c("gold", f"  {p.name}  ({p.position}, age {p.age})"))
    print(f"  Overall: {p.overall}   Potential: {p.potential}   Years pro: {p.years_pro}")
    print(f"\n  Skills:")
    print(f"    Shooting:  {p.shooting}   3-Point:  {p.three_point}")
    print(f"    Passing:   {p.passing}   Rebounding: {p.rebounding}")
    print(f"    Defense:   {p.defense}   Speed:    {p.speed}")

    tot = p.career_totals()
    print(f"\n  Career: {tot['seasons']} seasons, {tot['gp']} GP")
    print(f"    {tot['ppg']:.1f} ppg  {tot['rpg']:.1f} rpg  {tot['apg']:.1f} apg")
    print(f"    FG% {tot['fg_pct']:.1f}   3P% {tot['tp_pct']:.1f}")
    print(f"    Championships: {p.championships}   MVPs: {p.mvp_awards}")

    if p.history:
        subheader("Year-by-year")
        print(f"  {'SEASON':<8} {'TEAM':<22} {'AGE':<4} {'GP':<4} {'PTS':>5} {'REB':>5} {'AST':>5} {'FG%':>6}")
        for s in p.history[-10:]:
            champ = " 🏆" if s.champion else ""
            mvp = " MVP" if s.mvp else ""
            print(f"  {s.season:<8} {s.team[:22]:<22} {s.age:<4} {s.gp:<4} "
                  f"{s.ppg:>5.1f} {s.rpg:>5.1f} {s.apg:>5.1f} {s.fg_pct:>6.1f}{champ}{mvp}")


def view_league_leaders(league: League):
    header(f"LEAGUE LEADERS — Season {league.current_season}", "gold")
    all_players = [(p, t) for t in league.teams for p in t.roster if p.current.gp > 0]
    if not all_players:
        print("\n  No games played yet.")
        pause(); return
    cats = [
        ("Points Per Game",   lambda p: p.current.ppg, "{:.1f}"),
        ("Rebounds Per Game", lambda p: p.current.rpg, "{:.1f}"),
        ("Assists Per Game",  lambda p: p.current.apg, "{:.1f}"),
        ("Field Goal %",      lambda p: p.current.fg_pct if p.current.fga >= 30 else -1, "{:.1f}%"),
        ("3-Point %",         lambda p: p.current.tp_pct if p.current.tpa >= 15 else -1, "{:.1f}%"),
    ]
    for title, key, fmt in cats:
        subheader(title)
        ranked = [x for x in all_players if key(x[0]) >= 0]
        ranked.sort(key=lambda x: key(x[0]), reverse=True)
        for i, (p, t) in enumerate(ranked[:5], 1):
            marker = c("gold", " ★") if t.is_user else ""
            print(f"  {i}. {p.name:<22} {t.short_colored():<30}  "
                  f"{fmt.format(key(p))}{marker}")
    pause()


def view_career_leaders(league: League):
    header("CAREER LEADERS (Active + Retired)", "gold")
    # Collect all players across history
    all_players: List[Tuple[Player, Optional[Team]]] = []
    for t in league.teams:
        for p in t.roster:
            all_players.append((p, t))
    for p in league.free_agents:
        all_players.append((p, None))
    # Also include retired players from HOF
    if not all_players:
        print("\n  No data yet.")
        pause(); return

    categories = [
        ("Career Points",  lambda p: p.career_totals()["pts"], "{}"),
        ("Career Rebounds", lambda p: p.career_totals()["reb"], "{}"),
        ("Career Assists", lambda p: p.career_totals()["ast"], "{}"),
        ("Career PPG (min 3 seasons)",
            lambda p: p.career_totals()["ppg"] if p.career_totals()["seasons"] >= 3 else -1, "{:.1f}"),
        ("Championships Won", lambda p: p.championships, "{}"),
        ("MVPs", lambda p: p.mvp_awards, "{}"),
    ]
    for title, keyfn, fmt in categories:
        subheader(title)
        ranked = [(p, t) for p, t in all_players if keyfn(p) not in (-1, 0)]
        ranked.sort(key=lambda x: keyfn(x[0]), reverse=True)
        for i, (p, t) in enumerate(ranked[:7], 1):
            team_str = t.short_colored() if t else c("silver", "(FA)")
            marker = c("gold", " ★") if t and t.is_user else ""
            print(f"  {i}. {p.name:<22} {team_str:<30}  {fmt.format(keyfn(p))}{marker}")
    pause()


def view_hall_of_fame(league: League):
    header("HALL OF FAME", "gold")
    if not league.hall_of_fame:
        print("\n  No one has been inducted yet.\n")
        pause(); return
    print(f"\n  {'NAME':<22} {'POS':<4} {'SEASONS':<8} {'PPG':>5} {'RPG':>5} {'APG':>5}  "
          f"{'RINGS':>6} {'MVPS':>5}  RETIRED")
    for entry in sorted(league.hall_of_fame,
                        key=lambda e: (e.championships, e.career_points), reverse=True):
        print(f"  {entry.name:<22} {entry.position:<4} {entry.seasons:<8} "
              f"{entry.ppg:>5.1f} {entry.rpg:>5.1f} {entry.apg:>5.1f}  "
              f"{entry.championships:>6} {entry.mvp_awards:>5}  S{entry.retired_season}")
    pause()


def view_franchise_history(league: League):
    header("FRANCHISE HISTORY", "gold")
    for t in sorted(league.teams, key=lambda t: t.championships, reverse=True):
        rings = "🏆 " * t.championships if t.championships else ""
        total = t.all_time_wins + t.all_time_losses
        pct = t.all_time_wins / total if total else 0
        marker = c("gold", " ★") if t.is_user else ""
        print(f"  {t.colored():<40} {t.championships} titles  "
              f"{t.all_time_wins}-{t.all_time_losses} all-time ({pct:.3f}){marker}")
        if rings:
            print(f"     {rings}")
    pause()


def view_power_rankings(league: League):
    """Rank teams by a weighted formula — win pct + recent form + point diff + OVR."""
    header(f"POWER RANKINGS — Week {league.current_week}", "gold")

    # Compute recent form (last 5 games) for each team
    last5 = {t.id: [] for t in league.teams}
    for g in league.schedule:
        if not g.played:
            continue
        home = league.teams[g.home_idx]
        away = league.teams[g.away_idx]
        home_won = g.home_score > g.away_score
        last5[home.id].append(1 if home_won else 0)
        last5[away.id].append(0 if home_won else 1)
    for k in last5:
        last5[k] = last5[k][-5:]

    def power_score(t: Team) -> float:
        gp = t.wins + t.losses
        win_pct = t.win_pct
        recent_form = sum(last5[t.id]) / 5 if last5[t.id] else 0
        point_diff = (t.points_for - t.points_against) / max(1, gp)
        return win_pct * 100 + recent_form * 50 + point_diff * 2 + t.overall * 0.5

    ranked = sorted(league.teams, key=power_score, reverse=True)

    print(f"\n  {'#':<3} {'TEAM':<32} {'REC':<8} {'DIFF':<6} {'OVR':<4} "
          f"{'LAST 5':<8} {'SCORE':>6}")
    print("  " + "-" * 78)

    for i, t in enumerate(ranked, 1):
        gp = t.wins + t.losses
        pd = (t.points_for - t.points_against) / max(1, gp)
        form_str = "".join("W" if w else "L" for w in last5[t.id])
        form_str = form_str.ljust(5, "·")
        marker = c("gold", " ★") if t.is_user else ""
        form_colored = ""
        for ch in form_str:
            if ch == "W": form_colored += c("green", ch)
            elif ch == "L": form_colored += c("red", ch)
            else: form_colored += c("silver", ch)
        print(f"  {i:<3} {t.colored():<42} {t.wins}-{t.losses:<4}  "
              f"{pd:>+5.1f}  {t.overall:<4} {form_colored}   "
              f"{power_score(t):>5.1f}{marker}")

    print(c("silver", "\n  Score = WinPct·100 + LastFive·50 + PointDiff·2 + OVR·0.5"))
    pause()


def view_injury_report(league: League):
    """League-wide injury report."""
    header("INJURY REPORT", "crimson")
    injured = []
    for t in league.teams:
        for p in t.roster:
            if p.injured_games_left > 0:
                injured.append((t, p))

    if not injured:
        print(c("green", "\n  No injuries reported across the league.\n"))
        pause(); return

    print(f"\n  {len(injured)} player(s) currently injured:\n")
    print(f"  {'TEAM':<34} {'PLAYER':<22} {'POS':<4} {'OUT':<5} INJURY")
    print("  " + "-" * 78)
    injured.sort(key=lambda tp: -tp[1].injured_games_left)
    for t, p in injured:
        marker = c("gold", " ★") if t.is_user else ""
        print(f"  {t.short_colored():<44} {p.name:<22} {p.position:<4} "
              f"{p.injured_games_left:<5} {p.injury_description}{marker}")
    pause()


# =====================================================================
# PLAYING GAMES
# =====================================================================
def simulate_next_game(league: League, mode: str = "quick"):
    user_idx = league.user_idx
    games = [g for g in league.schedule if g.week == league.current_week and not g.played]
    user_game = next((g for g in games if user_idx in (g.home_idx, g.away_idx)), None)

    if user_game is None:
        for g in games:
            if not g.played:
                play_game(league, g, mode="quick")
        _advance_week(league)
        return

    if mode == "watch":
        home = league.teams[user_game.home_idx]
        away = league.teams[user_game.away_idx]
        clear()
        header(f"WEEK {league.current_week} — GAME DAY", "gold")
        # Logos side by side
        _display_logos_side_by_side(away, home)
        print(f"\n   {away.colored()}  (OVR {away.overall}, {away.wins}-{away.losses})")
        print(f"            {c('silver', 'vs')}")
        print(f"   {home.colored()}  (OVR {home.overall}, {home.wins}-{home.losses})")
        time.sleep(1.6)

    play_game(league, user_game, mode=mode)

    for g in games:
        if not g.played:
            play_game(league, g, mode="quick")
    _advance_week(league)


def _display_logos_side_by_side(left: Team, right: Team, indent: str = "      "):
    """Render two logos on the same lines, left and right with 'vs' centered."""
    left_lines = left.get_logo()
    right_lines = right.get_logo()
    max_lines = max(len(left_lines), len(right_lines))
    max_left_w = max((len(l) for l in left_lines), default=0)
    gap = "   vs   "
    center = (max_lines) // 2
    print()
    for i in range(max_lines):
        l = left_lines[i] if i < len(left_lines) else ""
        r = right_lines[i] if i < len(right_lines) else ""
        sep = gap if i == center else " " * len(gap)
        left_colored = f"{COLORS.get(left.color, '')}{BOLD}{l.ljust(max_left_w)}{RESET}"
        right_colored = f"{COLORS.get(right.color, '')}{BOLD}{r}{RESET}"
        print(f"{indent}{left_colored}{sep}{right_colored}")


def _advance_week(league: League):
    # Auto-practice at end of each week: small stat drift (simulates training)
    weekly_practice(league)
    league.training_used_this_week = False
    league.current_week += 1
    if league.current_week > league.total_weeks():
        league.season_complete = True


def simulate_week(league: League):
    games = [g for g in league.schedule if g.week == league.current_week and not g.played]
    for g in games:
        play_game(league, g, mode="quick")
    _advance_week(league)


def simulate_to_end(league: League):
    while not league.season_complete:
        simulate_week(league)
    print(c("green", "\n  ✓ Regular season complete."))
    time.sleep(1)

# =====================================================================
# PLAYOFFS
# =====================================================================
def num_playoff_teams(league: League) -> int:
    return min(8, max(4, len(league.teams) // 2))


def start_playoffs(league: League):
    sorted_teams = sorted(league.teams,
                          key=lambda t: (t.win_pct, t.points_for - t.points_against),
                          reverse=True)
    n_p = num_playoff_teams(league)
    seeds = sorted_teams[:n_p]

    for t in seeds:
        t.playoff_appearances += 1

    header("🏆  PLAYOFFS  🏆", "gold")
    print(f"\n  Top {n_p} teams:\n")
    for i, t in enumerate(seeds, 1):
        marker = c("gold", " ← YOU") if t.is_user else ""
        print(f"   #{i} seed: {t.colored()}  ({t.wins}-{t.losses}){marker}")
    pause()

    # Bracket: single-elim, #1 vs #N, #2 vs #N-1, etc.
    rounds = []
    current = seeds[:]
    round_num = 1
    while len(current) > 1:
        next_round = []
        pairs = []
        for i in range(len(current) // 2):
            pairs.append((current[i], current[-(i + 1)]))
        round_name = {
            1: "Quarterfinals" if len(current) == 8 else
               "Semifinals" if len(current) == 4 else
               "Round 1",
            2: "Semifinals" if len(current) == 4 else "Round 2",
            3: "FINALS" if len(current) == 2 else "Conference Finals",
        }.get(round_num, f"Round {round_num}")
        if len(current) == 2:
            round_name = "FINALS"
        elif len(current) == 4:
            round_name = "Semifinals"
        elif len(current) == 8:
            round_name = "Quarterfinals"

        best_of = 3 if round_num == 1 and len(current) >= 8 else (5 if len(current) > 2 else 7)
        if len(current) == 2:
            best_of = 7

        header(f"🏆  {round_name}  🏆", "gold")
        for a, b in pairs:
            print(f"   {a.colored()} vs {b.colored()}")
        pause()

        for a, b in pairs:
            winner = run_series(league, a, b, best_of=best_of,
                                title=f"{round_name}: {a.name} vs {b.name}")
            next_round.append(winner)
        current = next_round
        round_num += 1

    champ = current[0]
    league.champion_idx = league.teams.index(champ)
    champ.championships += 1
    celebrate_champion(champ, league)


def run_series(league: League, a: Team, b: Team, best_of: int, title: str) -> Team:
    header(title, "gold")
    needed = best_of // 2 + 1
    a_wins, b_wins = 0, 0
    game_num = 1
    user_involved = a.is_user or b.is_user
    while a_wins < needed and b_wins < needed:
        home, away = (a, b) if game_num % 2 == 1 else (b, a)
        print(f"\n{BOLD}Game {game_num}:{RESET} {away.short_colored()} @ {home.short_colored()}")

        if user_involved:
            print("   1) Watch this game")
            print("   2) Quick sim (instant)")
            ch = prompt_int("Mode", 1, 2, default=2)
            if ch == 1:
                mode = "watch"
            else:
                mode = "quick"
        else:
            mode = "quick"

        time.sleep(0.5)
        if mode == "watch":
            sp_choice = prompt_int("Speed (1=Fast, 2=Medium, 3=Slow)", 1, 3, default=2)
            speed = {1: "fast", 2: "medium", 3: "slow"}[sp_choice]
            hs, as_, box = simulate_game_animated(home, away, speed=speed)
        else:
            hs, as_, box = simulate_game_fast(home, away)

        apply_box_score(home, box, league.current_season)
        apply_box_score(away, box, league.current_season)

        winner = home if hs > as_ else away
        if winner is a: a_wins += 1
        else: b_wins += 1

        if mode != "watch":
            print(f"   Final: {away.short_colored()} {as_}  —  {home.short_colored()} {hs}")
        else:
            _show_post_game_summary(home, away, hs, as_, box)

        print(c("silver", f"   Series: {a.name} {a_wins}, {b.name} {b_wins}"))
        game_num += 1
        if not user_involved:
            time.sleep(0.5)
        else:
            pause()

    winner = a if a_wins > b_wins else b
    print(c("gold", f"\n  🏆 {winner.full_name} wins the series "
                   f"{max(a_wins, b_wins)}-{min(a_wins, b_wins)}!"))
    pause()
    return winner


def celebrate_champion(champ: Team, league: League):
    clear()
    stars = "★ " * 30
    print(c("gold", f"\n{stars}"))
    header(f"🏆  SEASON {league.current_season} CHAMPIONS  🏆", "gold")
    print(c(champ.color, f"\n{BOLD}        {champ.full_name.upper()}{RESET}"))
    print(c("gold", f"\n{stars}\n"))
    if champ.is_user:
        print(c("gold", f"{BOLD}    CONGRATULATIONS — YOU ARE THE CHAMPION!{RESET}\n"))
    else:
        print(c("silver", f"    {champ.full_name} claim the title. Next year...\n"))

    # Finals MVP: player on champion with most points in playoffs (approx)
    mvp = max(champ.roster, key=lambda p: p.current.pts)
    print(f"  {c('gold', 'Finals MVP:')} {mvp.name} — "
          f"{mvp.current.ppg:.1f} ppg, {mvp.current.rpg:.1f} rpg, {mvp.current.apg:.1f} apg")
    print(f"\n  Championships by {champ.name}: {champ.championships}")
    pause()

# =====================================================================
# LEAGUE SETUP
# =====================================================================
def create_user_team(league: League) -> Team:
    header("CREATE YOUR TEAM", "teal")
    city = prompt("Enter your city (e.g., 'Los Angeles')") or "Hometown"
    name = prompt("Enter your team nickname (e.g., 'Lightning')") or "Heroes"

    subheader("Choose your team color")
    color_list = list(COLORS.keys())
    for i, col in enumerate(color_list, 1):
        swatch = c(col, "████████")
        print(f"  {i:>2}. {swatch} {col}")
    choice = prompt_int("Pick a color number", 1, len(color_list))
    color = color_list[choice - 1]

    team = Team(id=1, name=name, city=city, color=color, is_user=True)
    print(f"\n{c(color, f'{BOLD}Welcome to {team.full_name}!{RESET}')}")
    pause()
    return team


def create_ai_teams(user_team: Team, num_teams: int, league: League) -> List[Team]:
    used_cities = {user_team.city}
    used_colors = {user_team.color}
    pool = [t for t in TEAM_NAMES if t[0] not in used_cities]
    random.shuffle(pool)

    teams = []
    i = 0
    for k in range(num_teams - 1):
        city, name = pool[i % len(pool)]
        i += 1
        # Find unused color
        avail = [cc for cc in COLORS if cc not in used_colors]
        if avail:
            color = random.choice(avail)
        else:
            color = random.choice(list(COLORS.keys()))
        used_colors.add(color)
        teams.append(Team(id=k + 2, name=name, city=city, color=color))
    return teams


def setup_divisions(league: League, num_divisions: int):
    header("CONFIGURE DIVISIONS", "teal")
    n = len(league.teams)
    if num_divisions == 1:
        div_names = ["Main Division"]
    elif num_divisions == 2:
        div_names = ["Eastern", "Western"]
    elif num_divisions == 3:
        div_names = ["North", "Central", "South"]
    elif num_divisions == 4:
        div_names = ["Atlantic", "Central", "Pacific", "Mountain"]
    else:
        div_names = [f"Division {i+1}" for i in range(num_divisions)]

    if yn("Auto-assign teams to divisions?", default_yes=True):
        team_ids = [t.id for t in league.teams]
        random.shuffle(team_ids)
        league.divisions = []
        for i, dn in enumerate(div_names):
            members = team_ids[i::num_divisions]
            league.divisions.append(Division(id=i, name=dn, team_ids=members))
            for tid in members:
                for t in league.teams:
                    if t.id == tid:
                        t.division_id = i
    else:
        # Manual assignment
        league.divisions = [Division(id=i, name=dn) for i, dn in enumerate(div_names)]
        print("\n  Assigning teams to divisions:")
        for t in league.teams:
            print(f"\n  Team: {t.colored()}")
            for i, d in enumerate(league.divisions, 1):
                print(f"    {i}. {d.name} ({len(d.team_ids)} teams)")
            choice = prompt_int("Division", 1, num_divisions)
            d = league.divisions[choice - 1]
            d.team_ids.append(t.id)
            t.division_id = d.id

    subheader("Divisions set!")
    for d in league.divisions:
        print(f"\n  {BOLD}{d.name}{RESET}")
        for tid in d.team_ids:
            t = next(tt for tt in league.teams if tt.id == tid)
            print(f"    {t.colored()}")
    pause()

# =====================================================================
# MENUS
# =====================================================================
def team_management_menu(league: League):
    while True:
        clear()
        user = league.user_team()
        header(f"TEAM MANAGEMENT — {user.full_name}", user.color)
        user.print_logo("   ")
        print(f"\n  Roster: {len(user.roster)}/{MAX_ROSTER}   Team OVR: {user.overall}")
        training_tag = c("silver", " (used this week)") if league.training_used_this_week else ""

        print(f"\n  {BOLD}ROSTER{RESET}")
        print("   1) View Roster (detailed, sortable)")
        print("   2) View Player Detail / Career")
        print("   3) Edit Player Names")
        print("   4) Create Custom Player")

        print(f"\n  {BOLD}TRANSACTIONS{RESET}")
        print("   5) Propose Trade")
        print("   6) Sign Free Agent")
        print("   7) Release Player")

        print(f"\n  {BOLD}DEVELOPMENT{RESET}")
        print(f"   8) Focus Training{training_tag}")

        print(f"\n  {BOLD}BRANDING{RESET}")
        print("   9) Edit Team Logo")

        print(f"\n   0) Back")

        choice = prompt("Choose").strip()
        if choice == "1": view_roster(league)
        elif choice == "2": view_player_detail_ui(league)
        elif choice == "3": edit_player_name_ui(league)
        elif choice == "4": create_custom_player_ui(league)
        elif choice == "5": propose_trade_ui(league)
        elif choice == "6": view_free_agents_ui(league)
        elif choice == "7": release_player_ui(league)
        elif choice == "8": train_player_ui(league)
        elif choice == "9": edit_team_logo_ui(league)
        elif choice == "0": return
        else:
            print(c("red", "  Invalid choice."))
            time.sleep(0.6)


def scout_other_teams_ui(league: League):
    """Browse other teams' rosters to strategize trades and scout opponents."""
    user = league.user_team()
    while True:
        clear()
        header("SCOUTING — View Other Teams", "teal")
        print(c("silver", "\n  Study rival rosters to plan trades and identify weaknesses.\n"))

        # Build list of other teams with quick stats
        others = [t for t in league.teams if not t.is_user]
        sorted_others = sorted(others, key=lambda t: t.overall, reverse=True)

        print(f"  {'#':<3} {'TEAM':<32} {'OVR':<4} {'REC':<8} {'DIV':<8} ROSTER")
        print("  " + "-" * 72)
        for i, t in enumerate(sorted_others, 1):
            div = league.team_division(t)
            div_name = div.name[:7] if div else ""
            inj = sum(1 for p in t.roster if p.injured_games_left > 0)
            inj_tag = c("red", f" ({inj} inj)") if inj else ""
            print(f"  {i:<3} {t.colored():<42} {t.overall:<4} "
                  f"{t.wins}-{t.losses:<5} {div_name:<8} "
                  f"{len(t.roster)}/{MAX_ROSTER}{inj_tag}")

        print(f"\n  {'#':<3} Select a team to view its roster")
        print(f"   C) Compare two teams side-by-side")
        print(f"   Q) Back to main menu")

        raw = prompt("Choose").strip().lower()
        if raw in ("q", ""):
            return
        if raw == "c":
            compare_two_teams_ui(league)
            continue
        try:
            n = int(raw)
            if 1 <= n <= len(sorted_others):
                view_other_team_roster(league, sorted_others[n - 1])
        except ValueError:
            print(c("red", "  Invalid input."))
            time.sleep(0.6)


def view_other_team_roster(league: League, team: Team):
    """View one rival team's detailed roster with sort options."""
    user = league.user_team()
    current_sort = "o"
    while True:
        clear()
        header(f"SCOUTING — {team.full_name}", team.color)
        team.print_logo("   ")
        div = league.team_division(team)
        div_name = div.name if div else "—"
        inj_count = sum(1 for p in team.roster if p.injured_games_left > 0)
        inj_str = c("red", f"  Injured: {inj_count}") if inj_count else ""
        print(f"\n  Record: {team.wins}-{team.losses} ({team.win_pct:.3f})   "
              f"Overall: {c('gold', str(team.overall))}   "
              f"Division: {div_name}{inj_str}")

        # Position breakdown (helps spot trade targets)
        pos_counts = team.position_needs()
        pos_line = "  Positions: " + "  ".join(
            f"{pos}:{c('green' if pos_counts[pos]>=2 else 'red' if pos_counts[pos]==0 else 'yellow', str(pos_counts[pos]))}"
            for pos in POSITIONS
        )
        print(pos_line)

        sorted_roster, sort_label = sort_players(team.roster, current_sort)
        starters = team.starters()

        print(f"\n    {'POS':<4} {'#':<4} {'NAME':<22} {'AGE':<4} {'OVR':<4} {'POT':<4}  "
              f"{'PPG':>5} {'RPG':>5} {'APG':>5} {'FG%':>5}")
        print("  " + "-" * 82)
        for p in sorted_roster:
            role = c("gold", "S") if p in starters else " "
            if p.injured_games_left > 0:
                role = c("red", "🩹")
            star = c("gold", "★") if p.overall >= 85 else " "
            rookie_tag = c("teal", " R") if p.is_rookie else ""
            # Trade value hint (same formula as trade_value)
            tv = trade_value(p)
            print(f"{role}{p.position:<4} #{p.jersey:<3} {p.name:<22}{rookie_tag} "
                  f"{p.age:<4} {star}{p.overall:<3} {p.potential:<4}  "
                  f"{p.current.ppg:>5.1f} {p.current.rpg:>5.1f} {p.current.apg:>5.1f} "
                  f"{p.current.fg_pct:>5.1f}")

        # Detailed ratings
        subheader("Detailed Ratings")
        print(f"  {'NAME':<22} {'SHT':>4} {'3PT':>4} {'PAS':>4} {'REB':>4} "
              f"{'DEF':>4} {'SPD':>4} {'TV':>5}")
        for p in sorted_roster:
            tv = trade_value(p)
            print(f"  {p.name:<22} {p.shooting:>4} {p.three_point:>4} "
                  f"{p.passing:>4} {p.rebounding:>4} {p.defense:>4} {p.speed:>4} "
                  f"{tv:>5.1f}")
        print(c("silver", "\n  TV = Trade Value (used by the AI to evaluate offers)"))

        print(f"\n  Sorted by: {c('gold', sort_label)}")
        print(f"  Sort: {sort_menu_str()}")
        print(f"\n  T) Open trade proposal with {team.short_colored()}")
        print(f"  Q) Back")
        raw = prompt("Enter letter to re-sort, T to trade, Q to go back").strip().lower()
        if raw in ("q", ""):
            return
        if raw == "t":
            propose_trade_with_team(league, team)
            continue
        if raw in SORT_FUNCS:
            current_sort = raw


def propose_trade_with_team(league: League, partner: Team):
    """Jump straight into a trade proposal with a specific team."""
    user = league.user_team()
    if partner is user:
        print(c("red", "  Can't trade with yourself."))
        time.sleep(0.6); return

    clear()
    header(f"PROPOSE TRADE — {user.short_colored()} ↔ {partner.short_colored()}", "teal")

    # Choose players to offer (from user)
    subheader(f"Your roster — Pick players to OFFER")
    user_sorted = sorted(user.roster, key=lambda p: p.overall, reverse=True)
    for i, p in enumerate(user_sorted, 1):
        print(f"    {i}. {p.position:<2} {p.name:<22} age {p.age}  OVR {p.overall}  "
              f"val {trade_value(p):.1f}")
    raw = prompt("Enter player numbers separated by commas (e.g., '1,3')")
    try:
        idxs = [int(x.strip()) - 1 for x in raw.split(",") if x.strip()]
        giving = [user_sorted[i] for i in idxs if 0 <= i < len(user_sorted)]
    except Exception:
        print(c("red", "Invalid input."))
        pause(); return
    if not giving or len(giving) > 3:
        print(c("red", "Must select 1-3 players to offer."))
        pause(); return

    subheader(f"{partner.full_name} roster — Pick players to REQUEST")
    their_sorted = sorted(partner.roster, key=lambda p: p.overall, reverse=True)
    for i, p in enumerate(their_sorted, 1):
        print(f"    {i}. {p.position:<2} {p.name:<22} age {p.age}  OVR {p.overall}  "
              f"val {trade_value(p):.1f}")
    raw = prompt("Enter player numbers (e.g., '1,3')")
    try:
        idxs = [int(x.strip()) - 1 for x in raw.split(",") if x.strip()]
        receiving = [their_sorted[i] for i in idxs if 0 <= i < len(their_sorted)]
    except Exception:
        print(c("red", "Invalid input."))
        pause(); return
    if not receiving or len(receiving) > 3:
        print(c("red", "Must request 1-3 players."))
        pause(); return

    # Review
    subheader("Trade proposal")
    v_give = sum(trade_value(p) for p in giving)
    v_recv = sum(trade_value(p) for p in receiving)
    print(f"\n  {user.colored()} sends:")
    for p in giving:
        print(f"    {p.position:<2} {p.name} (OVR {p.overall}, val {trade_value(p):.1f})")
    print(f"  {c('silver', 'Total value offered:')} {v_give:.1f}\n")
    print(f"  {partner.colored()} sends:")
    for p in receiving:
        print(f"    {p.position:<2} {p.name} (OVR {p.overall}, val {trade_value(p):.1f})")
    print(f"  {c('silver', 'Total value received:')} {v_recv:.1f}")

    new_user_size = len(user.roster) - len(giving) + len(receiving)
    if new_user_size < MIN_ROSTER or new_user_size > MAX_ROSTER:
        print(c("red", f"\n  Your roster would be {new_user_size} ({MIN_ROSTER}-{MAX_ROSTER} required)."))
        pause(); return

    if not yn("Submit this offer?"):
        return

    accept, reason = ai_eval_trade(partner, receiving, giving)
    time.sleep(1.0)
    print(c("silver", "\n  Evaluating..."))
    time.sleep(1.0)
    if accept:
        print(c("green", f"  ✓ {partner.full_name} ACCEPTS the trade!"))
        for p in giving:
            user.roster.remove(p); partner.roster.append(p)
            p.current.team = partner.full_name
        for p in receiving:
            partner.roster.remove(p); user.roster.append(p)
            p.current.team = user.full_name
        ensure_unique_jerseys(user)
        ensure_unique_jerseys(partner)
    else:
        print(c("red", f"  ✗ {partner.full_name} REJECTS: {reason}"))
    pause()


def compare_two_teams_ui(league: League):
    """Side-by-side comparison of two teams."""
    clear()
    header("TEAM COMPARISON", "teal")
    others = [t for t in league.teams if not t.is_user]
    user = league.user_team()

    # Pick team A (default: user)
    print(c("silver", "\n  Default: compare your team vs another."))
    print("   1) Your team vs another")
    print("   2) Any two teams")
    ch = prompt_int("Choose", 1, 2, default=1)

    if ch == 1:
        team_a = user
    else:
        all_teams = league.teams[:]
        for i, t in enumerate(all_teams, 1):
            print(f"    {i}. {t.colored()}")
        idx = prompt_int("Select first team", 1, len(all_teams))
        team_a = all_teams[idx - 1]

    # Pick team B
    candidates = [t for t in league.teams if t is not team_a]
    for i, t in enumerate(candidates, 1):
        print(f"    {i}. {t.colored()}")
    idx = prompt_int("Select team to compare", 1, len(candidates))
    team_b = candidates[idx - 1]

    # Display side by side
    clear()
    header(f"{team_a.name} vs {team_b.name}", "gold")

    def line(label, val_a, val_b, better_high=True):
        if better_high:
            a_color = "green" if val_a > val_b else "red" if val_a < val_b else "silver"
            b_color = "green" if val_b > val_a else "red" if val_b < val_a else "silver"
        else:
            a_color = "green" if val_a < val_b else "red" if val_a > val_b else "silver"
            b_color = "green" if val_b < val_a else "red" if val_b > val_a else "silver"
        va = f"{val_a:>10}" if not isinstance(val_a, float) else f"{val_a:>10.2f}"
        vb = f"{val_b:>10}" if not isinstance(val_b, float) else f"{val_b:>10.2f}"
        print(f"  {label:<22}  {c(a_color, va)}   vs   {c(b_color, vb)}")

    print(f"\n  {'':<22}  {team_a.colored():>20}        {team_b.colored()}")
    print("  " + "-" * 70)
    line("Overall", team_a.overall, team_b.overall)
    line("Wins", team_a.wins, team_b.wins)
    line("Losses", team_a.losses, team_b.losses, better_high=False)
    line("Win %", round(team_a.win_pct, 3), round(team_b.win_pct, 3))
    gp_a = team_a.wins + team_a.losses
    gp_b = team_b.wins + team_b.losses
    ppg_a = team_a.points_for / gp_a if gp_a else 0
    ppg_b = team_b.points_for / gp_b if gp_b else 0
    papg_a = team_a.points_against / gp_a if gp_a else 0
    papg_b = team_b.points_against / gp_b if gp_b else 0
    line("Points For (avg)", round(ppg_a, 1), round(ppg_b, 1))
    line("Points Against (avg)", round(papg_a, 1), round(papg_b, 1), better_high=False)
    line("Championships", team_a.championships, team_b.championships)

    # Position-by-position best player at each position
    subheader("Starting Five (by position)")
    starters_a = {p.position: p for p in team_a.starters()}
    starters_b = {p.position: p for p in team_b.starters()}
    for pos in POSITIONS:
        pa = starters_a.get(pos)
        pb = starters_b.get(pos)
        name_a = f"{pa.name} (OVR {pa.overall})" if pa else "—"
        name_b = f"{pb.name} (OVR {pb.overall})" if pb else "—"
        if pa and pb:
            if pa.overall > pb.overall:
                name_a = c("green", name_a); name_b = c("red", name_b)
            elif pb.overall > pa.overall:
                name_a = c("red", name_a); name_b = c("green", name_b)
        print(f"  {pos:<4} {name_a:<36}   vs   {name_b}")

    # Average ratings by skill
    subheader("Team Skill Averages (top 5)")
    def avg_skill(team, skill):
        top5 = team.starters()
        if not top5: return 0
        return sum(getattr(p, skill) for p in top5) / len(top5)

    for skill in ["shooting", "three_point", "passing", "rebounding", "defense", "speed"]:
        a_val = avg_skill(team_a, skill)
        b_val = avg_skill(team_b, skill)
        line(STAT_LABEL[skill], round(a_val, 1), round(b_val, 1))

    pause()


def season_menu(league: League):
    while True:
        clear()
        user = league.user_team()
        header(f"SEASON {league.current_season} — Week {league.current_week} — {user.full_name}",
               user.color if user.is_user else "gold")
        print(f"  Record: {user.wins}-{user.losses}  |  Team OVR: {user.overall}  |  "
              f"Roster: {len(user.roster)}/{MAX_ROSTER}")

        if not league.season_complete:
            next_game = next((g for g in league.schedule
                              if g.week == league.current_week and not g.played
                              and league.user_idx in (g.home_idx, g.away_idx)), None)
            if next_game:
                home = league.teams[next_game.home_idx]
                away = league.teams[next_game.away_idx]
                opp = home if away.is_user else away
                loc = "vs" if home.is_user else "@"
                print(f"  Next game: {loc} {opp.colored()}  "
                      f"(OVR {opp.overall}, {opp.wins}-{opp.losses})")
        else:
            print(c("gold", "  ⭐ Regular season complete! Ready for playoffs."))

        print(f"\n  {BOLD}GAME{RESET}")
        if not league.season_complete:
            print("   1) 🏀 Watch Next Game (animated)")
            print("   2) Simulate Next Game (quick)")
            print("   3) Simulate Week")
            print("   4) Simulate Rest of Season")
        else:
            print(c("gold", "   8) Start Playoffs 🏆"))
        print(f"\n  {BOLD}INFO{RESET}")
        print("   5) View Schedule")
        print("   6) View Standings")
        print("   7) View League Leaders")
        print(f"\n  {BOLD}TEAM{RESET}")
        print("   T) Team Management (Roster, Trades, Free Agents)")
        print("   V) View Other Teams (Scouting)")
        print("   H) Hall of Fame / Franchise History / Career Leaders")
        print(f"\n  {BOLD}SYSTEM{RESET}")
        print("   S) Save Game (choose slot)")
        print("   L) Load Saved Game")
        print("   Q) Save & Quit")

        choice = prompt("Choose").strip().upper()
        if choice == "1" and not league.season_complete:
            simulate_next_game(league, mode="watch")
        elif choice == "2" and not league.season_complete:
            simulate_next_game(league, mode="quick")
        elif choice == "3" and not league.season_complete:
            simulate_week(league)
        elif choice == "4" and not league.season_complete:
            simulate_to_end(league)
        elif choice == "5": view_schedule(league)
        elif choice == "6": view_standings(league)
        elif choice == "7": view_league_leaders(league)
        elif choice == "8" and league.season_complete:
            start_playoffs(league)
            if league.champion_idx is not None:
                return
        elif choice == "T": team_management_menu(league)
        elif choice == "V": scout_other_teams_ui(league)
        elif choice == "H": history_menu(league)
        elif choice == "S": save_slot_ui(league)
        elif choice == "L":
            new_league_obj = load_slot_ui()
            if new_league_obj is not None:
                # Switch to the loaded league
                league.__dict__.update(new_league_obj.__dict__)
        elif choice == "Q":
            save_game(league, slot=DEFAULT_SLOT); sys.exit(0)
        else:
            print(c("red", "  Invalid choice."))
            time.sleep(0.6)


def history_menu(league: League):
    while True:
        clear()
        header("HISTORY & RECORDS", "gold")
        print("   1) Hall of Fame")
        print("   2) Career Leaders (Active)")
        print("   3) Franchise History")
        print("   4) Power Rankings")
        print("   5) Injury Report")
        print("   6) Back")
        choice = prompt("Choose").strip()
        if choice == "1": view_hall_of_fame(league)
        elif choice == "2": view_career_leaders(league)
        elif choice == "3": view_franchise_history(league)
        elif choice == "4": view_power_rankings(league)
        elif choice == "5": view_injury_report(league)
        elif choice == "6": return
        else:
            print(c("red", "  Invalid.")); time.sleep(0.5)

# =====================================================================
# SAVE / LOAD (multiple slots)
# =====================================================================
SAVE_DIR = "."  # current working directory
SAVE_PREFIX = "hardwood_save"
SAVE_EXT = ".json"
DEFAULT_SLOT = "autosave"

def _slot_path(slot_name: str) -> str:
    """Return the filepath for a given save slot."""
    # sanitize: keep alphanumeric, dash, underscore, space
    safe = "".join(ch for ch in slot_name if ch.isalnum() or ch in "-_ ")
    safe = safe.replace(" ", "_").lower() or "autosave"
    return os.path.join(SAVE_DIR, f"{SAVE_PREFIX}_{safe}{SAVE_EXT}")


def list_save_slots() -> List[Tuple[str, str, dict]]:
    """Return a list of (slot_name, filepath, metadata) for all save files
    in the current directory. metadata has 'current_season', 'current_week', etc."""
    out = []
    if not os.path.isdir(SAVE_DIR):
        return out
    for fname in sorted(os.listdir(SAVE_DIR)):
        if not fname.startswith(SAVE_PREFIX + "_") or not fname.endswith(SAVE_EXT):
            continue
        slot = fname[len(SAVE_PREFIX) + 1:-len(SAVE_EXT)]
        full = os.path.join(SAVE_DIR, fname)
        meta = {}
        try:
            with open(full) as f:
                data = json.load(f)
            # Find user team name
            user_idx = data.get("user_idx", 0)
            user_team = None
            if 0 <= user_idx < len(data.get("teams", [])):
                t = data["teams"][user_idx]
                user_team = f"{t['city']} {t['name']}"
            meta = {
                "season": data.get("current_season", 1),
                "week": data.get("current_week", 1),
                "user_team": user_team or "Unknown",
                "teams_count": len(data.get("teams", [])),
                "mtime": os.path.getmtime(full),
            }
        except Exception:
            meta = {"error": True}
        out.append((slot, full, meta))
    # Also pick up legacy hardwood_save.json
    legacy = os.path.join(SAVE_DIR, "hardwood_save.json")
    if os.path.exists(legacy) and not any(p == legacy for _, p, _ in out):
        try:
            with open(legacy) as f:
                data = json.load(f)
            user_idx = data.get("user_idx", 0)
            user_team = None
            if 0 <= user_idx < len(data.get("teams", [])):
                t = data["teams"][user_idx]
                user_team = f"{t['city']} {t['name']}"
            meta = {
                "season": data.get("current_season", 1),
                "week": data.get("current_week", 1),
                "user_team": user_team or "Unknown",
                "teams_count": len(data.get("teams", [])),
                "mtime": os.path.getmtime(legacy),
            }
            out.append(("(legacy)", legacy, meta))
        except Exception:
            pass
    # Sort newest-first by mtime
    out.sort(key=lambda x: -x[2].get("mtime", 0))
    return out


def save_game(league: League, slot: Optional[str] = None):
    """Save to a named slot (or auto-save if not given)."""
    if slot is None:
        slot = DEFAULT_SLOT
    path = _slot_path(slot)
    data = {
        "teams": [t.to_dict() for t in league.teams],
        "divisions": [d.to_dict() for d in league.divisions],
        "schedule": [g.to_dict() for g in league.schedule],
        "free_agents": [p.to_dict() for p in league.free_agents],
        "current_season": league.current_season,
        "current_week": league.current_week,
        "season_complete": league.season_complete,
        "user_idx": league.user_idx,
        "next_player_id": league.next_player_id,
        "champion_idx": league.champion_idx,
        "hall_of_fame": [h.to_dict() for h in league.hall_of_fame],
        "training_used_this_week": league.training_used_this_week,
    }
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    print(c("green", f"\n  ✓ Saved to slot '{slot}'  ({path})"))
    time.sleep(0.9)


def load_game(slot_or_path: Optional[str] = None) -> Optional[League]:
    """Load from a slot name, a direct path, or the default autosave slot."""
    if slot_or_path is None:
        path = _slot_path(DEFAULT_SLOT)
        # Fall back to legacy file if autosave doesn't exist
        if not os.path.exists(path):
            legacy = os.path.join(SAVE_DIR, "hardwood_save.json")
            if os.path.exists(legacy):
                path = legacy
    elif os.path.exists(slot_or_path):
        # Direct path
        path = slot_or_path
    else:
        path = _slot_path(slot_or_path)
    if not os.path.exists(path):
        return None
    try:
        with open(path) as f:
            data = json.load(f)
        teams = [Team.from_dict(t) for t in data["teams"]]
        divisions = [Division.from_dict(d) for d in data.get("divisions", [])]
        schedule = [GameResult.from_dict(g) for g in data["schedule"]]
        fas = [Player.from_dict(p) for p in data.get("free_agents", [])]
        hof = [HallOfFameEntry.from_dict(h) for h in data.get("hall_of_fame", [])]
        return League(
            teams=teams, divisions=divisions, schedule=schedule,
            free_agents=fas,
            current_season=data.get("current_season", 1),
            current_week=data.get("current_week", 1),
            season_complete=data.get("season_complete", False),
            user_idx=data.get("user_idx", 0),
            next_player_id=data.get("next_player_id", 1000),
            champion_idx=data.get("champion_idx"),
            hall_of_fame=hof,
            training_used_this_week=data.get("training_used_this_week", False),
        )
    except Exception as e:
        print(c("red", f"  Failed to load save: {e}"))
        return None


def save_slot_ui(league: League):
    """Interactive save menu — save to an existing slot or a new one."""
    clear()
    header("SAVE GAME", "gold")
    slots = list_save_slots()
    print(f"\n  Your current game: Season {league.current_season}, "
          f"Week {league.current_week}, {league.user_team().full_name}")

    if slots:
        print(c("silver", "\n  Existing save slots:\n"))
        print(f"  {'#':<3} {'SLOT':<20} {'TEAM':<28} {'SEASON':<9} {'WEEK':<6} SAVED")
        print("  " + "-" * 76)
        for i, (slot, path, meta) in enumerate(slots, 1):
            if meta.get("error"):
                print(f"  {i:<3} {slot:<20} {c('red', '(corrupted)')}")
                continue
            from datetime import datetime
            t_str = datetime.fromtimestamp(meta["mtime"]).strftime("%Y-%m-%d %H:%M")
            print(f"  {i:<3} {slot:<20} {meta['user_team']:<28} "
                  f"S{meta['season']:<8} W{meta['week']:<5} {t_str}")

    print(f"\n  Options:")
    print(f"   N) Create a new slot (type 'N')")
    print(f"   Q) Cancel")
    if slots:
        print(f"   1-{len(slots)}) Overwrite that slot")

    raw = prompt("Choose").strip()
    if raw.lower() in ("q", "quit", ""):
        return
    if raw.lower() == "n":
        name = prompt("Slot name (letters/numbers/spaces)").strip()
        if not name:
            print(c("red", "  Cancelled."))
            time.sleep(0.6); return
        save_game(league, slot=name)
        return
    try:
        n = int(raw)
        if 1 <= n <= len(slots):
            slot, path, meta = slots[n - 1]
            if yn(f"Overwrite slot '{slot}'?", default_yes=False):
                if slot == "(legacy)":
                    save_game(league, slot="autosave")
                else:
                    save_game(league, slot=slot)
            return
    except ValueError:
        pass
    print(c("red", "  Invalid choice."))
    time.sleep(0.6)


def load_slot_ui() -> Optional[League]:
    """Interactive load menu — pick a slot to load from."""
    clear()
    header("LOAD GAME", "gold")
    slots = list_save_slots()
    if not slots:
        print(c("orange", "\n  No save files found."))
        pause(); return None

    print(f"\n  {'#':<3} {'SLOT':<20} {'TEAM':<28} {'SEASON':<9} {'WEEK':<6} SAVED")
    print("  " + "-" * 76)
    from datetime import datetime
    for i, (slot, path, meta) in enumerate(slots, 1):
        if meta.get("error"):
            print(f"  {i:<3} {slot:<20} {c('red', '(corrupted)')}")
            continue
        t_str = datetime.fromtimestamp(meta["mtime"]).strftime("%Y-%m-%d %H:%M")
        print(f"  {i:<3} {slot:<20} {meta['user_team']:<28} "
              f"S{meta['season']:<8} W{meta['week']:<5} {t_str}")

    print(f"\n   1-{len(slots)}) Load that slot")
    print(f"   D <#>) Delete a slot (e.g., 'D 2')")
    print(f"   Q) Cancel")

    while True:
        raw = prompt("Choose").strip()
        if raw.lower() in ("q", "quit", ""):
            return None
        if raw.lower().startswith("d"):
            parts = raw.split()
            if len(parts) == 2:
                try:
                    n = int(parts[1])
                    if 1 <= n <= len(slots):
                        slot, path, _ = slots[n - 1]
                        if yn(f"Permanently delete slot '{slot}'?", default_yes=False):
                            try:
                                os.remove(path)
                                print(c("green", f"  ✓ Deleted slot '{slot}'."))
                            except Exception as e:
                                print(c("red", f"  Error: {e}"))
                            time.sleep(0.9)
                            return load_slot_ui()
                        continue
                except ValueError:
                    pass
            print(c("red", "  Use 'D <number>', e.g., 'D 2'"))
            continue
        try:
            n = int(raw)
            if 1 <= n <= len(slots):
                slot, path, meta = slots[n - 1]
                league = load_game(path)
                if league:
                    print(c("green", f"\n  ✓ Loaded slot '{slot}'  "
                                    f"(Season {meta.get('season')})"))
                    time.sleep(0.9)
                    return league
                return None
        except ValueError:
            pass
        print(c("red", "  Invalid choice."))

# =====================================================================
# NEW LEAGUE / MAIN
# =====================================================================
def title_screen():
    clear()
    print(c("gold", f"""
{BOLD}
  ╔══════════════════════════════════════════════════════════════╗
  ║                                                              ║
  ║        🏀  H A R D W O O D   H E R O E S  🏀                 ║
  ║                                                              ║
  ║          A Basketball Dynasty Simulator                      ║
  ║                                                              ║
  ║        Build your franchise. Win championships.              ║
  ║        Develop stars. Become a legend.                       ║
  ║                                                              ║
  ╚══════════════════════════════════════════════════════════════╝
{RESET}"""))


def new_league() -> League:
    league = League(teams=[], next_player_id=1000)

    header("LEAGUE SETUP", "gold")
    n_teams = prompt_int("How many teams? (4-30)", 4, 30, default=10)
    max_div = max(1, min(6, n_teams // 2))
    n_divs = prompt_int(f"How many divisions? (1-{max_div})", 1, max_div,
                        default=2 if n_teams >= 6 else 1)

    user_team = create_user_team(league)
    ai_teams = create_ai_teams(user_team, n_teams, league)
    league.teams = [user_team] + ai_teams
    random.shuffle(league.teams)
    # Reassign IDs sequentially for tidiness
    for i, t in enumerate(league.teams):
        t.id = i + 1
        if t.is_user:
            league.user_idx = i

    setup_divisions(league, n_divs)
    run_expansion_draft(league)
    league.schedule = generate_schedule(league)

    print(c("gold", f"\n  Season schedule generated: {len(league.schedule)} games "
                   f"over {league.total_weeks()} weeks."))
    pause()
    return league


def main():
    title_screen()
    while True:
        slots = list_save_slots()
        print(f"  {BOLD}MAIN MENU{RESET}")
        print("   1) New League")
        if slots:
            print(f"   2) Load Saved League  ({len(slots)} slot(s) available)")
        print("   0) Quit")

        choice = prompt("Choose").strip()
        if choice == "1":
            # Don't overwrite existing saves automatically anymore
            league = new_league()
            while True:
                season_menu(league)
                if league.champion_idx is None:
                    break
                print()
                if not yn("Continue to next season? (offseason + draft)", default_yes=True):
                    save_game(league)
                    break
                run_offseason(league)
            break
        elif choice == "2" and slots:
            league = load_slot_ui()
            if league is None:
                continue
            while True:
                season_menu(league)
                if league.champion_idx is None:
                    break
                print()
                if not yn("Continue to next season?", default_yes=True):
                    save_game(league)
                    break
                run_offseason(league)
            break
        elif choice == "0":
            print(c("gold", "\n  Thanks for playing Hardwood Heroes! 🏀"))
            break
        else:
            print(c("red", "  Invalid choice."))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        show_cursor()
        print(c("gold", "\n\n  Game ended. See you on the court! 🏀"))
        sys.exit(0)
