---
name: Synthesized Intelligence
colors:
  surface: '#faf8ff'
  surface-dim: '#d2d9f4'
  surface-bright: '#faf8ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f2f3ff'
  surface-container: '#eaedff'
  surface-container-high: '#e2e7ff'
  surface-container-highest: '#dae2fd'
  on-surface: '#131b2e'
  on-surface-variant: '#424656'
  inverse-surface: '#283044'
  inverse-on-surface: '#eef0ff'
  outline: '#727687'
  outline-variant: '#c2c6d8'
  surface-tint: '#0054d6'
  primary: '#0050cb'
  on-primary: '#ffffff'
  primary-container: '#0066ff'
  on-primary-container: '#f8f7ff'
  inverse-primary: '#b3c5ff'
  secondary: '#4648d4'
  on-secondary: '#ffffff'
  secondary-container: '#6063ee'
  on-secondary-container: '#fffbff'
  tertiary: '#a33200'
  on-tertiary: '#ffffff'
  tertiary-container: '#cc4204'
  on-tertiary-container: '#fff6f4'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#dae1ff'
  primary-fixed-dim: '#b3c5ff'
  on-primary-fixed: '#001849'
  on-primary-fixed-variant: '#003fa4'
  secondary-fixed: '#e1e0ff'
  secondary-fixed-dim: '#c0c1ff'
  on-secondary-fixed: '#07006c'
  on-secondary-fixed-variant: '#2f2ebe'
  tertiary-fixed: '#ffdbd0'
  tertiary-fixed-dim: '#ffb59d'
  on-tertiary-fixed: '#390c00'
  on-tertiary-fixed-variant: '#832600'
  background: '#faf8ff'
  on-background: '#131b2e'
  surface-variant: '#dae2fd'
typography:
  display:
    fontFamily: Inter
    fontSize: 48px
    fontWeight: '700'
    lineHeight: 56px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Inter
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
  body-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '400'
    lineHeight: 28px
  body-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-sm:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  label-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 20px
    letterSpacing: 0.01em
  label-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.02em
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  unit: 4px
  container-padding: 32px
  gutter: 24px
  sidebar-width: 280px
  max-content-width: 1200px
---

## Brand & Style

The design system is anchored in a philosophy of **Functional Sophistication**. It targets data analysts and business operators who require high-performance AI tools that feel as intuitive as a personal document editor. The aesthetic merges the utility of a productivity suite with the fluid, conversational nature of modern AI.

The design style is **Minimalist / Modern**, characterized by:
- **Expansive Whitespace:** Using negative space to reduce cognitive load during complex data analysis.
- **Soft Precision:** High-radius corners combined with crisp, hairline borders to create a "friendly yet professional" interface.
- **Intentionality:** Every element serves a specific functional purpose, removing visual noise to focus on the user's data and the AI's insights.

## Colors

The palette is designed to evoke trust and clarity. The primary "Intelligent Blue" serves as the call-to-action color, while a secondary indigo is reserved for AI-specific features or "magic" moments.

- **Primary:** #0066FF (Intelligent Blue) — Used for primary buttons, active states, and focus indicators.
- **Surface:** #FFFFFF (Pure White) — Used for cards, tables, and the main content area.
- **Background:** #F8FAFC — A soft, cool grey to differentiate the workspace from the background.
- **Text:** #0F172A (Slate 900) — High-contrast neutral for maximum legibility.
- **Subtle Accents:** #E2E8F0 (Slate 200) — Used for borders and dividers to maintain a low-friction visual hierarchy.

## Typography

This design system utilizes **Inter** exclusively to ensure a systematic and utilitarian feel across the platform. The hierarchy is strictly controlled to distinguish between system UI and user-uploaded data.

- **Headlines:** Use tight letter-spacing and bold weights for a modern, tech-forward appearance.
- **Body:** Generous line-heights are applied to ensure long-form data insights remain readable.
- **Monospace (Optional):** For data cells or CSV previews, use a system monospace font at 13px for technical precision.

## Layout & Spacing

The layout uses a **Hybrid Fluid System**. The sidebar is fixed-width (280px), while the main content area expands to a maximum of 1200px to keep data tables readable without excessive eye scanning.

- **Grid:** A 12-column grid is used for dashboard layouts.
- **Rhythm:** All spacing is based on a 4px baseline. Components primarily use 16px (4 units) or 24px (6 units) for internal padding.
- **Responsive:** On mobile, sidebars collapse into a drawer, and the 12-column grid reflows into a single column with 16px horizontal margins.

## Elevation & Depth

To maintain a minimalist aesthetic, depth is communicated through **Tonal Layers** and **Subtle Shadows**. 

- **Level 0 (Background):** #F8FAFC.
- **Level 1 (Cards/Sheets):** White surface with a 1px border (#E2E8F0) and a very soft, diffused shadow (0px 4px 6px -1px rgba(0, 0, 0, 0.05)).
- **Level 2 (Popovers/Modals):** White surface with a more pronounced shadow (0px 10px 15px -3px rgba(0, 0, 0, 0.1)) to indicate interactive priority.
- **Interactions:** Hover states on cards should not lift the element; instead, the border color should shift to the primary color at 30% opacity.

## Shapes

The shape language is defined by large, welcoming radii. This softens the technical nature of data analysis.

- **Default (Buttons, Inputs):** 8px (0.5rem).
- **Large (Cards, Modals):** 16px (1rem).
- **Extra Large (Chat Bubbles, Drag-and-Drop Zones):** 24px (1.5rem).
- **Data Tables:** Outer containers use 12px rounding, while internal cells remain sharp to maximize data density.

## Components

### Buttons & Controls
- **Primary Button:** Solid "Intelligent Blue" with white text. 8px radius.
- **Secondary Button:** White background with 1px Slate 200 border.
- **Ghost Button:** No border or background until hover; used for sidebar items and secondary navigation.

### Chat Interface
- **Input Field:** A wide, pill-shaped text area (24px radius) with a 1px border. It should expand vertically.
- **AI Response:** Distinct from user messages by using a very light indigo background (#F5F3FF) or a subtle "sparkle" icon.

### Data Tables
- **Header:** Slate 50 background, semi-bold text, 1px bottom border.
- **Rows:** Alternate row striping is avoided in favor of a hover-state highlight.
- **Charts:** Use a coordinated palette of blues, indigos, and teals. Avoid "traffic light" colors (red/green) unless indicating specific status errors.

### Drag-and-Drop Zone
- Dotted border (2px width, Slate 300) with a 16px radius. 
- Background shifts to a faint Blue 50 on drag-over.
- Central icon should be a minimalist "Document Plus" outline.