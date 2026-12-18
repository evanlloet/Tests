/**
 * Génère data/carte-france.js : contours simplifiés des départements
 * métropolitains, déjà projetés en coordonnées SVG, pour que la page
 * fonctionne hors connexion (aucune tuile, aucune bibliothèque).
 *
 * Source : IGN Admin Express (Licence Ouverte), via github.com/gregoiredavid/france-geojson
 * (departements-version-simplifiee.geojson).
 *
 * Usage : node scripts/build-carte.mjs <departements-version-simplifiee.geojson>
 */
import { readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const [input] = process.argv.slice(2);
if (!input) {
  console.error("Usage : node scripts/build-carte.mjs <departements.geojson>");
  process.exit(1);
}

// Projection : équirectangulaire corrigée à 46,5° N (suffisant à l'échelle de la France).
// La même formule est reprise dans app.js pour placer les villes.
const LON0 = 2.5;
const LAT0 = 46.5;
const K = Math.cos((LAT0 * Math.PI) / 180);
const WIDTH = 1000;
const PAD = 12;
const TOLERANCE = 0.012; // degrés (~1 km) : Douglas-Peucker

function segmentDistance([x, y], [x1, y1], [x2, y2]) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const t = dx || dy ? Math.max(0, Math.min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy))) : 0;
  return Math.hypot(x - (x1 + t * dx), y - (y1 + t * dy));
}

function simplify(points) {
  if (points.length < 4) return points;
  const keep = new Uint8Array(points.length);
  keep[0] = keep[points.length - 1] = 1;
  const stack = [[0, points.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop();
    let max = 0;
    let index = -1;
    for (let i = a + 1; i < b; i++) {
      const d = segmentDistance(points[i], points[a], points[b]);
      if (d > max) [max, index] = [d, i];
    }
    if (max > TOLERANCE && index > 0) {
      keep[index] = 1;
      stack.push([a, index], [index, b]);
    }
  }
  return points.filter((_, i) => keep[i]);
}

const geo = JSON.parse(readFileSync(input, "utf8"));
const features = geo.features.filter((f) => !String(f.properties.code).startsWith("97"));

const polygons = (g) => (g.type === "Polygon" ? [g.coordinates] : g.coordinates);
const plane = ([lon, lat]) => [(lon - LON0) * K, -(lat - LAT0)];

let minX = Infinity;
let minY = Infinity;
let maxX = -Infinity;
let maxY = -Infinity;
for (const f of features) {
  for (const poly of polygons(f.geometry)) {
    for (const [x, y] of poly[0].map(plane)) {
      minX = Math.min(minX, x);
      maxX = Math.max(maxX, x);
      minY = Math.min(minY, y);
      maxY = Math.max(maxY, y);
    }
  }
}
const scale = (WIDTH - 2 * PAD) / (maxX - minX);
const height = Math.ceil((maxY - minY) * scale + 2 * PAD);
const toSvg = ([x, y]) => [Math.round(((x - minX) * scale + PAD) * 10) / 10, Math.round(((y - minY) * scale + PAD) * 10) / 10];

const departements = features
  .map((f) => {
    let d = "";
    for (const poly of polygons(f.geometry)) {
      for (const ring of poly) {
        const pts = simplify(ring).map(plane).map(toSvg);
        if (pts.length < 4) continue;
        d += "M" + pts.slice(0, -1).map((p) => p.join(",")).join("L") + "Z";
      }
    }
    return { code: String(f.properties.code), nom: f.properties.nom, d };
  })
  .sort((a, b) => a.code.localeCompare(b.code));

const out = {
  attribution: "Contours : IGN Admin Express (Licence Ouverte), via france-geojson",
  viewBox: `0 0 ${WIDTH} ${height}`,
  projection: { lon0: LON0, lat0: LAT0, k: K, minX, minY, scale, pad: PAD },
  departements,
};

const target = path.join(here, "..", "data", "carte-france.js");
writeFileSync(target, `// Généré par scripts/build-carte.mjs — ne pas modifier à la main.\nwindow.ACTU_CARTE = ${JSON.stringify(out)};\n`);
console.log(`${departements.length} départements, viewBox ${out.viewBox}, ${(readFileSync(target).length / 1024).toFixed(0)} Ko → ${target}`);
