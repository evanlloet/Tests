/*
 * L'histoire d'Actu : moteur de la frise et de la carte.
 * Aucun texte éditorial ici : tout vient de data/chronologie.js.
 */
{
  const D = window.ACTU_DATA;
  const C = window.ACTU_CARTE;
  const NS = "http://www.w3.org/2000/svg";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const sansAccents = (s) => s.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
  const calme = matchMedia("(prefers-reduced-motion: reduce)");
  const etroit = matchMedia("(max-width: 900px)");

  const TYPES = { payant: "Hebdomadaire payant", gratuit: "Gratuit", quotidien: "Quotidien", web: "Rédaction web" };
  const VERIF = { source: "Sourcé", a_verifier: "À vérifier", a_completer: "À compléter" };

  /* ---------- Données ---------- */

  // Même projection que scripts/build-carte.mjs
  const P = C.projection;
  const proj = (lon, lat) => [((lon - P.lon0) * P.k - P.minX) * P.scale + P.pad, (-(lat - P.lat0) - P.minY) * P.scale + P.pad];
  const [, , VW, VH] = C.viewBox.split(" ").map(Number);

  const chapitres = D.chapitres;
  const rang = Object.fromEntries(chapitres.map((c, i) => [c.id, i]));
  const FIN = chapitres.length - 1;

  const lieux = D.lieux.map((l) => {
    if (!(l.chapitre in rang)) console.warn("Chapitre inconnu pour le lieu", l.id, l.chapitre);
    const [x, y] = proj(l.lon, l.lat);
    return { ...l, x, y, rang: rang[l.chapitre] ?? FIN };
  });
  const parId = Object.fromEntries(lieux.map((l) => [l.id, l]));
  const [hx, hy] = proj(2.3522, 48.8566);
  const HUB = { id: "hub", x: hx, y: hy };

  const court = (titre) => titre.split(" : ")[0];
  function lienSource(id) {
    const s = D.sources[id];
    if (!s) {
      console.warn("Source inconnue :", id);
      return "";
    }
    return `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(court(s.titre))}</a>`;
  }
  const badge = (v, note) => `<span class="verif ${esc(v)}">${VERIF[v] ?? esc(v)}${note ? " · " + esc(note) : ""}</span>`;

  /* Maillage : chaque lieu relié à ses 3 plus proches voisins, plus un arbre couvrant
     minimal pour que tout le réseau soit connexe. Calculé pour les lieux visibles. */
  const cacheMaillage = new Map();
  function maillage(pts) {
    const cle = pts.map((p) => p.id).join(",");
    if (cacheMaillage.has(cle)) return cacheMaillage.get(cle);
    const d = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
    const vus = new Map();
    const ajoute = (i, j) => {
      const k = i < j ? `${i}-${j}` : `${j}-${i}`;
      if (!vus.has(k)) vus.set(k, [pts[Math.min(i, j)], pts[Math.max(i, j)]]);
    };
    pts.forEach((a, i) => {
      pts
        .map((b, j) => [j, d(a, b)])
        .filter(([j]) => j !== i)
        .sort((p, q) => p[1] - q[1])
        .slice(0, 3)
        .forEach(([j]) => ajoute(i, j));
    });
    if (pts.length) {
      const dans = new Set([0]);
      while (dans.size < pts.length) {
        let best = null;
        for (const i of dans) {
          for (let j = 0; j < pts.length; j++) {
            if (dans.has(j)) continue;
            const dist = d(pts[i], pts[j]);
            if (!best || dist < best[2]) best = [i, j, dist];
          }
        }
        dans.add(best[1]);
        ajoute(best[0], best[1]);
      }
    }
    const aretes = [...vus.values()];
    cacheMaillage.set(cle, aretes);
    return aretes;
  }

  function etatDe(i) {
    const c = chapitres[i];
    const teaser = c.carte === "teaser";
    const final = !!c.final;
    const vue = teaser || final ? FIN : i;
    const visibles = lieux.filter((l) => l.rang <= vue);
    const ajouts = c.ajouts || {};
    const nouveaux = teaser || final ? [] : lieux.filter((l) => l.rang === i || l.id in ajouts);
    const touches = new Set();
    for (let j = 1; j <= vue; j++) (chapitres[j].departements || []).forEach((dep) => touches.add(dep));
    visibles.forEach((l) => touches.add(l.dep));
    const chauds = new Set(teaser || final ? [] : c.departements || []);
    const liens = teaser || !!c.liens;
    return {
      i, c, teaser, final, visibles, nouveaux, ajouts, touches, chauds,
      zone: !!c.zone,
      aretes: liens ? maillage(visibles) : [],
      rayons: final ? visibles.map((l) => [l, HUB]) : [],
    };
  }

  /* ---------- Récit (colonne de texte) ---------- */

  const steps = $("#steps");
  steps.innerHTML = chapitres
    .map((c, i) => {
      if (c.carte === "teaser") {
        return `<header class="step intro" id="ch-${esc(c.id)}" data-i="${i}">
          <h1>${esc(c.titre)}</h1>
          <p class="chapeau">${esc(c.chapeau)}</p>
          <div class="actions">
            <button type="button" class="btn" data-aller="1">Commencer le récit</button>
            <button type="button" class="btn alt" data-aller="${FIN}">Voir le réseau aujourd'hui</button>
          </div>
        </header>`;
      }
      const evenements = c.evenements
        .map(
          (e) => `<li><time>${esc(e.date)}</time><div>${esc(e.texte)}${e.note ? ` <span class="note">${esc(e.note)}</span>` : ""}${
            e.sources.length ? `<span class="src">${e.sources.map(lienSource).join(", ")}</span>` : ""
          }${badge(e.verif)}</div></li>`,
        )
        .join("");
      const citation = c.citation ? `<blockquote><p>« ${esc(c.citation.texte)} »</p><footer>${esc(c.citation.auteur)}</footer></blockquote>` : "";
      const fin = c.final
        ? `<p class="note">Ce prototype place ${lieux.length} lieux sur la centaine de rédactions du réseau. Ceux dont la date d'arrivée n'est pas sourcée n'apparaissent qu'ici.</p>
           <p><a href="#explorer">Parcourir la liste des lieux</a> · <a href="#chiffres">Voir les chiffres</a></p>`
        : "";
      return `<article class="step" id="ch-${esc(c.id)}" data-i="${i}">
        <p class="periode-step">${esc(c.periode)}</p>
        <h2>${esc(c.titre)}</h2>
        ${c.textes.map((t) => `<p>${esc(t)}</p>`).join("")}
        ${citation}
        ${evenements ? `<ol class="events">${evenements}</ol>` : ""}
        ${fin}
      </article>`;
    })
    .join("");
  const stepEls = $$(".step[data-i]", steps);

  $("#rail").innerHTML = chapitres
    .map((c, i) => `<li><button type="button" data-aller="${i}" aria-label="${esc(c.periode)} : ${esc(c.titre)}"><span class="jalon" aria-hidden="true"></span><span class="lib">${esc(c.rail)}</span></button></li>`)
    .join("");
  const railBtns = $$("#rail button");

  /* ---------- Carte ---------- */

  const svg = $("#carte");
  svg.setAttribute("viewBox", C.viewBox);
  $("#g-deps").innerHTML = C.departements.map((d) => `<path class="dep" data-code="${esc(d.code)}" d="${esc(d.d)}"><title>${esc(d.nom)}</title></path>`).join("");
  const depEls = new Map($$("#g-deps path").map((p) => [p.dataset.code, p]));
  $("#g-ombre").innerHTML = C.departements.map((d) => `<path d="${esc(d.d)}"/>`).join("");

  const forme = (type) =>
    type === "quotidien"
      ? '<rect class="forme" x="-5" y="-5" width="10" height="10"/>'
      : type === "web"
        ? '<rect class="forme" x="-4.4" y="-4.4" width="8.8" height="8.8" transform="rotate(45)"/>'
        : type === "gratuit"
          ? '<circle class="forme" r="4.4"/>'
          : '<circle class="forme" r="5.2"/>';
  $("#g-points").innerHTML = lieux
    .map(
      (l) => `<g class="pt ${esc(l.type)} ${esc(l.verif)}" data-id="${esc(l.id)}" transform="translate(${l.x.toFixed(1)} ${l.y.toFixed(1)})" tabindex="-1" role="button" aria-hidden="true" aria-label="${esc(l.ville)} : ${esc(l.titres.join(", "))}">
        <g class="echelle"><circle class="cible" r="12"/><circle class="anneau" r="6"/>${forme(l.type)}</g>
      </g>`,
    )
    .join("");
  const ptEls = new Map($$("#g-points .pt").map((g) => [g.dataset.id, g]));

  let u = 1; // unités SVG par pixel affiché (symboles)
  let police = 13; // taille des étiquettes, en pixels « symboles »
  let etat = null;
  let mode = "reseau";

  function mesure() {
    const r = svg.getBoundingClientRect();
    if (!r.width || !r.height) return;
    u = Math.max(VW / r.width, VH / r.height);
    // Sur une petite carte, symboles et étiquettes rétrécissent un peu pour rester lisibles.
    const reduit = r.width < 480 ? 0.72 : 1;
    svg.style.setProperty("--u", (u * reduit).toFixed(3));
    u *= reduit;
    police = 13 / reduit;
    svg.style.setProperty("--police", `${police.toFixed(1)}px`);
    for (const p of pool) p.el.setAttribute("r", (2.8 * u).toFixed(2));
    etiquettes();
  }

  function etiquettes() {
    const g = $("#g-labels");
    if (!etat) return;
    const fs = police * u;
    const h = fs * 1.15;
    const boites = etat.visibles.map((l) => ({ x: l.x - 6 * u, y: l.y - 6 * u, w: 12 * u, h: 12 * u }));
    const candidats = [];
    if (etat.final && mode === "central") {
      candidats.push({ x: HUB.x, y: HUB.y, texte: "Siège (fictif)", nouveau: true, force: true });
    }
    if (etat.final) {
      const tri = [...etat.visibles].sort((a, b) => a.rang - b.rang);
      for (const l of tri) candidats.push({ x: l.x, y: l.y, texte: l.ville, nouveau: false });
    } else {
      for (const l of etat.nouveaux) {
        const texte = etat.ajouts[l.id] ?? (l.type === "web" ? l.ville : l.titres[0]);
        candidats.push({ x: l.x, y: l.y, texte, nouveau: true });
      }
    }
    const out = [];
    for (const c of candidats) {
      const w = c.texte.length * fs * 0.56;
      const r = 8 * u;
      const positions = [
        [c.x + r, c.y - h / 2, "start"],
        [c.x - r - w, c.y - h / 2, "end"],
        [c.x - w / 2, c.y - r - h, "middle"],
        [c.x - w / 2, c.y + r, "middle"],
      ];
      for (const [x, y, ancre] of c.force ? positions.slice(2, 3) : positions) {
        if (!c.force && (x < 0 || y < 0 || x + w > VW || y + h > VH)) continue;
        if (!c.force && boites.some((b) => x < b.x + b.w && x + w > b.x && y < b.y + b.h && y + h > b.y)) continue;
        boites.push({ x, y, w, h });
        const tx = ancre === "start" ? x : ancre === "end" ? x + w : x + w / 2;
        out.push(`<text class="lbl${c.nouveau ? " nouveau" : ""}" x="${tx.toFixed(1)}" y="${(y + h * 0.78).toFixed(1)}" text-anchor="${ancre}">${esc(c.texte)}</text>`);
        break;
      }
    }
    g.innerHTML = out.join("");
  }

  const ligne = ([a, b], cls) => `<line class="${cls}" x1="${a.x.toFixed(1)}" y1="${a.y.toFixed(1)}" x2="${b.x.toFixed(1)}" y2="${b.y.toFixed(1)}"/>`;

  function legende() {
    const s = etat;
    let t = "";
    if (s.teaser) t = "Le réseau aujourd'hui. Faites défiler pour voir comment il s'est construit.";
    else if (s.final) t = mode === "central"
      ? "Schéma de comparaison : dans un modèle centralisé, tout remonte à un siège puis redescend."
      : "Chaque trait relie une rédaction à ses voisines : l'information circule dans tous les sens, sans passer par un centre.";
    else if (s.zone) t = "Hachures : zone de diffusion historique d'Ouest-France.";
    else if (s.nouveaux.length) t = "En rouge : les titres qui arrivent dans ce chapitre.";
    else if (s.aretes.length) t = "Les traits relient chaque rédaction à ses plus proches voisines.";
    $("#caption").textContent = t;
  }

  function dessiner(s) {
    etat = s;
    for (const [code, el] of depEls) {
      el.classList.toggle("zone", s.zone && D.zoneOuest.includes(code));
      el.classList.toggle("touche", s.touches.has(code));
      el.classList.toggle("chaud", s.chauds.has(code));
    }
    const visibles = new Set(s.visibles.map((l) => l.id));
    const nouveaux = new Set(s.nouveaux.map((l) => l.id));
    for (const [id, g] of ptEls) {
      const on = visibles.has(id);
      g.classList.toggle("on", on);
      g.setAttribute("tabindex", on ? "0" : "-1");
      g.setAttribute("aria-hidden", on ? "false" : "true");
      g.classList.remove("nouveau");
      if (nouveaux.has(id)) {
        void g.getBoundingClientRect(); // relance l'animation de l'anneau
        g.classList.add("nouveau");
      }
    }
    const gl = $("#g-liens");
    gl.innerHTML = s.aretes.map((a) => ligne(a, "lien")).join("");
    requestAnimationFrame(() => requestAnimationFrame(() => $$(".lien", gl).forEach((l) => l.classList.add("on"))));
    $("#g-central").innerHTML = s.final
      ? s.rayons.map((a) => ligne(a, "rayon")).join("") + `<g transform="translate(${HUB.x.toFixed(1)} ${HUB.y.toFixed(1)})"><rect class="hub echelle" x="-7" y="-7" width="14" height="14"/></g>`
      : "";
    svg.setAttribute("aria-label", `Carte de France : ${s.visibles.length} lieux du réseau${s.nouveaux.length ? `, dont ${s.nouveaux.length} nouveaux dans ce chapitre` : ""}`);
    legende();
    etiquettes();
    lancerPulsations();
  }

  /* Pulsations : de petites informations qui circulent le long des liens. */
  const pool = [];
  let raf = 0;
  let carteVisible = true;
  function lancerPulsations() {
    cancelAnimationFrame(raf);
    const g = $("#g-pulses");
    g.innerHTML = "";
    pool.length = 0;
    if (!etat || calme.matches || !carteVisible) return;
    const segments = etat.final && mode === "central" ? etat.rayons : etat.aretes;
    if (!segments.length) return;
    const n = Math.min(etat.final || etat.teaser ? 24 : 10, segments.length);
    const tirer = () => {
      const [a, b] = segments[Math.floor(Math.random() * segments.length)];
      return Math.random() < 0.5 ? [a, b] : [b, a];
    };
    const now = performance.now();
    for (let k = 0; k < n; k++) {
      const el = document.createElementNS(NS, "circle");
      el.setAttribute("class", k % 3 === 0 ? "pulse chaude" : "pulse");
      el.setAttribute("r", (2.8 * u).toFixed(2));
      el.setAttribute("opacity", "0");
      g.append(el);
      pool.push({ el, seg: tirer(), t0: now - Math.random() * 2400, dur: 1500 + Math.random() * 1500 });
    }
    const anime = (t) => {
      for (const p of pool) {
        let k = (t - p.t0) / p.dur;
        if (k >= 1) {
          p.seg = tirer();
          p.t0 = t;
          p.dur = 1500 + Math.random() * 1500;
          k = 0;
        }
        if (k < 0) continue;
        const [a, b] = p.seg;
        p.el.setAttribute("cx", (a.x + (b.x - a.x) * k).toFixed(1));
        p.el.setAttribute("cy", (a.y + (b.y - a.y) * k).toFixed(1));
        p.el.setAttribute("opacity", Math.sin(Math.PI * k).toFixed(2));
      }
      raf = requestAnimationFrame(anime);
    };
    raf = requestAnimationFrame(anime);
  }
  const observeCarte = new IntersectionObserver(([e]) => {
    carteVisible = e.isIntersecting;
    if (carteVisible) lancerPulsations();
    else cancelAnimationFrame(raf);
  });
  observeCarte.observe(svg);
  calme.addEventListener("change", lancerPulsations);

  /* ---------- Fiche d'un lieu ---------- */

  const fiche = $("#fiche");
  let ficheOuverte = null;
  function ouvrirFiche(id, focus) {
    const l = parId[id];
    if (!l) return;
    ficheOuverte = id;
    for (const [pid, g] of ptEls) g.classList.toggle("choisi", pid === id);
    fiche.innerHTML = `<button type="button" class="fermer" aria-label="Fermer la fiche">×</button>
      <h3>${esc(l.ville)} <span class="meta">(${esc(l.dep)})</span></h3>
      <ul>${l.titres.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
      <p class="meta">${TYPES[l.type] ?? esc(l.type)} · Arrivée dans le groupe : ${l.arrivee ? esc(l.arrivee) : "à préciser"}</p>
      <p class="meta">${l.sources.map(lienSource).join(", ")}</p>
      ${badge(l.verif, l.note)}`;
    fiche.hidden = false;
    if (focus) $(".fermer", fiche).focus();
  }
  function fermerFiche() {
    if (!ficheOuverte) return;
    const g = ptEls.get(ficheOuverte);
    ficheOuverte = null;
    fiche.hidden = true;
    for (const p of ptEls.values()) p.classList.remove("choisi");
    return g;
  }
  fiche.addEventListener("click", (e) => {
    if (e.target.closest(".fermer")) fermerFiche()?.focus();
  });
  $("#g-points").addEventListener("click", (e) => {
    const g = e.target.closest(".pt.on");
    if (g) ouvrirFiche(g.dataset.id, false);
  });
  $("#g-points").addEventListener("keydown", (e) => {
    const g = e.target.closest(".pt.on");
    if (g && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      ouvrirFiche(g.dataset.id, true);
    }
  });
  addEventListener("keydown", (e) => {
    if (e.key === "Escape" && ficheOuverte) fermerFiche()?.focus();
  });

  /* ---------- Navigation : défilement, frise, lecture ---------- */

  let actif = -1;
  let enAttente = null;
  const panel = $("#panel");

  function activer(i) {
    actif = i;
    const c = chapitres[i];
    if (!c.final && mode === "central") choisirMode("reseau", false);
    $("#modes").hidden = !c.final;
    panel.classList.toggle("final", !!c.final);
    railBtns.forEach((b, k) => {
      if (k === i) b.setAttribute("aria-current", "step");
      else b.removeAttribute("aria-current");
      b.parentElement.classList.toggle("passe", k < i);
      b.parentElement.classList.toggle("actif", k === i);
    });
    stepEls.forEach((el, k) => {
      el.classList.toggle("actif", k === i);
      el.classList.toggle("passe", k < i);
    });
    const ol = $("#rail");
    const jalon = railBtns[i].parentElement; // le <li>, positionné dans la frise
    ol.scrollTo({ left: jalon.offsetLeft - ol.clientWidth / 2 + jalon.offsetWidth / 2, behavior: calme.matches ? "auto" : "smooth" });
    const periode = $("#periode");
    periode.textContent = c.periode;
    periode.classList.toggle("bascule", false);
    void periode.offsetWidth;
    periode.classList.toggle("bascule", true);
    $("#jauge").innerHTML = c.jauge ? `<strong>${esc(c.jauge.valeur)}</strong> ${esc(c.jauge.texte)}` : "";
    fermerFiche();
    dessiner(etatDe(i));
    if (enAttente && c.final) {
      ouvrirFiche(enAttente, false);
      enAttente = null;
    }
  }

  const decalage = () => (etroit.matches ? panel.offsetHeight + 8 : 0);
  function seuil() {
    return etroit.matches ? panel.offsetHeight + innerHeight * 0.16 : innerHeight * 0.5;
  }
  function surDefilement() {
    const s = seuil();
    let i = 0;
    for (const el of stepEls) {
      if (el.getBoundingClientRect().top <= s) i = Number(el.dataset.i);
      else break;
    }
    if (i !== actif) activer(i);
  }
  let attente = false;
  addEventListener(
    "scroll",
    () => {
      if (attente) return;
      attente = true;
      requestAnimationFrame(() => {
        attente = false;
        surDefilement();
      });
    },
    { passive: true },
  );
  addEventListener("resize", surDefilement);

  function aller(i) {
    const el = stepEls[i];
    if (!el) return;
    const top = el.getBoundingClientRect().top + scrollY - decalage();
    scrollTo({ top, behavior: calme.matches ? "auto" : "smooth" });
  }

  let lecture = 0;
  const play = $("#play");
  function stop() {
    clearInterval(lecture);
    lecture = 0;
    play.setAttribute("aria-pressed", "false");
  }
  play.addEventListener("click", () => {
    if (lecture) return stop();
    play.setAttribute("aria-pressed", "true");
    aller(actif >= FIN ? 1 : actif + 1);
    lecture = setInterval(() => {
      if (actif >= FIN) stop();
      else aller(actif + 1);
    }, 6500);
  });

  document.addEventListener("click", (e) => {
    const a = e.target.closest("[data-aller]");
    if (a) aller(Number(a.dataset.aller));
    const v = e.target.closest("[data-voir]");
    if (v) {
      if (actif === FIN) ouvrirFiche(v.dataset.voir, false);
      else enAttente = v.dataset.voir;
      aller(FIN);
    }
  });

  function choisirMode(m, redessiner = true) {
    mode = m;
    panel.classList.toggle("mode-central", m === "central");
    for (const b of $$("#modes button")) b.setAttribute("aria-checked", String(b.dataset.mode === m));
    if (redessiner && etat) {
      legende();
      etiquettes();
      lancerPulsations();
    }
  }
  $("#modes").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-mode]");
    if (b) choisirMode(b.dataset.mode);
  });
  $("#modes").addEventListener("keydown", (e) => {
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) return;
    e.preventDefault();
    const suivant = mode === "reseau" ? "central" : "reseau";
    choisirMode(suivant);
    $(`#mode-${suivant}`).focus();
  });

  const relecture = $("#relecture");
  relecture.addEventListener("click", () => {
    const on = document.body.classList.toggle("relecture");
    relecture.setAttribute("aria-checked", String(on));
  });

  /* ---------- Bandes basses : chiffres, exploration, sources ---------- */

  $("#figures").innerHTML = D.chiffres
    .map(
      (f) => `<li><span class="val">${f.prefixe ? `<span class="pre">${esc(f.prefixe.trim())}</span>` : ""}${f.valeur.toLocaleString("fr-FR")}${esc(f.suffixe)}</span>
        <span class="lib">${esc(f.libelle)}</span>
        <span class="src">${lienSource(f.source)}, ${esc(f.date)}${f.note ? " · " + esc(f.note) : ""}</span></li>`,
    )
    .join("");
  const max = Math.max(...D.audience.map((a) => a.valeur));
  $("#audience").innerHTML =
    D.audience
      .map(
        (a) => `<div class="barre"><span>${esc(a.annee)}</span><div class="piste"><div class="plein" style="width:${((a.valeur / max) * 100).toFixed(1)}%">${esc(a.valeur)} M</div></div></div>`,
      )
      .join("") + `<p class="note">Sources : ${[...new Set(D.audience.map((a) => a.source))].map(lienSource).join(", ")}.</p>`;

  $("#explorer-intro").textContent = `Ce prototype place ${lieux.length} lieux sur la centaine de rédactions du réseau. Cherchez une ville ou un titre, puis affichez-le sur la carte.`;
  const tbody = $("#table-lieux tbody");
  tbody.innerHTML = [...lieux]
    .sort((a, b) => a.ville.localeCompare(b.ville, "fr"))
    .map(
      (l) => `<tr data-q="${esc(sansAccents(`${l.ville} ${l.dep} ${l.titres.join(" ")}`))}">
        <td><strong>${esc(l.ville)}</strong></td>
        <td>${esc(l.dep)}</td>
        <td>${esc(l.titres.join(", "))} ${badge(l.verif, l.note)}</td>
        <td>${TYPES[l.type] ?? esc(l.type)}</td>
        <td>${l.arrivee ? esc(l.arrivee) : "À préciser"}</td>
        <td><button type="button" class="voir" data-voir="${esc(l.id)}">Voir sur la carte</button></td>
      </tr>`,
    )
    .join("");
  $("#recherche").addEventListener("input", (e) => {
    const q = sansAccents(e.target.value.trim());
    let n = 0;
    for (const tr of tbody.rows) {
      const ok = !q || tr.dataset.q.includes(q);
      tr.hidden = !ok;
      if (ok) n++;
    }
    $("#vide").hidden = n > 0;
  });
  // Libellés des cellules pour l'affichage empilé sur téléphone
  const entetes = $$("#table-lieux thead th").map((th) => th.textContent);
  for (const tr of tbody.rows) [...tr.cells].forEach((td, k) => (td.dataset.l = entetes[k]));

  $("#sources").innerHTML = Object.values(D.sources)
    .map((s) => `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.titre)}</a></li>`)
    .join("");

  /* ---------- Démarrage ---------- */

  const observeTaille = new ResizeObserver(mesure);
  observeTaille.observe(svg);
  etroit.addEventListener("change", surDefilement);
  activer(0);
  surDefilement();
}
