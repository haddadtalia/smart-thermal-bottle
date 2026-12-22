"""Prints the results table and saves the figures to ../images."""
from dataclasses import replace
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import thermal_model as tm

IMG = Path(__file__).resolve().parent.parent / "images"
NAVY, TEAL, GREY, COPPER = "#16243B", "#0E9F9A", "#8A94A6", "#B87333"
plt.rcParams.update({"axes.grid": True, "grid.color": "#E3E7EE", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlelocation": "left", "axes.titleweight": "bold"})
minutes = lambda run: run[0][-1] / 60

base = tm.Dock()
good = replace(base, ua_port=5.1)

# --- Gen-1 check -----------------------------------------------------------
energy = tm.C_DRINK * 17
q_max = 57.0                                           # W per module, datasheet at 50 C
gen1 = replace(base, modules=2, current=6.0)
print(f"Heat to remove, 25 -> 8 C      {energy / 1e3:.1f} kJ")
print(f"Gen-1 needs for 5.5 min        {energy / 330:.0f} W")
print(f"Two modules, absolute maximum  {2 * q_max:.0f} W")
print(f"Two modules in the Rev B dock  {minutes(tm.chill(gen1)):.0f} min\n")

# --- Rev B -----------------------------------------------------------------
c1, c2, h, hl = tm.chill(base), tm.chill(good), tm.heat(base), tm.heat(base, leak=True)
print(f"Chill 25 -> 8 C                {minutes(c2):.1f} to {minutes(c1):.1f} min")
print(f"  with a 0.10 K/W heatsink     {minutes(tm.chill(replace(base, r_sink=0.10))):.1f} min")
print(f"  with a 0.20 K/W heatsink     {minutes(tm.chill(replace(base, r_sink=0.20))):.1f} min")
print(f"Heat 25 -> 55 C                {minutes(h):.1f} min")
print(f"  Peltier back-leak ignored    {minutes(hl):.1f} min")
print(f"Undocked 55 -> 45 C            {minutes(tm.undocked()) / 60:.1f} h")
print(f"Undocked 8 -> 15 C             {minutes(tm.undocked(start=8, target=15)) / 60:.1f} h")
tp, ts, i = tm.chill_state(base, 25.0)
q = base.ua_port * (25 - tp)
p = 8 * base.tec.power(i, tp, ts)
print(f"Start of chill                 {q:.0f} W pumped, {p:.0f} W electrical, COP {q / p:.2f}")

fig, ax = plt.subplots(1, 2, figsize=(10, 3.9), layout="constrained")
ax[0].plot(c1[0] / 60, c1[1], color=NAVY, lw=2, label="port 4.1 W/K")
ax[0].plot(c2[0] / 60, c2[1], color=TEAL, lw=2, label="port 5.1 W/K")
ax[0].set(title="Chilling, 25 → 8 °C", xlabel="minutes", ylabel="drink temperature [°C]")
ax[1].plot(h[0] / 60, h[1], color=COPPER, lw=2, label="back-leak cancelled")
ax[1].plot(hl[0] / 60, hl[1], color=GREY, lw=2, ls="--", label="back-leak not handled")
ax[1].set(title="Heating, 25 → 55 °C", xlabel="minutes")
for a in ax:
    a.legend(frameon=False)
    a.set_xlim(left=0)
fig.savefig(IMG / "heat-and-chill.png", dpi=170)

fig, ax = plt.subplots(figsize=(8.5, 4), layout="constrained")
ua = np.linspace(1.5, 8, 27)
for rs, c in ((0.05, TEAL), (0.10, NAVY), (0.20, GREY)):
    ax.plot(ua, [minutes(tm.chill(replace(base, ua_port=u, r_sink=rs), dt=5)) for u in ua],
            color=c, lw=2, label=f"heatsink {rs:.2f} K/W")
ax.axvspan(4.1, 5.1, color=TEAL, alpha=0.12, lw=0)
ax.text(4.6, 0.97, "design\nrange", ha="center", va="top", color=TEAL, transform=ax.get_xaxis_transform())
ax.set(title="Chill time vs port conductance and heatsink", ylim=(0, None),
       xlabel="port conductance [W/K]", ylabel="minutes, 25 → 8 °C")
ax.legend(frameon=False)
fig.savefig(IMG / "chill-sensitivity.png", dpi=170)
