# Handoff guide

This folder holds everything needed to run, host, rebuild and change the animal comparison page. It now lives in the `data-flora` repository, which publishes `docs/` through the root `sites.json` and GitHub Actions.

## 1. Start here

| I want to | Do this |
| --- | --- |
| See the page | `python3 -m http.server 8000 -d docs`, then open http://localhost:8000 |
| Move it to another Claude Code session | Unzip, open the folder in Claude Code, and say "Read HANDOFF.md, then run the page and the tests" |
| Put it in a GitHub repository | Section 3 |
| Refresh the animals or the tree | Section 5 |

The page is plain HTML, CSS and JavaScript. It has no build step, server code, keys or accounts.

## 2. What is in the folder

| Path | What it is |
| --- | --- |
| `docs/` | The latest build. This is the whole website. |
| `docs/index.html` | The page: layout, style and logic in one file |
| `docs/how-it-works.html` | Plain-language explanation of how closeness is decided |
| `docs/preview.png` | Picture shown when the site's link is shared |
| `docs/data.json` | The 10,000 animals and the groups they belong to (about 1.5 MB, 0.6 MB compressed) |
| `docs/sheets/` | Pictures saved with the page, 25 to a sheet, and `index.json` with authors and licences |
| `data/animals-10000.csv` | The ranked list with views and full lineage, for opening in a spreadsheet |
| `data/left-out.csv` | Popular pages that were skipped, with the reason |
| `data/check-these.csv` | Animals whose name differs between Wikipedia and Wikidata |
| `data/*.json.gz` | Saved inputs, so the page can be rebuilt without downloading anything |
| `data/group-notes.json` | Plain names and one-line descriptions we wrote for well-known groups |
| `data/intros.json` | Wikipedia's opening sentences for other groups |
| `data/chosen-pictures.json` | Which saved picture belongs to which animal or group |
| `pipeline/` | The seven steps that made the data |
| `tests/check.js` | Browser test |
| `CLAUDE.md` | Standing rules that Claude Code reads by itself |

## 3. Hosting on GitHub

**Inside `data-flora`, do not follow the steps below.** Publishing from `/docs` would replace the whole multi-site deployment. Edit `docs/`, list new files in the root `sites.json`, and merge to `main`.

1. Create an empty repository on GitHub.
2. In this folder:

   ```bash
   git init -b main
   git add .
   git commit -m "Animal comparison page"
   git remote add origin https://github.com/YOUR-NAME/YOUR-REPO.git
   git push -u origin main
   ```

3. Check the page locally before making it public.
4. To publish: repository **Settings > Pages > Deploy from a branch**, then branch `main` and folder `/docs`. The address is `https://YOUR-NAME.github.io/YOUR-REPO/`.

GitHub Pages needs a public repository on free plans. Any other static host works too: upload the contents of `docs/`. No file is close to GitHub's 100 MB limit.

A comparison can be shared by its address, for example `#Lion&Wolf` or `#Lion&Wolf&Human` at the end. It takes two or three animals.

### What the page loads from elsewhere

- `upload.wikimedia.org` and `commons.wikimedia.org`: pictures that are not saved in `docs/sheets/`
- `fonts.googleapis.com` and `fonts.gstatic.com`: two typefaces, with a system font as fallback

If pictures are blocked, the page shows the saved ones and a letter tile for the rest. This is what happens in the Claude preview.

## 4. How it works

### The rule that matters most

**Wikipedia is the source of truth.** Behind each animal's fact box, Wikipedia keeps one small page per group that names its parent. We follow those pages upward until we reach Animalia. Nothing is moved or corrected.

An earlier version with 307 species moved five groups where Wikipedia looked wrong. The owner decided against that on 30 December 2026, and all five were undone. Two results of this choice:

- The red-eyed tree frog and the poison dart frogs hang directly from "frogs", so a cane toad is shown closer to a common frog than to either of them.
- Pythons sit outside the group that holds boas and cobras, so a boa is shown closer to a cobra than to a python.

If one of these looks wrong, the fix belongs on Wikipedia. It then arrives here at the next refresh.

### Which animals are in

1. Start with every animal on Wikidata that has an English Wikipedia article and versions in at least 6 languages: 207,822 pages.
2. Count human views of each article in February, May, August and November 2026. Take the median of the four months, which is the average of the middle two. One viral month therefore cannot push an animal up. A moth page with 94,694 views in one month and about 10 in the others drops out.
3. Keep species, subspecies and tame forms. Keep a genus only if no species inside it is viewed more, as with the giraffe and most dinosaurs.
   Hybrids, everyday names and other pages with an unusual rank on Wikidata are also kept. Wikipedia's fact box then decides whether they have a place.
4. Leave out broad groups such as "Penguin" or "Shark". They are branches of the tree, and searching for one lists its members.
5. Walk down the ranking until 10,000 animals have a complete lineage. The last one has about 419 views a month.

### Where each animal attaches

Every fact box that names a place is followed, whatever type of box it is:

- **Ordinary boxes** name a species or a genus.
- **"Paraphyletic group" boxes** cover everyday names. Manta ray goes in the genus *Mobula*, and mink goes in the subfamily Mustelinae. When one pick is on the other's list, as with the reef manta ray, the page says so.
- **Hybrid boxes** name a genus, so the mule sits in *Equus*. Wikipedia does not say it is closer to the horse or the donkey, so the page does not either.
- **Population boxes** name a species. The Siberian tiger sits inside *Panthera tigris*, with the other tigers.

If Wikipedia names no place, the animal is left out. We never choose one ourselves.

### Who is closer

Any two animals share a chain of groups from Animalia downward. The deepest group they share decides closeness. If dolphin and hippo share a smaller group than dolphin and cow, and that smaller group sits inside the larger one, the hippo is closer.

The number of steps between animals is never used. Mammals and dinosaurs have been divided into many more named groups than worms, so counting steps would only measure how much each branch has been studied.

With three animals, each pair is compared this way. The pair with the deepest shared group is drawn together and the third splits off earlier. If no smaller group holds just two of them, the page says Wikipedia's tree does not tell, as with the dog, wolf and coyote. That means unknown, not equally related.

The page shows only this relationship: the shared groups and the line from them to each animal. Earlier versions also listed the closest other animals. The owner asked for that section to be removed on 30 December 2026.

### What is shown

The reader builds a list of up to three animals, and the tree changes only when Compare is pressed. Three is the maximum for now: the owner put off longer lists on 1 January 2027.

Each animal is one coloured strand. Strands run side by side while the animals share a group. Strand length, and left or right, mean nothing. Notes under the tree cover hybrids, everyday names, extinct animals, and animals that Wikipedia hangs straight from a much larger group.

Only the seven main ranks appear, plus the shared groups. In-between groups still decide closeness. Where a rank repeats, the one nearest the animal is used, so a hawk's class is Aves although Wikipedia places birds inside Reptilia. If Wikipedia gives no order or family, the page says so.

## 5. Refreshing the data

Needs Python 3.10 or later, `curl` and `lbzip2`, plus about 15 GB of free disk. All sources are public and need no key. Use Linux, or macOS with the same tools installed.

Wikimedia asks automated tools to say how to reach their owner. Set this first, with an address you are happy to share:

```bash
export WIKI_CONTACT="https://github.com/YOUR-NAME"
cd pipeline
```

| Step | Command | Time here | Makes |
| --- | --- | --- | --- |
| 1. Find the animals | `python3 1_collect.py` | about 1 hour | `candidates.json.gz` |
| 2. Get page views | `bash 2_views.sh 202602 202605 202608 202611` | about 45 minutes | working files |
| 3. Rank them | `python3 3_rank.py` | 1 minute | `shortlist.json.gz` |
| 4. Read Wikipedia's snapshot | `bash 4_snapshot.sh 20261201` | about 75 minutes | `taxonomy.json.gz`, `boxes.json.gz` |
| 5. Build the page's data | `python3 5_build.py` | seconds | `docs/data.json` and the CSV files |
| 6. Group descriptions (optional) | `python3 6_intros.py 1200` | about 20 minutes | `intros.json` |
| 7. Save more pictures (optional) | `pip install pillow`, then `python3 7_pictures.py 1000` | see below | `docs/sheets/` |

- After step 6 or 7, run step 5 again.
- To change wording or display rules only, run step 5 alone. It uses the saved files.
- Steps 1, 2, 4, 6 and 7 can be stopped and run again. They continue where they left off.
- Working files go in `work/`, which git ignores. Set `WORK` to put them elsewhere.
- Step 4 ends by running `4b_missing.py`, which reads any shortlisted article the snapshot did not hold.
- For a new snapshot, look up the latest date at https://dumps.wikimedia.org/enwiki/. Then change the `snapshot` date near the end of `5_build.py`, and the months named in `docs/how-it-works.html`.
- In a Claude Code cloud session, allow these hosts: `en.wikipedia.org`, `query.wikidata.org`, `dumps.wikimedia.org`, `commons.wikimedia.org`, `upload.wikimedia.org`.

### Pictures

The page saves few pictures because Wikimedia limits downloads. We got one to four a minute, so all 10,000 could take several days. On a normal website, the reader's browser fetches the rest from Wikimedia directly.

## 6. Testing

```bash
npm install
CHROME=/usr/bin/google-chrome node tests/check.js 300 screenshots
```

The test opens the page in Chrome and picks random sets of three. For each set it works out the closest two and both shared groups again from the full lineages in the CSV, which the page does not use. It then removes one animal and checks the remaining two, including how many animals are further away. It also checks that nothing is too wide for a phone, and that the list, the × buttons and Compare behave. Set `OFFLINE=1` where Wikimedia is blocked.

## 7. Known limits

- **Animals only.** Plants and fungi from the 307-species version are not included. To add them, collect those branches in step 1 and change `ROOT_GROUP` in step 5.
- **About 4% may be missing.** Popular animals with articles in fewer than 6 languages were not collected. The 4% is an estimate from how the counts fall off near that limit. Lower `MIN` in step 1 to include them.
- **47 popular pages are still out because Wikipedia gives no usable place for them.** Most have no fact box, such as Denisovan, koi and hake. Others are about a breed, one fossil or a legend. A few are broad groups, or a smaller group whose best-known species is already in. `data/left-out.csv` lists every one with its reason, plus pages that only redirect elsewhere.
- **The list and the tree have slightly different dates.** 35 articles were not in the 1 December snapshot under the title we had, so their fact boxes were read from live Wikipedia on 30 December 2026.
- **111 animals have no picture** on Wikidata or in their fact box. Their tiles show a letter.
- **Pictures are unchecked.** A few come from a fact box and may not be on Commons, so they fall back to a letter.
- **Loading pictures straight from Wikimedia was only partly tested.** The addresses are correct, but the machine that built this was limited after a few downloads. Look at this first when you run the page on your own computer.
- **Extinct labels** come from fact boxes and may miss some animals.
- **Steps 1, 2 and 4 were tidied after the real run.** The tidied versions of steps 1 and 4 were tried on small samples. Step 2 was only checked for errors in its syntax.

## 8. Credits and licences

- Classification, views and descriptions: English Wikipedia and Wikidata. Wikipedia text is CC BY-SA 4.0, so keep the credit on the page and share changes to that text under the same licence. Wikidata is public domain (CC0).
- Pictures: Wikimedia Commons. Each has its own licence and author, linked from the animal's card.
- The code falls under the repository's MIT licence. The licence does not cover the Wikipedia text, the data or the pictures.

## 9. Ideas not built yet

- "Who's closer?", a quiz that shows three animals and asks which two are closer
- "Surprising cousins", a list of pairs that are closer than most people expect, such as the hippo and the whale
