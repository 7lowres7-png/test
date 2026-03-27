"""
2.5D Platformer Game using Pygame

This is a 2.5D platformer where the player controls a character that can move
in 3 dimensions (X, Y for depth perception, and Z for jumping), but gameplay
happens on a 2D plane with pseudo-3D effects.

Controls:
- Arrow Keys / WASD: Move left/right and forward/backward (depth)
- Space: Jump
- R: Reset position
- ESC: Quit game
"""

import pygame
import math
import sys

# Initialize Pygame
pygame.init()

# Screen dimensions
SCREEN_WIDTH = 1024
SCREEN_HEIGHT = 768
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
SKY_BLUE = (135, 206, 235)
GROUND_GREEN = (34, 139, 34)
PLAYER_COLOR = (255, 69, 0)
PLATFORM_COLOR = (139, 69, 19)
COIN_COLOR = (255, 215, 0)
SHADOW_COLOR = (0, 0, 0, 100)

# Create screen
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("2.5D Platformer Adventure")
clock = pygame.time.Clock()


class Camera:
    """Camera class for pseudo-3D perspective"""
    
    def __init__(self):
        self.x = 0
        self.y = 0
        self.zoom = 1.0
        self.target_zoom = 1.0
        
    def update(self):
        # Smooth zoom transition
        self.zoom += (self.target_zoom - self.zoom) * 0.1


class Player:
    """Player character with 2.5D movement"""
    
    def __init__(self, x, y, z=0):
        self.x = x  # Horizontal position
        self.y = y  # Depth position (pseudo-3D)
        self.z = z  # Height (jumping)
        self.width = 50
        self.height = 80
        self.velocity_x = 0
        self.velocity_y = 0
        self.velocity_z = 0
        self.speed = 5
        self.jump_power = 15
        self.gravity = 0.8
        self.is_jumping = False
        self.facing_right = True
        
    def update(self, platforms):
        # Apply gravity
        if self.z > 0 or self.velocity_z > 0:
            self.velocity_z -= self.gravity
            
        # Update positions
        self.x += self.velocity_x
        self.y += self.velocity_y
        self.z += self.velocity_z
        
        # Ground collision
        if self.z <= 0:
            self.z = 0
            self.velocity_z = 0
            self.is_jumping = False
            
        # Check platform collisions
        self.check_platform_collisions(platforms)
        
        # Friction
        self.velocity_x *= 0.9
        self.velocity_y *= 0.9
        
        # Keep player in bounds
        self.x = max(0, min(self.x, SCREEN_WIDTH))
        self.y = max(-200, min(self.y, 200))
        
    def check_platform_collisions(self, platforms):
        for platform in platforms:
            if platform.contains_player(self):
                if self.velocity_z < 0 and self.z >= platform.height:
                    self.z = platform.height
                    self.velocity_z = 0
                    
    def jump(self):
        if not self.is_jumping:
            self.velocity_z = self.jump_power
            self.is_jumping = True
            
    def move(self, dx, dy):
        self.velocity_x = dx * self.speed
        self.velocity_y = dy * self.speed * 0.5  # Slower depth movement
        if dx > 0:
            self.facing_right = True
        elif dx < 0:
            self.facing_right = False
            
    def get_screen_position(self, camera):
        """Convert 3D world position to 2D screen position with perspective"""
        # Perspective scaling based on depth (y) and height (z)
        depth_scale = 1 + self.y / 1000
        height_scale = 1 + self.z / 500
        
        scale = camera.zoom * depth_scale * height_scale
        
        screen_x = (self.x - camera.x) * scale + SCREEN_WIDTH // 2
        screen_y = SCREEN_HEIGHT - (self.z * scale) - (self.y * scale * 0.3)
        
        return int(screen_x), int(screen_y), int(self.width * scale), int(self.height * scale)
    
    def draw(self, surface, camera):
        x, y, w, h = self.get_screen_position(camera)
        
        # Draw shadow (ellipse on ground)
        shadow_x = x - w // 4
        shadow_y = SCREEN_HEIGHT - (self.y * 0.3) - 10
        shadow_w = w // 2
        shadow_h = h // 8
        pygame.draw.ellipse(surface, (50, 50, 50), 
                          (shadow_x, shadow_y, shadow_w, shadow_h))
        
        # Draw player body (rectangle with gradient effect)
        color_intensity = min(255, int(200 + self.z))
        player_color = (min(255, color_intensity), 69, 0)
        pygame.draw.rect(surface, player_color, (x - w//2, y - h, w, h))
        
        # Draw face direction indicator
        eye_offset = 10 if self.facing_right else -10
        pygame.draw.circle(surface, WHITE, (x + eye_offset, y - h + 20), 8)
        pygame.draw.circle(surface, BLACK, (x + eye_offset + (3 if self.facing_right else -3), y - h + 20), 4)


class Platform:
    """3D platform with perspective rendering"""
    
    def __init__(self, x, y, width, depth, height):
        self.x = x
        self.y = y  # Depth position
        self.width = width
        self.depth = depth
        self.height = height  # Z height
        
    def contains_player(self, player):
        """Check if player is above this platform"""
        player_bottom = player.x - player.width // 2
        player_top = player.x + player.width // 2
        
        platform_left = self.x
        platform_right = self.x + self.width
        
        # Check horizontal overlap and depth proximity
        x_overlap = platform_left <= player_top and player_bottom <= platform_right
        depth_close = abs(player.y - self.y) < 50
        
        return x_overlap and depth_close and player.z <= self.height + 10
    
    def get_screen_rect(self, camera):
        """Get screen coordinates with perspective"""
        depth_scale = 1 + self.y / 1000
        height_scale = 1 + self.height / 500
        scale = camera.zoom * depth_scale * height_scale
        
        screen_x = (self.x - camera.x) * scale + SCREEN_WIDTH // 2
        screen_y = SCREEN_HEIGHT - (self.height * scale) - (self.y * scale * 0.3)
        screen_w = int(self.width * scale)
        screen_h = int(self.depth * scale * 0.5)
        
        return screen_x, screen_y, screen_w, screen_h
    
    def draw(self, surface, camera):
        x, y, w, h = self.get_screen_rect(camera)
        
        # Draw top surface
        pygame.draw.rect(surface, PLATFORM_COLOR, (x - w//2, y - h, w, h))
        
        # Draw front face (darker for 3D effect)
        front_color = tuple(max(0, c - 40) for c in PLATFORM_COLOR)
        pygame.draw.polygon(surface, front_color, [
            (x - w//2, y),
            (x + w//2, y),
            (x + w//2, y + 20),
            (x - w//2, y + 20)
        ])
        
        # Draw side face
        side_color = tuple(max(0, c - 60) for c in PLATFORM_COLOR)
        pygame.draw.polygon(surface, side_color, [
            (x + w//2, y - h),
            (x + w//2, y),
            (x + w//2 + 15, y + 20),
            (x + w//2 + 15, y - h + 10)
        ])


class Coin:
    """Collectible coin with 3D positioning"""
    
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z
        self.radius = 15
        self.collected = False
        self.rotation = 0
        
    def update(self):
        self.rotation += 5
        if self.rotation >= 360:
            self.rotation = 0
            
    def get_screen_position(self, camera):
        depth_scale = 1 + self.y / 1000
        height_scale = 1 + self.z / 500
        scale = camera.zoom * depth_scale * height_scale
        
        screen_x = (self.x - camera.x) * scale + SCREEN_WIDTH // 2
        screen_y = SCREEN_HEIGHT - (self.z * scale) - (self.y * scale * 0.3)
        
        # Animate size based on rotation (spinning effect)
        anim_scale = abs(math.cos(math.radians(self.rotation)))
        
        return int(screen_x), int(screen_y), int(self.radius * scale * (0.5 + 0.5 * anim_scale))
    
    def draw(self, surface, camera):
        if self.collected:
            return
            
        x, y, r = self.get_screen_position(camera)
        
        # Draw coin with gradient effect
        pygame.draw.circle(surface, COIN_COLOR, (x, y), r)
        pygame.draw.circle(surface, (255, 255, 200), (x - r//3, y - r//3), r//3)
        
        # Draw shine
        pygame.draw.circle(surface, WHITE, (x - r//4, y - r//4), r//5)
    
    def check_collision(self, player):
        if self.collected:
            return False
            
        distance = math.sqrt((self.x - player.x)**2 + (self.y - player.y)**2 + (self.z - player.z)**2)
        if distance < self.radius + player.width // 2:
            self.collected = True
            return True
        return False


class Game:
    """Main game class"""
    
    def __init__(self):
        self.player = Player(SCREEN_WIDTH // 2, 0, 0)
        self.camera = Camera()
        self.coins = []
        self.score = 0
        self.font = pygame.font.Font(None, 48)
        self.small_font = pygame.font.Font(None, 32)
        
        # Create level
        self.create_level()
        
    def create_level(self):
        """Create platforms and coins"""
        self.platforms = [
            Platform(100, 0, 200, 80, 0),      # Starting platform
            Platform(400, 50, 150, 60, 100),   # Elevated platform
            Platform(650, -30, 180, 70, 150),  # Higher platform
            Platform(200, -80, 200, 90, 200),  # Back platform
            Platform(500, 80, 160, 65, 180),   # Right platform
            Platform(750, 120, 140, 55, 250),  # Far right high
            Platform(350, 150, 180, 75, 300),  # Center high
            Platform(100, 100, 120, 50, 350),  # Left very high
        ]
        
        self.coins = [
            Coin(450, 50, 130),
            Coin(700, -30, 180),
            Coin(250, -80, 230),
            Coin(550, 80, 210),
            Coin(800, 120, 280),
            Coin(400, 150, 330),
            Coin(150, 100, 380),
            Coin(300, 20, 50),
            Coin(600, 60, 160),
            Coin(450, 130, 260),
        ]
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_r:
                    self.reset_player()
                if event.key == pygame.K_SPACE:
                    self.player.jump()
                    
        return True
    
    def reset_player(self):
        self.player.x = SCREEN_WIDTH // 2
        self.player.y = 0
        self.player.z = 0
        self.player.velocity_x = 0
        self.player.velocity_y = 0
        self.player.velocity_z = 0
        
    def update(self):
        # Handle input
        keys = pygame.key.get_pressed()
        
        dx = 0
        dy = 0
        
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx = -1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx = 1
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy = 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy = -1
            
        self.player.move(dx, dy)
        self.player.update(self.platforms)
        
        # Update camera to follow player
        self.camera.x = self.player.x - SCREEN_WIDTH // 2
        self.camera.update()
        
        # Update coins
        for coin in self.coins:
            coin.update()
            if coin.check_collision(self.player):
                self.score += 10
                
        # Check win condition
        if all(coin.collected for coin in self.coins):
            self.score += 100  # Bonus for collecting all
            
    def draw_background(self):
        # Sky gradient
        for i in range(SCREEN_HEIGHT // 2):
            color_value = int(135 + (i / (SCREEN_HEIGHT // 2)) * 50)
            pygame.draw.line(screen, (color_value, min(206, color_value + 50), min(235, color_value + 80)),
                           (0, i), (SCREEN_WIDTH, i))
        
        # Ground
        pygame.draw.rect(screen, GROUND_GREEN, (0, SCREEN_HEIGHT // 2, SCREEN_WIDTH, SCREEN_HEIGHT // 2))
        
        # Grid lines for depth perception
        for i in range(-SCREEN_WIDTH, SCREEN_WIDTH * 2, 100):
            x = i - self.camera.x
            start_y = SCREEN_HEIGHT // 2
            end_y = SCREEN_HEIGHT
            pygame.draw.line(screen, (30, 120, 30), (x, start_y), (x + (SCREEN_WIDTH - x) * 0.3, end_y), 2)
            
    def draw(self):
        self.draw_background()
        
        # Sort objects by depth for proper rendering order
        render_objects = []
        
        for platform in self.platforms:
            render_objects.append(('platform', platform, platform.y + platform.height))
            
        for coin in self.coins:
            if not coin.collected:
                render_objects.append(('coin', coin, coin.y + coin.z))
                
        render_objects.append(('player', self.player, self.player.y + self.player.z))
        
        # Sort by depth (back to front)
        render_objects.sort(key=lambda x: x[2])
        
        # Draw in order
        for obj_type, obj, _ in render_objects:
            if obj_type == 'platform':
                obj.draw(screen, self.camera)
            elif obj_type == 'coin':
                obj.draw(screen, self.camera)
            elif obj_type == 'player':
                obj.draw(screen, self.camera)
        
        # Draw UI
        score_text = self.font.render(f"Score: {self.score}", True, WHITE)
        screen.blit(score_text, (20, 20))
        
        instructions = self.small_font.render("Arrow Keys/WASD: Move | Space: Jump | R: Reset | ESC: Quit", True, WHITE)
        screen.blit(instructions, (20, SCREEN_HEIGHT - 40))
        
        # Draw collected coins counter
        collected = sum(1 for coin in self.coins if coin.collected)
        total = len(self.coins)
        coin_text = self.small_font.render(f"Coins: {collected}/{total}", True, COIN_COLOR)
        screen.blit(coin_text, (SCREEN_WIDTH - 150, 20))
        
        pygame.display.flip()
        
    def run(self):
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            clock.tick(FPS)
            
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    print("Starting 2.5D Platformer Game...")
    print("Controls:")
    print("  Arrow Keys / WASD: Move")
    print("  Space: Jump")
    print("  R: Reset position")
    print("  ESC: Quit")
    print("\nCollect all coins to win!")
    
    game = Game()
    game.run()
