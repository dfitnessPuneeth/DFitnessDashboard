# Members UI text-encoding cleanup

This patch fixes visible mojibake in the existing Members page without changing layout, styles, routes, API behavior, or application logic.

## File included

- `frontend-dfitness/src/pages/members/members-page.tsx`

## Changes

- Replaces corrupted em-dash placeholders with `—`.
- Replaces corrupted en-dashes in ranges and sorting labels with `–`.
- Corrects the apostrophe in “member’s”.
- Corrects the middle-dot separator in emergency-contact details.

## Apply

Extract this ZIP into the `DFitnessDashboard` project root and allow the included file to overwrite the existing file. Then run `npm run build` from `frontend-dfitness`.
