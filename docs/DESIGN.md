# Mitstreiter – Design-Grundlagen (Irgendwas Mit)

Leitlinie: sehr reduzierte, klare Farbwelt. Viel Weißraum, tiefes Schwarz, Koralle als einziger Akzent.
Hell- und Dunkelmodus folgen der Systemeinstellung (CSS `light-dark()`).

## Schrift

| Einsatz | Schrift | Gewicht | Größe |
|---|---|---|---|
| Alles (Text, Zahlen, Überschriften) | **League Spartan** (Google Fonts) | 400 / 500 / 600 / 700 / 800 | Basis 16 px, Zeilenhöhe 1.5 |
| Logo-Zeile (h1) | League Spartan | 800, GROSSBUCHSTABEN, Koralle | 20 px |
| Seitentitel (h2) | League Spartan | 800, Laufweite −0.01em | 34 px |
| Kartentitel (h3) | League Spartan | 700 | 18 px |
| Kennzahlen | League Spartan | 600, Laufweite −0.03em, Tabellenziffern | 30–44 px |
| Kleintext | League Spartan | 400 | 11–14 px |

Einbinden:
```html
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=League+Spartan:wght@400;500;600;700;800&display=swap">
```
Hinweis: Glacial Indifference aus dem Canva-Branding ist nicht bei Google Fonts. Die App nutzt deshalb nur League Spartan.

## Farben

### Marke (fest)
| Name | Hex | Einsatz |
|---|---|---|
| Koralle | `#ff5757` | einziger Akzent: Logo, aktive Elemente, Hinweise |
| Creme | `#fdfae7` | Hero-Flächen (hell), Schrift im Dunkelmodus |
| Tiefschwarz | `#0b0b0b` | Schrift (hell), Hintergrund (dunkel) |
| Blau | `#4f62c6` | Diagramme (z. B. Schlaf) |
| Grün | `#0ab225` / `#08c856` (dunkel) | Status „gut“ |
| Hellgrün | `#5fa653` / `#8ac57f` (dunkel) | Diagramme (z. B. HRV) |

### Oberflächen und Text
| Token | Hell | Dunkel |
|---|---|---|
| `--bg` Hintergrund | `#ffffff` | `#0b0b0b` |
| `--s1` Karte | `#ffffff` | `#161616` |
| `--cream` Hero-Karte | `#fdfae7` | `#161616` |
| `--s2` Feld / Knopf | `#f6f1d6` | `#202020` |
| `--s3` Hover | `#ece5c2` | `#2a2a2a` |
| `--ink` Text | `#0b0b0b` | `#fdfae7` |
| `--ink2` Text sekundär | `#2b2a26` | `#dcd8c4` |
| `--mut` gedämpft | `#66634f` | `#a9a58f` |
| `--dim` sehr gedämpft | `#b3ad8f` | `#56544a` |
| `--hair` Linien | Schwarz 9 % | Creme 9 % |

### Status (Ampel)
| Token | Hell | Dunkel |
|---|---|---|
| `--g` gut | `#0ab225` | `#08c856` |
| `--y` mittel | `#c98a00` | `#f2b705` |
| `--r` schlecht | `#e23b3b` | `#e23b3b` |

## Formen
- Karten: Radius 24 px, 1 px Haarlinie, kein Schatten, Innenabstand 18 px
- Knöpfe und Pillen: voll gerundet (999 px), Mindesthöhe 44 px
- Eingabefelder: Radius 14 px
- Untere Navigation: schwebende Pille, halbtransparent mit Unschärfe (blur 18 px)
- Bottom-Sheets: oben Radius 28 px, Griff-Strich

## CSS zum Kopieren
```css
:root{
  color-scheme:light dark;
  --bg:light-dark(#ffffff,#0b0b0b);
  --s1:light-dark(#ffffff,#161616);
  --cream:light-dark(#fdfae7,#161616);
  --s2:light-dark(#f6f1d6,#202020);
  --s3:light-dark(#ece5c2,#2a2a2a);
  --hair:light-dark(rgba(11,11,11,.09),rgba(253,250,231,.09));
  --ink:light-dark(#0b0b0b,#fdfae7);
  --ink2:light-dark(#2b2a26,#dcd8c4);
  --onink:light-dark(#ffffff,#0b0b0b);
  --mut:light-dark(#66634f,#a9a58f);
  --dim:light-dark(#b3ad8f,#56544a);
  --acc:#ff5757;
  --blue:#4f62c6;
  --g:light-dark(#0ab225,#08c856);
  --y:light-dark(#c98a00,#f2b705);
  --r:#e23b3b;
  --teal:light-dark(#5fa653,#8ac57f);
}
body{margin:0;background:var(--bg);color:var(--ink);
  font:16px/1.5 "League Spartan",system-ui,sans-serif;
  font-feature-settings:"tnum" 1;-webkit-font-smoothing:antialiased}
h1{font-size:20px;font-weight:800;letter-spacing:.01em;text-transform:uppercase;color:var(--acc)}
h2{font-size:34px;font-weight:800;letter-spacing:-.01em;line-height:1.1}
h3{font-size:18px;font-weight:700}
.card{background:var(--s1);border:1px solid var(--hair);border-radius:24px;padding:18px}
button{border:1px solid var(--hair);border-radius:999px;min-height:44px;padding:0 18px;background:var(--s2);font:inherit;font-weight:500}
button.pri{background:var(--ink);color:var(--onink);border-color:transparent}
input,select,textarea{background:var(--s2);border:1px solid var(--hair);border-radius:14px;padding:12px 14px;font:inherit}
```
