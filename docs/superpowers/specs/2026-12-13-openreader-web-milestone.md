# Milestone 4 — OpenReader Web

> **Status:** Approved as the next development milestone on 2026-12-13.
> **Implementation:** Not started. This document records scope and constraints;
> no framework or PDF engine has been selected.

## Objective

Provide a lightweight, browser-accessible OpenReader workspace without requiring
users to install the desktop application. OpenReader Web must feel like the same
product as OpenReader Desktop and preserve the local-first privacy model.

## Product requirements

- Browser-based PDF reading and editing.
- No mandatory accounts, subscriptions or cloud processing.
- Local-first document processing. Documents and signatures must stay on the
  user's device unless the user explicitly chooses otherwise.
- Shared visual and interaction standards with OpenReader Desktop
  (`docs/UI-STANDARDS.md`, `pdfreader_lib/ui_theme.py` semantic roles).
- Progressive desktop/web feature parity: reading, search, annotations, forms,
  Add Text, visual signatures, images, save/export, and the same interaction
  priority model.
- Resource-efficient rendering and a modular architecture suitable for large
  documents and low-power devices.
- Offline support where technically feasible (installable/PWA and local caching).
- Preservation of the existing native desktop application; the web milestone
  must not replace or degrade it.
- Architecture and technology assessment before implementation.

## Constraints and non-goals

- Do not begin web development during the v1.3.0 release task.
- Do not prematurely commit to a specific web framework, rendering engine or
  PDF processing library. The first task of Milestone 4 is a written technology
  assessment and prototype, not a product build.
- No mandatory cloud storage, accounts, telemetry or server-side processing.
- No certificate-based digital signing and no arbitrary embedded-text editing
  unless separately approved.
- Visual electronic signatures must remain clearly distinguished from
  certificate-based signatures.

## Interaction standards to carry over

- Native document appearance is authoritative; OpenReader adds interaction.
- Reading is the default; no unnecessary mode switching.
- Form fields: one visible value, inactive fields show the PDF appearance,
  focused editors use paper sampled from the page and PDF typography.
- Text selection works in continuous and page modes, including cross-page drags,
  double-click and copy.
- Tabs are adaptive, preserve in-memory state, and close to an adjacent tab.
- Warnings use semantic roles with safe defaults and readable contrast.
- External file drops are explicit, bounded and never interfere with dialogs or
  internal object dragging.
- Development and testing environments must be isolated from production data.

## First Milestone 4 task (when approved)

1. Assess browser PDF engines and rendering strategies.
2. Prototype the native-first form overlay and text-selection model in the
   browser.
3. Decide the storage/offline strategy.
4. Write the architecture and design spec, then implement.
