"""Write the manuscript's plot coordinates and certify the displayed selections."""
import csv
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(study):
    with (HERE / f"paper_{study}_check.tsv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def figure_data():
    commands = []
    def add(key, pairs):
        values = " ".join(f"({x},{float(y):.9f})" for x, y in pairs)
        commands.append(chr(92) + "def" + chr(92) + key + "{" + values + "}")
    masks = rows("probe")
    add("maskPlot", [(i, F(masks[m]["TV"])) for i,m in enumerate([12,10,9,3,15])])
    scores = {(r["metric"], F(r["shift_weight"])): F(r["rounded_value"])
              for r in rows("forecast") if r["interface"] == "all_scores" and r["metric"].startswith("brier_")}
    for label, key in [("independent", "indPlot"), ("availability", "avPlot")]:
        add(key, [(25*i, 1000*(scores["brier_"+label,F(i,4)]-scores["brier_complete",F(i,4)]))
                  for i in range(5)])
    for name,key in [("paths","pathPlot"),("groups","classPlot")]:
        add(key, [(r["n"], F(r["TV_"+name])) for r in rows("bridge") if r["width"]=="4"])
    grid = rows("clock")
    example = [r for r in grid if (r["detection"],r["clutter"],r["origin_cap"])==("1/4","low","16")]
    for col,key in [("joint_tv","jointPlot"),("pair_error","eventPlot")]:
        add(key, [(i, F(r[col])) for i,r in enumerate(example)])
    rises = [sum(F(b[k])>F(a[k]) for a,b in zip(grid,grid[1:]) if b["beam_width"]!="1")
             for k in ("early_error","pair_error")]
    if rises != [5,4] or len(grid)!=135 or len(masks)!=16:
        raise ValueError("unexpected grid")
    return "\n".join(commands)+"\n"


if __name__ == "__main__":
    print(figure_data(), end="")
