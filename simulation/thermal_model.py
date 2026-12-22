"""Lumped thermal model of an 850 ml bottle on a heating / chilling dock.

The stirred drink is one thermal mass. Dock parts store far less heat than the
drink, so they are treated as quasi-steady and solved at every time step.
Temperatures are in deg C, times in seconds.
"""
from dataclasses import dataclass
import numpy as np

KELVIN = 273.15
C_DRINK = 0.85 * 4186.0        # J/K, 850 ml of water


@dataclass(frozen=True)
class Peltier:
    """TEC1-12706, parameters derived from datasheet values at Th = 50 C."""
    i_max: float = 6.4
    v_max: float = 16.4
    dt_max: float = 75.0
    t_hot: float = 50.0 + KELVIN

    @property
    def alpha(self):           # Seebeck coefficient, V/K
        return self.v_max / self.t_hot

    @property
    def r(self):               # electrical resistance, ohm
        return self.v_max * (self.t_hot - self.dt_max) / (self.i_max * self.t_hot)

    @property
    def k(self):               # thermal conductance, W/K
        return self.v_max * self.i_max * (self.t_hot - self.dt_max) / (2 * self.t_hot * self.dt_max)

    def pumped(self, i, t_cold, t_hot):
        return self.alpha * i * (t_cold + KELVIN) - i**2 * self.r / 2 - self.k * (t_hot - t_cold)

    def power(self, i, t_cold, t_hot):
        return self.alpha * i * (t_hot - t_cold) + i**2 * self.r


@dataclass(frozen=True)
class Dock:
    ua_port: float = 4.1       # drink-to-plate conductance, W/K (design estimate 4.1-5.1)
    r_sink: float = 0.05       # heatsink to air, K/W (design target)
    modules: int = 8
    current: float = 3.0       # A per module
    plate_min: float = 1.0     # avoid freezing at the port
    heater: float = 180.0      # W delivered (200 W at 90 %)
    plate_max: float = 90.0
    ua_loss: float = 0.1       # drink to room, W/K
    ambient: float = 25.0
    tec: Peltier = Peltier()


def _plate_and_sink(d, t_drink, i):
    """Energy balance at the cold plate and at the heatsink."""
    a, r, k, n = d.tec.alpha, d.tec.r, d.tec.k, d.modules
    m = [[d.ua_port + n * (a * i + k), -n * k],
         [n * k, n * a * i - n * k - 1 / d.r_sink]]
    b = [d.ua_port * t_drink - n * (a * i * KELVIN - i**2 * r / 2),
         -d.ambient / d.r_sink - n * (a * i * KELVIN + i**2 * r / 2)]
    return np.linalg.solve(m, b)


def chill_state(d, t_drink):
    """Plate and heatsink temperature and module current at one drink temperature.

    The controller uses the current that gives the coldest plate, up to the
    design current, then backs off if the plate would drop below its limit.
    """
    options = np.linspace(0.0, d.current, 31)
    i = min(options, key=lambda x: _plate_and_sink(d, t_drink, x)[0])
    t_plate, t_sink = _plate_and_sink(d, t_drink, i)
    if t_plate < d.plate_min:
        lo, hi = 0.0, i
        for _ in range(30):
            i = (lo + hi) / 2
            t_plate, t_sink = _plate_and_sink(d, t_drink, i)
            lo, hi = (lo, i) if t_plate < d.plate_min else (i, hi)
    return t_plate, t_sink, i


def heat_flow(d, t_drink, leak=False):
    """Heat into the drink while heating. leak=True: idle Peltiers conduct to the sink."""
    g = 1 / (1 / (d.modules * d.tec.k) + d.r_sink) if leak else 0.0
    t_plate = (d.heater + g * d.ambient + d.ua_port * t_drink) / (g + d.ua_port)
    return d.ua_port * (min(t_plate, d.plate_max) - t_drink)


def _run(flow, d, start, target, dt, limit):
    t, temp, log = 0.0, start, [(0.0, start)]
    sign = 1 if target > start else -1
    while sign * (target - temp) > 0 and t < limit:
        temp += (flow(temp) + d.ua_loss * (d.ambient - temp)) / C_DRINK * dt
        t += dt
        log.append((t, temp))
    if sign * (target - temp) > 0:
        raise RuntimeError(f"target {target} C not reached within {limit:.0f} s")
    return np.array(log).T


def chill(d=Dock(), start=25.0, target=8.0, dt=1.0, limit=4 * 3600):
    return _run(lambda x: -d.ua_port * (x - chill_state(d, x)[0]), d, start, target, dt, limit)


def heat(d=Dock(), start=25.0, target=55.0, leak=False, dt=1.0, limit=4 * 3600):
    return _run(lambda x: heat_flow(d, x, leak), d, start, target, dt, limit)


def undocked(d=Dock(), start=55.0, target=45.0, dt=10.0, limit=48 * 3600):
    return _run(lambda x: 0.0, d, start, target, dt, limit)
