"""Every drawn look there is, by the name rices know it by (core/state.py: DRAWN)."""

from __future__ import annotations

from ..look import Look
from .anime import Anime
from .aquarium import Aquarium
from .arcane import Arcane
from .balloons import Balloons
from .blood import Blood
from .cartoon import Cartoon
from .cats import Cats
from .christmas import Christmas
from .clinic import Clinic
from .fireworks import Fireworks
from .flight import Flight
from .fumetti import Fumetti
from .halloween import Halloween
from .koi import Koi
from .lava import Lava
from .library import Library
from .netrunner import Netrunner
from .noir import Noir
from .opera import Opera
from .phosphor import Phosphor
from .redacted import Redacted
from .riot import Riot
from .shadow import Shadow
from .solarpunk import Solarpunk
from .styx import Styx
from .wildstyle import Wildstyle

LOOKS: dict[str, Look] = {k.id: k() for k in (Fumetti, Cartoon, Anime, Shadow, Fireworks, Wildstyle, Christmas, Netrunner, Flight, Arcane, Solarpunk, Opera, Blood, Lava, Koi, Halloween, Styx, Cats, Noir, Redacted, Library, Phosphor, Clinic, Riot, Aquarium, Balloons)}
