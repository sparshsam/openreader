# Post-Release Store Acceptance Checklist

The MSIX package cannot be produced or signed locally: production signing uses
the Microsoft Store identity (no self-procured code-signing certificate), and
the Windows SDK `MakeAppx.exe`/Store signing pipeline runs in Partner Center.
This checklist covers the Store-specific validation that must happen **after**
the `v1.3.0` MSIX is submitted and signed by the Store.

Frozen identity (do not alter):
| Field | Value |
|-------|-------|
| Identity Name | `SparshSam.OpenReader` |
| Publisher | `CN=E6186421-BF8A-47E0-A89C-0F513DFF91C0` |
| Package Family Name | `SparshSam.OpenReader_yh0byntbzd2qw` |
| Store ID | `9MXDVW2645LL` |

## On a clean Windows machine, after Store install

- [ ] Install from the Microsoft Store; app launches and reports **v1.3.0** (Help → About).
- [ ] `Get-AppxPackage` shows the package with the frozen identity and PFN.
- [ ] The process runs with a package identity — install-source detection
      reports the Store channel (no GitHub request on launch; Help → Check for
      Updates shows the Store-managed dialog with **Open Microsoft Store**).

### File association (v1.2.5)
- [ ] Right-click a `.pdf` → **Open with** lists **OpenReader** with the correct icon.
- [ ] **Settings → Apps → Default apps** lists OpenReader once, named `OpenReader`,
      file-type description "PDF Document".
- [ ] Double-clicking a `.pdf` opens it in OpenReader.
- [ ] With OpenReader running, opening a second `.pdf` routes to the existing
      instance as a new tab.
- [ ] Paths with spaces / Unicode / parentheses / long names open correctly.

### Default reader (v1.2.6)
- [ ] **File → Settings → Files / Default Apps** reads the current handler from
      `UserChoice` and shows "OpenReader is the default PDF reader" — **no**
      recovery warning.
- [ ] Setting another app as default then reopening Settings shows that app's
      name, and the recovery message appears only if OpenReader's association
      is genuinely missing.
- [ ] First-launch prompt: **Set as default** opens Default Apps; **Do not ask
      again** persists across launches.

### Fill, Edit & Sign (v1.3.0)
- [ ] Open an interactive form; every field shows one value, inactive fields
      look native, and focused editors are readable in both themes.
- [ ] Fill text, multiline, checkbox, radio, combo, listbox, required,
      read-only, password and comb fields; save, reopen and flatten.
- [ ] Add text, insert an image, draw/type/import a visual signature; save,
      reopen and verify the objects remain editable.
- [ ] Select and copy text in continuous and single-page modes, including a
      cross-page drag and double-click.
- [ ] Open several documents; tabs size adaptively, close to an adjacent tab,
      and preserve the other tabs' unsaved state.
- [ ] Flatten a document with a password field: the value is masked, the
      flattened file contains no plaintext, and the original is unchanged.
- [ ] Confirm the About dialog reports **v1.3.0**, MSIX identity is unchanged,
      and the package contains no DEV/test markers or synthetic fixtures.

### Continuous reading & toolbar (v1.2.8)
- [ ] Open a 50+ page PDF; scroll from page 1 to the final page and back
      without using navigation. Every page remains reachable and the page
      indicator follows the viewport.
- [ ] Next/Previous, the page box, and search-result jumps scroll directly to
      the requested page without removing access to other pages.
- [ ] Zoom (`−`/`+`, Fit, Ctrl+mouse-wheel) keeps the reading position and the
      live zoom percentage updated.
- [ ] The single toolbar shows file/page/zoom/annotation/search groups; the
      search field, match navigation, and zoom percentage fit without overflow
      at the default window size.
- [ ] Light and dark themes render the toolbar, tabs, menus, scrollbars, and
      empty state correctly.
- [ ] Switching tabs updates the page counter and page range (`/ N`).

### Updates (v1.2.7+)
- [ ] Store install never queries `api.github.com` (silent launch check and
      Help → Check for Updates both use the Store channel).
- [ ] **Open Microsoft Store** button opens the Store listing.

## Sideloaded MSIX (developer mode, for pre-submission testing)

- [ ] `Add-AppxPackage` the unsigned MSIX from a GitHub test build succeeds in
      Developer Mode.
- [ ] Because sideloaded and Store packages both run with an AppX identity,
      install-source detection reports the same Store channel — expected.

## Out of scope

- Do not weaken or replace the frozen identity.
- Do not publish a GitHub Release or submit to Partner Center without explicit
  instruction.
