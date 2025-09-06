import cv2
import mediapipe as mp
import pygame
import random
import sys
import os
import math

# --- Pygame and Game Constants ---
pygame.init()
pygame.mixer.init()

# Screen dimensions
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Hand Gesture Space Invaders")

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
ORANGE = (255, 165, 0)
CYAN = (0, 255, 255)
PURPLE = (128, 0, 128)
YELLOW = (255, 255, 0)
GRAY = (100, 100, 100)
BOSS_COLOR = (255, 20, 147) # Hot pink for boss
SHIELD_COLOR = (0, 255, 255)

# Game variables
score = 0
high_score = 0
game_over = False
player_speed = 15
player_lives = 3
combo_multiplier = 1
wave = 0
player_shielded = False
shield_timer = 0

# Player (spaceship) properties
player_size = 50
player_x = (SCREEN_WIDTH - player_size) // 2
player_y = SCREEN_HEIGHT - player_size - 30

# Projectile properties
projectile_speed = 10
projectile_size = 10
projectiles = []
shoot_double = False
double_shot_timer = 0

# Enemy properties
enemy_size = 40
enemy_speed = 2
enemies = []
num_enemies = 10

# Enemy projectiles
enemy_projectiles = []
enemy_projectile_speed = 5

# Power-up properties
powerup_size = 30
powerup_speed = 4
powerups = []
powerup_types = ["double_shot", "shield"]

# Particle properties
particles = []
score_popups = []

# Scoreboard properties
font_lg = pygame.font.Font(None, 64)
font_sm = pygame.font.Font(None, 48)
font_btn = pygame.font.Font(None, 36)
font_title = pygame.font.Font(None, 100)
font_combo = pygame.font.Font(None, 60)
font_score_popup = pygame.font.Font(None, 24)

# Boss properties
boss = None

# --- Sound Files (You need to provide these) ---
try:
    shoot_sound = pygame.mixer.Sound(os.path.join("sounds", "shoot.wav"))
    explosion_sound = pygame.mixer.Sound(os.path.join("sounds", "explosion.wav"))
    powerup_sound = pygame.mixer.Sound(os.path.join("sounds", "powerup.wav"))
    hit_sound = pygame.mixer.Sound(os.path.join("sounds", "hit.wav")) # Sound for player taking damage
    pygame.mixer.music.load(os.path.join("sounds", "space_env.wav"))
    pygame.mixer.music.play(-1) # -1 means loop indefinitely
except pygame.error:
    print("Sound files not found. Game will run without sound.")
    shoot_sound = None
    explosion_sound = None
    powerup_sound = None
    hit_sound = None

# --- Functions ---
def load_high_score():
    """Loads the highest score from a file."""
    if os.path.exists("highscore.txt"):
        with open("highscore.txt", "r") as f:
            try:
                return int(f.read())
            except ValueError:
                return 0
    return 0

def save_high_score(new_high_score):
    """Saves the highest score to a file."""
    with open("highscore.txt", "w") as f:
        f.write(str(new_high_score))

def draw_spaceship(x, y, size):
    """Draws a more detailed spaceship shape."""
    # Main body
    pygame.draw.rect(screen, CYAN, (x, y + size // 2, size, size // 2))
    # Cockpit
    pygame.draw.polygon(screen, WHITE, [(x + size // 4, y + size // 2), (x + size // 2, y), (x + size * 3 // 4, y + size // 2)])
    # Thrusters
    pygame.draw.rect(screen, ORANGE, (x + size // 10, y + size, size // 5, size // 4))
    pygame.draw.rect(screen, ORANGE, (x + size * 7 // 10, y + size, size // 5, size // 4))

def draw_enemy(x, y, size, enemy_data):
    """Draws a detailed enemy ship based on type."""
    enemy_type = enemy_data["type"]
    if enemy_type == "normal":
        color = PURPLE
    elif enemy_type == "fast":
        color = RED
    elif enemy_type == "kamikaze":
        color = YELLOW
    
    # Main body
    pygame.draw.circle(screen, color, (x + size // 2, y + size // 2), size // 2)
    # Eyes
    pygame.draw.circle(screen, WHITE, (x + size // 4, y + size // 4), size // 8)
    pygame.draw.circle(screen, WHITE, (x + size * 3 // 4, y + size // 4), size // 8)
    if enemy_type == "boss":
        # Draw boss health bar
        health_bar_width = size * 2
        health_bar_height = 10
        pygame.draw.rect(screen, GRAY, (x - size // 2, y - 20, health_bar_width, health_bar_height))
        health_rect = pygame.Rect(x - size // 2, y - 20, health_bar_width * (enemy_data["health"] / 100), health_bar_height)
        pygame.draw.rect(screen, BOSS_COLOR, health_rect)

def create_enemies():
    """Generates a row of enemies based on difficulty."""
    global enemies, num_enemies, enemy_speed, wave, boss
    enemies = []
    
    wave += 1
    if wave % 3 == 0:
        # Create a boss
        boss_size = 100
        boss_rect = pygame.Rect(SCREEN_WIDTH // 2 - boss_size // 2, 50, boss_size, boss_size)
        boss = {"rect": boss_rect, "type": "boss", "health": 100, "speed": 1}
    else:
        boss = None
        # Increase number of enemies and speed based on score
        num_enemies = 10 + score // 500
        enemy_speed = 2 + score // 1000

        for _ in range(num_enemies):
            enemy_x = random.randint(0, SCREEN_WIDTH - enemy_size)
            enemy_y = random.randint(50, SCREEN_HEIGHT // 3)
            enemy_type = "normal"
            if random.random() < 0.2:
                enemy_type = "fast"
            if random.random() < 0.1: # Chance for a new kamikaze enemy
                enemy_type = "kamikaze"
            enemies.append({"rect": pygame.Rect(enemy_x, enemy_y, enemy_size, enemy_size), "type": enemy_type, "cooldown": 0})

def draw_stars(stars):
    """Draws a starry background."""
    for star in stars:
        pygame.draw.circle(screen, WHITE, star, 1)

def display_game_over(high_score):
    """Displays the game over screen and score with buttons."""
    global score
    
    if score > high_score:
        high_score = score
        save_high_score(high_score)

    game_over_text = font_lg.render("GAME OVER", True, WHITE)
    final_score_text = font_sm.render(f"Final Score: {score}", True, WHITE)
    high_score_text = font_sm.render(f"Highest Score: {high_score}", True, WHITE)
    
    restart_btn_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 120, 200, 50)
    exit_btn_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 190, 200, 50)
    
    restart_text = font_btn.render("Restart", True, BLACK)
    exit_text = font_btn.render("Exit", True, BLACK)

    text_rect = game_over_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
    final_score_rect = final_score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
    high_score_rect = high_score_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 70))
    
    screen.blit(game_over_text, text_rect)
    screen.blit(final_score_text, final_score_rect)
    screen.blit(high_score_text, high_score_rect)
    
    pygame.draw.rect(screen, GREEN, restart_btn_rect, border_radius=10)
    pygame.draw.rect(screen, RED, exit_btn_rect, border_radius=10)
    screen.blit(restart_text, restart_text.get_rect(center=restart_btn_rect.center))
    screen.blit(exit_text, exit_text.get_rect(center=exit_btn_rect.center))
    
    pygame.display.flip()
    
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if restart_btn_rect.collidepoint(event.pos):
                    return "restart"
                elif exit_btn_rect.collidepoint(event.pos):
                    pygame.quit()
                    sys.exit()
    return "exit"

def show_start_screen(stars, cap, hands):
    """Displays the start screen with a button to begin the game."""
    title_text = font_title.render("SPACE INVADERS", True, WHITE)
    start_btn_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 + 50, 200, 50)
    start_text = font_btn.render("START", True, BLACK)

    def is_open_hand(hand_landmarks):
        """Detects an open hand gesture based on finger tip positions."""
        if not hand_landmarks:
            return False
        # Check if index and middle finger tips are above their knuckles
        index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
        middle_tip = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
        index_mcp = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_MCP]
        middle_mcp = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_MCP]
        
        if index_tip.y < index_mcp.y and middle_tip.y < middle_mcp.y:
            return True
        return False
        
    while True:
        # Check for start gesture
        ret, frame = cap.read()
        if not ret:
            continue
        
        frame = cv2.flip(frame, 1)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(frame_rgb)
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                if is_open_hand(hand_landmarks):
                    return # Start the game

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        screen.fill(BLACK)
        draw_stars(stars)
        screen.blit(title_text, title_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50)))
        
        # Draw Start button
        pygame.draw.rect(screen, GREEN, start_btn_rect, border_radius=10)
        screen.blit(start_text, start_text.get_rect(center=start_btn_rect.center))
        
        pygame.display.flip()

def main_game_loop(stars, cap, hands):
    """Main function to run the game."""
    global score, game_over, player_x, enemies, projectiles, high_score, player_lives, double_shot_timer, shoot_double, combo_multiplier, wave
    global boss, player_shielded, shield_timer, score_popups
    
    score = 0
    game_over = False
    player_lives = 3
    combo_multiplier = 1
    wave = 0
    player_shielded = False
    shield_timer = 0
    
    high_score = load_high_score()
    create_enemies()
    projectiles = []
    enemy_projectiles = []
    score_popups = []
    particles = []
    
    last_shot_time = pygame.time.get_ticks()
    shot_delay = 500
    
    comets = []
    
    def is_fist(hand_landmarks):
        """Detects a fist gesture based on finger tip positions."""
        if not hand_landmarks:
            return False
        # Check if a few key finger tips are below their knuckles
        index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
        middle_tip = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
        index_mcp = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_MCP]
        middle_mcp = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_MCP]
        
        if index_tip.y > index_mcp.y and middle_tip.y > middle_mcp.y:
            return True
        return False
        
    def create_particles(x, y, color):
        for _ in range(10):
            angle = random.uniform(0, 2 * 3.14159)
            speed = random.uniform(1, 5)
            particles.append({
                "x": x, "y": y,
                "vx": speed * pygame.math.Vector2(1, 0).rotate_rad(angle).x,
                "vy": speed * pygame.math.Vector2(1, 0).rotate_rad(angle).y,
                "color": color,
                "radius": 4
            })

    # --- Game Loop ---
    while not game_over:
        # Handle Pygame events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game_over = True
                
        # Read frame from webcam (in the background)
        ret, frame = cap.read()
        if not ret:
            continue

        # Process hand landmarks
        frame = cv2.flip(frame, 1)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(frame_rgb)
        
        move_hand_x = -1
        shoot_hand_found = False
        
        if results.multi_hand_landmarks:
            for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
                # Identify left vs right hand for dual control
                handedness = results.multi_handedness[i].classification[0].label
                
                if handedness == "Left":
                    index_finger_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
                    move_hand_x = int(index_finger_tip.x * SCREEN_WIDTH)
                elif handedness == "Right":
                    if is_fist(hand_landmarks):
                        shoot_hand_found = True
        
        # Update player position
        if move_hand_x != -1:
            player_x = move_hand_x
            player_x = max(0, min(player_x, SCREEN_WIDTH - player_size))
            
        # Handle player shooting
        current_time = pygame.time.get_ticks()
        if shoot_hand_found and current_time - last_shot_time > shot_delay:
            if shoot_double:
                projectiles.append(pygame.Rect(player_x + player_size // 4 - projectile_size // 2, player_y, projectile_size, projectile_size))
                projectiles.append(pygame.Rect(player_x + player_size * 3 // 4 - projectile_size // 2, player_y, projectile_size, projectile_size))
            else:
                projectiles.append(pygame.Rect(player_x + player_size // 2 - projectile_size // 2, player_y, projectile_size, projectile_size))
            last_shot_time = current_time
            create_particles(player_x + player_size // 2, player_y + player_size, CYAN)
            if shoot_sound:
                shoot_sound.play()
                
        # Update power-up timer
        if shoot_double and pygame.time.get_ticks() - double_shot_timer > 10000:
            shoot_double = False
        if player_shielded and pygame.time.get_ticks() - shield_timer > 10000:
            player_shielded = False


        # Update animated stars
        for i in range(len(stars)):
            stars[i] = (stars[i][0], (stars[i][1] + 1) % SCREEN_HEIGHT)
        
        # Add new comets periodically
        if random.random() < 0.01:
            comets.append([random.randint(0, SCREEN_WIDTH), 0, random.randint(3, 8)])

        # Update and draw comets
        comets_to_remove = []
        for comet in comets:
            pygame.draw.line(screen, WHITE, (comet[0], comet[1]), (comet[0], comet[1] + comet[2]), 2)
            comet[1] += comet[2] * 2
            if comet[1] > SCREEN_HEIGHT:
                comets_to_remove.append(comet)
        comets = [c for c in comets if c not in comets_to_remove]

        # Update enemies
        for enemy in enemies[:]:
            if enemy["type"] == "fast":
                enemy["rect"].y += enemy_speed * 1.5
            elif enemy["type"] == "kamikaze":
                # Kamikaze enemy logic: moves towards the player
                direction_x = player_x - enemy["rect"].x
                direction_y = player_y - enemy["rect"].y
                dist = math.sqrt(direction_x**2 + direction_y**2)
                if dist > 0:
                    enemy["rect"].x += enemy_speed * direction_x / dist
                    enemy["rect"].y += enemy_speed * direction_y / dist
            else:
                enemy["rect"].y += enemy_speed
            
            # Enemy shoots back
            if random.random() < 0.002: # chance to shoot
                enemy_projectiles.append(pygame.Rect(enemy["rect"].x + enemy["rect"].width // 2, enemy["rect"].y + enemy["rect"].height, 5, 10))
            
            if enemy["rect"].y > SCREEN_HEIGHT:
                enemies.remove(enemy)
                player_lives -= 1
                combo_multiplier = 1 # Reset combo on missed enemy
                if player_lives <= 0:
                    game_over = True
                if not enemies and boss is None:
                    create_enemies()
                break
            
        # Update boss
        if boss:
            boss["rect"].y += boss["speed"]
            if random.random() < 0.01:
                enemy_projectiles.append(pygame.Rect(boss["rect"].x + boss["rect"].width // 2, boss["rect"].y + boss["rect"].height, 5, 10))
            if boss["rect"].y > SCREEN_HEIGHT:
                player_lives -= 1
                game_over = True
        
        # Update player projectiles and check for collisions
        for projectile in projectiles[:]:
            projectile.y -= projectile_speed
            
            if boss and projectile.colliderect(boss["rect"]):
                boss["health"] -= 10
                projectiles.remove(projectile)
                combo_multiplier += 1
                create_particles(projectile.x, projectile.y, ORANGE)
                if boss["health"] <= 0:
                    create_particles(boss["rect"].x + boss["rect"].width // 2, boss["rect"].y + boss["rect"].height // 2, BOSS_COLOR)
                    score += 500 * combo_multiplier
                    boss = None
                    if explosion_sound:
                        explosion_sound.play()
                break
            
            for enemy in enemies[:]:
                if projectile.colliderect(enemy["rect"]):
                    score_value = 10 * combo_multiplier
                    score_popups.append({"text": f"+{score_value}", "x": enemy["rect"].x, "y": enemy["rect"].y, "dy": -1})
                    create_particles(enemy["rect"].x + enemy_size // 2, enemy["rect"].y + enemy_size // 2, RED)
                    enemies.remove(enemy)
                    projectiles.remove(projectile)
                    score += score_value
                    combo_multiplier += 1
                    if explosion_sound:
                        explosion_sound.play()
                    if not enemies and boss is None:
                        create_enemies()
                    break
            
            if projectile.y < 0:
                projectiles.remove(projectile)
                combo_multiplier = 1 # Reset combo on missed shot
        
        # Update enemy projectiles and check for player collision
        for e_projectile in enemy_projectiles[:]:
            e_projectile.y += enemy_projectile_speed
            if e_projectile.colliderect(pygame.Rect(player_x, player_y, player_size, player_size)):
                if not player_shielded:
                    enemy_projectiles.remove(e_projectile)
                    player_lives -= 1
                    if hit_sound:
                        hit_sound.play()
                    if player_lives <= 0:
                        game_over = True
                else:
                    enemy_projectiles.remove(e_projectile)
            if e_projectile.y > SCREEN_HEIGHT:
                enemy_projectiles.remove(e_projectile)
        
        # Add a new power-up
        if random.random() < 0.001 and not powerups:
            powerup_type = random.choice(powerup_types)
            powerups.append({"rect": pygame.Rect(random.randint(0, SCREEN_WIDTH - powerup_size), -powerup_size, powerup_size, powerup_size), "type": powerup_type})
            
        # Update and check for power-up collisions
        for powerup in powerups[:]:
            powerup["rect"].y += powerup_speed
            if powerup["rect"].colliderect(pygame.Rect(player_x, player_y, player_size, player_size)):
                if powerup["type"] == "double_shot":
                    shoot_double = True
                    double_shot_timer = pygame.time.get_ticks()
                elif powerup["type"] == "shield":
                    player_shielded = True
                    shield_timer = pygame.time.get_ticks()
                powerups.remove(powerup)
                if powerup_sound:
                    powerup_sound.play()
            if powerup["rect"].y > SCREEN_HEIGHT:
                powerups.remove(powerup)

        # Update and draw particles
        for p in particles[:]:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["radius"] -= 0.1
            if p["radius"] > 0:
                pygame.draw.circle(screen, p["color"], (int(p["x"]), int(p["y"])), int(p["radius"]))
            else:
                particles.remove(p)

        # Update and draw score popups
        for popup in score_popups[:]:
            popup_text = font_score_popup.render(popup["text"], True, YELLOW)
            screen.blit(popup_text, (popup["x"], int(popup["y"])))
            popup["y"] += popup["dy"]
            popup["dy"] += 0.05 # Gravity effect
            if popup["y"] < popup["y"] - 50:
                score_popups.remove(popup)


        # --- Drawing ---
        screen.fill(BLACK)
        draw_stars(stars)
        
        # Draw power-ups
        for powerup in powerups:
            if powerup["type"] == "double_shot":
                pygame.draw.rect(screen, YELLOW, powerup["rect"])
            elif powerup["type"] == "shield":
                pygame.draw.circle(screen, SHIELD_COLOR, powerup["rect"].center, powerup_size // 2, 2)


        # Draw player spaceship
        draw_spaceship(player_x, player_y, player_size)
        if player_shielded:
            pygame.draw.circle(screen, SHIELD_COLOR, (player_x + player_size // 2, player_y + player_size // 2), player_size, 3)

        # Draw projectiles and enemies
        for projectile in projectiles:
            pygame.draw.rect(screen, ORANGE, projectile)
        for enemy in enemies:
            draw_enemy(enemy["rect"].x, enemy["rect"].y, enemy["rect"].width, enemy)
        if boss:
            draw_enemy(boss["rect"].x, boss["rect"].y, boss["rect"].width, boss)
            
        # Draw enemy projectiles
        for e_projectile in enemy_projectiles:
            pygame.draw.rect(screen, RED, e_projectile)
        
        # Draw scoreboards and health
        score_text = font_sm.render(f"Score: {score}", True, WHITE)
        high_score_text = font_sm.render(f"High Score: {high_score}", True, WHITE)
        lives_text = font_sm.render(f"Lives: {player_lives}", True, WHITE)
        combo_text = font_combo.render(f"x{combo_multiplier}", True, YELLOW)
        
        screen.blit(score_text, (10, 10))
        screen.blit(high_score_text, (SCREEN_WIDTH - high_score_text.get_width() - 10, 10))
        screen.blit(lives_text, (10, 50))
        if combo_multiplier > 1:
            screen.blit(combo_text, (SCREEN_WIDTH // 2 - combo_text.get_width() // 2, 10))
        
        # Update score popups
        score_popups_to_remove = []
        for popup in score_popups:
            popup_text = font_score_popup.render(popup["text"], True, YELLOW)
            popup["y"] += popup["dy"]
            popup["dy"] += 0.05
            screen.blit(popup_text, (popup["x"], int(popup["y"])))
            if popup["y"] < popup["y"] - 50:
                score_popups_to_remove.append(popup)
        
        score_popups = [p for p in score_popups if p not in score_popups_to_remove]
        
        pygame.display.flip()
        pygame.time.Clock().tick(60)

    return display_game_over(high_score)
    
# Initial call to run the game
stars = [(random.randint(0, SCREEN_WIDTH), random.randint(0, SCREEN_HEIGHT)) for _ in range(200)]
# --- Webcam and MediaPipe setup for background tracking ---
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5
)
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Could not open webcam.")
    sys.exit()

while True:
    show_start_screen(stars, cap, hands)
    action = main_game_loop(stars, cap, hands)
    if action == "restart":
        continue
    else:
        break
