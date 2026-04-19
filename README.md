# Hardwood Heroes 🏀

A terminal-based basketball dynasty simulator. Build your franchise, draft generational talent, trade for stars, watch animated games play out on an ASCII court, and chase championships across decades of simulated seasons.

```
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
```

---

## Requirements

- **Python 3.8+** (uses dataclasses, f-strings, and type hints)
- A terminal that supports **256-color ANSI escape codes** (pretty much any modern terminal: iTerm2, Windows Terminal, macOS Terminal, gnome-terminal, Alacritty, Kitty, etc.)
- **No external dependencies.** Pure standard library — `random`, `json`, `os`, `sys`, `time`, `dataclasses`.

On Windows, the game automatically enables virtual terminal processing so colors work in cmd.exe and PowerShell. If colors show up as garbled escape codes like `\033[38;5;46m`, your terminal doesn't support ANSI — try Windows Terminal instead.

---

## Install & Run

```bash
# Download the file
curl -O https://example.com/hardwood_heroes.py
# Or just save it to disk yourself

# Run it
python hardwood_heroes.py
```

That's it. Save files are written to `hardwood_save_<slot>.json` in whatever directory you run the game from.

---

## How to play

### Starting a league

From the main menu, pick **New League**. You'll configure:
- **Number of teams** (4–30)
- **Number of divisions** (1–6, capped at half the team count)
- **Your team** — city, name, and color (choose from 16 palette colors)

Then the **expansion draft** runs. You and every AI team take snake-order turns drafting from a shared pool of generated players (150% of needed roster size). When it's your turn, pick any player from the pool; otherwise watch the AI auto-draft based on best-available-plus-position-need heuristics.

After the draft, a regular-season schedule is generated (division-aware — more games against division rivals than non-division teams) and you land in the **Season Menu**.

### The season menu

This is your command center. You'll see your team logo, record, team overall rating, next opponent, and a grid of options:

**Game actions:**
- `1` — **Watch Next Game** — animated 2D court with possession-by-possession play-by-play. Press any key mid-game to skip to quick sim.
- `2` — **Simulate Next Game** (fast) — just shows the final score and box score.
- `3` — **Simulate Week** — auto-sim every remaining game this week.
- `4` — **Simulate Rest of Season** — jump straight to the playoffs.
- `8` — **Start Playoffs** (appears only when regular season is done)

**Info:**
- `5` Schedule, `6` Standings, `7` League Leaders

**Team management (press `T`):**
- View roster (sortable by OVR/PPG/RPG/APG/etc.)
- Propose trades
- Sign free agents
- Release players
- Focus training (one player, one stat, once per week)
- Scout other teams (see their rosters + trade values)
- Compare two teams side-by-side
- Edit player names
- Edit team logo
- Create a custom player

**History (`H`) — Hall of Fame, career leaders, franchise history, power rankings, injury report.**

**System:**
- `V` — View other teams (scouting)
- `S` — Save game (choose a slot)
- `L` — Load saved game (switches the current game mid-season)
- `Q` — Save & quit

### Playoffs

When the regular season ends, **Start Playoffs** begins a bracket. The top teams (4–8 depending on league size) seed by win% and point differential. Best-of-3 opening round for 8-team brackets, best-of-5 second round, best-of-7 finals. For your own series, you can **Watch** or **Quick Sim** each game individually.

Champion is crowned with a Finals MVP (your series' top scorer). Franchise championship counters increment.

### Offseason

After a champion is crowned:

1. **Awards ceremony** — MVP, Rookie of the Year, DPOY, Sixth Man, Most Improved (year-over-year OVR jump ≥ 5), and the All-League First Team (best player at each position).
2. **Retirements** — age-weighted retirement rolls. Players who retire with 3+ championships, 8+ seasons at 20+ PPG, 12,000+ career points, or 2+ MVPs are inducted into the Hall of Fame.
3. **Age and develop** — every remaining player ages one year. Young players (≤24) usually improve, prime-age players are steady, and post-31 players start declining, especially in speed.
4. **Pre-draft roster management** — optional step to release players before the rookie draft.
5. **Draft lottery** — from Year 2 onward, non-playoff teams get weighted lottery odds for picks 1–4 (25%/19%/15%/12%/10%/8%/6%/5%...), then playoff teams slot in worst-to-best.
6. **Rookie draft** — 2 rounds, snake order. Rookies come in tiered: 4% **generational** (OVR 82–93, gold `GEN` tag), 8% **hyped** (OVR 75–86, orange `HYPE` tag), plus normal prospects. AI teams fill empty roster spots from free agency.
7. **New season begins** — schedule regenerated, everyone's records reset.

Then you're right back in the season menu with a fresh slate.

---

## Features

### Simulation
- **Possession-level game engine** — ~95 possessions per game, each with a shooter chosen by OVR², a turnover/block/shoot decision tree, 2- vs 3-point shot selection biased by position, assists weighted by passer rating, offensive/defensive rebounds, shooting fouls and FT attempts, and-one plays.
- **Home court advantage** — +3% shooting for the home team.
- **Injury system** — ~0.25% per possession, weighted toward older and slower players. Three severity tiers:
  - **Minor** (1–3 games): tweaked ankle, sore knee, jammed finger, etc.
  - **Moderate** (4–10 games): sprained ankle, calf strain, wrist sprain
  - **Major** (12–25 games): torn meniscus, stress fracture, high ankle sprain
  
  Injured players skip games, their `games_missed` counter ticks up, and the next-healthiest player slides into the starting lineup.

### Player development
- **Position-weighted overall** — PGs get 25% of their OVR from passing, centers 30% from rebounding, etc.
- **Potential** — young players have ceilings 2 points higher per year below 27.
- **Weekly practice drift** — every week, each player has a small chance to gain or lose 1 point in a random stat (young players skew toward gains, older players toward losses).
- **Focus training** — once per week, pick one player and one stat; age-weighted outcome ladder gives breakthrough (+3), gain (+2), small gain (+1), steady (0), or regression (-1).
- **Aging curve** — young players (≤24) improve 1–3 points in 2–4 random stats per year, prime players are near-steady, 29–31 decline mildly, 32+ decline 1–3 points in multiple stats.

### Draft
- **Expansion draft** — snake order, random team order, 150% player pool, leftovers become free agents.
- **Rookie draft with lottery** — generational/hyped/prospect/solid/mid/fringe tiers at 4/8/20/30/25/13% rates, 2-round snake draft with weighted lottery for first 4 picks.

### Trades
- **Trade value formula** — `max(0.5, OVR - 55)` with age bonuses/penalties.
- **AI evaluates from its own perspective**: requires received value ≥ 95% of given (auto-accept), 80–95% gives a 25% chance to accept for variety, below 80% is rejected.
- **Position needs factored in** — filling a vacancy is worth +5 to perceived value, having 4+ at a position is -3.

### Awards (all annual)
- **MVP** — weighted by PPG + 0.7·RPG + 0.9·APG + 2·(SPG+BPG) + 8·team WinPct
- **ROY** — best rookie (10+ games) by PPG + 0.6·RPG + 0.8·APG
- **DPOY** — 3·SPG + 3·BPG + defense/10 + 2·WinPct
- **6MOY** — best non-starter (10+ games) by PPG + 0.5·RPG + 0.7·APG
- **MIP** — largest year-over-year OVR jump (requires +5 minimum, and previous OVR ≥ 55 to filter out rookies)
- **All-League First Team** — best at each position by PPG + 0.5·RPG + 0.7·APG + 5·WinPct

### UI
- **ANSI 256-color terminal UI** with proper box-drawing characters, rich text coloring, team-color-tinted sections, standings tables, sortable player lists.
- **Animated 2D ASCII court** during game viewing — 13×62 cells, paint/key boxes shaded in each team's color, dotted 3-point arcs, center circle with corner curves, baskets, 10 player markers placed by position with `1·#27 MOORE`-style legend showing position · jersey · last name. A yellow ball animates between players during possessions.
- **Live play-by-play log** — every possession adds 1–2 colored lines showing the shooter, assist, result, rebounder, and any injuries (with ⚠️ alert banners for injuries).
- **Power rankings view** with color-coded W/L streak indicators for each team's last 5 games.
- **Scouting** — view any rival team's detailed roster with trade-value column so you can see exactly what the AI will value.
- **Team comparison** — side-by-side breakdown of two teams by record, scoring, starting five at each position, and average team skill ratings.

### Save system
- **Multi-slot saves** — name your saves whatever you want (`season1_start`, `before_big_trade`, `dynasty_year_5`). Each saves as `hardwood_save_<slotname>.json` in the current directory.
- **Slot manager** — save menu shows all existing slots with team name, season, week, and timestamp. Load menu supports switching to any slot mid-game (even during a season) and deleting old saves.
- **Legacy compatibility** — old `hardwood_save.json` files from before the slot system are automatically detected and shown as `(legacy)`.
- **Autosave on quit** — Save & Quit always writes to the `autosave` slot for safety.

---

## Controls

Mostly menu-driven — you type a number or letter and press Enter. Inside the animated game viewer, press any key to skip to quick sim. Ctrl+C works anywhere to exit cleanly (the cursor is restored and a goodbye message is printed).

---

## Project structure

It's a single file — `hardwood_heroes.py` (~4,270 lines). The logical sections are clearly delimited with banner comments:

- **Terminal setup, colors, helpers** — color escape codes, `clear()`, `pause()`, input prompts, ANSI decorators
- **Data models** — `@dataclass` classes: `SeasonStats`, `Player`, `Team`, `Division`, `GameResult`, `HallOfFameEntry`, `League`. Each has `to_dict()` / `from_dict()` for save/load.
- **Player/team generation** — name pools (~100 first, ~100 last names, 30 team city+name pairs), tier-based player and rookie generators
- **Schedule generator** — division-aware round-robin packed into weekly slots
- **Game simulation** — possession engine, box score aggregation, animated viewer
- **Offseason systems** — draft (expansion + rookie with lottery), awards, retirements, aging, AI auto-trades, AI roster-filling
- **UI layer** — season menu, roster view, standings, schedule, league leaders, team management, history, save/load UIs
- **Main loop** — `main()` ties it all together

---

## Tips

- **Drafting** — overall matters, but so does position need. Don't draft 4 centers.
- **Trades** — AI cares about value, age, and position fit. An old high-OVR star can actually be *hard* to trade for a young mid-OVR player because the age penalty hits the old player's trade value hard.
- **Focus training** — it's once per week, use it on your best young prospect to accelerate their growth. Breakthrough rolls (+3) are more likely for players under 25.
- **Injuries** — if your star goes down with a major injury, hit free agency for a temporary fill-in rather than releasing someone important.
- **Power rankings** — the "Last 5" column is a better indicator of current form than overall record, especially mid-season. A team on a 5-game losing streak is a prime trade target.
- **Save slots** — abuse them. Save before every big trade so you can reload if your blockbuster backfires.

---

## Known quirks

- The game runs as an interactive terminal app — it needs a real tty. Running it through something that doesn't handle ANSI escapes (like piping output through `cat` or opening in a non-terminal IDE console) will give you a bad time.
- Non-blocking key detection during animated games uses `termios` on Unix and `msvcrt` on Windows. If you're on an exotic platform (Cygwin, WSL1 without a modern terminal, etc.), the "press any key to skip" feature may not work, but you can still watch to the end.
- Save files include full player history, so they grow a few KB per season. A 50-season dynasty save is still well under 1 MB.

---

## Credits

Built as a pure-Python terminal sim — no frameworks, no curses, no pygame, just ANSI escape codes and `input()`.

🏀 Build your franchise. Win championships. Become a legend.
