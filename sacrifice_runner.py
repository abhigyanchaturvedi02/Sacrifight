import pygame
import random
import sys
import math
import os

# Initialize Pygame
pygame.init()

# Game constants
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
GRAVITY = 0.8
JUMP_STRENGTH = -14
JUMP_HOLD_FRAMES = 12  # max frames to extend jump while holding
JUMP_HOLD_FORCE = -0.4  # extra upward force per frame while holding
GROUND_HEIGHT = 550
PLAYER_SPEED = 5

# Colors
BLACK = (0, 0, 0)
DARK_GRAY = (20, 20, 20)
GRAY = (60, 60, 60)
RED = (255, 0, 0)
YELLOW = (255, 255, 100)
ORANGE = (255, 165, 0)
WHITE = (255, 255, 255)
PURPLE = (75, 0, 130)
BROWN = (101, 67, 33)
GREEN = (0, 100, 0)
BLUE = (0, 50, 100)
GOLD = (255, 215, 0)

class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 32
        self.height = 32
        self.vel_y = 0
        self.on_ground = False
        self.health = 3
        self.anim_frame = 0
        self.anim_timer = 0
        self.sprite = None
        self.jumping = False
        self.jump_held = False
        self.jump_hold_frames = 0
        
        # Try to load sprite sheet
        try:
            if os.path.exists('character_sprites/16x16 Run Cycle-Sheet.png'):
                self.sprite = pygame.image.load('character_sprites/16x16 Run Cycle-Sheet.png')
                self.sprite = pygame.transform.scale(self.sprite, (32, 32))
        except:
            self.sprite = None
        
    def update(self):
        # Apply gravity
        self.vel_y += GRAVITY
        self.y += self.vel_y

        # Variable jump height: apply extra lift while jump is held
        if self.jumping and self.jump_held and self.vel_y < 0 and self.jump_hold_frames < JUMP_HOLD_FRAMES:
            self.vel_y += JUMP_HOLD_FORCE
            self.jump_hold_frames += 1
        if not self.jump_held or self.jump_hold_frames >= JUMP_HOLD_FRAMES or self.vel_y >= 0:
            self.jumping = False
        
        # Check ground collision
        if self.y >= GROUND_HEIGHT - self.height:
            self.y = GROUND_HEIGHT - self.height
            self.vel_y = 0
            self.on_ground = True
        else:
            self.on_ground = False
        
        # Animation
        self.anim_timer += 1
        if self.anim_timer >= 10:
            self.anim_frame = (self.anim_frame + 1) % 4
            self.anim_timer = 0
    
    def start_jump(self):
        if self.on_ground:
            self.vel_y = JUMP_STRENGTH
            self.on_ground = False
            self.jumping = True
            self.jump_hold_frames = 0

    def set_jump_held(self, held):
        self.jump_held = held
    
    def draw(self, screen):
        if self.sprite:
            # Draw sprite (simplified - just first frame)
            screen.blit(self.sprite, (self.x, self.y))
        else:
            # Fallback: Draw 32x32 cloaked figure (white)
            pygame.draw.rect(screen, WHITE, (self.x, self.y, self.width, self.height))
            # Glowing eyes
            pygame.draw.circle(screen, (255, 200, 0), (int(self.x + 8), int(self.y + 8)), 4)
            pygame.draw.circle(screen, (255, 200, 0), (int(self.x + 24), int(self.y + 8)), 4)
            # Cloak details
            pygame.draw.rect(screen, GRAY, (self.x + 4, self.y + 20, self.width - 8, 8))

class Obstacle:
    def __init__(self, x, obstacle_type="spike"):
        self.x = x
        self.width = 32
        self.height = 32
        self.type = obstacle_type
        self.sacrifice_required = (obstacle_type == "altar")
        
    def update(self):
        self.x -= PLAYER_SPEED
        
    def draw(self, screen):
        if self.type == "spike":
            # Draw spiked trap
            points = [(self.x, GROUND_HEIGHT), 
                     (self.x + self.width//2, GROUND_HEIGHT - self.height),
                     (self.x + self.width, GROUND_HEIGHT)]
            pygame.draw.polygon(screen, RED, points)
        elif self.type == "altar":
            # Draw sacrifice altar
            pygame.draw.rect(screen, DARK_GRAY, (self.x, GROUND_HEIGHT - self.height, self.width, self.height))
            pygame.draw.circle(screen, YELLOW, (self.x + 16, GROUND_HEIGHT - 16), 8)
            pygame.draw.rect(screen, ORANGE, (self.x - 2, GROUND_HEIGHT - self.height - 2, 
                                           self.width + 4, self.height + 4), 2)
        elif self.type == "pit":
            # Draw pit
            pygame.draw.rect(screen, BLACK, (self.x, GROUND_HEIGHT - 20, self.width, 20))
            pygame.draw.rect(screen, DARK_GRAY, (self.x, GROUND_HEIGHT - 20, self.width, 5))
    
    def is_off_screen(self):
        return self.x + self.width < 0

class Enemy:
    def __init__(self, x, enemy_type="blob"):
        self.x = x
        self.y = GROUND_HEIGHT - 16
        self.width = 16
        self.height = 16
        self.type = enemy_type
        self.stomped = False
        self.sprite = None
        
        # Try to load enemy sprite
        try:
            if os.path.exists('enemy.png'):
                self.sprite = pygame.image.load('enemy.png')
                self.sprite = pygame.transform.scale(self.sprite, (16, 16))
        except:
            self.sprite = None
        
    def update(self):
        self.x -= PLAYER_SPEED
        
    def draw(self, screen):
        if self.sprite:
            screen.blit(self.sprite, (self.x, self.y))
        else:
            # Fallback: Draw blob enemy
            pygame.draw.circle(screen, GREEN, (int(self.x + 8), int(self.y + 8)), 8)
            pygame.draw.circle(screen, DARK_GRAY, (int(self.x + 6), int(self.y + 6)), 2)
    
    def is_off_screen(self):
        return self.x + self.width < 0

class GoldenPoint:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 12
        self.height = 12
        self.glow_timer = 0
        self.sprite = None
        
        # Try to load point sprite
        try:
            if os.path.exists('point.png'):
                self.sprite = pygame.image.load('point.png')
                self.sprite = pygame.transform.scale(self.sprite, (12, 12))
        except:
            self.sprite = None
        
    def update(self):
        self.x -= PLAYER_SPEED
        self.glow_timer += 1
        
    def draw(self, screen):
        if self.sprite:
            screen.blit(self.sprite, (self.x, self.y))
        else:
            # Fallback: Draw glowing golden circle
            glow_intensity = int(200 + 55 * math.sin(self.glow_timer * 0.2))
            color = (glow_intensity, glow_intensity, 0)
            pygame.draw.circle(screen, color, (int(self.x + 6), int(self.y + 6)), 6)
            pygame.draw.circle(screen, GOLD, (int(self.x + 6), int(self.y + 6)), 4)
    
    def is_off_screen(self):
        return self.x + self.width < 0

class ParallaxLayer:
    def __init__(self, speed, color, height):
        self.speed = speed
        self.color = color
        self.height = height
        self.x = 0
        
    def update(self):
        self.x -= self.speed
        if self.x <= -SCREEN_WIDTH:
            self.x = 0
            
    def draw(self, screen):
        # Draw hills/clouds
        for i in range(3):
            x = self.x + i * SCREEN_WIDTH
            if self.height > 200:  # Hills
                pygame.draw.polygon(screen, self.color, [
                    (x, SCREEN_HEIGHT), (x + 200, SCREEN_HEIGHT - self.height),
                    (x + 400, SCREEN_HEIGHT), (x + 400, SCREEN_HEIGHT)
                ])
            else:  # Clouds
                pygame.draw.ellipse(screen, self.color, (x, self.height, 100, 30))
                pygame.draw.ellipse(screen, self.color, (x + 50, self.height - 10, 80, 25))

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Sacrifice Runner - Sacrifices Must Be Made")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
        # Try to load background
        self.background = None
        try:
            if os.path.exists('background.png'):
                self.background = pygame.image.load('background.png')
                self.background = pygame.transform.scale(self.background, (SCREEN_WIDTH, SCREEN_HEIGHT))
        except:
            self.background = None
        
        self.reset_game()
        
    def reset_game(self):
        self.player = Player(100, GROUND_HEIGHT - 32)
        self.obstacles = []
        self.enemies = []
        self.points = []
        self.score = 0
        self.game_over = False
        self.obstacle_timer = 0
        self.enemy_timer = 0
        self.point_timer = 0
        self.obstacle_spawn_rate = 90
        self.enemy_spawn_rate = 120
        self.point_spawn_rate = 60
        self.near_altar = False
        self.flash_timer = 0
        
        # Parallax layers
        self.parallax_layers = [
            ParallaxLayer(1, DARK_GRAY, 300),  # Far hills
            ParallaxLayer(2, GRAY, 200),      # Mid hills
            ParallaxLayer(0.5, BLUE, 100)     # Clouds
        ]
        
    def spawn_obstacle(self):
        # Randomly choose obstacle type (40% spike, 30% altar, 30% pit)
        rand = random.random()
        if rand < 0.4:
            obstacle_type = "spike"
        elif rand < 0.7:
            obstacle_type = "altar"
        else:
            obstacle_type = "pit"
        self.obstacles.append(Obstacle(SCREEN_WIDTH, obstacle_type))
        
    def spawn_enemy(self):
        # Spawn stompable enemies
        enemy_types = ["blob", "shell"]
        enemy_type = random.choice(enemy_types)
        self.enemies.append(Enemy(SCREEN_WIDTH, enemy_type))
        
    def spawn_point(self):
        # Spawn golden points in the air at jumpable height
        y = random.randint(400, 500)  # Lower range for better accessibility
        self.points.append(GoldenPoint(SCREEN_WIDTH, y))
        
    def handle_collisions(self):
        player_rect = pygame.Rect(self.player.x, self.player.y, self.player.width, self.player.height)
        self.near_altar = False
        
        # Check obstacle collisions
        for obstacle in self.obstacles:
            obstacle_rect = pygame.Rect(obstacle.x, GROUND_HEIGHT - obstacle.height, 
                                      obstacle.width, obstacle.height)
            
            if player_rect.colliderect(obstacle_rect):
                if obstacle.type == "spike" or obstacle.type == "pit":
                    self.game_over = True
                elif obstacle.type == "altar":
                    if self.player.health > 1:
                        self.player.health -= 1
                        self.obstacles.remove(obstacle)
                        self.score += 50
                        self.flash_timer = 10  # Screen flash
                    else:
                        self.game_over = True
            elif obstacle.type == "altar" and abs(player_rect.centerx - obstacle_rect.centerx) < 50:
                self.near_altar = True
        
        # Check enemy collisions (Mario-style stomping)
        for enemy in self.enemies:
            enemy_rect = pygame.Rect(enemy.x, enemy.y, enemy.width, enemy.height)
            
            if player_rect.colliderect(enemy_rect):
                if player_rect.bottom <= enemy_rect.top + 10:
                    # Stomp successful
                    self.enemies.remove(enemy)
                    self.score += 10
                    self.player.vel_y = JUMP_STRENGTH * 0.5
                else:
                    # Hit from side - lose heart or game over
                    if self.player.health > 1:
                        self.player.health -= 1
                        self.enemies.remove(enemy)
                    else:
                        self.game_over = True
        
        # Check golden point collisions
        for point in self.points:
            point_rect = pygame.Rect(point.x, point.y, point.width, point.height)
            if player_rect.colliderect(point_rect):
                self.points.remove(point)
                self.score += 5
    
    def draw_hearts(self):
        heart_x = 20
        for i in range(3):
            color = RED if i < self.player.health else GRAY
            # Draw heart shapes
            pygame.draw.circle(self.screen, color, (heart_x, 30), 8)
            pygame.draw.circle(self.screen, color, (heart_x + 12, 30), 8)
            pygame.draw.polygon(self.screen, color, [(heart_x - 8, 35), (heart_x + 20, 35), 
                                              (heart_x + 6, 50)])
            heart_x += 35
    
    def draw_game_over(self):
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(128)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        # Game over text
        game_over_text = self.font.render("GAME OVER", True, WHITE)
        score_text = self.font.render(f"Final Score: {self.score}", True, WHITE)
        restart_text = self.small_font.render("Press R to Restart or ESC to Quit", True, WHITE)
        
        # Center text
        game_over_rect = game_over_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
        score_rect = score_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2))
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50))
        
        self.screen.blit(game_over_text, game_over_rect)
        self.screen.blit(score_text, score_rect)
        self.screen.blit(restart_text, restart_rect)
    
    def run(self):
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE and not self.game_over:
                        self.player.start_jump()
                        self.player.set_jump_held(True)
                    elif event.key == pygame.K_s and not self.game_over and self.near_altar:
                        if self.player.health > 1:
                            self.player.health -= 1
                            self.score += 15
                    elif event.key == pygame.K_r and self.game_over:
                        self.reset_game()
                    elif event.key == pygame.K_ESCAPE:
                        running = False
                elif event.type == pygame.KEYUP:
                    if event.key == pygame.K_SPACE:
                        self.player.set_jump_held(False)
            
            if not self.game_over:
                # Update game objects
                self.player.update()
                
                # Update parallax
                for layer in self.parallax_layers:
                    layer.update()
                
                # Spawn obstacles, enemies, and points
                self.obstacle_timer += 1
                self.enemy_timer += 1
                self.point_timer += 1
                
                if self.obstacle_timer >= self.obstacle_spawn_rate:
                    self.spawn_obstacle()
                    self.obstacle_timer = 0
                    if self.obstacle_spawn_rate > 60:
                        self.obstacle_spawn_rate -= 1
                
                if self.enemy_timer >= self.enemy_spawn_rate:
                    self.spawn_enemy()
                    self.enemy_timer = 0
                
                if self.point_timer >= self.point_spawn_rate:
                    self.spawn_point()
                    self.point_timer = 0
                
                
                # Update obstacles, enemies, and points
                for obstacle in self.obstacles[:]:
                    obstacle.update()
                    if obstacle.is_off_screen():
                        self.obstacles.remove(obstacle)
                        self.score += 5
                
                for enemy in self.enemies[:]:
                    enemy.update()
                    if enemy.is_off_screen():
                        self.enemies.remove(enemy)
                
                for point in self.points[:]:
                    point.update()
                    if point.is_off_screen():
                        self.points.remove(point)
                
                
                # Check collisions
                self.handle_collisions()
            
            # Draw everything
            if self.background:
                self.screen.blit(self.background, (0, 0))
            else:
                # Blue sky theme
                self.screen.fill((135, 206, 235))  # Sky blue
                # Sun
                pygame.draw.circle(self.screen, (255, 223, 0), (100, 80), 40)
                # Simple rays
                for i in range(8):
                    angle = i * (math.pi / 4)
                    x1 = 100 + int(55 * math.cos(angle))
                    y1 = 80 + int(55 * math.sin(angle))
                    x2 = 100 + int(75 * math.cos(angle))
                    y2 = 80 + int(75 * math.sin(angle))
                    pygame.draw.line(self.screen, (255, 223, 0), (x1, y1), (x2, y2), 3)
                # Draw parallax layers (clouds/hills) over sky
                for layer in self.parallax_layers:
                    layer.draw(self.screen)
            
            # Draw ground
            pygame.draw.line(self.screen, GRAY, (0, GROUND_HEIGHT), (SCREEN_WIDTH, GROUND_HEIGHT), 3)
            
            if not self.game_over:
                # Draw game objects
                self.player.draw(self.screen)
                for obstacle in self.obstacles:
                    obstacle.draw(self.screen)
                for enemy in self.enemies:
                    enemy.draw(self.screen)
                for point in self.points:
                    point.draw(self.screen)
                
                # Screen flash effect
                if self.flash_timer > 0:
                    flash_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                    flash_surface.set_alpha(100)
                    flash_surface.fill(WHITE)
                    self.screen.blit(flash_surface, (0, 0))
                    self.flash_timer -= 1
                
                # Draw UI
                self.draw_hearts()
                score_text = self.font.render(f"Souls: {self.score}", True, BLACK)
                self.screen.blit(score_text, (SCREEN_WIDTH - 150, 20))
                
                # Draw instructions
                if self.score < 50:
                    instructions = self.small_font.render("SPACE to jump, S to sacrifice at altars", True, BLACK)
                    self.screen.blit(instructions, (20, SCREEN_HEIGHT - 30))
                elif self.near_altar:
                    sacrifice_text = self.small_font.render("Press S to sacrifice!", True, YELLOW)
                    self.screen.blit(sacrifice_text, (SCREEN_WIDTH//2 - 80, SCREEN_HEIGHT - 50))
            else:
                self.draw_game_over()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    # Check if Pygame is installed
    try:
        game = Game()
        game.run()
    except ImportError:
        print("Pygame is not installed. Please install it using: pip install pygame")
        sys.exit(1)
