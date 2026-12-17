/* Sternenschau – Rechenkern. Braucht astronomy-engine (global "Astronomy").
   Tropischer Tierkreis, Placidus-Häuser, wahrer Mondknoten (Meeus-Näherung). */
(function (G) {
  const A = () => G.Astronomy;
  const R = Math.PI / 180, nrm = x => ((x % 360) + 360) % 360;
  const SIGNS = ['Widder','Stier','Zwillinge','Krebs','Löwe','Jungfrau','Waage','Skorpion','Schütze','Steinbock','Wassermann','Fische'];
  const GLYPH = ['♈','♉','♊','♋','♌','♍','♎','♏','♐','♑','♒','♓'];
  const PLANETS = [
    ['Sonne','Sun','☉'],['Mond','Moon','☽'],['Merkur','Mercury','☿'],['Venus','Venus','♀'],['Mars','Mars','♂'],
    ['Jupiter','Jupiter','♃'],['Saturn','Saturn','♄'],['Uranus','Uranus','♅'],['Neptun','Neptune','♆'],['Pluto','Pluto','♇']
  ];
  const ASPECTS = [['Konjunktion',0,'☌'],['Sextil',60,'⚹'],['Quadrat',90,'□'],['Trigon',120,'△'],['Opposition',180,'☍']];

  function lonOf(body, t) {
    if (body === 'Moon') return nrm(A().EclipticGeoMoon(t).lon);
    if (body === 'Sun') return nrm(A().SunPosition(t).elon);
    return nrm(A().Ecliptic(A().GeoVector(body, t, true)).elon);
  }
  function trueNode(t) {
    const T = t.tt / 36525;
    const D = 297.8501921 + 445267.1114034 * T, M = 357.5291092 + 35999.0502909 * T;
    const F = 93.2720950 + 483202.0175233 * T, L = 218.3164477 + 481267.88123421 * T;
    const om = 125.0445479 - 1934.1362891 * T;
    return nrm(om - 1.4979 * Math.sin(2 * (D - F) * R) - 0.15 * Math.sin(M * R) - 0.1226 * Math.sin(2 * D * R)
      + 0.1176 * Math.sin(2 * F * R) - 0.0801 * Math.sin(2 * (L - F) * R));
  }
  function houses(t, lat, lon) {
    const eps = A().e_tilt(t).tobl * R, phi = lat * R;
    const ramc = nrm(A().SiderealTime(t) * 15 + lon);
    const r = ramc * R;
    const mc = nrm(Math.atan2(Math.sin(r), Math.cos(r) * Math.cos(eps)) / R);
    const asc = nrm(Math.atan2(Math.cos(r), -(Math.sin(r) * Math.cos(eps) + Math.tan(phi) * Math.sin(eps))) / R);
    const raToLon = ra => nrm(Math.atan2(Math.sin(ra * R), Math.cos(ra * R) * Math.cos(eps)) / R);
    const cusp = (f, day) => {
      let ra = ramc + (day ? f * 90 : 180 - f * 90), l;
      for (let i = 0; i < 30; i++) {
        l = raToLon(ra);
        const dec = Math.asin(Math.sin(eps) * Math.sin(l * R));
        const x = Math.tan(phi) * Math.tan(dec), ad = Math.abs(x) < 1 ? Math.asin(x) / R : 0;
        ra = day ? ramc + f * (90 + ad) : ramc + 180 - f * (90 - ad);
      }
      return raToLon(ra);
    };
    const c = new Array(12);
    c[0] = asc; c[9] = mc; c[3] = nrm(mc + 180); c[6] = nrm(asc + 180);
    c[10] = cusp(1 / 3, true); c[11] = cusp(2 / 3, true); c[1] = cusp(2 / 3, false); c[2] = cusp(1 / 3, false);
    for (const i of [1, 2, 10, 11]) c[(i + 6) % 12] = nrm(c[i] + 180);
    return { asc, mc, cusps: c };
  }
  const houseOf = (l, c) => { for (let i = 0; i < 12; i++) { const a = c[i], b = c[(i + 1) % 12]; if (nrm(l - a) < nrm(b - a)) return i + 1; } return 1; };
  const sign = l => Math.floor(nrm(l) / 30);
  const fmt = l => { const d = nrm(l) % 30; let g = Math.floor(d), m = Math.round((d - g) * 60); if (m === 60) { g++; m = 0; } return g + '°' + String(m).padStart(2, '0') + "'"; };
  const sep = (a, b) => { const d = Math.abs(nrm(a - b)); return d > 180 ? 360 - d : d; };
  function aspect(a, b, maxOrb) {
    const d = sep(a, b);
    for (const [name, ang, gl] of ASPECTS) { const o = Math.abs(d - ang); if (o <= maxOrb) return { name, ang, glyph: gl, orb: o }; }
    return null;
  }
  /* Zeitzonen: lokale Wanduhrzeit in einem IANA-Gebiet -> UTC */
  function zonedToUtc(y, mo, d, h, mi, tz) {
    let guess = Date.UTC(y, mo - 1, d, h, mi);
    for (let i = 0; i < 3; i++) {
      const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date(guess)).map(x => [x.type, x.value]));
      const shown = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute);
      guess += Date.UTC(y, mo - 1, d, h, mi) - shown;
    }
    return new Date(guess);
  }
  function positions(date) {
    const t = A().MakeTime(date);
    const out = PLANETS.map(([de, en, g]) => ({ key: en, name: de, glyph: g, lon: lonOf(en, t) }));
    out.push({ key: 'Node', name: 'Nordknoten', glyph: '☊', lon: trueNode(t) });
    return out;
  }
  /* Geburtsbild. time darf fehlen (dann 12:00, ohne Häuser/Aszendent) */
  function chart(b) {
    const [y, mo, d] = b.date.split('-').map(Number);
    const known = !!b.time;
    const [h, mi] = (b.time || '12:00').split(':').map(Number);
    const utc = zonedToUtc(y, mo, d, h, mi, b.tz || 'Europe/Berlin');
    const pts = positions(utc);
    let H = null;
    if (known && b.lat != null) {
      H = houses(A().MakeTime(utc), b.lat, b.lon);
      pts.forEach(p => p.house = houseOf(p.lon, H.cusps));
      pts.push({ key: 'Asc', name: 'Aszendent', glyph: 'AC', lon: H.asc, house: 1 }, { key: 'MC', name: 'Medium Coeli', glyph: 'MC', lon: H.mc, house: 10 });
    }
    pts.forEach(p => { p.sign = sign(p.lon); p.signName = SIGNS[p.sign]; p.deg = fmt(p.lon); });
    return { utc, points: pts, houses: H, timeKnown: known };
  }
  G.Astro = { SIGNS, GLYPH, PLANETS, ASPECTS, nrm, sep, sign, fmt, aspect, chart, positions, houses, houseOf, zonedToUtc, lonOf, trueNode };
})(typeof window !== 'undefined' ? window : globalThis);
