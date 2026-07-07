"""
Interactive Boids Aquarium
---------------------------
- Fish flock using classic boids rules (separation, alignment, cohesion)
- LEFT click and hold: attract fish toward mouse
- RIGHT click and hold: repel fish away from mouse
- Sliders (top-left) let you tune flocking behavior live
- Bubbles drift up in the background for atmosphere

Run: python boids_aquarium_interactive.py
Requires: pygame  ->  pip install pygame
"""

import pygame
import random
import math
import sys

pygame.init()

WIDTH, HEIGHT = 1100, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Interactive Boids Aquarium")
clock = pygame.time.Clock()

# ---------- Colors ----------
BG_TOP = (5, 20, 40)
BG_BOTTOM = (0, 60, 90)
FISH_COLORS = [
    (255, 170, 60), (255, 90, 120), (90, 220, 255),
    (150, 255, 150), (255, 220, 90), (200, 120, 255)
]
BUBBLE_COLOR = (200, 240, 255)
UI_BG = (10, 10, 20, 180)
UI_TEXT = (230, 230, 240)
SLIDER_TRACK = (60, 60, 80)
SLIDER_FILL = (90, 200, 255)
SLIDER_KNOB = (255, 255, 255)


# ---------- Slider UI ----------
class Slider:
    def __init__(self, x, y, w, min_val, max_val, value, label):
        self.x, self.y, self.w = x, y, w
        self.min_val, self.max_val = min_val, max_val
        self.value = value
        self.label = label
        self.dragging = False
        self.h = 6
        self.knob_r = 8

    def knob_x(self):
        t = (self.value - self.min_val) / (self.max_val - self.min_val)
        return self.x + t * self.w

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            kx, ky = self.knob_x(), self.y
            if (event.pos[0] - kx) ** 2 + (event.pos[1] - ky) ** 2 <= (self.knob_r + 4) ** 2:
                self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            t = max(0.0, min(1.0, (event.pos[0] - self.x) / self.w))
            self.value = self.min_val + t * (self.max_val - self.min_val)

    def draw(self, surf, font):
        pygame.draw.line(surf, SLIDER_TRACK, (self.x, self.y), (self.x + self.w, self.y), self.h)
        kx = self.knob_x()
        pygame.draw.line(surf, SLIDER_FILL, (self.x, self.y), (kx, self.y), self.h)
        pygame.draw.circle(surf, SLIDER_KNOB, (int(kx), self.y), self.knob_r)
        txt = font.render(f"{self.label}: {self.value:.2f}", True, UI_TEXT)
        surf.blit(txt, (self.x, self.y - 20))


font = pygame.font.SysFont("consolas", 16)
small_font = pygame.font.SysFont("consolas", 14)

sliders = [
    Slider(30, 60, 180, 0.0, 3.0, 1.0, "Separation"),
    Slider(30, 110, 180, 0.0, 3.0, 1.0, "Alignment"),
    Slider(30, 160, 180, 0.0, 3.0, 1.0, "Cohesion"),
    Slider(30, 210, 180, 20, 150, 60, "Perception"),
    Slider(30, 260, 180, 1.0, 8.0, 3.5, "Max Speed"),
    Slider(30, 310, 180, 0.0, 4.0, 1.5, "Mouse Force"),
]
(SEP_S, ALI_S, COH_S, PER_S, SPD_S, MOUSE_S) = sliders


# ---------- Boid ----------
class Boid:
    def __init__(self):
        self.pos = pygame.Vector2(random.uniform(0, WIDTH), random.uniform(0, HEIGHT))
        angle = random.uniform(0, math.tau)
        self.vel = pygame.Vector2(math.cos(angle), math.sin(angle)) * random.uniform(1.5, 3)
        self.color = random.choice(FISH_COLORS)
        self.size = random.uniform(6, 10)
        self.wiggle = random.uniform(0, math.tau)

    def flock(self, boids, perception):
        sep = pygame.Vector2()
        ali = pygame.Vector2()
        coh = pygame.Vector2()
        count = 0

        for other in boids:
            if other is self:
                continue
            d = self.pos.distance_to(other.pos)
            if d < perception and d > 0:
                sep += (self.pos - other.pos) / d
                ali += other.vel
                coh += other.pos
                count += 1

        if count > 0:
            ali /= count
            coh = (coh / count) - self.pos

        return sep, ali, coh

    def update(self, boids, mouse_pos, mouse_mode, dt):
        perception = PER_S.value
        sep, ali, coh = self.flock(boids, perception)

        steer = pygame.Vector2()
        steer += sep * SEP_S.value * 0.06
        steer += ali * ALI_S.value * 0.03
        steer += coh * COH_S.value * 0.015

        # Mouse interaction
        if mouse_mode is not None and mouse_pos is not None:
            to_mouse = pygame.Vector2(mouse_pos) - self.pos
            dist = to_mouse.length()
            if dist > 0:
                dist = max(dist, 1)
                force = to_mouse.normalize() * (MOUSE_S.value * 40 / dist)
                if mouse_mode == "attract":
                    steer += force
                elif mouse_mode == "repel":
                    steer -= force

        self.vel += steer * dt * 60
        speed = self.vel.length()
        max_speed = SPD_S.value
        if speed > max_speed:
            self.vel.scale_to_length(max_speed)
        elif speed < max_speed * 0.4 and speed > 0:
            self.vel.scale_to_length(max_speed * 0.4)

        self.pos += self.vel * dt * 60

        # wrap around edges
        margin = 20
        if self.pos.x < -margin: self.pos.x = WIDTH + margin
        if self.pos.x > WIDTH + margin: self.pos.x = -margin
        if self.pos.y < -margin: self.pos.y = HEIGHT + margin
        if self.pos.y > HEIGHT + margin: self.pos.y = -margin

        self.wiggle += dt * 10

    def draw(self, surf):
        if self.vel.length() > 0:
            angle = math.atan2(self.vel.y, self.vel.x)
        else:
            angle = 0

        s = self.size
        wig = math.sin(self.wiggle) * 0.15

        # body as a triangle (fish shape)
        p1 = pygame.Vector2(s * 1.6, 0).rotate_rad(angle)
        p2 = pygame.Vector2(-s, s * 0.8 + wig * s).rotate_rad(angle)
        p3 = pygame.Vector2(-s, -s * 0.8 - wig * s).rotate_rad(angle)

        points = [self.pos + p1, self.pos + p2, self.pos + p3]
        pygame.draw.polygon(surf, self.color, points)

        # tail flick
        tail = pygame.Vector2(-s * 1.6, math.sin(self.wiggle * 1.5) * s * 0.6).rotate_rad(angle)
        pygame.draw.line(surf, self.color, self.pos + pygame.Vector2(-s, 0).rotate_rad(angle),
                          self.pos + tail, 2)


class Bubble:
    def __init__(self):
        self.reset(random.uniform(0, HEIGHT))

    def reset(self, y=None):
        self.x = random.uniform(0, WIDTH)
        self.y = y if y is not None else HEIGHT + 10
        self.r = random.uniform(2, 6)
        self.speed = random.uniform(0.5, 1.8)
        self.drift = random.uniform(-0.3, 0.3)

    def update(self):
        self.y -= self.speed
        self.x += self.drift
        if self.y < -10:
            self.reset()

    def draw(self, surf):
        pygame.draw.circle(surf, BUBBLE_COLOR, (int(self.x), int(self.y)), int(self.r), 1)


def draw_gradient_bg(surf):
    for y in range(HEIGHT):
        t = y / HEIGHT
        color = [BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t for i in range(3)]
        pygame.draw.line(surf, color, (0, y), (WIDTH, y))


NUM_BOIDS = 90
boids = [Boid() for _ in range(NUM_BOIDS)]
bubbles = [Bubble() for _ in range(40)]

show_ui = True
running = True

while running:
    dt = clock.tick(60) / 1000.0
    mouse_pos = pygame.mouse.get_pos()
    mouse_buttons = pygame.mouse.get_pressed()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_h:
                show_ui = not show_ui
            elif event.key == pygame.K_r:
                boids = [Boid() for _ in range(NUM_BOIDS)]

        if show_ui:
            for s in sliders:
                s.handle_event(event)

    # Determine mouse interaction mode (ignore clicks inside the UI panel)
    mouse_mode = None
    over_ui = show_ui and mouse_pos[0] < 240 and mouse_pos[1] < 350
    if not over_ui:
        if mouse_buttons[0]:
            mouse_mode = "attract"
        elif mouse_buttons[2]:
            mouse_mode = "repel"

    draw_gradient_bg(screen)

    for b in bubbles:
        b.update()
        b.draw(screen)

    for boid in boids:
        boid.update(boids, mouse_pos, mouse_mode, dt)
    for boid in boids:
        boid.draw(screen)

    # Mouse interaction indicator
    if mouse_mode == "attract":
        pygame.draw.circle(screen, (120, 255, 180), mouse_pos, 10, 2)
    elif mouse_mode == "repel":
        pygame.draw.circle(screen, (255, 120, 120), mouse_pos, 10, 2)

    if show_ui:
        panel = pygame.Surface((240, 350), pygame.SRCALPHA)
        panel.fill(UI_BG)
        screen.blit(panel, (0, 0))
        title = font.render("Boids Controls", True, (255, 255, 255))
        screen.blit(title, (20, 20))
        for s in sliders:
            s.draw(screen, small_font)

        help_lines = [
            "LMB: attract   RMB: repel",
            "H: hide/show UI   R: reset fish",
            "ESC: quit",
        ]
        for i, line in enumerate(help_lines):
            t = small_font.render(line, True, UI_TEXT)
            screen.blit(t, (20, 355 + i * 18))
    else:
        hint = small_font.render("Press H to show controls", True, (200, 200, 210))
        screen.blit(hint, (20, HEIGHT - 24))

    pygame.display.flip()

pygame.quit()
sys.exit()