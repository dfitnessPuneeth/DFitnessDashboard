# Members UI text encoding fix (membership-sync compatible)

This patch replaces the Members page with the membership-sync-compatible version and fixes the visible mojibake in display strings. It keeps the persisted membership summary integration intact.

Replacements include em dash (—), en dash (–), right single quotation mark (’), and middle dot (·).

Extract this ZIP into the project root and overwrite `frontend-dfitness/src/pages/members/members-page.tsx`. No backend, database, environment, or dependency changes are required.

Run `npm run build` from `frontend-dfitness` after applying.
