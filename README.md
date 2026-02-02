# 🧬 Emergent Behavior Lab

**AI-Enhanced Interactive Simulations Demonstrating Emergence**

Three visually stunning simulations showcasing how complex behaviors emerge from simple rules - enhanced with real-time AI narration using OpenAI's GPT-4o-mini.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Pygame](https://img.shields.io/badge/Pygame-2.6+-green.svg)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-purple.svg)

---

## 🎯 What is This?

**Emergence** = Complex patterns arising from simple rules without central control. Like bird flocks, ant colonies, or traffic jams.

This project demonstrates emergence through three interactive simulations:

1. **Mutating Life** - Cellular automata with evolving rules
2. **Adaptive Sort** - Sorting algorithms that detect patterns and switch strategies
3. **Emergent Language** - Agents developing communication through reinforcement

All with real-time AI analysis, procedural music, and beautiful visualizations.

---

## 🚀 Quick Start

### Install

```bash
pip install pygame numpy openai
```

### Set API Key

**Option 1: Config file (Recommended)**

1. Copy the template:
```bash
cp config_template.py config.py
```

2. Edit `config.py` and add your OpenAI API key:
```python
OPENAI_API_KEY = "sk-your-actual-key-here"
```

3. The simulations will automatically load from `config.py` (already in `.gitignore`)

**Option 2: Environment variable**

```bash
export OPENAI_API_KEY="sk-your-key-here"
python launcher.py
```

### Run

```bash
python launcher.py  # Main menu - click cards or press 1/2/3
```

Or run directly:
```bash
python mutating_life.py
python adaptive_sort.py
python emergent_language.py
```

---

## 🎮 Simulations

### 1️⃣ Mutating Life

Conway's Game of Life where **rules evolve every 50 generations**.

**Features:** Self-evolving rules • Immortal cells • Entropy tracking • Random events • 3 mutation modes • Generative music

**Controls:**
- `SPACE` Pause | `R` Random | `C` Clear | `M` Mutate | `I` Immortal cells | `S` Music | `1/2/3` Modes

---

### 2️⃣ Adaptive Sort

Sorting that **detects patterns and switches algorithms** (QuickSort → MergeSort → InsertionSort → TimSort).

**Features:** Pattern detection • Algorithm switching • Efficiency meter • Rainbow visualization • Harmonic sounds

**Controls:**
- `SPACE` Start/Pause | `R` Shuffle | `S` Music | `A` Auto-restart

**Colors:** 🌈 Unsorted • 🔴 Comparing • 🟡 Swapping • 🟢 Sorted • 🟣 Pivot

---

### 3️⃣ Emergent Language

30 agents develop communication **without hardcoded meanings** - signals gain meaning through use.

**Features:** 5 signal types • Social clustering • Leader formation • Signal analytics • Scarcity mode

**Controls:**
- `SPACE` Pause | `R` Scarcity mode | `A` Add agents

---

## 🎨 Key Features

✨ **Real-time AI narration** - GPT-4o-mini explains emergent patterns  
🎵 **Procedural music** - Simulations generate audio from their state  
🎮 **Interactive** - Experiment with parameters, watch emergence unfold  
📊 **Visual analytics** - Graphs, meters, and color-coded states  
🔧 **Customizable** - Clean CONFIG sections for easy tweaking  

---

## 🎤 Demo Script

See **[DEMO_SCRIPT.md](DEMO_SCRIPT.md)** for a complete 4-5 minute presentation guide.

---

## 🛠️ Customization

Each file has a CONFIG section at the top:

```python
# Mutating Life
GRID_SIZE = 120
MUTATION_INTERVAL = 50
FPS = 20

# Adaptive Sort
NUM_ELEMENTS = 270
BAR_WIDTH = 4
FPS = 60

# Emergent Language
NUM_AGENTS = 30
NUM_SIGNALS = 5
WORLD_SIZE = 720
```

---

## 🐛 Troubleshooting

**No module error?** → `pip install pygame numpy openai`  
**API errors?** → Check your OpenAI key and internet connection  
**Window too big?** → Reduce `GRID_SIZE` or `WORLD_SIZE` in CONFIG  
**No sound?** → Press `S` to toggle music, check system audio  
**Slow performance?** → Reduce `FPS`, `GRID_SIZE`, or `NUM_ELEMENTS`

---

## 📚 Learn More

- **Emergence** - Complex behavior from simple rules (bird flocks, ant colonies)
- **Cellular Automata** - Conway's Game of Life, Wolfram's research
- **Multi-Agent Systems** - NetLogo models, swarm intelligence
- **Demo Script** - Full presentation guide in DEMO_SCRIPT.md

---

## 📄 Requirements

```
pygame >= 2.6.1
numpy >= 1.24.0
openai >= 1.0.0
```

**System:** 1100x720 display, modern CPU for 60 FPS, internet for AI

**Security:** API keys are loaded from `config.py` (gitignored) - never hardcoded!

---

## 🎯 Quick Reference

```bash
# Launch
python launcher.py          # Main menu (ESC to exit)

# Mutating Life
SPACE=pause R=random M=mutate I=immortal S=music 1/2/3=modes

# Adaptive Sort  
SPACE=start R=shuffle S=music A=auto-restart

# Emergent Language
SPACE=pause R=scarcity A=add-agents
```

---

## 📧 About

Built to demonstrate emergent behavior principles through interactive visualization.

**Cost:** ~$0.002 per 5-minute demo (GPT-4o-mini is cheap!)  
**License:** MIT - use freely!

---

**⭐ Star if you find emergence fascinating!**

🚀 **Simple rules. Complex outcomes. That's emergence.** 🧬
