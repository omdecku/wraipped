# Reproducing the screenshots

The [capture script](../scripts/demo_browser.cjs) renders the fictional story
itself. It accepts no private input path. It launches an isolated, offline
Chrome session with English controls, reduced motion and a light browser
preference. The player retains its own dark artwork. The script captures each
screen at 2× and adds rounded corners and a transparent shadow before
encoding WebP.

Run from the repository root with Python 3.11+, desktop Chrome, Node.js and the
`playwright` module available to Node. The browser check was exercised with
Node.js 24 and Playwright 1.62.1. These developer tools are not needed to
render an issue. Set `PYTHON` to an interpreter path if it isn't called `python`.

```bash
node scripts/demo_browser.cjs
node scripts/demo_browser.cjs --shots
```

The first command tests the chart, a disclosure, six real PNG downloads and
the compact share layout. It does not open a social composer or use the system
clipboard. The second runs the same checks and replaces the four WebP files in
`docs/images/`. With Make, use `make shots`. Inspect the results before
committing them. Font rasterization may vary by platform.

For additional motion and layout tests, first [render the demo](../README.md#try-the-demo),
then run:

```bash
node tests/card_layouts.cjs build/WRAIPPED.html
```

The layout test covers four viewport sizes, two motion preferences, backward
navigation and the no-JavaScript fallback.
