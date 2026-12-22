# Design

RepInspect should feel like a well-kept code editor: calm, dense enough to work in, precise.
The tokens are in `frontend/src/index.css`; how themes work is in `docs/architecture.md`.

## Colour

| Token | Meaning |
|---|---|
| `mark`, `mark-text` | Taken from the repository (citations, highlighted lines), and the primary action. Use `mark` for fills and `mark-text` for text. |
| `hint` | An AI suggestion the code does not confirm. Always with a dashed border and words, not colour alone. |
| `ok`, `danger` | Success and errors only. |
| `canvas`, `surface`, `raised`, `line` | Page, panel, raised part, border. |
| `ink`, `muted`, `faint` | Text, from most to least important. Use at least `muted` on a tinted background. |

Navigation and selection stay neutral, so amber keeps its meaning. Components never check which
theme is on. Do not fade text with opacity such as `text-mark-text/70`: it fails contrast in one
theme or the other.

## Type and shape

- Bricolage Grotesque for the interface, Fragment Mono for code, paths and line numbers.
- Small corners (5 to 14 px). Borders separate things; shadows are only for menus.
- One primary button per view (`buttonClass` in `components/ui/button.ts`).

## Rules the end-to-end tests check

- No sideways scrolling of the page at 375 px. Code scrolls inside its own box.
- WCAG AA contrast in both themes.
- Anything that scrolls can be reached with the keyboard.

Animations are short and respect `prefers-reduced-motion`.
