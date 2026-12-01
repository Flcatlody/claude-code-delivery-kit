# Isolated frontend layout checks

A component-test harness checks behavior but has no layout engine. For geometry,
contrast or clipping changes, render the actual component in an owned worktree
with its real framework, state store, router, component library and application
styles. Use an available browser automation tool; a review fixture needs no new
runtime dependency. Keep screenshots, measurements and fixture data in private
scratch.

- Serve only on loopback. Intercept API HTTP requests and WebSocket upgrades
  before mounting; the dev server's normal proxy can otherwise reach a live API.
  Give fixtures synthetic identities and data, never production tokens.
- A temporary HTML entry can use the worktree's normal bundler configuration.
  Mount the real component and the plugins it needs. Seed data only for layout
  fixtures; exercise changed keyboard and actions through DOM events, and
  distinguish layout seeding from evidence that a real connection works.
- Set each page viewport explicitly, including after a debugger reattachment.
  Record `innerWidth`/`innerHeight` with bounding boxes: a screenshot's full-page
  size can differ from the viewport used by `vh` units or a canvas.
- Cover the affected narrow width and both themes and languages where relevant.
  Compare controls with their actual containing block, not only the page width;
  check hidden overflow, popup edges and accessible names as well as screenshots.
- Remove only the temporary entries you created before the final tracked-tree
  lint and build checks. Close your own browser and stop only the server process
  you started. Fixture results supplement focused regressions and exact-candidate
  native CI; they do not establish deployment or endpoint compatibility.
