import pygame
import random
import math
from collections import deque, defaultdict
import time
from openai import OpenAI
import os

# --- CONFIG ---
NUM_AGENTS = 30
NUM_RESOURCES = 12
WORLD_SIZE = 720  # Match mutating_life dimensions
VISION_RANGE = 120
PERSONAL_SPACE = 35
AGENT_SPEED = 2.5
RESOURCE_RESPAWN_TIME = 200
TRAIL_LENGTH = 25

# Signal system
NUM_SIGNALS = 5  # Agents can emit 5 different "words"
SIGNAL_RANGE = 150
SIGNAL_DURATION = 60  # frames a signal lasts

# --- Colors ---
BG = (15, 15, 25)
AGENT_COLOR = (100, 200, 255)
RESOURCE_COLOR = (255, 200, 50)
SIGNAL_COLORS = [
    (255, 100, 100),  # Signal 0 - red
    (100, 255, 100),  # Signal 1 - green
    (255, 255, 100),  # Signal 2 - yellow
    (255, 100, 255),  # Signal 3 - pink
    (100, 255, 255),  # Signal 4 - cyan
]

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

class Signal:
    """A communication signal in the world"""
    def __init__(self, x, y, signal_type, emitter_id):
        self.x = x
        self.y = y
        self.signal_type = signal_type  # 0-4
        self.emitter_id = emitter_id
        self.lifetime = SIGNAL_DURATION
        
    def update(self):
        self.lifetime -= 1
        
    def is_alive(self):
        return self.lifetime > 0

class Agent:
    agent_counter = 0
    
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.id = Agent.agent_counter
        Agent.agent_counter += 1
        self.vx = random.uniform(-1, 1)
        self.vy = random.uniform(-1, 1)
        self.energy = 50
        self.trail = deque(maxlen=TRAIL_LENGTH)
        self.state = "wandering"
        
        # Communication learning
        self.signal_associations = defaultdict(lambda: [0, 0])  # [reward_sum, count] for each signal type
        self.last_emitted_signal = None
        self.signal_cooldown = 0
        
        # Memory for emergent behavior
        self.recent_actions = deque(maxlen=10)  # track what led to rewards
        
    def perceive(self, agents, resources, signals):
        """See what's nearby"""
        nearby_agents = [a for a in agents if a.id != self.id and self.distance_to(a.x, a.y) < VISION_RANGE]
        nearby_resources = [r for r in resources if r.active and self.distance_to(r.x, r.y) < VISION_RANGE]
        nearby_signals = [s for s in signals if self.distance_to(s.x, s.y) < SIGNAL_RANGE]
        return nearby_agents, nearby_resources, nearby_signals
    
    def decide_signal(self, nearby_resources, just_found_food, crowded):
        """Decide whether to emit a signal and which one"""
        if self.signal_cooldown > 0:
            self.signal_cooldown -= 1
            return None
            
        # EMERGENT RULE: Emit signals based on context
        # Over time, certain signals will become associated with certain situations
        
        if just_found_food and random.random() < 0.7:
            # Emit a food-related signal (but which one? agents will learn!)
            # Initially random, but successful signals will be reinforced
            best_signal = self.get_best_signal_for_context("food")
            self.signal_cooldown = 30
            return best_signal
            
        if crowded and random.random() < 0.5:
            # Emit a danger/crowding signal
            best_signal = self.get_best_signal_for_context("danger")
            self.signal_cooldown = 30
            return best_signal
            
        if len(nearby_resources) > 0 and random.random() < 0.3:
            # Emit "resource here" signal
            best_signal = self.get_best_signal_for_context("resource")
            self.signal_cooldown = 20
            return best_signal
            
        return None
    
    def get_best_signal_for_context(self, context):
        """Pick the signal most associated with positive outcomes for this context"""
        # Store context-specific memories
        if not hasattr(self, 'context_signals'):
            self.context_signals = {ctx: defaultdict(float) for ctx in ["food", "danger", "resource"]}
        
        # Pick best known signal, or explore new ones
        if random.random() < 0.3:  # 30% exploration
            return random.randint(0, NUM_SIGNALS - 1)
        
        # Pick signal with best association for this context
        best_signal = max(range(NUM_SIGNALS), 
                         key=lambda s: self.context_signals[context][s])
        return best_signal
    
    def learn_from_signal(self, signal, reward):
        """Associate signals with outcomes"""
        if signal is None:
            return
        self.signal_associations[signal.signal_type][0] += reward
        self.signal_associations[signal.signal_type][1] += 1
        
        # Update context-specific learning
        if not hasattr(self, 'context_signals'):
            self.context_signals = {ctx: defaultdict(float) for ctx in ["food", "danger", "resource"]}
        
        # Positive reward -> reinforce this signal for current context
        if reward > 0:
            if hasattr(self, 'last_context'):
                self.context_signals[self.last_context][signal.signal_type] += reward
    
    def decide_move(self, nearby_agents, nearby_resources, nearby_signals):
        """Movement with signal influence"""
        dx, dy = 0, 0
        crowded = False
        
        # RULE 1: Move toward resources
        if nearby_resources:
            self.state = "seeking"
            closest = min(nearby_resources, key=lambda r: self.distance_to(r.x, r.y))
            dx += (closest.x - self.x) * 0.12
            dy += (closest.y - self.y) * 0.12
        else:
            self.state = "wandering"
            dx += random.uniform(-0.5, 0.5)
            dy += random.uniform(-0.5, 0.5)
            
            # EMERGENT: Follow signals from successful agents
            for signal in nearby_signals:
                # Check if this signal type has been associated with rewards
                if signal.signal_type in self.signal_associations:
                    reward_sum, count = self.signal_associations[signal.signal_type]
                    if count > 0 and reward_sum / count > 0.3:  # Good signal!
                        # Move toward it
                        strength = (reward_sum / count) * 0.08
                        dx += (signal.x - self.x) * strength
                        dy += (signal.y - self.y) * strength
        
        # RULE 2: Avoid crowding
        crowding_level = 0
        for other in nearby_agents:
            dist = self.distance_to(other.x, other.y)
            if dist < PERSONAL_SPACE and dist > 0:
                crowding_level += 1
                repel_strength = (PERSONAL_SPACE - dist) / PERSONAL_SPACE
                dx -= (other.x - self.x) * repel_strength * 0.35
                dy -= (other.y - self.y) * repel_strength * 0.35
        
        if crowding_level > 3:
            self.state = "fleeing"
            crowded = True
        
        return dx, dy, crowded
    
    def update(self, agents, resources, signals):
        nearby_agents, nearby_resources, nearby_signals = self.perceive(agents, resources, signals)
        dx, dy, crowded = self.decide_move(nearby_agents, nearby_resources, nearby_signals)
        
        # Learn from nearby signals
        for signal in nearby_signals:
            # If we recently got reward, associate it with this signal
            if hasattr(self, 'recent_reward') and self.recent_reward > 0:
                self.learn_from_signal(signal, self.recent_reward * 0.5)
        
        # Update velocity
        self.vx = 0.88 * self.vx + dx
        self.vy = 0.88 * self.vy + dy
        
        # Limit speed
        speed = math.sqrt(self.vx**2 + self.vy**2)
        if speed > AGENT_SPEED:
            self.vx = (self.vx / speed) * AGENT_SPEED
            self.vy = (self.vy / speed) * AGENT_SPEED
        
        # Trail
        self.trail.append((self.x, self.y))
        
        # Move
        self.x += self.vx
        self.y += self.vy
        self.x %= WORLD_SIZE
        self.y %= WORLD_SIZE
        
        # Energy decay
        self.energy -= 0.12
        
        # Collect resources
        reward = 0
        just_found_food = False
        for r in nearby_resources:
            if self.distance_to(r.x, r.y) < 15:
                r.collect()
                self.energy = min(100, self.energy + 35)
                reward = 1
                just_found_food = True
                self.last_context = "food"
                break
        
        # Store reward for learning
        self.recent_reward = reward
        
        # Decide if we should emit a signal
        signal_to_emit = self.decide_signal(nearby_resources, just_found_food, crowded)
        
        if crowded:
            self.last_context = "danger"
        elif len(nearby_resources) > 0:
            self.last_context = "resource"
        
        return signal_to_emit, reward
    
    def distance_to(self, x, y):
        dx = min(abs(self.x - x), WORLD_SIZE - abs(self.x - x))
        dy = min(abs(self.y - y), WORLD_SIZE - abs(self.y - y))
        return math.sqrt(dx**2 + dy**2)

class Resource:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.active = True
        self.respawn_timer = 0
        self.pulse = 0
        
    def collect(self):
        self.active = False
        self.respawn_timer = RESOURCE_RESPAWN_TIME
        
    def update(self):
        if not self.active:
            self.respawn_timer -= 1
            if self.respawn_timer <= 0:
                self.active = True
        self.pulse = (self.pulse + 0.08) % (2 * math.pi)

class AIAnalyzer:
    """Watches the simulation and explains emergence in real-time"""
    def __init__(self, client):
        self.client = client
        self.last_analysis_time = 0
        self.analysis_interval = 10  # seconds between analyses
        self.current_insight = "Watching agents initialize..."
        self.is_analyzing = False
        
    def analyze_emergence(self, agents, signals, resources, frame):
        """Ask GPT to explain what's emerging"""
        current_time = time.time()
        if current_time - self.last_analysis_time < self.analysis_interval:
            return self.current_insight
        
        self.last_analysis_time = current_time
        self.is_analyzing = True
        
        # Gather statistics
        signal_usage = defaultdict(int)
        for s in signals:
            signal_usage[s.signal_type] += 1
        
        avg_energy = sum(a.energy for a in agents) / len(agents) if agents else 0
        
        # Check signal-reward correlations across population
        signal_correlations = defaultdict(lambda: [0, 0])
        for agent in agents:
            for sig_type, (reward_sum, count) in agent.signal_associations.items():
                if count > 0:
                    signal_correlations[sig_type][0] += reward_sum
                    signal_correlations[sig_type][1] += count
        
        # Build observation for GPT
        observation = f"""Frame {frame}:
- {len(agents)} agents, avg energy: {avg_energy:.1f}
- {sum(1 for r in resources if r.active)}/{len(resources)} resources active
- Active signals: {dict(signal_usage)}
- Signal-reward correlations: {dict((k, v[0]/v[1] if v[1] > 0 else 0) for k, v in signal_correlations.items())}

Analyze what emergent behaviors are developing. Focus on:
1. Are agents developing a "language" (signal patterns)?
2. Which signals are becoming associated with success?
3. Is cooperation emerging?

Give ONE insightful sentence (max 15 words) explaining the most interesting emergence."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are observing an agent-based simulation. Identify emergent behaviors in one concise, insightful sentence."},
                    {"role": "user", "content": observation}
                ],
                max_tokens=50,
                temperature=0.7
            )
            self.current_insight = response.choices[0].message.content.strip()
        except Exception as e:
            self.current_insight = f"[AI Error: {str(e)[:40]}]"
        finally:
            self.is_analyzing = False
        
# --- SIMULATION ---
pygame.init()
screen = pygame.display.set_mode((WORLD_SIZE + 380, WORLD_SIZE))  # 1100x720 total
pygame.display.set_caption("Emergent Language Simulator")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 24)
small_font = pygame.font.Font(None, 18)
big_font = pygame.font.Font(None, 28)

# Initialize
agents = [Agent(random.randint(0, WORLD_SIZE), random.randint(0, WORLD_SIZE)) for _ in range(NUM_AGENTS)]
resources = [Resource(random.randint(0, WORLD_SIZE), random.randint(0, WORLD_SIZE)) for _ in range(NUM_RESOURCES)]
signals = []
analyzer = AIAnalyzer(client)

# Stats tracking
signal_stats = defaultdict(int)
frame = 0

running = True
paused = False

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                paused = not paused
            if event.key == pygame.K_r:  # Remove resources (demo mode)
                for r in resources[:len(resources)//2]:
                    r.active = False
            if event.key == pygame.K_a:  # Add agents
                for _ in range(5):
                    agents.append(Agent(random.randint(0, WORLD_SIZE), random.randint(0, WORLD_SIZE)))
    
    if not paused:
        # Update
        new_signals = []
        for agent in agents:
            signal_type, reward = agent.update(agents, resources, signals)
            if signal_type is not None:
                new_signals.append(Signal(agent.x, agent.y, signal_type, agent.id))
                signal_stats[signal_type] += 1
        
        signals.extend(new_signals)
        signals = [s for s in signals if s.is_alive()]
        for s in signals:
            s.update()
        
        for r in resources:
            r.update()
        
        frame += 1
    
    # Get AI insight
    if frame % 30 == 0:  # Check every 30 frames
        insight = analyzer.analyze_emergence(agents, signals, resources, frame)
    
    # Draw
    screen.fill(BG)
    
    # Resources
    for r in resources:
        if r.active:
            pulse_size = 2 + abs(math.sin(r.pulse)) * 3
            pygame.draw.circle(screen, RESOURCE_COLOR, (int(r.x), int(r.y)), int(8 + pulse_size))
    
    # Signals (visualize the "language")
    for signal in signals:
        alpha = int(255 * (signal.lifetime / SIGNAL_DURATION))
        radius = int(20 + (1 - signal.lifetime / SIGNAL_DURATION) * 30)
        color = SIGNAL_COLORS[signal.signal_type]
        pygame.draw.circle(screen, color, (int(signal.x), int(signal.y)), radius, 2)
    
    # Agents
    for agent in agents:
        # Draw trail
        if len(agent.trail) > 1:
            points = [(int(p[0]), int(p[1])) for p in list(agent.trail)[-10:]]
            if len(points) > 1:
                pygame.draw.lines(screen, (60, 120, 180), False, points, 1)
        
        # Agent body
        color_intensity = min(255, max(0, 100 + int(agent.energy * 1.5)))
        agent_color = (color_intensity // 2, color_intensity, 255)
        pygame.draw.circle(screen, agent_color, (int(agent.x), int(agent.y)), 5)
        
        # Show if agent is "talking" (recently emitted signal)
        if agent.signal_cooldown > 15:
            pygame.draw.circle(screen, (255, 255, 255), (int(agent.x), int(agent.y)), 8, 1)
    # UI Panel - Side panel instead of bottom
    panel_x = WORLD_SIZE + 10
    panel_y = 20
    
    # Title
    title = big_font.render("Emergent Language", True, (100, 255, 200))
    screen.blit(title, (panel_x, panel_y))
    
    # Signal usage stats
    stats_y = panel_y + 50
    text = small_font.render("Signal Usage:", True, (255, 255, 255))
    screen.blit(text, (panel_x, stats_y))
    
    for i in range(NUM_SIGNALS):
        count = signal_stats.get(i, 0)
        bar_width = min(100, count // 2)
        y_pos = stats_y + 25 + i * 30
        pygame.draw.rect(screen, SIGNAL_COLORS[i], (panel_x, y_pos, bar_width, 20))
        label = small_font.render(f"Signal {i}: {count}", True, (255, 255, 255))
        screen.blit(label, (panel_x + 110, y_pos + 3))
    
    # AI Insight
    ai_y = stats_y + 200
    pygame.draw.rect(screen, (40, 40, 60), (panel_x, ai_y, 360, 100))
    pygame.draw.rect(screen, (100, 255, 100), (panel_x, ai_y, 360, 100), 2)
    
    ai_label = font.render("AI Observer:", True, (100, 255, 100))
    screen.blit(ai_label, (panel_x + 10, ai_y + 10))
    
    if analyzer.is_analyzing:
        thinking = small_font.render("Analyzing...", True, (255, 200, 100))
        screen.blit(thinking, (panel_x + 10, ai_y + 40))
    else:
        # Word wrap
        insight = analyzer.current_insight
        words = insight.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + word + " "
            if small_font.size(test_line)[0] < 340:
                current_line = test_line
            else:
                lines.append(current_line)
                current_line = word + " "
        lines.append(current_line)
        
        for i, line in enumerate(lines[:3]):
            insight_text = small_font.render(line.strip(), True, (255, 255, 255))
            screen.blit(insight_text, (panel_x + 10, ai_y + 40 + i * 18))
    
    # Controls
    controls_y = ai_y + 120
    controls = [
        "[SPACE] Pause",
        "[R] Scarcity Mode",
        "[A] Add Agents"
    ]
    for i, ctrl in enumerate(controls):
        ctrl_text = small_font.render(ctrl, True, (200, 200, 220))
        screen.blit(ctrl_text, (panel_x, controls_y + i * 20))
    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
