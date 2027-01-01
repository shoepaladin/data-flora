<img src="0c34a821-1778255067090.png" width="400"> 



# data-flora
Collection of fun empirical data projects

## Sites
Start at https://shoepaladin.github.io/data-flora/ and pick a site.

### Seattle Area Dashboard
https://shoepaladin.github.io/data-flora/seattle-schools/

This collects and shows school information used to power GreatSchools.org. It covers most of the public schools in the greater Seattle area and the school years 2017-18 through 2025-26.

### Find Tree Cousins - Animal Kingdom
https://shoepaladin.github.io/data-flora/find-tree-cousins/

List two or three of the 10,000 most viewed animals on Wikipedia and see the smallest groups they share, and which two are the closer relatives. The site's [How matching works](https://shoepaladin.github.io/data-flora/find-tree-cousins/how-it-works.html) page explains the comparison. Its data is fixed and does not refresh.

## Wikipedia data and disclaimer
Find Tree Cousins is built on data from Wikipedia and its sister projects:

| What | Source | Licence |
|------|--------|---------|
| Classification of animals and most group descriptions | English Wikipedia, snapshot of 1 December 2026 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Which animals are most viewed | Wikipedia page views from 2026 | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| Animal names and matching | Wikidata | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| Pictures | Wikimedia Commons | Each picture has its own author and licence, linked from the animal's card |

- Wikipedia is written by volunteers and can be wrong or out of date. Its classification is shown as it is, without corrections, so treat this site as a learning tool and not a scientific authority.
- Some articles missing from the snapshot were read from live Wikipedia on 30 December 2026, and some group names and descriptions were written for this project.
- Saved pictures are resized, and some are cropped.
- This is an independent project. It is not affiliated with or endorsed by Wikipedia or the Wikimedia Foundation.

The [MIT licence](LICENSE) covers the code in this repository. It does not cover the Wikipedia text, data or pictures, which keep their own licences.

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
