# Diablo IV Paragon Optimizer

**English** · [简体中文](README.zh-CN.md)

**[Open Paragon Forge](https://paragon-forge-d4.doujiang.chatgpt.site)** · [Web app source and model details](web/README.md)

Paste a public Maxroll build link, choose how much defense to keep, and compare the original and optimized boards. The web app starts in English. Select **中文** in the top right to switch to Simplified Chinese. Your browser remembers your choice.

## Command-line optimizer

Use the Python CLI for a broader search. It reads a Maxroll guide or D4Planner link, lets you select a build profile and stat limits, and generates a full board diagram and a list of changes for each board. No login is required. The examples use Python 3.12 on macOS, Linux, or Windows.

**Example boards** · [Chain Lightning Sorcerer](maps/chain-lightning.svg) · Whirlwind Barbarian [Balanced](maps/balanced.svg) / [Keep defenses](maps/safe.svg) / [Max damage](maps/attack.svg)

Gold marks allocated nodes, purple marks glyph sockets, and teal marks gates. Each board is shown in its final orientation. Its heading gives the name or ID, glyph, clockwise rotation, and allocated node count.

## Try a Maxroll build

Clone the repository and install the dependencies. In Windows PowerShell, use `py -3.12` in place of `python3` and activate the environment with `.venv\Scripts\Activate.ps1`.

```sh
git clone https://github.com/DouJiangTer/Diablo_Paragon_Optimizor.git
cd Diablo_Paragon_Optimizor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

List the available profiles, then run the optimizer for the one you want. Quote the URL to preserve profile numbers such as `#3`.

```sh
python paragon.py "https://maxroll.gg/d4/build-guides/chain-lightning-sorcerer-guide" --list
python paragon.py "https://maxroll.gg/d4/planner/ch90md06#3" --defense-pp 1.5 --out results/chain
```

Open `results/chain.svg` in your browser. The JSON file beside it lists the original and new board positions, glyphs, added and removed nodes, and stat changes. Node IDs count from zero on the unrotated 21-column grid. Positions use `[x, y, clockwise quarter-turns]`. The search runs locally and leaves the author's build unchanged.

In the Chain Lightning Endgame example, the optimizer gained **10 Intelligence** within 346 allocated cells. Armor and resistance bonuses each fell by 1.5 percentage points. Life and all other core stats stayed the same. When using your own link, check the class, profile, and cell count printed in the terminal. Results can vary with game data, guide updates, and search time.

### Common options

| Option | Effect |
|---|---|
| `--profile 3 --step 2` | Both indices start at zero. The profile overrides the URL fragment. The step defaults to the last one. |
| `--seconds 60` | Set the search limit in seconds. The default is 20. Zero returns the original boards in general mode or a saved preset in Whirlwind mode. |
| `--defense-pp 1.5` | In general mode, allow each bonus to life, armor, and all resistance to drop by up to 1.5 percentage points. Default 0. |
| `--trade 5` | Allow a loss of up to 5 points per secondary stat. Default 0. Check rare node thresholds in game. |
| `--glyph-weight 2` | Count each extra scaling stat point in glyph range as two main stat points. Default 1. Use 0 to prioritize the main stat alone. |
| `--lock-layout` | Preserve the original gates, orientations, and connections. |
| `--mode general` | Force general scoring for comparison. |
| `--game data.json` | Load local Maxroll game data. The build URL can also be replaced by saved planner HTML or JSON containing `profiles`. |

## How scoring works

### General mode

The CLI reads the class, point budget, boards, glyphs, and levels. CP-SAT searches normal nodes, gates, connections, rotations, and placements for glyphs that scale with stats in range. The board set, glyph set, rare nodes, and legendary nodes stay fixed. Glyphs that boost nodes stay on their original boards.

When you allow defense losses, only single-stat magic nodes outside glyph range that grant life, armor, or all resistance can be removed for that purpose. Each glyph retains at least its original relevant stats in range. The validator checks connectivity, paired gates, the point budget, and stat floors after the search.

The score combines main stat gain with weighted gains in glyph coverage. Ties favor fewer edits. The node above the starting point identifies the main stat. Coverage uses raw stat points. **The general CLI score does not measure DPS.** It omits skill damage, equipment effects, changes to bonus thresholds, and proc timing.

Supported builds use one to five 21×21 boards connected as a tree, each with a socketed level 46+ glyph of radius 5. Live imports have been tested with Barbarian and Sorcerer builds. Other classes need more testing. Older builds, missing nodes, private pages, and links from other sites may fail to import.

### Whirlwind mode

The specialized model recognizes the 346-point [Push](https://maxroll.gg/d4/planner/n42m2s0u#3) and [Endgame](https://maxroll.gg/d4/planner/n42m2s0u#2) boards. It checks War Cry and Wrath upgrades, the Ohm pairing and the Whirlwind weapon assignment. Other builds use general mode.

```sh
python paragon.py "https://maxroll.gg/d4/planner/n42m2s0u#3" --preset balanced --seconds 30 --out results/push
python optimizer.py --cry-interval 6 --crit .9 --wrath-uptime .8 --charge .5 --min-vulnerable .8 --out results/gaps
python optimizer.py --endgame --preset balanced --out results/endgame
```

Protected stat bounds leave one of 126 additional-board combinations. CP-SAT searches legal routes with and without Exploit, preserves Wrath glyph Fury recovery and Marshal cooldown effects, and checks glyph thresholds. Ten modeled glyphs are eligible. Each branch uses `--seconds` for the broad search and adds a local pass for budgets of at least 10 seconds. Zero re-evaluates saved routes. A nonlinear comparison uses the same scenario on both sides. Time-limited solutions may be suboptimal.

War Cry lasts 4s. Exploit applies for 3s per target every 5s under sustained hits with independent timing. Use `--exploit-interval` to model slower reapplication. The solver retains a sole Vulnerable source. War Cry can grant Berserking and Vulnerable together. Wrath of the Berserker has independent uptime. `--charge` is the fraction of Wrath time with an Overpower charge available for Crusher. Push defaults to full uptime and guaranteed crits. The 5s and 6s web scenarios use 90% crit, 80% Wrath uptime and 50% conditional charge availability. Endgame uses those rates and an 8s War Cry interval without the Vulnerable upgrade.

The reference gear assumptions set `--vulnerable-factor` to 1.2 × (1 + 1.47) and `--crit-factor` to 1.5 × (1 + 4.5) × 1.25. Try 1.2 for the first factor to test sensitivity. The model assumes a close elite, Fortify, a two-handed mace, inherited mace damage and one effective hit per two Dust Devils. Maxroll and [InfinityTools](https://tools.infinitybuilds.gg/zh/damage) correspond to Strength coefficients of 0.0008 and 0.001111. They share the other assumptions. Proc rates and DPS have not been measured in game.

## Verification and contributions

```sh
python -m unittest -v
python paragon.py "https://maxroll.gg/d4/planner/brbo0yn9#3" --out results/spear
```

- `OPTIMAL` means the solver proved optimality for its current objective and constraints.
- `FEASIBLE` means it found a valid solution within the time limit.
- `timeout_original` means general mode kept the original build.

The first run downloads [Maxroll game data](https://assets-ng.maxroll.gg/d4-tools/game/data.min.json?97bdaa07) into `.cache`. The tested version is 3.3.0.74415. If a page stops importing, please share a public URL, profile, step, and error message. Leave out account details and private saves.

This community project is independent of Blizzard, Maxroll, and InfinityTools. The code is available under the [MIT License](LICENSE). Game names and third-party content belong to their respective owners.
