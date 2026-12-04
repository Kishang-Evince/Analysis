# Design spec (fixed)

This is a record of what `scripts/template.html` does. Do not change it for a single project.

## Layout

- Two columns: a 270 px sticky side menu and a content column up to 980 px wide.
- A round menu button fixed at the top left hides and shows the side menu. The choice is remembered. On phones the menu starts hidden and closes after a choice.
- At 820 px wide or less the side menu becomes a strip above the content and the content has 16 px side gutters.
- One page is visible at a time. The address hash (`#cop-faq`) opens that page.
- The menu has a Home item and one folding group per agent. A tag above each page title names the agent, so the reader always knows whose data they are reading. Opening a page unfolds its group. On phones the groups sit in one scrolling strip.

## Colour and theme

- Accent green `#00a24a` (light) or `#3ccf7a` (dark). Card tints: green, blue, warn (amber), stop (red).
- Meaning of tints: green is the main benefit, blue is the second item, warn marks assumptions, stop marks limits and no-go rules, plain is neutral.
- Light and dark follow the system. A button in the side menu switches them and remembers the choice.
- Chart frames stay white in both themes so the chart colours stay correct.

## Type and spacing

- System font stack, 16 px body, 1.6 line height. Headings 30, 22 and 17 px.
- Cards have a 14 px radius, a 1 px border and a soft shadow. Tables have green header rows.

## Components

- Cards, numbered step list, tables, flow row, details (FAQ), flashcards that flip on click, tag pill above each page title.
- Charts: inlined SVG from Mermaid. Each chart has a toolbar with minus, Fit and plus, and a zoom level. Zoom range 25 to 400 percent. Ctrl or Cmd plus scroll zooms at the pointer. Dragging moves a zoomed chart. A click on a box or message highlights it in green and shows its title and description in a panel under the chart.

## Behaviour rules

- No network requests. No external scripts, fonts or images.
- Works from a plain file and from any static host.
- All text is escaped. Only `**bold**` is allowed in content.
- Every control has a text label or an `aria-label`.
