# Accessibility notes

Aegis is designed for older users who may experience reduced vision, contrast sensitivity, dexterity, short-term memory, or concentration. It is not represented as formally WCAG-conformant; that requires a systematic audit and user testing.

## Implemented choices

- A prominent immediate-help path before the full form.
- Short labels, concrete verbs, plain-language recovery steps, and non-shaming language.
- Native form controls, landmarks, headings, labels, status regions, and a skip link.
- Visible keyboard focus and controls with at least a 44-pixel practical target in the primary workflows.
- Large-text, high-contrast, and simplified-result preferences saved locally. Large-text mode uses a 20-pixel base size, keeps essential supporting text at 18 pixels or larger, enlarges primary controls to at least 54 pixels tall, and changes the assessment workspace to a simpler single-column layout.
- Browser read-aloud support with an explicit stop action.
- Print and privacy-minimized copy actions for involving a trusted person.
- Responsive layouts, reduced-motion support, and an offline safety card.
- Text content inserted with `textContent` rather than untrusted HTML.

## Evidence base

W3C guidance notes that older users may experience declining vision, dexterity, hearing, and cognitive ability, and that accessible products for disabled users are generally more accessible to older users. W3C also recommends resizable text, clear navigation, simple language, and WCAG 2.2's minimum target-size criterion. Aegis uses these as design inputs rather than a certification claim.

- [W3C: Older Users and Web Accessibility](https://www.w3.org/WAI/older-users/)
- [W3C: Developing Websites for Older People](https://www.w3.org/WAI/older-users/developing/)
- [W3C: Clear and Understandable Content](https://www.w3.org/WAI/WCAG2/supplemental/objectives/o3-clear-content/)
- [W3C: What's New in WCAG 2.2](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/)

## Validation still required

- Automated WCAG checks and manual keyboard/screen-reader testing.
- Zoom/reflow tests at 200% and high-contrast platform modes.
- Moderated task-completion and comprehension sessions with older adults.
- Testing under stress, low digital confidence, low bandwidth, and assisted-use scenarios.
- Review of print output, speech pacing, error recovery, and multilingual needs.
