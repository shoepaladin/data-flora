# How related are they?

A web page that compares two or three of the 10,000 most viewed animals on Wikipedia. It shows the smallest group they all share, which two are the closer relatives, and where each line splits off. The tree is Wikipedia's own classification, unchanged.

- **Run it:** `python3 -m http.server 8000 -d docs`, then open http://localhost:8000. Opening `docs/index.html` by double-click will not work, because browsers block a page on disk from reading its data file.
- **Host it, rebuild it, change it:** see [HANDOFF.md](HANDOFF.md).

Classification and descriptions: Wikipedia, CC BY-SA 4.0. Pictures: Wikimedia Commons, each under its own licence.
