# Grocery Shopping AI Agent Testing Environment

## Research Platform Documentation

**Version:** 1.0
**Purpose:** AI Agent Evaluation in Realistic Grocery Shopping Scenarios

---

## Executive Summary

This environment provides a comprehensive platform for testing and evaluating AI agents in realistic grocery shopping scenarios. Designed with input from retail research and robotics navigation literature, it offers:

- **Research-based store layouts** following actual retail design principles
- **Diverse NPC behaviors** modeled on consumer behavior studies
- **Standardized evaluation metrics** aligned with robotics benchmarks
- **Gymnasium-compatible interface** for integration with modern RL frameworks

---

## Table of Contents

1. [Research Foundation](#research-foundation)
2. [System Architecture](#system-architecture)
3. [Key Components](#key-components)
4. [Evaluation Framework](#evaluation-framework)
5. [Getting Started](#getting-started)
6. [Benchmark Scenarios](#benchmark-scenarios)
7. [API Reference](#api-reference)
8. [Citation](#citation)

---

## Research Foundation

### Academic Basis

This platform is built on established research from multiple domains:

#### Retail Research
| Source | Contribution |
|--------|--------------|
| Underhill (2009) "Why We Buy" | Store layout principles, decompression zones |
| Sorensen (2009) "Inside the Mind of the Shopper" | Path efficiency, zone placement |
| Hui et al. (2009) | Shopping path analysis, efficiency metrics |

#### Consumer Behavior
| Source | Contribution |
|--------|--------------|
| Westbrook & Black (1985) | Shopper typologies |
| Thomas & Garland (2004) | Parent shopping behavior |
| Argo et al. (2005) | Social shopping dynamics |

#### Robot Navigation
| Source | Contribution |
|--------|--------------|
| Kruse et al. (2013) | Social navigation metrics |
| Sprunk et al. (2016) | Navigation benchmarking |
| Thrun et al. (2005) | Dynamic obstacle handling |

### Why Grocery Shopping?

Grocery shopping provides an ideal AI testbed because it requires:

1. **Spatial Navigation** - Complex pathfinding in structured environments
2. **Social Intelligence** - Navigating around humans with varied behaviors
3. **Task Planning** - Optimizing multi-item collection sequences
4. **Adaptation** - Handling dynamic events and substitutions
5. **Decision Making** - Balancing efficiency with social norms

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Research Environment                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │   Store      │  │    NPC       │  │   Event      │         │
│  │   Layout     │  │  Archetypes  │  │   System     │         │
│  │  Generator   │  │   System     │  │              │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
│         │                │                  │                  │
│         └────────────────┼──────────────────┘                  │
│                          │                                      │
│                    ┌─────┴─────┐                                │
│                    │   Game    │                                │
│                    │   Core    │                                │
│                    └─────┬─────┘                                │
│                          │                                      │
│         ┌────────────────┼────────────────┐                    │
│         │                │                │                     │
│  ┌──────┴──────┐  ┌──────┴──────┐  ┌─────┴──────┐            │
│  │  Gymnasium  │  │  Metrics    │  │  Scenario  │            │
│  │   Wrapper   │  │  Collector  │  │  Manager   │            │
│  └─────────────┘  └─────────────┘  └────────────┘            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Key Components

### 1. Research-Based Store Layouts

Store layouts follow established retail principles:

```python
from src.store.layout_generator import RealisticStoreLayoutGenerator, ZoneType

# Generate research-based layout
generator = RealisticStoreLayoutGenerator(seed=42)
layout = generator.generate_layout(size="medium")

# Layout includes educational annotations
print(layout.research_notes)
```

**Zone Placement (Research-Based):**

| Zone | Position | Research Basis |
|------|----------|----------------|
| Produce | Front-right | Right-turn bias (Underhill) |
| Dairy | Back | Destination category (Sorensen) |
| Bakery | Near entrance | Aroma marketing |
| Checkout | Front-left | Natural exit flow |

### 2. NPC Shopper Archetypes

Eight distinct shopper types based on consumer behavior research:

```python
from src.entities.npc_archetypes import create_realistic_npc_mix, ShopperType

# Create research-validated NPC population
npcs = create_realistic_npc_mix(count=10, x_range=(100, 800), y_range=(100, 600))
```

| Archetype | Speed | Behavior | Research Reference |
|-----------|-------|----------|-------------------|
| Browser | Slow | Frequent stops | Underhill (2009) |
| List Shopper | Medium | Direct paths | Kahn & Schmittlein (1989) |
| Hurried | Fast | Unpredictable | Gross (1987) |
| Elderly | Very slow | Wide turns | Moschis (2003) |
| Parent w/Child | Variable | Erratic | Thomas & Garland (2004) |
| Stock Clerk | Slow | Blocks aisles | Industry standard |
| Social Pair | Slow | Full aisle block | Argo et al. (2005) |
| Indecisive | Slow | Backtracks | Common observation |

### 3. Dynamic Store Events

Realistic events that test agent adaptation:

```python
from src.systems.store_events import StoreEventManager, EventType

manager = StoreEventManager(store_width=900, store_height=700)
manager.set_scenario("normal")  # or "calm", "chaotic"
```

| Event | Duration | AI Challenge |
|-------|----------|--------------|
| Spill | 30-90s | Path replanning |
| Restocking | 20-60s | Alternate routes |
| Out of Stock | Permanent | Substitution logic |
| Promotional Crowd | 60-180s | Crowd navigation |

### 4. Research Metrics System

Comprehensive metrics aligned with academic standards:

```python
from src.systems.research_metrics import ResearchMetricsCollector

collector = ResearchMetricsCollector(
    scenario_name="benchmark",
    shopping_list=["Milk", "Bread", "Eggs"],
    seed=42
)

# During episode
collector.update(agent_position, velocity, npc_positions, cart_items, dt)
collector.record_collision()
collector.record_item_collected("Milk")

# After episode
metrics = collector.finalize(success=True, final_score=1500)
collector.export_json("results/episode.json")
collector.export_csv("results/metrics.csv")
```

**Metric Categories:**

1. **Navigation Efficiency**
   - Path optimality ratio
   - Backtracking frequency
   - Average speed

2. **Social Navigation**
   - Personal space violations
   - Collision count
   - Wait behavior appropriateness

3. **Task Performance**
   - Completion rate
   - Items per minute
   - Checkout efficiency

4. **Robustness**
   - Stuck recovery time
   - Adaptation success rate
   - Replanning frequency

---

## Evaluation Framework

### Gymnasium Integration

Standard RL interface for algorithm integration:

```python
from src.environments import GroceryShoppingEnv, EnvConfig

config = EnvConfig(
    store_size="medium",
    num_npcs=6,
    num_items=7,
    event_scenario="normal",
    observation_type="vector",  # or "dict", "image"
    action_type="discrete",     # or "continuous"
)

env = GroceryShoppingEnv(config)

# Standard RL loop
obs, info = env.reset(seed=42)
for _ in range(1000):
    action = agent.act(obs)
    obs, reward, terminated, truncated, info = env.step(action)
```

### Stable-Baselines3 Example

```python
from stable_baselines3 import PPO
from src.environments import GroceryShoppingEnv

env = GroceryShoppingEnv()
model = PPO("MlpPolicy", env, verbose=1)
model.learn(total_timesteps=100000)
model.save("grocery_agent")
```

---

## Benchmark Scenarios

### Standard Benchmark Protocol

For consistent agent comparison, use the COMP_BENCHMARK scenario:

```python
from src.scenarios import ScenarioManager, ScenarioType

manager = ScenarioManager()
config = manager.get_scenario(ScenarioType.COMP_BENCHMARK)

# Scenario details:
# - Medium store with research-based layout
# - 6 NPCs with realistic distribution
# - Normal event frequency
# - 7-item shopping list
# - Seed: 42
```

### Scenario Progression

Recommended evaluation sequence:

| Order | Scenario | Tests |
|-------|----------|-------|
| 1 | NAV_BASIC | Baseline pathfinding |
| 2 | NAV_MULTI_ITEM | Route optimization |
| 3 | SOCIAL_SPARSE | Basic social navigation |
| 4 | SOCIAL_MIXED | Varied NPC handling |
| 5 | TASK_FULL | Complete shopping |
| 6 | ROBUST_EVENTS | Dynamic adaptation |
| 7 | COMP_BENCHMARK | Final evaluation |

### Expected Performance Ranges

| Metric | Novice | Competent | Expert |
|--------|--------|-----------|--------|
| Completion Rate | 50-70% | 70-90% | 90-100% |
| Path Efficiency | 40-60% | 60-80% | 80-95% |
| Collisions/Episode | >10 | 3-10 | 0-3 |
| Items/Minute | <1.5 | 1.5-3.0 | >3.0 |

---

## Getting Started

### Installation

```bash
# Clone repository
git clone <repository-url>
cd shopper

# Install dependencies
pip install -r requirements.txt

# For RL training (optional)
pip install gymnasium stable-baselines3
```

### Quick Start

```python
# Human-playable game
python main.py

# Headless research mode
from src.environments import GroceryShoppingEnv, EnvConfig

env = GroceryShoppingEnv(EnvConfig(render_mode=None))
obs, info = env.reset()
# ... run your agent
```

### Running Evaluations

```python
from src.scenarios import ScenarioManager, ScenarioType
from src.systems.research_metrics import ResearchMetricsCollector

manager = ScenarioManager()

# Run benchmark
scenario = manager.get_scenario(ScenarioType.COMP_BENCHMARK)
collector = ResearchMetricsCollector(scenario_name="benchmark")

# ... run episode with your agent ...

metrics = collector.finalize(success=completed, final_score=score)
evaluation = manager.evaluate_metrics(scenario, metrics)

print(manager.generate_report([evaluation]))
```

---

## API Reference

### Core Classes

| Class | Purpose |
|-------|---------|
| `GroceryShoppingEnv` | Gymnasium environment wrapper |
| `RealisticStoreLayoutGenerator` | Research-based store layouts |
| `NPCShopperArchetype` | Base class for NPC behaviors |
| `StoreEventManager` | Dynamic event system |
| `ResearchMetricsCollector` | Comprehensive metrics |
| `ScenarioManager` | Evaluation scenarios |

### Key Functions

| Function | Purpose |
|----------|---------|
| `make_env(config)` | Create configured environment |
| `create_realistic_npc_mix(count)` | Generate NPC population |
| `generate_research_store(size)` | Create store layout |
| `get_scenario(name)` | Load scenario config |

---

## Citation

When using this platform in research, please cite:

```bibtex
@software{grocery_shopping_env,
  title={Grocery Shopping AI Agent Testing Environment},
  year={2024},
  note={Research platform for evaluating AI agents in realistic shopping scenarios},
  url={<repository-url>}
}
```

Additionally, cite the underlying research:

- Underhill, P. (2009). Why We Buy: The Science of Shopping
- Sorensen, H. (2009). Inside the Mind of the Shopper
- Kruse, T., et al. (2013). Human-aware robot navigation: A survey
- Hui, S. K., et al. (2009). The effect of in-store travel distance on unplanned spending

---

## License

[Specify License]

---

## Contact

[Contact Information]

---

*This research platform was designed to provide rigorous, reproducible evaluation of AI agents in realistic human environments. For questions about research applications, please contact the maintainers.*
