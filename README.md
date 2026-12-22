# Smart Thermal Bottle: Design Study

![Python](https://img.shields.io/badge/Python-thermal%20simulation-3776AB?logo=python&logoColor=white)
![Topic](https://img.shields.io/badge/Topic-Thermoelectric%20heating%20%26%20cooling-0E9F9A)
![Status](https://img.shields.io/badge/Status-concept%2C%20not%20built-orange)

Concept and thermal model of an **850 ml bottle that heats or chills a drink to a set temperature** on a dock. My first design failed a basic physics check, so I redesigned it around the real limits of its parts. This repository covers both versions and the simulation behind the second.

<p align="center">
  <img src="images/architecture.png" alt="Passive vacuum bottle with a thermal port, sitting on a dock with heaters, Peltier modules and a heatsink" width="640">
</p>

## Why the first design failed

Gen-1 put the heater, battery and electronics in the bottle and claimed to chill 25 → 8 °C in 5–6 minutes with two TEC1-12706 Peltier modules.

| Check | Value |
|---|---|
| Heat to remove from 850 ml | 60.5 kJ |
| Cooling power needed for 5.5 min | **183 W** |
| Datasheet maximum of two modules, with no temperature difference | **114 W** |

The claim was impossible even in ideal conditions. The heater and wiring also had to cross the vacuum wall, which would have ruined the insulation.

## The redesign

**Passive bottle, smart dock.** Everything powered moves into the dock. The bottle keeps its vacuum and has one copper thermal port in the base, where heat goes in or out. The drink is stirred so it stays at one temperature.

| | Gen-1 | Rev B |
|---|---|---|
| Electronics in the bottle | Heater, battery, controller | None |
| Cooling | 2 modules near full current | 8 modules at up to 3 A |
| Vacuum insulation | Broken by heater and wiring | One controlled opening |
| Chill 25 → 8 °C | 5–6 min (claimed) | **15–18 min** (simulated) |
| Heat 25 → 55 °C | 7 min (claimed) | **10 min** (simulated) |

Off the dock, the model gives about 4 h for 55 → 45 °C and 5 h for 8 → 15 °C in a 25 °C room.

![Simulated heating and chilling curves](images/heat-and-chill.png)

## What the simulation showed

1. **The port sets the chill time.** Within the design range, going from 4.1 to 5.1 W/K saves about 3 minutes. Even the two Gen-1 modules would take about 20 minutes on this port, so adding modules is not the way to go faster.
2. **The heatsink has a cliff.** Going from 0.05 to 0.10 K/W costs under 2 minutes. At 0.20 K/W the chill time jumps to 43 minutes.
3. **The Peltier modules fight the heater.** When idle they conduct heat straight to the heatsink. If nothing stops this, heating takes 29 minutes instead of 10. The dock has to cancel the leak with a small reverse current or a thermal break.

![Chill time against port conductance for three heatsinks](images/chill-sensitivity.png)

## The model

The drink is one stirred thermal mass. At each time step the model solves the energy balance of the cold plate and heatsink, using the standard Peltier equation:

```
Q_cold = α·I·T_cold − ½·I²·R − K·(T_hot − T_cold)
```

α, R and K come from the [TEC1-12706 datasheet](https://digsys.upc.edu/csd/DEE/chamber/TEC1-12706.pdf). The controller picks the current that cools best, up to 3 A, and keeps the plate above 1 °C so the drink does not freeze at the port.

```bash
cd simulation
pip install -r requirements.txt
python run_study.py     # prints the results and redraws the plots (about 20 s)
pytest                  # checks the model against the datasheet and exact solutions
```

## Limitations

- **Nothing has been built or measured.** The port conductance (4.1–5.1 W/K), heatsink rating and heat loss (0.1 W/K) are design estimates, and the results depend on them.
- The Peltier model reads about 13 % above the datasheet's maximum cooling power, so chill times are slightly optimistic.
- The 10-minute heating time assumes the back-leak is fully cancelled, and leaves out the power needed to do it.

**First thing to test:** the port conductance, with a copper port in a steel cup, a stirrer and an ice bath. It is the number that matters most and the one I am least sure of.

---

**Talia Haddad** · [@haddadtalia](https://github.com/haddadtalia)

© 2026 Talia Haddad. All rights reserved.
