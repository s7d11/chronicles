import { checkBearerAuth, sendJson, setCorsHeaders } from "../lib/chronicle.js";
import { advanceVol2ExchangeStep } from "../lib/vol2_engine.js";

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
    const result = await advanceVol2ExchangeStep({ persistHf: true });
    return sendJson(res, {
      ...result,
      cron: true,
      timestamp: new Date().toISOString(),
    });
  } catch (err) {
    return sendJson(res, { ok: false, error: err?.message || String(err) }, 500);
  }
}
