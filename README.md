<img src="0c34a821-1778255067090.png" width="400"> 



# data-flora
Collection of fun empirical data projects

## Seattle Area Dashboard
https://shoepaladin.github.io/data-flora/

This collects and shows school information used to power GreatSchools.org. It covers most of the public schools in the greater Seattle area and the school year 2015-16 through 2024-25.




## Licences
The MIT licence covers the code. Text, data and pictures under `find_tree_cousins/` come from Wikipedia, Wikidata and Wikimedia Commons and keep their own licences.

## Site layout
The root page is a picker generated from `sites.json`. Each site is published at
`https://shoepaladin.github.io/data-flora/<slug>/`.

To add a site: put its files in a folder, add an entry to `sites.json` (listing every file
to publish), and preview it:

```bash
python scripts/assemble_site.py
python -m http.server -d _site
```

Use relative links inside a site, and treat a slug as permanent once it is live.
