# Peak Persona — landing page

A premium, conversion-focused landing page for **Peak Persona**, a beginner-friendly
self-development brand (mindset, habits, deliberate living).

There are two builds in this repo. They share the same design system, copy, and
structure; they differ only in how much motion survives the host.

---

## 1. `index.html` — animated master

Single self-contained file. No build step, no framework, no dependencies to install.
Open it directly, or serve it from any static host (GitHub Pages, Netlify, Cloudflare
Pages, S3, a normal WordPress install).

**What is included**

| Area | Detail |
| --- | --- |
| Design tokens | CSS custom properties for colour, type ramp, spacing, easing |
| Type | Fraunces (display serif) + Inter (UI) + JetBrains Mono (labels) |
| Nav | Sticky glass shell that shrinks on scroll, mobile drawer, focus traps via `aria-expanded` |
| Hero | Ambient drifting orbs, 3D tilt frame, floating score/streak cards, count-up stats |
| Proof | Star rating, avatar stack, review/locale figures, testimonial chip marquee |
| Sections | Problem (01–03), 6-card feature bento, dark product showcase with dashboard mockup, 4-phase method with progress rail, benefits panel with journal prompt, featured testimonial + result bars, 3 quotes |
| Pricing | Free / Pro $7 mo (yearly) ↔ $12 mo (monthly toggle) / Lifetime $129, guarantee pill |
| FAQ | Accessible accordion, one panel open at a time, `aria-expanded`/`aria-controls` |
| CTA + footer | Dark CTA panel, newsletter form with validation, three link columns, auto year |
| Motion | `IntersectionObserver` scroll reveals with staggered `--i` delays, mouse-tracked spotlight cards, magnetic buttons, marquee, hover microinteractions |
| A11y | Skip link, semantic landmarks, `:focus-visible` rings, `prefers-reduced-motion` fallbacks, alt text, aria labels, JSON-LD `FAQPage` |
| Responsive | Mobile-first; fluid `clamp()` type and spacing; breakpoints at 640 / 900 / 1120 px |

**Before you ship it**, wire up three things:

1. **Newsletter** — `#newsForm` submit handler in the inline script has a `TODO`
   where the demo success message should be replaced with a real provider call
   (Mailchimp, ConvertKit, Buttondown, …).
2. **Checkout** — the pricing buttons currently point at
   `https://peakpersona.wordpress.com/newsletter-landing/`. Swap in your real
   signup/checkout URLs.
3. **Domain** — internal links already use absolute `peakpersona.wordpress.com`
   URLs, so the file works when opened from disk. Point them at your custom domain
   once it is connected.

## 2. `wordpress/peak-persona-landing.html` — WordPress.com build

The version that is live at
<https://peakpersona.wordpress.com/build-a-life-by-design/>.

WordPress.com's free plan runs post content through KSES and a strict style
sanitiser. That strips `<style>`, `<script>`, `<svg>`, `<link>`, `<form>`, `<nav>`,
`backdrop-filter`, `filter`, `mix-blend-mode`, `animation` and `inset`. So this
build is written entirely with **inline styles** and static markup:

- `<nav>` → `<div role="navigation">`, no sticky glass blur
- No CSS animations — reveals/tilt/spotlight/counters are omitted rather than broken
- Pricing shown as static tiers (no billing toggle, since it needs JS)
- FAQ built from `<details>`/`<summary>` — native, keyboard-accessible, no JS
- Same copy, palette, imagery, and section order as the master

**Publish flow**

1. WP Admin → Pages → *Add new*, title `Home`
2. Switch to the code editor and paste the file contents (it is already wrapped in
   `<!-- wp:html -->` … `<!-- /wp:html -->`)
3. Publish
4. Settings → Reading → *Your homepage displays* → **A static page** → select Home

## Content system

- Ten minutes a day, built for beginners — the core promise
- Program: 30-Day Reset → Mindset Lab → Habit Engine → Focus Sprints → Journal → Reviews
- Method phases: **Reset** (1–7) · **Rewire** (8–14) · **Build** (15–21) · **Design** (22–30)
- Voice: calm, anti-hype, evidence-minded. No exclamation marks. No "crush it".

### Placeholder data to replace before launch

- `12,400+` members, `38` countries, `4.9/5` rating, `2,340` reviews, `1.4M` check-ins
- All six testimonials and their photographs (Unsplash stock, attribution-free but generic)
- `hello@peakpersona.com`, the $7/$12/$129 price points, and the 14-day refund promise
- Language roadmap claims (Spanish/Portuguese/Hindi/French "through 2027")

Photography uses Unsplash IDs so the page is self-contained and fast. Swap for
brand-original photography when you have it — particularly the hero image, since
mindfulness stock imagery is common in this niche.

## Accessibility notes

Both builds target WCAG 2.2 AA. Body text sits at `#4A443B` on `#FAF7F1`
(≈9.4:1) and the muted tone is `#7A7265` (≈4.9:1). Colour is never the only
carrier of meaning: the habit checklist, pricing tiers, and result bars all pair
colour with text or shape. Motion is decorative and fully disabled under
`prefers-reduced-motion: reduce`.

## Browser support

Evergreen Chrome, Edge, Firefox and Safari (last two versions). Uses
`aspect-ratio`, `clamp()`, `:focus-visible`, `text-wrap: balance`, and
`IntersectionObserver` — all baseline-available. No IE support; IE11 gets a
readable but static page.
