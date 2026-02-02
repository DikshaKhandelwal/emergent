import pygame
import subprocess
import sys
import os
import random

# --- CONFIG ---
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 720
BG = (10, 10, 15)
CARD_COLOR = (25, 25, 35)
HOVER_COLOR = (40, 40, 60)
ACCENT_COLOR = (100, 200, 255)

class SimulationCard:
    def __init__(self, title, description, script_name, color, x, y, width=320, height=200):
        self.title = title
        self.description = description
        self.script_name = script_name
        self.color = color
        self.rect = pygame.Rect(x, y, width, height)
        self.hovered = False
        self.pulse = 0
        
    def update(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)
        self.pulse += 0.1
        
    def draw(self, screen, font, small_font, tiny_font):
        # Card background with pulse effect
        if self.hovered:
            pulse_offset = int(5 * abs(pygame.math.Vector2(1, 0).rotate(self.pulse * 50).x))
            color = tuple(min(255, c + pulse_offset) for c in HOVER_COLOR)
        else:
            color = CARD_COLOR
        
        pygame.draw.rect(screen, color, self.rect, border_radius=10)
        pygame.draw.rect(screen, self.color, self.rect, 3, border_radius=10)
        
        # Animated accent bar
        bar_width = self.rect.width - 20
        bar_progress = (abs(pygame.math.Vector2(1, 0).rotate(self.pulse * 30).x) + 1) / 2
        pygame.draw.rect(screen, self.color, 
                        (self.rect.x + 10, self.rect.y + 10, int(bar_width * bar_progress), 4),
                        border_radius=2)
        
        # Title
        title_text = font.render(self.title, True, self.color)
        screen.blit(title_text, (self.rect.x + 15, self.rect.y + 25))
        
        # Description with word wrap
        words = self.description.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + word + " "
            if tiny_font.size(test_line)[0] < self.rect.width - 30:
                current_line = test_line
            else:
                lines.append(current_line)
                current_line = word + " "
        lines.append(current_line)
        
        for i, line in enumerate(lines[:6]):
            desc_text = tiny_font.render(line.strip(), True, (180, 180, 200))
            screen.blit(desc_text, (self.rect.x + 15, self.rect.y + 60 + i * 16))
        
        # Hover indicator
        if self.hovered:
            arrow = small_font.render("▶ Click to Launch", True, self.color)
            screen.blit(arrow, (self.rect.x + 15, self.rect.y + self.rect.height - 30))
    
    def launch(self):
        """Launch the simulation in a new process"""
        script_path = os.path.join(os.path.dirname(__file__), self.script_name)
        if os.path.exists(script_path):
            subprocess.Popen([sys.executable, script_path])
            return True
        return False

# --- SIMULATION ---
pygame.init()
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("🧬 Emergent Behavior Lab")
clock = pygame.time.Clock()

font = pygame.font.Font(None, 28)
small_font = pygame.font.Font(None, 18)
big_font = pygame.font.Font(None, 48)
tiny_font = pygame.font.Font(None, 14)

# Create simulation cards
cards = [
    SimulationCard(
        "Mutating Life",
        "Self-evolving cellular automata where rules mutate every N generations. Features immortal cells, entropy tracking, random events, and AI-powered insights. Watch chaos emerge from order!",
        "mutating_life.py",
        (255, 100, 255),
        50, 150
    ),
    SimulationCard(
        "Adaptive Sort",
        "Intelligent sorting visualization that detects patterns and switches algorithms in real-time. Includes pattern recognition, efficiency tracking, generative music, and AI commentary on emergent optimization.",
        "adaptive_sort.py",
        (100, 255, 200),
        390, 150
    ),
    SimulationCard(
        "Emergent Language",
        "Multi-agent system where autonomous agents develop communication through signals. Watch emergent language patterns form as agents learn context-specific signaling with AI narration.",
        "emergent_language.py",
        (255, 200, 100),
        730, 150
    )
]

# Particle system for background
particles = []
for _ in range(100):
    particles.append({
        'x': pygame.math.Vector2(
            random.randint(0, WINDOW_WIDTH),
            random.randint(0, WINDOW_HEIGHT)
        ),
        'vel': pygame.math.Vector2(
            random.uniform(-0.5, 0.5),
            random.uniform(-0.5, 0.5)
        ),
        'size': random.randint(1, 3),
        'color': random.choice([
            (100, 100, 150),
            (150, 100, 200),
            (100, 150, 200)
        ])
    })

running = True

while running:
    mouse_pos = pygame.mouse.get_pos()
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.MOUSEBUTTONDOWN:
            for card in cards:
                if card.hovered:
                    card.launch()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_1:
                cards[0].launch()
            elif event.key == pygame.K_2:
                cards[1].launch()
            elif event.key == pygame.K_3:
                cards[2].launch()
    
    # Update particles
    for p in particles:
        p['x'] += p['vel']
        
        # Wrap around
        if p['x'].x < 0:
            p['x'].x = WINDOW_WIDTH
        if p['x'].x > WINDOW_WIDTH:
            p['x'].x = 0
        if p['x'].y < 0:
            p['x'].y = WINDOW_HEIGHT
        if p['x'].y > WINDOW_HEIGHT:
            p['x'].y = 0
    
    # Update cards
    for card in cards:
        card.update(mouse_pos)
    
    # --- RENDERING ---
    screen.fill(BG)
    
    # Draw particles
    for p in particles:
        pygame.draw.circle(screen, p['color'], (int(p['x'].x), int(p['x'].y)), p['size'])
    
    # Title with glow effect
    title_text = "EMERGENT BEHAVIOR LAB"
    
    # Glow layers
    for offset in range(3, 0, -1):
        alpha = 50
        glow = big_font.render(title_text, True, (50, 100, 150))
        glow.set_alpha(alpha)
        screen.blit(glow, (WINDOW_WIDTH // 2 - big_font.size(title_text)[0] // 2 - offset, 40 - offset))
        screen.blit(glow, (WINDOW_WIDTH // 2 - big_font.size(title_text)[0] // 2 + offset, 40 + offset))
    
    # Main title
    title = big_font.render(title_text, True, ACCENT_COLOR)
    title_rect = title.get_rect(center=(WINDOW_WIDTH // 2, 50))
    screen.blit(title, title_rect)
    
    # Subtitle
    subtitle = small_font.render("Choose a simulation to explore emergent phenomena", True, (150, 150, 180))
    subtitle_rect = subtitle.get_rect(center=(WINDOW_WIDTH // 2, 90))
    screen.blit(subtitle, subtitle_rect)
    
    # Draw cards
    for card in cards:
        card.draw(screen, font, small_font, tiny_font)
    
    # Footer
    footer_y = WINDOW_HEIGHT - 40
    footer = tiny_font.render("Press ESC to exit  |  Click cards or press 1/2/3 to launch simulations", True, (100, 100, 120))
    footer_rect = footer.get_rect(center=(WINDOW_WIDTH // 2, footer_y))
    screen.blit(footer, footer_rect)
    
    # Credits
    credits = tiny_font.render("AI-Enhanced | OpenAI GPT-4o-mini | Pygame", True, (80, 80, 100))
    credits_rect = credits.get_rect(center=(WINDOW_WIDTH // 2, footer_y + 18))
    screen.blit(credits, credits_rect)
    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
