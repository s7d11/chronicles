/**
 * LocalStorage Save Adapter & In-Memory Test Adapter (Infrastructure layer).
 * Wraps browser storage behind a namespaced, version-safe JSON boundary.
 */

export class BrowserStorageAdapter {
  /**
   * @param {{ namespace?: string, storage?: Storage }} [options]
   */
  constructor(options = {}) {
    this._namespace = String(options.namespace || "chronicle.ed9.karato");
    this._storage =
      options.storage || (typeof window !== "undefined" && window.localStorage ? window.localStorage : null);
  }

  _key(slot) {
    return `${this._namespace}:${String(slot || "default")}`;
  }

  save(slot, payload) {
    if (!this._storage) {
      return false;
    }
    this._storage.setItem(this._key(slot), JSON.stringify(payload));
    return true;
  }

  load(slot) {
    if (!this._storage) {
      return null;
    }
    const raw = this._storage.getItem(this._key(slot));
    if (!raw) {
      return null;
    }
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  }

  clear(slot) {
    if (!this._storage) {
      return false;
    }
    this._storage.removeItem(this._key(slot));
    return true;
  }
}

export class MemoryStorageAdapter {
  constructor() {
    this._store = new Map();
  }

  save(slot, payload) {
    this._store.set(String(slot || "default"), JSON.stringify(payload));
    return true;
  }

  load(slot) {
    const raw = this._store.get(String(slot || "default"));
    return raw ? JSON.parse(raw) : null;
  }

  clear(slot) {
    return this._store.delete(String(slot || "default"));
  }
}
