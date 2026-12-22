"""firework.py — a colorful fireworks simulation.

Run it:
    pip install pygame
    python firework.py

Controls:
    ESC or window close : quit
    SPACE               : launch a big burst now
    C                   : clear the screen

Optional environment variables (useful for headless / CI):
    FIREWORK_MAX_FRAMES   stop after N frames (default: run forever)
    FIREWORK_WIDTH        window width  (default 900)
    FIREWORK_HEIGHT       window height (default 650)
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy   run with no display
"""

import os
import math
import random
import pygame

# ---------------------------------------------------------------------------
# configuration
# ---------------------------------------------------------------------------
WIDTH   = int(os.environ.get("FIREWORK_WIDTH", 900))
HEIGHT  = int(os.environ.get("FIREWORK_HEIGHT", 650))
FPS     = 60

GRAVITY     = 0.05      # downward pull on particles
FRICTION    = 0.985     # air drag on particles
ROCKET_TRAIL = 12      # how many past positions to keep for a rocket's tail
PARTICLE_TRAIL = 4     # how many past positions to keep for a particle's tail

PALETTE = [
    (255,  90,  90),   # red
    (255, 165,  45),   # orange
    (255, 220,  60),   # yellow
    (120, 230, 120),   # green
    ( 90, 200, 255),   # sky
    (255, 120, 220),   # pink
    (180, 120, 255),   # violet
    ( 255, 255, 255),  # white
]


def rand_color():
    return random.choice(PALETTE)


class Particle:
    """One exploding spark."""

    def __init__(self, x, y, color):
        self.x, self.y = float(x), float(y)
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1.0, 7.5)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.color = color
        self.life = random.randint(30, 65)
        self.max_life = self.life
        self.size = random.uniform(1.0, 2.6)
        self.trail = []

    def update(self):
        self.vx *= FRICTION
        self.vy *= FRICTION
        self.vy += GRAVITY
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        self.trail.append((self.x, self.y))
        if len(self.trail) > PARTICLE_TRAIL:
            self.trail.pop(0)

    def dead(self):
        return self.life <= 0

    def draw(self, surf):
        # fade the colour out as the particle dies
        f = max(0.0, self.life / self.max_life)
        r = int(min(255, self.color[0] * f))
        g = int(min(255, self.color[1] * f))
        b = int(min(255, self.color[2] * f))
        col = (r, g, b)
        # draw the short trail first (thinner), then the head
        for i, (px, py) in enumerate(self.trail):
            w = int(self.size * (i + 1) / len(self.trail))
            if w < 1:
                w = 1
            pygame.draw.circle(surf, col, (int(px), int(py)), w)
        pygame.draw.circle(surf, col, (int(self.x), int(self.y)), int(self.size))


class Rocket:
    """A shell that rises, then bursts into particles at its apex."""

    def __init__(self):
        self.x = random.uniform(WIDTH * 0.15, WIDTH * 0.85)
        self.y = float(HEIGHT)
        self.vx = random.uniform(-0.6, 0.6)
        # aim to stop somewhere in the top 60% of the screen
        target = random.uniform(HEIGHT * 0.12, HEIGHT * 0.55)
        self.vy = -math.sqrt(2 * GRAVITY * (HEIGHT - target))
        self.color = rand_color()
        self.trail = []

    def update(self):
        self.vx *= FRICTION
        self.vy *= FRICTION
        self.vy += GRAVITY
        self.x += self.vx
        self.y += self.vy
        self.trail.append((self.x, self.y))
        if len(self.trail) > ROCKET_TRAIL:
            self.trail.pop(0)
        # explode when we reach the apex (vertical velocity turns positive)
        return self.vy >= 0

    def draw(self, surf):
        for i, (px, py) in enumerate(self.trail):
            a = i / len(self.trail)
            col = (int(255 * a), int(200 * a), int(120 * a))
            w = int(1 + 3 * a)
            pygame.draw.circle(surf, col, (int(px), int(py)), w)
        # little sparkle at the tip
        pygame.draw.circle(surf, (255, 240, 200), (int(self.x), int(self.y)), 2)


def explode(x, y, color):
    """Return a list of particles for a burst at (x, y)."""
    n = random.randint(45, 80)
    # a "shell" explosion tends to use one base hue with slight variation
    base = color
    out = []
    for _ in range(n):
        c = tuple(max(0, min(255, int(base[i] + random.randint(-30, 30))))
                 for i in range(3))
        out.append(Particle(x, y, c))
    return out


def run(max_frames=None):
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Fireworks")
    clock = pygame.time.Clock()

    # a persistent "canvas" that we fade every frame -> gives particle trails
    canvas = pygame.Surface((WIDTH, HEIGHT))
    canvas.fill((0, 0, 0))
    fade = pygame.Surface((WIDTH, HEIGHT))

    rockets = []
    particles = []
    frame = 0
    next_spawn = 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return
                if event.key == pygame.K_SPACE:
                    rockets.append(Rocket())
                    rockets.append(Rocket())
                if event.key == pygame.K_c:
                    canvas.fill((0, 0, 0))
                    particles.clear()
                    rockets.clear()

        # auto-launch a rocket every so often
        if frame >= next_spawn:
            rockets.append(Rocket())
            next_spawn = frame + random.randint(15, 45)

        # update rockets; fire the ones that hit their apex
        for r in list(rockets):
            reached_apex = r.update()
            if reached_apex:
                particles.extend(explode(r.x, r.y, r.color))
                rockets.remove(r)

        # update particles
        for p in list(particles):
            p.update()
            if p.dead():
                particles.remove(p)

        # fade the previous frame, then draw the new one on top
        fade.fill((0, 0, 0))
        fade.set_alpha(60)
        canvas.blit(fade, (0, 0))

        for r in rockets:
            r.draw(canvas)
        for p in particles:
            p.draw(canvas)

        screen.blit(canvas, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)

        frame += 1
        if max_frames is not None and frame >= max_frames:
            return


if __name__ == "__main__":
    max_frames = int(os.environ["FIREWORK_MAX_FRAMES"]) \
        if os.environ.get("FIREWORK_MAX_FRAMES") else None
    run(max_frames)
