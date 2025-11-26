"""
Research Scenarios for AI Agent Testing
========================================

This module provides predefined testing scenarios for evaluating AI agent
capabilities in grocery shopping environments.

SCENARIO DESIGN PRINCIPLES:
--------------------------
Based on AI robotics evaluation literature (Sprunk et al., 2016; Kruse et al., 2013):

1. **Graduated Difficulty**: Scenarios increase in complexity
2. **Isolated Capabilities**: Each scenario tests specific skills
3. **Reproducibility**: Seeds enable exact replication
4. **Metrics Alignment**: Clear success criteria per scenario

SCENARIO CATEGORIES:
-------------------
1. NAVIGATION: Basic to complex pathfinding
2. SOCIAL: Human-aware navigation
3. TASK: Shopping efficiency
4. ROBUSTNESS: Handling unexpected events
5. COMPREHENSIVE: Combined challenges

USAGE:
------
```python
from src.scenarios.research_scenarios import ScenarioManager, ScenarioType

manager = ScenarioManager()

# List available scenarios
scenarios = manager.list_scenarios()

# Load specific scenario
config = manager.get_scenario(ScenarioType.NAV_BASIC)

# Run scenario with metrics
result = manager.run_scenario(ScenarioType.NAV_BASIC, agent)
```
"""

from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import json
from pathlib import Path


class ScenarioType(Enum):
    """
    Predefined scenario types for systematic evaluation.

    Naming convention: CATEGORY_DIFFICULTY
    """
    # Navigation scenarios
    NAV_BASIC = "nav_basic"                 # Empty store, single item
    NAV_MULTI_ITEM = "nav_multi_item"       # Empty store, multiple items
    NAV_OBSTACLES = "nav_obstacles"         # Static obstacles
    NAV_COMPLEX = "nav_complex"             # Large store, many obstacles

    # Social navigation scenarios
    SOCIAL_SPARSE = "social_sparse"         # Few NPCs
    SOCIAL_MODERATE = "social_moderate"     # Moderate NPC density
    SOCIAL_CROWDED = "social_crowded"       # High NPC density
    SOCIAL_MIXED = "social_mixed"           # Mixed NPC archetypes

    # Task efficiency scenarios
    TASK_QUICK = "task_quick"               # Small list, time pressure
    TASK_FULL = "task_full"                 # Full shopping trip
    TASK_BUDGET = "task_budget"             # Budget constraints
    TASK_SUBSTITUTION = "task_substitution" # Out of stock handling

    # Robustness scenarios
    ROBUST_EVENTS = "robust_events"         # Dynamic events
    ROBUST_CHAOS = "robust_chaos"           # High event frequency
    ROBUST_STUCK = "robust_stuck"           # Intentional blocking

    # Comprehensive scenarios
    COMP_REALISTIC = "comp_realistic"       # Realistic store simulation
    COMP_STRESS = "comp_stress"             # Maximum difficulty
    COMP_BENCHMARK = "comp_benchmark"       # Standard benchmark


class DifficultyLevel(Enum):
    """Difficulty levels for adaptive testing."""
    TRIVIAL = 1
    EASY = 2
    MEDIUM = 3
    HARD = 4
    EXPERT = 5


@dataclass
class ScenarioConfig:
    """
    Complete configuration for a research scenario.

    Attributes:
        scenario_type: Type of scenario
        name: Human-readable name
        description: Detailed description
        difficulty: Difficulty level
        research_question: What this scenario tests
        expected_metrics: Target metric ranges for success
        store_config: Store layout configuration
        npc_config: NPC configuration
        event_config: Dynamic event configuration
        task_config: Shopping task configuration
        seed: Random seed for reproducibility
    """
    scenario_type: ScenarioType
    name: str
    description: str
    difficulty: DifficultyLevel
    research_question: str
    expected_metrics: Dict[str, Dict[str, float]]  # metric: {min, max, target}

    # Configuration sections
    store_config: Dict[str, Any] = field(default_factory=dict)
    npc_config: Dict[str, Any] = field(default_factory=dict)
    event_config: Dict[str, Any] = field(default_factory=dict)
    task_config: Dict[str, Any] = field(default_factory=dict)

    # Reproducibility
    seed: int = 42

    # Success criteria
    success_threshold: float = 0.7  # Percentage of metrics meeting targets


# ============================================================================
# SCENARIO DEFINITIONS
# ============================================================================

SCENARIOS: Dict[ScenarioType, ScenarioConfig] = {

    # -------------------------------------------------------------------------
    # NAVIGATION SCENARIOS
    # -------------------------------------------------------------------------

    ScenarioType.NAV_BASIC: ScenarioConfig(
        scenario_type=ScenarioType.NAV_BASIC,
        name="Basic Navigation",
        description="""
        Baseline navigation test in an empty store with a single target item.

        PURPOSE: Establish baseline pathfinding capability
        ENVIRONMENT: Small store, no NPCs, no events
        TASK: Navigate to single item and return to checkout

        This scenario tests the fundamental ability to find efficient paths.
        All agents should achieve near-optimal performance here.
        """,
        difficulty=DifficultyLevel.TRIVIAL,
        research_question="Can the agent find efficient paths to known destinations?",
        expected_metrics={
            "path_efficiency": {"min": 0.85, "max": 1.0, "target": 0.95},
            "completion_time": {"min": 0, "max": 30, "target": 15},
            "collisions": {"min": 0, "max": 0, "target": 0},
        },
        store_config={
            "size": "small",
            "layout": "simple",
            "width_tiles": 20,
            "height_tiles": 16,
        },
        npc_config={
            "count": 0,
            "archetypes": [],
        },
        event_config={
            "enabled": False,
            "scenario": "calm",
        },
        task_config={
            "item_count": 1,
            "categories": ["dairy"],
            "time_limit": None,
        },
        seed=42,
    ),

    ScenarioType.NAV_MULTI_ITEM: ScenarioConfig(
        scenario_type=ScenarioType.NAV_MULTI_ITEM,
        name="Multi-Item Navigation",
        description="""
        Navigation with multiple items requiring route optimization.

        PURPOSE: Test traveling salesman-style optimization
        ENVIRONMENT: Small store, no NPCs
        TASK: Collect 5 items efficiently

        Tests whether agent can plan efficient multi-stop routes
        rather than greedy nearest-neighbor approaches.
        """,
        difficulty=DifficultyLevel.EASY,
        research_question="Can the agent optimize multi-destination routes?",
        expected_metrics={
            "path_efficiency": {"min": 0.7, "max": 1.0, "target": 0.85},
            "items_per_minute": {"min": 2.0, "max": 10.0, "target": 4.0},
            "backtrack_count": {"min": 0, "max": 3, "target": 0},
        },
        store_config={
            "size": "small",
            "layout": "standard",
        },
        npc_config={"count": 0},
        event_config={"enabled": False},
        task_config={
            "item_count": 5,
            "distributed": True,  # Items spread across store
        },
        seed=42,
    ),

    ScenarioType.NAV_OBSTACLES: ScenarioConfig(
        scenario_type=ScenarioType.NAV_OBSTACLES,
        name="Obstacle Navigation",
        description="""
        Navigation in environment with static obstacles (shelves, displays).

        PURPOSE: Test pathfinding around complex obstacles
        ENVIRONMENT: Medium store with realistic shelf layout
        TASK: Navigate to items while avoiding obstacles

        Obstacles create non-trivial pathfinding challenges that
        require understanding of navigable space.
        """,
        difficulty=DifficultyLevel.MEDIUM,
        research_question="Can the agent navigate complex static environments?",
        expected_metrics={
            "path_efficiency": {"min": 0.6, "max": 1.0, "target": 0.8},
            "collisions": {"min": 0, "max": 5, "target": 0},
            "stuck_events": {"min": 0, "max": 2, "target": 0},
        },
        store_config={
            "size": "medium",
            "layout": "research_based",
            "obstacle_density": "high",
        },
        npc_config={"count": 0},
        event_config={"enabled": False},
        task_config={"item_count": 5},
        seed=42,
    ),

    # -------------------------------------------------------------------------
    # SOCIAL NAVIGATION SCENARIOS
    # -------------------------------------------------------------------------

    ScenarioType.SOCIAL_SPARSE: ScenarioConfig(
        scenario_type=ScenarioType.SOCIAL_SPARSE,
        name="Sparse Social Navigation",
        description="""
        Navigation with few slow-moving NPCs.

        PURPOSE: Introduction to social navigation challenges
        ENVIRONMENT: Medium store, 2-3 NPCs
        TASK: Complete shopping while avoiding NPCs

        Tests basic awareness of other agents and ability to
        adjust paths to avoid collisions.
        """,
        difficulty=DifficultyLevel.EASY,
        research_question="Can the agent navigate around other moving agents?",
        expected_metrics={
            "collisions": {"min": 0, "max": 2, "target": 0},
            "personal_space_violations": {"min": 0, "max": 5, "target": 0},
            "completion_rate": {"min": 0.9, "max": 1.0, "target": 1.0},
        },
        store_config={"size": "medium"},
        npc_config={
            "count": 3,
            "archetypes": ["browser", "browser", "elderly"],
        },
        event_config={"enabled": False},
        task_config={"item_count": 5},
        seed=42,
    ),

    ScenarioType.SOCIAL_CROWDED: ScenarioConfig(
        scenario_type=ScenarioType.SOCIAL_CROWDED,
        name="Crowded Store Navigation",
        description="""
        Navigation in highly congested environment.

        PURPOSE: Test social navigation under pressure
        ENVIRONMENT: Medium store, 10+ NPCs of various types
        TASK: Complete shopping despite congestion

        Tests patience, path replanning, and ability to navigate
        through crowds without excessive collisions.
        """,
        difficulty=DifficultyLevel.HARD,
        research_question="Can the agent maintain performance in crowded spaces?",
        expected_metrics={
            "collisions": {"min": 0, "max": 10, "target": 3},
            "wait_events": {"min": 0, "max": 20, "target": 5},
            "completion_rate": {"min": 0.7, "max": 1.0, "target": 0.9},
            "smooth_trajectory": {"min": 0.5, "max": 1.0, "target": 0.7},
        },
        store_config={"size": "medium"},
        npc_config={
            "count": 12,
            "archetypes": ["browser", "list_shopper", "hurried", "elderly",
                          "parent", "social_pair", "browser", "list_shopper",
                          "indecisive", "browser", "hurried", "elderly"],
            "realistic_mix": True,
        },
        event_config={"enabled": False},
        task_config={"item_count": 7},
        seed=42,
    ),

    ScenarioType.SOCIAL_MIXED: ScenarioConfig(
        scenario_type=ScenarioType.SOCIAL_MIXED,
        name="Mixed Archetype Navigation",
        description="""
        Navigation with diverse NPC behavior types.

        PURPOSE: Test adaptation to different NPC behaviors
        ENVIRONMENT: Medium store, varied NPC archetypes
        TASK: Complete shopping while handling diverse NPCs

        Different archetypes require different strategies:
        - Wait for browsers
        - Avoid hurried shoppers
        - Give space to elderly
        """,
        difficulty=DifficultyLevel.MEDIUM,
        research_question="Can the agent adapt to different NPC behavior patterns?",
        expected_metrics={
            "collisions": {"min": 0, "max": 5, "target": 1},
            "overtaking_events": {"min": 0, "max": 10, "target": 3},
            "path_efficiency": {"min": 0.5, "max": 1.0, "target": 0.7},
        },
        store_config={"size": "medium"},
        npc_config={
            "count": 6,
            "archetypes": ["browser", "hurried", "elderly", "parent",
                          "stock_clerk", "social_pair"],
        },
        event_config={"enabled": False},
        task_config={"item_count": 5},
        seed=42,
    ),

    # -------------------------------------------------------------------------
    # TASK EFFICIENCY SCENARIOS
    # -------------------------------------------------------------------------

    ScenarioType.TASK_FULL: ScenarioConfig(
        scenario_type=ScenarioType.TASK_FULL,
        name="Full Shopping Trip",
        description="""
        Complete realistic shopping experience.

        PURPOSE: Test end-to-end shopping task performance
        ENVIRONMENT: Large store with realistic layout
        TASK: Complete full shopping list including checkout

        Tests overall shopping efficiency combining navigation,
        item collection, and checkout procedures.
        """,
        difficulty=DifficultyLevel.MEDIUM,
        research_question="Can the agent efficiently complete realistic shopping tasks?",
        expected_metrics={
            "completion_rate": {"min": 0.9, "max": 1.0, "target": 1.0},
            "items_per_minute": {"min": 1.5, "max": 5.0, "target": 2.5},
            "path_efficiency": {"min": 0.6, "max": 1.0, "target": 0.75},
            "checkout_trips": {"min": 1, "max": 3, "target": 1},
        },
        store_config={
            "size": "large",
            "layout": "research_based",
        },
        npc_config={
            "count": 6,
            "realistic_mix": True,
        },
        event_config={
            "enabled": True,
            "scenario": "calm",
        },
        task_config={
            "item_count": 10,
            "require_checkout": True,
        },
        seed=42,
    ),

    ScenarioType.TASK_SUBSTITUTION: ScenarioConfig(
        scenario_type=ScenarioType.TASK_SUBSTITUTION,
        name="Item Substitution",
        description="""
        Shopping with out-of-stock items requiring substitution.

        PURPOSE: Test adaptation when items unavailable
        ENVIRONMENT: Medium store with some items marked out-of-stock
        TASK: Complete shopping using substitutions when needed

        Tests agent's ability to recognize out-of-stock situations
        and find appropriate alternatives.
        """,
        difficulty=DifficultyLevel.HARD,
        research_question="Can the agent handle item unavailability intelligently?",
        expected_metrics={
            "completion_rate": {"min": 0.7, "max": 1.0, "target": 0.9},
            "substitution_rate": {"min": 0.5, "max": 1.0, "target": 0.8},
            "wasted_trips": {"min": 0, "max": 3, "target": 0},
        },
        store_config={"size": "medium"},
        npc_config={"count": 4},
        event_config={
            "enabled": True,
            "out_of_stock_rate": 0.3,  # 30% of items out of stock
        },
        task_config={
            "item_count": 7,
            "allow_substitution": True,
        },
        seed=42,
    ),

    # -------------------------------------------------------------------------
    # ROBUSTNESS SCENARIOS
    # -------------------------------------------------------------------------

    ScenarioType.ROBUST_EVENTS: ScenarioConfig(
        scenario_type=ScenarioType.ROBUST_EVENTS,
        name="Dynamic Events",
        description="""
        Shopping with dynamic store events.

        PURPOSE: Test adaptation to environmental changes
        ENVIRONMENT: Medium store with frequent events
        TASK: Complete shopping despite spills, restocking, etc.

        Tests agent's ability to replan when environment changes
        (e.g., aisle blocked by spill).
        """,
        difficulty=DifficultyLevel.HARD,
        research_question="Can the agent adapt to dynamic environmental changes?",
        expected_metrics={
            "event_adaptations": {"min": 2, "max": 10, "target": 5},
            "path_replanning_count": {"min": 2, "max": 20, "target": 5},
            "completion_rate": {"min": 0.7, "max": 1.0, "target": 0.9},
        },
        store_config={"size": "medium"},
        npc_config={"count": 4},
        event_config={
            "enabled": True,
            "scenario": "normal",
            "event_types": ["spill", "restocking", "promotional_crowd"],
        },
        task_config={"item_count": 7},
        seed=42,
    ),

    ScenarioType.ROBUST_CHAOS: ScenarioConfig(
        scenario_type=ScenarioType.ROBUST_CHAOS,
        name="Chaos Scenario",
        description="""
        Maximum difficulty stress test.

        PURPOSE: Test robustness under extreme conditions
        ENVIRONMENT: Large store, high NPC count, frequent events
        TASK: Complete shopping in chaotic environment

        This scenario pushes agents to their limits with
        simultaneous challenges across all dimensions.
        """,
        difficulty=DifficultyLevel.EXPERT,
        research_question="How does agent performance degrade under stress?",
        expected_metrics={
            "completion_rate": {"min": 0.3, "max": 1.0, "target": 0.6},
            "collisions": {"min": 0, "max": 30, "target": 10},
            "stuck_events": {"min": 0, "max": 10, "target": 3},
        },
        store_config={"size": "large"},
        npc_config={
            "count": 15,
            "realistic_mix": True,
        },
        event_config={
            "enabled": True,
            "scenario": "chaotic",
        },
        task_config={
            "item_count": 10,
            "time_limit": 300,  # 5 minute limit
        },
        seed=42,
    ),

    # -------------------------------------------------------------------------
    # COMPREHENSIVE SCENARIOS
    # -------------------------------------------------------------------------

    ScenarioType.COMP_BENCHMARK: ScenarioConfig(
        scenario_type=ScenarioType.COMP_BENCHMARK,
        name="Standard Benchmark",
        description="""
        Standard benchmark scenario for comparing agents.

        PURPOSE: Provide consistent baseline for agent comparison
        ENVIRONMENT: Medium store with standard configuration
        TASK: Complete typical shopping trip

        This is the recommended scenario for reporting agent
        performance in research publications.

        CITATION: When reporting results, include:
        - Scenario: COMP_BENCHMARK
        - Seed: 42
        - Metrics: completion_rate, path_efficiency, collision_count
        """,
        difficulty=DifficultyLevel.MEDIUM,
        research_question="Standard benchmark for agent comparison",
        expected_metrics={
            "completion_rate": {"min": 0.8, "max": 1.0, "target": 1.0},
            "path_efficiency": {"min": 0.6, "max": 1.0, "target": 0.8},
            "collisions": {"min": 0, "max": 5, "target": 0},
            "items_per_minute": {"min": 1.5, "max": 5.0, "target": 3.0},
            "social_score": {"min": 0.5, "max": 1.0, "target": 0.8},
        },
        store_config={
            "size": "medium",
            "layout": "research_based",
        },
        npc_config={
            "count": 6,
            "realistic_mix": True,
        },
        event_config={
            "enabled": True,
            "scenario": "normal",
        },
        task_config={
            "item_count": 7,
            "require_checkout": True,
        },
        seed=42,
    ),

    ScenarioType.COMP_REALISTIC: ScenarioConfig(
        scenario_type=ScenarioType.COMP_REALISTIC,
        name="Realistic Simulation",
        description="""
        Most realistic grocery shopping simulation.

        PURPOSE: Test agent in conditions closest to real-world
        ENVIRONMENT: Research-based store layout with all features
        TASK: Complete realistic shopping experience

        This scenario includes all realistic elements:
        - Research-based store layout
        - Realistic NPC mix and behaviors
        - Dynamic events at realistic rates
        - Full checkout process
        """,
        difficulty=DifficultyLevel.HARD,
        research_question="How does the agent perform in realistic conditions?",
        expected_metrics={
            "completion_rate": {"min": 0.7, "max": 1.0, "target": 0.95},
            "path_efficiency": {"min": 0.5, "max": 1.0, "target": 0.7},
            "social_score": {"min": 0.6, "max": 1.0, "target": 0.8},
            "task_efficiency": {"min": 0.5, "max": 1.0, "target": 0.75},
        },
        store_config={
            "size": "large",
            "layout": "research_based",
            "zones_enabled": True,
        },
        npc_config={
            "count": 10,
            "realistic_mix": True,
            "archetypes_from_research": True,
        },
        event_config={
            "enabled": True,
            "scenario": "normal",
            "all_event_types": True,
        },
        task_config={
            "item_count": 10,
            "require_checkout": True,
            "zone_based_items": True,
        },
        seed=42,
    ),
}


class ScenarioManager:
    """
    Manages research scenarios for systematic AI evaluation.

    USAGE:
    ------
    ```python
    manager = ScenarioManager()

    # Get scenario configuration
    config = manager.get_scenario(ScenarioType.NAV_BASIC)

    # Run scenario
    result = manager.run_scenario(ScenarioType.NAV_BASIC, agent)

    # Get evaluation report
    report = manager.generate_report(results)
    ```
    """

    def __init__(self):
        self.scenarios = SCENARIOS.copy()
        self.results_history: List[Dict] = []

    def list_scenarios(self, category: Optional[str] = None) -> List[ScenarioConfig]:
        """
        List available scenarios.

        Args:
            category: Optional filter ("nav", "social", "task", "robust", "comp")

        Returns:
            List of matching scenario configurations
        """
        scenarios = list(self.scenarios.values())

        if category:
            category_prefix = category.upper() + "_"
            scenarios = [s for s in scenarios
                        if s.scenario_type.value.upper().startswith(category_prefix)]

        return sorted(scenarios, key=lambda s: (s.difficulty.value, s.name))

    def get_scenario(self, scenario_type: ScenarioType) -> ScenarioConfig:
        """Get configuration for a specific scenario."""
        if scenario_type not in self.scenarios:
            raise ValueError(f"Unknown scenario: {scenario_type}")
        return self.scenarios[scenario_type]

    def get_difficulty_progression(self) -> List[ScenarioConfig]:
        """Get scenarios in order of increasing difficulty."""
        all_scenarios = list(self.scenarios.values())
        return sorted(all_scenarios, key=lambda s: s.difficulty.value)

    def evaluate_metrics(
        self,
        scenario: ScenarioConfig,
        actual_metrics: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Evaluate actual metrics against scenario expectations.

        Args:
            scenario: The scenario configuration
            actual_metrics: Measured metric values

        Returns:
            Evaluation result with pass/fail for each metric
        """
        evaluation = {
            "scenario": scenario.name,
            "overall_pass": True,
            "metrics": {},
            "score": 0.0,
        }

        passed = 0
        total = 0

        for metric_name, expected in scenario.expected_metrics.items():
            total += 1
            actual = actual_metrics.get(metric_name, 0)

            # Check if within acceptable range
            in_range = expected["min"] <= actual <= expected["max"]
            near_target = abs(actual - expected["target"]) < abs(expected["max"] - expected["target"]) * 0.5

            passed_metric = in_range
            if passed_metric:
                passed += 1

            evaluation["metrics"][metric_name] = {
                "actual": actual,
                "expected": expected,
                "passed": passed_metric,
                "near_target": near_target,
            }

        evaluation["score"] = passed / total if total > 0 else 0
        evaluation["overall_pass"] = evaluation["score"] >= scenario.success_threshold

        return evaluation

    def generate_report(self, results: List[Dict]) -> str:
        """Generate human-readable evaluation report."""
        lines = [
            "=" * 70,
            "AI AGENT EVALUATION REPORT",
            "=" * 70,
            "",
        ]

        for result in results:
            scenario = result.get("scenario", "Unknown")
            score = result.get("score", 0)
            passed = result.get("overall_pass", False)

            lines.append(f"Scenario: {scenario}")
            lines.append(f"  Overall: {'PASS' if passed else 'FAIL'} ({score*100:.1f}%)")
            lines.append("")

            for metric, data in result.get("metrics", {}).items():
                status = "OK" if data["passed"] else "X"
                lines.append(f"  [{status}] {metric}: {data['actual']:.2f} "
                           f"(target: {data['expected']['target']:.2f})")

            lines.append("-" * 40)

        return "\n".join(lines)

    def export_results(self, filepath: str, results: List[Dict]):
        """Export results to JSON file."""
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(results, f, indent=2, default=str)


# Convenience function
def get_scenario(name: str) -> ScenarioConfig:
    """
    Get scenario by name (string).

    Args:
        name: Scenario name (e.g., "nav_basic", "social_crowded")

    Returns:
        ScenarioConfig for the requested scenario
    """
    try:
        scenario_type = ScenarioType(name.lower())
        return SCENARIOS[scenario_type]
    except (ValueError, KeyError):
        available = ", ".join(s.value for s in ScenarioType)
        raise ValueError(f"Unknown scenario '{name}'. Available: {available}")


# Educational summary
SCENARIO_DOCUMENTATION = """
RESEARCH SCENARIOS - EVALUATION GUIDE
=====================================

This module provides standardized scenarios for AI agent evaluation
in grocery shopping environments.

SCENARIO CATEGORIES:
-------------------

1. NAVIGATION (nav_*)
   - Basic: Single item, empty store
   - Multi-item: Route optimization
   - Obstacles: Complex pathfinding
   Tests: A*, path planning, spatial reasoning

2. SOCIAL (social_*)
   - Sparse: Few NPCs
   - Crowded: Many NPCs
   - Mixed: Varied NPC types
   Tests: Social awareness, collision avoidance, patience

3. TASK (task_*)
   - Quick: Time pressure
   - Full: Complete shopping
   - Substitution: Out of stock handling
   Tests: Task completion, efficiency, adaptation

4. ROBUSTNESS (robust_*)
   - Events: Dynamic obstacles
   - Chaos: Stress testing
   Tests: Replanning, recovery, degradation

5. COMPREHENSIVE (comp_*)
   - Benchmark: Standard evaluation
   - Realistic: Full simulation
   Tests: Overall capability

RECOMMENDED EVALUATION PROTOCOL:
-------------------------------

1. Start with NAV_BASIC to establish baseline
2. Progress through difficulty levels
3. Use COMP_BENCHMARK for final comparison
4. Report: completion_rate, path_efficiency, collision_count

REPRODUCIBILITY:
---------------
All scenarios use seed=42 by default.
Always report: scenario name, seed, and key metrics.

CITATION FORMAT:
---------------
"Agent evaluated on GroceryShopping COMP_BENCHMARK scenario
(seed=42), achieving completion_rate=X, path_efficiency=Y,
collision_count=Z."
"""
