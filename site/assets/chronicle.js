/**
 * The Sebeni Chronicle — Layered Shared Client Engine
 *
 * Architecture (Software Craftsmanship):
 *  1. Infrastructure Layer: ThemeStore, ManifestStore (cached, single-flight fetchJson)
 *  2. Domain Layer:         PublicationGraph (pure functions, zero DOM coupling)
 *  3. Presentation Layer:   BrandRenderer, NavRenderer, LineageRenderer, FrontArchiveController
 */
(function (globalScope) {
  "use strict";

  const THEME_KEY = "sebeni_chronicle_theme";
  const MANIFEST_CACHE_KEY = "sebeni_chronicle_manifest_v2";
  const MANIFEST_TTL_MS = 5 * 60 * 1000;

  /* ========================================================================
     1. UTILITIES & INFRASTRUCTURE LAYER
     ======================================================================== */

  function esc(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function getSiteRoot() {
    if (typeof document === "undefined" || !document.body) return ".";
    const raw = (document.body.dataset && document.body.dataset.root) || ".";
    return raw.replace(/\/+$/, "") || ".";
  }

  function resolveSiteUrl(relPath) {
    const clean = String(relPath || "").replace(/^\/+/, "");
    const root = getSiteRoot();
    if (!root || root === ".") return clean;
    return `${root}/${clean}`;
  }

  const inFlightRequests = new Map();

  async function fetchJson(url, timeoutMs = 10000) {
    if (inFlightRequests.has(url)) {
      return inFlightRequests.get(url);
    }
    const promise = (async () => {
      const ac = typeof AbortController !== "undefined" ? new AbortController() : null;
      const tid = ac ? setTimeout(() => ac.abort(), timeoutMs) : null;
      try {
        const res = await fetch(url, {
          cache: "default",
          signal: ac ? ac.signal : undefined,
        });
        if (!res.ok) throw new Error(`HTTP ${res.status} loading ${url}`);
        return await res.json();
      } finally {
        if (tid) clearTimeout(tid);
        inFlightRequests.delete(url);
      }
    })();
    inFlightRequests.set(url, promise);
    return promise;
  }

  const ManifestStore = {
    memoryCache: null,

    async load() {
      if (Array.isArray(this.memoryCache)) return this.memoryCache;
      const url = resolveSiteUrl("data/editions.json");
      try {
        const raw = typeof sessionStorage !== "undefined" ? sessionStorage.getItem(MANIFEST_CACHE_KEY) : null;
        if (raw) {
          const parsed = JSON.parse(raw);
          if (parsed && Array.isArray(parsed.data) && Date.now() - Number(parsed.ts || 0) < MANIFEST_TTL_MS) {
            this.memoryCache = parsed.data;
            return this.memoryCache;
          }
        }
      } catch (_storageErr) {}

      const data = await fetchJson(url);
      if (Array.isArray(data)) {
        this.memoryCache = data;
        try {
          if (typeof sessionStorage !== "undefined") {
            sessionStorage.setItem(MANIFEST_CACHE_KEY, JSON.stringify({ ts: Date.now(), data }));
          }
        } catch (_storageErr) {}
      }
      return Array.isArray(data) ? data : [];
    },
  };

  const ThemeStore = {
    apply(theme) {
      const next = theme === "evening" ? "evening" : "newsprint";
      document.documentElement.dataset.theme = next;
      const btn = document.getElementById("themeToggle");
      if (btn) {
        btn.textContent = next === "evening" ? "Newsprint" : "Evening";
        btn.setAttribute("aria-pressed", next === "evening" ? "true" : "false");
      }
    },

    init() {
      let saved = "newsprint";
      try {
        saved = localStorage.getItem(THEME_KEY) || "newsprint";
      } catch (_e) {}
      this.apply(saved);

      const btn = document.getElementById("themeToggle");
      if (!btn || btn.dataset.themeBound) return;
      btn.dataset.themeBound = "1";
      btn.addEventListener("click", () => {
        const next = document.documentElement.dataset.theme === "evening" ? "newsprint" : "evening";
        this.apply(next);
        try {
          localStorage.setItem(THEME_KEY, next);
        } catch (_e) {}
      });
    },
  };

  /* ========================================================================
     2. DOMAIN LAYER — PublicationGraph (Pure, Zero DOM Dependency)
     ======================================================================== */

  const PublicationGraph = {
    buildGraph(editions) {
      const list = Array.isArray(editions) ? editions.filter((item) => item && item.id) : [];
      const byId = {};
      const referencedBy = {};

      list.forEach((item) => {
        byId[item.id] = item;
        referencedBy[item.id] = [];
      });

      list.forEach((item) => {
        (item.builds_on || []).forEach((ref) => {
          if (ref && ref.id && byId[ref.id] && !referencedBy[ref.id].some((x) => x.item.id === item.id)) {
            referencedBy[ref.id].push({ item, note: ref.note || "" });
          }
        });
        if (
          item.parent_edition &&
          byId[item.parent_edition] &&
          !referencedBy[item.parent_edition].some((x) => x.item.id === item.id)
        ) {
          referencedBy[item.parent_edition].push({
            item,
            note: `Companion publication for ${byId[item.parent_edition].short_title || item.parent_edition}.`,
          });
        }
      });

      const numbered = list
        .filter((x) => x.is_edition && typeof x.issue_num === "number")
        .sort((a, b) => a.issue_num - b.issue_num);
      const latestEdition = numbered.length ? numbered[numbered.length - 1] : list[0] || null;

      return { editions: list, byId, referencedBy, numbered, latestEdition };
    },

    getEffectiveIssueNum(graph, item) {
      if (!item) return null;
      if (typeof item.issue_num === "number") return item.issue_num;
      if (item.parent_edition && graph.byId[item.parent_edition]) {
        const parentNum = graph.byId[item.parent_edition].issue_num;
        return typeof parentNum === "number" ? parentNum : null;
      }
      return null;
    },

    getPrevNext(graph, pageId) {
      const current = graph.byId[pageId];
      const eff = this.getEffectiveIssueNum(graph, current);
      if (typeof eff !== "number") return { prev: null, next: null };
      const prev = [...graph.numbered].reverse().find((x) => x.issue_num < eff) || null;
      const next = graph.numbered.find((x) => x.issue_num > eff) || null;
      return { prev, next };
    },

    getLineage(graph, pageId) {
      const current = graph.byId[pageId];
      if (!current) {
        return { hasNewer: false, followUps: [], buildsList: [], forwardList: [] };
      }
      const eff = this.getEffectiveIssueNum(graph, current);
      const latest = graph.latestEdition;
      const hasNewer = Boolean(
        latest && typeof eff === "number" && typeof latest.issue_num === "number" && eff < latest.issue_num
      );

      const followUps = hasNewer
        ? [latest, ...(graph.referencedBy[current.id] || []).map((x) => x.item)].filter(
            (x, i, arr) => x && x.id !== current.id && arr.findIndex((y) => y.id === x.id) === i
          )
        : [];

      const buildsList = [...(current.builds_on || [])];
      if (
        current.parent_edition &&
        graph.byId[current.parent_edition] &&
        !buildsList.some((x) => x.id === current.parent_edition)
      ) {
        buildsList.unshift({
          id: current.parent_edition,
          note: `Parent edition for ${current.short_title || current.id}.`,
        });
      }

      const forwardList = [...(graph.referencedBy[current.id] || [])];
      graph.numbered.forEach((ed) => {
        if (
          typeof eff === "number" &&
          ed.issue_num > eff &&
          ed.id !== current.id &&
          !forwardList.some((x) => x.item.id === ed.id)
        ) {
          forwardList.push({ item: ed, note: `Published ${ed.date}.` });
        }
      });

      return { hasNewer, followUps, buildsList, forwardList };
    },

    filterEditions(editions, filter) {
      const list = Array.isArray(editions) ? editions : [];
      if (filter === "vol1") {
        return list.filter((ed) => ed.is_edition && String(ed.id || "").startsWith("vol-01-"));
      }
      if (filter === "vol2") {
        return list.filter((ed) => ed.is_edition && String(ed.id || "").startsWith("vol-02-"));
      }
      if (filter === "vol3") {
        return list.filter((ed) => ed.is_edition && String(ed.id || "").startsWith("vol-03-"));
      }
      if (filter === "observatories") {
        return list.filter((ed) => !ed.is_edition);
      }
      return list;
    },
  };

  /* ========================================================================
     3. PRESENTATION LAYER — Brand, Mobile Nav, Continuity & Archive
     ======================================================================== */

  const BrandRenderer = {
    init(pageId) {
      const crestUrl = resolveSiteUrl("assets/chronicles_crest.png");
      const homeUrl = resolveSiteUrl("index.html");
      const masthead = document.querySelector(".masthead");

      // Always keep a visible Front Page / Home link on the left of the folio bar on subpages
      if (pageId && pageId !== "front") {
        const folio = document.querySelector(".folio-bar");
        if (folio && !folio.querySelector(".folio-home-link")) {
          const homeLink = document.createElement("a");
          homeLink.className = "folio-home-link";
          homeLink.href = homeUrl;
          homeLink.textContent = "\u2190 Front Page";
          folio.insertBefore(homeLink, folio.firstChild);
        }
      }

      if (masthead) {
        const h1 = masthead.querySelector("h1");
        if (h1 && !masthead.querySelector(".masthead-crest")) {
          const wrap = document.createElement("div");
          wrap.className = "masthead-brand";
          const link = document.createElement("a");
          link.className = "masthead-crest-link";
          link.href = homeUrl;
          link.setAttribute("aria-label", "The Sebeni Chronicle Home");
          const img = document.createElement("img");
          img.className = "masthead-crest";
          img.src = crestUrl;
          img.alt = "The Sebeni Chronicle crest";
          img.width = 44;
          img.height = 44;
          img.decoding = "async";
          link.appendChild(img);
          h1.parentNode.insertBefore(wrap, h1);
          wrap.appendChild(link);
          wrap.appendChild(h1);
        }
        return;
      }

      const folio = document.querySelector(".folio-bar");
      const firstChild = folio && folio.firstElementChild;
      if (folio && firstChild && !folio.querySelector(".folio-crest")) {
        const wrap = document.createElement("span");
        wrap.className = "folio-brand-wrap";
        const link = document.createElement("a");
        link.className = "folio-crest-link";
        link.href = homeUrl;
        link.title = "The Sebeni Chronicle Home";
        const img = document.createElement("img");
        img.className = "folio-crest";
        img.src = crestUrl;
        img.alt = "SC";
        img.width = 24;
        img.height = 24;
        img.decoding = "async";
        link.appendChild(img);
        firstChild.parentNode.insertBefore(wrap, firstChild);
        wrap.appendChild(link);
        wrap.appendChild(firstChild);
      }
    },
  };

  const NavRenderer = {
    render(graph, pageId) {
      const navEl = document.querySelector("nav.ed-nav[data-chronicle-nav]");
      if (!navEl) return null;

      const preserved = [...navEl.querySelectorAll('a[data-keep-nav="1"]')].map((a) => a.outerHTML);
      const navEditions = graph.editions.filter(
        (ed) => ed.is_edition || ed.id === "mali13-leaderboard" || ed.id === pageId
      );

      const navLinks = [
        `<a href="${esc(resolveSiteUrl("index.html"))}"${pageId === "front" ? ' class="active"' : ""}>Front Page</a>`,
        ...navEditions.map((ed) => {
          const label = esc(ed.short_title || ed.title);
          return `<a href="${esc(resolveSiteUrl(ed.url))}"${ed.id === pageId ? ' class="active"' : ""}>${label}</a>`;
        }),
        ...preserved,
      ];
      navEl.innerHTML = navLinks.join("");
      navEl.setAttribute("aria-label", "Chronicle Editions");

      // Wrap in responsive mobile disclosure bar once
      let wrap = navEl.parentElement && navEl.parentElement.classList.contains("ed-nav-wrap")
        ? navEl.parentElement
        : null;

      if (!wrap && navEl.parentNode) {
        wrap = document.createElement("div");
        wrap.className = "ed-nav-wrap";

        const currentLabel =
          pageId === "front"
            ? "Front Page"
            : (graph.byId[pageId] && (graph.byId[pageId].short_title || graph.byId[pageId].title)) || "Editions";

        const mobileBar = document.createElement("div");
        mobileBar.className = "ed-nav-mobile-bar";
        mobileBar.innerHTML = `
          <span class="ed-nav-current">${esc(currentLabel)}</span>
          <button type="button" class="ed-nav-toggle" aria-expanded="false">Editions Menu</button>
        `;

        navEl.parentNode.insertBefore(wrap, navEl);
        wrap.appendChild(mobileBar);
        wrap.appendChild(navEl);
        navEl.classList.add("is-wrapped");

        const toggleBtn = mobileBar.querySelector(".ed-nav-toggle");
        const setOpen = (open) => {
          wrap.classList.toggle("is-open", open);
          toggleBtn.setAttribute("aria-expanded", open ? "true" : "false");
          toggleBtn.textContent = open ? "Close Menu" : "Editions Menu";
        };
        toggleBtn.addEventListener("click", () => setOpen(!wrap.classList.contains("is-open")));
        navEl.addEventListener("click", (evt) => {
          if (evt.target && evt.target.closest("a")) setOpen(false);
        });
        document.addEventListener("keydown", (evt) => {
          if (evt.key === "Escape" && wrap.classList.contains("is-open")) {
            setOpen(false);
            toggleBtn.focus();
          }
        });
      }

      return wrap || navEl;
    },
  };

  const LineageRenderer = {
    render(graph, pageId, navAnchor) {
      const current = graph.byId[pageId];
      if (!current || pageId === "front") return;

      const lineage = PublicationGraph.getLineage(graph, pageId);
      const { prev, next } = PublicationGraph.getPrevNext(graph, pageId);

      // 1. Quiet top inline editorial lineage note
      if (!document.getElementById("chronicleLineageStrip")) {
        const anchor = document.querySelector("nav.ed-subnav") || navAnchor;
        if (anchor && anchor.parentNode) {
          const strip = document.createElement("div");
          strip.id = "chronicleLineageStrip";

          if (lineage.hasNewer && graph.latestEdition) {
            strip.className = "lineage-strip";
            const links = lineage.followUps
              .slice(0, 4)
              .map(
                (ed) =>
                  `<a class="lineage-pill" href="${esc(resolveSiteUrl(ed.url))}">${esc(ed.short_title || ed.title)} &rarr;</a>`
              )
              .join("");
            strip.innerHTML = `
              <div><span class="lineage-label">Newer Edition Published:</span> ${esc(graph.latestEdition.short_title)} (${esc(graph.latestEdition.date)})</div>
              <div class="lineage-links">${links}</div>
            `;
            anchor.insertAdjacentElement("afterend", strip);
          } else if (lineage.buildsList.length) {
            strip.className = "lineage-strip older-ref";
            const links = lineage.buildsList
              .map((b) => graph.byId[b.id])
              .filter(Boolean)
              .slice(0, 4)
              .map(
                (ed) =>
                  `<a class="lineage-pill" href="${esc(resolveSiteUrl(ed.url))}">&larr; ${esc(ed.short_title || ed.title)}</a>`
              )
              .join("");
            strip.innerHTML = `
              <div><span class="lineage-label">Builds on:</span> Earlier dispatches referenced by ${esc(current.short_title)}</div>
              <div class="lineage-links">${links}</div>
            `;
            anchor.insertAdjacentElement("afterend", strip);
          }
        }
      }

      // 2. Streamlined bottom continuity pager + collapsible lineage details
      if (!document.getElementById("chronicleCrossNav")) {
        const sheet = document.querySelector(".sheet");
        if (!sheet) return;
        const colophon = sheet.querySelector("footer.colophon");

        const leftSlot = prev
          ? `<a class="pager-slot pk-link" href="${esc(resolveSiteUrl(prev.url))}"><span class="pk">&larr; Previous Edition</span><span>${esc(prev.short_title)}</span></a>`
          : `<div class="pager-slot muted"><span class="pk">Series Start</span><span>Vol. I, No. 1</span></div>`;

        const rightSlot = next
          ? `<a class="pager-slot right pk-link" href="${esc(resolveSiteUrl(next.url))}"><span class="pk">Next Edition &rarr;</span><span>${esc(next.short_title)}</span></a>`
          : `<div class="pager-slot right muted"><span class="pk">Current Issue</span><span>Latest Published</span></div>`;

        const centerSlot = `<a class="pager-slot center pk-link" href="${esc(resolveSiteUrl("index.html#archive"))}"><span class="pk">Archive</span><span>All Editions</span></a>`;

        const colsHtml = [];
        if (lineage.buildsList.length) {
          colsHtml.push(`
            <div class="cont-col">
              <h4>Builds On</h4>
              <ul>
                ${lineage.buildsList
                  .map((b) => {
                    const target = graph.byId[b.id];
                    if (!target) return "";
                    return `<li><a href="${esc(resolveSiteUrl(target.url))}"><strong>${esc(target.short_title || target.title)}</strong></a>${b.note ? ` — ${esc(b.note)}` : ""}</li>`;
                  })
                  .join("")}
              </ul>
            </div>
          `);
        }
        if (lineage.forwardList.length) {
          colsHtml.push(`
            <div class="cont-col">
              <h4>Continued In</h4>
              <ul>
                ${lineage.forwardList
                  .map(
                    ({ item, note }) =>
                      `<li><a href="${esc(resolveSiteUrl(item.url))}"><strong>${esc(item.short_title || item.title)}</strong></a>${note ? ` — ${esc(note)}` : ""}</li>`
                  )
                  .join("")}
              </ul>
            </div>
          `);
        }

        const detailsHtml = colsHtml.length
          ? `<details class="lineage-details">
              <summary>Editorial Lineage &amp; Cross-References (${lineage.buildsList.length + lineage.forwardList.length})</summary>
              <div class="continuity-grid${colsHtml.length === 1 ? " single" : ""}">${colsHtml.join("")}</div>
            </details>`
          : "";

        const sec = document.createElement("section");
        sec.id = "chronicleCrossNav";
        sec.className = "chronicle-continuity";
        sec.setAttribute("aria-label", "Chronicle Edition Continuity");
        sec.innerHTML = `
          <div class="cont-head">
            <h3>Chronicle Continuity</h3>
            <span class="tag ${esc(current.tagCls || "sebeni")}">${esc(current.vol_issue)}</span>
          </div>
          <div class="continuity-pager">${leftSlot}${centerSlot}${rightSlot}</div>
          ${detailsHtml}
        `;
        if (colophon) colophon.parentNode.insertBefore(sec, colophon);
        else sheet.appendChild(sec);
      }
    },
  };

  const FrontArchiveController = {
    renderRows(tbody, editions) {
      if (!tbody) return;
      if (!editions.length) {
        tbody.innerHTML = `<tr><td colspan="4">No dispatches match this filter.</td></tr>`;
        return;
      }
      tbody.innerHTML = editions
        .map(
          (ed) => `
          <tr>
            <td style="white-space:nowrap">${esc(ed.vol_issue)}</td>
            <td class="num">${esc(ed.date)}</td>
            <td>
              <a href="${esc(ed.url)}"><strong>${esc(ed.title)}</strong></a>
              <div style="color:var(--ink-muted);margin-top:3px;line-height:1.48">${esc(ed.summary)}</div>
            </td>
            <td><span class="tag ${esc(ed.tagCls || "sebeni")}">${esc(ed.kind)}</span></td>
          </tr>
        `
        )
        .join("");
    },

    init(editions) {
      const tbody = document.getElementById("editionsArchiveBody");
      if (!tbody) return;
      this.renderRows(tbody, editions);

      const filterBar = document.getElementById("archiveFilter");
      if (!filterBar || filterBar.dataset.bound) return;
      filterBar.dataset.bound = "1";

      const buttons = [...filterBar.querySelectorAll("button[data-filter]")];
      buttons.forEach((btn) => {
        btn.addEventListener("click", () => {
          const mode = btn.dataset.filter || "all";
          buttons.forEach((b) => {
            const active = b === btn;
            b.classList.toggle("active", active);
            b.setAttribute("aria-pressed", active ? "true" : "false");
          });
          this.renderRows(tbody, PublicationGraph.filterEditions(editions, mode));
        });
      });
    },
  };

  const FooterRenderer = {
    init(pageId) {
      const colophon = document.querySelector("footer.colophon");
      if (!colophon || colophon.querySelector(".colophon-links")) return;

      const homeUrl = resolveSiteUrl("index.html");
      const philUrl = resolveSiteUrl("philosophy.html");
      const archiveUrl = resolveSiteUrl("index.html#archive");

      const nav = document.createElement("div");
      nav.className = "colophon-links";
      nav.innerHTML = [
        pageId === "front" ? "" : `<a href="${esc(homeUrl)}">Front Page</a>`,
        `<a href="${esc(philUrl)}"${pageId === "chronicle-philosophy" ? ' aria-current="page"' : ""}>Philosophy &amp; Rationale</a>`,
        `<a href="${esc(archiveUrl)}">Editions Archive</a>`,
      ]
        .filter(Boolean)
        .join("");
      colophon.appendChild(nav);
    },
  };

  /* ========================================================================
     4. BOOTSTRAP & PUBLIC EXPORTS
     ======================================================================== */

  async function bootstrap() {
    const pageId = (document.body && document.body.dataset && document.body.dataset.pageId) || "";
    ThemeStore.init();
    BrandRenderer.init(pageId);
    FooterRenderer.init(pageId);
    let editions = [];
    try {
      editions = await ManifestStore.load();
    } catch (_err) {
      return;
    }
    if (!editions.length) return;

    const graph = PublicationGraph.buildGraph(editions);
    const navAnchor = NavRenderer.render(graph, pageId);

    document.querySelectorAll("a[data-ref-id]").forEach((a) => {
      const target = graph.byId[a.dataset.refId];
      if (target) a.href = resolveSiteUrl(target.url);
    });

    LineageRenderer.render(graph, pageId, navAnchor);
    if (pageId === "front") {
      FrontArchiveController.init(editions);
    }
  }

  const ChronicleApi = {
    esc,
    fetchJson,
    resolveSiteUrl,
    Graph: PublicationGraph,
  };

  if (typeof window !== "undefined") {
    window.Chronicle = ChronicleApi;
    document.addEventListener("DOMContentLoaded", bootstrap);
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = ChronicleApi;
  }
})(typeof globalThis !== "undefined" ? globalThis : this);
