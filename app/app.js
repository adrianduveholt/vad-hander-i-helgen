/* Vad händer i helgen? Statisk sida som läser data/*.json och visar helg för helg. */
(() => {
  'use strict';
  const C = window.HELGEN;
  const $ = s => document.querySelector(s);
  const $$ = s => [...document.querySelectorAll(s)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  /* ---------- Datum ---------- */
  const pad = n => String(n).padStart(2, '0');
  const iso = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const parseDag = s => { const [y, m, d] = s.slice(0, 10).split('-').map(Number); return new Date(y, m - 1, d); };
  const plusDagar = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
  const tid = s => (s && s.length > 10) ? s.slice(11, 16) : '';
  const DAGAR = ['söndag', 'måndag', 'tisdag', 'onsdag', 'torsdag', 'fredag', 'lördag'];
  const DAG_KORT = ['sön', 'mån', 'tis', 'ons', 'tor', 'fre', 'lör'];
  const MANADER = ['januari', 'februari', 'mars', 'april', 'maj', 'juni', 'juli', 'augusti', 'september', 'oktober', 'november', 'december'];
  const MAN_KORT = ['jan', 'feb', 'mar', 'apr', 'maj', 'jun', 'jul', 'aug', 'sep', 'okt', 'nov', 'dec'];
  const idag = (() => {
    const p = new URLSearchParams(location.search).get('idag'); // ?idag=2027-02-20 för att testa
    const d = p ? parseDag(p) : new Date();
    return new Date(d.getFullYear(), d.getMonth(), d.getDate());
  })();

  function pask(y) { // Gauss/Meeus
    const a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4;
    const f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30;
    const i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451);
    const man = Math.floor((h + l - 7 * m + 114) / 31), dag = ((h + l - 7 * m + 114) % 31) + 1;
    return new Date(y, man - 1, dag);
  }
  const helgdagCache = {};
  function helgdagar(y) {
    if (helgdagCache[y]) return helgdagCache[y];
    const m = new Map();
    const satt = (d, namn, typ = 'röd', vikt = 1) => m.set(iso(d), { namn, typ, vikt });
    const p = pask(y);
    const forstaLordag = (man, fran) => { for (let d = fran; ; d++) { const x = new Date(y, man, d); if (x.getDay() === 6) return x; } };
    satt(new Date(y, 0, 1), 'Nyårsdagen', 'röd', 3);
    satt(new Date(y, 0, 6), 'Trettondagen', 'röd', 2);
    satt(plusDagar(p, -2), 'Långfredagen', 'röd', 3);
    satt(plusDagar(p, -1), 'Påskafton', 'afton', 3);
    satt(p, 'Påskdagen', 'röd', 3);
    satt(plusDagar(p, 1), 'Annandag påsk', 'röd', 3);
    satt(new Date(y, 3, 30), 'Valborg', 'info', 2);
    satt(new Date(y, 4, 1), 'Första maj', 'röd', 2);
    satt(plusDagar(p, 39), 'Kristi himmelsfärd', 'röd', 2);
    satt(plusDagar(p, 49), 'Pingstdagen', 'röd', 1);
    satt(new Date(y, 5, 6), 'Nationaldagen', 'röd', 2);
    const midsommar = forstaLordag(5, 20);
    satt(plusDagar(midsommar, -1), 'Midsommarafton', 'afton', 3);
    satt(midsommar, 'Midsommardagen', 'röd', 3);
    satt(forstaLordag(9, 31), 'Alla helgons dag', 'röd', 2);
    satt(new Date(y, 11, 13), 'Lucia', 'info', 1);
    satt(new Date(y, 11, 24), 'Julafton', 'afton', 4);
    satt(new Date(y, 11, 25), 'Juldagen', 'röd', 4);
    satt(new Date(y, 11, 26), 'Annandag jul', 'röd', 4);
    satt(new Date(y, 11, 31), 'Nyårsafton', 'afton', 4);
    return (helgdagCache[y] = m);
  }
  const helgdag = d => helgdagar(d.getFullYear()).get(iso(d));
  const ledig = d => { const h = helgdag(d); return d.getDay() === 0 || d.getDay() === 6 || (h && h.typ !== 'info'); };

  // Lediga block: helger plus intilliggande röda dagar och aftnar. Röd dag mitt i veckan blir eget block.
  function byggHelger(antal) {
    const block = [];
    let d = plusDagar(idag, -3), cur = null;
    while (block.length < antal + 1) {
      if (ledig(d)) { if (!cur) cur = { dagar: [] }; cur.dagar.push(new Date(d)); }
      else if (cur) { block.push(cur); cur = null; }
      d = plusDagar(d, 1);
    }
    return block.filter(b => b.dagar[b.dagar.length - 1] >= idag).slice(0, antal).map(b => {
      const fran = b.dagar[0], till = b.dagar[b.dagar.length - 1];
      const hd = b.dagar.map(helgdag).filter(Boolean).filter(h => h.typ !== 'info').sort((a, b2) => b2.vikt - a.vikt)[0];
      let namn = hd ? hd.namn : null;
      if (hd && /jul/i.test(hd.namn)) namn = 'Jul';
      if (hd && /nyår/i.test(hd.namn)) namn = 'Nyår';
      if (hd && /påsk|långfredag/i.test(hd.namn)) namn = 'Påsk';
      if (hd && /midsommar/i.test(hd.namn)) namn = 'Midsommar';
      return { id: iso(fran), fran, till, dagar: b.dagar, namn };
    });
  }

  const spann = (a, b) => {
    if (iso(a) === iso(b)) return `${a.getDate()} ${MAN_KORT[a.getMonth()]}`;
    return a.getMonth() === b.getMonth() ? `${a.getDate()}-${b.getDate()} ${MAN_KORT[a.getMonth()]}` : `${a.getDate()} ${MAN_KORT[a.getMonth()]} - ${b.getDate()} ${MAN_KORT[b.getMonth()]}`;
  };

  /* ---------- Data ---------- */
  // Fristående (sparad) version: hämta färsk data från den publicerade sidan, annars den inbakade kopian.
  const FRI = window.HELGEN_FRISTAENDE;
  const hamta = f => fetch(FRI ? FRI.bas + f : f, { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).catch(() => null)
    .then(j => j || (FRI ? FRI.data[f] || null : null));
  let DATA = { events: [], platser: [], kalender: { lov: [], aterkommande: [] }, vader: {}, uppdaterad: null };

  function restid(e) {
    if (typeof e.minuter === 'number') return e.minuter;
    if (e.lat && e.lon) {
      const R = 6371, r = x => x * Math.PI / 180;
      const dLa = r(e.lat - C.hem.lat), dLo = r(e.lon - C.hem.lon);
      const a = Math.sin(dLa / 2) ** 2 + Math.cos(r(C.hem.lat)) * Math.cos(r(e.lat)) * Math.sin(dLo / 2) ** 2;
      const km = 2 * R * Math.asin(Math.sqrt(a)) * 1.3; // vägfaktor
      return Math.round(km / (km < 8 ? 40 : 70) * 60 + 4);
    }
    if (e.ort && C.orter[e.ort] != null) return C.orter[e.ort];
    return null;
  }

  function normalisera(e) {
    const s = parseDag(e.start), t = e.slut ? parseDag(e.slut) : s;
    return { ...e, _start: s, _slut: t < s ? s : t, _min: restid(e), _langd: Math.round((t - s) / 864e5) + 1 };
  }

  /* ---------- Sparat ---------- */
  const SPAR_NYCKEL = 'helgen-sparat-v1';
  let sparat = JSON.parse(localStorage.getItem(SPAR_NYCKEL) || '{}');
  const arSparad = id => !!sparat[id];
  function vaxlaSpara(post) {
    if (sparat[post.id]) delete sparat[post.id];
    else { const { _start, _slut, _min, _langd, ...rent } = post; sparat[post.id] = { ...rent, sparad: iso(new Date()) }; }
    localStorage.setItem(SPAR_NYCKEL, JSON.stringify(sparat));
    uppdateraSparatAntal();
    toast(sparat[post.id] ? 'Sparad' : 'Borttagen från sparat');
  }
  function uppdateraSparatAntal() {
    const n = Object.keys(sparat).length, b = $('#sparat-antal');
    b.hidden = n === 0; b.textContent = n;
  }

  /* ---------- Filter ---------- */
  const filter = new Set();
  function passar(e) {
    if (e.alder && e.alder[0] > 4) return false; // för stora barn
    if (e._min != null && e._min > C.maxMinuter + 5) return false;
    if (filter.has('inne') && !['inne', 'blandat'].includes(e.miljo)) return false;
    if (filter.has('ute') && !['ute', 'blandat'].includes(e.miljo)) return false;
    if (filter.has('gratis') && !e.gratis) return false;
    if (filter.has('nara') && !(e._min != null && e._min <= 20)) return false;
    if (filter.has('bebis') && e.alder && e.alder[0] > 1) return false;
    return true;
  }

  /* ---------- Kort ---------- */
  const KATEGORI = {
    jul: ['tree-evergreen', 'gran'], musik: ['music-notes', 'sol'], teater: ['mask-happy', 'sol'], natur: ['tree', 'gran'],
    bibliotek: ['books', 'sten'], museum: ['bank', 'sten'], marknad: ['storefront', 'sol'], sport: ['person-simple-run', 'sten'],
    lek: ['puzzle-piece', 'gran'], djur: ['paw-print', 'gran'], bad: ['swimming-pool', 'sten'], fest: ['confetti', 'sol'],
    skapa: ['palette', 'sol'], film: ['film-strip', 'sten'], ovrigt: ['sparkle', 'sten'],
  };
  const kat = e => KATEGORI[e.kategori] || KATEGORI.ovrigt;

  function tidText(e, block) {
    if (e.typ === 'plats') return e.oppettider_kort || 'Utflyktsmål';
    if (e._langd > 1) {
      if (block && e._start <= block.fran && e._slut >= block.till) return 'Hela helgen';
      return `${DAG_KORT[e._start.getDay()]} ${e._start.getDate()}/${e._start.getMonth() + 1} - ${DAG_KORT[e._slut.getDay()]} ${e._slut.getDate()}/${e._slut.getMonth() + 1}`;
    }
    const a = tid(e.start), b = tid(e.slut);
    return a ? (b && b !== a ? `${a}-${b}` : a) : 'Hela dagen';
  }

  const miljoOrd = e => e.miljo === 'inne' ? 'Inne' : e.miljo === 'ute' ? 'Ute' : e.miljo === 'blandat' ? 'Ute + inne' : 'Utflykt';
  const stjarnaHTML = e => `<button type="button" class="stjarna ${arSparad(e.id) ? 'pa' : ''}" data-spara="${esc(e.id)}" aria-label="${arSparad(e.id) ? 'Ta bort från sparat' : 'Spara'}"><i class="${arSparad(e.id) ? 'ph-fill' : 'ph'} ph-star"></i></button>`;

  // Tidskolumnen: klockslag i punktmatris när det finns, annars ett kort ord.
  function tidKol(e, block, visaDatum) {
    if (visaDatum && e.typ !== 'plats') return `<span class="rad-tid matris">${e._start.getDate()}/${e._start.getMonth() + 1}</span>`;
    if (e.typ === 'plats') return `<span class="rad-tid ord">${miljoOrd(e)}</span>`;
    if (e._langd > 1) {
      if (block && e._start <= block.fran && e._slut >= block.till) return '<span class="rad-tid ord">Hela helgen</span>';
      return e._langd <= 7
        ? `<span class="rad-tid ord">${DAG_KORT[e._start.getDay()]}-${DAG_KORT[e._slut.getDay()]}</span>`
        : `<span class="rad-tid ord">Till ${e._slut.getDate()}/${e._slut.getMonth() + 1}</span>`;
    }
    const a = tid(e.start);
    return a ? `<span class="rad-tid matris">${a}</span>` : '<span class="rad-tid ord">Hela dagen</span>';
  }

  function radHTML(e, block, opts = {}) {
    const [ikon] = kat(e);
    const koder = [
      e.gratis ? '<span class="kod gratis">Gratis</span>' : '',
      e.typ !== 'plats' && e.miljo === 'inne' ? '<span class="kod">Inne</span>' : e.typ !== 'plats' && e.miljo === 'ute' ? '<span class="kod">Ute</span>' : '',
      e.alder ? `<span class="kod">${e.alder[1] >= 99 ? `${e.alder[0]}+` : `${e.alder[0]}-${e.alder[1]}`} år</span>` : '',
      e.tips ? '<span class="kod gratis">Tipsat</span>' : '',
    ].join('');
    const plats = e.typ === 'plats' ? [e.oppettider_kort, e.ort].filter(Boolean).join(', ') : (e.plats || e.ort || '');
    const slut = e.typ !== 'plats' && e._langd === 1 && tid(e.slut) && tid(e.slut) !== tid(e.start) ? ` till ${tid(e.slut)}` : '';
    return `
      <article class="rad" data-id="${esc(e.id)}" tabindex="0" style="--i:${opts.i || 0}">
        ${tidKol(e, block, opts.visaDatum)}
        <div class="rad-mitt">
          <h4 class="rad-titel"><i class="ph ph-${ikon}" aria-hidden="true"></i><span>${esc(e.titel)}</span></h4>
          <p class="rad-plats">${esc(plats)}${esc(slut)}</p>
          ${koder ? `<div class="koder">${koder}</div>` : ''}
        </div>
        <div class="rad-min">${e._min != null ? `<span class="matris">${e._min}</span><small>min</small>` : ''}</div>
        ${stjarnaHTML(e)}
      </article>`;
  }

  function affischHTML(e, block, i) {
    const [ikon] = kat(e);
    const t = tid(e.start);
    const nar = e._langd > 1 ? tidKol(e, block).replace(/<[^>]+>/g, '') : `${DAG_KORT[e._start.getDay()]} ${t || 'hela dagen'}`;
    return `
      <article class="affisch" data-id="${esc(e.id)}" tabindex="0" style="--i:${i}">
        ${e.bild ? `<img src="${esc(e.bild)}" alt="" loading="lazy" onerror="this.remove()">` : ''}<i class="ph ph-${ikon} af-ikon" aria-hidden="true"></i>
        <div class="af-text">
          <span class="af-tid matris">${esc(nar)}</span>
          <h4>${esc(e.titel)}</h4>
          <p>${esc(e.plats || e.ort || '')}${e._min != null ? `, ${e._min} min` : ''}</p>
        </div>
        ${stjarnaHTML(e)}
      </article>`;
  }

  // En tavla: huvud + (valfritt) kolumnrubriker + rader.
  function tavla(huvud, rader, { klass = '', kolumner = true, not = '' } = {}) {
    return `<section class="tavla ${klass}"><div class="tavla-huvud">${huvud}</div>${not}${kolumner ? '<div class="kolumner" aria-hidden="true"><span>Tid</span><span>Aktivitet</span><span>Bil</span><span></span></div>' : ''}${rader}</section>`;
  }

  /* ---------- Helgvyn ---------- */
  let HELGER = [], valdHelg = null;

  function ritaHelgvaljare() {
    const lov = DATA.kalender.lov || [];
    $('#helgvaljare').innerHTML = HELGER.map((h, i) => {
      const lovNamn = lov.find(l => parseDag(l.fran) <= h.till && parseDag(l.till) >= h.fran);
      const rubrik = i === 0 && h.fran <= plusDagar(idag, 6) ? (h.fran <= idag ? 'Nu' : (h.namn || 'Denna helg')) : (h.namn || `v.${veckonr(h.fran)}`);
      const antal = DATA.events.filter(e => e._start <= h.till && e._slut >= h.fran && e._langd <= 4 && passar(e)).length;
      return `<button type="button" role="tab" class="helgknapp ${h.id === valdHelg ? 'vald' : ''} ${h.namn ? 'hogtid' : ''}" data-helg="${h.id}" aria-selected="${h.id === valdHelg}">
        <span class="hk-namn">${esc(rubrik)}</span>
        <span class="hk-datum">${spann(h.fran, h.till)}</span>
        <span class="hk-fot">${lovNamn ? `<span class="lovprick">${esc(lovNamn.namn)}</span>` : ''}${antal ? `<span class="antal">${antal}</span>` : ''}</span>
      </button>`;
    }).join('');
    const vald = $('#helgvaljare .vald');
    if (vald) vald.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' });
  }

  function veckonr(d) {
    const t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
    const dn = t.getUTCDay() || 7; t.setUTCDate(t.getUTCDate() + 4 - dn);
    return Math.ceil(((t - new Date(Date.UTC(t.getUTCFullYear(), 0, 1))) / 864e5 + 1) / 7);
  }

  function vaderIkon(v) {
    const k = v.kod || 0;
    if (k === 1) return 'sun';
    if (k >= 2 && k <= 4) return 'cloud-sun';
    if (k === 5 || k === 6) return 'cloud';
    if (k === 7) return 'cloud-fog';
    if (k === 11 || k === 21) return 'cloud-lightning';
    if ((k >= 12 && k <= 17) || k >= 22) return 'cloud-snow';
    if (k >= 8) return 'cloud-rain';
    return /regn/i.test(v.text || '') ? 'cloud-rain' : /snö/i.test(v.text || '') ? 'cloud-snow' : /klart/i.test(v.text || '') ? 'sun' : 'cloud';
  }
  function vaderFor(d) { return (DATA.vader.dagar || {})[iso(d)]; }
  const regnigt = v => v && (v.nederbord >= 2 || /regn|snöblandat/i.test(v.text || ''));
  const snoigt = v => v && /snö/i.test(v.text || '') && !/snöblandat/i.test(v.text || '');
  // Vädret styr ordningen: torrt eller snö ger ute först, blött ger inne först, okänt ger tidsordning.
  const vaderLage = v => !v ? null : regnigt(v) ? 'blott' : 'torrt';
  const miljoRang = (e, lage) => {
    if (!lage) return 0;
    const r = { ute: 0, blandat: 1, inne: 2 }[e.miljo] ?? 1;
    return lage === 'torrt' ? r : 2 - r;
  };
  const vaderText = v => `${Math.round(v.tmax)}°`;

  function prognosHTML(h, rubrikHelg, undertext) {
    const vd = h.dagar.map(d => ({ d, v: vaderFor(d) })).filter(x => x.v);
    let rubrik, rad;
    const dagNamn = d => DAGAR[d.getDay()];
    const lista = a => a.length <= 1 ? a.join('') : `${a.slice(0, -1).join(', ')} och ${a[a.length - 1]}`;
    if (!vd.length) {
      rubrik = 'Ingen prognos än';
      rad = 'SMHI räknar ungefär tio dagar framåt. Tills dess står tavlorna i tidsordning.';
    } else {
      const blota = vd.filter(x => regnigt(x.v)), torra = vd.filter(x => !regnigt(x.v));
      const kallast = Math.round(Math.min(...vd.map(x => x.v.tmin ?? x.v.tmax)));
      if (!torra.length) { rubrik = 'Blött i helgen'; rad = 'Inomhus står först på tavlorna. Ute-tipsen finns kvar längre ned.'; }
      else if (blota.length) { rubrik = 'Blandat väder'; rad = `Ute först på ${lista(torra.map(x => dagNamn(x.d)))}, inne först på ${lista(blota.map(x => dagNamn(x.d)))}.`; }
      else if (vd.some(x => snoigt(x.v))) { rubrik = 'Snö i prognosen'; rad = 'Ute står först: pulka, promenad och vinterlek. Varma ställen finns längre ned.'; }
      else if (Math.max(...vd.map(x => x.v.tmax)) <= 0) { rubrik = 'Kallt och torrt'; rad = `Ute står först på tavlorna. Klä varmt, det blir ner mot ${kallast}°.`; }
      else { rubrik = 'Uppehåll i helgen'; rad = 'Ute står först på tavlorna. Inomhus finns längre ned.'; }
    }
    const dagar = vd.length
      ? vd.map(({ d, v }) => `<div class="pg-dag" title="${esc(v.text || '')}"><span class="pd-namn">${DAG_KORT[d.getDay()]} ${d.getDate()}</span><i class="ph ph-${vaderIkon(v)}" aria-hidden="true"></i><span class="pd-temp matris">${vaderText(v)}</span><span class="pd-mm">${v.nederbord > 0 ? `${String(v.nederbord).replace('.', ',')} mm` : esc(v.text || '')}</span></div>`).join('')
      : '';
    return `<div class="pg-text"><p class="pg-helg"><strong>${esc(rubrikHelg)}</strong>${undertext ? `, ${esc(undertext)}` : ''}</p><h2 class="pg-rubrik">${rubrik}</h2><p class="pg-rad">${rad}</p></div>${dagar ? `<div class="pg-dagar">${dagar}</div>` : ''}`;
  }

  function ritaHelg() {
    const h = HELGER.find(x => x.id === valdHelg);
    if (!h) return;
    const lov = (DATA.kalender.lov || []).find(l => parseDag(l.fran) <= h.till && parseDag(l.till) >= h.fran);
    const rubrikHelg = h.namn ? `${h.namn}, ${spann(h.fran, h.till)}` : `Helgen ${spann(h.fran, h.till)}`;
    const roda = h.dagar.map(d => helgdag(d)).filter(x => x && x.typ !== 'info').map(x => x.namn);
    const info = h.dagar.map(d => helgdag(d)).filter(x => x && x.typ === 'info').map(x => x.namn);
    $('#prognos').innerHTML = prognosHTML(h, rubrikHelg, [lov ? `${lov.namn} i Kungälv` : '', ...roda, ...info].filter(Boolean).join(', '));

    const lagen = h.dagar.map(d => vaderLage(vaderFor(d))).filter(Boolean);
    const helgLage = !lagen.length ? null : lagen.every(l => l === 'blott') ? 'blott' : lagen.every(l => l === 'torrt') ? 'torrt' : null;
    const sorteraMed = lage => (a, b) => miljoRang(a, lage) - miljoRang(b, lage)
      || (tid(a.start) || '99').localeCompare(tid(b.start) || '99') || (a._min ?? 99) - (b._min ?? 99);

    const iHelgen = DATA.events.filter(e => e._start <= h.till && e._slut >= h.fran && passar(e));
    const enstaka = iHelgen.filter(e => e._langd <= 4);
    const pagar = iHelgen.filter(e => e._langd > 4);

    let html = '';
    if (DATA.fel) html += `<div class="tomt"><p class="tomt-ikon"><i class="ph ph-warning"></i></p><p>Evenemangen gick inte att hämta just nu. Utflyktstipsen nedan funkar ändå.</p><button type="button" class="knapp" data-ladda-om="1"><i class="ph ph-arrow-clockwise"></i>Försök igen</button></div>`;

    const tips = iHelgen.filter(e => e.toppval).sort(sorteraMed(helgLage));
    if (tips.length) html += `<section class="tips"><h3 class="tips-rubrik"><i class="ph-fill ph-star"></i>Helgens tips</h3><div class="affischer">${tips.map((e, i) => affischHTML(e, h, i)).join('')}</div></section>`;

    const ovriga = enstaka.filter(e => !e.toppval);
    for (const d of h.dagar) {
      const v = vaderFor(d), lage = vaderLage(v);
      const dagens = ovriga.filter(e => e._langd === 1 && iso(e._start) === iso(d)).sort(sorteraMed(lage));
      if (!dagens.length) continue;
      const hd = helgdag(d);
      const huvud = `<h3>${DAGAR[d.getDay()]} ${d.getDate()} ${MAN_KORT[d.getMonth()]}</h3>${hd ? `<span class="th-hogtid">${esc(hd.namn)}</span>` : ''}`
        + (v ? `<span class="th-vader"><i class="ph ph-${vaderIkon(v)}" aria-hidden="true"></i>${vaderText(v)}<span class="th-extra">${lage === 'blott' ? 'inne först' : 'ute först'}</span></span>` : '');
      html += tavla(huvud, dagens.map((e, i) => radHTML(e, h, { i: Math.min(i, 12) })).join(''));
    }
    if (!enstaka.length && !DATA.fel) {
      const framtid = h.fran > plusDagar(idag, 21);
      html += `<div class="tomt"><p class="tomt-ikon"><i class="ph ${framtid ? 'ph-binoculars' : 'ph-sun-horizon'}"></i></p><p>${framtid
        ? 'Det är långt kvar, och de flesta arrangörer har inte lagt ut något än. Kolla igen närmare inpå, eller se tipsen nedan.'
        : 'Inga evenemang hittade som passar filtret. Här är några utflykter som alltid funkar.'}</p></div>`;
    }
    const flerdag = ovriga.filter(e => e._langd > 1).sort(sorteraMed(helgLage));
    if (flerdag.length) html += tavla('<h3>Hela helgen</h3><span class="th-extra">pågår flera dagar</span>', flerdag.map((e, i) => radHTML(e, h, { i })).join(''));
    const langre = pagar.filter(e => !e.toppval).sort(sorteraMed(helgLage));
    const smaTavlor = (langre.length ? tavla('<h3>Pågår längre</h3><span class="th-extra">utställningar och säsong</span>', langre.map((e, i) => radHTML(e, h, { i })).join(''), { klass: 'smal', kolumner: false }) : '')
      + alltidBra(h, helgLage, enstaka.length < 4 ? 8 : 5);
    if (smaTavlor) html += `<div class="tavlor">${smaTavlor}</div>`;
    $('#helg-innehall').innerHTML = html;
  }

  function alltidBra(h, lage, antal) {
    const man = h.fran.getMonth() + 1;
    const vinter = man <= 3 || man >= 11;
    let lista = DATA.platser.filter(p => passar(p) && (!p.manader || p.manader.includes(man)) && !(vinter && p.vinteroppet === false));
    // Rotera efter vecka så att förslagen varierar mellan helger, och låt vädret välja ute eller inne först.
    const v = veckonr(h.fran), n = lista.length;
    lista = lista.map((p, i) => ({ p, k: (i * 7 + v * 3) % Math.max(n, 1) })).sort((a, b) => miljoRang(a.p, lage) - miljoRang(b.p, lage) || a.k - b.k).map(x => x.p).slice(0, antal);
    if (!lista.length) return '';
    return tavla('<h3>Alltid bra</h3><span class="th-extra">utflykter utan evenemang</span>', lista.map((p, i) => radHTML(p, null, { i })).join(''), { klass: 'smal', kolumner: false });
  }

  /* ---------- Framåtvyn ---------- */
  function ritaFramat() {
    const slutAr = idag.getMonth() >= 9 ? idag.getFullYear() + 1 : idag.getFullYear();
    const slut = new Date(slutAr, 11, 31);
    const poster = [];
    for (let y = idag.getFullYear(); y <= slutAr; y++) {
      for (const [dag, h] of helgdagar(y)) {
        const d = parseDag(dag);
        if (d < idag || d > slut || h.vikt < 2) continue;
        poster.push({ d, typ: h.typ === 'info' ? 'info' : 'rod', titel: h.namn, ikon: h.typ === 'info' ? 'push-pin' : 'flag-banner' });
      }
    }
    for (const l of DATA.kalender.lov || []) {
      const f = parseDag(l.fran), t = parseDag(l.till);
      if (t < idag || f > slut) continue;
      poster.push({ d: f, till: t, typ: 'lov', titel: l.namn, ikon: 'backpack', text: `${spann(f, t)}${l.ca ? ' · preliminärt' : ''}` });
    }
    for (const a of DATA.kalender.aterkommande || []) {
      for (const tillf of a.datum || []) {
        const f = parseDag(tillf.fran), t = tillf.till ? parseDag(tillf.till) : f;
        if (t < idag || f > slut) continue;
        poster.push({ d: f, till: t, typ: 'aterkommande', titel: a.titel, ikon: 'arrows-clockwise', text: `${tillf.ca ? 'ca ' : ''}${spann(f, t)} · ${a.plats || a.ort || ''}`, url: tillf.url || a.url, beskrivning: a.beskrivning, ca: tillf.ca });
      }
    }
    // Evenemang längre fram än helgväljaren räcker
    const sistaHelg = HELGER.length ? HELGER[HELGER.length - 1].till : idag;
    const forsta = new Map(); // samma evenemang flera gånger: visa första tillfället, räkna resten
    for (const e of DATA.events) {
      if (!(e._start > sistaHelg && e._start <= slut && passar(e))) continue;
      const k = `${e.titel}|${e.plats || ''}`;
      if (forsta.has(k)) { forsta.get(k).fler++; continue; }
      const p = { d: e._start, till: e._slut, typ: 'event', titel: e.titel, ikon: kat(e)[0], plats: e.plats || e.ort || '', id: e.id, fler: 0 };
      forsta.set(k, p); poster.push(p);
    }
    for (const p of forsta.values()) p.text = `${spann(p.d, p.till)}${p.fler ? ` + ${p.fler} till` : ''} · ${p.plats}`;
    poster.sort((a, b) => a.d - b.d || (a.typ === 'lov' ? -1 : 1));

    const manader = [];
    for (const p of poster) {
      const sista = manader[manader.length - 1];
      if (!sista || sista.m !== p.d.getMonth() || sista.y !== p.d.getFullYear()) manader.push({ m: p.d.getMonth(), y: p.d.getFullYear(), poster: [p] });
      else sista.poster.push(p);
    }
    const html = manader.map(({ m, y, poster: lista }) => tavla(`<h3>${MANADER[m]}</h3><span class="th-extra">${y}</span>`, lista.map((p, i) => {
      const datum = p.text || `${DAGAR[p.d.getDay()]} ${p.d.getDate()} ${MAN_KORT[p.d.getMonth()]}`;
      const inner = `<span class="rad-tid matris">${p.d.getDate()}/${p.d.getMonth() + 1}</span>
        <div class="rad-mitt"><h4 class="rad-titel"><i class="ph ph-${p.ikon}" aria-hidden="true"></i><span>${esc(p.titel)}</span></h4><p class="rad-plats">${esc(datum)}</p>${p.beskrivning ? `<p class="fp-beskr">${esc(p.beskrivning)}</p>` : ''}</div><span></span><span></span>`;
      const k = `rad typ-${p.typ}`, st = `style="--i:${Math.min(i, 12)}"`;
      return p.id ? `<article class="${k}" data-id="${esc(p.id)}" tabindex="0" ${st}>${inner}</article>`
        : p.url ? `<a class="${k}" href="${esc(p.url)}" target="_blank" rel="noopener" ${st}>${inner}</a>`
        : `<div class="${k}" ${st}>${inner}</div>`;
    }).join(''), { klass: 'smal', kolumner: false })).join('');
    $('#framat-innehall').innerHTML = html || '<p class="tomt">Inget inlagt ännu.</p>';
  }

  /* ---------- Sparat ---------- */
  function ritaSparat() {
    const lista = Object.values(sparat).map(normalisera).sort((a, b) => a._start - b._start);
    const kommande = lista.filter(e => e._slut >= idag || e.typ === 'plats');
    const gamla = lista.filter(e => !(e._slut >= idag || e.typ === 'plats'));
    let html = kommande.length ? tavla('<h3>Sparat</h3>', kommande.map((e, i) => radHTML(e, null, { visaDatum: true, i })).join(''), { kolumner: false })
      : '<div class="tomt"><p class="tomt-ikon"><i class="ph ph-star"></i></p><p>Inget sparat än. Tryck på stjärnan på en rad.</p></div>';
    if (gamla.length) html += tavla('<h3>Har varit</h3>', gamla.map(e => radHTML(e, null, { visaDatum: true })).join(''), { klass: 'gammalt', kolumner: false });
    $('#sparat-innehall').innerHTML = html;
  }

  /* ---------- Detalj ---------- */
  function hittaPost(id) {
    return DATA.events.find(e => e.id === id) || DATA.platser.find(p => p.id === id) || (sparat[id] && normalisera(sparat[id]));
  }
  function oppnaDetalj(id) {
    const e = hittaPost(id);
    if (!e) return;
    const [ikon] = kat(e);
    const plats = e.typ === 'plats';
    const karta = e.lat ? `https://www.google.com/maps/dir/?api=1&destination=${e.lat},${e.lon}` : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent([e.plats, e.ort].filter(Boolean).join(', '))}`;
    const t = tid(e.start);
    const nar = plats ? miljoOrd(e) : e._langd > 1 ? tidText(e, null) : `${DAGAR[e._start.getDay()]} ${e._start.getDate()} ${MANADER[e._start.getMonth()]}`;
    $('#detalj-innehall').innerHTML = `
      <div class="detalj-bild"><i class="ph ph-${ikon}" aria-hidden="true"></i>${e.bild ? `<img src="${esc(e.bild)}" alt="" onerror="this.remove()">` : ''}</div>
      <div class="detalj-tavla">${!plats && e._langd === 1 && t ? `<span class="matris">${esc(tidText(e, null))}</span>` : ''}<span>${esc(nar)}</span>${e._min != null ? `<span class="matris">${e._min} min</span>` : ''}</div>
      <div class="detalj-text">
        <h2 id="detalj-rubrik">${esc(e.titel)}</h2>
        <p class="detalj-plats">${esc([e.plats, e.ort].filter(Boolean).join(', '))}${e._min != null ? `, ca ${e._min} min med bil` : ''}</p>
        ${e.beskrivning ? `<p class="beskrivning">${esc(e.beskrivning)}</p>` : ''}
        ${e.pris ? `<p><strong>Pris:</strong> ${esc(e.pris)}</p>` : ''}
        ${e.oppettider ? `<p><strong>Öppet:</strong> ${esc(e.oppettider)}</p>` : ''}
        <div class="knapprad">
          ${e.url ? `<a class="knapp prim" href="${esc(e.url)}" target="_blank" rel="noopener"><i class="ph ph-arrow-square-out"></i>Läs mer</a>` : ''}
          <a class="knapp" href="${karta}" target="_blank" rel="noopener"><i class="ph ph-map-trifold"></i>Vägbeskrivning</a>
          ${plats ? '' : `<button type="button" class="knapp" data-ics="${esc(e.id)}"><i class="ph ph-calendar-plus"></i>Lägg i kalendern</button>`}
          <button type="button" class="knapp" data-dela="${esc(e.id)}"><i class="ph ph-share-network"></i>Dela</button>
          <button type="button" class="knapp" data-spara="${esc(e.id)}">${arSparad(e.id) ? '<i class="ph-fill ph-star"></i>Sparad' : '<i class="ph ph-star"></i>Spara'}</button>
        </div>
        ${e.kalla ? `<p class="kalla">Källa: ${esc(e.kalla)}${e.tips ? ' · tipsat av familjen' : ''}</p>` : ''}
      </div>`;
    const dlg = $('#detalj');
    if (!dlg.open) dlg.showModal();
    history.replaceState(null, '', `#e=${encodeURIComponent(id)}`);
  }

  function ics(e) {
    const f = s => s.replace(/[-:]/g, '');
    const st = e.start.length > 10 ? `DTSTART:${f(e.start)}00` : `DTSTART;VALUE=DATE:${f(e.start)}`;
    let en;
    if (e.slut && e.slut.length > 10) en = `DTEND:${f(e.slut)}00`;
    else if (e.start.length > 10) { const d = new Date(e.start); d.setHours(d.getHours() + 2); en = `DTEND:${f(iso(d))}T${pad(d.getHours())}${pad(d.getMinutes())}00`; }
    else en = `DTEND;VALUE=DATE:${f(iso(plusDagar(e._slut, 1)))}`;
    const t = s => String(s || '').replace(/([,;\\])/g, '\\$1').replace(/\n/g, '\\n');
    const txt = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//helgen//sv', 'BEGIN:VEVENT', `UID:${e.id}@helgen`, `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, '').slice(0, 15)}Z`,
      st, en, `SUMMARY:${t(e.titel)}`, `LOCATION:${t([e.plats, e.ort].filter(Boolean).join(', '))}`, `DESCRIPTION:${t((e.beskrivning || '') + (e.url ? '\n' + e.url : ''))}`, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([txt], { type: 'text/calendar' }));
    a.download = `${e.titel.replace(/[^\wåäöÅÄÖ -]/g, '').slice(0, 40)}.ics`;
    a.click();
  }

  async function dela(e) {
    const url = `${FRI ? FRI.bas : location.origin + location.pathname}#e=${encodeURIComponent(e.id)}`;
    const text = `${e.titel}${e.typ === 'plats' ? '' : `, ${DAGAR[e._start.getDay()]} ${e._start.getDate()} ${MAN_KORT[e._start.getMonth()]}`}`;
    try {
      if (navigator.share) await navigator.share({ title: e.titel, text, url });
      else { await navigator.clipboard.writeText(`${text}\n${url}`); toast('Länken är kopierad'); }
    } catch { /* avbrutet */ }
  }

  let toastTimer;
  function toast(t) { const el = $('#toast'); el.textContent = t; el.classList.add('syns'); clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('syns'), 2000); }

  /* ---------- Teman ---------- */
  const TEMAN = [['auto', 'Auto', 'Följer telefonen'], ['perrong', 'Perrong', 'Bärnsten på svart'], ['fjord', 'Fjord', 'Gult på marinblått'],
    ['tallbarr', 'Tallbarr', 'Mint på granskog'], ['tidtabell', 'Tidtabell', 'Rött på vitt papper'], ['pulka', 'Pulka', 'Koboltblått och orange']];
  const TEMA_NYCKEL = 'helgen-tema';
  const morkt = matchMedia('(prefers-color-scheme: dark)');
  const valtTema = () => localStorage.getItem(TEMA_NYCKEL) || 'auto';
  function satsTema() {
    const val = valtTema();
    document.documentElement.dataset.tema = val === 'auto' ? (morkt.matches ? 'perrong' : 'tidtabell') : val;
    const bg = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim();
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', bg);
    $$('.temarad').forEach(b => { b.classList.toggle('vald', b.dataset.temaVal === val); b.setAttribute('aria-pressed', b.dataset.temaVal === val); });
  }
  function ritaTemapanel() {
    const prov = t => t === 'auto'
      ? '<span class="prov"><span data-tema="tidtabell" class="prov">1</span><span data-tema="perrong" class="prov">2</span></span>'
      : `<span class="prov" data-tema="${t}">12:30</span>`;
    $('#temapanel').innerHTML = TEMAN.map(([id, namn, besk]) => `<button type="button" class="temarad" data-tema-val="${id}">${prov(id)}<span>${namn}<br><small>${besk}</small></span><i class="ph-fill ph-check-circle" aria-hidden="true"></i></button>`).join('');
  }
  ritaTemapanel(); satsTema();
  morkt.addEventListener?.('change', satsTema);
  const temaknapp = $('#temaknapp'), temapanel = $('#temapanel');
  const visaTemapanel = pa => { temapanel.hidden = !pa; temaknapp.setAttribute('aria-expanded', pa); };
  temaknapp.addEventListener('click', ev => { ev.stopPropagation(); visaTemapanel(temapanel.hidden); });
  temapanel.addEventListener('click', ev => {
    const b = ev.target.closest('.temarad'); if (!b) return;
    ev.stopPropagation();
    localStorage.setItem(TEMA_NYCKEL, b.dataset.temaVal); satsTema(); visaTemapanel(false);
  });
  document.addEventListener('click', ev => { if (!temapanel.hidden && !ev.target.closest('.temaval')) visaTemapanel(false); });
  document.addEventListener('keydown', ev => { if (ev.key === 'Escape') visaTemapanel(false); });

  /* ---------- Händelser ---------- */
  function visaVy(vy) {
    $$('.lage').forEach(b => b.classList.toggle('aktiv', b.dataset.vy === vy));
    $$('.vy').forEach(s => { s.hidden = s.id !== `vy-${vy}`; });
    if (vy === 'framat') ritaFramat();
    if (vy === 'sparat') ritaSparat();
  }
  function ritaOm() {
    ritaHelgvaljare(); ritaHelg();
    if (!$('#vy-sparat').hidden) ritaSparat();
    if (!$('#vy-framat').hidden) ritaFramat();
  }

  document.addEventListener('click', ev => {
    const t = ev.target.closest('[data-spara],[data-ics],[data-dela],[data-helg],[data-filter],[data-vy],[data-ladda-om],.rad[data-id],.affisch');
    if (!t) return;
    if (t.dataset.laddaOm) { location.reload(); return; }
    if (t.dataset.spara) { ev.stopPropagation(); const p = hittaPost(t.dataset.spara); if (p) { vaxlaSpara(p); ritaOm(); if ($('#detalj').open) oppnaDetalj(p.id); } return; }
    if (t.dataset.ics) { const p = hittaPost(t.dataset.ics); if (p) ics(p); return; }
    if (t.dataset.dela) { const p = hittaPost(t.dataset.dela); if (p) dela(p); return; }
    if (t.dataset.helg) { valdHelg = t.dataset.helg; ritaHelgvaljare(); ritaHelg(); return; }
    if (t.dataset.filter) { const f = t.dataset.filter; filter.has(f) ? filter.delete(f) : filter.add(f); if (f === 'inne') filter.delete('ute'); if (f === 'ute') filter.delete('inne'); $$('.chip').forEach(c => c.classList.toggle('pa', filter.has(c.dataset.filter))); ritaHelgvaljare(); ritaHelg(); return; }
    if (t.dataset.vy) { visaVy(t.dataset.vy); return; }
    if (t.dataset.id) oppnaDetalj(t.dataset.id);
  });
  document.addEventListener('keydown', ev => { if (ev.key === 'Enter' && ev.target.matches?.('.rad[data-id],.affisch')) oppnaDetalj(ev.target.dataset.id); });
  $('#stang').addEventListener('click', () => $('#detalj').close());
  $('#detalj').addEventListener('click', ev => { if (ev.target === $('#detalj')) $('#detalj').close(); });
  $('#detalj').addEventListener('close', () => history.replaceState(null, '', location.pathname + location.search));
  $('#pil-vanster').addEventListener('click', () => $('#helgvaljare').scrollBy({ left: -300, behavior: 'smooth' }));
  $('#pil-hoger').addEventListener('click', () => $('#helgvaljare').scrollBy({ left: 300, behavior: 'smooth' }));

  /* ---------- Start ---------- */
  async function start() {
    $('#ort').textContent = C.ort;
    if (C.repo) $('#tipsa').href = `https://github.com/${C.repo}/issues/new?template=tips.yml`;
    else $('#tipsa').hidden = true;
    const [ev, pl, ka, va] = await Promise.all(['data/events.json', 'data/platser.json', 'data/kalender.json', 'data/vader.json'].map(hamta));
    DATA.fel = !ev;
    DATA.events = (ev?.events || []).map(normalisera);
    DATA.platser = (pl?.platser || []).map(p => normalisera({ ...p, typ: 'plats', start: iso(idag) }));
    DATA.kalender = ka || DATA.kalender;
    DATA.vader = va || {};
    if (ev?.uppdaterad) {
      const u = new Date(ev.uppdaterad);
      $('#uppdaterad').textContent = `Uppdaterad ${u.getDate()} ${MAN_KORT[u.getMonth()]} ${pad(u.getHours())}:${pad(u.getMinutes())} · ${DATA.events.length} evenemang från ${new Set(DATA.events.map(e => e.kalla)).size} källor`;
    }
    HELGER = byggHelger(C.antalHelger);
    valdHelg = HELGER[0]?.id;
    uppdateraSparatAntal();
    ritaHelgvaljare(); ritaHelg();
    const m = location.hash.match(/^#e=(.+)$/);
    if (m) oppnaDetalj(decodeURIComponent(m[1]));
  }
  start();

  if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js');
})();
