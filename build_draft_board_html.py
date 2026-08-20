#!/usr/bin/env python3
"""Generate a self-contained, offline, editable EPL Fantrax draft board."""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/Users/jesse/fantrax-draft-2026")
SOURCE = ROOT / "outputs/emergency_rankings.csv"
OUTPUT = ROOT / "outputs/draft_board.html"


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def main():
    with SOURCE.open(newline="", encoding="utf-8") as handle:
        source_rows = list(csv.DictReader(handle))
    players = []
    for row in source_rows:
        players.append({
            "id": row["fantrax_id"],
            "rank": int(row["draft_rank"]),
            "sourceRank": int(row["draft_rank"]),
            "tier": row["tier"],
            "name": row["player"],
            "team": row["team"],
            "position": row["eligible_position"],
            "adp": number(row["adp"]),
            "referenceRank": int(row["reference_rank"]) if row["reference_rank"] else None,
            "projection": number(row["base_projection"]),
            "projectionSource": row["projection_source"],
            "robustVorp": number(row["robust_vorp"]),
            "draftValue": number(row["draft_value"]),
            "pp90": number(row["reference_pp90"]),
            "minutes": number(row["minutes_blend"]),
            "historicalPoints": number(row["reference_2025_26_league_points"]),
            "optaMinutes": number(row["opta_2025_26_minutes"]),
            "optaPartialPoints": number(row["custom_points_partial_2025_26"]),
            "confidence": row["confidence"],
            "setPieces": row["set_pieces"],
            "status": "available",
            "owner": "",
            "notes": "",
            "starred": False,
            "modelVersion": "robust-vorp-v2",
        })
    payload = json.dumps(players, ensure_ascii=False).replace("</", "<\\/")
    generated = datetime.now(timezone.utc).isoformat()
    html = TEMPLATE.replace("__PLAYER_DATA__", payload).replace("__GENERATED_AT__", generated)
    OUTPUT.write_text(html, encoding="utf-8")
    print(json.dumps({"output": str(OUTPUT), "players": len(players)}, indent=2))


TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark">
  <title>EPL Fantrax Draft War Room</title>
  <style>
    :root {
      --bg: #08110e;
      --panel: #101c18;
      --panel-2: #16251f;
      --line: #294138;
      --text: #f5f7f4;
      --muted: #9eb0a8;
      --green: #74e0a1;
      --green-strong: #31c878;
      --amber: #ffc766;
      --red: #ff7f76;
      --blue: #77b8ff;
      --purple: #c5a3ff;
      --shadow: 0 18px 50px rgba(0,0,0,.28);
    }
    * { box-sizing: border-box; }
    html { background: var(--bg); }
    body { margin: 0; color: var(--text); background: radial-gradient(circle at 10% 0%, #18352a 0, transparent 28rem), var(--bg); font: 14px/1.4 Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
    button, input, select { font: inherit; }
    button, select, input { color: var(--text); }
    .app { min-height: 100vh; }
    header { position: sticky; top: 0; z-index: 30; padding: 14px 20px 12px; background: rgba(8,17,14,.94); backdrop-filter: blur(18px); border-bottom: 1px solid var(--line); }
    .topline { display: flex; align-items: center; gap: 14px; justify-content: space-between; }
    h1 { margin: 0; font-size: clamp(20px, 2.5vw, 32px); letter-spacing: -.045em; }
    .subtitle { margin-top: 3px; color: var(--muted); font-size: 12px; }
    .pick-box { display: flex; align-items: center; gap: 8px; padding: 8px 10px; background: var(--panel-2); border: 1px solid var(--line); border-radius: 12px; }
    .pick-box label { color: var(--muted); font-weight: 700; }
    .pick-box input { width: 58px; padding: 6px; text-align: center; border: 1px solid #426456; background: #09140f; border-radius: 8px; font-weight: 800; }
    .summary { display: grid; grid-template-columns: repeat(5, minmax(100px, 1fr)); gap: 8px; margin-top: 12px; }
    .metric { padding: 8px 10px; border: 1px solid var(--line); background: rgba(16,28,24,.8); border-radius: 10px; }
    .metric b { display: block; font-size: 17px; }
    .metric span { color: var(--muted); font-size: 11px; text-transform: uppercase; letter-spacing: .08em; }
    .toolbar { display: grid; grid-template-columns: minmax(180px, 1.5fr) repeat(5, minmax(110px, .65fr)) auto; gap: 8px; padding: 12px 20px; background: #0d1814; border-bottom: 1px solid var(--line); position: sticky; top: 126px; z-index: 25; }
    input, select { min-height: 38px; padding: 8px 10px; border: 1px solid var(--line); border-radius: 9px; background: var(--panel); outline: none; }
    input:focus, select:focus, button:focus-visible, [contenteditable]:focus { border-color: var(--green); box-shadow: 0 0 0 3px rgba(116,224,161,.15); outline: none; }
    .actions { display: flex; gap: 6px; align-items: center; }
    button { min-height: 36px; padding: 7px 10px; border: 1px solid var(--line); border-radius: 9px; background: var(--panel-2); cursor: pointer; }
    button:hover { border-color: #517867; background: #1c3028; }
    button.primary { background: var(--green-strong); border-color: var(--green-strong); color: #03120a; font-weight: 800; }
    button.danger { color: var(--red); }
    .notice { margin: 12px 20px; padding: 10px 12px; color: #d7e3dd; background: rgba(119,184,255,.09); border: 1px solid rgba(119,184,255,.28); border-radius: 10px; }
    .table-wrap { margin: 0 20px 24px; border: 1px solid var(--line); border-radius: 14px; overflow: auto; box-shadow: var(--shadow); max-height: calc(100vh - 250px); background: var(--panel); }
    table { width: 100%; min-width: 1480px; border-collapse: separate; border-spacing: 0; }
    thead th { position: sticky; top: 0; z-index: 12; padding: 9px 8px; text-align: left; color: #d5e4dc; background: #1a2a24; border-bottom: 1px solid #3a574b; font-size: 11px; letter-spacing: .055em; text-transform: uppercase; white-space: nowrap; }
    .column-sort { min-height: 25px; padding: 2px 5px; border-color: transparent; background: transparent; border-radius: 5px; color: inherit; font-size: inherit; font-weight: 800; letter-spacing: inherit; text-transform: inherit; }
    .column-sort:hover, .column-sort.active { border-color: #517867; background: #243a31; }
    .sort-arrow { display: inline-block; min-width: 10px; color: var(--green); }
    thead .filter-row th { top: 34px; z-index: 11; padding: 5px 4px; background: #12221c; text-transform: none; letter-spacing: 0; }
    .column-filter { width: 100%; min-width: 62px; min-height: 29px; padding: 4px 6px; border-radius: 6px; font-size: 11px; }
    .column-filter.narrow { min-width: 48px; }
    tbody td { padding: 7px 8px; border-bottom: 1px solid rgba(41,65,56,.68); vertical-align: middle; }
    tbody tr { background: #101c18; transition: opacity .14s, background .14s, transform .14s; }
    tbody tr:nth-child(even) { background: #12201b; }
    tbody tr:hover { background: #1a2c25; }
    tbody tr.dragging { opacity: .35; }
    tbody tr.drag-over { box-shadow: inset 0 3px 0 var(--green); }
    tbody tr.taken { opacity: .43; filter: saturate(.45); }
    tbody tr.taken .player-name { text-decoration: line-through; }
    tbody tr.mine { background: rgba(49,200,120,.15); }
    tbody tr.starred { box-shadow: inset 4px 0 0 var(--amber); }
    .rank { font-size: 16px; font-weight: 850; font-variant-numeric: tabular-nums; }
    .drag { cursor: grab; color: #789087; user-select: none; font-size: 17px; padding: 0 6px; }
    .drag:active { cursor: grabbing; }
    .star { border: 0; background: transparent; color: #657c72; padding: 2px; min-height: 24px; font-size: 18px; }
    .star.on { color: var(--amber); }
    .player-name { font-weight: 760; white-space: nowrap; }
    .id { display: block; color: #6f887d; font: 10px ui-monospace, SFMono-Regular, Menlo, monospace; }
    .pill { display: inline-flex; min-width: 28px; justify-content: center; padding: 3px 7px; border-radius: 999px; font-weight: 800; font-size: 11px; }
    .pos-G { background: rgba(255,199,102,.16); color: var(--amber); }
    .pos-D { background: rgba(119,184,255,.16); color: var(--blue); }
    .pos-M { background: rgba(116,224,161,.15); color: var(--green); }
    .pos-F { background: rgba(197,163,255,.17); color: var(--purple); }
    .tier { width: 57px; min-height: 30px; padding: 4px 6px; font-weight: 800; }
    .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .muted { color: var(--muted); }
    .confidence-High { color: var(--green); }
    .confidence-Medium { color: var(--amber); }
    .confidence-Low { color: var(--red); }
    .status-select { width: 94px; min-height: 30px; padding: 4px 6px; }
    .status-cell { display: flex; align-items: center; gap: 6px; }
    .taken-btn { min-height: 30px; padding: 4px 9px; color: #160604; background: var(--red); border-color: var(--red); font-weight: 850; }
    .taken-btn:hover { color: #160604; background: #ff9a93; border-color: #ff9a93; }
    .taken-btn.restore { color: var(--green); background: transparent; border-color: #477463; }
    .owner { width: 95px; min-height: 30px; padding: 4px 6px; }
    .notes { min-width: 170px; max-width: 270px; outline: none; color: #d7e1dc; }
    .notes:empty:before { content: "Add note…"; color: #687e74; }
    .move-buttons { white-space: nowrap; }
    .move-buttons button { min-height: 27px; padding: 2px 7px; }
    .empty { padding: 50px; text-align: center; color: var(--muted); }
    .footer { padding: 0 20px 22px; color: #71877d; font-size: 11px; }
    dialog { width: min(720px, calc(100vw - 32px)); border: 1px solid var(--line); border-radius: 14px; color: var(--text); background: #0f1d17; box-shadow: var(--shadow); }
    dialog::backdrop { background: rgba(0,0,0,.72); }
    dialog h2 { margin-top: 0; }
    .dialog-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
    .shortcuts { display: grid; grid-template-columns: auto 1fr; gap: 8px 14px; }
    kbd { padding: 2px 6px; border: 1px solid #3e5b50; border-bottom-width: 2px; border-radius: 5px; background: #172720; }
    @media (max-width: 900px) {
      header { position: static; }
      .toolbar { position: static; grid-template-columns: 1fr 1fr; }
      .toolbar input:first-child { grid-column: 1 / -1; }
      .actions { grid-column: 1 / -1; flex-wrap: wrap; }
      .summary { grid-template-columns: repeat(2, 1fr); }
      .table-wrap { max-height: none; margin-inline: 8px; }
      .notice { margin-inline: 8px; }
      header, .toolbar { padding-inline: 10px; }
    }
  </style>
</head>
<body>
<div class="app">
  <header>
    <div class="topline">
      <div>
        <h1>EPL Fantrax Draft War Room</h1>
        <div class="subtitle">8 teams · slot 4 · robust VORP ranking · ADP is draft timing only · changes save automatically</div>
      </div>
      <div class="pick-box"><label for="currentPick">Current pick</label><input id="currentPick" type="number" min="1" max="128" value="1"></div>
    </div>
    <div class="summary" id="summary"></div>
  </header>

  <section class="toolbar" aria-label="Draft board controls">
    <input id="search" type="search" placeholder="Search player, club, note or owner…" aria-label="Search players">
    <select id="positionFilter" aria-label="Filter position"><option value="">All positions</option><option>F</option><option>M</option><option>D</option><option>G</option></select>
    <select id="tierFilter" aria-label="Filter tier"><option value="">All tiers</option><option>S</option><option>A</option><option>B</option><option>C</option><option>D</option><option>E</option><option>F</option></select>
    <select id="statusFilter" aria-label="Filter status"><option value="available">Available</option><option value="">All statuses</option><option value="mine">My team</option><option value="drafted">Drafted</option><option value="starred">Starred</option></select>
    <select id="sortBy" aria-label="Sort board"><option value="manual">Value rank</option><option value="draftValue">Draft value</option><option value="robustVorp">Robust VORP</option><option value="adp">ADP</option><option value="projection">Base points</option><option value="pp90">PP/90</option><option value="minutes">Min blend</option><option value="historicalPoints">25/26 league points</option><option value="optaPartialPoints">Opta partial points</option></select>
    <select id="sortDirection" aria-label="Sort direction"><option value="auto">Best first</option><option value="desc">High → Low</option><option value="asc">Low → High</option></select>
    <div class="actions">
      <button id="undoBtn" title="Undo last edit">Undo</button>
      <button id="exportCsvBtn">Export CSV</button>
      <button id="backupBtn">Backup JSON</button>
      <button id="restoreBtn">Restore</button>
      <button id="clearFiltersBtn">Clear filters</button>
      <button id="helpBtn" aria-label="Keyboard shortcuts">?</button>
      <button id="resetBtn" class="danger">Reset</button>
      <input id="restoreFile" type="file" accept="application/json,.json" hidden>
    </div>
  </section>

  <main class="table-wrap">
    <table>
      <thead><tr>
        <th aria-label="Drag"></th><th><button class="column-sort" data-sort-key="manual">Value rank <span class="sort-arrow"></span></button></th><th>Star</th><th>Player</th><th>Club</th><th>Pos</th><th>Tier</th>
        <th class="num"><button class="column-sort" data-sort-key="adp">ADP <span class="sort-arrow"></span></button></th>
        <th class="num"><button class="column-sort" data-sort-key="draftValue">Draft value <span class="sort-arrow"></span></button></th>
        <th class="num"><button class="column-sort" data-sort-key="projection">Base pts <span class="sort-arrow"></span></button></th>
        <th class="num"><button class="column-sort" data-sort-key="robustVorp">VORP <span class="sort-arrow"></span></button></th>
        <th class="num"><button class="column-sort" data-sort-key="pp90">PP/90 <span class="sort-arrow"></span></button></th>
        <th class="num"><button class="column-sort" data-sort-key="minutes">Min blend <span class="sort-arrow"></span></button></th>
        <th class="num"><button class="column-sort" data-sort-key="historicalPoints">25/26 pts <span class="sort-arrow"></span></button></th>
        <th class="num"><button class="column-sort" data-sort-key="optaPartialPoints">Opta partial <span class="sort-arrow"></span></button></th><th>Set pieces</th><th>Confidence</th>
        <th>Status</th><th>Taken by</th><th>Notes</th><th>Move</th>
      </tr><tr class="filter-row">
        <th></th>
        <th><input class="column-filter narrow" data-col-filter="rankMax" type="number" min="1" placeholder="≤ rank" aria-label="Maximum rank"></th>
        <th><select class="column-filter narrow" data-col-filter="starred" aria-label="Filter starred"><option value="">Any</option><option value="yes">★</option><option value="no">Not ★</option></select></th>
        <th><input class="column-filter" data-col-filter="player" placeholder="Player / ID" aria-label="Filter player"></th>
        <th><input class="column-filter" data-col-filter="team" placeholder="Club" aria-label="Filter club"></th>
        <th><select class="column-filter narrow" data-col-filter="position" aria-label="Filter table position"><option value="">Any</option><option>F</option><option>M</option><option>D</option><option>G</option></select></th>
        <th><select class="column-filter narrow" data-col-filter="tier" aria-label="Filter table tier"><option value="">Any</option><option>S</option><option>A</option><option>B</option><option>C</option><option>D</option><option>E</option><option>F</option></select></th>
        <th><input class="column-filter narrow" data-col-filter="adpMax" type="number" step="0.1" placeholder="≤ ADP" aria-label="Maximum ADP"></th>
        <th><input class="column-filter narrow" data-col-filter="draftValueMin" type="number" step="0.1" placeholder="≥ value" aria-label="Minimum draft value"></th>
        <th><input class="column-filter narrow" data-col-filter="projectionMin" type="number" step="0.1" placeholder="≥ base" aria-label="Minimum base points"></th>
        <th><input class="column-filter narrow" data-col-filter="vorpMin" type="number" step="0.1" placeholder="≥ VORP" aria-label="Minimum robust VORP"></th>
        <th><input class="column-filter narrow" data-col-filter="pp90Min" type="number" step="0.1" placeholder="≥ rate" aria-label="Minimum points per 90"></th>
        <th><input class="column-filter narrow" data-col-filter="minutesMin" type="number" placeholder="≥ min" aria-label="Minimum minutes"></th>
        <th><input class="column-filter narrow" data-col-filter="historicalMin" type="number" step="0.1" placeholder="≥ pts" aria-label="Minimum historical points"></th>
        <th><input class="column-filter narrow" data-col-filter="optaMin" type="number" step="0.1" placeholder="≥ pts" aria-label="Minimum Opta partial points"></th>
        <th><input class="column-filter" data-col-filter="setPieces" placeholder="PEN / COR…" aria-label="Filter set pieces"></th>
        <th><select class="column-filter" data-col-filter="confidence" aria-label="Filter confidence"><option value="">Any</option><option>High</option><option>Medium</option><option>Low</option></select></th>
        <th><select class="column-filter" data-col-filter="status" aria-label="Filter table status"><option value="">Any</option><option value="available">Available</option><option value="mine">Mine</option><option value="drafted">Drafted</option></select></th>
        <th><input class="column-filter" data-col-filter="owner" placeholder="Owner" aria-label="Filter owner"></th>
        <th><input class="column-filter" data-col-filter="notes" placeholder="Notes" aria-label="Filter notes"></th>
        <th></th>
      </tr></thead>
      <tbody id="boardBody"></tbody>
    </table>
    <div class="empty" id="emptyState" hidden>No players match these filters.</div>
  </main>
  <div class="footer">Rank model: base points + 35% robust VORP − confidence penalty. VORP uses the least favorable result across three valid 88-starter lineup shapes. ADP affects timing, not rank. Opta totals remain a partial historical reconstruction.</div>
</div>

<dialog id="helpDialog">
  <h2>Draft controls</h2>
  <div class="shortcuts"><kbd>/</kbd><span>Focus search</span><kbd>U</kbd><span>Undo the last change</span><kbd>Esc</kbd><span>Clear search or close this panel</span></div>
  <p>Drag a row by the dotted handle to change your manual rank. Use ↑ and ↓ for the same action without dragging. Click <b>Taken</b> to strike a player out and remove them from the Available view. Choose Drafted or All statuses to see and restore them. Notes, tiers, owners and ranks autosave in this browser.</p>
  <p><b>Value rank</b> is ordered by base points plus 35% of conservative positional value, minus 8 points for medium-confidence inputs or 25 for low-confidence inputs. Robust VORP is the player's smallest advantage across three plausible 8-team starting-lineup shapes. ADP is deliberately excluded from player value and should only answer “can I wait?”</p>
  <p>Use the filter row directly beneath the column names to combine precise filters. Numeric filters use maximums for Rank and ADP, and minimums for projection/stat columns. <b>Clear filters</b> returns to the Available-player view.</p>
  <p><b>Backup JSON</b> captures the entire board. <b>Restore</b> loads one of those backups. <b>Export CSV</b> creates a spreadsheet-friendly snapshot.</p>
  <div class="dialog-actions"><button id="closeHelp" class="primary">Got it</button></div>
</dialog>

<script id="seedData" type="application/json">__PLAYER_DATA__</script>
<script>
(() => {
  'use strict';
  const MODEL_VERSION = 'robust-vorp-v2';
  const STORAGE_KEY = 'fantrax-draft-board-YOUR_LEAGUE_ID-v1';
  const PICK_KEY = STORAGE_KEY + '-pick';
  const seed = JSON.parse(document.getElementById('seedData').textContent);
  const $ = id => document.getElementById(id);
  const els = {
    body: $('boardBody'), search: $('search'), position: $('positionFilter'), tier: $('tierFilter'),
    status: $('statusFilter'), sort: $('sortBy'), direction: $('sortDirection'), currentPick: $('currentPick'), summary: $('summary'),
    empty: $('emptyState'), restoreFile: $('restoreFile'), help: $('helpDialog')
  };
  let players = load();
  let undoStack = [];
  let draggedId = null;

  function clone(value) { return JSON.parse(JSON.stringify(value)); }
  function load() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
      if (Array.isArray(saved) && saved.length) {
        if (saved.every(p => p.modelVersion === MODEL_VERSION)) return saved;
        const priorById = new Map(saved.map(p => [p.id, p]));
        return seed.map(fresh => {
          const prior = priorById.get(fresh.id);
          return prior ? {...fresh, status: prior.status ?? fresh.status, owner: prior.owner ?? fresh.owner, notes: prior.notes ?? fresh.notes, starred: prior.starred ?? fresh.starred} : fresh;
        });
      }
    } catch (_) {}
    return clone(seed);
  }
  function save() { localStorage.setItem(STORAGE_KEY, JSON.stringify(players)); }
  function checkpoint() { undoStack.push(clone(players)); if (undoStack.length > 30) undoStack.shift(); }
  function escapeCsv(value) { const text = value == null ? '' : String(value); return /[",\n]/.test(text) ? '"' + text.replaceAll('"','""') + '"' : text; }
  function fmt(value, digits=0) { return value == null || value === '' ? '—' : Number(value).toFixed(digits); }
  function displayName(name) { if (!name.includes(',')) return name; const [last, first] = name.split(',', 2); return `${first.trim()} ${last.trim()}`; }
  function manualOrder() { return [...players].sort((a,b) => a.rank - b.rank); }
  function columnFilterValues() {
    return Object.fromEntries([...document.querySelectorAll('[data-col-filter]')].map(el => [el.dataset.colFilter, el.value.trim()]));
  }
  function contains(value, query) { return !query || String(value ?? '').toLowerCase().includes(query.toLowerCase()); }
  function maximum(value, filter) { return !filter || (value != null && Number(value) <= Number(filter)); }
  function minimum(value, filter) { return !filter || (value != null && Number(value) >= Number(filter)); }
  function filteredRows() {
    const q = els.search.value.trim().toLowerCase();
    const cf = columnFilterValues();
    let rows = manualOrder().filter(p => {
      const matchesText = !q || [p.name,p.team,p.notes,p.owner,p.setPieces].join(' ').toLowerCase().includes(q);
      const matchesPosition = !els.position.value || p.position === els.position.value;
      const matchesTier = !els.tier.value || p.tier === els.tier.value;
      const f = els.status.value;
      const matchesStatus = !f || (f === 'starred' ? p.starred : p.status === f);
      const matchesColumns = maximum(p.rank, cf.rankMax)
        && (!cf.starred || (cf.starred === 'yes' ? p.starred : !p.starred))
        && (contains(p.name, cf.player) || contains(p.id, cf.player))
        && contains(p.team, cf.team)
        && (!cf.position || p.position === cf.position)
        && (!cf.tier || p.tier === cf.tier)
        && maximum(p.adp, cf.adpMax)
        && minimum(p.draftValue, cf.draftValueMin)
        && minimum(p.projection, cf.projectionMin)
        && minimum(p.robustVorp, cf.vorpMin)
        && minimum(p.pp90, cf.pp90Min)
        && minimum(p.minutes, cf.minutesMin)
        && minimum(p.historicalPoints, cf.historicalMin)
        && minimum(p.optaPartialPoints, cf.optaMin)
        && contains(p.setPieces, cf.setPieces)
        && (!cf.confidence || p.confidence === cf.confidence)
        && (!cf.status || p.status === cf.status)
        && contains(p.owner, cf.owner)
        && contains(p.notes, cf.notes);
      return matchesText && matchesPosition && matchesTier && matchesStatus && matchesColumns;
    });
    const key = els.sort.value;
    const direction = els.direction.value;
    if (key === 'manual') {
      if (direction === 'desc') rows.sort((a,b) => b.rank-a.rank);
    } else rows.sort((a,b) => {
      const av = a[key], bv = b[key];
      if (av == null && bv == null) return a.rank-b.rank;
      if (av == null) return 1;
      if (bv == null) return -1;
      const effectiveDirection = direction === 'auto' ? (key === 'adp' ? 'asc' : 'desc') : direction;
      return effectiveDirection === 'asc' ? av-bv : bv-av;
    });
    return rows;
  }
  function updateSummary() {
    const drafted = players.filter(p => p.status === 'drafted').length;
    const mine = players.filter(p => p.status === 'mine');
    const counts = ['F','M','D','G'].map(pos => `${pos} ${mine.filter(p => p.position===pos).length}`).join(' · ');
    const nextPick = [4,13,20,29,36,45,52,61,68,77,84,93,100,109,116,125].find(p => p >= Number(els.currentPick.value)) || 'done';
    els.summary.innerHTML = [
      ['Drafted', drafted], ['Available', players.length-drafted-mine.length], ['My roster', `${mine.length}/16`], ['My positions', counts], ['Next pick', nextPick]
    ].map(([label,value]) => `<div class="metric"><b>${value}</b><span>${label}</span></div>`).join('');
  }
  function updateSortHeaders() {
    document.querySelectorAll('[data-sort-key]').forEach(button => {
      const active = button.dataset.sortKey === els.sort.value;
      const effectiveDirection = els.direction.value === 'auto' ? (['manual','adp'].includes(els.sort.value) ? 'asc' : 'desc') : els.direction.value;
      button.classList.toggle('active', active);
      button.querySelector('.sort-arrow').textContent = active ? (effectiveDirection === 'desc' ? '▼' : '▲') : '';
      button.closest('th').setAttribute('aria-sort', active ? (effectiveDirection === 'desc' ? 'descending' : 'ascending') : 'none');
    });
  }
  function render() {
    const rows = filteredRows();
    els.body.textContent = '';
    els.empty.hidden = rows.length !== 0;
    const fragment = document.createDocumentFragment();
    for (const p of rows) {
      const tr = document.createElement('tr');
      tr.dataset.id = p.id;
      tr.draggable = els.sort.value === 'manual' && els.direction.value !== 'desc';
      tr.className = `${p.status === 'drafted' ? 'taken' : p.status === 'mine' ? 'mine' : ''} ${p.starred ? 'starred' : ''}`;
      tr.innerHTML = `
        <td class="drag" title="Drag to rerank" aria-label="Drag ${displayName(p.name)}">⠿</td>
        <td class="rank num">${p.rank}</td>
        <td><button class="star ${p.starred?'on':''}" data-action="star" aria-label="Star ${displayName(p.name)}">★</button></td>
        <td><span class="player-name">${displayName(p.name)}</span><span class="id">${p.id}</span></td>
        <td>${p.team || '—'}</td><td><span class="pill pos-${p.position}">${p.position}</span></td>
        <td><select class="tier" data-field="tier">${['S','A','B','C','D','E','F'].map(x=>`<option ${x===p.tier?'selected':''}>${x}</option>`).join('')}</select></td>
        <td class="num">${fmt(p.adp,1)}</td><td class="num">${fmt(p.draftValue,1)}</td><td class="num" title="Projection source: ${p.projectionSource}">${fmt(p.projection,1)}</td><td class="num">${fmt(p.robustVorp,1)}</td><td class="num">${fmt(p.pp90,1)}</td>
        <td class="num">${fmt(p.minutes,0)}</td><td class="num">${fmt(p.historicalPoints,1)}</td><td class="num">${fmt(p.optaPartialPoints,1)}</td>
        <td>${p.setPieces || '—'}</td><td class="confidence-${p.confidence}">${p.confidence}</td>
        <td><div class="status-cell"><button class="taken-btn ${p.status==='drafted'?'restore':''}" data-action="taken">${p.status==='drafted'?'Restore':'Taken'}</button><select class="status-select" data-field="status"><option value="available" ${p.status==='available'?'selected':''}>Available</option><option value="mine" ${p.status==='mine'?'selected':''}>Mine</option><option value="drafted" ${p.status==='drafted'?'selected':''}>Drafted</option></select></div></td>
        <td><input class="owner" data-field="owner" value="${String(p.owner||'').replaceAll('&','&amp;').replaceAll('"','&quot;')}" aria-label="Taken by"></td>
        <td class="notes" data-field="notes" contenteditable="true" spellcheck="true">${String(p.notes||'').replaceAll('&','&amp;').replaceAll('<','&lt;')}</td>
        <td class="move-buttons"><button data-action="up" aria-label="Move up">↑</button> <button data-action="down" aria-label="Move down">↓</button></td>`;
      fragment.appendChild(tr);
    }
    els.body.appendChild(fragment);
    updateSummary();
    updateSortHeaders();
  }
  function playerFor(target) { const row = target.closest('tr'); return row ? players.find(p => p.id === row.dataset.id) : null; }
  function rerank(dragId, targetId) {
    if (!dragId || dragId === targetId) return;
    checkpoint();
    const ordered = manualOrder();
    const from = ordered.findIndex(p => p.id === dragId), to = ordered.findIndex(p => p.id === targetId);
    const [moved] = ordered.splice(from, 1); ordered.splice(to, 0, moved);
    ordered.forEach((p,i) => p.rank = i+1); players = ordered; save(); render();
  }
  els.body.addEventListener('dragstart', e => { if (els.sort.value !== 'manual' || els.direction.value === 'desc') return e.preventDefault(); draggedId = e.target.closest('tr')?.dataset.id; e.target.closest('tr')?.classList.add('dragging'); });
  els.body.addEventListener('dragend', e => { draggedId=null; e.target.closest('tr')?.classList.remove('dragging'); document.querySelectorAll('.drag-over').forEach(x=>x.classList.remove('drag-over')); });
  els.body.addEventListener('dragover', e => { e.preventDefault(); document.querySelectorAll('.drag-over').forEach(x=>x.classList.remove('drag-over')); e.target.closest('tr')?.classList.add('drag-over'); });
  els.body.addEventListener('drop', e => { e.preventDefault(); const targetId=e.target.closest('tr')?.dataset.id; rerank(draggedId,targetId); });
  els.body.addEventListener('click', e => {
    const p = playerFor(e.target); if (!p) return;
    const action = e.target.dataset.action;
    if (action === 'star') { checkpoint(); p.starred=!p.starred; save(); render(); }
    if (action === 'taken') {
      checkpoint();
      if (p.status === 'drafted') { p.status='available'; p.owner=''; save(); render(); return; }
      const row=e.target.closest('tr'); row.classList.add('taken');
      window.setTimeout(()=>{p.status='drafted';save();render();},220);
    }
    if (action === 'up' || action === 'down') {
      const ordered=manualOrder(), i=ordered.findIndex(x=>x.id===p.id), j=i+(action==='up'?-1:1);
      if (j>=0 && j<ordered.length) rerank(p.id,ordered[j].id);
    }
  });
  els.body.addEventListener('change', e => {
    const p=playerFor(e.target), field=e.target.dataset.field; if(!p||!field)return;
    checkpoint(); p[field]=e.target.value; if(field==='status' && e.target.value==='available') p.owner=''; save(); render();
  });
  els.body.addEventListener('focusout', e => {
    const p=playerFor(e.target), field=e.target.dataset.field; if(!p||!field)return;
    const value=field==='notes'?e.target.textContent.trim():e.target.value;
    if(p[field]!==value){checkpoint();p[field]=value;save();render();}
  });
  [els.search,els.position,els.tier,els.status,els.sort,els.direction].forEach(el=>el.addEventListener(el===els.search?'input':'change',render));
  document.querySelector('thead').addEventListener('click', e => {
    const button = e.target.closest('[data-sort-key]');
    if (!button) return;
    const key = button.dataset.sortKey;
    if (els.sort.value === key) {
      const currentDirection = els.direction.value === 'auto' ? (['manual','adp'].includes(key) ? 'asc' : 'desc') : els.direction.value;
      els.direction.value = currentDirection === 'desc' ? 'asc' : 'desc';
    } else {
      els.sort.value = key;
      els.direction.value = 'desc';
    }
    render();
  });
  document.querySelectorAll('[data-col-filter]').forEach(el=>el.addEventListener(el.tagName==='INPUT'?'input':'change',()=>{
    if (el.dataset.colFilter==='position' && el.value) els.position.value='';
    if (el.dataset.colFilter==='tier' && el.value) els.tier.value='';
    if (el.dataset.colFilter==='status' && el.value) els.status.value='';
    render();
  }));
  els.currentPick.value=localStorage.getItem(PICK_KEY)||1;
  els.currentPick.addEventListener('change',()=>{localStorage.setItem(PICK_KEY,els.currentPick.value);updateSummary();});
  $('undoBtn').addEventListener('click',()=>{if(!undoStack.length)return;players=undoStack.pop();save();render();});
  $('exportCsvBtn').addEventListener('click',()=>{
    const columns=['rank','tier','name','team','position','adp','draftValue','projection','projectionSource','robustVorp','pp90','minutes','historicalPoints','optaPartialPoints','confidence','setPieces','status','owner','notes','id'];
    const csv=[columns.join(','),...manualOrder().map(p=>columns.map(c=>escapeCsv(p[c])).join(','))].join('\n'); download('fantrax-draft-board.csv',csv,'text/csv');
  });
  $('backupBtn').addEventListener('click',()=>download('fantrax-draft-board-backup.json',JSON.stringify({version:1,league:'YOUR_LEAGUE_ID',players},null,2),'application/json'));
  $('restoreBtn').addEventListener('click',()=>els.restoreFile.click());
  $('clearFiltersBtn').addEventListener('click',()=>{
    els.search.value=''; els.position.value=''; els.tier.value=''; els.status.value='available';
    document.querySelectorAll('[data-col-filter]').forEach(el=>el.value=''); render();
  });
  els.restoreFile.addEventListener('change',async()=>{try{const data=JSON.parse(await els.restoreFile.files[0].text());if(!Array.isArray(data.players))throw Error();checkpoint();players=data.players;save();render();}catch(_){alert('That backup file could not be read.');}finally{els.restoreFile.value='';}});
  $('resetBtn').addEventListener('click',()=>{if(confirm('Reset all ranks, statuses, owners and notes to the original board?')){checkpoint();players=clone(seed);save();render();}});
  $('helpBtn').addEventListener('click',()=>els.help.showModal()); $('closeHelp').addEventListener('click',()=>els.help.close());
  document.addEventListener('keydown',e=>{
    const typing=['INPUT','SELECT'].includes(document.activeElement.tagName)||document.activeElement.isContentEditable;
    if(e.key==='/'&&!typing){e.preventDefault();els.search.focus();}
    if(e.key.toLowerCase()==='u'&&!typing)$('undoBtn').click();
    if(e.key==='Escape'&&els.search.value){els.search.value='';render();}
  });
  function download(name,text,type){const blob=new Blob([text],{type});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  render();
})();
</script>
</body>
</html>'''


if __name__ == "__main__":
    main()
