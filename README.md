# CapCode
CapCode is a small desktop utility coded in Python, to help with simple text formatting and other simple day to day tasks.


## Web app

`docs/` holds a version that runs in any modern browser and can be added to an iPhone's Home Screen. It has no build step and works offline after the first visit. Text and files stay on the device.

| Desktop tool | Web app |
| --- | --- |
| ALL CAPS, remove quotes, +21 days, drawing table, clear | Same, with Undo |
| Spell check | Same word list plus Australian spellings; you choose which corrections to apply |
| File list from a directory | Choose a folder or files |
| Rename DWGs to match PDFs | Renames in place in Chrome and Edge on a computer; elsewhere gives a ZIP of renamed copies |
| QR code, calendar | Same |
| Screen colour picker | Picks from the screen in Chrome and Edge on a computer; from a photo or screenshot elsewhere |
| YouTube download | Not included: a web page can't fetch YouTube video |

Run it locally with `python -m http.server -d docs`, then open http://localhost:8000. Run the tests with `node --test tests/*.test.js`.

To host it on GitHub Pages: Settings > Pages > Deploy from a branch > `main`, `/docs`. On the iPhone, open the page in Safari, then Share > Add to Home Screen.
