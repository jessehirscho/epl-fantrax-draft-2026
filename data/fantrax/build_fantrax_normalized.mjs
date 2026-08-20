import { createHash } from 'node:crypto';
import { readFile, readdir, stat, writeFile } from 'node:fs/promises';
import path from 'node:path';

const dir = '/Users/jesse/fantrax-draft-2026/data/fantrax';
const readJson = async (name) => JSON.parse(await readFile(path.join(dir, name), 'utf8'));
const sha256 = (text) => createHash('sha256').update(text).digest('hex');
const csv = (value) => {
  if (value === null || value === undefined) return '';
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
};
const toCsv = (rows, fields) => [fields.join(','), ...rows.map((row) => fields.map((field) => csv(row[field])).join(','))].join('\n') + '\n';

const league = await readJson('league_info.raw.json');
const draftPicks = await readJson('draft_picks.raw.json');
const rosters = await readJson('team_rosters.raw.json');
const adp = [...await readJson('adp_page_0.raw.json'), ...await readJson('adp_page_500.raw.json')];
const ids = await readJson('player_ids.raw.json');

const adpById = new Map(adp.map((row) => [row.id, row]));
const playerRows = Object.entries(league.playerInfo).map(([fantrax_id, status]) => {
  const identity = ids[fantrax_id] ?? {};
  const market = adpById.get(fantrax_id) ?? {};
  return {
    fantrax_id,
    display_name: identity.name ?? market.name ?? '',
    team: identity.team ?? '',
    eligible_positions: status.eligiblePos ?? identity.position ?? market.pos ?? '',
    primary_position: identity.position ?? market.pos ?? '',
    player_status: status.status ?? '',
    adp: market.ADP ?? '',
    rotowire_id: identity.rotowireId ?? '',
    in_adp_feed: market.id ? 'true' : 'false',
    identity_source: identity.name ? 'getPlayerIds' : (market.name ? 'getAdp' : ''),
  };
}).sort((a, b) => (Number(a.adp || 99999) - Number(b.adp || 99999)) || a.display_name.localeCompare(b.display_name));

const scoreRows = league.scoringSystem.scoringCategorySettings.flatMap((group) => group.configs.map((config) => ({
  group_code: group.group.code,
  group_name: group.group.name,
  stat_code: config.scoringCategory.shortName,
  stat_name: config.scoringCategory.name,
  stat_id: config.scoringCategory.id,
  points_per_event: config.points,
  cumulative: config.cumulative,
  position_scope: config.position.shortName,
})));

const teamsById = league.teamInfo;
const pickRows = draftPicks.currentDraftPicks.map((row) => ({
  round: row.round,
  draft_slot: row.pick,
  team_id: row.teamId,
  team_name: teamsById[row.teamId]?.name ?? '',
  overall_pick_snake: (row.round - 1) * 8 + (row.round % 2 === 1 ? row.pick : 9 - row.pick),
})).sort((a, b) => a.overall_pick_snake - b.overall_pick_snake);

const teamRows = Object.entries(teamsById).map(([team_id, team]) => ({
  team_id,
  team_name: team.name,
  draft_slot: draftPicks.currentDraftPicks.find((pick) => pick.teamId === team_id)?.pick ?? '',
  rostered_players_now: rosters.rosters[team_id]?.rosterItems?.length ?? '',
  salary_cap: rosters.rosters[team_id]?.salaryCap ?? '',
})).sort((a, b) => Number(a.draft_slot) - Number(b.draft_slot));

const files = (await readdir(dir)).filter((name) => name.endsWith('.raw.json')).sort();
const manifest = {
  generated_at: new Date().toISOString(),
  collection_scope: 'Public Fantrax responses only; no authentication, no live-draft polling.',
  league: {
    league_id: 'YOUR_LEAGUE_ID', league_name: league.leagueName, season_year: league.seasonYear,
    draft_type: league.draftType, teams: Object.keys(league.teamInfo).length,
    player_pool_count: Object.keys(league.playerInfo).length, max_total_players: league.rosterInfo.maxTotalPlayers,
    max_active_players: league.rosterInfo.maxTotalActivePlayers, max_reserve_players: league.rosterInfo.maxTotalReservePlayers,
  },
  counts: {
    adp_rows: adp.length, adp_unique_player_ids: new Set(adp.map((row) => row.id)).size,
    normalized_players: playerRows.length, players_with_adp: playerRows.filter((row) => row.in_adp_feed === 'true').length,
    scoring_rules: scoreRows.length, draft_picks: pickRows.length, rostered_now: teamRows.reduce((sum, row) => sum + Number(row.rostered_players_now || 0), 0),
  },
  schemas: {
    getLeagueInfo: Object.keys(league).sort(),
    getDraftPicks: Object.keys(draftPicks).sort(),
    getTeamRosters: Object.keys(rosters).sort(),
    getAdp_row: Object.keys(adp[0] ?? {}).sort(),
    getPlayerIds_row: Object.keys(Object.values(ids)[0] ?? {}).sort(),
  },
  source_files: await Promise.all(files.map(async (name) => {
    const body = await readFile(path.join(dir, name), 'utf8');
    const details = await stat(path.join(dir, name));
    return { name, bytes: Buffer.byteLength(body), sha256: sha256(body), captured_file_mtime: details.mtime.toISOString() };
  })),
  blockers: [
    'The public league responses expose settings, teams, player eligibility/status, ADP and empty pre-draft rosters, but not Fantrax historical player statistics.',
    'Fantrax player IDs are platform identifiers; this response includes Rotowire IDs only for some players and no Opta identifiers, so an external identity crosswalk is still required for exact Opta joins.',
    'getDraftPicks exposes the draft order, not live selected-player results before the draft starts. Live draft data should be refreshed only when needed and any endpoint must be validated at that time.',
  ],
};

await Promise.all([
  writeFile(path.join(dir, 'players_normalized.csv'), toCsv(playerRows, ['fantrax_id','display_name','team','eligible_positions','primary_position','player_status','adp','rotowire_id','in_adp_feed','identity_source'])),
  writeFile(path.join(dir, 'scoring_rules_normalized.csv'), toCsv(scoreRows, ['group_code','group_name','stat_code','stat_name','stat_id','points_per_event','cumulative','position_scope'])),
  writeFile(path.join(dir, 'draft_order.csv'), toCsv(pickRows, ['round','draft_slot','team_id','team_name','overall_pick_snake'])),
  writeFile(path.join(dir, 'teams_normalized.csv'), toCsv(teamRows, ['team_id','team_name','draft_slot','rostered_players_now','salary_cap'])),
  writeFile(path.join(dir, 'data_manifest.json'), JSON.stringify(manifest, null, 2) + '\n'),
]);

console.log(JSON.stringify({ counts: manifest.counts, league: manifest.league, outputs: ['players_normalized.csv','scoring_rules_normalized.csv','draft_order.csv','teams_normalized.csv','data_manifest.json'] }, null, 2));
