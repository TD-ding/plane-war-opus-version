"""Plane War (Opus Version)

A classic vertical-scrolling shoot 'em up built with pygame.

Controls:
    Arrow keys / WASD : move the player plane
    Space             : fire bullets
    P                 : pause / resume
    Enter             : start game / restart after game over
    Esc               : quit

The player flies at the bottom of the screen, shooting upward at enemy
planes that descend from the top. Enemies shoot back. Destroying enemies
earns score; colliding with an enemy or being hit by enemy bullets costs a
life. The game ends when all lives are gone.
"""

import random
import sys

import pygame

# --- Configuration ----------------------------------------------------------

SCREEN_WIDTH = 480
SCREEN_HEIGHT = 700
FPS = 60

# Colors (R, G, B)
BLACK = (10, 10, 20)
WHITE = (240, 240, 240)
GREY = (120, 120, 130)
RED = (220, 60, 60)
GREEN = (70, 210, 110)
BLUE = (80, 150, 230)
YELLOW = (240, 220, 90)
ORANGE = (240, 150, 60)
CYAN = (90, 220, 220)

# Gameplay tuning
PLAYER_SPEED = 6
PLAYER_BULLET_SPEED = 11
PLAYER_FIRE_DELAY = 220  # milliseconds between shots
PLAYER_START_LIVES = 3
PLAYER_INVULN_TIME = 1800  # ms of invulnerability after being hit

ENEMY_BULLET_SPEED = 5
ENEMY_SPAWN_INTERVAL = 900  # ms, decreases as score grows
STAR_COUNT = 60

# States
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_GAME_OVER = "game_over"


# --- Helper drawing ----------------------------------------------------------

def make_player_image():
    """Build a simple triangular fighter pointing up."""
    surf = pygame.Surface((44, 44), pygame.SRCALPHA)
    # body
    pygame.draw.polygon(surf, CYAN, [(22, 2), (6, 40), (38, 40)])
    pygame.draw.polygon(surf, BLUE, [(22, 12), (14, 40), (30, 40)])
    # wings
    pygame.draw.polygon(surf, GREY, [(2, 34), (16, 26), (16, 40)])
    pygame.draw.polygon(surf, GREY, [(42, 34), (28, 26), (28, 40)])
    # cockpit
    pygame.draw.circle(surf, WHITE, (22, 22), 4)
    return surf


def make_enemy_image(kind="basic"):
    """Build an enemy plane pointing down."""
    surf = pygame.Surface((40, 40), pygame.SRCALPHA)
    if kind == "tank":
        color = ORANGE
        wing = RED
    else:
        color = RED
        wing = (180, 50, 50)
    pygame.draw.polygon(surf, color, [(20, 38), (4, 4), (36, 4)])
    pygame.draw.polygon(surf, wing, [(2, 8), (16, 16), (16, 4)])
    pygame.draw.polygon(surf, wing, [(38, 8), (24, 16), (24, 4)])
    pygame.draw.circle(surf, YELLOW, (20, 14), 4)
    return surf


# --- Sprites -----------------------------------------------------------------

class Player(pygame.sprite.Sprite):
    def __init__(self, image):
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect()
        self.radius = 16
        self.reset()

    def reset(self):
        self.rect.centerx = SCREEN_WIDTH // 2
        self.rect.bottom = SCREEN_HEIGHT - 20
        self.lives = PLAYER_START_LIVES
        self.invuln_until = 0
        self.last_shot = 0

    def update(self, keys):
        dx = dy = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= PLAYER_SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += PLAYER_SPEED
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= PLAYER_SPEED
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += PLAYER_SPEED
        self.rect.x += dx
        self.rect.y += dy
        self.rect.clamp_ip(pygame.Rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))

    def is_invulnerable(self, now):
        return now < self.invuln_until

    def hit(self, now):
        """Register a hit; returns True if the player still has lives left."""
        if self.is_invulnerable(now):
            return True
        self.lives -= 1
        self.invuln_until = now + PLAYER_INVULN_TIME
        return self.lives > 0

    def can_shoot(self, now):
        return now - self.last_shot >= PLAYER_FIRE_DELAY

    def shoot(self, now):
        self.last_shot = now
        return Bullet(self.rect.centerx, self.rect.top, -PLAYER_BULLET_SPEED,
                      YELLOW, owner="player")


class Enemy(pygame.sprite.Sprite):
    def __init__(self, image, kind, speed, hp):
        super().__init__()
        self.image = image
        self.kind = kind
        self.rect = self.image.get_rect()
        self.rect.x = random.randint(0, SCREEN_WIDTH - self.rect.width)
        self.rect.bottom = 0
        self.radius = 16
        self.speed = speed
        self.hp = hp
        # horizontal drift
        self.drift = random.uniform(-1.5, 1.5)
        self.x = float(self.rect.x)
        self.last_shot = pygame.time.get_ticks() + random.randint(300, 1500)
        self.fire_interval = random.randint(1100, 2200)

    def update(self):
        self.rect.y += self.speed
        self.x += self.drift
        self.rect.x = int(self.x)
        if self.rect.left < 0 or self.rect.right > SCREEN_WIDTH:
            self.drift *= -1
            self.x = max(0, min(self.x, SCREEN_WIDTH - self.rect.width))
        if self.rect.top > SCREEN_HEIGHT:
            self.kill()

    def maybe_shoot(self, now):
        if now - self.last_shot >= self.fire_interval:
            self.last_shot = now
            return Bullet(self.rect.centerx, self.rect.bottom,
                          ENEMY_BULLET_SPEED, ORANGE, owner="enemy")
        return None


class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, vy, color, owner):
        super().__init__()
        self.owner = owner
        self.image = pygame.Surface((6, 14), pygame.SRCALPHA)
        pygame.draw.rect(self.image, color, (0, 0, 6, 14), border_radius=3)
        self.rect = self.image.get_rect(center=(x, y))
        self.vy = vy

    def update(self):
        self.rect.y += self.vy
        if self.rect.bottom < 0 or self.rect.top > SCREEN_HEIGHT:
            self.kill()


class Explosion(pygame.sprite.Sprite):
    def __init__(self, center):
        super().__init__()
        self.center = center
        self.frame = 0
        self.max_frame = 18
        self.image = pygame.Surface((1, 1), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=center)

    def update(self):
        self.frame += 1
        if self.frame >= self.max_frame:
            self.kill()
            return
        radius = int(4 + self.frame * 2.2)
        size = radius * 2 + 2
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)
        alpha = max(0, 255 - int(self.frame / self.max_frame * 255))
        color = (ORANGE[0], ORANGE[1], ORANGE[2], alpha)
        pygame.draw.circle(self.image, color, (size // 2, size // 2), radius, 3)
        inner = (YELLOW[0], YELLOW[1], YELLOW[2], alpha)
        pygame.draw.circle(self.image, inner, (size // 2, size // 2),
                           max(1, radius // 2))
        self.rect = self.image.get_rect(center=self.center)


# --- Starfield background ----------------------------------------------------

class Starfield:
    def __init__(self):
        self.stars = []
        for _ in range(STAR_COUNT):
            self.stars.append([
                random.randint(0, SCREEN_WIDTH),
                random.randint(0, SCREEN_HEIGHT),
                random.uniform(0.5, 2.5),
            ])

    def update_and_draw(self, surface):
        for star in self.stars:
            star[1] += star[2]
            if star[1] > SCREEN_HEIGHT:
                star[0] = random.randint(0, SCREEN_WIDTH)
                star[1] = 0
                star[2] = random.uniform(0.5, 2.5)
            shade = int(120 + star[2] * 50)
            shade = min(255, shade)
            pygame.draw.circle(surface, (shade, shade, shade),
                               (int(star[0]), int(star[1])),
                               1 if star[2] < 1.5 else 2)


# --- Game --------------------------------------------------------------------

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Plane War - Opus Version")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font_small = pygame.font.SysFont("arial", 20)
        self.font_mid = pygame.font.SysFont("arial", 30, bold=True)
        self.font_big = pygame.font.SysFont("arial", 56, bold=True)

        self.player_img = make_player_image()
        self.enemy_imgs = {
            "basic": make_enemy_image("basic"),
            "tank": make_enemy_image("tank"),
        }

        self.starfield = Starfield()
        self.state = STATE_MENU
        self.high_score = 0
        self._init_round()

    def _init_round(self):
        self.player = Player(self.player_img)
        self.players = pygame.sprite.GroupSingle(self.player)
        self.enemies = pygame.sprite.Group()
        self.player_bullets = pygame.sprite.Group()
        self.enemy_bullets = pygame.sprite.Group()
        self.explosions = pygame.sprite.Group()
        self.score = 0
        self.last_enemy_spawn = pygame.time.get_ticks()
        self.paused = False

    # --- spawning ---
    def spawn_interval(self):
        # Spawn faster as score climbs, down to a floor of 350ms.
        return max(350, ENEMY_SPAWN_INTERVAL - self.score // 10)

    def spawn_enemy(self):
        # Tanks become more likely as the score rises.
        tank_chance = min(0.35, 0.05 + self.score / 4000.0)
        if random.random() < tank_chance:
            speed = random.uniform(1.2, 2.2)
            enemy = Enemy(self.enemy_imgs["tank"], "tank", speed, hp=3)
        else:
            speed = random.uniform(2.0, 3.6)
            enemy = Enemy(self.enemy_imgs["basic"], "basic", speed, hp=1)
        self.enemies.add(enemy)

    # --- main loop ---
    def run(self):
        while True:
            now = pygame.time.get_ticks()
            self.handle_events(now)
            if self.state == STATE_PLAYING:
                self.update(now)
            self.draw(now)
            self.clock.tick(FPS)

    def handle_events(self, now):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.quit()
                elif self.state in (STATE_MENU, STATE_GAME_OVER):
                    if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self._init_round()
                        self.state = STATE_PLAYING
                elif self.state == STATE_PLAYING:
                    if event.key == pygame.K_p:
                        self.paused = not self.paused

    def update(self, now):
        if self.paused:
            return

        keys = pygame.key.get_pressed()
        self.player.update(keys)

        # Player shooting (hold space)
        if keys[pygame.K_SPACE] and self.player.can_shoot(now):
            self.player_bullets.add(self.player.shoot(now))

        # Spawn enemies
        if now - self.last_enemy_spawn >= self.spawn_interval():
            self.spawn_enemy()
            self.last_enemy_spawn = now

        self.enemies.update()
        self.player_bullets.update()
        self.enemy_bullets.update()
        self.explosions.update()

        # Enemy shooting
        for enemy in self.enemies:
            bullet = enemy.maybe_shoot(now)
            if bullet:
                self.enemy_bullets.add(bullet)

        self.handle_collisions(now)

    def handle_collisions(self, now):
        # Player bullets vs enemies
        hits = pygame.sprite.groupcollide(
            self.enemies, self.player_bullets, False, True)
        for enemy, bullets in hits.items():
            enemy.hp -= len(bullets)
            if enemy.hp <= 0:
                self.explosions.add(Explosion(enemy.rect.center))
                self.score += 100 if enemy.kind == "tank" else 30
                enemy.kill()

        # Enemy bullets vs player
        if not self.player.is_invulnerable(now):
            bullet_hits = pygame.sprite.spritecollide(
                self.player, self.enemy_bullets, True,
                pygame.sprite.collide_circle)
            enemy_hits = pygame.sprite.spritecollide(
                self.player, self.enemies, True,
                pygame.sprite.collide_circle)
            if bullet_hits or enemy_hits:
                for enemy in enemy_hits:
                    self.explosions.add(Explosion(enemy.rect.center))
                alive = self.player.hit(now)
                self.explosions.add(Explosion(self.player.rect.center))
                if not alive:
                    self.end_game()

    def end_game(self):
        self.high_score = max(self.high_score, self.score)
        self.state = STATE_GAME_OVER

    # --- drawing ---
    def draw(self, now):
        self.screen.fill(BLACK)
        self.starfield.update_and_draw(self.screen)

        if self.state == STATE_MENU:
            self.draw_menu()
        elif self.state == STATE_PLAYING:
            self.draw_play(now)
        elif self.state == STATE_GAME_OVER:
            self.draw_play(now, dim=True)
            self.draw_game_over()

        pygame.display.flip()

    def draw_play(self, now, dim=False):
        self.enemy_bullets.draw(self.screen)
        self.player_bullets.draw(self.screen)
        self.enemies.draw(self.screen)

        # Player blinks while invulnerable.
        if not self.player.is_invulnerable(now) or (now // 120) % 2 == 0:
            self.players.draw(self.screen)

        self.explosions.draw(self.screen)
        self.draw_hud()

        if self.paused and not dim:
            self.draw_center_text("PAUSED", self.font_big, WHITE)

    def draw_hud(self):
        score_surf = self.font_small.render(
            f"Score: {self.score}", True, WHITE)
        self.screen.blit(score_surf, (10, 10))

        high_surf = self.font_small.render(
            f"High: {self.high_score}", True, GREY)
        self.screen.blit(high_surf, (10, 34))

        # Lives as little plane icons
        for i in range(self.player.lives):
            icon = pygame.transform.smoothscale(self.player_img, (24, 24))
            self.screen.blit(icon, (SCREEN_WIDTH - 30 * (i + 1), 10))

    def draw_menu(self):
        self.draw_center_text("PLANE WAR", self.font_big, CYAN, dy=-120)
        self.draw_center_text("Opus Version", self.font_mid, WHITE, dy=-60)
        lines = [
            "Move: Arrow keys / WASD",
            "Shoot: Space    Pause: P",
            "",
            "Press ENTER to start",
        ]
        self._draw_lines(lines, start_dy=20)

    def draw_game_over(self):
        self.draw_center_text("GAME OVER", self.font_big, RED, dy=-80)
        self.draw_center_text(
            f"Score: {self.score}", self.font_mid, WHITE, dy=-20)
        self.draw_center_text(
            f"High Score: {self.high_score}", self.font_small, YELLOW, dy=20)
        self.draw_center_text(
            "Press ENTER to play again", self.font_small, WHITE, dy=70)

    def _draw_lines(self, lines, start_dy=0):
        cy = SCREEN_HEIGHT // 2
        for i, line in enumerate(lines):
            if not line:
                continue
            surf = self.font_small.render(line, True, WHITE)
            rect = surf.get_rect(center=(SCREEN_WIDTH // 2,
                                         cy + start_dy + i * 30))
            self.screen.blit(surf, rect)

    def draw_center_text(self, text, font, color, dy=0):
        surf = font.render(text, True, color)
        rect = surf.get_rect(center=(SCREEN_WIDTH // 2,
                                     SCREEN_HEIGHT // 2 + dy))
        self.screen.blit(surf, rect)

    def quit(self):
        pygame.quit()
        sys.exit()


def main():
    Game().run()


if __name__ == "__main__":
    main()
