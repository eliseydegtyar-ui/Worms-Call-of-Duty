"""
WORMS: CALL OF DUTY v1.1
2D Destructible Battlefield | Vehicles | Radial Menus | Shop & Loadout
Requires: Python 3.14+ and pygame-ce (pip install pygame-ce)
"""

from __future__ import annotations

import array
import json
import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import pygame

WORLD_W, WORLD_H, WATER_Y = 2800, 1280, 1205
GRAVITY = 720.0
WIN_W, WIN_H = 1280, 720
SAVE_PATH = Path(__file__).resolve().parent / "worms_cod_save.json"

BIOMES = {
    "WARZONE HILLS": {"sky0": (26, 48, 76), "sky1": (132, 162, 186), "h0": (54, 74, 88), "h1": (42, 62, 56), "crust": (74, 134, 54), "hi": (106, 168, 74), "dirt": (104, 76, 52), "rock": (74, 66, 62), "water": (28, 86, 132)},
    "DESERT STORM": {"sky0": (84, 54, 38), "sky1": (222, 178, 124), "h0": (146, 112, 86), "h1": (122, 92, 66), "crust": (204, 164, 102), "hi": (228, 192, 126), "dirt": (162, 118, 70), "rock": (118, 84, 56), "water": (38, 108, 126)},
    "ALPINE RIDGE": {"sky0": (22, 34, 58), "sky1": (168, 198, 224), "h0": (94, 116, 142), "h1": (72, 90, 112), "crust": (224, 236, 246), "hi": (245, 250, 255), "dirt": (104, 114, 126), "rock": (66, 74, 88), "water": (24, 78, 118)},
    "URBAN RUINS": {"sky0": (32, 34, 42), "sky1": (114, 108, 102), "h0": (56, 56, 64), "h1": (42, 42, 48), "crust": (118, 118, 122), "hi": (146, 146, 150), "dirt": (82, 78, 74), "rock": (54, 52, 52), "water": (32, 68, 82)},
}


@dataclass(frozen=True)
class WeaponSpec:
    id: str; name: str; short: str; mode: str; cd: float; mag: int; rld: float
    dmg: float; cr: int; br: float; spd: float; spr: float; pellets: int = 1
    grav: float = 0.0; wind: float = 0.0; kb: float = 75.0; spin: float = 0.0
    col: tuple[int, int, int] = (255, 220, 110); desc: str = ""


WEAPONS: dict[str, WeaponSpec] = {
    "m4a1": WeaponSpec("m4a1", "M4A1 Tactical", "M4A1", "auto", 0.095, 30, 1.3, 22, 4, 0, 1950, 2.3, kb=60, col=(255, 225, 120), desc="Full-auto assault rifle."),
    "spas12": WeaponSpec("spas12", "SPAS-12 Shotgun", "SHOTGUN", "semi", 0.58, 8, 1.55, 15, 5, 0, 1450, 9.0, pellets=8, kb=135, col=(255, 190, 90), desc="8-pellet close-quarters devaster."),
    "sniper": WeaponSpec("sniper", "Intervention .50", "SNIPER", "semi", 1.0, 5, 1.85, 78, 9, 0, 3000, 0.25, kb=230, col=(180, 240, 255), desc="High-velocity .50 cal [RMB] Laser."),
    "rpg": WeaponSpec("rpg", "RPG-7 Launcher", "RPG-7", "charge", 0.85, 1, 1.45, 92, 42, 82, 1080, 0.6, grav=0.35, wind=1.15, kb=400, col=(255, 140, 50), desc="Hold [LMB] to charge rocket."),
    "grenade": WeaponSpec("grenade", "M67 Frag", "FRAG", "charge", 0.6, 3, 1.4, 88, 38, 78, 920, 0.5, grav=1.0, wind=0.75, kb=420, col=(120, 210, 95), desc="Bouncing 3s fuse grenade."),
    "c4": WeaponSpec("c4", "C4 Satchel", "C4", "semi", 0.45, 3, 1.6, 125, 54, 105, 520, 1.0, grav=1.0, wind=0.25, kb=500, col=(255, 90, 90), desc="Sticky C4. [RMB]/[G] detonate."),
    "torch": WeaponSpec("torch", "Repair Torch", "REPAIR", "beam", 0.06, 100, 1.2, 4, 0, 0, 0, 0, kb=10, col=(110, 220, 255), desc="Repairs vehicles / burns foes."),
    "minigun": WeaponSpec("minigun", "M134 Minigun", "MINIGUN", "spin", 0.048, 120, 2.2, 19, 4, 0, 2050, 4.4, kb=50, spin=0.55, col=(255, 205, 70), desc="Needs 0.55s spin-up before fire."),
    "pistol": WeaponSpec("pistol", "Tac-45 Pistol", "PISTOL", "semi", 0.22, 12, 1.05, 32, 3, 0, 1800, 1.2, kb=85, col=(235, 235, 195), desc="Reliable semi-auto pistol."),
    "stinger": WeaponSpec("stinger", "FIM-92 Stinger", "STINGER", "lock", 1.15, 2, 1.85, 125, 32, 74, 1180, 0.4, grav=0.05, wind=0.1, kb=350, col=(110, 255, 165), desc="Anti-Air lock-on missile."),
    "smg": WeaponSpec("smg", "Vector .45 SMG", "SMG", "auto", 0.068, 32, 1.15, 17, 3, 0, 1780, 3.3, kb=45, col=(155, 230, 255), desc="Rapid fire SMG & fast reload."),
}


@dataclass(frozen=True)
class WormClassSpec:
    id: str; name: str; tag: str; cost_bm: int; hp: float; speed: float; resist: float
    weapons: tuple[str, ...]; skin: tuple[int, int, int]; gear: tuple[int, int, int]; desc: str


WORM_CLASSES: dict[str, WormClassSpec] = {
    "earth": WormClassSpec("earth", "Earth Worm", "INFANTRY", 0, 100.0, 165.0, 0.0, ("m4a1", "spas12", "sniper", "rpg", "grenade", "c4", "torch"), (238, 174, 154), (72, 102, 64), "100 HP | Medium speed | Full 7-weapon tactical kit."),
    "agresti": WormClassSpec("agresti", "Agresti-S", "SCOUT", 250, 90.0, 208.0, 0.0, ("spas12", "smg"), (165, 215, 195), (52, 118, 92), "90 HP | Fast Scout | Shotgun + Vector SMG."),
    "fallax": WormClassSpec("fallax", "FallAX", "Chtonobdella Fallax", 350, 95.0, 172.0, 0.0, ("stinger", "smg"), (198, 212, 148), (44, 108, 114), "95 HP | Medium speed | Stinger Anti-Air + SMG."),
    "nightcrawler": WormClassSpec("nightcrawler", "Nightcrawler", "HEAVY", 500, 250.0, 116.0, 0.40, ("minigun", "pistol"), (188, 134, 142), (48, 56, 74), "250 HP | Slow | 40% Blast Res | Minigun (Spin-up) + Pistol."),
}


@dataclass(frozen=True)
class VehicleCallSpec:
    kind: str; name: str; cost_score: int; hp: float; seats: int; col: tuple[int, int, int]; desc: str


VEHICLE_SPECS: list[VehicleCallSpec] = [
    VehicleCallSpec("buggy", "Dune Buggy", 2, 240.0, 1, (220, 195, 110), "Fast | Nitro [Shift] | .50 Cal MG [LMB]"),
    VehicleCallSpec("tank", "M1A2 Tank", 6, 520.0, 1, (130, 190, 110), "[LMB] 120mm HE | [RMB] 120mm AP"),
    VehicleCallSpec("ifv", "Light IFV", 8, 390.0, 3, (175, 205, 145), "3 Seats | [LMB] 20mm AP | [RMB] Coax MG"),
    VehicleCallSpec("apache", "Assault Chopper", 10, 340.0, 1, (110, 215, 250), "[LMB] 30mm HE | [RMB] Lock-On Missile"),
]


@dataclass(frozen=True)
class StreakSpec:
    id: str; name: str; cost: int; col: tuple[int, int, int]; desc: str


KILLSTREAKS: list[StreakSpec] = [
    StreakSpec("uav", "UAV Recon", 3, (90, 220, 255), "Radar + Ballistic arc (20s)"),
    StreakSpec("care", "Care Package", 4, (130, 235, 130), "Drop armor, ammo, or vehicle"),
    StreakSpec("airstrike", "Precision Strike", 5, (255, 185, 70), "Twin-jet cluster bombing run"),
    StreakSpec("ac130", "AC-130 Gunship", 7, (255, 115, 70), "12s thermal 105mm & 40mm"),
    StreakSpec("nuke", "Tactical Nuke", 10, (255, 75, 95), "Cataclysmic nuclear blast"),
]


class PlayerProfile:
    def __init__(self) -> None:
        self.bm, self.unlocked, self.selected = 0, ["earth"], "earth"
        try:
            if SAVE_PATH.exists():
                d = json.loads(SAVE_PATH.read_text(encoding="utf-8"))
                self.bm = max(0, int(d.get("bm", 0)))
                u = [k for k in d.get("unlocked", ["earth"]) if k in WORM_CLASSES]
                self.unlocked = u if "earth" in u else ["earth"] + u
                self.selected = d.get("selected", "earth") if d.get("selected") in self.unlocked else "earth"
        except Exception:
            pass

    def save(self) -> None:
        try:
            SAVE_PATH.write_text(json.dumps({"bm": self.bm, "unlocked": self.unlocked, "selected": self.selected}, indent=2), encoding="utf-8")
        except Exception:
            pass

    def add_bm(self, amt: int) -> None:
        self.bm += amt
        self.save()

    def buy_worm(self, wid: str) -> bool:
        sp = WORM_CLASSES.get(wid)
        if not sp or wid in self.unlocked or self.bm < sp.cost_bm:
            return False
        self.bm -= sp.cost_bm
        self.unlocked.append(wid)
        self.selected = wid
        self.save()
        return True


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def safe_col(col: tuple[float, ...]) -> tuple[int, ...]:
    return tuple(max(0, min(255, int(c))) for c in col)


def safe_norm(v: pygame.Vector2) -> pygame.Vector2:
    ls = v.length_squared()
    return pygame.Vector2(1.0, 0.0) if ls < 1e-9 else v / math.sqrt(ls)


def rot_pts(pts: list[tuple[float, float]], cx: float, cy: float, ang: float) -> list[tuple[float, float]]:
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + px * ca - py * sa, cy + px * sa + py * ca) for px, py in pts]


def draw_alpha_rect(surf: pygame.Surface, col: tuple[int, int, int, int], rect: tuple[int, int, int, int], r: int = 0) -> None:
    x, y, w, h = int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3])
    if w > 0 and h > 0:
        t = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(t, safe_col(col), (0, 0, w, h), border_radius=r)
        surf.blit(t, (x, y))


def draw_alpha_circle(surf: pygame.Surface, col: tuple[int, int, int, int], pos: tuple[float, float], rad: int, width: int = 0) -> None:
    r = int(rad)
    if r > 0:
        t = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(t, safe_col(col), (r + 1, r + 1), r, width)
        surf.blit(t, (int(pos[0]) - r - 1, int(pos[1]) - r - 1))


class SoundBank:
    def __init__(self) -> None:
        self.enabled, self.muted, self.sounds = False, False, {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.enabled = True
            sr, r = 22050, random.Random(1337)
            def mk(s: list[float], v: float) -> Optional[pygame.mixer.Sound]:
                return pygame.mixer.Sound(buffer=array.array("h", (max(-32767, min(32767, int(x * v * 32767))) for x in s)).tobytes())
            self.sounds = {
                "rifle": mk([(math.sin(6.28 * (380 - 2200 * (i / sr)) * (i / sr)) * 0.5 + (r.random() * 2 - 1) * 0.7) * math.exp(-(i / sr) * 48) for i in range(int(sr * 0.075))], 0.24),
                "shotgun": mk([(math.sin(6.28 * (160 * math.exp(-(i / sr) * 14)) * (i / sr)) * 0.65 + (r.random() * 2 - 1) * 0.85) * math.exp(-(i / sr) * 24) for i in range(int(sr * 0.16))], 0.32),
                "sniper": mk([(math.sin(6.28 * (640 * math.exp(-(i / sr) * 22)) * (i / sr)) * 0.6 + (r.random() * 2 - 1) * 0.9) * math.exp(-(i / sr) * 18) for i in range(int(sr * 0.2))], 0.35),
                "ap": mk([(math.sin(6.28 * (900 * math.exp(-(i / sr) * 28)) * (i / sr)) * 0.7 + (r.random() * 2 - 1) * 0.75) * math.exp(-(i / sr) * 15) for i in range(int(sr * 0.22))], 0.35),
                "rpg": mk([((r.random() * 2 - 1) * 0.75 + math.sin(6.28 * (140 + 200 * (i / sr)) * (i / sr)) * 0.35) * math.exp(-(i / sr) * 8) for i in range(int(sr * 0.22))], 0.28),
                "exp_s": mk([(math.sin(6.28 * (95 * math.exp(-(i / sr) * 6)) * (i / sr)) * 0.7 + (r.random() * 2 - 1) * 0.75) * math.exp(-(i / sr) * 10) for i in range(int(sr * 0.28))], 0.32),
                "exp_b": mk([(math.sin(6.28 * (72 * math.exp(-(i / sr) * 4)) * (i / sr)) * 0.8 + (r.random() * 2 - 1) * 0.8) * math.exp(-(i / sr) * 5.8) for i in range(int(sr * 0.48))], 0.40),
                "nuke": mk([(math.sin(6.28 * (48 + 16 * math.sin((i / sr) * 14)) * (i / sr)) * 0.85 + (r.random() * 2 - 1) * 0.75) * math.exp(-(i / sr) * 2.5) for i in range(int(sr * 0.9))], 0.48),
                "hit": mk([(math.sin(6.28 * 1900 * (i / sr)) + 0.5 * math.sin(6.28 * 2450 * (i / sr))) * math.exp(-(i / sr) * 80) for i in range(int(sr * 0.045))], 0.25),
                "hs": mk([(math.sin(6.28 * 2800 * (i / sr)) + 0.6 * math.sin(6.28 * 3650 * (i / sr))) * math.exp(-(i / sr) * 38) for i in range(int(sr * 0.08))], 0.28),
                "ui": mk([math.sin(6.28 * 1200 * (i / sr)) * math.exp(-(i / sr) * 110) for i in range(int(sr * 0.03))], 0.18),
                "bounce": mk([math.sin(6.28 * 520 * (i / sr)) * math.exp(-(i / sr) * 60) for i in range(int(sr * 0.05))], 0.18),
                "reload": mk([math.sin(6.28 * (800 if (i / sr) < 0.03 else 1150) * (i / sr)) * math.exp(-(i / sr) * 45) for i in range(int(sr * 0.07))], 0.2),
                "lock": mk([math.sin(6.28 * 1650 * (i / sr)) * math.exp(-(i / sr) * 45) for i in range(int(sr * 0.055))], 0.22),
                "spin": mk([math.sin(6.28 * 260 * (i / sr)) * (0.4 + 0.6 * r.random()) * math.exp(-(i / sr) * 28) for i in range(int(sr * 0.07))], 0.15),
                "siren": mk([math.sin(6.28 * (640 + 280 * math.sin(6.28 * 2.5 * (i / sr))) * (i / sr)) * 0.6 * math.exp(-(i / sr) * 1.2) for i in range(int(sr * 0.55))], 0.25),
                "jet": mk([((r.random() * 2 - 1) * 0.7 + math.sin(6.28 * (320 - 170 * (i / sr)) * (i / sr)) * 0.4) * math.sin(math.pi * (i / sr) / 0.55) for i in range(int(sr * 0.55))], 0.28),
            }
        except Exception:
            self.enabled = False

    def play(self, name: str, vol: float = 1.0) -> None:
        if self.enabled and not self.muted and (s := self.sounds.get(name)):
            try:
                s.set_volume(clamp(vol, 0.0, 1.0))
                s.play()
            except Exception:
                pass


# ==============================================================================
# DESTRUCTIBLE TERRAIN (FIXED BRIDGE CLEARANCE!)
# ==============================================================================


class Terrain:
    def __init__(self, biome: str = "WARZONE HILLS") -> None:
        self.w, self.h, self.biome_name, self.palette = WORLD_W, WORLD_H, biome, BIOMES[biome]
        self.surf = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        self.mask = pygame.Mask((self.w, self.h))
        self.heights = [750] * self.w
        self.minimap = pygame.Surface((220, 100), pygame.SRCALPHA)
        self._erase_c: dict[int, tuple[pygame.Surface, pygame.mask.Mask]] = {}
        self._scorch_c: dict[int, pygame.Surface] = {}
        self._sky_c: dict[tuple[int, int, str], pygame.Surface] = {}
        self.generate(biome)

    def generate(self, biome: str, seed: Optional[int] = None) -> None:
        self.biome_name, self.palette = biome, BIOMES[biome]
        rng = random.Random(seed if seed is not None else random.randint(0, 999999))
        self.surf.fill((0, 0, 0, 0))
        p = self.palette
        p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        heights = [int(clamp(770 + math.sin((x / self.w) * 7.5 + p1) * 85 + math.sin((x / self.w) * 19 + p2) * 38 + math.sin((x / self.w) * 42 + p3) * 14 + math.exp(-((x - 1400) / 240.0) ** 2) * 145, 490, WATER_Y - 45)) for x in range(self.w)]

        for x0, x1, yv in [(180, 680, 740), (920, 1140, 770), (1660, 1920, 770), (2140, 2600, 725)]:
            for x in range(max(0, x0 - 65), min(self.w, x1 + 65)):
                if x0 <= x <= x1:
                    heights[x] = yv
                elif x < x0:
                    a = (x - (x0 - 65)) / 65
                    heights[x] = int(heights[x] * (1 - a) + yv * a)
                else:
                    a = ((x1 + 65) - x) / 65
                    heights[x] = int(heights[x] * (1 - a) + yv * a)
        self.heights = heights

        pygame.draw.polygon(self.surf, (*p["rock"], 255), [(0, self.h)] + [(x, heights[x]) for x in range(0, self.w, 4)] + [(self.w - 1, heights[-1]), (self.w - 1, self.h)])
        pygame.draw.polygon(self.surf, (*p["dirt"], 255), [(x, heights[x]) for x in range(0, self.w, 4)] + [(self.w - 1, heights[-1])] + [(x, min(self.h, heights[x] + 100)) for x in range(self.w - 1, -1, -4)])
        ct = [(x, heights[x]) for x in range(0, self.w, 4)]
        pygame.draw.polygon(self.surf, (*p["crust"], 255), ct + [(x, heights[x] + 14) for x in range(self.w - 1, -1, -4)])
        pygame.draw.lines(self.surf, (*p["hi"], 255), False, ct, 4)

        for _ in range(700):
            rx = rng.randint(10, self.w - 10)
            ry = rng.randint(heights[rx] + 18, self.h - 20)
            pygame.draw.circle(self.surf, (*rng.choice([p["rock"], p["dirt"]]), 255), (rx, ry), rng.randint(3, 12))

        # Open-span bridge (NO trapping vertical pillars underneath -> completely walkable valley exit!)
        yd = min(heights[1160], heights[1640]) - 6
        pygame.draw.rect(self.surf, (92, 96, 102, 255), (1160, yd - 7, 480, 14))
        pygame.draw.rect(self.surf, (134, 140, 148, 255), (1160, yd - 7, 480, 4))
        # Open bunkers
        for cx in (1030, 1790):
            gy = heights[cx]
            pygame.draw.rect(self.surf, (124, 126, 128, 255), (cx - 50, gy - 54, 100, 14))
            pygame.draw.rect(self.surf, (108, 110, 112, 255), (cx - 50, gy - 40, 14, 40))

        self.mask = pygame.mask.from_surface(self.surf, 127)
        self.refresh_minimap()

    def refresh_minimap(self) -> None:
        self.minimap.fill((12, 18, 24, 200))
        self.minimap.blit(pygame.transform.smoothscale(self.surf, (220, 100)), (0, 0))
        pygame.draw.rect(self.minimap, (95, 130, 145, 220), (0, 0, 220, 100), 1)

    def carve_crater(self, cx: float, cy: float, radius: int) -> None:
        if radius <= 0:
            return
        ix, iy, r = int(cx), int(cy), int(radius)
        sr = r + 6
        if sr not in self._scorch_c:
            sc = pygame.Surface((sr * 2, sr * 2))
            sc.fill((0, 0, 0))
            pygame.draw.circle(sc, (62, 54, 48), (sr, sr), sr)
            self._scorch_c[sr] = sc
        self.surf.blit(self._scorch_c[sr], (ix - sr, iy - sr), special_flags=pygame.BLEND_RGB_SUB)
        if r not in self._erase_c:
            es = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            es.fill((0, 0, 0, 0))
            pygame.draw.circle(es, (255, 255, 255, 255), (r, r), r)
            self._erase_c[r] = (es, pygame.mask.from_surface(es, 127))
        es, em = self._erase_c[r]
        self.surf.blit(es, (ix - r, iy - r), special_flags=pygame.BLEND_RGBA_SUB)
        self.mask.erase(em, (ix - r, iy - r))

    def is_solid(self, x: int, y: int) -> bool:
        return 0 <= x < self.w and 0 <= y < self.h and bool(self.mask.get_at((x, y)))

    def surface_y_near(self, x: int, ref_y: int, up: int = 16, down: int = 26) -> Optional[int]:
        if x < 0 or x >= self.w:
            return None
        y0, y1 = max(0, int(ref_y) - up), min(self.h - 1, int(ref_y) + down)
        if self.mask.get_at((x, y0)):
            return None
        for y in range(y0 + 1, y1 + 1):
            if self.mask.get_at((x, y)):
                return y
        return None

    def find_top_y(self, x: int, y_start: int = 100) -> int:
        ix = int(clamp(x, 0, self.w - 1))
        for y in range(max(0, y_start), WATER_Y):
            if self.mask.get_at((ix, y)):
                return y
        return WATER_Y - 30

    def get_normal(self, cx: float, cy: float) -> pygame.Vector2:
        ix, iy, nx, ny = int(cx), int(cy), 0.0, 0.0
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                if (dx or dy) and self.is_solid(ix + dx, iy + dy):
                    nx -= dx
                    ny -= dy
        v = pygame.Vector2(nx, ny)
        return v.normalize() if v.length_squared() >= 1e-6 else pygame.Vector2(0.0, -1.0)

    def draw_bg(self, screen: pygame.Surface, cam_x: float, cam_y: float, ww: int, wh: int) -> None:
        key = (ww, wh, self.biome_name)
        if key not in self._sky_c:
            s = pygame.Surface((ww, wh))
            t0, t1 = self.palette["sky0"], self.palette["sky1"]
            for y in range(wh):
                t = y / max(1, wh - 1)
                pygame.draw.line(s, safe_col((t0[0] + (t1[0] - t0[0]) * t, t0[1] + (t1[1] - t0[1]) * t, t0[2] + (t1[2] - t0[2]) * t)), (0, y), (ww, y))
            self._sky_c[key] = s
        screen.blit(self._sky_c[key], (0, 0))
        p = self.palette
        for li, (col, spd, by, amp, freq) in enumerate([(p["h0"], 0.2, wh * 0.58, 70, 0.0038), (p["h1"], 0.42, wh * 0.7, 50, 0.0062)]):
            oy = (640 - cam_y) * (0.14 * (li + 1))
            pts = [(0, wh)] + [(sx, by + oy + math.sin((sx + cam_x * spd) * freq + li * 2) * amp) for sx in range(0, ww + 24, 24)] + [(ww, wh)]
            pygame.draw.polygon(screen, col, pts)


# ==============================================================================
# ENTITIES
# ==============================================================================


@dataclass
class Particle:
    x: float; y: float; vx: float; vy: float; life: float; max_life: float
    size: float; col: tuple[int, int, int]; kind: str = "spark"; grav: float = 0.0; end_s: float = 0.0


@dataclass
class Tracer:
    x0: float; y0: float; x1: float; y1: float; life: float; max_life: float; col: tuple[int, int, int]; w: int = 2


@dataclass
class FloatTxt:
    x: float; y: float; txt: str; col: tuple[int, int, int]; life: float = 1.0


@dataclass
class Prop:
    kind: str; x: float; y: float; vx: float = 0.0; vy: float = 0.0; hp: float = 40.0
    grounded: bool = False; chute: bool = False; alive: bool = True


@dataclass
class Projectile:
    kind: str; x: float; y: float; vx: float; vy: float
    dmg: float; cr: int; br: float; kb: float; oteam: str; oid: int; wname: str
    grav: float = 0.0; wind: float = 0.0; fuse: float = -1.0; age: float = 0.0; alive: bool = True
    stuck: bool = False; svid: Optional[int] = None; soff: tuple[float, float] = (0.0, 0.0)
    tref: Optional[tuple[str, int]] = None; ap: float = 1.0; aa: float = 1.0
    col: tuple[int, int, int] = (255, 220, 120); bounces: int = 0


@dataclass
class Worm:
    id: int; name: str; team: str; cid: str; x: float; y: float
    vx: float = 0.0; vy: float = 0.0; hp: float = 100.0; max_hp: float = 100.0; armor: float = 0.0
    facing: int = 1; aim: float = 0.0; grounded: bool = False; chute: bool = False; alive: bool = True
    is_bot: bool = False; is_dummy: bool = False; vid: Optional[int] = None; widx: int = 0
    ammo: list[int] = field(default_factory=list); cd: float = 0.0; rld: float = 0.0
    charging: bool = False; ct: float = 0.0; spinup: float = 0.0; spin_cd: float = 0.0
    walk: float = 0.0; flash: float = 0.0; ai_t: float = 0.0; ai_dir: int = 0
    sx: float = 0.0; sy: float = 0.0; hw: int = 8; hh: int = 13

    def __post_init__(self) -> None:
        if not self.ammo:
            self.ammo = [WEAPONS[w].mag for w in WORM_CLASSES[self.cid].weapons]

    @property
    def cls(self) -> WormClassSpec:
        return WORM_CLASSES[self.cid]

    def weap(self) -> WeaponSpec:
        wids = self.cls.weapons
        self.widx %= len(wids)
        return WEAPONS[wids[self.widx]]


@dataclass
class Vehicle:
    id: int; kind: str; name: str; team: str; x: float; y: float
    vx: float = 0.0; vy: float = 0.0; ang: float = 0.0; tang: float = 0.0
    hp: float = 300.0; max_hp: float = 300.0; facing: int = 1
    grounded: bool = False; chute: bool = False; alive: bool = True
    driver_id: Optional[int] = None; passengers: list[int] = field(default_factory=list); max_seats: int = 1
    cd1: float = 0.0; cd2: float = 0.0; rotor: float = 0.0; fuel: float = 100.0; boost: bool = False; smk: float = 0.0

    def total_crew(self) -> int:
        return (1 if self.driver_id is not None else 0) + len(self.passengers)


# ==============================================================================
# SIMULATION WORLD
# ==============================================================================


class GameWorld:
    def __init__(self, sound: SoundBank, profile: PlayerProfile, mode: str = "SANDBOX", biome: str = "WARZONE HILLS", wind_mode: str = "DYNAMIC") -> None:
        self.sound, self.profile, self.mode, self.biome, self.wind_mode = sound, profile, mode, biome, wind_mode
        self.terrain = Terrain(biome)
        is_sb = mode == "SANDBOX"
        self.inf_ammo = is_sb
        self.free_streaks = is_sb
        self.free_vehicles = is_sb
        self.god_mode = False
        self.ai_hostile = not is_sb
        self.auto_respawn = is_sb
        self.sandbox_open = False

        self.wind, self.twind, self.wtimer = 0.0, 0.0, 0.0
        self._pick_wind()
        self.nid = 1
        self.worms: list[Worm] = []
        self.vehicles: list[Vehicle] = []
        self.projs: list[Projectile] = []
        self.props: list[Prop] = []
        self.parts: list[Particle] = []
        self.tracers: list[Tracer] = []
        self.texts: list[FloatTxt] = []
        self.killfeed: list[tuple[str, str, str, float]] = []

        self.player: Optional[Worm] = None
        self.respawn_t, self.score, self.streak, self.kills, self.v_kills, self.bm_earned = 0.0, 0, 0, 0, 0, 0
        self.unlocked_streaks: set[str] = set()
        self.allies_tix, self.enemy_tix, self.match_over, self.winner = 35, 35, False, None

        self.uav_t, self.ac130_t, self.ac105_cd, self.ac40_cd = 0.0, 0.0, 0.0, 0.0
        self.designator: Optional[str] = None
        self.airstrikes: list[dict] = []
        self.nukes: list[dict] = []
        self.flash_a, self.lock_tgt, self.lock_p, self.lock_cd = 0.0, None, 0.0, 0.0
        self.cam_x, self.cam_y, self.shake = 0.0, 280.0, 0.0
        self.hm_t, self.hm_crit = 0.0, False
        self.banner, self.banner_t, self.banner_col = "", 0.0, (255, 220, 90)
        self.time = 0.0
        self.wmask = pygame.mask.Mask((16, 26), fill=True)
        self._setup()

    def _id(self) -> int:
        i = self.nid; self.nid += 1; return i

    def _pick_wind(self) -> None:
        self.twind = 0.0 if self.wind_mode == "CALM" else (random.choice([-1, 1]) * random.uniform(75, 115) if self.wind_mode == "GALE" else random.uniform(-65, 65))

    def _setup(self) -> None:
        for lst in (self.worms, self.vehicles, self.projs, self.props, self.parts, self.tracers, self.texts, self.airstrikes, self.nukes):
            lst.clear()
        self.match_over, self.winner, self.allies_tix, self.enemy_tix = False, None, 35, 35
        cid = self.profile.selected
        cs = WORM_CLASSES[cid]
        px, py = 240.0, float(self.terrain.find_top_y(240) - 16)
        self.player = Worm(self._id(), "GHOST-1", "player", cid, px, py, hp=cs.hp, max_hp=cs.hp, sx=px, sy=py)
        self.worms.append(self.player)

        if self.mode == "SANDBOX":
            self.spawn_vehicle("buggy", 380, False, "neutral")
            self.spawn_vehicle("ifv", 510, False, "neutral")
            self.spawn_vehicle("tank", 650, False, "neutral")
            self.spawn_vehicle("apache", 780, False, "neutral")
            for tx, cl in [(1000, "earth"), (1140, "agresti"), (1480, "fallax"), (1800, "earth"), (2040, "nightcrawler"), (2280, "fallax")]:
                self.spawn_worm("enemy", tx, cl, is_bot=self.ai_hostile, is_dummy=not self.ai_hostile)
            for bx in (960, 1200, 1420, 1760, 2100):
                self.spawn_prop("barrel", bx)
            self.spawn_prop("crate", 310)
            self.announce("SANDBOX (NO REWARDS) — [F] VEHICLES  [O] STREAKS  [TAB] MENU", (130, 240, 150), 3.4)
        else:
            for i in range(9):
                self.spawn_worm("player", 160 + i * 70, random.choices(["earth", "agresti", "fallax", "nightcrawler"], weights=[5, 2, 2, 1])[0], is_bot=True, name=f"ALLY-{i+2}")
            for i in range(10):
                self.spawn_worm("enemy", 1780 + i * 85, random.choices(["earth", "agresti", "fallax", "nightcrawler"], weights=[5, 2, 2, 1])[0], is_bot=True, name=f"OPFOR-{i+1}")
            self.spawn_vehicle("ifv", 460, False, "player")
            et = self.spawn_vehicle("tank", 2260, False, "enemy")
            ec = self.spawn_vehicle("apache", 2360, False, "enemy")
            ec.y = 310.0
            eb = [w for w in self.worms if w.team == "enemy"]
            if len(eb) >= 2:
                eb[0].vid, et.driver_id = et.id, eb[0].id
                eb[1].vid, ec.driver_id = ec.id, eb[1].id
            for bx in (1040, 1360, 1780, 2060):
                self.spawn_prop("barrel", bx)
            self.spawn_prop("crate", 620)
            self.spawn_prop("crate", 1400)
            self.announce("10v10 TEAM BATTLE — [F] VEHICLE RADIAL  [O] STREAK RADIAL", (255, 210, 90), 3.4)
        self.cam_x, self.cam_y = clamp(px - 360, 0, WORLD_W - WIN_W), clamp(py - 420, 0, WORLD_H - WIN_H)

    def reset_map(self, biome: Optional[str] = None) -> None:
        if biome:
            self.biome = biome
        self.terrain.generate(self.biome)
        self._setup()

    def demolish_map(self) -> None:
        # Dramatic demolition sweep across the terrain in Sandbox
        for i in range(20):
            dx = 160 + i * 130 + random.uniform(-35, 35)
            dy = self.terrain.find_top_y(int(dx)) + random.uniform(-10, 45)
            self.explode(dx, dy, random.randint(48, 82), 60, 25, 260, "env", 0, "DEMOLITION")
        self.terrain.refresh_minimap()
        self.announce("MAP DEMOLISHED!", (255, 140, 80), 2.0)

    def announce(self, txt: str, col: tuple[int, int, int] = (255, 220, 90), dur: float = 2.4) -> None:
        self.banner, self.banner_col, self.banner_t = txt, col, dur

    def spawn_worm(self, team: str, x: float, cid: str = "earth", is_bot: bool = False, is_dummy: bool = False, name: Optional[str] = None) -> Worm:
        ix = int(clamp(x, 60, WORLD_W - 60))
        gy = self.terrain.find_top_y(ix, 80)
        sp = WORM_CLASSES[cid]
        w = Worm(self._id(), name or (f"DUMMY ({sp.name})" if is_dummy else f"{'OPFOR' if team == 'enemy' else 'ALLY'} {sp.name}"), team, cid, float(ix), float(gy - 18), facing=1 if team == "player" else -1, aim=0.0 if team == "player" else math.pi, hp=sp.hp, max_hp=sp.hp, is_bot=is_bot, is_dummy=is_dummy, sx=float(ix), sy=float(gy - 18))
        self.worms.append(w)
        return w

    def spawn_vehicle(self, kind: str, x: float, drop: bool = True, team: str = "neutral") -> Vehicle:
        ix = int(clamp(x, 60, WORLD_W - 60))
        gy = self.terrain.find_top_y(ix, 80)
        vc = next(v for v in VEHICLE_SPECS if v.kind == kind)
        y = float(max(130, gy - 170)) if (drop and kind == "apache") else (float(gy - 140) if drop else float(gy - 22))
        v = Vehicle(self._id(), kind, vc.name, team, float(ix), y, hp=vc.hp, max_hp=vc.hp, chute=(drop and kind != "apache"), max_seats=vc.seats)
        self.vehicles.append(v)
        return v

    def call_in_and_enter_vehicle(self, kind: str) -> None:
        p = self.player
        if not p or not p.alive or self.match_over:
            return
        vc = next((v for v in VEHICLE_SPECS if v.kind == kind), None)
        if not vc:
            return
        if not self.free_vehicles and self.score < vc.cost_score:
            self.announce(f"NEED {vc.cost_score} SCORE FOR {vc.name.upper()}! (HAVE {self.score})", (255, 100, 100), 1.8)
            return
        if not self.free_vehicles:
            self.score -= vc.cost_score
        # Exit current vehicle cleanly if inside one
        if p.vehicle_id is not None if hasattr(p, "vehicle_id") else p.vid is not None:
            self._eject_player()
        sx = clamp(p.sx, 80, WORLD_W - 80)
        v = self.spawn_vehicle(kind, sx, drop=False, team="player")
        if kind == "apache":
            v.y = max(140.0, v.y - 75.0)
        p.vid, p.chute, v.driver_id = v.id, False, p.id
        p.x, p.y = v.x, v.y - 4
        self.sound.play("jet", 0.7)
        self.announce(f"DEPLOYED IN {vc.name.upper()} AT SPAWN!", vc.col, 2.2)

    def spawn_prop(self, kind: str, x: float, drop: bool = False) -> Prop:
        ix = int(clamp(x, 50, WORLD_W - 50))
        gy = self.terrain.find_top_y(ix, 80)
        pr = Prop(kind, float(ix), float(max(60, gy - 320)) if drop else float(gy - 18), hp=35.0 if kind == "barrel" else 90.0, chute=drop)
        self.props.append(pr)
        return pr

    def explode(self, cx: float, cy: float, cr: int, br: float, dmg: float, kb: float, oteam: str, oid: int, wname: str, is_nuke: bool = False) -> None:
        if cr > 0:
            self.terrain.carve_crater(cx, cy, cr)
        # Reduced, crisp screen shake
        self.shake = min(14.0 if is_nuke else 8.0, self.shake + (11.0 if is_nuke else clamp(br * 0.055, 1.5, 6.5)))
        self.sound.play("nuke" if is_nuke else ("exp_b" if br >= 70 else "exp_s"), 0.9 if is_nuke else 0.8)
        if is_nuke:
            self.flash_a = 210.0

        swl = 0.85 if is_nuke else 0.35
        self.parts.append(Particle(cx, cy, 0, 0, swl, swl, 10, (255, 220, 140), "shockwave", end_s=br * 1.25))
        for _ in range(40 if is_nuke else max(8, int(br * 0.25))):
            ang, spd = random.uniform(0, math.tau), random.uniform(40, 400 if is_nuke else max(110, br * 2.8))
            lf = random.uniform(0.22, 1.2 if is_nuke else 0.6)
            self.parts.append(Particle(cx, cy, math.cos(ang) * spd, math.sin(ang) * spd - 35, lf, lf, random.uniform(4, 14 if is_nuke else 8), random.choice([(255, 240, 150), (255, 165, 50), (240, 90, 35)]), "spark", 220))
        for _ in range(24 if is_nuke else max(5, int(br * 0.13))):
            ang, spd = random.uniform(0, math.tau), random.uniform(15, 150 if is_nuke else 80)
            lf = random.uniform(0.6, 2.3 if is_nuke else 1.3)
            sh = random.randint(45, 95)
            self.parts.append(Particle(cx, cy, math.cos(ang) * spd, math.sin(ang) * spd - 45, lf, lf, random.uniform(9, 28 if is_nuke else 17), (sh, sh, sh), "smoke", -35))
        pd = self.terrain.palette["dirt"]
        for _ in range(20 if is_nuke else max(4, cr // 5)):
            ang, spd = random.uniform(-math.pi * 0.92, -math.pi * 0.08), random.uniform(130, 480 if is_nuke else 300)
            lf = random.uniform(0.5, 1.1)
            self.parts.append(Particle(cx, cy, math.cos(ang) * spd, math.sin(ang) * spd, lf, lf, random.uniform(3, 5), pd, "dirt", GRAVITY * 0.9))

        if br <= 0:
            return
        for w in self.worms:
            if w.alive and w.vid is None and (d := math.hypot(w.x - cx, w.y - cy)) <= br:
                if w.team == oteam and w.id != oid and self.mode == "TEAM10V10":
                    continue
                f = 1.0 - (d / br) * 0.72
                dv = safe_norm(pygame.Vector2(w.x - cx, w.y - cy - 16))
                k = kb * f * (0.7 if w.cid == "nightcrawler" else 1.0)
                w.vx, w.vy, w.grounded = w.vx + dv.x * k, w.vy + dv.y * k - 85 * f, False
                self._dmg_worm(w, dmg * f * (1.0 - w.cls.resist), oteam, oid, wname)
        for v in self.vehicles:
            if v.alive and (d := math.hypot(v.x - cx, v.y - cy)) <= br + 24:
                f = clamp(1.0 - (d / (br + 24)) * 0.75, 0.15, 1.0)
                dv = safe_norm(pygame.Vector2(v.x - cx, v.y - cy - 12))
                m = 0.35 if v.kind == "tank" else 0.8
                v.vx, v.vy, v.grounded = v.vx + dv.x * kb * f * m, v.vy + dv.y * kb * f * m, False
                self._dmg_veh(v, dmg * f * (0.75 if v.kind == "tank" else 1.05), oteam, oid, wname)
        for pr in list(self.props):
            if pr.alive and (d := math.hypot(pr.x - cx, pr.y - cy)) <= br:
                pr.hp -= dmg * (1.0 - d / (br + 1))
                if pr.hp <= 0 and pr.kind == "barrel":
                    pr.alive = False
                    self.explode(pr.x, pr.y, 40, 88, 95, 420, oteam, oid, "Fuel Barrel")
        if cr >= 24:
            self.terrain.refresh_minimap()

    def _dmg_worm(self, w: Worm, dmg: float, ateam: str, aid: int, wname: str, hs: bool = False) -> None:
        if not w.alive or (w is self.player and self.god_mode):
            return
        if w.armor > 0:
            ab = min(w.armor, dmg * 0.65); w.armor -= ab; dmg -= ab
        w.hp -= dmg; w.flash = 0.14
        is_p = self.player and aid == self.player.id
        if is_p and w.team != "player":
            self.hm_t, self.hm_crit = 0.18, hs or w.hp <= 0
            self.sound.play("hs" if hs else "hit", 0.9)
            self.texts.append(FloatTxt(w.x, w.y - 22, f"-{int(round(dmg))} HS!" if hs else f"-{int(round(dmg))}", (255, 95, 95) if hs else (255, 240, 140)))
        if w.hp <= 0:
            w.hp, w.alive, w.ai_t = 0, False, 0.0
            for _ in range(10):
                a, s, lf = random.uniform(0, math.tau), random.uniform(40, 190), random.uniform(0.3, 0.7)
                self.parts.append(Particle(w.x, w.y, math.cos(a) * s, math.sin(a) * s - 50, lf, lf, random.uniform(3, 5), (200, 45, 45), "blood", 480))
            if self.mode == "TEAM10V10":
                if w.team == "enemy":
                    self.enemy_tix = max(0, self.enemy_tix - 1)
                else:
                    self.allies_tix = max(0, self.allies_tix - 1)
                if is_p and w.team == "enemy":
                    self.score += 1; self.streak += 1; self.kills += 1; self.bm_earned += 5; self.profile.add_bm(5)
                    self.killfeed.insert(0, ("GHOST-1", wname, w.name, 5.0)); self.killfeed = self.killfeed[:5]
                    if self.player:
                        self.texts.append(FloatTxt(self.player.x, self.player.y - 36, "+1 SCORE  +5 BM", (110, 255, 145)))
                    for st in KILLSTREAKS:
                        if self.streak == st.cost and st.id not in self.unlocked_streaks:
                            self.unlocked_streaks.add(st.id)
                            self.announce(f"KILLSTREAK READY: {st.name.upper()} [HOLD O]", st.col, 2.5)
                elif ateam != w.team:
                    self.killfeed.insert(0, ("ALLY" if ateam == "player" else "OPFOR", wname, w.name, 4.5)); self.killfeed = self.killfeed[:5]
            elif is_p and w.team == "enemy":
                # Sandbox: rewards disabled, killfeed still shown for testing feedback
                self.killfeed.insert(0, ("GHOST-1", wname, w.name, 4.0)); self.killfeed = self.killfeed[:5]

    def _dmg_veh(self, v: Vehicle, dmg: float, ateam: str, aid: int, wname: str) -> None:
        if not v.alive or (self.player and v.driver_id == self.player.id and self.god_mode):
            return
        v.hp -= dmg
        is_p = self.player and aid == self.player.id
        if is_p and v.driver_id != (self.player.id if self.player else -1) and v.team != "player":
            self.hm_t, self.hm_crit = 0.16, v.hp <= 0
            self.sound.play("hit", 0.75)
            self.texts.append(FloatTxt(v.x, v.y - 26, f"-{int(round(dmg))}", (255, 195, 95)))
        if v.hp <= 0:
            v.hp, v.alive = 0, False
            for wid in ([v.driver_id] if v.driver_id is not None else []) + list(v.passengers):
                if (w := self._find_w(wid)) and w.alive:
                    w.vid, w.x, w.y, w.vy, w.chute = None, v.x + random.uniform(-16, 16), v.y - 24, -220, True
                    self._dmg_worm(w, 999.0 if v.team == "enemy" else 45.0, ateam, aid, f"{v.name} Blast")
            v.driver_id = None; v.passengers.clear()
            self.explode(v.x, v.y, 44, 95, 110, 450, ateam, aid, f"{v.name} Blast")
            if self.mode != "SANDBOX" and is_p and v.team != "player":
                self.v_kills += 1; self.bm_earned += 15; self.profile.add_bm(15)
                self.killfeed.insert(0, ("GHOST-1", wname, v.name, 5.0)); self.killfeed = self.killfeed[:5]
                px, py = (self.player.x, self.player.y - 38) if self.player else (v.x, v.y - 38)
                self.texts.append(FloatTxt(px, py, "+15 BM (VEHICLE)", (125, 235, 255)))

    def _find_w(self, wid: int) -> Optional[Worm]:
        return next((w for w in self.worms if w.id == wid), None)

    def _find_v(self, vid: int) -> Optional[Vehicle]:
        return next((v for v in self.vehicles if v.id == vid), None)

    def _update_lock(self, dt: float, wm: tuple[float, float]) -> None:
        p = self.player
        if not p or not p.alive or self.ac130_t > 0:
            self.lock_tgt, self.lock_p = None, 0.0; return
        v = self._find_v(p.vid) if p.vid else None
        if not ((v and v.kind == "apache") or (v is None and p.weap().id == "stinger")):
            self.lock_tgt, self.lock_p = None, 0.0; return
        aim = math.atan2(wm[1] - p.y, wm[0] - p.x)
        best, bs = None, 99999.0
        for veh in self.vehicles:
            if veh.alive and veh.id != p.vid and veh.team != "player":
                d = math.hypot(veh.x - p.x, veh.y - p.y)
                ad = abs((math.atan2(veh.y - p.y, veh.x - p.x) - aim + math.pi) % math.tau - math.pi)
                if d < 1500 and ad < 0.48 and (sc := d * (0.45 if veh.kind == "apache" else 0.75) + ad * 500) < bs:
                    bs, best = sc, ("vehicle", veh.id)
        for ew in self.worms:
            if ew.alive and ew.team != "player" and ew.vid is None:
                d = math.hypot(ew.x - p.x, ew.y - p.y)
                ad = abs((math.atan2(ew.y - p.y, ew.x - p.x) - aim + math.pi) % math.tau - math.pi)
                if d < 1300 and ad < 0.30 and d + ad * 600 < bs:
                    bs, best = d + ad * 600, ("worm", ew.id)
        if best:
            if best == self.lock_tgt:
                self.lock_p = min(1.0, self.lock_p + dt / 0.55)
                self.lock_cd -= dt
                if self.lock_cd <= 0:
                    self.lock_cd = 0.14 if self.lock_p >= 1.0 else 0.28
                    self.sound.play("lock", 0.45 if self.lock_p < 1.0 else 0.8)
            else:
                self.lock_tgt, self.lock_p, self.lock_cd = best, 0.15, 0.0
        else:
            self.lock_tgt, self.lock_p = None, 0.0

    def fire_worm(self, w: Worm, tw: tuple[float, float], pwr: float = 1.0) -> None:
        sp = w.weap()
        if w.rld > 0 or w.cd > 0:
            return
        if w.ammo[w.widx] <= 0:
            w.rld = sp.rld; self.sound.play("reload", 0.7); return
        ang0 = math.atan2(tw[1] - (w.y - 4), tw[0] - w.x)
        w.aim, w.facing = ang0, 1 if math.cos(ang0) >= 0 else -1
        mx, my = w.x + math.cos(ang0) * 16, (w.y - 4) + math.sin(ang0) * 16

        if sp.id == "torch":
            tx, ty = w.x + math.cos(ang0) * 44, (w.y - 4) + math.sin(ang0) * 44
            self.parts.append(Particle(tx, ty, math.cos(ang0) * 80 + random.uniform(-35, 35), math.sin(ang0) * 80 - 40, 0.16, 0.16, 3, (120, 230, 255), "spark", 150))
            for v in self.vehicles:
                if v.alive and math.hypot(v.x - tx, v.y - ty) < 58 and v.hp < v.max_hp:
                    v.hp = min(v.max_hp, v.hp + 3.0); w.cd = sp.cd; return
            for ew in self.worms:
                if ew.alive and ew.team != w.team and math.hypot(ew.x - tx, ew.y - ty) < 34:
                    self._dmg_worm(ew, 3.2, w.team, w.id, "TORCH")
            w.cd = sp.cd; return

        if not (w is self.player and self.inf_ammo):
            w.ammo[w.widx] -= 1
            if w.ammo[w.widx] <= 0:
                w.rld = sp.rld; self.sound.play("reload", 0.6)
        w.cd = sp.cd

        if sp.id in ("m4a1", "spas12", "sniper", "minigun", "pistol", "smg"):
            self.parts.append(Particle(mx, my, 0, 0, 0.06, 0.06, 8, (255, 240, 170), "spark"))
            self.sound.play({"spas12": "shotgun", "sniper": "sniper"}.get(sp.id, "rifle"), 0.7)
            self.shake = min(5.0, self.shake + (2.0 if sp.id == "sniper" else 0.4))
        elif sp.id in ("rpg", "stinger"):
            self.sound.play("rpg", 0.85); self.shake = min(6.0, self.shake + 1.5)
        else:
            self.sound.play("ui", 0.75)

        ads = sp.id == "sniper" and pygame.mouse.get_pressed()[2] and w is self.player
        for _ in range(sp.pellets):
            ang = ang0 + math.radians(random.uniform(-sp.spr, sp.spr) * (0.2 if ads else 1.0))
            spd = sp.spd * (clamp(pwr, 0.3, 1.0) if sp.mode == "charge" else 1.0)
            kind = {"rpg": "rocket", "grenade": "grenade", "c4": "c4", "stinger": "homing"}.get(sp.id, "bullet")
            tref = self.lock_tgt if (sp.id == "stinger" and w is self.player and self.lock_p >= 0.98) else None
            self.projs.append(Projectile(kind, mx, my, math.cos(ang) * spd, math.sin(ang) * spd, sp.dmg, sp.cr, sp.br, sp.kb, w.team, w.id, sp.short, sp.grav, sp.wind, 3.0 if kind == "grenade" else -1.0, tref=tref, aa=2.1 if sp.id == "stinger" else 1.0, col=sp.col))

    def detonate_c4(self, oid: int, oteam: str) -> None:
        for pr in list(self.projs):
            if pr.alive and pr.kind == "c4" and pr.oid == oid:
                pr.alive = False
                self.explode(pr.x, pr.y, pr.cr, pr.br, pr.dmg, pr.kb, oteam, oid, "C4")

    def activate_streak(self, sid: str) -> None:
        st = next((s for s in KILLSTREAKS if s.id == sid), None)
        if not st or self.match_over:
            return
        if not self.free_streaks and sid not in self.unlocked_streaks:
            self.announce(f"NEED {st.cost} KILLS FOR {st.name.upper()}!", (255, 100, 100), 1.8); return
        if sid == "uav":
            if not self.free_streaks:
                self.unlocked_streaks.discard("uav")
            self.uav_t = 20.0; self.sound.play("ui", 1.0); self.announce("UAV ONLINE (20s)", st.col, 2.2)
        elif sid == "ac130":
            if not self.free_streaks:
                self.unlocked_streaks.discard("ac130")
            self.ac130_t, self.designator = 12.0, None; self.sound.play("jet", 0.9)
            self.announce("AC-130 GUNSHIP! [LMB] 105MM  [RMB] 40MM", st.col, 2.6)
        else:
            self.designator = sid; self.sound.play("ui", 0.9)
            self.announce(f"CLICK TARGET FOR {st.name.upper()} ([RMB] CANCEL)", st.col, 2.2)

    def confirm_designator(self, wx: float, wy: float) -> None:
        sid = self.designator
        if not sid:
            return
        self.designator = None
        if not self.free_streaks:
            self.unlocked_streaks.discard(sid)
        if sid == "care":
            self.props.append(Prop("care_pkg", clamp(wx, 80, WORLD_W - 80), 40.0, hp=140.0, chute=True))
            self.sound.play("jet", 0.65); self.announce("CARE PACKAGE DROPPED!", (130, 235, 130), 2.0)
        elif sid == "airstrike":
            d = 1 if (self.player and wx >= self.player.x) else -1
            self.airstrikes.append({"x": -120.0 if d == 1 else WORLD_W + 120.0, "y": 115.0, "vx": d * 960.0, "tx": clamp(wx, 120, WORLD_W - 120), "left": 7, "cd": 0.0, "dir": d})
            self.sound.play("jet", 1.0); self.announce("PRECISION AIRSTRIKE INBOUND!", (255, 185, 70), 2.0)
        elif sid == "nuke":
            self.nukes.append({"x": clamp(wx, 150, WORLD_W - 150), "t": 2.8, "cd": 0.0})
            self.sound.play("siren", 1.0); self.announce("WARNING: TACTICAL NUKE INBOUND!", (255, 65, 85), 2.8)

    def _eject_player(self) -> None:
        p = self.player
        if not p or p.vid is None:
            return
        v = self._find_v(p.vid)
        p.vid = None
        if v:
            if v.driver_id == p.id:
                v.driver_id = None
            elif p.id in v.passengers:
                v.passengers.remove(p.id)
            # Also dismount AI passengers if driver bails out
            for pid in list(v.passengers):
                if (pw := self._find_w(pid)) and pw.alive:
                    pw.vid, pw.x, pw.y, pw.vy, pw.grounded = None, v.x + random.uniform(-22, 22), v.y - 26, -180, False
            v.passengers.clear()
            ex, ey = v.x, v.y - 32
            for ox, oy in [(0, -34), (-34, -18), (34, -18), (0, -54)]:
                tx = clamp(v.x + ox, 30, WORLD_W - 30)
                if self.terrain.mask.overlap(self.wmask, (int(tx - p.hw), int(v.y + oy - p.hh))) is None:
                    ex, ey = tx, v.y + oy; break
            p.x, p.y, p.vx, p.vy, p.grounded = ex, ey, v.vx * 0.5, -240.0, False
            p.chute = not v.grounded and v.y < self.terrain.find_top_y(int(v.x)) - 95

    def toggle_vehicle(self) -> None:
        p = self.player
        if not p or not p.alive:
            return
        if p.vid is not None:
            self._eject_player(); self.sound.play("ui", 0.8); return
        best_v, best_d = None, 80.0
        for v in self.vehicles:
            if v.alive and v.team in ("player", "neutral") and v.total_crew() < v.max_seats:
                if (d := math.hypot(v.x - p.x, v.y - p.y)) < best_d:
                    best_d, best_v = d, v
        if best_v:
            p.vid, p.chute, best_v.team = best_v.id, False, p.team
            if best_v.driver_id is None:
                best_v.driver_id = p.id
            else:
                best_v.passengers.append(p.id)
            self.sound.play("reload", 0.9); self.announce(f"BOARDED {best_v.name.upper()}", (120, 225, 255), 1.5)

    def fire_vehicle(self, v: Vehicle, sec: bool, tw: tuple[float, float], oteam: str, oid: int) -> None:
        ang = math.atan2(tw[1] - (v.y - 10), tw[0] - v.x)
        v.tang = ang
        if v.kind == "tank":
            if not sec and v.cd1 <= 0:
                v.cd1 = 1.45; mx, my = v.x + math.cos(ang) * 44, (v.y - 14) + math.sin(ang) * 44
                self.projs.append(Projectile("tank_he", mx, my, math.cos(ang) * 1140, math.sin(ang) * 1140, 115, 58, 115, 450, oteam, oid, "TANK 120MM HE", 0.65, 0.2, col=(255, 185, 70)))
                v.vx -= math.cos(ang) * 70; self.shake = min(7.0, self.shake + 3.2); self.sound.play("exp_s", 0.8)
            elif sec and v.cd2 <= 0:
                v.cd2 = 1.75; mx, my = v.x + math.cos(ang) * 44, (v.y - 14) + math.sin(ang) * 44
                self.projs.append(Projectile("tank_ap", mx, my, math.cos(ang) * 2150, math.sin(ang) * 2150, 130, 8, 0, 240, oteam, oid, "TANK 120MM AP", 0.18, ap=2.2, col=(155, 240, 255)))
                v.vx -= math.cos(ang) * 80; self.shake = min(7.0, self.shake + 2.8); self.sound.play("ap", 0.9)
        elif v.kind == "ifv":
            if not sec and v.cd1 <= 0:
                v.cd1 = 0.16; mx, my = v.x + math.cos(ang) * 32, (v.y - 14) + math.sin(ang) * 32
                a = ang + math.radians(random.uniform(-1.6, 1.6))
                self.projs.append(Projectile("ifv_ap", mx, my, math.cos(a) * 2050, math.sin(a) * 2050, 38, 6, 0, 95, oteam, oid, "IFV 20MM AP", 0.05, ap=1.9, col=(165, 245, 255)))
                self.sound.play("ap", 0.5)
            elif sec and v.cd2 <= 0:
                v.cd2 = 0.075; mx, my = v.x + math.cos(ang) * 26, (v.y - 14) + math.sin(ang) * 26
                a = ang + math.radians(random.uniform(-2.8, 2.8))
                self.projs.append(Projectile("bullet", mx, my, math.cos(a) * 1850, math.sin(a) * 1850, 16, 3, 0, 45, oteam, oid, "IFV COAX MG", col=(255, 225, 120)))
                self.sound.play("rifle", 0.55)
        elif v.kind == "apache":
            if not sec and v.cd1 <= 0:
                v.cd1 = 0.11; mx, my = v.x + math.cos(ang) * 34, (v.y + 8) + math.sin(ang) * 34
                a = ang + math.radians(random.uniform(-2.0, 2.0))
                self.projs.append(Projectile("he_round", mx, my, math.cos(a) * 1880, math.sin(a) * 1880, 38, 13, 36, 125, oteam, oid, "30MM HE GUN", col=(255, 195, 75)))
                self.sound.play("shotgun", 0.5)
            elif sec and v.cd2 <= 0:
                v.cd2 = 1.9; mx, my = v.x + math.cos(ang) * 28, (v.y + 6) + math.sin(ang) * 28
                tref = self.lock_tgt if (oid == (self.player.id if self.player else -1) and self.lock_p >= 0.98) else None
                self.projs.append(Projectile("homing", mx, my, math.cos(ang) * 1020, math.sin(ang) * 1020, 125, 36, 82, 380, oteam, oid, "AGM LOCK-ON", 0.04, tref=tref, aa=1.8, col=(110, 255, 175)))
                self.shake = min(7.0, self.shake + 2.2); self.sound.play("rpg", 0.85)
        elif v.kind == "buggy" and not sec and v.cd1 <= 0:
            v.cd1 = 0.085; mx, my = v.x + math.cos(ang) * 26, (v.y - 16) + math.sin(ang) * 26
            a = ang + math.radians(random.uniform(-2.2, 2.2))
            self.projs.append(Projectile("bullet", mx, my, math.cos(a) * 2000, math.sin(a) * 2000, 24, 5, 0, 75, oteam, oid, "BUGGY .50 CAL", col=(255, 220, 110)))
            self.sound.play("rifle", 0.7)

    # --------------------------------------------------------------------------
    # UPDATE LOOP
    # --------------------------------------------------------------------------

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper, mpos: tuple[int, int], mbtns: tuple[bool, bool, bool], ww: int, wh: int, ui_block: bool) -> None:
        self.time += dt
        self.shake = max(0.0, self.shake - dt * 45.0)
        self.hm_t = max(0.0, self.hm_t - dt)
        self.flash_a = max(0.0, self.flash_a - dt * 210.0)
        if self.banner_t > 0:
            self.banner_t -= dt
        self.wtimer -= dt
        if self.wtimer <= 0:
            self.wtimer = random.uniform(6, 13); self._pick_wind()
        self.wind += (self.twind - self.wind) * min(1.0, dt * 0.8)
        self.killfeed = [(k, w, v, t - dt) for (k, w, v, t) in self.killfeed if t - dt > 0]
        self.uav_t = max(0.0, self.uav_t - dt)
        if self.ac130_t > 0:
            self.ac130_t = max(0.0, self.ac130_t - dt)
            self.ac105_cd, self.ac40_cd = max(0.0, self.ac105_cd - dt), max(0.0, self.ac40_cd - dt)

        wm = (mpos[0] + self.cam_x, mpos[1] + self.cam_y)
        self._update_lock(dt, wm)

        if self.ac130_t > 0 and not ui_block and not self.match_over:
            pid = self.player.id if self.player else 0
            if mbtns[0] and self.ac105_cd <= 0:
                self.ac105_cd = 1.45; sx = wm[0] - 260; vel = safe_norm(pygame.Vector2(wm[0] - sx, wm[1] - 20)) * 1600
                self.projs.append(Projectile("ac130_105", sx, 20, vel.x, vel.y, 145, 62, 125, 520, "player", pid, "AC-130 105MM", col=(255, 190, 90)))
                self.sound.play("exp_s", 0.7)
            if mbtns[2] and self.ac40_cd <= 0:
                self.ac40_cd = 0.2; sx = wm[0] - 240; vel = safe_norm(pygame.Vector2(wm[0] + random.uniform(-20, 20) - sx, wm[1] - 20)) * 1750
                self.projs.append(Projectile("ac130_40", sx, 20, vel.x, vel.y, 58, 28, 62, 230, "player", pid, "AC-130 40MM", col=(255, 225, 130)))
                self.sound.play("shotgun", 0.55)

        if self.player:
            if not self.player.alive:
                if ((self.mode == "SANDBOX") or (self.allies_tix > 0)) and not self.match_over:
                    self.respawn_t += dt
                    if self.respawn_t >= 2.0:
                        self.respawn_t = 0.0
                        p = self.player
                        p.alive, p.hp, p.armor, p.x = True, p.max_hp, 0.0, p.sx
                        p.y = float(self.terrain.find_top_y(int(p.sx)) - 22)
                        p.vx, p.vy, p.vid, p.chute = 0.0, 0.0, None, True
                        self.announce("OPERATOR REDEPLOYED", (130, 240, 150), 1.5)
            elif self.ac130_t <= 0 and not self.match_over:
                self._handle_player(dt, keys, wm, mbtns, ui_block)

        for v in self.vehicles:
            if v.alive:
                self._update_vehicle(v, dt)
        for w in self.worms:
            if w.alive:
                if w is not self.player and w.is_bot and not self.match_over:
                    self._update_bot(w, dt)
                self._update_worm(w, dt)

        if self.mode == "SANDBOX" and self.auto_respawn:
            for w in self.worms:
                if not w.alive and w.team == "enemy":
                    w.ai_t += dt
                    if w.ai_t >= 2.8:
                        w.ai_t, w.alive, w.hp = 0.0, True, w.max_hp
                        w.x, w.y = w.sx, float(self.terrain.find_top_y(int(w.sx)) - 24)
                        w.vx, w.vy, w.grounded, w.chute = 0.0, 0.0, False, True
        elif self.mode == "TEAM10V10" and not self.match_over:
            aa = sum(1 for w in self.worms if w.alive and w.team == "player")
            ae = sum(1 for w in self.worms if w.alive and w.team == "enemy")
            for w in self.worms:
                if not w.alive and w is not self.player:
                    w.ai_t += dt
                    if w.ai_t >= 3.2:
                        if w.team == "player" and self.allies_tix > aa:
                            w.ai_t, w.alive, w.hp = 0.0, True, w.max_hp
                            w.x = random.uniform(160, 740)
                            w.y, w.vx, w.vy, w.grounded, w.chute = float(self.terrain.find_top_y(int(w.x)) - 90), 0.0, 0.0, False, True
                            aa += 1
                        elif w.team == "enemy" and self.enemy_tix > ae:
                            w.ai_t, w.alive, w.hp = 0.0, True, w.max_hp
                            w.x = random.uniform(1800, 2560)
                            w.y, w.vx, w.vy, w.grounded, w.chute = float(self.terrain.find_top_y(int(w.x)) - 90), 0.0, 0.0, False, True
                            ae += 1
            if self.enemy_tix <= 0 and ae == 0:
                self.match_over, self.winner = True, "ALLIES"
            elif self.allies_tix <= 0 and aa == 0:
                self.match_over, self.winner = True, "OPFOR"

        self.vehicles = [v for v in self.vehicles if v.alive]
        self.props = [p for p in self.props if p.alive]
        self._update_props(dt)
        self._update_projs(dt)
        self._update_airstrikes(dt)
        self._update_nukes(dt)
        self._update_parts(dt)
        self._update_cam(dt, mpos, mbtns, ww, wh)

    def _handle_player(self, dt: float, keys: pygame.key.ScancodeWrapper, wm: tuple[float, float], mbtns: tuple[bool, bool, bool], ui_block: bool) -> None:
        p = self.player
        assert p is not None
        md = (-1 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else 0) + (1 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0)
        up = keys[pygame.K_w] or keys[pygame.K_UP] or keys[pygame.K_SPACE]
        dn = keys[pygame.K_s] or keys[pygame.K_DOWN]
        sh = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]

        if p.vid is not None:
            v = self._find_v(p.vid)
            if v and v.alive:
                if v.driver_id == p.id:
                    v.tang = math.atan2(wm[1] - (v.y - 10), wm[0] - v.x)
                    if v.kind in ("tank", "ifv"):
                        if v.grounded:
                            v.vx += (md * (170.0 if v.kind == "tank" else 225.0) - v.vx) * min(1.0, dt * 6.5)
                            if md != 0:
                                v.facing = md
                        if not ui_block and not self.designator:
                            if mbtns[0]:
                                self.fire_vehicle(v, False, wm, "player", p.id)
                            if mbtns[2]:
                                self.fire_vehicle(v, True, wm, "player", p.id)
                    elif v.kind == "buggy":
                        v.boost = sh and v.fuel > 0 and md != 0
                        v.fuel = max(0.0, v.fuel - dt * 42.0) if v.boost else min(100.0, v.fuel + dt * 18.0)
                        if v.boost and random.random() < 0.7:
                            self.parts.append(Particle(v.x - v.facing * 26, v.y + 4, -v.facing * 120, random.uniform(-20, 20), 0.16, 0.16, 5, (255, 160, 50), "spark"))
                        if v.grounded:
                            v.vx += (md * (510.0 if v.boost else 360.0) - v.vx) * min(1.0, dt * 8.0)
                            if md != 0:
                                v.facing = md
                            if up:
                                v.vy, v.grounded = -225.0, False
                        else:
                            v.vx += md * 120.0 * dt
                        if not ui_block and not self.designator and mbtns[0]:
                            self.fire_vehicle(v, False, wm, "player", p.id)
                    elif v.kind == "apache":
                        v.vx = clamp((v.vx + md * 460.0 * dt) * max(0.0, 1.0 - dt * 1.35), -360.0, 360.0)
                        v.facing = md if md != 0 else (1 if math.cos(v.tang) >= 0 else -1)
                        if up:
                            v.vy, v.grounded = v.vy - 520.0 * dt, False
                        elif dn:
                            v.vy += 420.0 * dt
                        else:
                            v.vy = (v.vy + 38.0 * dt) * max(0.0, 1.0 - dt * 2.8)
                        v.vy = clamp(v.vy, -290.0, 290.0)
                        v.ang += (clamp(v.vx * 0.065, -22.0, 22.0) - v.ang) * min(1.0, dt * 6.0)
                        if not ui_block and not self.designator:
                            if mbtns[0]:
                                self.fire_vehicle(v, False, wm, "player", p.id)
                            if mbtns[2]:
                                self.fire_vehicle(v, True, wm, "player", p.id)
                elif not ui_block and not self.designator and mbtns[0]:
                    # Firing personal weapon from IFV passenger port
                    self.fire_worm(p, wm)
                return
            p.vid = None

        spd = p.cls.speed
        if p.grounded:
            p.vx = md * spd
            if md != 0:
                p.walk += dt * (spd * 0.075); p.facing = md
            if up:
                p.vy, p.vx, p.grounded = -345.0, md * (spd * 1.15), False
        else:
            p.vx = clamp(p.vx + md * (190.0 if p.chute else 280.0) * dt, -360.0, 360.0)
            if sh and p.vy > 20 and not p.chute:
                p.chute = True
            if dn and p.chute:
                p.chute = False

        p.aim = math.atan2(wm[1] - (p.y - 4), wm[0] - p.x)
        if md == 0 or not p.grounded:
            p.facing = 1 if math.cos(p.aim) >= 0 else -1
        if self.designator:
            return

        sp = p.weap()
        if not ui_block:
            if sp.mode == "spin":
                if mbtns[0] and p.rld <= 0:
                    p.spinup = min(sp.spin, p.spinup + dt)
                    p.spin_cd -= dt
                    if p.spin_cd <= 0:
                        p.spin_cd = 0.11; self.sound.play("spin", 0.65)
                    if p.spinup >= sp.spin:
                        self.fire_worm(p, wm)
                else:
                    p.spinup = max(0.0, p.spinup - dt * 1.4)
            elif sp.mode == "charge":
                if mbtns[0] and p.cd <= 0 and p.rld <= 0:
                    p.charging = True; p.ct = min(1.0, p.ct + dt * 1.15)
                    if p.ct >= 1.0:
                        self.fire_worm(p, wm, 1.0); p.charging, p.ct = False, 0.0
                elif p.charging and not mbtns[0]:
                    self.fire_worm(p, wm, max(0.32, p.ct)); p.charging, p.ct = False, 0.0
            elif sp.mode in ("auto", "beam") and mbtns[0]:
                self.fire_worm(p, wm)
            elif sp.mode in ("semi", "lock") and mbtns[0] and p.cd <= 0:
                self.fire_worm(p, wm); p.cd = max(p.cd, 0.22)
        else:
            p.charging, p.ct, p.spinup = False, 0.0, max(0.0, p.spinup - dt * 2.0)

    def _update_bot(self, w: Worm, dt: float) -> None:
        best_t, best_d = None, 99999.0
        for tw in self.worms:
            if tw.alive and tw.team != w.team:
                if (d := math.hypot(tw.x - w.x, tw.y - w.y)) < best_d:
                    best_d, best_t = d, tw
        if not best_t:
            return
        dx, dy = best_t.x - w.x, best_t.y - w.y
        w.facing, w.aim = (1 if dx >= 0 else -1), math.atan2(dy - 10, dx)

        if w.vid is not None:
            v = self._find_v(w.vid)
            if v and v.alive:
                if v.driver_id == w.id:
                    if v.kind == "apache":
                        v.vx = clamp(((best_t.x + math.sin(self.time * 0.6 + w.id) * 260) - v.x) * 1.3, -180, 180)
                        v.vy = clamp(((290.0 + math.cos(self.time + w.id) * 55) - v.y) * 1.8, -120, 120)
                        v.facing, v.grounded = 1 if dx >= 0 else -1, False
                        if best_d < 850 and random.random() < (0.045 if w.team == "enemy" else 0.07):
                            self.fire_vehicle(v, False, (best_t.x + random.uniform(-75, 75), best_t.y + random.uniform(-40, 40)), w.team, w.id)
                    else:
                        v.vx = w.facing * 105.0 if best_d > 520 else v.vx * 0.85
                        if best_d < 900 and random.random() < (0.016 if w.team == "enemy" else 0.025):
                            self.fire_vehicle(v, random.random() < 0.3, (best_t.x + random.uniform(-85, 85), best_t.y - best_d * 0.14), w.team, w.id)
                elif best_d < 620 and random.random() < 0.02:
                    self.fire_worm(w, (best_t.x + random.uniform(-110, 110), best_t.y + random.uniform(-40, 40)), 0.75)
                return
            w.vid = None

        w.ai_t -= dt
        easier = w.team == "enemy"
        if w.ai_t <= 0:
            w.ai_t = random.uniform(1.15, 2.1) if easier else random.uniform(0.7, 1.4)
            w.ai_dir = w.facing if best_d > 480 else (-w.facing if best_d < 170 else random.choice([-1, 0, 1]))
            if w.grounded and random.random() < 0.35:
                w.vy, w.grounded = -305.0, False
            if best_d < 780 and random.random() < (0.48 if easier else 0.72):
                usable = [i for i, wid in enumerate(w.cls.weapons) if wid != "torch"]
                if usable:
                    w.widx = random.choice(usable)
                spread = 140 if easier else 75
                self.fire_worm(w, (best_t.x + random.uniform(-spread, spread), best_t.y + random.uniform(-45, 25) - (best_d * 0.12 if w.weap().id in ("rpg", "grenade") else 0)), 0.76)
        if w.grounded:
            w.vx = w.ai_dir * (w.cls.speed * (0.52 if easier else 0.68))
            if w.ai_dir != 0:
                w.walk += dt * 7.5

    def _worm_col(self, x: float, y: float) -> bool:
        return self.terrain.mask.overlap(self.wmask, (round(x - 8), round(y - 13))) is not None

    def _update_worm(self, w: Worm, dt: float) -> None:
        w.cd, w.flash = max(0.0, w.cd - dt), max(0.0, w.flash - dt)
        if w.rld > 0:
            w.rld -= dt
            if w.rld <= 0:
                w.rld, w.ammo[w.widx] = 0.0, w.weap().mag
        if w.vid is not None:
            v = self._find_v(w.vid)
            if v and v.alive:
                w.x, w.y, w.vx, w.vy = v.x, v.y - 4, v.vx, v.vy
                return
            w.vid = None
        if self._worm_col(w.x, w.y):
            for up in range(1, 9):
                if not self._worm_col(w.x, w.y - up):
                    w.y -= up; break
        if w.grounded:
            if not self._worm_col(w.x, w.y + 3):
                w.grounded = False
            else:
                dx = w.vx * dt
                steps = max(1, int(abs(dx) / 2.0) + 1)
                for _ in range(steps):
                    nx, moved = clamp(w.x + dx / steps, 24.0, WORLD_W - 24.0), False
                    for climb in range(0, 11):
                        if not self._worm_col(nx, w.y - climb):
                            w.x, w.y, moved = nx, w.y - climb, True
                            if climb == 0:
                                for drop in range(1, 5):
                                    if self._worm_col(w.x, w.y + drop):
                                        w.y += drop - 1; break
                            break
                    if not moved:
                        w.vx = 0.0; break
        else:
            w.vy, w.vx = (min(w.vy + GRAVITY * 0.22 * dt, 105.0), w.vx + self.wind * 0.65 * dt) if w.chute else (w.vy + GRAVITY * dt, w.vx)
            dx, dy = w.vx * dt, w.vy * dt
            steps = max(1, int(math.hypot(dx, dy) / 3.0) + 1)
            sx, sy = dx / steps, dy / steps
            for _ in range(steps):
                nx = clamp(w.x + sx, 24.0, WORLD_W - 24.0)
                if not self._worm_col(nx, w.y):
                    w.x = nx
                elif abs(w.vx) > 130:
                    w.vx, sx = -w.vx * 0.42, -sx * 0.42
                else:
                    w.vx = 0.0
                if not self._worm_col(w.x, w.y + sy):
                    w.y += sy
                else:
                    if w.vy > 0:
                        ivy = w.vy; w.vy, w.vx, w.grounded, w.chute = 0.0, w.vx * 0.3, True, False
                        if ivy > 520 and not w.is_dummy:
                            self._dmg_worm(w, (ivy - 520) * 0.14, "env", 0, "FALL")
                    else:
                        w.vy = -w.vy * 0.3
                    break
        if w.y >= WATER_Y:
            self._splash(w.x); self._dmg_worm(w, 9999.0, "env", 0, "DROWNED")

    def _update_vehicle(self, v: Vehicle, dt: float) -> None:
        v.cd1, v.cd2 = max(0.0, v.cd1 - dt), max(0.0, v.cd2 - dt)
        v.rotor += dt * (28.0 if v.driver_id is not None or not v.grounded else 3.0)
        if v.hp < v.max_hp * 0.35:
            v.smk -= dt
            if v.smk <= 0:
                v.smk = 0.09
                self.parts.append(Particle(v.x + random.uniform(-14, 14), v.y - 10, self.wind * 0.2, -55, 0.7, 0.7, 8, (55, 55, 55), "smoke", -20))

        # Auto-board nearby friendly AI infantry into Light IFV passenger seats
        if v.kind == "ifv" and v.driver_id is not None and v.total_crew() < v.max_seats:
            for fw in self.worms:
                if fw.alive and fw.is_bot and fw.team == v.team and fw.vid is None and math.hypot(fw.x - v.x, fw.y - v.y) < 46:
                    fw.vid = v.id; v.passengers.append(fw.id)
                    if v.total_crew() >= v.max_seats:
                        break

        if v.driver_id is not None and v.kind in ("tank", "buggy", "ifv") and abs(v.vx) > 95:
            if drv := self._find_w(v.driver_id):
                for ew in self.worms:
                    if ew.alive and ew.team != drv.team and ew.vid is None and abs(ew.x - v.x) < 34 and abs(ew.y - v.y) < 22:
                        self._dmg_worm(ew, 120.0, drv.team, drv.id, "ROADKILL"); ew.vy, ew.vx = -210, v.vx * 1.1

        if v.kind == "apache":
            gy = self.terrain.surface_y_near(int(v.x), int(v.y + 40), 20, 120)
            if gy is not None and v.driver_id is not None and random.random() < 0.45:
                self.parts.append(Particle(v.x + random.uniform(-32, 32), gy - 2, random.uniform(-90, 90), -20, 0.32, 0.32, 6, (165, 150, 130), "smoke"))
            if v.driver_id is None and not v.grounded:
                v.vy += GRAVITY * 0.55 * dt; v.vx *= max(0.0, 1.0 - dt * 1.2)
            v.x = clamp(v.x + v.vx * dt, 45.0, WORLD_W - 45.0)
            ny = v.y + v.vy * dt
            if self.terrain.is_solid(int(v.x), int(ny + 18)) or self.terrain.is_solid(int(v.x - 18), int(ny + 16)) or self.terrain.is_solid(int(v.x + 18), int(ny + 16)):
                if math.hypot(v.vx, v.vy) > 250:
                    self._dmg_veh(v, (math.hypot(v.vx, v.vy) - 220) * 0.35, "env", 0, "CRASH")
                if v.vy > 0:
                    v.vy, v.vx, v.grounded, v.ang = 0.0, v.vx * 0.82, True, v.ang * 0.85
            elif self.terrain.is_solid(int(v.x), int(ny - 14)):
                v.vy = abs(v.vy) * 0.3 + 20.0
            else:
                v.y = max(32.0, ny)
                if v.vy < -5:
                    v.grounded = False
        else:
            hw, hh = (28, 18) if v.kind == "tank" else ((26, 17) if v.kind == "ifv" else (22, 14))
            if v.chute:
                v.vy, v.vx = min(v.vy + GRAVITY * 0.25 * dt, 110.0), v.vx + self.wind * 0.2 * dt
            elif not v.grounded:
                v.vy += GRAVITY * dt
            nx = clamp(v.x + v.vx * dt, 40.0, WORLD_W - 40.0)
            if abs(v.vx) > 1:
                px = int(nx + (hw if v.vx > 0 else -hw))
                if self.terrain.is_solid(px, int(v.y - 12)) and self.terrain.is_solid(px, int(v.y - 20)):
                    v.vx = 0.0
                else:
                    v.x = nx
            if not v.grounded:
                v.y += v.vy * dt; v.ang *= 0.96
            lg, rg, cg = self.terrain.surface_y_near(int(v.x - hw + 6), int(v.y + hh), 20, 22), self.terrain.surface_y_near(int(v.x + hw - 6), int(v.y + hh), 20, 22), self.terrain.surface_y_near(int(v.x), int(v.y + hh), 20, 22)
            if lg is not None or rg is not None or cg is not None:
                ly, ry = (lg if lg is not None else (cg if cg is not None else rg)), (rg if rg is not None else (cg if cg is not None else lg))
                assert ly is not None and ry is not None
                ty = (ly + ry) * 0.5 - hh + 2
                if v.y >= ty - 4 or v.grounded:
                    v.y, v.vy, v.grounded, v.chute = ty, 0.0, True, False
                    v.ang += (clamp(math.degrees(math.atan2(ry - ly, (hw - 6) * 2)), -40.0, 40.0) - v.ang) * min(1.0, dt * 12.0)
            else:
                v.grounded = False
                if v.driver_id is None:
                    v.vx *= max(0.0, 1.0 - dt * 0.5)
            if v.driver_id is None and v.grounded:
                v.vx *= max(0.0, 1.0 - dt * 6.0)
        if v.y >= WATER_Y:
            self._splash(v.x); self._dmg_veh(v, 9999.0, "env", 0, "SUNK")

    def _update_props(self, dt: float) -> None:
        for pr in list(self.props):
            if not pr.alive:
                continue
            pr.vy, pr.vx = (min(pr.vy + GRAVITY * 0.25 * dt, 95.0), pr.vx + self.wind * 0.45 * dt) if pr.chute else ((pr.vy + GRAVITY * dt, pr.vx) if not pr.grounded else (pr.vy, pr.vx))
            pr.x = clamp(pr.x + pr.vx * dt, 24.0, WORLD_W - 24.0)
            ny = pr.y + pr.vy * dt
            gy = self.terrain.surface_y_near(int(pr.x), int(ny + 12), 12, 12)
            if gy is not None and ny + 12 >= gy:
                pr.y, pr.vy, pr.vx, pr.grounded, pr.chute = float(gy - 12), 0.0, pr.vx * 0.4, True, False
            else:
                pr.y = ny
                if not self.terrain.is_solid(int(pr.x), int(pr.y + 15)):
                    pr.grounded = False
            if pr.y >= WATER_Y:
                self._splash(pr.x); pr.alive = False
            if pr.kind in ("crate", "care_pkg") and self.player and self.player.alive and math.hypot(self.player.x - pr.x, self.player.y - pr.y) < 36:
                pr.alive = False; self.sound.play("reload", 1.0); self.player.hp = self.player.max_hp
                for i, wid in enumerate(self.player.cls.weapons):
                    self.player.ammo[i] = WEAPONS[wid].mag
                if pr.kind == "care_pkg":
                    roll = random.choice(["armor", "airstrike", "ac130", "buggy"])
                    if roll == "armor":
                        self.player.armor = 100.0; self.announce("CARE PACKAGE: +100 ARMOR!", (110, 235, 255), 2.2)
                    elif roll in ("airstrike", "ac130"):
                        self.unlocked_streaks.add(roll); self.announce(f"CARE PACKAGE: {roll.upper()} READY!", (255, 190, 70), 2.2)
                    else:
                        self.spawn_vehicle("buggy", self.player.x + 110, True, "player"); self.announce("CARE PACKAGE: DUNE BUGGY!", (130, 240, 140), 2.2)
                else:
                    self.player.armor = min(100.0, self.player.armor + 40.0)
                    self.texts.append(FloatTxt(self.player.x, self.player.y - 30, "+AMMO +HP +ARMOR", (120, 255, 145)))

    def _update_projs(self, dt: float) -> None:
        for pr in list(self.projs):
            if not pr.alive:
                continue
            pr.age += dt
            if pr.stuck:
                if pr.svid and (v := self._find_v(pr.svid)) and v.alive:
                    pr.x, pr.y = v.x + pr.soff[0], v.y + pr.soff[1]
                else:
                    pr.stuck, pr.svid = False, None
                continue
            if pr.fuse > 0:
                pr.fuse -= dt
                if pr.fuse <= 0:
                    pr.alive = False; self.explode(pr.x, pr.y, pr.cr, pr.br, pr.dmg, pr.kb, pr.oteam, pr.oid, pr.wname); continue
            if pr.kind == "homing" and pr.tref is not None:
                tt, tid = pr.tref
                tgt = self._find_v(tid) if tt == "vehicle" else self._find_w(tid)
                if tgt and tgt.alive:
                    ca = math.atan2(pr.vy, pr.vx)
                    diff = (math.atan2(tgt.y - pr.y, tgt.x - pr.x) - ca + math.pi) % math.tau - math.pi
                    na, spd = ca + clamp(diff, -5.4 * dt, 5.4 * dt), math.hypot(pr.vx, pr.vy)
                    pr.vx, pr.vy = math.cos(na) * spd, math.sin(na) * spd
                else:
                    pr.tref = None

            pr.vx += self.wind * pr.wind * 2.4 * dt
            pr.vy += GRAVITY * pr.grav * dt
            if pr.kind in ("rocket", "homing", "tank_he", "airstrike_bomb") and random.random() < 0.78:
                self.parts.append(Particle(pr.x, pr.y, -pr.vx * 0.05, -pr.vy * 0.05, 0.25, 0.25, 4, (205, 205, 205), "smoke"))

            px0, py0, dx, dy = pr.x, pr.y, pr.vx * dt, pr.vy * dt
            steps = max(1, int(math.hypot(dx, dy) / 5.0) + 1)
            sx, sy, hit = dx / steps, dy / steps, False
            for _ in range(steps):
                pr.x, pr.y = pr.x + sx, pr.y + sy
                if pr.x < 0 or pr.x >= WORLD_W or pr.y >= WATER_Y:
                    if pr.y >= WATER_Y:
                        self._splash(pr.x)
                    pr.alive, hit = False, True; break
                for w in self.worms:
                    if not w.alive or w.vid is not None or (w.id == pr.oid and pr.age < 0.14) or (w.team == pr.oteam and self.mode == "TEAM10V10"):
                        continue
                    if abs(pr.x - w.x) <= w.hw + 2 and abs(pr.y - w.y) <= w.hh + 2:
                        if pr.kind == "grenade":
                            pr.vx, pr.vy = -pr.vx * 0.45, -abs(pr.vy) * 0.45 - 60; continue
                        if pr.kind == "c4":
                            pr.vx, pr.vy, pr.stuck, hit = 0.0, 0.0, True, True; break
                        if pr.br > 0:
                            pr.alive = False; self.explode(pr.x, pr.y, pr.cr, pr.br, pr.dmg, pr.kb, pr.oteam, pr.oid, pr.wname)
                        else:
                            pr.alive = False
                            hs = (pr.y < w.y - 3) and pr.kind == "bullet"
                            dv = safe_norm(pygame.Vector2(pr.vx, pr.vy))
                            w.vx, w.vy = w.vx + dv.x * pr.kb, w.vy + dv.y * pr.kb - 35
                            self._dmg_worm(w, pr.dmg * (1.85 if hs else 1.0), pr.oteam, pr.oid, pr.wname, hs)
                        hit = True; break
                if hit:
                    break
                for v in self.vehicles:
                    if not v.alive or (v.driver_id == pr.oid and pr.age < 0.14) or (v.team == pr.oteam and self.mode == "TEAM10V10"):
                        continue
                    vw, vh = (32, 18) if v.kind != "buggy" else (26, 15)
                    if abs(pr.x - v.x) <= vw and abs(pr.y - v.y) <= vh:
                        if pr.kind == "c4":
                            pr.stuck, pr.svid, pr.soff, pr.vx, pr.vy, hit = True, v.id, (pr.x - v.x, pr.y - v.y), 0.0, 0.0, True; break
                        if pr.kind == "grenade":
                            pr.vy, pr.vx = -abs(pr.vy) * 0.5 - 40, -pr.vx * 0.5; continue
                        aa = pr.aa if v.kind == "apache" else 1.0
                        if pr.br > 0:
                            pr.alive = False; self.explode(pr.x, pr.y, pr.cr, pr.br, pr.dmg * aa, pr.kb, pr.oteam, pr.oid, pr.wname)
                        else:
                            pr.alive = False
                            self._dmg_veh(v, pr.dmg * pr.ap * (0.45 if pr.kind == "bullet" else 1.0), pr.oteam, pr.oid, pr.wname)
                            for _ in range(4):
                                self.parts.append(Particle(pr.x, pr.y, random.uniform(-100, 100), random.uniform(-100, 40), 0.15, 0.15, 3, (255, 235, 130), "spark"))
                        hit = True; break
                if hit:
                    break
                for prop in self.props:
                    if prop.alive and prop.kind == "barrel" and abs(pr.x - prop.x) <= 13 and abs(pr.y - prop.y) <= 16:
                        if pr.br > 0:
                            pr.alive = False; self.explode(pr.x, pr.y, pr.cr, pr.br, pr.dmg, pr.kb, pr.oteam, pr.oid, pr.wname)
                        else:
                            pr.alive = False; prop.hp -= pr.dmg
                            if prop.hp <= 0:
                                prop.alive = False; self.explode(prop.x, prop.y, 40, 88, 95, 420, pr.oteam, pr.oid, "Fuel Barrel")
                        hit = True; break
                if hit:
                    break
                if self.terrain.is_solid(int(pr.x), int(pr.y)):
                    if pr.kind == "grenade":
                        n = self.terrain.get_normal(pr.x, pr.y)
                        vel = pygame.Vector2(pr.vx, pr.vy)
                        refl = vel - 2 * vel.dot(n) * n
                        pr.vx, pr.vy, pr.x, pr.y, pr.bounces = refl.x * 0.56, refl.y * 0.56, pr.x + n.x * 3, pr.y + n.y * 3, pr.bounces + 1
                        if pr.bounces <= 5 and vel.length() > 80:
                            self.sound.play("bounce", 0.45)
                        hit = True; break
                    elif pr.kind == "c4":
                        pr.stuck, pr.vx, pr.vy, hit = True, 0.0, 0.0, True; break
                    elif pr.kind == "nuke_bomb":
                        pr.alive, hit = False, True; self.explode(pr.x, pr.y, 185, 390, 420, 900, pr.oteam, pr.oid, "TACTICAL NUKE", True); break
                    elif pr.br > 0:
                        pr.alive, hit = False, True; self.explode(pr.x, pr.y, pr.cr, pr.br, pr.dmg, pr.kb, pr.oteam, pr.oid, pr.wname); break
                    else:
                        pr.alive, hit = False, True
                        if pr.cr > 0:
                            self.terrain.carve_crater(pr.x, pr.y, pr.cr)
                        break
            if pr.kind in ("bullet", "tank_ap", "ifv_ap", "he_round", "ac130_40", "ac130_105"):
                self.tracers.append(Tracer(px0, py0, pr.x, pr.y, 0.09, 0.09, pr.col, 3 if pr.kind in ("tank_ap", "ac130_105") else 2))
            if pr.age > 12.0 and not pr.stuck:
                pr.alive = False
        self.projs = [p for p in self.projs if p.alive]

    def _update_airstrikes(self, dt: float) -> None:
        kept, pid = [], self.player.id if self.player else 0
        for a in self.airstrikes:
            a["x"] += a["vx"] * dt; a["cd"] -= dt
            if abs(a["x"] - a["tx"]) < 240 and a["left"] > 0 and a["cd"] <= 0:
                a["left"] -= 1; a["cd"] = 0.065
                self.projs.append(Projectile("airstrike_bomb", a["x"], a["y"] + 12, a["vx"] * 0.28 + random.uniform(-35, 35), 160, 95, 44, 90, 400, "player", pid, "AIRSTRIKE", 0.85, col=(255, 160, 70)))
            if -260 <= a["x"] <= WORLD_W + 260:
                kept.append(a)
        self.airstrikes = kept

    def _update_nukes(self, dt: float) -> None:
        kept, pid = [], self.player.id if self.player else 0
        for n in self.nukes:
            n["t"] -= dt; n["cd"] -= dt
            if n["cd"] <= 0 and n["t"] > 0.6:
                n["cd"] = 0.9; self.sound.play("siren", 0.85)
            if n["t"] <= 0:
                self.projs.append(Projectile("nuke_bomb", n["x"], 15, 0, 980, 420, 185, 390, 900, "player", pid, "TACTICAL NUKE", 0.45, col=(255, 80, 95)))
            else:
                kept.append(n)
        self.nukes = kept

    def _splash(self, x: float) -> None:
        self.sound.play("exp_s", 0.4)
        for _ in range(14):
            lf = random.uniform(0.4, 0.8)
            self.parts.append(Particle(x + random.uniform(-12, 12), WATER_Y - 2, random.uniform(-110, 110), random.uniform(-240, -60), lf, lf, random.uniform(3, 6), (150, 215, 255), "water", 580))

    def _update_parts(self, dt: float) -> None:
        for p in self.parts:
            p.life -= dt; p.vy += p.grav * dt; p.x += p.vx * dt; p.y += p.vy * dt
        self.parts = [p for p in self.parts if p.life > 0]
        for t in self.tracers:
            t.life -= dt
        self.tracers = [t for t in self.tracers if t.life > 0]
        for f in self.texts:
            f.life -= dt; f.y -= 46 * dt
        self.texts = [f for f in self.texts if f.life > 0]

    def _update_cam(self, dt: float, mp: tuple[int, int], mb: tuple[bool, bool, bool], ww: int, wh: int) -> None:
        if self.ac130_t > 0:
            tx, ty = self.cam_x + (mp[0] - ww * 0.5) * 0.65 * dt * 3.0, self.cam_y + (mp[1] - wh * 0.5) * 0.45 * dt * 3.0
        elif self.player:
            tgt = self._find_v(self.player.vid) if self.player.vid else self.player
            fx, fy = (tgt.x, tgt.y) if tgt else (self.player.x, self.player.y)
            ads = self.player.vid is None and self.player.weap().id == "sniper" and mb[2]
            lf = 0.55 if ads else 0.22
            tx, ty = fx + (mp[0] - ww * 0.5) * lf - ww * 0.5, fy + (mp[1] - wh * 0.5) * lf - wh * 0.54
        else:
            tx, ty = self.cam_x, self.cam_y
        tx, ty = clamp(tx, 0.0, max(0.0, float(WORLD_W - ww))), clamp(ty, 0.0, max(0.0, float(WORLD_H - wh)))
        lerp = 1.0 - math.exp(-7.5 * dt)
        self.cam_x += (tx - self.cam_x) * lerp; self.cam_y += (ty - self.cam_y) * lerp

    def get_preview(self, wm: tuple[float, float]) -> list[tuple[float, float]]:
        p = self.player
        if not p or not p.alive or self.uav_t <= 0:
            return []
        if p.vid is not None:
            v = self._find_v(p.vid)
            if not v or v.kind != "tank":
                return []
            a = math.atan2(wm[1] - (v.y - 10), wm[0] - v.x)
            px, py, vx, vy, gs, ws = v.x + math.cos(a) * 44, (v.y - 14) + math.sin(a) * 44, math.cos(a) * 1140, math.sin(a) * 1140, 0.65, 0.2
        else:
            sp = p.weap()
            if sp.id not in ("rpg", "grenade"):
                return []
            a = math.atan2(wm[1] - (p.y - 4), wm[0] - p.x)
            spd = sp.spd * (max(0.32, p.ct) if p.charging else 0.85)
            px, py, vx, vy, gs, ws = p.x + math.cos(a) * 16, (p.y - 4) + math.sin(a) * 16, math.cos(a) * spd, math.sin(a) * spd, sp.grav, sp.wind
        pts = [(px, py)]
        for _ in range(70):
            vx += self.wind * ws * 2.4 * 0.032; vy += GRAVITY * gs * 0.032; px += vx * 0.032; py += vy * 0.032; pts.append((px, py))
            if px < 0 or px >= WORLD_W or py >= WATER_Y or self.terrain.is_solid(int(px), int(py)):
                break
        return pts

    # --------------------------------------------------------------------------
    # RENDER
    # --------------------------------------------------------------------------

    def render(self, screen: pygame.Surface, fonts: dict[str, pygame.font.Font], mp: tuple[int, int]) -> None:
        ww, wh = screen.get_size()
        ox = random.uniform(-self.shake, self.shake) if self.shake > 0.2 else 0.0
        oy = random.uniform(-self.shake, self.shake) if self.shake > 0.2 else 0.0
        cx, cy = clamp(self.cam_x + ox, 0.0, max(0.0, float(WORLD_W - ww))), clamp(self.cam_y + oy, 0.0, max(0.0, float(WORLD_H - wh)))
        self.terrain.draw_bg(screen, cx, cy, ww, wh)
        sw, sh = min(ww, WORLD_W - int(cx)), min(wh, WORLD_H - int(cy))
        if sw > 0 and sh > 0:
            screen.blit(self.terrain.surf, (0, 0), area=pygame.Rect(int(cx), int(cy), sw, sh))

        wm = (mp[0] + cx, mp[1] + cy)
        if self.player and self.player.alive and self.ac130_t <= 0:
            if self.player.vid is None and self.player.weap().id == "sniper":
                ads = pygame.mouse.get_pressed()[2]
                ang = math.atan2(wm[1] - (self.player.y - 4), wm[0] - self.player.x)
                rx, ry = self.player.x + math.cos(ang) * 18, (self.player.y - 4) + math.sin(ang) * 18
                for _ in range(180 if ads else 130):
                    rx, ry = rx + math.cos(ang) * 8.0, ry + math.sin(ang) * 8.0
                    if rx < 0 or rx >= WORLD_W or ry >= WATER_Y or self.terrain.is_solid(int(rx), int(ry)):
                        break
                pygame.draw.line(screen, (255, 65, 65), (self.player.x + math.cos(ang) * 18 - cx, self.player.y - 4 + math.sin(ang) * 18 - cy), (rx - cx, ry - cy), 2 if ads else 1)
            for i in range(1, len(pv := self.get_preview(wm)), 2):
                pygame.draw.circle(screen, (95, 240, 255), (int(pv[i][0] - cx), int(pv[i][1] - cy)), 2)

        for pr in self.props:
            sx, sy = pr.x - cx, pr.y - cy
            if pr.chute:
                pygame.draw.line(screen, (220, 220, 220), (sx, sy - 10), (sx - 18, sy - 38), 1)
                pygame.draw.line(screen, (220, 220, 220), (sx, sy - 10), (sx + 18, sy - 38), 1)
                pygame.draw.arc(screen, (235, 225, 200), (sx - 22, sy - 54, 44, 32), 0, math.pi, 5)
            if pr.kind == "barrel":
                pygame.draw.rect(screen, (195, 42, 42), (sx - 10, sy - 14, 20, 28), border_radius=3)
                pygame.draw.rect(screen, (240, 200, 60), (sx - 10, sy - 4, 20, 6))
            else:
                pygame.draw.rect(screen, (72, 118, 66) if pr.kind == "crate" else (48, 128, 175), (sx - 13, sy - 12, 26, 24), border_radius=3)
                pygame.draw.rect(screen, (235, 205, 80) if pr.kind == "care_pkg" else (190, 210, 140), (sx - 13, sy - 12, 26, 24), 2, border_radius=3)

        for v in self.vehicles:
            self._draw_veh(screen, v, cx, cy, fonts["xs"])
        for w in self.worms:
            if w.alive and w.vid is None:
                self._draw_worm(screen, w, cx, cy, fonts["sm"])
        for tr in self.tracers:
            a = clamp(tr.life / max(1e-5, tr.max_life), 0.0, 1.0)
            pygame.draw.line(screen, safe_col((tr.col[0] * a, tr.col[1] * a, tr.col[2] * a)), (tr.x0 - cx, tr.y0 - cy), (tr.x1 - cx, tr.y1 - cy), tr.w)
        for pr in self.projs:
            sx, sy = pr.x - cx, pr.y - cy
            if pr.kind in ("bullet", "he_round", "ifv_ap"):
                pygame.draw.circle(screen, pr.col, (int(sx), int(sy)), 2 if pr.kind == "bullet" else 3)
            elif pr.kind in ("rocket", "homing", "tank_he", "tank_ap", "airstrike_bomb", "nuke_bomb"):
                ang = math.atan2(pr.vy, pr.vx); ca, sa = math.cos(ang), math.sin(ang); ln = 18 if pr.kind == "nuke_bomb" else 11
                pygame.draw.line(screen, pr.col, (sx - ca * ln, sy - sa * ln), (sx + ca * ln * 0.5, sy + sa * ln * 0.5), 5 if pr.kind == "nuke_bomb" else 4)
            elif pr.kind == "grenade":
                pygame.draw.circle(screen, (72, 118, 62), (int(sx), int(sy)), 5)
            elif pr.kind == "c4":
                pygame.draw.rect(screen, (72, 78, 74), (sx - 5, sy - 4, 10, 8))
                pygame.draw.circle(screen, (255, 50, 50) if int(self.time * 8) % 2 == 0 else (120, 20, 20), (int(sx), int(sy)), 2)

        for a in self.airstrikes:
            pts = [(a["x"] - cx + 38 * a["dir"], a["y"] - cy + 2), (a["x"] - cx - 18 * a["dir"], a["y"] - cy - 10), (a["x"] - cx - 34 * a["dir"], a["y"] - cy - 16), (a["x"] - cx - 26 * a["dir"], a["y"] - cy), (a["x"] - cx - 32 * a["dir"], a["y"] - cy + 8), (a["x"] - cx + 16 * a["dir"], a["y"] - cy + 8)]
            pygame.draw.polygon(screen, (95, 104, 116), pts)

        if self.lock_tgt is not None:
            tt, tid = self.lock_tgt
            tgt = self._find_v(tid) if tt == "vehicle" else self._find_w(tid)
            if tgt and tgt.alive:
                tx, ty, lk = tgt.x - cx, tgt.y - cy, self.lock_p >= 0.98
                rad, col = int(38 - 18 * self.lock_p), ((255, 65, 65) if lk else (255, 225, 80))
                pygame.draw.rect(screen, col, (tx - rad, ty - rad, rad * 2, rad * 2), 2)
                lb = fonts["xs"].render("LOCKED" if lk else "LOCKING", True, col)
                screen.blit(lb, (tx - lb.get_width() // 2, ty - rad - 16))

        for pt in self.parts:
            sx, sy = pt.x - cx, pt.y - cy
            if -80 <= sx <= ww + 80 and -80 <= sy <= wh + 80:
                t = clamp(1.0 - (pt.life / max(1e-5, pt.max_life)), 0.0, 1.0)
                if pt.kind == "shockwave":
                    draw_alpha_circle(screen, (*pt.col, int(200 * (1.0 - t))), (sx, sy), int(pt.size + (pt.end_s - pt.size) * t), 3)
                elif pt.kind == "smoke":
                    draw_alpha_circle(screen, (*pt.col, int(155 * (1.0 - t))), (sx, sy), max(2, int(pt.size * (0.7 + t * 0.9))))
                else:
                    pygame.draw.circle(screen, safe_col(pt.col), (int(sx), int(sy)), max(1, int(pt.size * (1.0 - t * 0.4))))

        if (wsy := WATER_Y - cy) < wh:
            draw_alpha_rect(screen, (*self.terrain.palette["water"], 175), (0, int(wsy), ww, max(1, int(wh - wsy))))
            wpts = [(wx, wsy + math.sin((wx + cx) * 0.04 + self.time * 3.8) * 4.0) for wx in range(0, ww + 20, 20)]
            if len(wpts) >= 2:
                pygame.draw.lines(screen, (175, 225, 255), False, wpts, 3)

        for ft in self.texts:
            lb = fonts["sm"].render(ft.txt, True, ft.col); lb.set_alpha(int(255 * clamp(ft.life, 0.0, 1.0)))
            screen.blit(lb, (ft.x - cx - lb.get_width() * 0.5, ft.y - cy))
        if self.flash_a > 1:
            draw_alpha_rect(screen, (255, 245, 225, int(clamp(self.flash_a, 0, 230))), (0, 0, ww, wh))

    def _draw_worm(self, screen: pygame.Surface, w: Worm, cx: float, cy: float, f_sm: pygame.font.Font) -> None:
        sx, sy = w.x - cx, w.y - cy
        if sx < -50 or sx > screen.get_width() + 50:
            return
        if w.chute:
            pygame.draw.line(screen, (220, 220, 220), (sx - 4, sy - 10), (sx - 20, sy - 38), 1)
            pygame.draw.line(screen, (220, 220, 220), (sx + 4, sy - 10), (sx + 20, sy - 38), 1)
            pygame.draw.arc(screen, (110, 165, 105), (sx - 24, sy - 56, 48, 34), 0, math.pi, 6)
        bob = math.sin(w.walk) * 2.0 if (w.grounded and abs(w.vx) > 8) else 0.0
        skin = (255, 255, 255) if w.flash > 0 else (w.cls.skin if w.team == "player" else (218, 145, 132))
        gear = w.cls.gear if w.team == "player" else (138, 54, 48)
        sw = 1.18 if w.cid == "nightcrawler" else 1.0
        pygame.draw.circle(screen, skin, (int(sx - w.facing * 7), int(sy + 8 - bob * 0.5)), 5)
        pygame.draw.ellipse(screen, skin, (sx - 7 * sw, sy - 11 + bob * 0.4, 14 * sw, 23))
        pygame.draw.rect(screen, gear, (sx - 6 * sw, sy - 2 + bob * 0.4, 12 * sw, 11), border_radius=2)
        ex = sx + w.facing * 3
        pygame.draw.circle(screen, (255, 255, 255), (int(ex), int(sy - 5 + bob * 0.4)), 3)
        pygame.draw.circle(screen, (20, 20, 20), (int(ex + w.facing), int(sy - 5 + bob * 0.4)), 1)
        pygame.draw.arc(screen, gear, (sx - 8, sy - 15 + bob * 0.4, 16, 14), 0, math.pi, 6)
        if not w.is_dummy:
            ca, sa, wid = math.cos(w.aim), math.sin(w.aim), w.weap().id
            gx, gy = sx + ca * 4, sy + 1 + sa * 4
            pygame.draw.line(screen, (55, 62, 70) if wid == "minigun" else (42, 46, 52), (gx, gy), (gx + ca * (21 if wid in ("minigun", "sniper", "stinger", "rpg") else 15), gy + sa * (21 if wid in ("minigun", "sniper", "stinger", "rpg") else 15)), 6 if wid == "minigun" else 4)
        if w.hp < w.max_hp or self.uav_t > 0 or w is self.player:
            pygame.draw.rect(screen, (20, 22, 26), (sx - 16, sy - 25, 32, 6))
            pygame.draw.rect(screen, (90, 230, 120) if w.team == "player" else (235, 75, 75), (sx - 15, sy - 24, int(30 * clamp(w.hp / w.max_hp, 0, 1)), 4))
        # Clear "V" marker over the player's own worm!
        if w is self.player:
            by = sy - 35 + math.sin(self.time * 5.0) * 2.5
            v_lbl = f_sm.render("V", True, (255, 235, 60))
            pygame.draw.polygon(screen, (255, 235, 60), [(sx - 6, by - 2), (sx + 6, by - 2), (sx, by + 5)])
            screen.blit(v_lbl, (sx - v_lbl.get_width() // 2, by - 20))
        if self.uav_t > 0 and w.team == "enemy":
            pygame.draw.polygon(screen, (255, 75, 75), [(sx, sy - 34), (sx + 5, sy - 29), (sx, sy - 24), (sx - 5, sy - 29)], 2)

    def _draw_veh(self, screen: pygame.Surface, v: Vehicle, cx: float, cy: float, f_xs: pygame.font.Font) -> None:
        sx, sy = v.x - cx, v.y - cy
        if sx < -120 or sx > screen.get_width() + 120:
            return
        rad = math.radians(v.ang)
        if v.chute:
            pygame.draw.line(screen, (220, 220, 220), (sx - 18, sy - 14), (sx - 34, sy - 56), 1)
            pygame.draw.line(screen, (220, 220, 220), (sx + 18, sy - 14), (sx + 34, sy - 56), 1)
            pygame.draw.arc(screen, (215, 200, 155), (sx - 40, sy - 78, 80, 44), 0, math.pi, 7)
        tint = (128, 76, 68) if v.team == "enemy" else ((96, 108, 76) if v.kind == "tank" else ((130, 155, 110) if v.kind == "ifv" else ((138, 128, 92) if v.kind == "buggy" else (74, 86, 72))))
        if v.kind == "tank":
            pygame.draw.polygon(screen, (42, 44, 46), rot_pts([(-30, 4), (30, 4), (26, 17), (-26, 17)], sx, sy, rad))
            pygame.draw.polygon(screen, tint, rot_pts([(-28, -6), (26, -6), (31, 6), (-30, 6)], sx, sy, rad))
            tx, ty = rot_pts([(0, -12)], sx, sy, rad)[0]
            pygame.draw.line(screen, (68, 74, 62), (tx, ty), (tx + math.cos(v.tang) * 42, ty + math.sin(v.tang) * 42), 6)
            pygame.draw.circle(screen, tint, (int(tx), int(ty)), 12)
        elif v.kind == "ifv":
            pygame.draw.polygon(screen, tint, rot_pts([(-28, -9), (16, -9), (28, 0), (26, 10), (-28, 10)], sx, sy, rad))
            pygame.draw.polygon(screen, (45, 52, 48), rot_pts([(-28, -9), (16, -9), (28, 0), (26, 10), (-28, 10)], sx, sy, rad), 2)
            for wx in (-18, 0, 18):
                wp = rot_pts([(wx, 12)], sx, sy, rad)[0]
                pygame.draw.circle(screen, (32, 34, 38), (int(wp[0]), int(wp[1])), 6)
            tx, ty = rot_pts([(-2, -13)], sx, sy, rad)[0]
            pygame.draw.line(screen, (52, 58, 54), (tx, ty), (tx + math.cos(v.tang) * 32, ty + math.sin(v.tang) * 32), 4)
            pygame.draw.circle(screen, tint, (int(tx), int(ty)), 8)
            cr_lbl = f_xs.render(f"{v.total_crew()}/3", True, (220, 240, 220))
            screen.blit(cr_lbl, (sx - cr_lbl.get_width() // 2, sy - 48))
        elif v.kind == "buggy":
            pygame.draw.polygon(screen, tint, rot_pts([(-22, -6), (12, -8), (24, 0), (24, 7), (-23, 7)], sx, sy, rad))
            for wx in (-15, 15):
                wp = rot_pts([(wx, 9)], sx, sy, rad)[0]
                pygame.draw.circle(screen, (32, 34, 38), (int(wp[0]), int(wp[1])), 7)
            tx, ty = rot_pts([(0, -12)], sx, sy, rad)[0]
            pygame.draw.line(screen, (42, 46, 50), (tx, ty), (tx + math.cos(v.tang) * 23, ty + math.sin(v.tang) * 23), 4)
        elif v.kind == "apache":
            f = v.facing
            pygame.draw.line(screen, (48, 52, 56), *rot_pts([(-18, 16), (18, 16)], sx, sy, rad), 3)
            pygame.draw.polygon(screen, tint, rot_pts([(-38 * f, -4), (-14 * f, -2), (-14 * f, 4), (-38 * f, 2)], sx, sy, rad))
            pygame.draw.polygon(screen, tint, rot_pts([(-18, -8), (16, -8), (24, 3), (12, 10), (-18, 8)], sx, sy, rad))
            pygame.draw.polygon(screen, (95, 155, 185), rot_pts([(2 * f, -7), (16 * f, -7), (22 * f, 2), (2 * f, 2)], sx, sy, rad))
            span = 46 * abs(math.cos(v.rotor)) + 8
            pygame.draw.line(screen, (30, 34, 38), *rot_pts([(-span, -15), (span, -15)], sx, sy, rad), 3)
            gx, gy = rot_pts([(14 * f, 8)], sx, sy, rad)[0]
            pygame.draw.line(screen, (40, 42, 46), (gx, gy), (gx + math.cos(v.tang) * 18, gy + math.sin(v.tang) * 18), 3)

        pygame.draw.rect(screen, (18, 20, 24), (sx - 29, sy - 35, 58, 7))
        pygame.draw.rect(screen, (245, 80, 75) if v.team == "enemy" else (90, 220, 140), (sx - 28, sy - 34, int(56 * clamp(v.hp / v.max_hp, 0, 1)), 5))
        if self.player and self.player.vid == v.id:
            by = sy - 54 + math.sin(self.time * 5.0) * 2.5
            pygame.draw.polygon(screen, (255, 235, 60), [(sx - 6, by), (sx + 6, by), (sx, by + 7)])


# ==============================================================================
# UI, RADIAL MENUS, SANDBOX DRAWER & GAME LOOP
# ==============================================================================


class UIButton:
    def __init__(self, rect: pygame.Rect, label: str, sub: str = "", accent: tuple[int, int, int] = (235, 185, 65), enabled: bool = True) -> None:
        self.rect, self.label, self.sub, self.accent, self.enabled = rect, label, sub, accent, enabled

    def is_hovered(self, pos: tuple[int, int]) -> bool:
        return self.enabled and self.rect.collidepoint(pos)

    def draw(self, screen: pygame.Surface, fonts: dict[str, pygame.font.Font], pos: tuple[int, int]) -> None:
        hov = self.is_hovered(pos)
        bg = (26, 30, 36, 195) if not self.enabled else ((42, 54, 62, 235) if hov else (22, 28, 34, 215))
        border = (64, 70, 80) if not self.enabled else (self.accent if hov else (85, 98, 110))
        fg = (120, 128, 138) if not self.enabled else ((255, 255, 255) if hov else (225, 232, 238))
        draw_alpha_rect(screen, bg, (self.rect.x, self.rect.y, self.rect.w, self.rect.h), 6)
        pygame.draw.rect(screen, border, self.rect, 2 if hov else 1, border_radius=6)
        if hov:
            pygame.draw.rect(screen, self.accent, (self.rect.x + 2, self.rect.y + 6, 4, self.rect.h - 12), border_radius=2)
        lbl = fonts["md"].render(self.label, True, fg)
        if self.sub:
            screen.blit(lbl, (self.rect.x + 14, self.rect.y + 6))
            screen.blit(fonts["xs"].render(self.sub, True, self.accent if self.enabled else (110, 115, 122)), (self.rect.x + 14, self.rect.y + 29))
        else:
            screen.blit(lbl, (self.rect.centerx - lbl.get_width() // 2, self.rect.centery - lbl.get_height() // 2))


def get_radial_selection(items: list[tuple[str, str, str, tuple[int, int, int], bool]], center: tuple[int, int], mpos: tuple[int, int]) -> Optional[int]:
    dx, dy = mpos[0] - center[0], mpos[1] - center[1]
    if math.hypot(dx, dy) < 34:
        return None
    ang = (math.atan2(dy, dx) + math.pi * 0.5) % math.tau
    return int(ang / (math.tau / len(items))) % len(items)


def draw_radial_menu(screen: pygame.Surface, fonts: dict[str, pygame.font.Font], title: str, items: list[tuple[str, str, str, tuple[int, int, int], bool]], center: tuple[int, int], mpos: tuple[int, int]) -> Optional[int]:
    cx, cy = center
    sel = get_radial_selection(items, center, mpos)
    draw_alpha_circle(screen, (14, 18, 24, 215), (cx, cy), 192)
    pygame.draw.circle(screen, (95, 115, 130), (cx, cy), 192, 2)
    pygame.draw.circle(screen, (60, 75, 88), (cx, cy), 34, 1)

    step = math.tau / len(items)
    for i, (_, name, cost, col, avail) in enumerate(items):
        a_mid = -math.pi * 0.5 + (i + 0.5) * step
        a_edge = -math.pi * 0.5 + i * step
        pygame.draw.line(screen, (55, 68, 80), (cx + math.cos(a_edge) * 34, cy + math.sin(a_edge) * 34), (cx + math.cos(a_edge) * 192, cy + math.sin(a_edge) * 192), 1)
        ix, iy = cx + math.cos(a_mid) * 118, cy + math.sin(a_mid) * 118
        if sel == i:
            draw_alpha_circle(screen, (*col, 85), (ix, iy), 52)
            pygame.draw.circle(screen, col, (int(ix), int(iy)), 52, 2)
        nm_col = col if avail else (115, 120, 128)
        nl = fonts["sm"].render(name, True, (255, 255, 255) if sel == i else nm_col)
        cl = fonts["xs"].render(cost, True, (130, 245, 150) if avail else (195, 95, 95))
        screen.blit(nl, (ix - nl.get_width() // 2, iy - 16))
        screen.blit(cl, (ix - cl.get_width() // 2, iy + 6))

    tl = fonts["xs"].render(title, True, (235, 225, 150))
    screen.blit(tl, (cx - tl.get_width() // 2, cy - 220))
    return sel


class GameHUD:
    def __init__(self, world: GameWorld) -> None:
        self.world = world
        self.hotbar: list[pygame.Rect] = []
        self.top_btns: list[tuple[str, pygame.Rect]] = []
        self.sb_btns: list[tuple[str, pygame.Rect, str, tuple[int, int, int]]] = []
        self.sb_rect = pygame.Rect(14, 54, 290, 520)
        if s := pygame.display.get_surface():
            self.layout(*s.get_size())

    def layout(self, ww: int, wh: int) -> None:
        self.top_btns, x = [], 14
        if self.world.mode == "SANDBOX":
            self.top_btns.append(("sb", pygame.Rect(x, 12, 136, 32))); x += 144
        self.top_btns.extend([("mute", pygame.Rect(x, 12, 92, 32)), ("pause", pygame.Rect(x + 98, 12, 90, 32))])
        wc = len(self.world.player.cls.weapons) if self.world.player else 4
        hx0 = (ww - (wc * 68 + (wc - 1) * 6)) // 2
        self.hotbar = [pygame.Rect(hx0 + i * 74, wh - 68, 68, 56) for i in range(wc)]
        self.sb_rect = pygame.Rect(14, 54, 290, min(530, wh - 150))
        bx, y = 24, 82
        self.sb_btns = [
            ("e_earth", pygame.Rect(bx, y, 132, 26), "+ ENEMY EARTH", (220, 145, 105)),
            ("e_agresti", pygame.Rect(bx + 138, y, 132, 26), "+ ENEMY AGRESTI", (145, 225, 185)),
            ("e_fallax", pygame.Rect(bx, y + 32, 132, 26), "+ ENEMY FALLAX", (185, 215, 135)),
            ("e_night", pygame.Rect(bx + 138, y + 32, 132, 26), "+ ENEMY HEAVY", (215, 125, 155)),
            ("v_buggy", pygame.Rect(bx, y + 70, 132, 26), "+ BUGGY", (220, 195, 110)),
            ("v_tank", pygame.Rect(bx + 138, y + 70, 132, 26), "+ M1A2 TANK", (130, 190, 110)),
            ("v_ifv", pygame.Rect(bx, y + 102, 132, 26), "+ LIGHT IFV", (175, 205, 145)),
            ("v_apache", pygame.Rect(bx + 138, y + 102, 132, 26), "+ CHOPPER", (110, 215, 250)),
            ("p_barrel", pygame.Rect(bx, y + 134, 132, 26), "+ FUEL BARREL", (235, 100, 70)),
            ("p_crate", pygame.Rect(bx + 138, y + 134, 132, 26), "+ CARE PACKAGE", (110, 225, 150)),
            ("tog_ai", pygame.Rect(bx, y + 174, 270, 26), "", (245, 105, 105)),
            ("tog_ammo", pygame.Rect(bx, y + 204, 270, 26), "", (95, 210, 255)),
            ("tog_free", pygame.Rect(bx, y + 234, 270, 26), "", (255, 200, 80)),
            ("tog_god", pygame.Rect(bx, y + 264, 270, 26), "", (140, 240, 145)),
            ("wind", pygame.Rect(bx, y + 300, 270, 26), "", (145, 225, 255)),
            ("biome", pygame.Rect(bx, y + 330, 270, 26), "", (225, 195, 115)),
            ("demolish", pygame.Rect(bx, y + 366, 270, 28), "DEMOLISH MAP!", (255, 115, 70)),
            ("reset", pygame.Rect(bx, y + 398, 270, 28), "RESET BATTLEFIELD", (245, 185, 75)),
        ]

    def over_ui(self, pos: tuple[int, int]) -> bool:
        return any(r.collidepoint(pos) for _, r in self.top_btns) or any(r.collidepoint(pos) for r in self.hotbar) or (self.world.mode == "SANDBOX" and self.world.sandbox_open and self.sb_rect.collidepoint(pos))

    def click(self, pos: tuple[int, int], btn: int) -> Optional[str]:
        if btn != 1:
            return None
        w = self.world
        for act, r in self.top_btns:
            if r.collidepoint(pos):
                w.sound.play("ui", 0.8)
                if act == "sb":
                    w.sandbox_open = not w.sandbox_open
                elif act == "mute":
                    w.sound.muted = not w.sound.muted
                elif act == "pause":
                    return "pause"
                return "ui"
        if w.player and w.player.alive and w.player.vid is None:
            for idx, r in enumerate(self.hotbar):
                if r.collidepoint(pos):
                    w.player.widx, w.player.charging, w.player.rld, w.player.spinup = idx, False, 0.0, 0.0
                    w.sound.play("ui", 0.7); return "ui"
        if w.mode == "SANDBOX" and w.sandbox_open and self.sb_rect.collidepoint(pos):
            ww, _ = pygame.display.get_surface().get_size()
            sx = clamp(w.cam_x + ww * 0.65 + random.uniform(-45, 45), 100, WORLD_W - 100)
            vx = clamp((w.player.x if w.player else 300) + (w.player.facing if w.player else 1) * 145, 90, WORLD_W - 90)
            for act, r, _, _ in self.sb_btns:
                if r.collidepoint(pos):
                    w.sound.play("ui", 0.85)
                    emap = {"e_earth": "earth", "e_agresti": "agresti", "e_fallax": "fallax", "e_night": "nightcrawler"}
                    if act in emap:
                        w.spawn_worm("enemy", sx, emap[act], is_bot=w.ai_hostile, is_dummy=not w.ai_hostile)
                    elif act.startswith("v_"):
                        w.spawn_vehicle(act[2:], vx, drop=(act != "v_apache"))
                    elif act == "p_barrel":
                        w.spawn_prop("barrel", sx)
                    elif act == "p_crate":
                        w.spawn_prop("care_pkg", vx, True)
                    elif act == "tog_ai":
                        w.ai_hostile = not w.ai_hostile
                        for ew in w.worms:
                            if ew.team == "enemy":
                                ew.is_bot, ew.is_dummy = w.ai_hostile, not w.ai_hostile
                    elif act == "tog_ammo":
                        w.inf_ammo = not w.inf_ammo
                    elif act == "tog_free":
                        w.free_streaks = w.free_vehicles = not w.free_streaks
                    elif act == "tog_god":
                        w.god_mode = not w.god_mode
                    elif act == "wind":
                        m = ["DYNAMIC", "CALM", "GALE"]; w.wind_mode = m[(m.index(w.wind_mode) + 1) % 3]; w._pick_wind()
                    elif act == "biome":
                        bl = list(BIOMES.keys()); w.reset_map(bl[(bl.index(w.biome) + 1) % len(bl)])
                    elif act == "demolish":
                        w.demolish_map()
                    elif act == "reset":
                        w.reset_map()
                    return "ui"
            return "ui"
        return None

    def draw(self, screen: pygame.Surface, fonts: dict[str, pygame.font.Font], mp: tuple[int, int], radial: Optional[str]) -> None:
        ww, wh = screen.get_size(); self.layout(ww, wh); w = self.world
        if w.ac130_t > 0:
            draw_alpha_rect(screen, (20, 48, 30, 45), (0, 0, ww, wh))
            pygame.draw.rect(screen, (110, 240, 140), (24, 54, ww - 48, wh - 134), 2)
            t = fonts["lg"].render(f"AC-130 GUNSHIP  |  {w.ac130_t:04.1f}s  |  [LMB] 105MM  [RMB] 40MM", True, (130, 255, 160))
            screen.blit(t, (ww // 2 - t.get_width() // 2, 66))

        for act, r in self.top_btns:
            hov, active = r.collidepoint(mp), (act == "sb" and w.sandbox_open) or (act == "mute" and w.sound.muted)
            draw_alpha_rect(screen, (45, 78, 56, 225) if active else ((44, 54, 62, 220) if hov else (20, 24, 30, 200)), (r.x, r.y, r.w, r.h), 5)
            pygame.draw.rect(screen, (120, 240, 140) if active else ((235, 185, 65) if hov else (85, 96, 108)), r, 1, border_radius=5)
            lb = fonts["xs"].render({"sb": "[TAB] SANDBOX", "mute": "AUDIO: OFF" if w.sound.muted else "AUDIO: ON", "pause": "[ESC] MENU"}[act], True, (235, 240, 245))
            screen.blit(lb, (r.centerx - lb.get_width() // 2, r.centery - lb.get_height() // 2))

        cx, pw = ww // 2, (470 if w.mode == "TEAM10V10" else 390)
        draw_alpha_rect(screen, (18, 22, 28, 210), (cx - pw // 2, 10, pw, 46), 6)
        pygame.draw.rect(screen, (80, 94, 106), (cx - pw // 2, 10, pw, 46), 1, border_radius=6)
        wv = int(round(w.wind))
        wt = "CALM" if abs(wv) < 3 else (f"<< {abs(wv)}kt" if wv < 0 else f"{abs(wv)}kt >>")
        wl = fonts["xs"].render(f"WIND: {wt}", True, (135, 225, 255))
        screen.blit(wl, (cx - wl.get_width() // 2, 14))
        screen.blit(fonts["xs"].render(f"SCORE: {w.score}", True, (245, 210, 90)), (cx - pw // 2 + 12, 14))
        screen.blit(fonts["xs"].render(f"BM: {w.profile.bm}", True, (130, 235, 255)), (cx - pw // 2 + 12, 33))
        sl = fonts["xs"].render(f"STREAK: {w.streak}", True, (130, 240, 145))
        screen.blit(sl, (cx + pw // 2 - sl.get_width() - 12, 14))
        if w.mode == "TEAM10V10":
            tk = fonts["xs"].render(f"ALLIES {w.allies_tix}  vs  {w.enemy_tix} OPFOR", True, (255, 195, 110))
            screen.blit(tk, (cx - tk.get_width() // 2, 33))

        mx, my = ww - 234, 12
        screen.blit(w.terrain.minimap, (mx, my))
        sxs, sys_ = 220.0 / WORLD_W, 100.0 / WORLD_H
        pygame.draw.rect(screen, (220, 235, 245), (mx + int(w.cam_x * sxs), my + int(w.cam_y * sys_), max(8, int(ww * sxs)), max(6, int(wh * sys_))), 1)
        for v in w.vehicles:
            if v.alive:
                pygame.draw.rect(screen, (255, 85, 85) if v.team == "enemy" else (95, 215, 255), (mx + int(v.x * sxs) - 2, my + int(v.y * sys_) - 2, 4, 4))
        for ew in w.worms:
            if ew.alive and ew.team == "enemy":
                pygame.draw.circle(screen, (255, 65, 65) if w.uav_t > 0 else (200, 90, 90), (mx + int(ew.x * sxs), my + int(ew.y * sys_)), 3 if w.uav_t > 0 else 2)
        if w.player and w.player.alive:
            pygame.draw.circle(screen, (95, 255, 130), (mx + int(w.player.x * sxs), my + int(w.player.y * sys_)), 3)

        for idx, (k, we, vi, _) in enumerate(w.killfeed[:4]):
            ky = my + 108 + idx * 20; kl = fonts["xs"].render(f"{k} [{we}] {vi}", True, (240, 240, 240))
            draw_alpha_rect(screen, (16, 20, 24, 175), (ww - kl.get_width() - 24, ky, kl.get_width() + 12, 18), 3)
            screen.blit(kl, (ww - kl.get_width() - 18, ky + 1))

        if p := w.player:
            bx, by = 14, wh - 86
            draw_alpha_rect(screen, (18, 22, 28, 215), (bx, by, 266, 74), 6)
            pygame.draw.rect(screen, (85, 98, 112), (bx, by, 266, 74), 1, border_radius=6)
            av = w._find_v(p.vid) if p.vid else None
            if av and av.alive:
                screen.blit(fonts["sm"].render(av.name, True, (115, 225, 255)), (bx + 10, by + 6))
                pygame.draw.rect(screen, (36, 40, 46), (bx + 10, by + 28, 246, 12), border_radius=3)
                pygame.draw.rect(screen, (90, 225, 145), (bx + 10, by + 28, int(246 * clamp(av.hp / av.max_hp, 0, 1)), 12), border_radius=3)
                hint = {"tank": "[LMB] HE  [RMB] AP  [E] EXIT", "ifv": "[LMB] 20MM AP [RMB] MG [E] EXIT", "apache": "[LMB] 30MM [RMB] LOCK [E] EXIT", "buggy": "[LMB] .50 [SHIFT] NITRO [E] EXIT"}[av.kind]
                screen.blit(fonts["xs"].render(hint, True, (225, 235, 240)), (bx + 10, by + 48))
            else:
                screen.blit(fonts["sm"].render(f"{p.cls.name.upper()} ({int(p.hp)}/{int(p.max_hp)})", True, (130, 240, 150)), (bx + 10, by + 6))
                pygame.draw.rect(screen, (36, 40, 46), (bx + 10, by + 28, 246, 12), border_radius=3)
                pygame.draw.rect(screen, (90, 235, 130) if p.hp > p.max_hp * 0.3 else (245, 75, 75), (bx + 10, by + 28, int(246 * clamp(p.hp / p.max_hp, 0, 1)), 12), border_radius=3)
                screen.blit(fonts["xs"].render(f"{'BLAST RES 40%' if p.cls.resist > 0 else '[SHIFT] CHUTE'} | [E] BOARD", True, (215, 225, 235)), (bx + 10, by + 48))

            if p.alive and p.vid is None:
                if p.charging or (p.weap().id == "minigun" and p.spinup > 0.02):
                    frac = p.ct if p.charging else clamp(p.spinup / p.weap().spin, 0, 1)
                    cx0, cy0 = ww // 2 - 110, wh - 92
                    draw_alpha_rect(screen, (16, 20, 24, 210), (cx0 - 2, cy0 - 2, 224, 16), 4)
                    pygame.draw.rect(screen, safe_col((255, 220 - 140 * frac, 60)), (cx0, cy0, int(220 * frac), 12), border_radius=3)
                for idx, r in enumerate(self.hotbar):
                    sp, sel = WEAPONS[p.cls.weapons[idx]], (p.widx == idx)
                    draw_alpha_rect(screen, (46, 62, 74, 235) if sel else (20, 24, 30, 200), (r.x, r.y, r.w, r.h), 5)
                    pygame.draw.rect(screen, sp.col if sel else (78, 90, 102), r, 2 if sel else 1, border_radius=5)
                    screen.blit(fonts["xs"].render(str(idx + 1), True, (165, 175, 185)), (r.x + 4, r.y + 3))
                    nm = fonts["xs"].render(sp.short, True, sp.col if sel else (220, 225, 230))
                    am = fonts["xs"].render("INF" if w.inf_ammo else ("RLD" if (sel and p.rld > 0) else str(p.ammo[idx])), True, (160, 225, 175))
                    screen.blit(nm, (r.centerx - nm.get_width() // 2, r.y + 19)); screen.blit(am, (r.centerx - am.get_width() // 2, r.y + 37))

        # Radial menu hint badges bottom-right
        rx0, ry0 = ww - 235, wh - 74
        draw_alpha_rect(screen, (18, 22, 28, 210), (rx0, ry0, 220, 62), 6)
        pygame.draw.rect(screen, (85, 98, 112), (rx0, ry0, 220, 62), 1, border_radius=6)
        screen.blit(fonts["xs"].render("[HOLD F] VEHICLE RADIAL", True, (130, 240, 155)), (rx0 + 12, ry0 + 10))
        screen.blit(fonts["xs"].render("[HOLD O] KILLSTREAK RADIAL", True, (255, 195, 85)), (rx0 + 12, ry0 + 34))

        if w.mode == "SANDBOX" and w.sandbox_open:
            pr = self.sb_rect
            draw_alpha_rect(screen, (16, 20, 26, 238), (pr.x, pr.y, pr.w, pr.h), 8)
            pygame.draw.rect(screen, (110, 225, 145), pr, 2, border_radius=8)
            screen.blit(fonts["sm"].render("SANDBOX SPAWNER [TAB]", True, (130, 245, 155)), (pr.x + 12, pr.y + 7))
            dyn = {"tog_ai": f"ENEMY AI: {'HOSTILE' if w.ai_hostile else 'PASSIVE DUMMY'}", "tog_ammo": f"INFINITE AMMO: {'ON' if w.inf_ammo else 'OFF'}", "tog_free": f"FREE CALL-INS: {'ON' if w.free_streaks else 'OFF'}", "tog_god": f"GOD MODE: {'ON' if w.god_mode else 'OFF'}", "wind": f"WIND: {w.wind_mode}", "biome": f"BIOME: {w.biome}"}
            for act, r, sl, col in self.sb_btns:
                if r.bottom > pr.bottom - 6:
                    continue
                hov = r.collidepoint(mp)
                draw_alpha_rect(screen, (38, 48, 58, 235) if hov else (24, 30, 38, 220), (r.x, r.y, r.w, r.h), 4)
                pygame.draw.rect(screen, col if hov else (75, 88, 100), r, 1, border_radius=4)
                lb = fonts["xs"].render(dyn.get(act, sl), True, col if (act.startswith("tog_") or hov) else (230, 235, 240))
                screen.blit(lb, (r.centerx - lb.get_width() // 2, r.centery - lb.get_height() // 2))

        if w.banner_t > 0 and w.banner:
            bl = fonts["md"].render(w.banner, True, w.banner_col)
            draw_alpha_rect(screen, (14, 18, 24, int(195 * clamp(w.banner_t, 0, 1))), (ww // 2 - bl.get_width() // 2 - 15, 64, bl.get_width() + 30, 32), 5)
            screen.blit(bl, (ww // 2 - bl.get_width() // 2, 70))

        # Active Radial Overlay (F = Vehicles, O = Killstreaks)
        if radial == "vehicles":
            items = [(vc.kind, vc.name.split()[-1].upper(), "FREE" if w.free_vehicles else f"{vc.cost_score} SCORE", vc.col, w.free_vehicles or w.score >= vc.cost_score) for vc in VEHICLE_SPECS]
            draw_radial_menu(screen, fonts, "VEHICLE DROP (RELEASE [F] ON TARGET)", items, (ww // 2, wh // 2), mp)
        elif radial == "streaks":
            items = [(st.id, st.name.split()[0].upper(), "READY" if (w.free_streaks or st.id in w.unlocked_streaks) else f"{st.cost} KILLS", st.col, w.free_streaks or st.id in w.unlocked_streaks) for st in KILLSTREAKS]
            draw_radial_menu(screen, fonts, "KILLSTREAKS (RELEASE [O] ON TARGET)", items, (ww // 2, wh // 2), mp)
        elif not w.sandbox_open and not self.over_ui(mp) and not w.match_over:
            mxp, myp = mp
            col = (255, 85, 85) if w.designator else ((130, 255, 160) if w.ac130_t > 0 else (240, 250, 255))
            pygame.draw.circle(screen, col, (mxp, myp), 16 if w.designator else 2, 2 if w.designator else 0)
            for dx, dy in ((-14, 0), (6, 0), (0, -14), (0, 6)):
                pygame.draw.line(screen, col, (mxp + dx, myp + dy), (mxp + dx + (8 if dx else 0), myp + dy + (8 if dy else 0)), 2)
            if w.hm_t > 0:
                hc = (255, 75, 75) if w.hm_crit else (255, 255, 255)
                for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    pygame.draw.line(screen, hc, (mxp + sx * 5, myp + sy * 5), (mxp + sx * 13, myp + sy * 13), 2)


class MenuBackdrop:
    def __init__(self) -> None:
        self.t = 0.0
        self.embers = [[random.uniform(0, 1280), random.uniform(0, 720), random.uniform(18, 52), random.uniform(1.5, 3.5)] for _ in range(36)]

    def update(self, dt: float, ww: int, wh: int) -> None:
        self.t += dt
        for e in self.embers:
            e[0] += math.sin(self.t + e[1] * 0.02) * 18 * dt + 22 * dt; e[1] -= e[2] * dt
            if e[1] < -10 or e[0] > ww + 20:
                e[0], e[1] = random.uniform(-20, ww), wh + random.uniform(5, 40)

    def draw(self, screen: pygame.Surface) -> None:
        ww, wh = screen.get_size()
        for y in range(0, wh, 4):
            f = y / max(1, wh); pygame.draw.rect(screen, (int(14 + 34 * f), int(22 + 24 * f), int(34 + 18 * f)), (0, y, ww, 4))
        for idx, (col, base, amp, freq, spd) in enumerate([((22, 30, 38), wh * 0.65, 58, 0.004, 18), ((14, 18, 22), wh * 0.76, 42, 0.007, 34)]):
            pts = [(0, wh)] + [(x, base + math.sin((x + self.t * spd) * freq + idx) * amp) for x in range(0, ww + 24, 24)] + [(ww, wh)]
            pygame.draw.polygon(screen, col, pts)
        hx, hy = (self.t * 85) % (ww + 260) - 130, wh * 0.25 + math.sin(self.t * 1.4) * 14
        pygame.draw.ellipse(screen, (18, 24, 28), (hx - 24, hy - 8, 48, 16))
        span = 46 * abs(math.cos(self.t * 24)) + 8
        pygame.draw.line(screen, (26, 32, 36), (hx - span, hy - 13), (hx + span, hy - 13), 2)
        for e in self.embers:
            pygame.draw.circle(screen, (255, 165, 70), (int(e[0]), int(e[1])), int(e[3]))


class Game:
    def __init__(self) -> None:
        pygame.display.set_caption("WORMS: CALL OF DUTY v1.1")
        self.screen = pygame.display.set_mode((WIN_W, WIN_H), pygame.RESIZABLE)
        self.clock, self.sound, self.profile, self.backdrop = pygame.time.Clock(), SoundBank(), PlayerProfile(), MenuBackdrop()
        fn = "consolas,dejavusansmono,monospace"
        self.fonts = {k: pygame.font.SysFont(fn, sz, bold=True) for k, sz in [("xs", 13), ("sm", 16), ("md", 20), ("lg", 26), ("xl", 36), ("title", 54)]}
        self.cfg_biome, self.cfg_wind = "WARZONE HILLS", "DYNAMIC"
        self.state, self.paused, self.shop_msg, self.radial = "MENU", False, "", None
        self.world: Optional[GameWorld] = None
        self.hud: Optional[GameHUD] = None

    def start_match(self, mode: str) -> None:
        self.world = GameWorld(self.sound, self.profile, mode, self.cfg_biome, self.cfg_wind)
        self.hud = GameHUD(self.world)
        self.paused, self.radial, self.state = False, None, "PLAYING"
        self.sound.play("ui", 0.9)

    def _menu_btns(self, w: int, h: int) -> list[tuple[str, UIButton]]:
        bx, y0, gap = w // 2 - 210, max(165, int(h * 0.25)), 60
        cn = WORM_CLASSES[self.profile.selected].name
        return [
            ("team10", UIButton(pygame.Rect(bx, y0, 420, 50), "TEAM VS TEAM (10 vs 10)", "1 Kill = 1 Score & +5 BM | +15 BM / Vehicle", (255, 190, 75))),
            ("sandbox", UIButton(pygame.Rect(bx, y0 + gap, 420, 50), "SANDBOX (TRAINING GROUNDS)", "Singleplayer Testing Range [TAB] (No Rewards)", (120, 240, 145))),
            ("shop", UIButton(pygame.Rect(bx, y0 + 2 * gap, 420, 50), f"SHOP  (BM: {self.profile.bm})", "Buy Agresti-S (250), FallAX (350), Nightcrawler (500)", (115, 225, 255))),
            ("loadout", UIButton(pygame.Rect(bx, y0 + 3 * gap, 420, 50), f"LOADOUT  [{cn.upper()}]", "Select Active Worm Class", (180, 165, 255))),
            ("arsenal", UIButton(pygame.Rect(bx, y0 + 4 * gap, 420, 50), "ARSENAL & CONTROLS", "Vehicles, Radials [F]/[O], Weapons & Keybinds", (200, 215, 225))),
            ("settings", UIButton(pygame.Rect(bx, y0 + 5 * gap, 420, 50), "SETTINGS", f"Biome: {self.cfg_biome}  |  Wind: {self.cfg_wind}", (225, 200, 120))),
            ("quit", UIButton(pygame.Rect(bx, y0 + 6 * gap, 420, 50), "EXIT TO DESKTOP", "", (245, 95, 95))),
        ]

    def _class_cards(self, w: int, h: int, is_shop: bool) -> list[tuple[str, pygame.Rect, UIButton]]:
        order = ("earth", "agresti", "fallax", "nightcrawler")
        cw = min(285, (w - 90) // 4)
        x0 = w // 2 - (cw * 4 + 42) // 2
        res = []
        for i, wid in enumerate(order):
            sp, r = WORM_CLASSES[wid], pygame.Rect(x0 + i * (cw + 14), 145, cw, 370)
            owned, sel, can = wid in self.profile.unlocked, self.profile.selected == wid, self.profile.bm >= sp.cost_bm
            lbl = ("OWNED" if owned else (f"BUY ({sp.cost_bm} BM)" if can else f"LOCKED ({sp.cost_bm} BM)")) if is_shop else ("EQUIPPED" if sel else ("EQUIP" if owned else f"{sp.cost_bm} BM"))
            btn = UIButton(pygame.Rect(r.x + 14, r.bottom - 58, cw - 28, 42), lbl, "", (120, 240, 145) if (owned and is_shop) or (not is_shop and not sel and owned) else ((115, 235, 255) if sel else ((255, 200, 80) if can else (120, 125, 132))), enabled=(not owned and can) if is_shop else (owned and not sel))
            res.append((wid, r, btn))
        return res

    def _settings_btns(self, w: int, h: int) -> list[tuple[str, UIButton]]:
        bx, y0 = w // 2 - 240, 190
        return [
            ("biome", UIButton(pygame.Rect(bx, y0, 480, 52), f"BIOME: {self.cfg_biome}", "Click to cycle map theme", (130, 235, 150))),
            ("wind", UIButton(pygame.Rect(bx, y0 + 68, 480, 52), f"WIND MODE: {self.cfg_wind}", "Affects rockets, grenades & parachutes", (110, 215, 255))),
            ("audio", UIButton(pygame.Rect(bx, y0 + 136, 480, 52), f"AUDIO: {'MUTED' if self.sound.muted else 'ENABLED'}", "Press [M] anytime to toggle", (220, 175, 255))),
            ("back", UIButton(pygame.Rect(bx, y0 + 218, 480, 52), "BACK TO MAIN MENU", "", (240, 120, 100))),
        ]

    def _pause_btns(self, w: int, h: int) -> list[tuple[str, UIButton]]:
        bx, y0 = w // 2 - 170, h // 2 - 70
        return [("resume", UIButton(pygame.Rect(bx, y0, 340, 48), "RESUME MATCH", "", (120, 240, 145))), ("reset", UIButton(pygame.Rect(bx, y0 + 60, 340, 48), "RESTART", "", (245, 195, 80))), ("menu", UIButton(pygame.Rect(bx, y0 + 120, 340, 48), "MAIN MENU", "", (245, 95, 95)))]

    def run(self) -> None:
        while True:
            dt = min(self.clock.tick(60) / 1000.0, 0.05)
            ww, wh = self.screen.get_size()
            mpos, mbtns = pygame.mouse.get_pos(), pygame.mouse.get_pressed()
            combat_cursor = self.state == "PLAYING" and not self.paused and self.radial is None and self.world and self.hud and not self.world.match_over and not self.world.sandbox_open and not self.hud.over_ui(mpos)
            pygame.mouse.set_visible(not combat_cursor)

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit(); sys.exit(0)
                if self.state == "MENU" and ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    for tag, b in self._menu_btns(ww, wh):
                        if b.is_hovered(ev.pos):
                            self.sound.play("ui", 0.85)
                            if tag == "team10":
                                self.start_match("TEAM10V10")
                            elif tag == "sandbox":
                                self.start_match("SANDBOX")
                            elif tag in ("shop", "loadout", "arsenal", "settings"):
                                self.shop_msg, self.state = "", tag.upper()
                            elif tag == "quit":
                                pygame.quit(); sys.exit(0)
                elif self.state in ("SHOP", "LOADOUT", "ARSENAL"):
                    if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                        self.state = "MENU"
                    elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                        if pygame.Rect(ww // 2 - 140, wh - 68, 280, 46).collidepoint(ev.pos):
                            self.sound.play("ui", 0.8); self.state = "MENU"
                        elif self.state == "SHOP":
                            for wid, _, b in self._class_cards(ww, wh, True):
                                if b.is_hovered(ev.pos) and self.profile.buy_worm(wid):
                                    self.sound.play("reload", 1.0); self.shop_msg = f"UNLOCKED & EQUIPPED {WORM_CLASSES[wid].name.upper()}!"
                        elif self.state == "LOADOUT":
                            for wid, _, b in self._class_cards(ww, wh, False):
                                if b.is_hovered(ev.pos) and wid in self.profile.unlocked:
                                    self.profile.selected = wid; self.profile.save(); self.sound.play("ui", 0.9)
                elif self.state == "SETTINGS":
                    if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                        self.state = "MENU"
                    elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                        for tag, b in self._settings_btns(ww, wh):
                            if b.is_hovered(ev.pos):
                                self.sound.play("ui", 0.85)
                                if tag == "biome":
                                    bl = list(BIOMES.keys()); self.cfg_biome = bl[(bl.index(self.cfg_biome) + 1) % len(bl)]
                                elif tag == "wind":
                                    wm = ["DYNAMIC", "CALM", "GALE"]; self.cfg_wind = wm[(wm.index(self.cfg_wind) + 1) % 3]
                                elif tag == "audio":
                                    self.sound.muted = not self.sound.muted
                                elif tag == "back":
                                    self.state = "MENU"
                elif self.state == "PLAYING" and self.world and self.hud:
                    w = self.world
                    if ev.type == pygame.KEYDOWN:
                        if ev.key == pygame.K_m:
                            self.sound.muted = not self.sound.muted
                        elif ev.key == pygame.K_ESCAPE:
                            if self.radial:
                                self.radial = None
                            elif w.designator:
                                w.designator = None
                            elif w.sandbox_open:
                                w.sandbox_open = False
                            else:
                                self.paused = not self.paused
                        elif not self.paused and not w.match_over:
                            if ev.key == pygame.K_TAB and w.mode == "SANDBOX":
                                w.sandbox_open = not w.sandbox_open; self.sound.play("ui", 0.7)
                            elif ev.key == pygame.K_f:
                                self.radial = "vehicles"
                            elif ev.key == pygame.K_o:
                                self.radial = "streaks"
                            elif ev.key == pygame.K_e:
                                w.toggle_vehicle()
                            elif ev.key == pygame.K_g and w.player:
                                w.detonate_c4(w.player.id, w.player.team)
                            elif ev.key == pygame.K_r and w.player and w.player.vid is None:
                                sp = w.player.weap()
                                if w.player.ammo[w.player.widx] < sp.mag and w.player.rld <= 0:
                                    w.player.rld = sp.rld; self.sound.play("reload", 0.7)
                            elif pygame.K_1 <= ev.key <= pygame.K_7 and w.player and w.player.vid is None and (ev.key - pygame.K_1) < len(w.player.cls.weapons):
                                w.player.widx, w.player.charging, w.player.rld, w.player.spinup = ev.key - pygame.K_1, False, 0.0, 0.0
                                self.sound.play("ui", 0.55)
                    elif ev.type == pygame.KEYUP:
                        if ev.key == pygame.K_f and self.radial == "vehicles":
                            items = [(vc.kind, vc.name, "", vc.col, True) for vc in VEHICLE_SPECS]
                            if (idx := get_radial_selection(items, (ww // 2, wh // 2), mpos)) is not None:
                                w.call_in_and_enter_vehicle(VEHICLE_SPECS[idx].kind)
                            self.radial = None
                        elif ev.key == pygame.K_o and self.radial == "streaks":
                            items = [(st.id, st.name, "", st.col, True) for st in KILLSTREAKS]
                            if (idx := get_radial_selection(items, (ww // 2, wh // 2), mpos)) is not None:
                                w.activate_streak(KILLSTREAKS[idx].id)
                            self.radial = None
                    elif ev.type == pygame.MOUSEWHEEL and not self.paused and w.player and w.player.vid is None:
                        w.player.widx = (w.player.widx - ev.y) % len(w.player.cls.weapons)
                        w.player.charging, w.player.rld, w.player.spinup = False, 0.0, 0.0
                    elif ev.type == pygame.MOUSEBUTTONDOWN:
                        if self.paused or w.match_over:
                            if ev.button == 1:
                                for tag, b in self._pause_btns(ww, wh):
                                    if b.is_hovered(ev.pos):
                                        self.sound.play("ui", 0.85)
                                        if tag == "resume":
                                            self.paused = False
                                        elif tag == "reset":
                                            w.reset_map(); self.paused = False
                                        elif tag == "menu":
                                            self.paused, self.state = False, "MENU"
                        elif self.radial is None:
                            act = self.hud.click(ev.pos, ev.button)
                            if act == "pause":
                                self.paused = True
                            elif act is None:
                                if w.designator:
                                    if ev.button == 1:
                                        w.confirm_designator(ev.pos[0] + w.cam_x, ev.pos[1] + w.cam_y)
                                    elif ev.button == 3:
                                        w.designator = None
                                elif ev.button == 3 and w.player and w.player.vid is None and w.player.weap().id == "c4":
                                    w.detonate_c4(w.player.id, w.player.team)

            if self.state in ("MENU", "SHOP", "LOADOUT", "ARSENAL", "SETTINGS"):
                self.backdrop.update(dt, ww, wh); self.backdrop.draw(self.screen)
                if self.state == "MENU":
                    t = self.fonts["title"].render("WORMS: CALL OF DUTY", True, (245, 205, 85))
                    s = self.fonts["md"].render(f"BIO-MATERIAL: {self.profile.bm} BM   •   OPERATOR: {WORM_CLASSES[self.profile.selected].name.upper()}", True, (130, 235, 255))
                    self.screen.blit(self.fonts["title"].render("WORMS: CALL OF DUTY", True, (10, 12, 16)), (ww // 2 - t.get_width() // 2 + 3, 44))
                    self.screen.blit(t, (ww // 2 - t.get_width() // 2, 40)); self.screen.blit(s, (ww // 2 - s.get_width() // 2, 106))
                    for _, b in self._menu_btns(ww, wh):
                        b.draw(self.screen, self.fonts, mpos)
                elif self.state in ("SHOP", "LOADOUT"):
                    self._draw_shop(ww, wh, mpos, self.state == "SHOP")
                elif self.state == "ARSENAL":
                    self._draw_arsenal(ww, wh, mpos)
                else:
                    h = self.fonts["xl"].render("SETTINGS", True, (245, 205, 85))
                    self.screen.blit(h, (ww // 2 - h.get_width() // 2, 82))
                    for _, b in self._settings_btns(ww, wh):
                        b.draw(self.screen, self.fonts, mpos)
            elif self.state == "PLAYING" and self.world and self.hud:
                if not self.paused and not self.world.match_over:
                    ui_blk = self.hud.over_ui(mpos) or (self.radial is not None)
                    self.world.update(dt, pygame.key.get_pressed(), mpos, mbtns, ww, wh, ui_blk)
                self.world.render(self.screen, self.fonts, mpos)
                self.hud.draw(self.screen, self.fonts, mpos, self.radial)
                if self.paused or self.world.match_over:
                    draw_alpha_rect(self.screen, (10, 12, 16, 185), (0, 0, ww, wh))
                    if self.world.match_over:
                        win = self.world.winner == "ALLIES"
                        hd = self.fonts["xl"].render("VICTORY — ALLIES WIN!" if win else "DEFEAT — OPFOR WINS", True, (120, 245, 145) if win else (255, 95, 95))
                        st = self.fonts["md"].render(f"KILLS: {self.world.kills}  |  VEHICLES: {self.world.v_kills}  |  BM EARNED: +{self.world.bm_earned}", True, (240, 225, 130))
                        self.screen.blit(hd, (ww // 2 - hd.get_width() // 2, wh // 2 - 175)); self.screen.blit(st, (ww // 2 - st.get_width() // 2, wh // 2 - 120))
                    else:
                        pl = self.fonts["xl"].render("MATCH PAUSED", True, (245, 200, 85)); self.screen.blit(pl, (ww // 2 - pl.get_width() // 2, wh // 2 - 150))
                    for tag, b in self._pause_btns(ww, wh):
                        if not (self.world.match_over and tag == "resume"):
                            b.draw(self.screen, self.fonts, mpos)
            pygame.display.flip()

    def _draw_shop(self, w: int, h: int, mp: tuple[int, int], is_shop: bool) -> None:
        hdr = self.fonts["xl"].render(f"BIO-MATERIAL SHOP  |  {self.profile.bm} BM" if is_shop else "OPERATOR LOADOUT", True, (115, 225, 255) if is_shop else (180, 165, 255))
        self.screen.blit(hdr, (w // 2 - hdr.get_width() // 2, 34))
        sub = self.fonts["sm"].render(self.shop_msg if (is_shop and self.shop_msg) else "Team vs Team Rewards: 1 Kill = 5 BM  |  1 Destroyed Vehicle = 15 BM", True, (125, 250, 145) if (is_shop and self.shop_msg) else (220, 200, 120))
        self.screen.blit(sub, (w // 2 - sub.get_width() // 2, 92))
        for wid, r, btn in self._class_cards(w, h, is_shop):
            sp, sel = WORM_CLASSES[wid], (self.profile.selected == wid)
            draw_alpha_rect(self.screen, (20, 26, 34, 225), (r.x, r.y, r.w, r.h), 8)
            pygame.draw.rect(self.screen, (115, 235, 255) if (not is_shop and sel) else (85, 100, 114), r, 2 if (not is_shop and sel) else 1, border_radius=8)
            px, py = r.centerx, r.y + 58
            pygame.draw.ellipse(self.screen, sp.skin, (px - 13, py - 20, 26, 40))
            pygame.draw.rect(self.screen, sp.gear, (px - 12, py - 4, 24, 18), border_radius=3)
            pygame.draw.arc(self.screen, sp.gear, (px - 14, py - 26, 28, 22), 0, math.pi, 7)
            pygame.draw.circle(self.screen, (255, 255, 255), (px + 5, py - 9), 4); pygame.draw.circle(self.screen, (15, 15, 15), (px + 6, py - 9), 2)
            nm = self.fonts["md"].render(sp.name.upper(), True, (245, 210, 95))
            tg = self.fonts["xs"].render(f"({sp.tag})", True, (165, 180, 195))
            self.screen.blit(nm, (r.centerx - nm.get_width() // 2, r.y + 96)); self.screen.blit(tg, (r.centerx - tg.get_width() // 2, r.y + 122))
            for i, ln in enumerate([f"HP: {int(sp.hp)} | SPD: {'FAST' if sp.speed > 190 else ('SLOW' if sp.speed < 140 else 'MED')}", f"BLAST RES: {int(sp.resist * 100)}%", "ARMS: " + ", ".join(WEAPONS[k].short for k in sp.weapons[:3])]):
                self.screen.blit(self.fonts["xs"].render(ln, True, (220, 230, 240)), (r.x + 12, r.y + 154 + i * 22))
            words, ln, dy = sp.desc.split(), "", r.y + 230
            for wd in words:
                if len(ln + wd) > 30:
                    self.screen.blit(self.fonts["xs"].render(ln, True, (155, 195, 215)), (r.x + 12, dy)); dy, ln = dy + 17, wd + " "
                else:
                    ln += wd + " "
            if ln:
                self.screen.blit(self.fonts["xs"].render(ln, True, (155, 195, 215)), (r.x + 12, dy))
            btn.draw(self.screen, self.fonts, mp)
        UIButton(pygame.Rect(w // 2 - 140, h - 68, 280, 46), "BACK TO MENU", "", (245, 195, 80)).draw(self.screen, self.fonts, mp)

    def _draw_arsenal(self, w: int, h: int, mp: tuple[int, int]) -> None:
        hdr = self.fonts["xl"].render("ARSENAL, RADIALS & CONTROLS", True, (110, 215, 255))
        self.screen.blit(hdr, (w // 2 - hdr.get_width() // 2, 24))
        cw = min(380, (w - 80) // 3)
        xs = [w // 2 - cw * 1.5 - 16, w // 2 - cw * 0.5, w // 2 + cw * 0.5 + 16]
        for x in xs:
            draw_alpha_rect(self.screen, (18, 22, 28, 215), (int(x), 80, cw, h - 166), 8)
            pygame.draw.rect(self.screen, (75, 90, 105), (int(x), 80, cw, h - 166), 1, border_radius=8)
        c1, y = int(xs[0]) + 14, 128
        self.screen.blit(self.fonts["md"].render("VEHICLES [HOLD F]", True, (120, 235, 150)), (c1, 94))
        for vc in VEHICLE_SPECS:
            self.screen.blit(self.fonts["sm"].render(f"{vc.name} ({vc.cost_score} Score)", True, vc.col), (c1, y))
            self.screen.blit(self.fonts["xs"].render(vc.desc[:46], True, (200, 210, 220)), (c1, y + 20)); y += 54
        self.screen.blit(self.fonts["md"].render("CONTROLS", True, (245, 200, 85)), (c1, y + 8))
        for i, ln in enumerate(["A/D: Move | W/Space: Jump/Lift", "HOLD F: Vehicle Radial (spawns in it!)", "HOLD O: Killstreak Radial", "E: Enter/Exit Vehicle | G: Detonate C4", "TAB: Sandbox Menu | M: Mute | ESC: Pause"]):
            self.screen.blit(self.fonts["xs"].render(ln, True, (215, 225, 235)), (c1, y + 36 + i * 22))
        c2, y = int(xs[1]) + 14, 128
        self.screen.blit(self.fonts["md"].render("WORM CLASSES (SHOP)", True, (180, 165, 255)), (c2, 94))
        for cid in ("earth", "agresti", "fallax", "nightcrawler"):
            sp = WORM_CLASSES[cid]
            self.screen.blit(self.fonts["sm"].render(f"{sp.name} ({'FREE' if sp.cost_bm == 0 else str(sp.cost_bm) + ' BM'})", True, (245, 205, 95)), (c2, y))
            self.screen.blit(self.fonts["xs"].render(sp.desc[:45], True, (200, 210, 220)), (c2, y + 20)); y += 64
        c3, y = int(xs[2]) + 14, 128
        self.screen.blit(self.fonts["md"].render("KILLSTREAKS [HOLD O]", True, (255, 115, 95)), (c3, 94))
        for st in KILLSTREAKS:
            self.screen.blit(self.fonts["sm"].render(f"{st.name} ({st.cost} Kills)", True, st.col), (c3, y))
            self.screen.blit(self.fonts["xs"].render(st.desc, True, (200, 210, 220)), (c3, y + 20)); y += 60
        UIButton(pygame.Rect(w // 2 - 140, h - 68, 280, 46), "BACK TO MENU", "", (245, 195, 80)).draw(self.screen, self.fonts, mp)


def main() -> None:
    try:
        pygame.mixer.pre_init(22050, -16, 1, 512)
    except Exception:
        pass
    pygame.init()
    Game().run()


if __name__ == "__main__":
    main()
