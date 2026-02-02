import pygame
import numpy as np
import random
from collections import deque
import time
from openai import OpenAI
import threading
import math
import os

# --- CONFIG ---
GRID_SIZE = 120  # Slightly bigger grid
CELL_SIZE = 6    # Bigger cells for visibility
WINDOW_SIZE = GRID_SIZE * CELL_SIZE
UI_WIDTH = 380   # Wider UI panel
MUTATION_INTERVAL = 50
FPS = 20

# OpenAI - Load from config.py or environment
try:
    from config import OPENAI_API_KEY
    client = OpenAI(api_key=OPENAI_API_KEY)
except ImportError:
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("Warning: No API key found. Copy config_template.py to config.py and add your key.")
        print("AI features will be disabled.")
    client = OpenAI(api_key=api_key) if api_key else None

# --- Colors ---
BG = (10, 10, 15)
DEAD_COLOR = (20, 20, 30)
ALIVE_COLOR = (0, 255, 200)
DYING_COLOR = (255, 100, 100)
BIRTH_COLOR = (255, 255, 100)
IMMORTAL_COLOR = (255, 0, 255)

class AIAnalyzer:
    def __init__(self, client):
        self.client = client
        self.last_analysis_time = 0
        self.analysis_interval = 12
        self.current_insight = "Observing initial conditions..."
        self.is_analyzing = False
        
    def analyze_async(self, life):
        if self.is_analyzing:
            return
        
        current_time = time.time()
        if current_time - self.last_analysis_time < self.analysis_interval:
            return
            
        self.last_analysis_time = current_time
        self.is_analyzing = True
        
        thread = threading.Thread(target=self._do_analysis, args=(life,))
        thread.daemon = True
        thread.start()
    
    def _do_analysis(self, life):
        try:
            rules = life.get_rules_string()
            pop = life.population_history[-1] if life.population_history else 0
            pop_trend = "stable"
            if len(life.population_history) > 10:
                recent = list(life.population_history)[-10:]
                if recent[-1] > recent[0] * 1.5:
                    pop_trend = "exploding"
                elif recent[-1] < recent[0] * 0.5:
                    pop_trend = "collapsing"
            
            entropy = life.calculate_entropy()
            
            observation = f"""Generation {life.generation}, Rules: {rules}
Population: {pop} ({pop_trend})
Entropy: {entropy:.2f}
Mutations: {life.mutation_count}
Immortal cells: {np.sum(life.immortal_grid)}

Describe the current state in ONE dramatic/insightful sentence (max 12 words). Be creative and scientific."""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a poetic scientist observing evolving cellular automata. Be insightful and dramatic."},
                    {"role": "user", "content": observation}
                ],
                max_tokens=40,
                temperature=0.9
            )
            self.current_insight = response.choices[0].message.content.strip().strip('"')
        except Exception as e:
            self.current_insight = f"[AI pondering: {str(e)[:25]}...]"
        finally:
            self.is_analyzing = False

class MutatingLife:
    def __init__(self, size):
        self.size = size
        self.grid = np.zeros((size, size), dtype=int)
        self.next_grid = np.zeros((size, size), dtype=int)
        self.generation = 0
        self.mutation_count = 0
        
        self.immortal_grid = np.zeros((size, size), dtype=bool)
        self.age_grid = np.zeros((size, size), dtype=int)
        
        self.survival_rules = [2, 3]
        self.birth_rules = [3]
        self.mutation_mode = "normal"
        
        # Music
        self.music_enabled = True
        self.note_cooldown = 0
        
        self.rule_history = []
        self.rule_history.append((self.survival_rules.copy(), self.birth_rules.copy()))
        
        self.changes = np.zeros((size, size), dtype=int)
        self.population_history = deque(maxlen=100)
        self.entropy_history = deque(maxlen=100)
        
        self.last_event = None
        self.event_timer = 0
        
    def randomize(self, density=0.3):
        self.grid = np.random.choice([0, 1], size=(self.size, self.size), 
                                     p=[1-density, density])
    
    def add_pattern(self, pattern_name, x, y):
        patterns = {
            'glider': [(0,1), (1,2), (2,0), (2,1), (2,2)],
            'blinker': [(0,1), (1,1), (2,1)],
            'pulsar': [(0,2), (0,3), (0,4), (0,8), (0,9), (0,10),
                      (2,0), (3,0), (4,0), (8,0), (9,0), (10,0),
                      (2,5), (3,5), (4,5), (8,5), (9,5), (10,5),
                      (2,7), (3,7), (4,7), (8,7), (9,7), (10,7),
                      (5,2), (5,3), (5,4), (5,8), (5,9), (5,10),
                      (7,2), (7,3), (7,4), (7,8), (7,9), (7,10)],
            'beacon': [(0,0), (0,1), (1,0), (2,3), (3,2), (3,3)],
        }
        
        if pattern_name in patterns:
            for dx, dy in patterns[pattern_name]:
                if 0 <= x+dx < self.size and 0 <= y+dy < self.size:
                    self.grid[x+dx, y+dy] = 1
    
    def mutate_rules(self):
        self.mutation_count += 1
        
        if self.mutation_mode == "aggressive":
            mutation_type = random.choice(['radical', 'radical', 'both', 'chaos'])
        elif self.mutation_mode == "conservative":
            mutation_type = random.choice(['survival', 'birth', 'birth'])
        else:
            mutation_type = random.choice(['survival', 'birth', 'both', 'radical', 'chaos', 'event'])
        
        if mutation_type == 'survival' or mutation_type == 'both':
            if random.random() < 0.5:
                new_rule = random.randint(0, 8)
                if new_rule not in self.survival_rules:
                    self.survival_rules.append(new_rule)
            else:
                if len(self.survival_rules) > 1:
                    self.survival_rules.pop(random.randint(0, len(self.survival_rules)-1))
        
        if mutation_type == 'birth' or mutation_type == 'both':
            if random.random() < 0.5:
                new_rule = random.randint(0, 8)
                if new_rule not in self.birth_rules:
                    self.birth_rules.append(new_rule)
            else:
                if len(self.birth_rules) > 1:
                    self.birth_rules.pop(random.randint(0, len(self.birth_rules)-1))
        
        if mutation_type == 'radical':
            num_survival = random.randint(1, 4)
            num_birth = random.randint(1, 3)
            self.survival_rules = random.sample(range(9), num_survival)
            self.birth_rules = random.sample(range(9), num_birth)
        
        if mutation_type == 'chaos':
            self.survival_rules = random.sample(range(9), random.randint(3, 7))
            self.birth_rules = random.sample(range(9), random.randint(2, 5))
            self.last_event = "CHAOS MUTATION"
            self.event_timer = 120
        
        if mutation_type == 'event':
            events = ['immortal_spawn', 'age_boost', 'population_cull']
            event = random.choice(events)
            
            if event == 'immortal_spawn':
                num_immortal = random.randint(5, 20)
                for _ in range(num_immortal):
                    x, y = random.randint(0, self.size-1), random.randint(0, self.size-1)
                    if self.grid[x, y] == 1:
                        self.immortal_grid[x, y] = True
                self.last_event = "IMMORTALS SPAWNED"
                self.event_timer = 120
                
            elif event == 'age_boost':
                self.last_event = "ELDER POWER"
                self.event_timer = 120
                
            elif event == 'population_cull':
                mask = np.random.random((self.size, self.size)) < 0.3
                self.grid[mask & ~self.immortal_grid] = 0
                self.last_event = "MASS EXTINCTION"
                self.event_timer = 120
        
        self.survival_rules.sort()
        self.birth_rules.sort()
        self.rule_history.append((self.survival_rules.copy(), self.birth_rules.copy()))
        
        return mutation_type
    
    def count_neighbors(self, x, y):
        count = 0
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                nx = (x + dx) % self.size
                ny = (y + dy) % self.size
                count += self.grid[nx, ny]
        return count
    
    def calculate_entropy(self):
        transitions = 0
        for x in range(self.size - 1):
            for y in range(self.size - 1):
                if self.grid[x, y] != self.grid[x+1, y]:
                    transitions += 1
                if self.grid[x, y] != self.grid[x, y+1]:
                    transitions += 1
        return transitions / (self.size * self.size * 2)
    
    def generate_music(self, generation):
        """Generate procedural music based on cellular patterns"""
        if not self.music_enabled or self.note_cooldown > 0:
            self.note_cooldown = max(0, self.note_cooldown - 1)
            return
        
        # Sample key regions of the grid
        center_pop = np.sum(self.grid[50:70, 50:70])
        top_pop = np.sum(self.grid[0:30, :])
        bottom_pop = np.sum(self.grid[90:120, :])
        left_pop = np.sum(self.grid[:, 0:30])
        right_pop = np.sum(self.grid[:, 90:120])
        
        total_pop = np.sum(self.grid)
        entropy = self.calculate_entropy()
        
        # Map patterns to musical parameters
        base_freq = 200 + (total_pop / (self.size * self.size)) * 600
        
        frequencies = []
        
        if center_pop > 50:
            frequencies.append(base_freq)
        if top_pop > 100:
            frequencies.append(base_freq * 1.5)
        if bottom_pop > 100:
            frequencies.append(base_freq * 1.25)
        if left_pop > 100:
            frequencies.append(base_freq * 2)
        if right_pop > 100:
            frequencies.append(base_freq * 1.33)
        
        duration = int(50 + entropy * 150)
        
        immortal_count = np.sum(self.immortal_grid)
        if immortal_count > 0 and random.random() < 0.3:
            frequencies.append(base_freq * 3)
        
        if frequencies and generation % 2 == 0:
            self.play_chord(frequencies, duration)
            self.note_cooldown = 2
    
    def play_chord(self, frequencies, duration_ms):
        """Generate and play a chord from multiple frequencies"""
        sample_rate = 22050
        duration_s = duration_ms / 1000.0
        samples = int(sample_rate * duration_s)
        
        wave = np.zeros(samples)
        for freq in frequencies[:4]:
            t = np.linspace(0, duration_s, samples)
            sine = np.sin(2 * np.pi * freq * t)
            triangle = 2 * np.abs(2 * (t * freq - np.floor(t * freq + 0.5))) - 1
            wave += (0.7 * sine + 0.3 * triangle) / len(frequencies)
        
        envelope = np.ones(samples)
        fade_len = int(samples * 0.1)
        envelope[:fade_len] = np.linspace(0, 1, fade_len)
        envelope[-fade_len:] = np.linspace(1, 0, fade_len)
        wave *= envelope
        
        wave = np.clip(wave * 0.3, -1, 1)
        wave = (wave * 32767).astype(np.int16)
        stereo = np.column_stack((wave, wave))
        
        try:
            sound = pygame.sndarray.make_sound(stereo)
            sound.play()
        except:
            pass
    
    def step(self):
        self.changes.fill(0)
        
        for x in range(self.size):
            for y in range(self.size):
                neighbors = self.count_neighbors(x, y)
                current = self.grid[x, y]
                
                if current == 1:
                    self.age_grid[x, y] += 1
                    is_immortal = self.immortal_grid[x, y]
                    
                    if neighbors in self.survival_rules or is_immortal:
                        self.next_grid[x, y] = 1
                    else:
                        self.next_grid[x, y] = 0
                        self.changes[x, y] = -1
                        self.age_grid[x, y] = 0
                        self.immortal_grid[x, y] = False
                else:
                    if neighbors in self.birth_rules:
                        self.next_grid[x, y] = 1
                        self.changes[x, y] = 1
                        self.age_grid[x, y] = 0
                    else:
                        self.next_grid[x, y] = 0
        
        self.grid, self.next_grid = self.next_grid, self.grid
        self.generation += 1
        
        population = np.sum(self.grid)
        self.population_history.append(population)
        
        entropy = self.calculate_entropy()
        self.entropy_history.append(entropy)
        
        # Generate music
        self.generate_music(self.generation)
        
        if self.event_timer > 0:
            self.event_timer -= 1
        
        if self.generation % MUTATION_INTERVAL == 0:
            return self.mutate_rules()
        
        return None
    
    def get_rules_string(self):
        birth_str = ''.join(map(str, self.birth_rules))
        survival_str = ''.join(map(str, self.survival_rules))
        return f"B{birth_str}/S{survival_str}"

# --- SIMULATION ---
pygame.init()
pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
screen = pygame.display.set_mode((WINDOW_SIZE + UI_WIDTH, WINDOW_SIZE), pygame.RESIZABLE)
pygame.display.set_caption("🧬 Mutating Life - AI Enhanced")
clock = pygame.time.Clock()

font = pygame.font.Font(None, 20)
small_font = pygame.font.Font(None, 16)
big_font = pygame.font.Font(None, 26)
tiny_font = pygame.font.Font(None, 12)

life = MutatingLife(GRID_SIZE)
life.randomize(density=0.25)

life.add_pattern('glider', 10, 10)
life.add_pattern('pulsar', 30, 30)
life.add_pattern('beacon', 60, 60)

analyzer = AIAnalyzer(client)

running = True
paused = False
show_changes = True
show_age = False
mutation_flash = 0
last_mutation_type = None

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                paused = not paused
            if event.key == pygame.K_r:
                life.randomize(density=0.3)
                life.generation = 0
            if event.key == pygame.K_c:
                life.grid.fill(0)
            if event.key == pygame.K_v:
                show_changes = not show_changes
            if event.key == pygame.K_m:
                mt = life.mutate_rules()
                mutation_flash = 60
                last_mutation_type = mt
            if event.key == pygame.K_a:
                show_age = not show_age
            if event.key == pygame.K_1:
                life.mutation_mode = "normal"
            if event.key == pygame.K_2:
                life.mutation_mode = "aggressive"
            elif event.key == pygame.K_3:
                life.mutation_mode = "conservative"
            elif event.key == pygame.K_s:
                life.music_enabled = not life.music_enabled
            elif event.key == pygame.K_i:
                for _ in range(10):
                    x, y = random.randint(0, GRID_SIZE-1), random.randint(0, GRID_SIZE-1)
                    life.grid[x, y] = 1
                    life.immortal_grid[x, y] = True
        
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos
            if mx < WINDOW_SIZE and my < WINDOW_SIZE:
                gx, gy = mx // CELL_SIZE, my // CELL_SIZE
                life.grid[gx, gy] = 1 - life.grid[gx, gy]
    
    if not paused:
        mutation_type = life.step()
        if mutation_type:
            mutation_flash = 60
            last_mutation_type = mutation_type
        
        if life.generation % 30 == 0:
            analyzer.analyze_async(life)
    
    if mutation_flash > 0:
        mutation_flash -= 1
    
    # Draw
    screen.fill(BG)
    
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE-1, CELL_SIZE-1)
            
            if life.grid[x, y] == 1:
                if life.immortal_grid[x, y]:
                    color = IMMORTAL_COLOR
                elif show_age and life.age_grid[x, y] > 10:
                    age_factor = min(255, 150 + life.age_grid[x, y] * 3)
                    color = (age_factor, age_factor, 255)
                elif show_changes and life.changes[x, y] == 1:
                    color = BIRTH_COLOR
                else:
                    color = ALIVE_COLOR
                pygame.draw.rect(screen, color, rect)
            elif show_changes and life.changes[x, y] == -1:
                pygame.draw.rect(screen, DYING_COLOR, rect)
            else:
                pygame.draw.rect(screen, DEAD_COLOR, rect)
    
    # UI Panel
    panel_x = WINDOW_SIZE + 10
    
    title = font.render("🧬 MUTATING LIFE", True, (255, 255, 255))
    screen.blit(title, (panel_x, 15))
    
    mode_color = {
        "normal": (100, 200, 255),
        "aggressive": (255, 100, 100),
        "conservative": (100, 255, 100)
    }
    mode_text = small_font.render(f"Mode: {life.mutation_mode.upper()}", True, mode_color[life.mutation_mode])
    screen.blit(mode_text, (panel_x, 40))
    
    gen_text = small_font.render(f"Generation: {life.generation}", True, (200, 200, 200))
    screen.blit(gen_text, (panel_x, 65))
    
    mut_text = small_font.render(f"Mutations: {life.mutation_count}", True, (200, 200, 200))
    screen.blit(mut_text, (panel_x, 85))
    
    next_mut = MUTATION_INTERVAL - (life.generation % MUTATION_INTERVAL)
    countdown_text = small_font.render(f"Next in: {next_mut}", True, (255, 200, 100))
    screen.blit(countdown_text, (panel_x, 105))
    
    current_entropy = life.entropy_history[-1] if life.entropy_history else 0
    entropy_text = small_font.render(f"Entropy: {current_entropy:.3f}", True, (150, 150, 255))
    screen.blit(entropy_text, (panel_x, 125))
    
    if life.event_timer > 0:
        pygame.draw.rect(screen, (100, 20, 20), (panel_x - 5, 145, UI_WIDTH - 10, 25))
        pygame.draw.rect(screen, (255, 100, 100), (panel_x - 5, 145, UI_WIDTH - 10, 25), 2)
        event_surf = small_font.render(f"⚡ {life.last_event}", True, (255, 255, 100))
        screen.blit(event_surf, (panel_x + 5, 150))
    
    # AI Insight
    ai_y = 175
    pygame.draw.rect(screen, (30, 20, 50), (panel_x - 5, ai_y, UI_WIDTH - 10, 80))
    pygame.draw.rect(screen, (150, 100, 255), (panel_x - 5, ai_y, UI_WIDTH - 10, 80), 2)
    
    ai_label = small_font.render("🤖 AI OBSERVER:", True, (150, 100, 255))
    screen.blit(ai_label, (panel_x + 5, ai_y + 5))
    
    if analyzer.is_analyzing:
        thinking = font.render("● analyzing patterns...", True, (255, 200, 100))
        screen.blit(thinking, (panel_x + 5, ai_y + 28))
    else:
        insight = analyzer.current_insight
        words = insight.split()
        lines = []
        current_line = []
        for word in words:
            current_line.append(word)
            test_line = " ".join(current_line)
            if small_font.size(test_line)[0] > UI_WIDTH - 20:
                current_line.pop()
                lines.append(" ".join(current_line))
                current_line = [word]
        if current_line:
            lines.append(" ".join(current_line))
        
        for i, line in enumerate(lines[:3]):
            line_surf = small_font.render(line, True, (255, 255, 255))
            screen.blit(line_surf, (panel_x + 5, ai_y + 28 + i * 18))
    
    # Rules
    rules_y = 265
    if mutation_flash > 0:
        flash_color = (255, 100, 100) if mutation_flash % 10 < 5 else (255, 255, 255)
        pygame.draw.rect(screen, (60, 20, 20), (panel_x - 5, rules_y - 5, UI_WIDTH - 10, 85))
        pygame.draw.rect(screen, flash_color, (panel_x - 5, rules_y - 5, UI_WIDTH - 10, 85), 3)
    
    rules_label = font.render("Current Rules:", True, (100, 255, 255))
    screen.blit(rules_label, (panel_x, rules_y))
    
    rules_str = life.get_rules_string()
    rules_display = big_font.render(rules_str, True, (255, 255, 100))
    screen.blit(rules_display, (panel_x, rules_y + 30))
    
    birth_str = small_font.render(f"Birth: {life.birth_rules}", True, (150, 255, 150))
    screen.blit(birth_str, (panel_x, rules_y + 65))
    survival_str = small_font.render(f"Survive: {life.survival_rules}", True, (150, 200, 255))
    screen.blit(survival_str, (panel_x, rules_y + 85))
    
    # Population graph
    graph_y = 375
    graph_label = font.render("Population:", True, (200, 200, 200))
    screen.blit(graph_label, (panel_x, graph_y))
    
    if len(life.population_history) > 1:
        max_pop = max(life.population_history) if max(life.population_history) > 0 else 1
        pop_points = []
        for i, pop in enumerate(life.population_history):
            x = panel_x + i * 3.2
            y = graph_y + 70 - (pop / max_pop * 55)
            pop_points.append((x, y))
        
        if len(pop_points) > 1:
            pygame.draw.lines(screen, (100, 255, 200), False, pop_points, 2)
    
    if len(life.entropy_history) > 1:
        max_ent = max(life.entropy_history) if max(life.entropy_history) > 0 else 1
        ent_points = []
        for i, ent in enumerate(life.entropy_history):
            x = panel_x + i * 3.2
            y = graph_y + 70 - (ent / max_ent * 55)
            ent_points.append((x, y))
        
        if len(ent_points) > 1:
            pygame.draw.lines(screen, (255, 150, 150), False, ent_points, 1)
    
    current_pop = np.sum(life.grid)
    immortal_count = np.sum(life.immortal_grid)
    pop_text = tiny_font.render(f"Pop: {current_pop} | Immortal: {immortal_count}", True, (100, 255, 200))
    screen.blit(pop_text, (panel_x, graph_y + 75))
    
    # Rule history
    history_y = 470
    history_label = font.render("Rule History:", True, (200, 200, 200))
    screen.blit(history_label, (panel_x, history_y))
    
    recent_rules = life.rule_history[-5:]
    for i, (surv, birth) in enumerate(reversed(recent_rules)):
        alpha = 255 - (i * 40)
        birth_s = ''.join(map(str, birth))
        surv_s = ''.join(map(str, surv))
        rule_text = small_font.render(f"B{birth_s}/S{surv_s}", True, (alpha, alpha, alpha))
        screen.blit(rule_text, (panel_x, history_y + 25 + i * 20))
    
    # Controls
    controls_y = 565
    controls = [
        "[SPACE] Pause",
        "[R] Random",
        "[C] Clear",
        "[M] Mutate",
        "[V] Toggle Changes",
        "[A] Toggle Age",
        "[I] Toggle Immortals",
        "[S] Toggle Music",
        "[1/2/3] Mutation Mode",
        "Click to draw cells"
    ]
    
    for i, ctrl in enumerate(controls):
        ctrl_text = small_font.render(ctrl, True, (150, 150, 200))
        screen.blit(ctrl_text, (panel_x, controls_y + i * 18))
    
    # Status
    status_y = controls_y + len(controls) * 18 + 10
    if paused:
        status = font.render("⏸ PAUSED", True, (255, 100, 100))
        screen.blit(status, (panel_x, status_y))
    else:
        status = small_font.render("▶ Running", True, (100, 255, 100))
        screen.blit(status, (panel_x, status_y))
    
    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
