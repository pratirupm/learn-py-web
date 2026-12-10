---
title: HTMX
description: Add partial page updates without a frontend framework.
---

The app works without JavaScript. HTMX is an optional enhancement: a small
script swaps an HTML fragment into the page.

## Why it fits

The server already renders HTML with htpy. HTMX asks the server for a fragment
and replaces a target element. There is no JSON API contract to duplicate for
the browser, and no build step.

## A small example

```html
<button hx-post="/tasks/1/toggle"
        hx-target="#task-1"
        hx-swap="outerHTML">
  Toggle
</button>
```

The route returns the task card, not a redirect. The page stays where it is.

## The rules

- Keep the full-page route working. HTMX is an enhancement, not the only path.
- Return a fragment with the same component function.
- Use `hx-confirm` for destructive actions.
- Test the fragment route and the full-page route.

## When not to use it

If the page needs a rich client state, a form library, or offline support, a
frontend framework may be the better tool. This app does not need one.

Next: [Advanced async patterns](/learn-py-web/appendix/advanced-async/).
