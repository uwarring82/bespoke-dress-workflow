"""Design and fabric specifications."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


class SpecError(ValueError):
    pass


@dataclass(frozen=True)
class Fabric:
    name: str
    composition: str
    weight_gsm: float
    width_cm: float
    stiffness: float
    stretch: float
    directional: bool
    color: str
    notes: str = ""


@dataclass(frozen=True)
class Neckline:
    style: str
    widen: float
    front_depth: float
    back_depth: float


@dataclass(frozen=True)
class Bodice:
    neckline: Neckline
    armhole_cut_in: float
    ease_bust: float
    ease_waist: float


@dataclass(frozen=True)
class Skirt:
    style: str
    length: float
    ease_hip: float
    fullness: float = 1.0
    panels: int = 4
    hem_taper: float = 0.0
    petticoat: bool = False


@dataclass(frozen=True)
class Belt:
    width: float
    color: str


@dataclass(frozen=True)
class Design:
    name: str
    title: str
    fabric: Fabric
    bodice: Bodice
    skirt: Skirt
    belt: Belt | None
    closure: str
    lining: str
    seam_allowance: float
    hem_allowance: float
    notes: list = field(default_factory=list)


NECKLINES = {"bateau", "scoop", "v"}
SKIRTS = {"circle", "gathered", "pencil"}


def load_fabric(path: str | Path) -> Fabric:
    with open(path, encoding="utf-8") as fh:
        d = yaml.safe_load(fh)
    if d.get("schema") != "dresswork/fabric/v1":
        raise SpecError(f"{path}: expected schema dresswork/fabric/v1")
    stiffness = float(d["stiffness"])
    if not 0.0 <= stiffness <= 1.0:
        raise SpecError("fabric stiffness must be in [0, 1]")
    return Fabric(
        name=d["name"],
        composition=d.get("composition", ""),
        weight_gsm=float(d.get("weight_gsm", 0)),
        width_cm=float(d["width_cm"]),
        stiffness=stiffness,
        stretch=float(d.get("stretch", 0.0)),
        directional=bool(d.get("directional", False)),
        color=d.get("color", "#888888"),
        notes=d.get("notes", ""),
    )


def load_design(path: str | Path, fabric_override: str | Path | None = None) -> Design:
    path = Path(path)
    with open(path, encoding="utf-8") as fh:
        d = yaml.safe_load(fh)
    if d.get("schema") != "dresswork/design/v1":
        raise SpecError(f"{path}: expected schema dresswork/design/v1")

    fabric_path = Path(fabric_override) if fabric_override else (path.parent / d["fabric"])
    fabric = load_fabric(fabric_path)

    b = d["bodice"]
    n = b["neckline"]
    if n["style"] not in NECKLINES:
        raise SpecError(f"neckline style must be one of {sorted(NECKLINES)}")
    bodice = Bodice(
        neckline=Neckline(
            style=n["style"],
            widen=float(n.get("widen", 0.0)),
            front_depth=float(n["front_depth"]),
            back_depth=float(n["back_depth"]),
        ),
        armhole_cut_in=float(b.get("armhole_cut_in", 0.0)),
        ease_bust=float(b["ease"]["bust"]),
        ease_waist=float(b["ease"]["waist"]),
    )

    s = d["skirt"]
    if s["style"] not in SKIRTS:
        raise SpecError(f"skirt style must be one of {sorted(SKIRTS)}")
    skirt = Skirt(
        style=s["style"],
        length=float(s["length"]),
        ease_hip=float(s.get("ease_hip", 4.0)),
        fullness=float(s.get("fullness", 1.0)),
        panels=int(s.get("panels", 4 if s["style"] == "circle" else 2)),
        hem_taper=float(s.get("hem_taper", 0.0)),
        petticoat=bool(s.get("petticoat", False)),
    )
    if skirt.style == "circle" and not 0.25 <= skirt.fullness <= 1.0:
        raise SpecError("circle skirt fullness must be in [0.25, 1.0]")
    if skirt.style == "gathered" and not 1.2 <= skirt.fullness <= 3.5:
        raise SpecError("gathered skirt fullness (gather ratio) must be in [1.2, 3.5]")
    if skirt.panels < 1:
        raise SpecError("skirt panels must be >= 1")

    belt = None
    if d.get("belt"):
        belt = Belt(width=float(d["belt"]["width"]), color=d["belt"].get("color", "#1a1a1a"))

    return Design(
        name=d["name"],
        title=d.get("title", d["name"]),
        fabric=fabric,
        bodice=bodice,
        skirt=skirt,
        belt=belt,
        closure=d.get("closure", ""),
        lining=d.get("lining", ""),
        seam_allowance=float(d.get("seam_allowance", 1.5)),
        hem_allowance=float(d.get("hem_allowance", 3.0)),
        notes=list(d.get("notes") or []),
    )
