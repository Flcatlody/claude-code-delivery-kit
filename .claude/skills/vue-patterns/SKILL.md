---
name: vue-patterns
description: "Vue 3.5 correctness patterns (plain-JS single-file components, Pinia setup stores, vue-router, a component library): reactivity pitfalls, composable rules, template correctness, security. Replace with your own frontend stack's patterns if it differs."
---

> Provenance: adapted from affaan-m/ECC (MIT) @ `ed387446052dfbc6b52de149406b70efa65edc59`
> (`rules/vue/*.md` and the Vue reviewer agent). See [NOTICE.md](../../../NOTICE.md).
> TypeScript, vue-query, Nuxt/SSR and lint-hook assumptions were removed. This is an
> example of a stack-specific skill; verify claims against the live code.

# vue-patterns

## Stack reality (differs from generic Vue advice)

- Match the surrounding plain-JavaScript code. Read `package.json` and the live
  pipeline definition for lint, format, test and build commands; do not infer
  missing tools from historical skill text.
- Resolve Vue, router and component-library versions and theme packages from
  `package.json` and its lockfile.
- Select focused frontend checks. When a build is needed, use isolated output (the
  verify-gate mirror builds into scratch), never the directory your web server
  serves. Deployment uses your deploy script; tests use the package's actual npm
  command.
- For a broad UI change, connect one small end-to-end behavior through the
  existing shared UI and actual data and error paths before expanding secondary
  helpers or sibling screens. Verify it with focused behavior tests and an early
  browser check; use that verified behavior as the working example for the
  remaining slices. Follow [test-runner](../test-runner/SKILL.md) for scoped checks.

## SFC structure

- `<script setup>` and the Composition API only: no Options API, no mixins in new
  code.
- Block order: `<script setup>`, `<template>`, `<style scoped>`. One component per
  file.
- Components `PascalCase.vue`; composables `useXxx` (the `use` prefix is
  load-bearing for convention and review searches).
- Runtime prop declarations (no TypeScript types here): every prop gets at least
  `type`, plus `required` or `default`:

```js
const props = defineProps({ id: { type: Number, required: true } })
const emit = defineEmits(['change'])
const open = defineModel('open', { default: false })
```

## Reactivity discipline (the bug factory)

- `ref` is the primary state API; use `.value` in script (auto-unwrapped only at
  template top level). A `ref` inside an array, `Map` or `Set` still needs `.value`.
- `reactive` only for grouped object state. Never reassign a whole `reactive`
  object (`state = newState` kills reactivity; mutate fields or use `Object.assign`).
- Never destructure a store or `reactive` object directly: use `storeToRefs` for
  state and getters, and take actions straight off the store. A plain destructure
  silently drops reactivity.
- In Vue 3.5 destructured `defineProps` variables are reactive, but you cannot
  `watch(count, ...)` a destructured prop; wrap it in a getter:
  `watch(() => count, ...)`.
- `watch(() => x.value, ...)` for a ref source, not `watch(() => x, ...)`: the
  latter watches the ref object itself and never fires.
- `computed` getters must be pure: no side effects, no async, no DOM access. A
  `v-model` bound to a computed needs a setter or user input is silently ignored.
- `watchEffect` stops tracking dependencies after its first `await`.

## Composables

- Accept flexible inputs and normalize with `toValue()` so callers can pass a ref,
  getter or raw value; return refs (or `toRefs(reactive(...))`) so consumers can
  destructure without losing reactivity. Do not read `.value` once and store the
  snapshot: changes stop propagating.
- A composable that uses lifecycle hooks or `provide`/`inject` must be called
  synchronously inside a component `setup`, never lazily or conditionally.
- Clean up what you start: watch stoppers, event listeners, timers and
  subscriptions go to `onUnmounted` (or return a teardown). Read the DOM after
  `await nextTick()`. For template refs prefer `useTemplateRef('name')` (3.5+).

## Pinia (setup-store style)

- `ref` is state, `computed` is a getter, `function` is an action. Setup stores
  get no free `$reset`; define one if needed.
- Multi-field business mutations live in actions, not scattered writes from
  components. Async actions handle failure; do not leave state half-updated.
- Never persist raw auth tokens to `localStorage` or `sessionStorage` (readable by
  any XSS).
- Mutations call a `refresh()` and consumers render store state: no mount-once
  fetches that go stale.

## vue-router

- Lazy-load route components with dynamic `import()`.
- Auth gating is a global `beforeEach` keyed on route `meta`. A guard that returns
  `false` with no redirect strands the user; return a route location. Watch for
  races between route meta and layout selection.
- Watch `() => route.params.id`, not the whole `route` object; destructuring
  `useRoute().params` at setup top level captures one snapshot.

## Template correctness

- `:key` on every `v-for`: a stable unique id, never the array index, never an
  object.
- Never `v-if` and `v-for` on the same element: use `<template v-for>` with an
  inner `v-if`, or a computed filtered list.
- Props are immutable: communicate up via emits or `v-model`.
- `v-bind="$attrs"` forwarding needs `inheritAttrs: false` or attrs land twice.

## Security

- Vue auto-escapes `{{ }}` and `:attr` bindings; everything below is not protected.
- `v-html` bypasses escaping and is an XSS vector. Avoid it on any user- or
  server-supplied text (names, free-form output and log text are untrusted). If it
  is truly unavoidable, sanitize with an allowlist sanitizer at the call site.
- `:href` and `:src` are not escaped, and `javascript:` URLs execute. Validate the
  scheme (`http`, `https`, `mailto` only) on dynamic URL bindings.
- `:style` from user input enables CSS exfiltration; use object syntax with fixed
  properties only.
- Anything in `import.meta.env.VITE_*` ships to the browser: no secrets, ever
  ([SAFETY](../../../ai-governance/SAFETY.md)). No runtime template compilation and
  no user-controlled `:is`.

## Performance quickies

- `v-show` for frequent toggles, `v-if` for rare or expensive content.
- `shallowRef` for large replace-wholesale structures (long lists, log buffers);
  deep reactivity on thousands of rows is real cost.
- `<KeepAlive>` needs `:max`. A `computed` recomputes on every dependency change,
  so heavy sorts and filters on large lists deserve care.
- Theme and overlays: inspect how the theme toggle and the component library's
  dark-mode selector are configured and the actual teleported DOM before choosing
  scoped or global overrides; do not assume an overlay escapes the theme root.
  Verify changed theme or overlay behavior through rendered screenshots or
  computed styles, including contrast and clipping.

## Testing

- The package's `npm test` runs vitest. Test the public interface: props in,
  emitted events, rendered output, not internal state.
- Component mount tests need the matching test utility; inspect current
  dependencies before adding one as a scoped change. Composables that use only
  reactivity APIs can be unit-tested directly without it.

## Reference

- <https://vuejs.org/guide/essentials/reactivity-fundamentals.html>
- <https://vuejs.org/guide/best-practices/security.html>
- <https://pinia.vuejs.org/>
- <https://router.vuejs.org/>
