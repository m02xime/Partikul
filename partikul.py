"""
Particules Organiques — Audio Réactif v4.0 (Directeur Algorithmique Automatique)
===================================================================================
Contrôles :
    [E]       Exporter en MP4 vertical TikTok (1080x1920, sans HUD)
    [A]       Activer / Désactiver le changement AUTO d'algorithme
    [0 - 9]   Forcer manuellement un algorithme (1-10)
    [A - P]   Forcer manuellement un algorithme (11-26)
    [Q/W/X/C] Forcer manuellement un algorithme (27-30)
    [ESPACE]  Pause / Reprendre
    [S]       Capture PNG
    [+/-]     Nombre de particules
    [ESC]     Quitter
"""

import sys, math, random, time, subprocess, threading, os
from datetime import datetime
import numpy as np
from scipy.fft import rfft, rfftfreq
from scipy.signal import find_peaks

try:
    import pygame
except ImportError:
    print("pip install pygame"); sys.exit(1)

# ═══════════════════════════════════════════════════════════════
#  CONFIG BASE
# ═══════════════════════════════════════════════════════════════
W, H         = 1280, 720
N            = 200         
FPS          = 60
SR           = 22050        
HOP          = 512          
BG           = (4, 4, 10)

MODE_NAMES = {
    1: "Flux Organique (Perlin Drift)",
    2: "Orbites Soyeuses (Attracteurs)",
    3: "Ondes de Soie (Vagues)",
    4: "Constellations (Interactions max)",
    5: "Vent Stellaire (Flux Latéral)",
    6: "Pulsation Cosmique (Respiration)",
    7: "Superfluide Éternel (Inertie max)",
    8: "Micro-Courants (Remous locaux)",
    9: "Nuage Vaporeux (Suspension)",
    10: "Spirale Inward (Centripete)",
    11: "Spirale Outward (Centrifuge)",
    12: "Lissajous Drift (Sinusoides)",
    13: "Quadrillage Ondulant (Grid Waves)",
    14: "Double Vortex (Paires)",
    15: "Anneau Attractif (Ring)",
    16: "Rafales Tissees (Gusts)",
    17: "Rails Magnetiques (Lanes)",
    18: "Pulses Verticaux (Bands)",
    19: "Derive Lente (Drone Flow)",
    20: "Vague Radiale (Pulse Ring)",
    21: "Curl Drift (Perp Flow)",
    22: "Grille Spirale (Grid Spin)",
    23: "Anneaux Doubles (Twin Rings)",
    24: "Gravite Variable (Push/Pull)",
    25: "Sismique (Beat Shiver)",
    26: "Jet Central (Outflow)",
    27: "Pluie Inverse (Upfall)",
    28: "Pendule Harmo (Swing)",
    29: "Twist Lateral (Shear)",
    30: "Tri-Orbites (Triad)"
}

# Palettes de base (teintes dominantes)
PALETTES = [
    [200, 220, 240],
    [20, 45, 70],
    [120, 160, 200],
    [300, 330, 10],
    [180, 210, 260],
]

# Groupes de particules (variations de taille/vitesse/trainee)
GROUPS = [
    {"size": 0.85, "speed": 0.9, "mass": 1.2, "hue": -12, "trail": 0.8},
    {"size": 1.0,  "speed": 1.0, "mass": 1.0, "hue": 0,   "trail": 1.0},
    {"size": 1.2,  "speed": 1.1, "mass": 0.9, "hue": 18,  "trail": 1.3},
]

SAT_MUL = 1.0

# ═══════════════════════════════════════════════════════════════
#  GÉNÉRATEUR DE GRAINE (SESSION SEED)
# ═══════════════════════════════════════════════════════════════
class SessionParams:
    def __init__(self):
        self.seed_id = random.randint(1000, 9999)
        self.size_min = random.uniform(0.9, 1.8)
        self.size_max = random.uniform(2.0, 3.8)
        self.hist_min = random.randint(6, 14)
        self.hist_max = random.randint(18, 42)
        self.trail_decay_pow = random.uniform(1.2, 2.2)
        self.color_mode = random.choice([1, 2, 3]) # 1: Doux, 2: Standard, 3: Psyche
        self.base_saturation = random.uniform(0.75, 0.95)
        self.perlin_scale = random.uniform(0.003, 0.010)        
        self.perlin_speed_x = random.uniform(0.001, 0.005)      
        self.perlin_speed_y = random.uniform(0.001, 0.004)      
        self.algo1_force = random.uniform(0.5, 1.3)             
        self.viscosity_mod = random.uniform(-0.02, 0.01)
        self.mass_min = random.uniform(0.6, 0.8)
        self.mass_max = random.uniform(1.2, 1.6)

SP = SessionParams()

# ═══════════════════════════════════════════════════════════════
#  DIRECTEUR AUDIO (CHANGEMENT AUTOMATIQUE DES MODES)
# ═══════════════════════════════════════════════════════════════
class AudioDirector:
    def __init__(self):
        self.last_switch = 0.0
        self.cooldown = 6.0  # Laisser l'algo s'exprimer au moins 6 secondes
        self.history = []

    def inspect_and_switch(self, audio, current_mode, elapsed_time, is_drop=False):
        time_since_switch = elapsed_time - self.last_switch

        # On change si le cooldown est dépassé OU si un drop violent survient (min 2.5s de sécurité)
        if time_since_switch > self.cooldown or (is_drop and time_since_switch > 2.5):
            
            # Étape 1 : Cartographie de l'ambiance musicale
            if audio.energy < 0.22:
                candidates = [1, 7, 9, 12, 19, 27, 28]
            elif audio.sub_bass > 0.75 and audio.bass > 0.72:
                candidates = [2, 6, 8, 10, 11, 15, 24, 26]
            elif audio.high_mid > 0.65 or audio.air > 0.65:
                candidates = [3, 5, 13, 14, 16, 20, 21]
            else:
                candidates = [1, 4, 8, 17, 18, 22, 23, 29, 30]

            # Étape 2 : Éviter de répéter immédiatement le même mode si possible
            valid_choices = [c for c in candidates if c != current_mode]
            if not valid_choices: valid_choices = candidates
            
            chosen_mode = random.choice(valid_choices)
            self.last_switch = elapsed_time
            
            print(f"[Directeur] 🎵 Bascule Auto -> Mode {chosen_mode} | Raison : "
                f"E:{audio.energy:.2f} B:{audio.bass:.2f} H:{audio.high_mid:.2f} (Drop:{is_drop})")
            return chosen_mode

        return current_mode

# ═══════════════════════════════════════════════════════════════
#  PERLIN NOISE 2D
# ═══════════════════════════════════════════════════════════════
class Perlin:
    def __init__(self, seed=0):
        rng = np.random.default_rng(seed)
        p = np.arange(256); rng.shuffle(p)
        self.p = np.tile(p, 2)

    def _f(self, t): return t*t*t*(t*(t*6-15)+10)
    def _l(self, a, b, t): return a + t*(b-a)
    def _g(self, h, x, y): return [(x+y),(-x+y),(x-y),(-x-y)][h&3]

    def get(self, x, y):
        xi,yi = int(x)&255, int(y)&255
        xf,yf = x-int(x), y-int(y)
        u,v   = self._f(xf), self._f(yf)
        aa=self.p[self.p[xi]+yi]; ab=self.p[self.p[xi]+yi+1]
        ba=self.p[self.p[xi+1]+yi]; bb=self.p[self.p[xi+1]+yi+1]
        return self._l(
            self._l(self._g(aa,xf,yf),   self._g(ba,xf-1,yf),   u),
            self._l(self._g(ab,xf,yf-1), self._g(bb,xf-1,yf-1), u), v)

# ═══════════════════════════════════════════════════════════════
#  ANALYSE AUDIO
# ═══════════════════════════════════════════════════════════════
class AudioData:
    BANDS = [
        ('sub_bass', 20,   80),
        ('bass',     80,  250),
        ('low_mid',  250, 800),
        ('mid',      800, 2500),
        ('high_mid', 2500,6000),
        ('air',      6000,16000),
    ]

    def __init__(self, path):
        self.ready    = False
        self.n_frames = 0
        self._data    = {}
        self._beat    = np.array([], dtype=bool)
        for name, _, _ in self.BANDS: setattr(self, name, 0.0)
        self.rms, self.onset, self.beat = 0.0, 0.0, False
        threading.Thread(target=self._load, args=(path,), daemon=True).start()

    def _load(self, path):
        print("[Audio] Analyse spectrale en cours...")
        r = subprocess.run(
            ['ffmpeg','-i',path,'-f','s16le','-ar',str(SR),'-ac','1','-','-loglevel','quiet'],
            capture_output=True)
        if not r.stdout: print("[Audio] Erreur ffmpeg."); return

        raw = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0
        hop = HOP
        n   = len(raw) // hop
        win = np.hanning(hop)
        freqs = rfftfreq(hop, 1/SR)

        band_data = {name: np.zeros(n) for name,_,_ in self.BANDS}
        rms_arr   = np.zeros(n)

        for i in range(n):
            chunk = raw[i*hop:(i+1)*hop]
            spec  = np.abs(rfft(chunk * win))
            rms_arr[i] = np.sqrt(np.mean(chunk**2))
            for name, lo, hi in self.BANDS:
                m = (freqs>=lo)&(freqs<hi)
                band_data[name][i] = spec[m].mean() if m.any() else 0.0

        def norm(x, p=97):
            mx = np.percentile(x, p)
            return np.clip(x / max(mx, 1e-8), 0, 1)

        for name in band_data: band_data[name] = norm(band_data[name])
        rms_n = norm(rms_arr)
        rms_smooth = np.convolve(rms_arr, np.ones(4)/4, mode='same')
        onset = norm(np.maximum(0, np.diff(rms_smooth, prepend=rms_smooth[0])))

        threshold = max(np.percentile(onset[onset>0.01], 65), 0.08)
        peaks, _  = find_peaks(onset, height=threshold, distance=6)
        beat_arr  = np.zeros(n, dtype=bool)
        for pk in peaks:
            for d in range(-2, 4):
                if 0 <= pk+d < n: beat_arr[pk+d] = True

        self._data, self._rms, self._onset, self._beat, self.n_frames = band_data, rms_n, onset, beat_arr, n
        # Seuils adaptatifs pour détection de drop (basés sur le morceau)
        lag = max(1, int(2.0 * SR / HOP))
        mid_arr = band_data['mid']
        if len(mid_arr) > lag:
            mid_diff = mid_arr[lag:] - mid_arr[:-lag]
            mid_diff_pos = mid_diff[mid_diff > 0]
            mid_jump = float(np.percentile(mid_diff_pos, 80)) if len(mid_diff_pos) else 0.25
        else:
            mid_jump = 0.25
        self.drop_cfg = {
            "rms_low": float(np.percentile(rms_n, 20)),
            "bass_low": float(np.percentile(band_data['bass'], 25)),
            "sub_low": float(np.percentile(band_data['sub_bass'], 25)),
            "bass_high": float(np.percentile(band_data['bass'], 80)),
            "sub_high": float(np.percentile(band_data['sub_bass'], 80)),
            "onset_high": float(np.percentile(onset, 80)),
            "mid_jump": mid_jump,
        }
        print(
            "[DropCFG] "
            f"rms_low={self.drop_cfg['rms_low']:.2f} "
            f"bass_low={self.drop_cfg['bass_low']:.2f} "
            f"sub_low={self.drop_cfg['sub_low']:.2f} "
            f"bass_high={self.drop_cfg['bass_high']:.2f} "
            f"sub_high={self.drop_cfg['sub_high']:.2f} "
            f"onset_high={self.drop_cfg['onset_high']:.2f} "
            f"mid_jump={self.drop_cfg['mid_jump']:.2f}"
        )
        self.ready = True
        print(f"[Audio] Analyse terminée. Détection prête.")

    def sync(self, t_sec):
        if not self.ready: return
        f = min(int(t_sec * SR / HOP), self.n_frames - 1)
        a = 0.35   
        for name,_,_ in self.BANDS:
            prev = getattr(self, name)
            setattr(self, name, prev*(1-a) + self._data[name][f]*a)
        self.rms   = self.rms*(1-a)   + self._rms[f]*a
        self.onset = self.onset*(1-a) + self._onset[f]*a
        self.beat  = bool(self._beat[f])

    @property
    def energy(self):
        return (self.sub_bass + self.bass + self.low_mid + self.mid + self.high_mid + self.air) / 6

# ═══════════════════════════════════════════════════════════════
#  DÉTECTEUR DE DROP (BASSES APRÈS SILENCE)
# ═══════════════════════════════════════════════════════════════
class DropDetector:
    def __init__(self, audio: AudioData, fps=60):
        cfg = getattr(audio, "drop_cfg", None) or {}
        self.rms_low = cfg.get("rms_low", 0.25)
        self.bass_low = cfg.get("bass_low", 0.30)
        self.sub_low = cfg.get("sub_low", 0.30)
        self.bass_high = cfg.get("bass_high", 0.70)
        self.sub_high = cfg.get("sub_high", 0.70)
        self.onset_high = cfg.get("onset_high", 0.30)
        self.mid_jump = cfg.get("mid_jump", 0.25)
        self.silence_frames = 0
        self.cooldown = 0
        self.min_silence_frames = max(8, int(0.30 * fps))
        self.cooldown_frames = max(15, int(0.70 * fps))
        self.mid_hist = []
        self.mid_window = max(1, int(2.0 * fps))
        self.last_reason = ""

    def update(self, audio: AudioData):
        if self.cooldown > 0:
            self.cooldown -= 1

        self.mid_hist.append(audio.mid)
        if len(self.mid_hist) > self.mid_window:
            self.mid_hist.pop(0)
        mid_past = self.mid_hist[0] if self.mid_hist else audio.mid
        mid_delta = audio.mid - mid_past

        is_silence = (
            audio.rms < self.rms_low
            and audio.bass < self.bass_low
            and audio.sub_bass < self.sub_low
        )
        if is_silence:
            self.silence_frames += 1
        else:
            self.silence_frames = max(0, self.silence_frames - 1)

        is_drop_silence = (
            audio.beat
            and audio.sub_bass > self.sub_high
            and audio.bass > self.bass_high
            and audio.onset > self.onset_high
            and self.silence_frames >= self.min_silence_frames
        )
        is_drop_mid = (
            audio.mid > 0.5
            and mid_delta >= self.mid_jump
        )
        is_drop = (self.cooldown == 0) and (is_drop_silence or is_drop_mid)
        if is_drop:
            self.cooldown = self.cooldown_frames
            self.silence_frames = 0
            if is_drop_mid:
                self.last_reason = f"MID jump ({audio.mid:.2f} vs {mid_past:.2f})"
            else:
                self.last_reason = "Bass+Silence"
            print(f"[Drop] {self.last_reason}")
        return is_drop

# ═══════════════════════════════════════════════════════════════
#  DIRECTEUR DE STYLE (VARIATIONS / EVENEMENTS)
# ═══════════════════════════════════════════════════════════════
class StyleDirector:
    def __init__(self):
        self.palette_idx = random.randrange(len(PALETTES))
        self.palette_time = 0.0
        self.next_palette = random.uniform(25, 60)
        self.trail_scale = 1.0
        self.sat_mul = 1.0
        self.hue_speed = 0.05
        self.density_target = N
        self.event_timer = 0.0
        self.network_timer = 0.0

    def update(self, audio: AudioData, elapsed: float):
        if elapsed - self.palette_time > self.next_palette:
            self.palette_idx = (self.palette_idx + 1) % len(PALETTES)
            self.palette_time = elapsed
            self.next_palette = random.uniform(25, 60)
            self.trail_scale = random.uniform(0.7, 1.6)
            self.sat_mul = random.uniform(0.8, 1.2)
            self.density_target = int(random.uniform(0.6, 1.2) * N)

        # Evenement rare (impact visuel)
        if audio.onset > 0.6 and random.random() < 0.015:
            self.event_timer = random.uniform(1.5, 3.5)
            self.network_timer = random.uniform(2.0, 4.0)

        if self.event_timer > 0:
            self.event_timer -= 1.0 / FPS

        if self.network_timer > 0:
            self.network_timer -= 1.0 / FPS

        base = 0.01 if SP.color_mode == 1 else 0.05 if SP.color_mode == 2 else 0.25
        self.hue_speed = base + audio.air * (0.04 if SP.color_mode == 1 else 0.20 if SP.color_mode == 2 else 0.90)

        return {
            "palette": PALETTES[self.palette_idx],
            "trail_scale": self.trail_scale * (1.4 if self.event_timer > 0 else 1.0),
            "sat_mul": self.sat_mul * (1.1 if self.event_timer > 0 else 1.0),
            "hue_speed": self.hue_speed,
            "density_target": self.density_target,
            "show_network": self.network_timer > 0,
            "comet_boost": 1.6 if self.event_timer > 0 else 1.0,
        }

def draw_network(surf, particles, hue_g, max_lines=200):
    if len(particles) < 2:
        return
    r, g, b = hsv(hue_g, SP.base_saturation, 1.0)
    count = 0
    sample = random.sample(particles, min(80, len(particles)))
    for i, p in enumerate(sample):
        for q in sample[i+1:]:
            dx = p.x - q.x
            dy = p.y - q.y
            d2 = dx*dx + dy*dy
            if d2 < 80*80:
                alpha = int(80 * (1.0 - (d2 / (80*80))))
                try:
                    pygame.draw.line(surf, (r, g, b, alpha), (int(p.x), int(p.y)), (int(q.x), int(q.y)), 1)
                except:
                    pass
                count += 1
                if count >= max_lines:
                    return

def update_mobile_attractors(attractors, w, h):
    for a in attractors:
        a["x"] += a["vx"]
        a["y"] += a["vy"]
        if a["x"] < w*0.1 or a["x"] > w*0.9:
            a["vx"] *= -1
        if a["y"] < h*0.1 or a["y"] > h*0.9:
            a["vy"] *= -1

def apply_vortices(p, vortices, strength=1.0):
    for v in vortices:
        dx = v["x"] - p.x
        dy = v["y"] - p.y
        d = math.hypot(dx, dy) or 1
        if d < v["r"]:
            spin = (1.0 - d / v["r"]) * v["s"] * strength
            p.vx += (-dy / d) * spin
            p.vy += (dx / d) * spin

def hsv(h, s=None, v=1.0):
    h = h % 360
    sat = s if s is not None else SP.base_saturation * SAT_MUL
    c = v*sat; x = c*(1-abs((h/60)%2-1)); m = v-c
    if   h<60:  r,g,b=c,x,0
    elif h<120: r,g,b=x,c,0
    elif h<180: r,g,b=0,c,x
    elif h<240: r,g,b=0,x,c
    elif h<300: r,g,b=x,0,c
    else:       r,g,b=c,0,x
    return int((r+m)*255), int((g+m)*255), int((b+m)*255)

# ═══════════════════════════════════════════════════════════════
#  CHAMP VECTORIEL DE NOISE
# ═══════════════════════════════════════════════════════════════
class LiveField:
    COLS, ROWS = W // 15, H // 15
    def __init__(self):
        self.pn  = Perlin(seed=random.randint(0, 999))
        self.cx = self.cy = 0.0
        self.field = np.zeros((self.ROWS, self.COLS, 2))

    def update(self, audio: AudioData):
        self.cx += SP.perlin_speed_x + audio.sub_bass * 0.006
        self.cy += SP.perlin_speed_y + audio.mid * 0.004
        scale = SP.perlin_scale + audio.bass * 0.002
        for r in range(self.ROWS):
            for c in range(self.COLS):
                angle = self.pn.get(c*scale*50 + self.cx, r*scale*50 + self.cy) * math.tau * 1.8
                self.field[r, c, 0] = math.cos(angle)
                self.field[r, c, 1] = math.sin(angle)

    def sample(self, x, y):
        c = max(0, min(self.COLS-1, int(x/W * self.COLS)))
        r = max(0, min(self.ROWS-1, int(y/H * self.ROWS)))
        return self.field[r, c]

# ═══════════════════════════════════════════════════════════════
#  STRUCTURE PARTICULE
# ═══════════════════════════════════════════════════════════════
class Particle:
    __slots__ = ('x','y','vx','vy','hue','hue_off','base_size','size',
                 'base_speed','max_speed','history','hist_len','hist_max','mass','charge',
                 'exploding_frames','trail_mul')

    def __init__(self, hue=200.0):
        self.x  = random.uniform(0, W)
        self.y  = random.uniform(0, H)
        self.vx = random.gauss(0, 0.2)
        self.vy = random.gauss(0, 0.2)
        self.hue     = hue
        self.hue_off = random.uniform(-25, 25)
        group = random.choice(GROUPS)
        self.base_size  = random.uniform(SP.size_min, SP.size_max) * group["size"]
        self.size       = self.base_size
        self.base_speed = random.uniform(3.0, 5.0) * group["speed"]
        self.max_speed  = self.base_speed
        self.hist_max   = random.randint(SP.hist_min, SP.hist_max)
        self.hist_len   = self.hist_max
        self.history    = []
        self.mass       = random.uniform(SP.mass_min, SP.mass_max) * group["mass"]
        self.charge     = random.choice([-1, 1])
        self.exploding_frames = 0
        self.hue_off   += group["hue"]
        self.trail_mul = group["trail"]

    def apply_audio(self, audio: AudioData, hue_g: float, trail_scale=1.0, comet_boost=1.0):
        self.hue       = hue_g
        self.max_speed = self.base_speed * (1.0 + audio.high_mid * 1.2 + audio.energy * 0.6)
        if self.exploding_frames > 0:
            self.size = self.base_size * (2.0 + audio.low_mid) * comet_boost
        else:
            self.size = self.base_size * (1.0 + audio.low_mid * 1.4) * comet_boost
        self.hist_len  = max(5, int(self.hist_max * (0.5 + audio.high_mid * 1.5) * trail_scale * self.trail_mul))

    def limit_speed(self, custom_max=None):
        limit = custom_max if custom_max else self.max_speed
        if self.exploding_frames > 0:
            limit *= 3.5; self.exploding_frames -= 1
        spd = math.hypot(self.vx, self.vy)
        if spd > limit:
            f = limit / spd; self.vx *= f; self.vy *= f

    def wrap_or_bounce(self, bounce=False):
        if bounce:
            if self.x < 0: self.x = 0; self.vx *= -1
            if self.x > W: self.x = W; self.vx *= -1
            if self.y < 0: self.y = 0; self.vy *= -1
            if self.y > H: self.y = H; self.vy *= -1
        else:
            if self.x < -15: self.x = W+15; self.history.clear()
            if self.x > W+15: self.x = -15; self.history.clear()
            if self.y < -15: self.y = H+15; self.history.clear()
            if self.y > H+15: self.y = -15; self.history.clear()

    def update_history(self):
        self.history.append((self.x, self.y))
        if len(self.history) > self.hist_len: self.history.pop(0)

    def draw(self, surf):
        n = len(self.history)
        if n > 1:
            r,g,b = hsv(self.hue + self.hue_off, SP.base_saturation, 0.9)
            for i, (hx,hy) in enumerate(self.history):
                t = i / n
                alpha = int(120 * (t ** SP.trail_decay_pow))
                s = max(1, int(self.size * t * 0.85))
                try: pygame.draw.circle(surf, (r,g,b,alpha), (int(hx),int(hy)), s)
                except: pass
        r2,g2,b2 = hsv(self.hue + self.hue_off, SP.base_saturation, 1.0)
        pygame.draw.circle(surf, (r2,g2,b2), (int(self.x),int(self.y)), max(1, int(self.size)))

# ═══════════════════════════════════════════════════════════════
#  INTERACTIONS ET SYSTÈME DE SÉCURITÉ ANTI-AGGLOMÉRATION
# ═══════════════════════════════════════════════════════════════
class SmoothInteractions:
    CELL = 45
    def __init__(self): self.cols, self.rows = W // self.CELL + 1, H // self.CELL + 1

    def apply(self, particles, audio: AudioData, force_multiplier=1.0):
        grid = {}
        for i, p in enumerate(particles):
            c, r = int(p.x/self.CELL), int(p.y/self.CELL)
            k = (max(0,min(c,self.cols-1)), max(0,min(r,self.rows-1)))
            if k not in grid: grid[k] = []
            grid[k].append(i)

        clump_threshold = max(10, int(len(particles) * 0.015))
        
        # Détection des amas critique -> Nettoyage par ondes de choc (Blast Waves)
        for (c, r), indices in grid.items():
            if len(indices) > clump_threshold:
                cx = sum(particles[idx].x for idx in indices) / len(indices)
                cy = sum(particles[idx].y for idx in indices) / len(indices)
                for idx in indices:
                    p = particles[idx]
                    dx, dy = p.x - cx, p.y - cy
                    d = math.hypot(dx, dy) or 0.1
                    blast_power = 10.0 + audio.sub_bass * 7.5
                    p.vx += (dx / d) * blast_power / p.mass
                    p.vy += (dy / d) * blast_power / p.mass
                    p.exploding_frames = 12 

        rep_r = 18.0 + audio.bass * 10
        att_r = 36.0 + audio.low_mid * 12
        rep_f = (0.9 + audio.sub_bass * 1.4) * force_multiplier
        att_f = (0.08 + audio.mid * 0.10) * force_multiplier

        for (c,r), indices in grid.items():
            neighbors = []
            for dc in range(-1,2):
                for dr in range(-1,2):
                    if (c+dc, r+dr) in grid: neighbors.extend(grid[(c+dc, r+dr)])

            for i in indices:
                p = particles[i]; fx = fy = 0.0
                for j in neighbors:
                    if j == i: continue
                    q = particles[j]
                    dx, dy = p.x - q.x, p.y - q.y
                    d = math.hypot(dx,dy) or 0.1
                    if d < 2.0:
                        p.vx += random.uniform(-0.6, 0.6)
                        p.vy += random.uniform(-0.6, 0.6)
                    if d < rep_r:
                        f = rep_f * (1.0 - d / rep_r) / p.mass
                        fx += (dx/d) * f; fy += (dy/d) * f
                    elif d < att_r:
                        t = (d - rep_r) / (att_r - rep_r)
                        f = att_f * math.sin(t * math.pi) / p.mass
                        if p.charge != q.charge: f *= 1.2
                        fx -= (dx/d) * f; fy -= (dy/d) * f
                p.vx += fx; p.vy += fy

class AestheticFlash:
    def __init__(self): self.val = 0.0
    def trigger(self): self.val = 1.0
    def draw(self, surf, hue):
        self.val *= 0.85
        if self.val > 0.01:
            r,g,b = hsv(hue, SP.base_saturation, 1.0)
            overlay = pygame.Surface((W,H), pygame.SRCALPHA)
            rad = int((1.0 - self.val) * max(W,H) * 0.6)
            pygame.draw.circle(overlay, (r,g,b, int(self.val * 30)), (W//2, H//2), max(10, rad), max(1, int(self.val*8)))
            surf.blit(overlay, (0,0))

# ═══════════════════════════════════════════════════════════════
#  EXPORT TIKTOK (1080x1920, SANS HUD)
# ═══════════════════════════════════════════════════════════════
def export_tiktok_video(path, audio):
    print("\n[EXPORT] Initialisation rendu TikTok 1080x1920...")
    w_exp, h_exp = 1080, 1920
    global W, H, SAT_MUL
    old_w, old_h = W, H
    W, H = w_exp, h_exp
    ffmpeg_cmd = [
        'ffmpeg', '-y',
        '-f', 'rawvideo',
        '-vcodec', 'rawvideo',
        '-s', f'{w_exp}x{h_exp}',
        '-pix_fmt', 'rgb24',
        '-r', '60',
        '-i', '-',
        '-c:v', 'libx264',
        '-pix_fmt', 'yuv420p',
        '-crf', '18',
        'temp_render.mp4'
    ]

    try:
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"[EXPORT] Erreur ffmpeg: {e}")
        return

    export_surf = pygame.Surface((w_exp, h_exp))
    p_surf = pygame.Surface((w_exp, h_exp), pygame.SRCALPHA)
    fx_surf = pygame.Surface((w_exp, h_exp), pygame.SRCALPHA)
    fade = pygame.Surface((w_exp, h_exp)); fade.fill(BG)

    field = LiveField()
    field.COLS, field.ROWS = w_exp // 15, h_exp // 15
    field.field = np.zeros((field.ROWS, field.COLS, 2))
    interact = SmoothInteractions()
    interact.cols, interact.rows = w_exp // interact.CELL + 1, h_exp // interact.CELL + 1
    flash = AestheticFlash()
    director = AudioDirector()
    style_director = StyleDirector()

    moving_attractors = [
        {"x": w_exp*0.2, "y": h_exp*0.3, "vx": 0.6, "vy": 0.4},
        {"x": w_exp*0.8, "y": h_exp*0.6, "vx": -0.5, "vy": 0.3},
    ]
    vortices = [
        {"x": w_exp*0.5, "y": h_exp*0.5, "r": 200.0, "s": 0.06},
        {"x": w_exp*0.3, "y": h_exp*0.7, "r": 150.0, "s": -0.05},
    ]

    hue_g = random.uniform(0, 360)
    particles = [Particle(hue_g) for _ in range(1400)]

    prev_beat = False
    t_global = 0.0
    current_mode = 1
    total_frames = audio.n_frames
    drop_detector = DropDetector(audio, fps=60)
    max_mode = len(MODE_NAMES)
    trail_scale = 1.0
    comet_boost = 1.0

    print(f"[EXPORT] Rendu {total_frames} frames...")
    for f in range(total_frames):
        t_sec = f * HOP / SR
        audio.sync(t_sec)
        t_global += 0.016

        # Drop: bass/sub élevés + énergie globale + pic d'attaque (onset)
        is_drop = drop_detector.update(audio)
        if is_drop:
            current_mode = 1
        else:
            current_mode = director.inspect_and_switch(audio, current_mode, t_sec, is_drop=is_drop)

        style = style_director.update(audio, t_sec)
        SAT_MUL = style["sat_mul"]
        trail_scale = style["trail_scale"]
        comet_boost = style["comet_boost"]
        hue_g = (hue_g + style["hue_speed"]) % 360

        if audio.beat and not prev_beat:
            flash.trigger()
            if SP.color_mode >= 2:
                hue_g = random.choice(style["palette"])

        field.update(audio)
        update_mobile_attractors(moving_attractors, w_exp, h_exp)
        for v in vortices:
            v["x"] += math.sin(t_sec * 0.2 + v["y"] * 0.001) * 0.4
            v["y"] += math.cos(t_sec * 0.18 + v["x"] * 0.001) * 0.4
        interact.apply(particles, audio, force_multiplier=1.8 if current_mode == 4 else 0.8)

        target = max(500, min(2500, style["density_target"]))
        if len(particles) < target:
            add_n = min(30, target - len(particles))
            particles += [Particle(hue_g) for _ in range(add_n)]
        elif len(particles) > target:
            particles = particles[:target]

        for p in particles: p.apply_audio(audio, hue_g, trail_scale=trail_scale, comet_boost=comet_boost)

        # Physique (adaptation des dimensions)
        for p in particles:
            if current_mode == 1:
                fvx, fvy = field.sample(p.x, p.y)
                p.vx += fvx * (SP.algo1_force + audio.bass * 1.5) / p.mass
                p.vy += fvy * (SP.algo1_force + audio.bass * 1.5) / p.mass
                damp = 0.94 + SP.viscosity_mod
            elif current_mode == 2:
                for ax, ay in [(w_exp * 0.3, h_exp * 0.35), (w_exp * 0.7, h_exp * 0.4), (w_exp * 0.5, h_exp * 0.7)]:
                    dx, dy = ax - p.x, ay - p.y; d = math.hypot(dx, dy) or 1
                    if d < 350:
                        f_orbit = (1.0 - d/350) * (0.4 + audio.bass * 0.8)
                        p.vx += (-dy / d) * f_orbit / p.mass; p.vy += (dx / d) * f_orbit / p.mass
                        p.vx += (dx / d) * f_orbit * 0.08; p.vy += (dy / d) * f_orbit * 0.08
                damp = 0.95 + (SP.viscosity_mod * 0.5)
            elif current_mode == 3:
                p.vx += (1.2 + audio.low_mid * 2.0)
                p.vy += math.sin(p.x * 0.008 + t_global * 2) * (0.3 + audio.bass * 1.2)
                damp = 0.92 + SP.viscosity_mod
            elif current_mode == 4:
                p.vx += random.gauss(0, 0.15); p.vy += random.gauss(0, 0.15); damp = 0.93
            elif current_mode == 5:
                p.vx += (1.5 + audio.air * 2.5); fvx, fvy = field.sample(p.x, p.y)
                p.vy += fvy * (0.5 + audio.high_mid * 1.5); damp = 0.93
            elif current_mode == 6:
                dx, dy = w_exp//2 - p.x, h_exp//2 - p.y; d = math.hypot(dx, dy) or 1
                pulse = math.sin(t_global * 1.5) * 0.25 + audio.energy * 0.4
                f = pulse * 0.3 if pulse > 0 else -abs(pulse) * 0.2
                p.vx -= (dx / d) * f; p.vy -= (dy / d) * f; damp = 0.94
            elif current_mode == 7:
                fvx, fvy = field.sample(p.x, p.y)
                p.vx += fvx * 0.25; p.vy += fvy * 0.25; damp = 0.985
            elif current_mode == 8:
                v_x = math.sin(p.y * 0.015 + t_global) * (0.4 + audio.mid * 1.0)
                v_y = math.cos(p.x * 0.015 - t_global) * (0.4 + audio.mid * 1.0)
                p.vx += v_x; p.vy += v_y; damp = 0.93
            elif current_mode == 9:
                agi = 0.4 + audio.high_mid * 1.5 + audio.sub_bass * 0.5
                p.vx += random.gauss(0, agi); p.vy += random.gauss(0, agi)
                p.vx += (w_exp//2 - p.x) * 0.0002; p.vy += (h_exp//2 - p.y) * 0.0002; damp = 0.88
            elif current_mode == 10:
                cx, cy = w_exp//2, h_exp//2
                dx, dy = cx - p.x, cy - p.y; d = math.hypot(dx, dy) or 1
                p.vx += (-dy / d) * (0.6 + audio.bass * 1.2)
                p.vy += (dx / d) * (0.6 + audio.bass * 1.2)
                p.vx += (dx / d) * (0.25 + audio.sub_bass * 0.6)
                p.vy += (dy / d) * (0.25 + audio.sub_bass * 0.6)
                damp = 0.94
            elif current_mode == 11:
                cx, cy = w_exp//2, h_exp//2
                dx, dy = p.x - cx, p.y - cy; d = math.hypot(dx, dy) or 1
                p.vx += (-dy / d) * (0.55 + audio.bass * 1.1)
                p.vy += (dx / d) * (0.55 + audio.bass * 1.1)
                p.vx += (dx / d) * (0.30 + audio.sub_bass * 0.6)
                p.vy += (dy / d) * (0.30 + audio.sub_bass * 0.6)
                damp = 0.94
            elif current_mode == 12:
                p.vx += math.sin(p.y * 0.010 + t_global * 1.2) * (0.8 + audio.mid * 1.2)
                p.vy += math.sin(p.x * 0.012 + t_global * 1.5) * (0.7 + audio.low_mid * 1.0)
                damp = 0.93
            elif current_mode == 13:
                p.vx += math.sin(p.x * 0.006 + t_global * 1.8) * (0.9 + audio.air * 1.3)
                p.vy += math.cos(p.y * 0.006 - t_global * 1.6) * (0.9 + audio.high_mid * 1.2)
                damp = 0.93
            elif current_mode == 14:
                for ax, ay in [(w_exp*0.35, h_exp*0.45), (w_exp*0.65, h_exp*0.55)]:
                    dx, dy = ax - p.x, ay - p.y; d = math.hypot(dx, dy) or 1
                    if d < 420:
                        spin = (1.0 - d/420) * (0.7 + audio.bass * 1.1)
                        p.vx += (-dy / d) * spin; p.vy += (dx / d) * spin
                damp = 0.94
            elif current_mode == 15:
                cx, cy = w_exp//2, h_exp//2
                dx, dy = p.x - cx, p.y - cy; d = math.hypot(dx, dy) or 1
                target = 260 + audio.sub_bass * 140
                pull = (target - d) * 0.0012
                p.vx += (dx / d) * pull
                p.vy += (dy / d) * pull
                p.vx += (-dy / d) * (0.25 + audio.bass * 0.7)
                p.vy += (dx / d) * (0.25 + audio.bass * 0.7)
                damp = 0.94
            elif current_mode == 16:
                fvx, fvy = field.sample(p.x, p.y)
                gust = 0.6 + audio.air * 1.2
                p.vx += fvx * gust + random.gauss(0, 0.25)
                p.vy += fvy * gust + random.gauss(0, 0.25)
                damp = 0.92
            elif current_mode == 17:
                lane = (p.y / h_exp) * math.tau
                p.vx += math.cos(lane) * (1.0 + audio.bass * 1.3)
                p.vy += math.sin(lane) * (0.4 + audio.mid * 0.7)
                damp = 0.93
            elif current_mode == 18:
                wave = math.sin(p.y * 0.02 + t_global * 3.0)
                p.vx += wave * (0.8 + audio.high_mid * 1.1)
                if audio.beat:
                    p.vy += (0.6 + audio.sub_bass * 1.0) * (1 if wave > 0 else -1)
                damp = 0.92
            elif current_mode == 19:
                p.vx += 0.12 + audio.low_mid * 0.5
                p.vy += math.sin(t_global * 0.7 + p.x * 0.004) * (0.2 + audio.mid * 0.5)
                damp = 0.96
            elif current_mode == 20:
                cx, cy = W//2, H//2
                dx, dy = p.x - cx, p.y - cy; d = math.hypot(dx, dy) or 1
                ring = math.sin(d * 0.02 + t_global * 2.5) * (0.6 + audio.bass * 1.0)
                p.vx += (dx / d) * ring
                p.vy += (dy / d) * ring
                damp = 0.93
            elif current_mode == 21:
                fvx, fvy = field.sample(p.x, p.y)
                p.vx += -fvy * (0.9 + audio.mid * 1.2)
                p.vy += fvx * (0.9 + audio.mid * 1.2)
                damp = 0.94
            elif current_mode == 22:
                gx = math.sin(p.y * 0.03 + t_global) * (0.7 + audio.high_mid * 0.9)
                gy = math.cos(p.x * 0.03 - t_global) * (0.7 + audio.high_mid * 0.9)
                p.vx += gx; p.vy += gy
                damp = 0.92
            elif current_mode == 23:
                cx, cy = W//2, H//2
                dx, dy = p.x - cx, p.y - cy; d = math.hypot(dx, dy) or 1
                target = 180 if d < 260 else 320
                pull = (target - d) * 0.0013
                p.vx += (dx / d) * pull
                p.vy += (dy / d) * pull
                damp = 0.94
            elif current_mode == 24:
                cx, cy = W//2, H//2
                dx, dy = cx - p.x, cy - p.y; d = math.hypot(dx, dy) or 1
                force = (audio.energy - 0.5) * 1.6
                p.vx += (dx / d) * force
                p.vy += (dy / d) * force
                damp = 0.95
            elif current_mode == 25:
                jitter = (0.2 + audio.onset * 1.8) * (1.5 if audio.beat else 1.0)
                p.vx += random.gauss(0, jitter)
                p.vy += random.gauss(0, jitter)
                damp = 0.9
            elif current_mode == 26:
                cx, cy = W//2, H//2
                dx, dy = p.x - cx, p.y - cy; d = math.hypot(dx, dy) or 1
                push = (0.8 + audio.sub_bass * 1.4) / d
                p.vx += dx * push
                p.vy += dy * push
                damp = 0.93
            elif current_mode == 27:
                p.vy += -(0.9 + audio.air * 1.4)
                p.vx += math.sin(t_global + p.y * 0.01) * 0.4
                damp = 0.92
            elif current_mode == 28:
                p.vx += math.sin(t_global * 1.8 + p.y * 0.01) * (0.8 + audio.mid * 1.0)
                p.vy += math.cos(t_global * 1.4 + p.x * 0.008) * (0.5 + audio.low_mid * 0.8)
                damp = 0.93
            elif current_mode == 29:
                shear = (p.y / H - 0.5) * (1.4 + audio.bass * 1.2)
                p.vx += shear
                damp = 0.94
            elif current_mode == 30:
                for ax, ay in [(W*0.25, H*0.3), (W*0.75, H*0.35), (W*0.5, H*0.75)]:
                    dx, dy = ax - p.x, ay - p.y; d = math.hypot(dx, dy) or 1
                    if d < 360:
                        f_orbit = (1.0 - d/360) * (0.35 + audio.bass * 0.8)
                        p.vx += (-dy / d) * f_orbit / p.mass
                        p.vy += (dx / d) * f_orbit / p.mass
                damp = 0.95
            else:
                p.vx += 0.12 + audio.low_mid * 0.5
                p.vy += math.sin(t_global * 0.7 + p.x * 0.004) * (0.2 + audio.mid * 0.5)
                damp = 0.96
            apply_vortices(p, vortices, strength=0.7 + audio.mid * 0.6)

            damp = max(0.84, min(damp, 0.99))
            p.vx *= damp; p.vy *= damp
            p.limit_speed(custom_max=12.0 if current_mode == 7 else None)
            p.x += p.vx; p.y += p.vy
            p.wrap_or_bounce(bounce=(current_mode in [6, 9]))
            p.update_history()

        base_fade = 7 if current_mode == 7 else 14
        fade.set_alpha(max(4, int(base_fade + audio.high_mid * 20 - audio.bass * 2)))
        export_surf.blit(fade, (0,0))

        fx_surf.fill((0,0,0,0)); flash.draw(fx_surf, hue_g); export_surf.blit(fx_surf, (0,0))
        p_surf.fill((0,0,0,0))
        for p in particles: p.draw(p_surf)
        if style["show_network"]:
            draw_network(p_surf, particles, hue_g, max_lines=220)
        export_surf.blit(p_surf, (0,0))

        if audio.energy > 0.35 and current_mode in [1, 2, 4, 6]:
            gl = pygame.Surface((w_exp,h_exp), pygame.SRCALPHA)
            r,g,b = hsv(hue_g + 10, SP.base_saturation, 0.9)
            pygame.draw.circle(gl, (r,g,b, int(audio.energy * 10)), (w_exp//2, h_exp//2), int(120 + audio.energy * 180))
            export_surf.blit(gl, (0,0))

        frame_bytes = pygame.image.tostring(export_surf, 'RGB')
        proc.stdin.write(frame_bytes)

        if f % 150 == 0:
            print(f"[EXPORT] Progress {f}/{total_frames} frames")

    proc.stdin.close()
    proc.wait()

    output_filename = f"tiktok_export_{datetime.now().strftime('%H%M%S')}.mp4"
    merge_cmd = [
        'ffmpeg', '-y',
        '-i', 'temp_render.mp4',
        '-i', path,
        '-c:v', 'copy',
        '-c:a', 'aac',
        '-shortest',
        output_filename
    ]
    subprocess.run(merge_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists('temp_render.mp4'): os.remove('temp_render.mp4')
    print(f"[EXPORT] Terminé : {output_filename}\n")
    W, H = old_w, old_h

# ═══════════════════════════════════════════════════════════════
#  PROGRAMME PRINCIPAL
# ═══════════════════════════════════════════════════════════════
def main():
    if len(sys.argv) < 2: print("Usage: python script.py file.mp3"); sys.exit(1)
    path = sys.argv[1]
    global SAT_MUL

    audio = AudioData(path)
    while not audio.ready: time.sleep(0.1)
    drop_detector = DropDetector(audio, fps=FPS)

    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption(f"Visualiseur Fluide — Directeur Auto Connecté")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 14)

    p_surf, fx_surf = pygame.Surface((W, H), pygame.SRCALPHA), pygame.Surface((W, H), pygame.SRCALPHA)
    fade = pygame.Surface((W, H)); fade.fill(BG)

    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
    try:
        pygame.mixer.music.load(path); pygame.mixer.music.play()
        t_start = time.time()
    except Exception as e:
        print(f"[Mixer] Mode simulation : {e}"); t_start = time.time()

    field = LiveField()
    interact = SmoothInteractions()
    flash = AestheticFlash()
    director = AudioDirector()
    style_director = StyleDirector()

    moving_attractors = [
        {"x": W*0.2, "y": H*0.3, "vx": 0.6, "vy": 0.4},
        {"x": W*0.8, "y": H*0.6, "vx": -0.5, "vy": 0.3},
    ]
    vortices = [
        {"x": W*0.5, "y": H*0.5, "r": 180.0, "s": 0.06},
        {"x": W*0.3, "y": H*0.7, "r": 140.0, "s": -0.05},
    ]

    current_mode = 1
    auto_mode = True # ── ACTIVÉ PAR DÉFAUT ──
    hue_g = random.uniform(0, 360)
    n_parts = N
    particles = [Particle(hue_g) for _ in range(n_parts)]
    prev_beat, paused, t_global = False, False, 0.0
    max_mode = len(MODE_NAMES)
    trail_scale = 1.0
    comet_boost = 1.0

    while True:
        clock.tick(FPS)
        if paused:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_SPACE:
                    paused = False; pygame.mixer.music.unpause()
            continue

        t_global += 0.016
        elapsed = time.time() - t_start
        audio.sync(elapsed)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE: pygame.quit(); sys.exit()
                elif ev.key == pygame.K_SPACE: paused = True; pygame.mixer.music.pause()
                elif ev.key == pygame.K_s: pygame.image.save(screen, f"fluid_auto_{datetime.now().strftime('%H%M%S')}.png")
                elif ev.key == pygame.K_e:
                    pygame.mixer.music.stop()
                    export_tiktok_video(path, audio)
                    print("[Système] Reprise de la simulation temps réel.")
                    pygame.mixer.music.play(); t_start = time.time()
                elif ev.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
                    n_parts = min(n_parts + 100, 3000); particles += [Particle(hue_g) for _ in range(100)]
                elif ev.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    n_parts = max(n_parts - 100, 100); particles = particles[:n_parts]
                elif ev.key == pygame.K_a:
                    auto_mode = not auto_mode
                    print(f"[Système] Mode AUTO : {'ACTIF' if auto_mode else 'DÉSACTIVÉ'}")
                elif pygame.K_1 <= ev.key <= pygame.K_9:
                    current_mode = ev.key - pygame.K_1 + 1; auto_mode = False
                elif ev.key == pygame.K_0:
                    current_mode = 10; auto_mode = False
                elif pygame.K_KP1 <= ev.key <= pygame.K_KP9:
                    current_mode = ev.key - pygame.K_KP1 + 1; auto_mode = False
                elif ev.key == pygame.K_KP0:
                    current_mode = 10; auto_mode = False
                elif pygame.K_a <= ev.key <= pygame.K_p:
                    idx = ev.key - pygame.K_a
                    candidate = 11 + idx
                    if candidate <= max_mode:
                        current_mode = candidate; auto_mode = False
                elif ev.key in (pygame.K_q, pygame.K_w, pygame.K_x, pygame.K_c):
                    map_keys = {pygame.K_q: 27, pygame.K_w: 28, pygame.K_x: 29, pygame.K_c: 30}
                    candidate = map_keys.get(ev.key)
                    if candidate and candidate <= max_mode:
                        current_mode = candidate; auto_mode = False

        # ── DÉTECTION DE DROP + DIRECTEUR AUTOMATIQUE ──
        is_drop = drop_detector.update(audio)
        if is_drop:
            current_mode = 1
        elif auto_mode:
            current_mode = director.inspect_and_switch(audio, current_mode, elapsed, is_drop=is_drop)

        style = style_director.update(audio, elapsed)
        SAT_MUL = style["sat_mul"]
        trail_scale = style["trail_scale"]
        comet_boost = style["comet_boost"]
        hue_g = (hue_g + style["hue_speed"]) % 360

        if audio.beat and not prev_beat:
            flash.trigger()
            if SP.color_mode >= 2:
                hue_g = random.choice(style["palette"])

        field.update(audio)
        update_mobile_attractors(moving_attractors, W, H)
        for v in vortices:
            v["x"] += math.sin(elapsed * 0.2 + v["y"] * 0.001) * 0.4
            v["y"] += math.cos(elapsed * 0.18 + v["x"] * 0.001) * 0.4
        interact.apply(particles, audio, force_multiplier=1.8 if current_mode == 4 else 0.8)

        attractors = [(W * 0.3, H * 0.35), (W * 0.7, H * 0.4), (W * 0.5, H * 0.7)]
        attractors += [(a["x"], a["y"]) for a in moving_attractors]
        damp_base = 0.94

        # Ajuste la densite visuelle
        target = max(150, min(3000, style["density_target"]))
        if len(particles) < target:
            add_n = min(30, target - len(particles))
            particles += [Particle(hue_g) for _ in range(add_n)]
        elif len(particles) > target:
            particles = particles[:target]

        for p in particles:
            p.apply_audio(audio, hue_g, trail_scale=trail_scale, comet_boost=comet_boost)
            if audio.beat and not prev_beat:
                p.vx *= 1.22 + audio.sub_bass * 0.2; p.vy *= 1.22 + audio.sub_bass * 0.2
            apply_vortices(p, vortices, strength=0.7 + audio.mid * 0.6)

            # 1. FLUX ORGANIQUE
            if current_mode == 1:
                fvx, fvy = field.sample(p.x, p.y)
                p.vx += fvx * (SP.algo1_force + audio.bass * 1.5) / p.mass
                p.vy += fvy * (SP.algo1_force + audio.bass * 1.5) / p.mass
                damp = damp_base + SP.viscosity_mod
            # 2. ORBITES SOYEUSES
            elif current_mode == 2:
                for ax, ay in attractors:
                    dx, dy = ax - p.x, ay - p.y; d = math.hypot(dx, dy) or 1
                    if d < 350:
                        f_orbit = (1.0 - d/350) * (0.4 + audio.bass * 0.8)
                        p.vx += (-dy / d) * f_orbit / p.mass; p.vy += (dx / d) * f_orbit / p.mass
                        p.vx += (dx / d) * f_orbit * 0.08; p.vy += (dy / d) * f_orbit * 0.08
                damp = 0.95 + (SP.viscosity_mod * 0.5)
            # 3. ONDES DE SOIE
            elif current_mode == 3:
                p.vx += (1.2 + audio.low_mid * 2.0)
                p.vy += math.sin(p.x * 0.008 + t_global * 2) * (0.3 + audio.bass * 1.2)
                damp = 0.92 + SP.viscosity_mod
            # 4. CONSTELLATIONS
            elif current_mode == 4:
                p.vx += random.gauss(0, 0.15); p.vy += random.gauss(0, 0.15); damp = 0.93
            # 5. VENT STELLAIRE
            elif current_mode == 5:
                p.vx += (1.5 + audio.air * 2.5); fvx, fvy = field.sample(p.x, p.y)
                p.vy += fvy * (0.5 + audio.high_mid * 1.5); damp = 0.93
            # 6. PULSATION COSMIQUE
            elif current_mode == 6:
                dx, dy = W//2 - p.x, H//2 - p.y; d = math.hypot(dx, dy) or 1
                pulse = math.sin(t_global * 1.5) * 0.25 + audio.energy * 0.4
                f = pulse * 0.3 if pulse > 0 else -abs(pulse) * 0.2
                p.vx -= (dx / d) * f; p.vy -= (dy / d) * f; damp = 0.94
            # 7. SUPERFLUIDE ÉTERNEL
            elif current_mode == 7:
                fvx, fvy = field.sample(p.x, p.y)
                p.vx += fvx * 0.25; p.vy += fvy * 0.25; damp = 0.985
            # 8. MICRO-COURANTS
            elif current_mode == 8:
                v_x = math.sin(p.y * 0.015 + t_global) * (0.4 + audio.mid * 1.0)
                v_y = math.cos(p.x * 0.015 - t_global) * (0.4 + audio.mid * 1.0)
                p.vx += v_x; p.vy += v_y; damp = 0.93
            # 9. NUAGE VAPOREUX
            elif current_mode == 9:
                agi = 0.4 + audio.high_mid * 1.5 + audio.sub_bass * 0.5
                p.vx += random.gauss(0, agi); p.vy += random.gauss(0, agi)
                p.vx += (W//2 - p.x) * 0.0002; p.vy += (H//2 - p.y) * 0.0002; damp = 0.88
            elif current_mode == 10:
                cx, cy = W//2, H//2
                dx, dy = cx - p.x, cy - p.y; d = math.hypot(dx, dy) or 1
                p.vx += (-dy / d) * (0.6 + audio.bass * 1.2)
                p.vy += (dx / d) * (0.6 + audio.bass * 1.2)
                p.vx += (dx / d) * (0.25 + audio.sub_bass * 0.6)
                p.vy += (dy / d) * (0.25 + audio.sub_bass * 0.6)
                damp = 0.94
            elif current_mode == 11:
                cx, cy = W//2, H//2
                dx, dy = p.x - cx, p.y - cy; d = math.hypot(dx, dy) or 1
                p.vx += (-dy / d) * (0.55 + audio.bass * 1.1)
                p.vy += (dx / d) * (0.55 + audio.bass * 1.1)
                p.vx += (dx / d) * (0.30 + audio.sub_bass * 0.6)
                p.vy += (dy / d) * (0.30 + audio.sub_bass * 0.6)
                damp = 0.94
            elif current_mode == 12:
                p.vx += math.sin(p.y * 0.010 + t_global * 1.2) * (0.8 + audio.mid * 1.2)
                p.vy += math.sin(p.x * 0.012 + t_global * 1.5) * (0.7 + audio.low_mid * 1.0)
                damp = 0.93
            elif current_mode == 13:
                p.vx += math.sin(p.x * 0.006 + t_global * 1.8) * (0.9 + audio.air * 1.3)
                p.vy += math.cos(p.y * 0.006 - t_global * 1.6) * (0.9 + audio.high_mid * 1.2)
                damp = 0.93
            elif current_mode == 14:
                for ax, ay in [(W*0.35, H*0.45), (W*0.65, H*0.55)]:
                    dx, dy = ax - p.x, ay - p.y; d = math.hypot(dx, dy) or 1
                    if d < 420:
                        spin = (1.0 - d/420) * (0.7 + audio.bass * 1.1)
                        p.vx += (-dy / d) * spin; p.vy += (dx / d) * spin
                damp = 0.94
            elif current_mode == 15:
                cx, cy = W//2, H//2
                dx, dy = p.x - cx, p.y - cy; d = math.hypot(dx, dy) or 1
                target = 260 + audio.sub_bass * 140
                pull = (target - d) * 0.0012
                p.vx += (dx / d) * pull
                p.vy += (dy / d) * pull
                p.vx += (-dy / d) * (0.25 + audio.bass * 0.7)
                p.vy += (dx / d) * (0.25 + audio.bass * 0.7)
                damp = 0.94
            elif current_mode == 16:
                fvx, fvy = field.sample(p.x, p.y)
                gust = 0.6 + audio.air * 1.2
                p.vx += fvx * gust + random.gauss(0, 0.25)
                p.vy += fvy * gust + random.gauss(0, 0.25)
                damp = 0.92
            elif current_mode == 17:
                lane = (p.y / H) * math.tau
                p.vx += math.cos(lane) * (1.0 + audio.bass * 1.3)
                p.vy += math.sin(lane) * (0.4 + audio.mid * 0.7)
                damp = 0.93
            elif current_mode == 18:
                wave = math.sin(p.y * 0.02 + t_global * 3.0)
                p.vx += wave * (0.8 + audio.high_mid * 1.1)
                if audio.beat:
                    p.vy += (0.6 + audio.sub_bass * 1.0) * (1 if wave > 0 else -1)
                damp = 0.92
            elif current_mode == 19:
                p.vx += 0.12 + audio.low_mid * 0.5
                p.vy += math.sin(t_global * 0.7 + p.x * 0.004) * (0.2 + audio.mid * 0.5)
                damp = 0.96
            elif current_mode == 20:
                cx, cy = W//2, H//2
                dx, dy = p.x - cx, p.y - cy; d = math.hypot(dx, dy) or 1
                ring = math.sin(d * 0.02 + t_global * 2.5) * (0.6 + audio.bass * 1.0)
                p.vx += (dx / d) * ring
                p.vy += (dy / d) * ring
                damp = 0.93
            elif current_mode == 21:
                fvx, fvy = field.sample(p.x, p.y)
                p.vx += -fvy * (0.9 + audio.mid * 1.2)
                p.vy += fvx * (0.9 + audio.mid * 1.2)
                damp = 0.94
            elif current_mode == 22:
                gx = math.sin(p.y * 0.03 + t_global) * (0.7 + audio.high_mid * 0.9)
                gy = math.cos(p.x * 0.03 - t_global) * (0.7 + audio.high_mid * 0.9)
                p.vx += gx; p.vy += gy
                damp = 0.92
            elif current_mode == 23:
                cx, cy = W//2, H//2
                dx, dy = p.x - cx, p.y - cy; d = math.hypot(dx, dy) or 1
                target = 180 if d < 260 else 320
                pull = (target - d) * 0.0013
                p.vx += (dx / d) * pull
                p.vy += (dy / d) * pull
                damp = 0.94
            elif current_mode == 24:
                cx, cy = W//2, H//2
                dx, dy = cx - p.x, cy - p.y; d = math.hypot(dx, dy) or 1
                force = (audio.energy - 0.5) * 1.6
                p.vx += (dx / d) * force
                p.vy += (dy / d) * force
                damp = 0.95
            elif current_mode == 25:
                jitter = (0.2 + audio.onset * 1.8) * (1.5 if audio.beat else 1.0)
                p.vx += random.gauss(0, jitter)
                p.vy += random.gauss(0, jitter)
                damp = 0.9
            elif current_mode == 26:
                cx, cy = W//2, H//2
                dx, dy = p.x - cx, p.y - cy; d = math.hypot(dx, dy) or 1
                push = (0.8 + audio.sub_bass * 1.4) / d
                p.vx += dx * push
                p.vy += dy * push
                damp = 0.93
            elif current_mode == 27:
                p.vy += -(0.9 + audio.air * 1.4)
                p.vx += math.sin(t_global + p.y * 0.01) * 0.4
                damp = 0.92
            elif current_mode == 28:
                p.vx += math.sin(t_global * 1.8 + p.y * 0.01) * (0.8 + audio.mid * 1.0)
                p.vy += math.cos(t_global * 1.4 + p.x * 0.008) * (0.5 + audio.low_mid * 0.8)
                damp = 0.93
            elif current_mode == 29:
                shear = (p.y / H - 0.5) * (1.4 + audio.bass * 1.2)
                p.vx += shear
                damp = 0.94
            elif current_mode == 30:
                for ax, ay in [(W*0.25, H*0.3), (W*0.75, H*0.35), (W*0.5, H*0.75)]:
                    dx, dy = ax - p.x, ay - p.y; d = math.hypot(dx, dy) or 1
                    if d < 360:
                        f_orbit = (1.0 - d/360) * (0.35 + audio.bass * 0.8)
                        p.vx += (-dy / d) * f_orbit / p.mass
                        p.vy += (dx / d) * f_orbit / p.mass
                damp = 0.95
            else:
                p.vx += 0.12 + audio.low_mid * 0.5
                p.vy += math.sin(t_global * 0.7 + p.x * 0.004) * (0.2 + audio.mid * 0.5)
                damp = 0.96

            damp = max(0.84, min(damp, 0.99))
            p.vx *= damp; p.vy *= damp
            p.limit_speed(custom_max=12.0 if current_mode == 7 else None)
            p.x += p.vx; p.y += p.vy
            p.wrap_or_bounce(bounce=(current_mode in [6, 9]))
            p.update_history()

        prev_beat = audio.beat

        # ── RENDU GRAPHIQUE ──
        base_fade = 7 if current_mode == 7 else 14
        fade.set_alpha(max(4, int(base_fade + audio.high_mid * 20 - audio.bass * 2)))
        screen.blit(fade, (0,0))

        fx_surf.fill((0,0,0,0)); flash.draw(fx_surf, hue_g); screen.blit(fx_surf, (0,0))
        p_surf.fill((0,0,0,0)); draw_p = p_surf.blit
        for p in particles: p.draw(p_surf)
        if style["show_network"]:
            draw_network(p_surf, particles, hue_g, max_lines=260)
        screen.blit(p_surf, (0,0))

        if audio.energy > 0.35 and current_mode in [1, 2, 4, 6]:
            gl = pygame.Surface((W,H), pygame.SRCALPHA)
            r,g,b = hsv(hue_g + 10, SP.base_saturation, 0.9)
            pygame.draw.circle(gl, (r,g,b, int(audio.energy * 10)), (W//2, H//2), int(120 + audio.energy * 180))
            screen.blit(gl, (0,0))

        # HUD
        def bar(v): return "█"*int(v*10) + "░"*(10-int(v*10))
        hud_l1 = f"ALGO [{current_mode}/{max_mode}] : {MODE_NAMES[current_mode]}"
        hud_l2 = f"SUB {bar(audio.sub_bass)}  BASS {bar(audio.bass)}  MID {bar(audio.mid)}  AIR {bar(audio.air)}"
        status_auto = "ACTIVE (Appuyez sur [A] pour débrayer)" if auto_mode else "DESACTIVE (Contrôle manuel)"
        hud_l3 = f"PILOTAGE AUTOMATIQUE : {status_auto} | Anti-Agglomération active ✔"

        screen.blit(font.render(hud_l1, True, (200, 220, 255)), (12, H - 56))
        screen.blit(font.render(hud_l2, True, (65, 100, 160)), (12, H - 38))
        screen.blit(font.render(hud_l3, True, (0, 200, 150) if auto_mode else (140, 140, 150)), (12, H - 20))

        pygame.display.flip()

if __name__ == "__main__":
    main()