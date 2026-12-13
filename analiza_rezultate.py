#!/usr/bin/env python3
"""
analiza_rezultate.py - rezultatele simularii RadioSch (WRR), din fisierele .sca

Cum se ruleaza (din folderul proiectului):
    python analiza_rezultate.py                 # foloseste ./results
    python analiza_rezultate.py alt/folder      # alt folder cu .sca

Scriptul grupeaza rularile dupa configuratie si dupa incarcarea retelei (itervar
"load") si scrie in <results>/analiza/<config>/:
    sumar.csv                  tabelul cu toate valorile (separator ';' pentru Excel)
    intarziere_pe_clase.png    lifetime mediu vs incarcare, pentru LP / MP / HP + sistem
    intarziere_pe_useri.png    lifetime mediu vs incarcare, pentru fiecare user
    utilizare_canale.png       utilizarea masurata a canalelor vs incarcarea ceruta
    tabel_validare.png         tabel: incarcare, utilizare, intarzieri, bilant pachete
    verificari.txt             cele trei verificari ale modelului

Scalari folositi (scrisi in finish()):
    Sink       receivedPackets_userI, lifetimeMean_userI
    Scheduler  weight_userI, cycles, channelsPerCycle, allocatedBlocksSum, channelUsage
    Source     generatedPackets, networkLoad
    MyQ        sentToSink, queueRemaining
"""

import csv
import os
import re
import shlex
import sys
from collections import defaultdict

# clasele sunt ordonate (LP < MP < HP), deci folosim o singura nuanta, de la deschis la inchis
NUANTE_CLASE = ["#6aabf1", "#257de0", "#0f4a96"]
CULOARE_SISTEM = "#191919"
CULORI_USERI = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17",
                "#8a5cd1", "#c0392b"]


# ---------------------------------------------------------------- citire .sca
def runuri_din_fisier(cale):
    """Fiecare bloc 'run ...' din fisier devine un dict {attr, itervar, val}."""
    runuri, curent = [], None
    with open(cale, encoding="utf-8", errors="replace") as f:
        for rand in f:
            try:
                c = shlex.split(rand)
            except ValueError:
                c = rand.split()
            if not c:
                continue
            if c[0] == "run":
                curent = {"attr": {}, "itervar": {}, "val": defaultdict(dict)}
                runuri.append(curent)
            elif curent is None:
                continue
            elif c[0] in ("attr", "itervar") and len(c) >= 3:
                curent[c[0]][c[1]] = c[2]
            elif c[0] == "scalar" and len(c) >= 4:
                try:
                    curent["val"][c[2]][c[1]] = float(c[3])   # val[nume][modul]
                except ValueError:
                    pass
    return runuri


def load_run(run):
    if "load" in run["itervar"]:                       # OMNeT++ 6
        return float(run["itervar"]["load"])
    m = re.search(r"\$load=([\d.eE+-]+)", run["attr"].get("iterationvars", ""))
    if m:                                              # OMNeT++ 5
        return float(m.group(1))
    v = list(run["val"].get("networkLoad", {}).values())
    return v[0] if v else None


def total(run, nume):
    return sum(run["val"].get(nume, {}).values())


def valoare(run, nume):
    v = list(run["val"].get(nume, {}).values())
    return v[0] if v else None


def pe_useri(run, prefix):
    rez = {}
    for nume, module in run["val"].items():
        m = re.fullmatch(prefix + r"_user(\d+)", nume)
        if m:
            rez[int(m.group(1))] = next(iter(module.values()))
    return rez


def nume_clase(ponderi):
    """Ponderile distincte -> LP / MP / HP (ca in Sink), altfel W=k."""
    p = sorted(set(ponderi))
    if len(p) == 3:
        return dict(zip(p, ["LP", "MP", "HP"]))
    if len(p) == 2:
        return dict(zip(p, ["LP", "HP"]))
    return {w: f"W={w}" for w in p}


# ---------------------------------------------------------------- calcule
def rezultat_run(run):
    pachete = pe_useri(run, "receivedPackets")
    medii = pe_useri(run, "lifetimeMean")
    if not pachete:
        return None
    ponderi = pe_useri(run, "weight")
    w = {u: int(ponderi.get(u, 1)) for u in pachete}
    clase = nume_clase(w.values())

    def medie_ponderata(useri):
        n = sum(pachete[u] for u in useri if u in medii)
        return (sum(pachete[u] * medii[u] for u in useri if u in medii) / n, n) if n else (None, 0)

    pe_clasa = {}
    for pondere, nume in clase.items():
        pe_clasa[nume] = medie_ponderata([u for u in pachete if w[u] == pondere])
    sistem, livrate = medie_ponderata(list(pachete))

    return {
        "load": load_run(run),
        "pondere": w,
        "clase": [clase[p] for p in sorted(clase)],     # LP, MP, HP
        "clasa_user": {u: clase[w[u]] for u in pachete},
        "delay_sistem": sistem,
        "delay_clasa": {k: v[0] for k, v in pe_clasa.items()},
        "pachete_clasa": {k: v[1] for k, v in pe_clasa.items()},
        "delay_user": medii,
        "livrate": sum(pachete.values()),
        "generate": total(run, "generatedPackets"),
        "ramase": total(run, "queueRemaining"),
        "blocuri": valoare(run, "allocatedBlocksSum"),
        "cicluri": valoare(run, "cycles"),
        "B": valoare(run, "channelsPerCycle"),
        "utilizare": valoare(run, "channelUsage"),
    }


def mediaza(lista):
    """Mai multe repetitii pentru aceeasi incarcare -> media lor."""
    if len(lista) == 1:
        return lista[0]
    r = dict(lista[0])
    r["repetitii"] = len(lista)

    def med(vals):
        vals = [v for v in vals if v is not None]
        return sum(vals) / len(vals) if vals else None

    for k in ("delay_sistem", "livrate", "generate", "ramase", "blocuri", "cicluri", "utilizare"):
        r[k] = med(x[k] for x in lista)
    for k in ("delay_clasa", "pachete_clasa", "delay_user"):
        r[k] = {c: med(x[k].get(c) for x in lista) for c in lista[0][k]}
    return r


def bilant(r):
    """Pachete care lipsesc: generate - livrate - ramase in coada (trebuie sa fie 0)."""
    return r["generate"] - r["livrate"] - r["ramase"]


def ms(x):
    return float("nan") if x is None else x * 1e3


# ---------------------------------------------------------------- iesiri
def tabel_consola(cfg, rez):
    clase = rez[0]["clase"]
    print(f"\n### {cfg}  (useri: {len(rez[0]['pondere'])}, ponderi: "
          + " ".join(str(rez[0]["pondere"][u]) for u in sorted(rez[0]["pondere"])) + ")\n")
    cap = f"{'load':>6} | {'sistem':>9}" + "".join(f" | {c:>9}" for c in clase) + f" | {'pachete':>9}"
    print(cap + "\n" + "-" * len(cap))
    for r in rez:
        print(f"{r['load'] * 100:5.0f}% | {ms(r['delay_sistem']):6.3f} ms"
              + "".join(f" | {ms(r['delay_clasa'][c]):6.3f} ms" for c in clase)
              + f" | {r['livrate']:9.0f}")
    print("\nPachete pe clase:")
    for r in rez:
        print(f"  {r['load'] * 100:3.0f}%: " + ", ".join(f"{c} {r['pachete_clasa'][c]:.0f}" for c in clase))


def scrie_csv(cale, rez):
    clase = rez[0]["clase"]
    useri = sorted(rez[0]["pondere"])
    with open(cale, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["load_%", "utilizare_%", "sistem_ms"] + [f"{c}_ms" for c in clase]
                   + [f"user{u}_ms" for u in useri]
                   + ["generate", "livrate", "ramase_coada", "blocuri_alocate", "lipsa"])
        for r in rez:
            u = "" if r["utilizare"] is None else f"{r['utilizare'] * 100:.2f}"
            w.writerow([f"{r['load'] * 100:.0f}", u, f"{ms(r['delay_sistem']):.4f}"]
                       + [f"{ms(r['delay_clasa'][c]):.4f}" for c in clase]
                       + [f"{ms(r['delay_user'].get(x)):.4f}" for x in useri]
                       + [f"{r['generate']:.0f}", f"{r['livrate']:.0f}", f"{r['ramase']:.0f}",
                          "" if r["blocuri"] is None else f"{r['blocuri']:.0f}", f"{bilant(r):.0f}"])


def aranjeaza(ax, titlu, ylabel):
    ax.set_title(titlu, loc="left", fontsize=12)
    ax.set_xlabel("Încărcarea rețelei (%)")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color="#e5e5e5")
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def desene(folder, cfg, rez):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    x = [r["load"] * 100 for r in rez]
    clase = rez[0]["clase"]
    fisiere = []

    def salveaza(fig, nume):
        p = os.path.join(folder, nume)
        fig.tight_layout()
        fig.savefig(p, dpi=150, bbox_inches="tight")
        plt.close(fig)
        fisiere.append(p)

    # 1) intarzierea pe clase
    fig, ax = plt.subplots(figsize=(8, 5))
    for i, c in enumerate(clase):
        ax.plot(x, [ms(r["delay_clasa"][c]) for r in rez], marker="s", markersize=7, linewidth=2,
                color=NUANTE_CLASE[i % 3] if len(clase) <= 3 else CULORI_USERI[i], label=c)
    ax.plot(x, [ms(r["delay_sistem"]) for r in rez], marker="D", markersize=6, linewidth=1.5,
            linestyle=":", color=CULOARE_SISTEM, label="tot sistemul")
    aranjeaza(ax, f"{cfg} - lifetime mediu pe clase de prioritate", "Lifetime mediu (ms)")
    ax.set_xticks(x)
    ax.legend(frameon=False, loc="upper left")
    salveaza(fig, "intarziere_pe_clase.png")

    # 2) intarzierea fiecarui user
    fig, ax = plt.subplots(figsize=(8, 5))
    for u in sorted(rez[0]["pondere"]):
        ax.plot(x, [ms(r["delay_user"].get(u)) for r in rez], marker="o", markersize=6, linewidth=1.8,
                color=CULORI_USERI[u % len(CULORI_USERI)],
                label=f"user[{u}] {rez[0]['clasa_user'][u]} (W={rez[0]['pondere'][u]})")
    aranjeaza(ax, f"{cfg} - lifetime mediu pe fiecare user", "Lifetime mediu (ms)")
    ax.set_xticks(x)
    ax.legend(frameon=False, ncol=2, fontsize=9)
    salveaza(fig, "intarziere_pe_useri.png")

    # 3) utilizarea canalelor masurata vs incarcarea ceruta
    if all(r["utilizare"] is not None for r in rez):
        fig, ax = plt.subplots(figsize=(6, 5))
        lim = [0, max(100, max(x) + 5)]
        ax.plot(lim, lim, color="#9c9c9c", linewidth=1, linestyle="--", label="ideal (măsurat = cerut)")
        ax.plot(x, [r["utilizare"] * 100 for r in rez], marker="o", markersize=8, linewidth=0,
                color=NUANTE_CLASE[1], label="măsurat")
        aranjeaza(ax, f"{cfg} - utilizarea canalelor", "Utilizare măsurată (%)")
        ax.set_xlim(lim)
        ax.set_ylim(lim)
        ax.legend(frameon=False, loc="upper left")
        salveaza(fig, "utilizare_canale.png")

    # 4) tabel
    cap = (["Load", "Utilizare"] + [f"{c} (ms)" for c in clase] + ["Sistem (ms)",
           "Generate", "Livrate", "Rămase", "Blocuri", "Lipsă"])
    randuri = []
    for r in rez:
        randuri.append([f"{r['load'] * 100:.0f}%",
                        "-" if r["utilizare"] is None else f"{r['utilizare'] * 100:.2f}%"]
                       + [f"{ms(r['delay_clasa'][c]):.3f}" for c in clase]
                       + [f"{ms(r['delay_sistem']):.3f}", f"{r['generate']:.0f}", f"{r['livrate']:.0f}",
                          f"{r['ramase']:.0f}", "-" if r["blocuri"] is None else f"{r['blocuri']:.0f}",
                          f"{bilant(r):.0f}"])
    fig, ax = plt.subplots(figsize=(1.1 * len(cap), 0.42 * len(randuri) + 0.9))
    ax.axis("off")
    t = ax.table(cellText=randuri, colLabels=cap, loc="center", cellLoc="right", colLoc="right")
    t.auto_set_font_size(False)
    t.set_fontsize(9)
    t.scale(1, 1.45)
    for (i, j), cel in t.get_celld().items():
        cel.set_edgecolor("#d0d0d0")
        cel.set_linewidth(0.6)
        if i == 0:
            cel.set_text_props(weight="bold")
            cel.set_facecolor("#dbe9fb")
    ax.set_title(f"{cfg} - rezultate și bilanț", loc="left", fontsize=12)
    salveaza(fig, "tabel_validare.png")
    return fisiere


def verificari(cale, cfg, rez):
    r0 = rez[0]
    clase = r0["clase"]
    useri_pe_clasa = {c: [u for u in sorted(r0["clasa_user"]) if r0["clasa_user"][u] == c] for c in clase}
    t = [f"Verificari pentru configuratia {cfg}", ""]
    t.append("Useri: " + "; ".join(f"{c} = user {', '.join(map(str, us))} (W={r0['pondere'][us[0]]})"
                                  for c, us in useri_pe_clasa.items()))
    if r0["B"] is not None:
        t.append(f"B = {r0['B']:.0f} canale pe ciclu, {r0['cicluri']:.0f} cicluri de scheduling")

    t += ["", "1) Bilantul pachetelor: generate = livrate + ramase in coada"]
    for r in rez:
        b = bilant(r)
        t.append(f"   {r['load'] * 100:3.0f}%: {r['generate']:.0f} = {r['livrate']:.0f} + {r['ramase']:.0f}"
                 + ("   OK" if b == 0 else f"   lipsesc {b:.0f}"))

    t += ["", "2) Blocuri alocate de scheduler = pachete ajunse in sink"]
    for r in rez:
        if r["blocuri"] is None:
            t.append("   (scalarul allocatedBlocksSum lipseste - recompileaza proiectul)")
            break
        d = r["blocuri"] - r["livrate"]
        t.append(f"   {r['load'] * 100:3.0f}%: {r['blocuri']:.0f} blocuri, {r['livrate']:.0f} pachete"
                 + ("   OK" if d == 0 else f"   diferenta {d:+.0f}"))

    t += ["", "3) Utilizarea canalelor fata de incarcarea ceruta"]
    for r in rez:
        if r["utilizare"] is None:
            continue
        dif = round(r["utilizare"] * 100 - r["load"] * 100, 2) + 0.0
        t.append(f"   cerut {r['load'] * 100:3.0f}%  ->  masurat {r['utilizare'] * 100:6.2f}%"
                 f"   ({dif:+.2f} puncte)")

    if len(clase) >= 2:
        lo, hi = clase[0], clase[-1]
        t += ["", f"Efectul ponderilor ({lo} fata de {hi}):"]
        for r in rez:
            a, b = r["delay_clasa"][lo], r["delay_clasa"][hi]
            if a and b:
                t.append(f"   {r['load'] * 100:3.0f}%: {lo} {ms(a):.3f} ms, {hi} {ms(b):.3f} ms"
                         f"  ->  {lo} asteapta de {a / b:.2f} ori mai mult")
    text = "\n".join(t) + "\n"
    with open(cale, "w", encoding="utf-8") as f:
        f.write(text)
    return text


# ---------------------------------------------------------------- main
def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "results"
    if not os.path.isdir(folder):
        sys.exit(f"Folderul '{folder}' nu exista. Da calea catre folderul results al proiectului.")
    sca = sorted(f for f in os.listdir(folder) if f.endswith(".sca"))
    if not sca:
        sys.exit(f"Nu exista fisiere .sca in '{folder}'. Ruleaza intai configuratia cu Cmdenv (Runs = *).")

    grupe = defaultdict(lambda: defaultdict(list))
    for nume in sca:
        for run in runuri_din_fisier(os.path.join(folder, nume)):
            r = rezultat_run(run)
            if r and r["load"] is not None:
                grupe[run["attr"].get("configname", "General")][round(r["load"], 6)].append(r)

    try:
        import matplotlib  # noqa: F401
        cu_grafice = True
    except ImportError:
        cu_grafice = False
        print("matplotlib lipseste (pip install matplotlib): scriu doar CSV-ul si verificarile.")

    print(f"Am citit {len(sca)} fisiere .sca din {os.path.abspath(folder)}")
    for cfg in sorted(grupe):
        rez = [mediaza(grupe[cfg][l]) for l in sorted(grupe[cfg])]
        if len(rez) < 2:
            continue   # ex. Debug: o singura incarcare, nu are rost un grafic
        out = os.path.join(folder, "analiza", cfg)
        os.makedirs(out, exist_ok=True)

        tabel_consola(cfg, rez)
        scrie_csv(os.path.join(out, "sumar.csv"), rez)
        print("\n" + verificari(os.path.join(out, "verificari.txt"), cfg, rez))
        scrise = ["sumar.csv", "verificari.txt"]
        if cu_grafice:
            scrise += [os.path.basename(p) for p in desene(out, cfg, rez)]
        print(f"Fisiere scrise in {os.path.abspath(out)}:")
        for s in scrise:
            print("   " + s)
    print("\nGata.")


if __name__ == "__main__":
    main()
