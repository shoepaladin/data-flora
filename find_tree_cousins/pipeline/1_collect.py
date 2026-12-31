"""Step 1. Every animal group or species on Wikidata with an English Wikipedia article and at least MIN language editions.
Large branches time out (about 60 seconds), so a branch that fails is split into its children. Resumable. Takes about an hour.
Output: data/candidates.json.gz  {wikidata id: {a: article, n: scientific name, r: rank id, i: picture, s: language editions}}"""
import json, time, sys
from common import *
MIN = 6
TAIL = ("wikibase:sitelinks ?n. %s ?a schema:about ?t; schema:isPartOf <https://en.wikipedia.org/>. "
        "OPTIONAL{?t wdt:P105 ?r} OPTIONAL{?t wdt:P225 ?tn} OPTIONAL{?t wdt:P18 ?i}")
HEAD = "SELECT ?t ?n ?a ?r ?tn ?i WHERE { "
BRANCHES = """Aves Mammalia Reptilia Amphibia Actinopterygii Chondrichthyes Mollusca Arachnida Lepidoptera Hymenoptera Coleoptera Diptera Pterosauria
Trichoptera Siphonaptera Mecoptera Neuroptera Strepsiptera Megaloptera Raphidioptera Hemiptera Odonata Orthoptera Blattodea Mantodea Phasmatodea Dermaptera
Ephemeroptera Plecoptera Psocodea Thysanoptera Zygentoma Archaeognatha Collembola Malacostraca Branchiopoda Copepoda Cirripedia Ostracoda Xiphosura Eurypterida
Pycnogonida Chilopoda Diplopoda Trilobita Echinodermata Cnidaria Porifera Ctenophora Annelida Platyhelminthes Nematoda Nematomorpha Rotifera Tardigrada
Onychophora Brachiopoda Bryozoa Nemertea Chaetognatha Hemichordata Placozoa Acanthocephala Phoronida Priapulida Kinorhyncha Loricifera Gastrotricha
Entoprocta Cycliophora Gnathostomulida Micrognathozoa Xenacoelomorpha Orthonectida Tunicata Cephalochordata Agnatha Petromyzontiformes Myxini Placodermi
Dipnoi Coelacanthiformes Acanthodii Insecta Chordata Arthropoda""".split()
# tame animals and people often have a Wikidata item outside the species tree
TAME = """Dog Cat Cattle Horse Pig Goat Sheep Donkey Chicken Human Water_buffalo Llama Alpaca Dromedary Bactrian_camel Domestic_duck Domestic_goose
Domestic_rabbit Domestic_turkey Guinea_pig Ferret Goldfish Yak Zebu Budgerigar Cockatiel Domestic_pigeon Fancy_rat Guppy Siamese_fighting_fish Bombyx_mori
Western_honey_bee Reindeer Golden_hamster Domestic_canary Gayal Dingo""".split()
R, DONE = {}, {}
if (WORK / "collect.json").exists(): R, DONE = json.load(open(WORK / "collect.json"))
def keep(rows):
    for b in rows:
        g = lambda k: b.get(k, {}).get("value", "")
        R[g("t").split("/")[-1]] = {"s": int(g("n")), "a": g("a").split("/wiki/")[-1], "r": g("r").split("/")[-1], "n": g("tn") or None, "i": g("i").split("/")[-1]}
def go(q, name, depth=0):
    if q in DONE: return
    try: rows = sparql(HEAD + "?t wdt:P171* wd:%s; " % q + TAIL % ("FILTER(?n>=%d)" % MIN) + " }")
    except Exception as e:
        if depth > 8: print("  gave up on", name); DONE[q] = "lost"; return
        try: kids = sparql("SELECT DISTINCT ?c ?l WHERE { ?c wdt:P171 wd:%s. OPTIONAL{?c wdt:P225 ?l} }" % q)
        except Exception: print("  gave up on", name); DONE[q] = "lost"; return
        for c in kids: go(c["c"]["value"].split("/")[-1], c.get("l", {}).get("value", "?"), depth + 1)
        DONE[q] = "split"; return
    keep(rows); DONE[q] = len(rows)
    if depth < 2 or len(rows) > 50: print(name, len(rows), "total", len(R), flush=True); json.dump([R, DONE], open(WORK / "collect.json", "w"))
    time.sleep(1)
if __name__ == "__main__":
    for b in sys.argv[1:] or BRANCHES:
        ids = sparql('SELECT ?o WHERE { ?o wdt:P225 "%s"; wikibase:sitelinks ?n } ORDER BY DESC(?n) LIMIT 1' % b)
        if ids: go(ids[0]["o"]["value"].split("/")[-1], b)
        else: print("not found", b)
    keep(sparql(HEAD + "VALUES ?a { %s } ?t " % " ".join("<https://en.wikipedia.org/wiki/%s>" % x for x in TAME) + TAIL % "" + " }"))
    if len(sys.argv) > 1: print("test run, nothing saved:", len(R))
    else: save(DATA / "candidates.json.gz", R); print("saved", len(R))
