// Paste ONCE into DevTools console on the Chrome Fantrax draft tab.
// Polls getLiveDraft every 10s and pushes state to the local server.
// Stop with: clearInterval(window.__fxPoll)
(() => {
  // Your Fantrax league id: grab it from the draft-room URL.
  const L = "YOUR_LEAGUE_ID";
  const SINK = "http://127.0.0.1:8777/state";

  async function tick() {
    try {
      const r = await fetch("/fxpa/req?leagueId=" + L, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          msgs: [{ method: "getLiveDraft", data: { leagueId: L } }],
        }),
      });
      const j = await r.json();
      const d = (j.responses && j.responses[0] && j.responses[0].data) || {};
      const m = d.miscData || {};
      const pi = d.pickInfo || {};
      const made = (d.draftPicksOrdered || [])
        .filter((p) => p.statusId !== "1")
        .map((p) => ({
          round: p.round,
          pick: p.pickNumber,
          teamId: p.teamId,
          scorerId: p.scorerId || p.playerId || null,
        }));
      const state = {
        ts: Date.now(),
        myTeamId: m.myTeamId || null,
        started: m.draftStarted,
        completed: pi.completed,
        upcoming: pi.upcomingOverallPickNumber,
        onClock: pi.upcomingPickerId,
        timeLeft: pi.timeLeft,
        made,
      };
      await fetch(SINK, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(state),
      });
      console.log("[fx]", state.upcoming, made.length + " made");
    } catch (e) {
      console.warn("[fx] poll failed:", e.message);
    }
  }

  clearInterval(window.__fxPoll);
  window.__fxPoll = setInterval(tick, 10000);
  tick();
  console.log("[fx] polling every 10s -> " + SINK);
})();
