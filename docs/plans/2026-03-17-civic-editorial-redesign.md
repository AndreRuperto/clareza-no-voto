# Civic Editorial Redesign — Clareza no Voto

**Date:** 2026-03-17
**Status:** Approved
**Approach:** Civic Editorial — jornalismo visual + civic tech

---

## Design System

### Typography
- Titles: Inter 700-800, 2xl-4xl, tracking-tight
- Body: Inter 400-500, base sizes
- Data/numbers: Inter 600, tabular-nums

### Color Palette
- Primary: Blue deep (#1e3a5f)
- Accent: Amber/gold (#d97706)
- Semantic: Green emerald (presence/yes), Red coral (absence/no), Yellow (abstention/pending), Gray (neutral)
- Surfaces: Warm white (#fafaf8), subtle borders, soft depth shadows
- Gradients: Deep blue → medium blue on headers only

### Core Components
- Cards with `border-l-4` colored by category/status
- Soft background rounded badges
- Skeleton loading with pulse on all loading states
- 150-200ms transitions on hovers and tab changes
- Empty states with minimal illustration + guide text

### Raio-X Card (new central component)
- Compact card summarizing any politician in 3 visual metrics
- Presence (circular bar %), spending (R$/month avg), ethics (badges)
- Used in search results, rankings, feed
- Circular progress for presence, mini sparkline for spending

---

## Pages

### Home (Landing)
- Hero: Deep blue bg + geometric pattern, large title, central search with autocomplete, animated stat counters
- Destaques: 3 editorial cards with real backend data, colored borders by type
- Como Funciona: Vertical timeline, 3 steps (Search → Analyze → Follow)
- CTA: Repeated search bar
- Footer: Clean, data source links

### Politician Profile (/politico/[id])
- Header: Large photo (80px), party-colored border, name bold, pill badges, inline Raio-X Card (3 metrics side by side), follow button
- Tabs: Icons + text, animated underline indicator
- Each tab: quick summary on top, detailed data below
- Votacoes: Proportional bar + colored border-left cards
- Gastos: Total highlight, horizontal category bars, detailed sortable table
- Presenca: Large circular %, heatmap grid (month by month), session table
- Promessas: Status pill cards with source links
- Impacto: Grouped indicators with year sparklines
- Etica: Severity-visual cards (red/yellow/gray borders), type icons, status timeline

### Dashboard (/dashboard)
- Compact header with inline filters
- 3 KPI cards with icon + large value
- Rankings table with mini Raio-X per politician, tabs Gastos/Presenca, pagination

### Feed (/feed)
- Vertical timeline with connector line
- Items: type icon + politician mini photo + description + relative timestamp
- Date grouping (Today, Yesterday, Last week)

### Search (/busca)
- Fixed search bar with debounce
- Results as Raio-X Cards with hover "Ver perfil completo"

### Login/Register
- Split layout: left branding/blue illustration, right clean form

---

## Interactions & States

### Loading
- Skeleton screens matching content shapes (not spinners)
- Pulse animation

### Empty States
- Contextual messages per tab
- Monochrome illustrative icon + action suggestion

### Transitions
- Tab content: fade-in 150ms
- Card hover: shadow increase + translate-y -1px
- Home counters: count-up animation on viewport entry
- Vote bar: animated width on load
- Presence heatmap: staggered square appearance (20ms)

### Responsive
- Mobile-first
- Tabs: horizontal scroll
- Raio-X Card: vertical stack
- Tables: become stacked cards
- Dashboard KPIs: single column

### Shareability (future-ready)
- Raio-X Card as isolated component (potential og:image)
