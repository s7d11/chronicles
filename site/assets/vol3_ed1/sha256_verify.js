/**
 * Client-side K-Veritas SHA-256 Receipt Chain Verifier.
 * Matches `veritas_lab/domain/receipts.py` bit-for-bit (canonical JSON + chained digest).
 * Works in browsers (Web Crypto API) and Node.js (for Python<->JS parity tests).
 */

export const GENESIS_RECEIPT_HASH = "0".repeat(64);

/**
 * Deterministic JSON serialization matching Python:
 * json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
 */
export function canonicalJsonStr(value) {
  if (value === null || value === undefined) return "null";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (typeof value === "number") {
    if (!Number.isFinite(value)) return "null";
    return Object.is(value, -0) ? "0" : String(value);
  }
  if (typeof value === "string") return JSON.stringify(value);
  if (Array.isArray(value)) {
    return "[" + value.map((item) => canonicalJsonStr(item)).join(",") + "]";
  }
  if (typeof value === "object") {
    const keys = Object.keys(value).sort();
    const parts = keys.map((k) => JSON.stringify(k) + ":" + canonicalJsonStr(value[k]));
    return "{" + parts.join(",") + "}";
  }
  return JSON.stringify(String(value));
}

export async function sha256Text(text) {
  const bytes = new TextEncoder().encode(String(text));
  if (globalThis.crypto && globalThis.crypto.subtle) {
    const digest = await globalThis.crypto.subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(digest))
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
  }
  // Node.js fallback for CLI parity verification
  const { createHash } = await import("node:crypto");
  return createHash("sha256").update(bytes).digest("hex");
}

export async function sha256Canonical(obj) {
  return sha256Text(canonicalJsonStr(obj));
}

export async function computeChainedReceiptHash({
  prev_receipt_sha256,
  turn_id,
  prompt_sha256,
  params_sha256,
  response_sha256,
  env_sha256,
  trap_commit_sha256,
}) {
  const joined = [
    prev_receipt_sha256,
    turn_id,
    prompt_sha256,
    params_sha256,
    response_sha256,
    env_sha256,
    trap_commit_sha256,
  ].join("|");
  return sha256Text(joined);
}

/**
 * Independently verify a single K-Veritas execution receipt in the browser.
 * Returns { valid, recomputed_receipt_sha256, checks }.
 */
export async function verifySingleReceipt(receipt, expectedPrevHash = null) {
  const promptHash = await sha256Canonical({
    system: receipt.system_prompt ?? "",
    user: receipt.user_prompt ?? "",
  });
  const paramsHash = await sha256Canonical(receipt.inference_params ?? {});
  const responseHash = await sha256Text(receipt.response_text ?? "");
  const envHash = await sha256Canonical(receipt.system_env ?? {});
  const prevHash = String(receipt.prev_receipt_sha256 ?? GENESIS_RECEIPT_HASH);
  const receiptHash = await computeChainedReceiptHash({
    prev_receipt_sha256: prevHash,
    turn_id: String(receipt.turn_id ?? ""),
    prompt_sha256: promptHash,
    params_sha256: paramsHash,
    response_sha256: responseHash,
    env_sha256: envHash,
    trap_commit_sha256: String(receipt.trap_commit_sha256 ?? ""),
  });

  const checks = {
    prompt_match: promptHash === receipt.prompt_sha256,
    params_match: paramsHash === receipt.params_sha256,
    response_match: responseHash === receipt.response_sha256,
    env_match: envHash === receipt.env_sha256,
    chain_link_match: expectedPrevHash === null ? true : prevHash === expectedPrevHash,
    receipt_match: receiptHash === receipt.receipt_sha256,
  };

  return {
    valid: Object.values(checks).every(Boolean),
    recomputed_receipt_sha256: receiptHash,
    checks,
  };
}

export async function verifyReceiptChain(receipts) {
  const list = Array.isArray(receipts) ? receipts : [];
  if (list.length === 0) {
    return { valid: true, count: 0, head_sha256: GENESIS_RECEIPT_HASH, errors: [] };
  }
  const errors = [];
  let prev = list[0].seq === 1 ? GENESIS_RECEIPT_HASH : String(list[0].prev_receipt_sha256 ?? GENESIS_RECEIPT_HASH);
  for (let i = 0; i < list.length; i++) {
    const r = list[i];
    const res = await verifySingleReceipt(r, prev);
    if (!res.valid) {
      errors.push(`Receipt seq=${r.seq} (${r.turn_id}) failed cryptographic check.`);
    }
    prev = String(r.receipt_sha256 ?? "");
  }
  return {
    valid: errors.length === 0,
    count: list.length,
    head_sha256: prev,
    errors,
  };
}
