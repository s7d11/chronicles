import { checkBearerAuth, sendJson, setCorsHeaders } from "../lib/chronicle.js";
import { advanceVol2ExchangeStep } from "../lib/vol2_engine.js";
import { advanceVol2Ed2Episode } from "../lib/vol2_ed2_engine.js";

function summarizeSettled(settled) {
  if (settled.status === "fulfilled") {
    return { ok: true, ...settled.value };
  }
  return {
    ok: false,
    error: settled.reason?.message || String(settled.reason || "Unknown error"),
  };
}

export default async function handler(req, res) {
  if (req.method === "OPTIONS") {
    setCorsHeaders(res);
    res.status(204).end();
    return;
  }

  const auth = checkBearerAuth(req);
  if (!auth.ok) {
    return sendJson(res, { error: auth.error }, auth.status);
  }

  try {
    const [ed1Settled, ed2Settled] = await Promise.allSettled([
      advanceVol2ExchangeStep({ persistHf: true }),
      advanceVol2Ed2Episode({ persistHf: true, minCooldownSec: 0 }),
    ]);
    const vol2Ed1 = summarizeSettled(ed1Settled);
    const vol2Ed2 = summarizeSettled(ed2Settled);
    const anyOk = vol2Ed1.ok || vol2Ed2.ok;
    return sendJson(
      res,
      {
        ok: anyOk,
        cron: true,
        timestamp: new Date().toISOString(),
        vol2_ed1: vol2Ed1,
        vol2_ed2: vol2Ed2,
      },
      anyOk ? 200 : 500
    );
  } catch (err) {
    return sendJson(res, { ok: false, error: err?.message || String(err) }, 500);
  }
}
