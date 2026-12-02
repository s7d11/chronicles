import crypto from "node:crypto";

export const MULTI13 = [
  "bam", "bmq", "boz", "dtm", "ful", "kao", "mey", "mku", "myk", "ses", "snk", "spp", "taq",
];

export const DATASET_14 = [...MULTI13, "bbo"];

export const HF_REPOS = {
  ed1: process.env.ED1_STATE_REPO || "s7d11/chronicles-edition1-state",
  ed2: process.env.SWARM_STATE_REPO || "s7d11/chronicles-edition2-state",
  ed3: process.env.ED3_STATE_REPO || "s7d11/chronicles-edition3-state",
  ed4: process.env.ED4_STATE_REPO || "s7d11/chronicles-edition4-state",
  vol2: process.env.VOL2_STATE_REPO || "s7d11/chronicles-vol2-mali",
  vol2Ed2: process.env.VOL2_ED2_STATE_REPO || "s7d11/chronicles-vol2-ed2",
  vol1Ed6: process.env.VOL1_ED6_STATE_REPO || "s7d11/chronicles-vol1-ed6-rules",
};

export const FS_PROJECT = process.env.GCP_FIRESTORE_PROJECT || "mlgramv1";
export const FS_DB = process.env.GCP_FIRESTORE_DB || "chronicles-live";
export const FS_BASE = `https://firestore.googleapis.com/v1/projects/${FS_PROJECT}/databases/${FS_DB}/documents`;

const CACHE = new Map();
const CACHE_TTL_MS = 20_000;

export function setCorsHeaders(res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Authorization, Content-Type");
}

export function sendJson(res, data, status = 200) {
  setCorsHeaders(res);
  res.status(status);
  res.setHeader("Content-Type", "application/json; charset=utf-8");
  res.setHeader("Cache-Control", "no-store");
  res.send(JSON.stringify(data));
}

export function sendSseEvents(res, events, { doneEvent = "" } = {}) {
  setCorsHeaders(res);
  res.status(200);
  res.setHeader("Content-Type", "text/event-stream; charset=utf-8");
  res.setHeader("Cache-Control", "no-cache, no-store, must-revalidate");
  res.setHeader("Connection", "keep-alive");

  const chunks = [];
  for (const ev of events) {
    chunks.push(`data: ${JSON.stringify(ev)}\n\n`);
  }
  if (doneEvent) {
    chunks.push(`event: ${doneEvent}\ndata: ${JSON.stringify({ count: events.length })}\n\n`);
  }
  res.send(chunks.join(""));
}

export async function readJsonBody(req) {
  if (req.body && typeof req.body === "object") return req.body;
  if (typeof req.body === "string") {
    return req.body.trim() ? JSON.parse(req.body) : {};
  }
  const chunks = [];
  for await (const ch of req) {
    chunks.push(Buffer.isBuffer(ch) ? ch : Buffer.from(ch));
  }
  const raw = Buffer.concat(chunks).toString("utf8").trim();
  return raw ? JSON.parse(raw) : {};
}

export function checkBearerAuth(req) {
  const expectedAdmin = (process.env.SWARM_ADMIN_TOKEN || "").trim();
  const expectedCron = (process.env.CRON_SECRET || "").trim();
  if (!expectedAdmin && !expectedCron) {
    return { ok: false, status: 503, error: "Server auth tokens are not configured" };
  }
  const auth = String(req.headers.authorization || "");
  if (!auth.startsWith("Bearer ")) {
    return { ok: false, status: 401, error: "Missing Bearer token" };
  }
  const token = auth.slice("Bearer ".length).trim();
  const match = (cand) => {
    if (!cand) return false;
    const a = Buffer.from(token, "utf8");
    const b = Buffer.from(cand, "utf8");
    return a.length === b.length && crypto.timingSafeEqual(a, b);
  };
  if (match(expectedAdmin) || match(expectedCron)) {
    return { ok: true };
  }
  return { ok: false, status: 401, error: "Invalid token" };
}

function hfHeaders() {
  const tok = (process.env.HF_KEY || process.env.HF_TOKEN || "").trim();
  return tok ? { Authorization: `Bearer ${tok}` } : {};
}

export async function fetchHfText(repoId, filePath, { bypassCache = false, timeoutMs = 12_000 } = {}) {
  const key = `hf:${repoId}:${filePath}`;
  const now = Date.now();
  if (!bypassCache && CACHE.has(key)) {
    const hit = CACHE.get(key);
    if (now - hit.ts < CACHE_TTL_MS) return hit.val;
  }
  const url = `https://huggingface.co/datasets/${repoId}/resolve/main/${filePath}`;
  const ac = new AbortController();
  const tid = setTimeout(() => ac.abort(), timeoutMs);
  try {
    const r = await fetch(url, { headers: hfHeaders(), signal: ac.signal, cache: "no-store" });
    if (!r.ok) {
      throw new Error(`HF ${repoId}/${filePath} HTTP ${r.status}`);
    }
    const text = await r.text();
    CACHE.set(key, { ts: now, val: text });
    return text;
  } finally {
    clearTimeout(tid);
  }
}

export async function fetchHfJson(repoId, filePath, opts = {}) {
  const raw = await fetchHfText(repoId, filePath, opts);
  return JSON.parse(raw);
}

export async function fetchHfJsonl(repoId, filePath, opts = {}) {
  const raw = await fetchHfText(repoId, filePath, opts);
  const rows = [];
  for (const line of raw.split(/\r?\n/)) {
    const s = line.trim();
    if (!s) continue;
    try {
      rows.push(JSON.parse(s));
    } catch (_) {}
  }
  return rows;
}

export function decodeFsValue(v) {
  if (!v || typeof v !== "object") return v;
  if ("stringValue" in v) return v.stringValue;
  if ("integerValue" in v) return Number(v.integerValue);
  if ("doubleValue" in v) return Number(v.doubleValue);
  if ("booleanValue" in v) return Boolean(v.booleanValue);
  if ("nullValue" in v) return null;
  if ("timestampValue" in v) return v.timestampValue;
  if ("arrayValue" in v) return (v.arrayValue.values || []).map(decodeFsValue);
  if ("mapValue" in v) {
    const out = {};
    for (const [k, val] of Object.entries(v.mapValue.fields || {})) {
      out[k] = decodeFsValue(val);
    }
    return out;
  }
  return v;
}

export async function fetchFirestoreDoc(docPath, { timeoutMs = 6000 } = {}) {
  const ac = new AbortController();
  const tid = setTimeout(() => ac.abort(), timeoutMs);
  try {
    const r = await fetch(`${FS_BASE}/${docPath}`, { signal: ac.signal, cache: "no-store" });
    if (!r.ok) return null;
    const j = await r.json();
    if (!j || !j.fields) return null;
    return decodeFsValue({ mapValue: { fields: j.fields } });
  } catch (_) {
    return null;
  } finally {
    clearTimeout(tid);
  }
}

export async function commitHfFiles(repoId, commitMessage, filesMap, { retries = 3 } = {}) {
  const tok = (process.env.HF_KEY || process.env.HF_TOKEN || "").trim();
  if (!tok) {
    throw new Error("Missing HF_KEY / HF_TOKEN for Hugging Face commit");
  }
  const lines = [
    JSON.stringify({ key: "header", value: { summary: commitMessage } }),
  ];
  for (const [pathInRepo, content] of Object.entries(filesMap)) {
    const buf = Buffer.isBuffer(content) ? content : Buffer.from(String(content), "utf8");
    lines.push(
      JSON.stringify({
        key: "file",
        value: {
          path: pathInRepo,
          encoding: "base64",
          content: buf.toString("base64"),
        },
      })
    );
  }
  const url = `https://huggingface.co/api/datasets/${repoId}/commit/main`;
  const payload = lines.join("\n") + "\n";

  let lastErr = null;
  for (let attempt = 0; attempt <= retries; attempt++) {
    const r = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${tok}`,
        "Content-Type": "application/x-ndjson",
      },
      body: payload,
    });
    if (r.ok) {
      const j = await r.json();
      for (const p of Object.keys(filesMap)) {
        CACHE.delete(`hf:${repoId}:${p}`);
      }
      return j;
    }
    const txt = await r.text().catch(() => "");
    lastErr = new Error(`HF commit HTTP ${r.status}: ${txt.slice(0, 240)}`);
    const retryable = [409, 412, 429, 500, 502, 503, 504].includes(r.status);
    if (!retryable || attempt === retries) {
      throw lastErr;
    }
    await new Promise((res) => setTimeout(res, 450 * (attempt + 1) + Math.floor(Math.random() * 250)));
  }
  throw lastErr;
}
