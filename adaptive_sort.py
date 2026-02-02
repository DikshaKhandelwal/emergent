import pygame
import numpy as np
import random
import time
from openai import OpenAI
import threading
import math
import os

# --- CONFIG ---
WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 720
BAR_WIDTH = 4
NUM_ELEMENTS = 270  # 1080 / 4
UI_WIDTH = 380
SORT_AREA_WIDTH = WINDOW_WIDTH - UI_WIDTH
FPS = 60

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
SORTED_COLOR = (100, 255, 150)
COMPARING_COLOR = (255, 100, 100)
SWAPPING_COLOR = (255, 255, 100)
PIVOT_COLOR = (255, 0, 255)
CURRENT_COLOR = (100, 200, 255)

class AIAnalyzer:
    def __init__(self, client):
        self.client = client
        self.last_analysis_time = 0
        self.analysis_interval = 15
        self.current_insight = "Analyzing sorting patterns..."
        self.is_analyzing = False
        
    def analyze_async(self, sorter):
        if self.is_analyzing:
            return
        
        current_time = time.time()
        if current_time - self.last_analysis_time < self.analysis_interval:
            return
            
        self.last_analysis_time = current_time
        self.is_analyzing = True
        
        thread = threading.Thread(target=self._do_analysis, args=(sorter,))
        thread.daemon = True
        thread.start()
    
    def _do_analysis(self, sorter):
        try:
            prompt = f"""You're observing an adaptive sorting visualization that switches algorithms based on data patterns.

Current state:
- Algorithm: {sorter.current_algorithm}
- Comparisons: {sorter.comparisons}
- Swaps: {sorter.swaps}
- Progress: {sorter.sorted_count}/{len(sorter.array)} elements
- Pattern: {sorter.detected_pattern}
- Algorithm switches: {sorter.algorithm_switches}

Provide a brief, exciting insight about the emergent behavior (max 15 words)."""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an AI observing adaptive sorting algorithms. Be enthusiastic and insightful."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=30,
                temperature=0.8
            )
            self.current_insight = response.choices[0].message.content.strip()
        except Exception as e:
            self.current_insight = f"[AI analyzing patterns...]"
        finally:
            self.is_analyzing = False

class AdaptiveSorter:
    def __init__(self, size):
        self.size = size
        self.array = list(range(1, size + 1))
        self.reset()
        
    def reset(self):
        random.shuffle(self.array)
        self.comparisons = 0
        self.swaps = 0
        self.sorted_count = 0
        self.current_algorithm = "QuickSort"
        self.detected_pattern = "Random"
        self.algorithm_switches = 0
        
        # Visual state
        self.comparing = []
        self.swapping = []
        self.pivot = -1
        self.current_index = -1
        self.sorted_indices = set()
        
        # Algorithm state
        self.state = {}
        self.paused = False
        self.sorting = False
        self.step_mode = False
        
        # Pattern detection
        self.comparison_history = []
        self.swap_history = []
        
        # Music
        self.music_enabled = True
        self.last_sound_time = 0
        
    def detect_pattern(self, start, end):
        """Detect patterns in the data to choose optimal algorithm"""
        if end - start < 10:
            return "SmallSet"
            
        subset = self.array[start:end]
        
        # Check if nearly sorted
        inversions = 0
        for i in range(len(subset) - 1):
            if subset[i] > subset[i + 1]:
                inversions += 1
        
        if inversions < len(subset) * 0.1:
            return "NearlySorted"
        
        # Check if reverse sorted
        if inversions > len(subset) * 0.8:
            return "ReverseSorted"
        
        # Check for duplicates
        if len(set(subset)) < len(subset) * 0.5:
            return "ManyDuplicates"
        
        # Check for partial order
        ascending_runs = 0
        descending_runs = 0
        for i in range(len(subset) - 1):
            if subset[i] < subset[i + 1]:
                ascending_runs += 1
            elif subset[i] > subset[i + 1]:
                descending_runs += 1
        
        if ascending_runs > len(subset) * 0.6:
            return "PartiallyOrdered"
        
        return "Random"
    
    def choose_algorithm(self, pattern, size):
        """Choose best algorithm based on detected pattern"""
        if size < 20:
            return "InsertionSort"
        elif pattern == "NearlySorted":
            return "TimSort"
        elif pattern == "ReverseSorted":
            return "ReverseAndMerge"
        elif pattern == "ManyDuplicates":
            return "3WayQuickSort"
        elif pattern == "PartiallyOrdered":
            return "MergeSort"
        else:
            return "QuickSort"
    
    def play_sound(self, value, is_swap=False):
        """Generate sound based on value"""
        if not self.music_enabled:
            return
        
        current_time = time.time()
        if current_time - self.last_sound_time < 0.01:  # Throttle
            return
        
        self.last_sound_time = current_time
        
        # Map value to frequency (200-1200 Hz)
        freq = 200 + (value / self.size) * 1000
        duration_ms = 20 if is_swap else 15
        
        sample_rate = 22050
        duration_s = duration_ms / 1000.0
        samples = int(sample_rate * duration_s)
        
        t = np.linspace(0, duration_s, samples)
        if is_swap:
            # Richer sound for swaps
            wave = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t)
        else:
            wave = np.sin(2 * np.pi * freq * t)
        
        # Envelope
        envelope = np.exp(-t * 15)
        wave *= envelope
        
        wave = np.clip(wave * 0.2, -1, 1)
        wave = (wave * 32767).astype(np.int16)
        stereo = np.column_stack((wave, wave))
        
        try:
            sound = pygame.sndarray.make_sound(stereo)
            sound.play()
        except:
            pass
    
    def swap(self, i, j):
        """Swap elements and update visual state"""
        self.array[i], self.array[j] = self.array[j], self.array[i]
        self.swaps += 1
        self.swapping = [i, j]
        self.play_sound((self.array[i] + self.array[j]) / 2, is_swap=True)
    
    def compare(self, i, j):
        """Compare elements and update visual state"""
        self.comparisons += 1
        self.comparing = [i, j]
        self.play_sound(self.array[i])
        return self.array[i] < self.array[j]
    
    # --- Sorting Algorithms ---
    
    def insertion_sort(self, start=0, end=None):
        """Insertion sort - good for small/nearly sorted arrays"""
        if end is None:
            end = self.size
        
        for i in range(start + 1, end):
            key = self.array[i]
            j = i - 1
            self.current_index = i
            
            while j >= start and self.array[j] > key:
                self.compare(j, j + 1)
                self.array[j + 1] = self.array[j]
                self.swaps += 1
                j -= 1
                yield
            
            self.array[j + 1] = key
            self.sorted_indices.add(i)
    
    def quick_sort(self, start=0, end=None):
        """QuickSort - general purpose"""
        if end is None:
            end = self.size
        
        if end - start <= 1:
            return
        
        # Partition
        pivot_idx = end - 1
        self.pivot = pivot_idx
        pivot_val = self.array[pivot_idx]
        
        i = start - 1
        
        for j in range(start, end - 1):
            self.current_index = j
            if self.compare(j, pivot_idx):
                i += 1
                if i != j:
                    self.swap(i, j)
                    yield
        
        self.swap(i + 1, pivot_idx)
        yield
        
        self.pivot = -1
        
        # Recursively sort partitions
        yield from self.quick_sort(start, i + 1)
        yield from self.quick_sort(i + 2, end)
    
    def merge_sort(self, start=0, end=None):
        """Merge sort - stable, predictable"""
        if end is None:
            end = self.size
        
        if end - start <= 1:
            return
        
        mid = (start + end) // 2
        
        yield from self.merge_sort(start, mid)
        yield from self.merge_sort(mid, end)
        yield from self.merge(start, mid, end)
    
    def merge(self, start, mid, end):
        """Merge two sorted subarrays"""
        left = self.array[start:mid].copy()
        right = self.array[mid:end].copy()
        
        i = j = 0
        k = start
        
        while i < len(left) and j < len(right):
            self.comparing = [start + i, mid + j]
            self.current_index = k
            
            if left[i] <= right[j]:
                self.array[k] = left[i]
                i += 1
            else:
                self.array[k] = right[j]
                j += 1
            
            self.play_sound(self.array[k])
            k += 1
            yield
        
        while i < len(left):
            self.array[k] = left[i]
            self.current_index = k
            i += 1
            k += 1
            yield
        
        while j < len(right):
            self.array[k] = right[j]
            self.current_index = k
            j += 1
            k += 1
            yield
    
    def adaptive_sort(self):
        """Main adaptive sorting algorithm that switches based on patterns"""
        yield from self.adaptive_quick_sort(0, self.size)
        
        # Mark all as sorted
        self.sorted_indices = set(range(self.size))
    
    def adaptive_quick_sort(self, start, end):
        """QuickSort that adapts to patterns"""
        if end - start <= 1:
            return
        
        # Detect pattern
        pattern = self.detect_pattern(start, end)
        algorithm = self.choose_algorithm(pattern, end - start)
        
        if algorithm != self.current_algorithm:
            self.current_algorithm = algorithm
            self.detected_pattern = pattern
            self.algorithm_switches += 1
        
        # Use appropriate algorithm
        if algorithm == "InsertionSort":
            yield from self.insertion_sort(start, end)
        elif algorithm == "MergeSort":
            yield from self.merge_sort(start, end)
        else:
            # QuickSort with adaptation
            if end - start <= 1:
                return
            
            pivot_idx = end - 1
            self.pivot = pivot_idx
            pivot_val = self.array[pivot_idx]
            
            i = start - 1
            
            for j in range(start, end - 1):
                self.current_index = j
                if self.compare(j, pivot_idx):
                    i += 1
                    if i != j:
                        self.swap(i, j)
                        yield
            
            self.swap(i + 1, pivot_idx)
            yield
            
            self.pivot = -1
            
            yield from self.adaptive_quick_sort(start, i + 1)
            yield from self.adaptive_quick_sort(i + 2, end)

# --- SIMULATION ---
pygame.init()
pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("🎨 Adaptive Sort - Pattern Recognition")
clock = pygame.time.Clock()

font = pygame.font.Font(None, 20)
small_font = pygame.font.Font(None, 16)
big_font = pygame.font.Font(None, 28)
tiny_font = pygame.font.Font(None, 12)

sorter = AdaptiveSorter(NUM_ELEMENTS)
analyzer = AIAnalyzer(client)

sort_generator = None
running = True
auto_restart = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                if not sorter.sorting:
                    sorter.sorting = True
                    sort_generator = sorter.adaptive_sort()
                else:
                    sorter.paused = not sorter.paused
            elif event.key == pygame.K_r:
                sorter.reset()
                sort_generator = None
            elif event.key == pygame.K_s:
                sorter.music_enabled = not sorter.music_enabled
            elif event.key == pygame.K_a:
                auto_restart = not auto_restart
    
    # Sorting step
    if sorter.sorting and not sorter.paused and sort_generator:
        try:
            for _ in range(5):  # Multiple steps per frame for speed
                next(sort_generator)
        except StopIteration:
            sorter.sorting = False
            sort_generator = None
            if auto_restart:
                time.sleep(0.5)
                sorter.reset()
                sorter.sorting = True
                sort_generator = sorter.adaptive_sort()
    
    # AI analysis
    if sorter.sorting and sorter.comparisons % 50 == 0:
        analyzer.analyze_async(sorter)
    
    # --- RENDERING ---
    screen.fill(BG)
    
    # Draw bars
    max_height = WINDOW_HEIGHT - 100
    for i, value in enumerate(sorter.array):
        x = i * BAR_WIDTH
        height = (value / sorter.size) * max_height
        y = WINDOW_HEIGHT - height - 50
        
        # Color based on state
        if i in sorter.sorted_indices:
            color = SORTED_COLOR
        elif i == sorter.pivot:
            color = PIVOT_COLOR
        elif i in sorter.comparing:
            color = COMPARING_COLOR
        elif i in sorter.swapping:
            color = SWAPPING_COLOR
        elif i == sorter.current_index:
            color = CURRENT_COLOR
        else:
            # Rainbow gradient based on value
            hue = (value / sorter.size) * 360
            saturation = 0.8
            brightness = 0.7
            
            h = hue / 60.0
            c = brightness * saturation
            x_val = c * (1 - abs(h % 2 - 1))
            m = brightness - c
            
            if h < 1:
                r, g, b = c, x_val, 0
            elif h < 2:
                r, g, b = x_val, c, 0
            elif h < 3:
                r, g, b = 0, c, x_val
            elif h < 4:
                r, g, b = 0, x_val, c
            elif h < 5:
                r, g, b = x_val, 0, c
            else:
                r, g, b = c, 0, x_val
            
            color = (int((r + m) * 255), int((g + m) * 255), int((b + m) * 255))
        
        pygame.draw.rect(screen, color, (x, y, BAR_WIDTH - 1, height))
    
    # --- UI PANEL ---
    panel_x = SORT_AREA_WIDTH + 10
    
    # Title
    title = big_font.render("Adaptive Sort", True, (255, 200, 100))
    screen.blit(title, (panel_x, 20))
    
    # Stats
    stats_y = 70
    stats = [
        f"Algorithm: {sorter.current_algorithm}",
        f"Pattern: {sorter.detected_pattern}",
        f"",
        f"Comparisons: {sorter.comparisons:,}",
        f"Swaps: {sorter.swaps:,}",
        f"Switches: {sorter.algorithm_switches}",
        f"",
        f"Progress: {len(sorter.sorted_indices)}/{sorter.size}"
    ]
    
    for i, stat in enumerate(stats):
        stat_text = small_font.render(stat, True, (255, 255, 255))
        screen.blit(stat_text, (panel_x, stats_y + i * 20))
    
    # AI Observer
    ai_y = 250
    ai_title = font.render("AI Observer:", True, (100, 200, 255))
    screen.blit(ai_title, (panel_x, ai_y))
    
    # Word wrap AI insight
    insight = analyzer.current_insight
    words = insight.split()
    lines = []
    current_line = ""
    
    for word in words:
        test_line = current_line + word + " "
        if small_font.size(test_line)[0] < 360:
            current_line = test_line
        else:
            lines.append(current_line)
            current_line = word + " "
    lines.append(current_line)
    
    for i, line in enumerate(lines[:4]):
        line_text = small_font.render(line, True, (255, 255, 255))
        screen.blit(line_text, (panel_x, ai_y + 28 + i * 18))
    
    # Efficiency meter
    meter_y = 360
    meter_title = small_font.render("Efficiency:", True, (255, 255, 255))
    screen.blit(meter_title, (panel_x, meter_y))
    
    # Theoretical best: O(n log n) ≈ n * log2(n) comparisons
    theoretical_best = sorter.size * math.log2(sorter.size) if sorter.size > 1 else 1
    efficiency = min(1.0, theoretical_best / max(1, sorter.comparisons))
    
    meter_width = 300
    meter_height = 25
    pygame.draw.rect(screen, (40, 40, 50), (panel_x, meter_y + 25, meter_width, meter_height))
    
    if efficiency > 0.7:
        meter_color = (100, 255, 100)
    elif efficiency > 0.4:
        meter_color = (255, 255, 100)
    else:
        meter_color = (255, 100, 100)
    
    pygame.draw.rect(screen, meter_color, (panel_x, meter_y + 25, int(meter_width * efficiency), meter_height))
    
    eff_text = small_font.render(f"{efficiency*100:.1f}%", True, (255, 255, 255))
    screen.blit(eff_text, (panel_x + meter_width + 10, meter_y + 28))
    
    # Controls
    controls_y = 420
    controls_title = small_font.render("Controls:", True, (255, 255, 255))
    screen.blit(controls_title, (panel_x, controls_y))
    
    controls = [
        "[SPACE] Start/Pause",
        "[R] Reset & Shuffle",
        "[S] Toggle Music",
        "[A] Auto-restart",
    ]
    
    for i, ctrl in enumerate(controls):
        ctrl_text = small_font.render(ctrl, True, (255, 255, 255))
        screen.blit(ctrl_text, (panel_x, controls_y + 25 + i * 18))
    
    # Status
    status_y = 540
    if sorter.sorting and not sorter.paused:
        status = font.render("⚡ SORTING", True, (100, 255, 100))
    elif sorter.paused:
        status = font.render("⏸ PAUSED", True, (255, 200, 100))
    elif len(sorter.sorted_indices) == sorter.size:
        status = font.render("✓ SORTED", True, (100, 255, 200))
    else:
        status = font.render("Ready", True, (150, 150, 180))
    
    screen.blit(status, (panel_x, status_y))
    
    # Auto-restart indicator
    if auto_restart:
        auto_text = tiny_font.render("Auto-restart: ON", True, (100, 255, 100))
    else:
        auto_text = tiny_font.render("Auto-restart: OFF", True, (150, 150, 150))
    screen.blit(auto_text, (panel_x, status_y + 30))
    
    # Algorithm legend
    legend_y = 600
    legend_title = tiny_font.render("Adaptive Algorithms:", True, (150, 150, 150))
    screen.blit(legend_title, (panel_x, legend_y))
    
    algos = [
        "QuickSort: Random data",
        "InsertionSort: Small sets",
        "MergeSort: Partial order",
        "TimSort: Nearly sorted"
    ]
    
    for i, algo in enumerate(algos):
        algo_text = tiny_font.render(algo, True, (120, 120, 140))
        screen.blit(algo_text, (panel_x, legend_y + 15 + i * 13))
    
    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
