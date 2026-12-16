---
trigger: always_on
---

# Frontend architecture, UX, and accessibility

The frontend uses Angular 22, standalone components, Angular Material, TypeScript,
RxJS, and `@ngx-translate/core`. Follow the conventions of the feature being changed;
do not migrate neighboring code just to adopt a newer style.

## Directory structure

| Path | Responsibility |
|---|---|
| `web/app/features/<domain>/` | Domain screens (`*-list`, `*-form`, standalone views) and feature-specific dialogs in `dialogs/` |
| `web/app/shared/components/` | Cross-feature and shell components/dialogs (`about-dialog`, `confirm-dialog`, `ip-details-dialog`, `ip-input`, `multi-snackbar`, `settings-dialog`, `task-progress-dialog`, etc.) |
| `web/app/layouts/` | Application shell layouts (`admin-layout`) |
| `web/app/services/` | Singleton HTTP/domain services in `kebab-case` |
| `web/app/models/` | TypeScript domain interfaces and DTOs |
| `web/app/interceptors/` | Functional HTTP interceptors (`jwt.interceptor.ts`) |

## Naming, imports, and routing

- Use strict `kebab-case` for folders, files, services, and component selectors
  (`app-<name>`), using the `*.component.{ts,html,css}` file convention aligned with
  `PascalCase` exported class names (e.g., `feed-form-dialog.component.ts` →
  `app-feed-form-dialog` → `FeedFormDialogComponent`).
- Place feature-specific dialogs in `web/app/features/<domain>/dialogs/`. Promote a
  component, pipe, or validator to `web/app/shared/` only when reused across multiple
  features or shell layouts.
- Keep one primary service per file in `web/app/services/` (e.g.,
  `local-storage.service.ts`, `custom-paginator-intl.service.ts`, `ip-info.service.ts`)
  and prune unused components, services, models, and imports instead of leaving dead code.
- Use `app/...` path imports (enabled by `baseUrl: "./"` in `web/tsconfig.json`) for
  cross-directory imports (`app/models/...`, `app/services/...`, `app/shared/...`,
  `app/features/...`).
- Register page routes in `web/app/app.routes.ts` using lazy `loadComponent` and
  canonical `kebab-case` paths (`/login`, `/admin/feeds`), preserving backwards-compatible
  redirects whenever an existing route changes.

## Angular and components

- Keep components focused and organize code by feature.
- Prefer Angular Material and existing shared components over custom replacements.
- Use the Angular APIs and template syntax already established in the relevant area.
- Keep state, subscriptions, and change detection straightforward. Add Signals,
  `OnPush`, or abstractions when they solve a concrete need, not as mechanical
  migrations.
- Preserve API types and handle loading, empty, success, and error states.

## Visual design

- Keep hierarchy, spacing, alignment, typography, and interaction patterns consistent
  with the existing interface.
- Reuse existing theme tokens and Material styling APIs. Avoid arbitrary colors,
  typography, spacing, shadows, and undocumented component selectors.
- Form field labels must always float at the top (`floatLabel: 'always'`), configured
  globally via `MAT_FORM_FIELD_DEFAULT_OPTIONS`, ensuring consistent notch placement
  and preventing overlap with prefix icons or empty inputs.
- Action buttons in dialogs and views must always be right-aligned (`justify-content: flex-end`,
  `align="end"`), maintaining a standard action layout across all screens and modals.
- Use CSS Grid or Flexbox for layout. Prefer fluid sizing and avoid horizontal
  overflow on small screens.
- Keep component styles scoped. Avoid inline styles, `ngStyle`, `::ng-deep`, and
  unnecessary `!important` declarations.
- Prefer meaningful content grouping over decorative cards, borders, and effects.

## Accessibility and interaction

- Use semantic HTML, accessible names, visible focus states, and keyboard-operable
  interactions. Do not convey state through color alone.
- Preserve usable touch targets and responsive behavior.
- Give clear feedback for asynchronous actions. Keep validation errors near their
  controls and prevent accidental duplicate submissions.
- Confirm destructive actions when appropriate, but avoid unnecessary dialogs.

## Review

Before completing a UI change, check visual consistency, responsive behavior,
keyboard access, loading and error states, and preservation of existing behavior.
Run `npm run build` from `web/`; the frontend currently has no `test` script.
