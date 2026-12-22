// Draws the emblems of the eras, original art. Needs node with playwright. Usage: node tools/theme/build_era_emblems.js
// Then start the desktop app once, which packs them into Icons.atlas.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const out = path.join(__dirname, '../../android/Images.Icons/EraIcons');
const size = 192;

const around = (n, draw) => Array.from({ length: n }, (_, i) => `<g transform="rotate(${360 * i / n})">${draw(i)}</g>`).join('');
// Everything is drawn in a circle with radius 60 around 0,0. f: filled, l: line
const symbols = {
    // A camp fire
    'Ancient era': `<path class="f" d="M-4,-50 C6,-30 30,-18 27,8 C25,24 12,30 0,30 C-14,30 -27,22 -27,5 C-27,-8 -18,-14 -17,-26 C-10,-22 -7,-16 -6,-11 C0,-22 1,-36 -4,-50Z"/>
        <path class="h" d="M1,-8 C5,2 14,6 13,16 C12,24 6,27 0,27 C-7,27 -13,23 -12,14 C-11,7 0,4 1,-8Z"/>
        <path class="l" d="M-36,46 L34,30 M36,46 L-34,30" stroke-width="9"/>`,
    // A temple front
    'Classical era': `<path class="f" d="M0,-46 L46,-20 L46,-13 L-46,-13 L-46,-20Z"/>${[-33, -11, 11, 33].map(x => `<rect class="f" x="${x - 5.5}" y="-8" width="11" height="36"/>`).join('')}
        <rect class="f" x="-43" y="31" width="86" height="6"/><rect class="f" x="-49" y="39" width="98" height="7"/><circle class="h" cx="0" cy="-26" r="5.5"/>`,
    // A castle
    'Medieval era': `<path class="f" d="M-46,42 L-46,-22 L-38,-22 L-38,-14 L-31,-14 L-31,-22 L-23,-22 L-23,-2 L-16,-2 L-16,-44 L-8,-44 L-8,-36 L-4,-36 L-4,-44 L4,-44 L4,-36 L8,-36 L8,-44 L16,-44 L16,-2 L23,-2 L23,-22 L31,-22 L31,-14 L38,-14 L38,-22 L46,-22 L46,42Z"/>
        <path class="h" d="M-11,42 L-11,24 A11,12 0 0 1 11,24 L11,42Z"/><rect class="h" x="-3" y="-24" width="6" height="16" rx="3"/><rect class="h" x="-37" y="4" width="5" height="13" rx="2.5"/><rect class="h" x="32" y="4" width="5" height="13" rx="2.5"/>`,
    // A compass rose
    'Renaissance era': `<circle class="l" r="33" stroke-width="3.5"/>${around(4, () => '<path class="m" d="M0,0 L-7,-7 L0,-38 L7,-7Z" transform="rotate(45)"/>')}
        ${around(4, () => '<path class="f" d="M0,0 L-10,-10 L0,-54Z"/><path class="m" d="M0,0 L10,-10 L0,-54Z"/>')}<circle class="h" r="5"/>`,
    // A gear
    'Industrial era': `${around(10, () => '<path class="f" d="M-9,-34 L-6.5,-50 L6.5,-50 L9,-34Z"/>')}<circle class="f" r="38"/><circle class="h" r="24"/>
        ${around(5, () => '<rect class="f" x="-3.5" y="-27" width="7" height="27"/>')}<circle class="f" r="10"/><circle class="h" r="4"/>`,
    // A light bulb
    'Modern era': `<path class="f" d="M0,-42 C19,-42 30,-28 30,-13 C30,4 15,8 14,22 L-14,22 C-15,8 -30,4 -30,-13 C-30,-28 -19,-42 0,-42Z"/><path class="d" d="M-5,20 L-9,-9 L-3,-3 L0,-11 L3,-3 L9,-9 L5,20" stroke-width="3.5"/>
        <rect class="f" x="-13" y="26" width="26" height="6" rx="3"/><rect class="f" x="-13" y="34" width="26" height="6" rx="3"/><rect class="f" x="-7" y="42" width="14" height="6" rx="3"/>
        ${[-90, -52, 52, 90].map(a => `<path class="l" d="M0,-38 L0,-48" transform="translate(0,-11) rotate(${a})" stroke-width="4.5"/>`).join('')}`,
    // An atom
    'Atomic era': `${[0, 60, 120].map(a => `<ellipse class="l" rx="50" ry="18" stroke-width="4.5" transform="rotate(${a})"/>`).join('')}<circle class="f" r="9"/>
        <circle class="f" cx="50" r="6"/><circle class="f" cx="50" r="6" transform="rotate(120)"/><circle class="f" cx="50" r="6" transform="rotate(240)"/>`,
    // A chip
    'Information era': `<rect class="f" x="-27" y="-27" width="54" height="54" rx="6"/><rect class="h" x="-17" y="-17" width="34" height="34" rx="3"/><rect class="f" x="-9" y="-9" width="18" height="18" rx="2"/>
        ${around(4, () => [-16, 0, 16].map(x => `<path class="l" d="M${x},-28 L${x},-41" stroke-width="4.5"/><circle class="f" cx="${x}" cy="-44" r="4.5"/>`).join(''))}`,
    // A planet with a ring and a star
    'Future era': `<circle class="f" r="27"/><path class="d" d="M-46,17 C-26,20 28,2 46,-17" stroke-width="13"/><path class="l" d="M-24,-13 C-46,2 -56,16 -50,20 C-40,27 30,2 48,-16 C56,-25 40,-25 23,-19" stroke-width="5"/>
        <path class="f" d="M34,24 L37.5,34.5 L48,38 L37.5,41.5 L34,52 L30.5,41.5 L20,38 L30.5,34.5Z"/><circle class="f" cx="-30" cy="-38" r="3.5"/>`,
    // Rising sun, for eras of mods
    'Era': `${[-75, -50, -25, 0, 25, 50, 75].map(a => `<path class="f" d="M-4.5,-32 L0,-52 L4.5,-32Z" transform="translate(0,14) rotate(${a})"/>`).join('')}<path class="f" d="M-26,14 A26,26 0 0 1 26,14Z"/>
        <path class="l" d="M-48,22 L48,22 M-34,32 L34,32 M-20,42 L20,42" stroke-width="5"/>`
};

// Two laurel branches, open at the top
const leaf = 'M0,0 C-7,-6 -8,-15 0,-23 C8,-15 7,-6 0,0Z';
const branch = Array.from({ length: 11 }, (_, i) => { const a = 172 - i * 14;
    return `<g transform="rotate(${a}) translate(0,-79)"><path d="${leaf}" transform="rotate(${-62})"/><path d="${leaf}" transform="rotate(${-118})"/></g>`; }).join('');
const svg = symbol => `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="-104 -104 208 208"><defs>
    <linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3dda2"/><stop offset=".5" stop-color="#cfa256"/><stop offset="1" stop-color="#8a6228"/></linearGradient>
    <radialGradient id="g" cy=".35"><stop offset="0" stop-color="#23525a"/><stop offset="1" stop-color="#0c2329"/></radialGradient></defs>
    <style>.f{fill:#f6ead0}.m{fill:#cfa256}.h{fill:#163b43}.l,.d{fill:none;stroke-linecap:round;stroke-linejoin:round}.l{stroke:#f6ead0}.d{stroke:#163b43}</style>
    <g fill="url(#b)" stroke="#3a2a10" stroke-width="1.5">${branch}<g transform="scale(-1,1)">${branch}</g></g>
    <circle r="72" fill="url(#g)" stroke="#3a2a10" stroke-width="9"/><circle r="72" fill="none" stroke="url(#b)" stroke-width="6"/>${symbol}</svg>`;

(async () => {
    fs.mkdirSync(out, { recursive: true });
    const browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: size, height: size } });
    for (const [name, symbol] of Object.entries(symbols)) {
        await page.setContent(`<body style="margin:0;background:transparent">${svg(symbol)}</body>`);
        await page.screenshot({ path: path.join(out, name + '.png'), omitBackground: true });
    }
    await browser.close();
})();
