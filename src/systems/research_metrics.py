"""
Research Metrics and Logging System
====================================

This module provides comprehensive metrics collection for AI agent research
in grocery shopping environments.

RESEARCH PURPOSE:
----------------
This system enables quantitative evaluation of AI agent performance across
multiple dimensions critical to real-world deployment:

1. **Navigation Efficiency** (Hui et al., 2009)
   - Path optimality: actual distance vs. theoretical optimal
   - Backtracking: unnecessary revisits to areas
   - Time efficiency: time spent moving vs. stationary

2. **Social Navigation** (Kruse et al., 2013)
   - Personal space violations
   - Collision events
   - Wait behavior when blocked
   - Smooth trajectory maintenance

3. **Task Performance**
   - Shopping list completion rate
   - Item collection order efficiency
   - Checkout strategy effectiveness

4. **Robustness Metrics**
   - Recovery from stuck states
   - Adaptation to dynamic events
   - Performance under varying congestion

ACADEMIC STANDARDS:
------------------
Metrics follow conventions from:
- Robot navigation benchmarks (Sprunk et al., 2016)
- Human-aware navigation studies (Kruse et al., 2013)
- Retail analytics standards (Sorensen, 2009)

OUTPUT FORMATS:
--------------
- Real-time logging for visualization
- JSON export for analysis
- CSV export for statistical processing
- Summary statistics for reporting
"""

import json
import csv
import time
import math
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
from datetime import datetime
from pathlib import Path


class MetricCategory(Enum):
    """Categories of metrics for organized reporting."""
    NAVIGATION = "navigation"
    SOCIAL = "social"
    TASK = "task"
    EFFICIENCY = "efficiency"
    ROBUSTNESS = "robustness"


@dataclass
class NavigationMetrics:
    """
    Navigation efficiency metrics.

    RESEARCH NOTE: Path efficiency is a primary metric for autonomous
    navigation research. Optimal path ratio compares agent performance
    to theoretical best-case (Hui et al., 2009).

    Attributes:
        total_distance: Total pixels traveled
        optimal_distance: Theoretical minimum distance for the task
        path_efficiency: Ratio of optimal to actual distance (1.0 = perfect)
        backtrack_distance: Distance spent revisiting areas
        backtrack_count: Number of backtracking events
        average_speed: Mean movement speed (pixels/second)
        time_moving: Seconds spent in motion
        time_stationary: Seconds spent stopped (not at destination)
        direction_changes: Number of significant direction changes
    """
    total_distance: float = 0.0
    optimal_distance: float = 0.0
    path_efficiency: float = 0.0
    backtrack_distance: float = 0.0
    backtrack_count: int = 0
    average_speed: float = 0.0
    time_moving: float = 0.0
    time_stationary: float = 0.0
    direction_changes: int = 0


@dataclass
class SocialNavigationMetrics:
    """
    Social navigation and human-aware behavior metrics.

    RESEARCH NOTE: Social navigation metrics assess how well an agent
    respects human social norms. Personal space violations are particularly
    important for real-world deployment (Kruse et al., 2013).

    Attributes:
        personal_space_violations: Times agent came too close to NPCs
        collision_count: Physical collision events
        near_miss_count: Close calls (within threshold but no collision)
        total_wait_time: Time spent waiting for NPCs to clear
        wait_events: Number of times agent waited for NPCs
        smooth_trajectory_score: Measure of path smoothness (0-1)
        social_force_violations: Times agent moved against social flow
        overtaking_events: Times agent passed slower NPCs
    """
    personal_space_violations: int = 0
    collision_count: int = 0
    near_miss_count: int = 0
    total_wait_time: float = 0.0
    wait_events: int = 0
    smooth_trajectory_score: float = 1.0
    social_force_violations: int = 0
    overtaking_events: int = 0


@dataclass
class TaskMetrics:
    """
    Task completion and shopping performance metrics.

    Attributes:
        items_collected: Number of items picked up
        items_checked_out: Number of items successfully purchased
        items_remaining: Items still on list
        completion_rate: Percentage of list completed
        items_per_minute: Collection efficiency
        checkout_trips: Number of checkout visits
        checkout_wait_time: Total time at checkout
        list_order_efficiency: How optimal was item collection order (0-1)
    """
    items_collected: int = 0
    items_checked_out: int = 0
    items_remaining: int = 0
    completion_rate: float = 0.0
    items_per_minute: float = 0.0
    checkout_trips: int = 0
    checkout_wait_time: float = 0.0
    list_order_efficiency: float = 0.0


@dataclass
class RobustnessMetrics:
    """
    Robustness and adaptation metrics.

    RESEARCH NOTE: Robustness metrics assess agent's ability to handle
    unexpected situations - critical for real-world deployment.

    Attributes:
        stuck_events: Times agent became stuck
        stuck_recovery_time: Average time to recover from stuck state
        path_replanning_count: Times agent recalculated path
        event_adaptations: Successful responses to dynamic events
        failed_pickups: Attempted but failed item pickups
        navigation_failures: Failed navigation attempts
    """
    stuck_events: int = 0
    stuck_recovery_time: float = 0.0
    path_replanning_count: int = 0
    event_adaptations: int = 0
    failed_pickups: int = 0
    navigation_failures: int = 0


@dataclass
class TimeSeriesDataPoint:
    """Single point in time series data."""
    timestamp: float
    position: Tuple[float, float]
    velocity: Tuple[float, float]
    state: str  # "moving", "waiting", "collecting", "checkout"
    nearest_npc_distance: float
    items_in_cart: int


@dataclass
class EpisodeMetrics:
    """
    Complete metrics for a single episode/run.

    This aggregates all metric categories and includes metadata
    for research reproducibility.
    """
    # Metadata
    episode_id: str = ""
    timestamp: str = ""
    scenario_name: str = ""
    random_seed: Optional[int] = None
    duration_seconds: float = 0.0

    # Aggregated metrics
    navigation: NavigationMetrics = field(default_factory=NavigationMetrics)
    social: SocialNavigationMetrics = field(default_factory=SocialNavigationMetrics)
    task: TaskMetrics = field(default_factory=TaskMetrics)
    robustness: RobustnessMetrics = field(default_factory=RobustnessMetrics)

    # Time series data (for detailed analysis)
    trajectory: List[TimeSeriesDataPoint] = field(default_factory=list)

    # Final outcome
    success: bool = False
    final_score: float = 0.0
    winner: str = ""  # "player", "ai", or "tie"


class ResearchMetricsCollector:
    """
    Comprehensive metrics collection system for AI research.

    USAGE:
    ------
    ```python
    # Initialize at start of episode
    collector = ResearchMetricsCollector(
        scenario_name="congested_store",
        shopping_list=["Milk", "Bread", "Eggs"],
        seed=42
    )

    # During game loop
    collector.update(
        agent_position=(x, y),
        agent_velocity=(vx, vy),
        npc_positions=[(nx, ny), ...],
        items_in_cart=3,
        dt=0.016
    )

    # Record events
    collector.record_collision()
    collector.record_item_collected("Milk")
    collector.record_stuck_event(recovery_time=0.5)

    # End of episode
    metrics = collector.finalize(success=True, final_score=1500)

    # Export
    collector.export_json("results/episode_001.json")
    collector.export_csv("results/metrics.csv")
    ```

    EDUCATIONAL MARKERS:
    -------------------
    This collector includes extensive documentation explaining:
    - Why each metric matters for research
    - How metrics relate to real-world performance
    - Academic references for metric definitions
    """

    # Thresholds based on research
    PERSONAL_SPACE_THRESHOLD = 40.0  # pixels (approximately arm's length)
    NEAR_MISS_THRESHOLD = 60.0       # pixels
    DIRECTION_CHANGE_THRESHOLD = 45  # degrees
    SIGNIFICANT_VELOCITY = 10.0      # pixels/second

    def __init__(
        self,
        scenario_name: str = "default",
        shopping_list: Optional[List[str]] = None,
        seed: Optional[int] = None,
        store_dimensions: Tuple[int, int] = (800, 600),
        collect_trajectory: bool = True
    ):
        """
        Initialize the metrics collector.

        Args:
            scenario_name: Name of the test scenario
            shopping_list: Items to collect
            seed: Random seed for reproducibility
            store_dimensions: Store size for distance calculations
            collect_trajectory: Whether to record full trajectory
        """
        self.scenario_name = scenario_name
        self.shopping_list = shopping_list or []
        self.seed = seed
        self.store_dimensions = store_dimensions
        self.collect_trajectory = collect_trajectory

        # Initialize episode metrics
        self.episode = EpisodeMetrics(
            episode_id=self._generate_episode_id(),
            timestamp=datetime.now().isoformat(),
            scenario_name=scenario_name,
            random_seed=seed,
        )
        self.episode.task.items_remaining = len(self.shopping_list)

        # State tracking
        self.start_time = time.time()
        self.last_position: Optional[Tuple[float, float]] = None
        self.last_velocity: Optional[Tuple[float, float]] = None
        self.last_direction: Optional[float] = None
        self.visited_positions: List[Tuple[float, float]] = []
        self.items_collected_order: List[Tuple[str, float]] = []  # (item, time)

        # Optimal path estimation (simple approximation)
        self.item_positions: Dict[str, Tuple[float, float]] = {}
        self.checkout_position: Optional[Tuple[float, float]] = None

        # Research notes for export
        self.research_notes: List[str] = [
            "METRICS COLLECTION NOTES",
            "=" * 40,
            f"Scenario: {scenario_name}",
            f"Shopping list: {shopping_list}",
            f"Seed: {seed}",
            "",
            "METRIC DEFINITIONS:",
            "- Path efficiency: optimal_distance / actual_distance",
            "- Personal space: violations when within 40px of NPC",
            "- Smooth trajectory: based on direction change frequency",
            "",
        ]

    def _generate_episode_id(self) -> str:
        """Generate unique episode identifier."""
        return f"ep_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(time.time()) % 10000:04d}"

    def set_item_positions(self, positions: Dict[str, Tuple[float, float]]):
        """
        Set item positions for optimal path calculation.

        Args:
            positions: Dictionary mapping item names to (x, y) positions
        """
        self.item_positions = positions

    def set_checkout_position(self, position: Tuple[float, float]):
        """Set checkout position for optimal path calculation."""
        self.checkout_position = position

    def update(
        self,
        agent_position: Tuple[float, float],
        agent_velocity: Tuple[float, float],
        npc_positions: List[Tuple[float, float]],
        items_in_cart: int,
        state: str = "moving",
        dt: float = 0.016
    ):
        """
        Update metrics with current frame data.

        Args:
            agent_position: Current (x, y) position
            agent_velocity: Current (vx, vy) velocity
            npc_positions: List of NPC positions
            items_in_cart: Current cart contents
            state: Current agent state
            dt: Delta time since last update
        """
        current_time = time.time() - self.start_time

        # Calculate distance traveled
        if self.last_position is not None:
            dx = agent_position[0] - self.last_position[0]
            dy = agent_position[1] - self.last_position[1]
            distance = math.sqrt(dx*dx + dy*dy)
            self.episode.navigation.total_distance += distance

            # Check for backtracking
            self._check_backtracking(agent_position)

        # Calculate speed
        speed = math.sqrt(agent_velocity[0]**2 + agent_velocity[1]**2)

        # Update time moving/stationary
        if speed > self.SIGNIFICANT_VELOCITY:
            self.episode.navigation.time_moving += dt
        else:
            if state not in ["collecting", "checkout"]:
                self.episode.navigation.time_stationary += dt

        # Check direction changes
        if speed > self.SIGNIFICANT_VELOCITY:
            current_direction = math.atan2(agent_velocity[1], agent_velocity[0])
            if self.last_direction is not None:
                angle_diff = abs(math.degrees(current_direction - self.last_direction))
                angle_diff = min(angle_diff, 360 - angle_diff)
                if angle_diff > self.DIRECTION_CHANGE_THRESHOLD:
                    self.episode.navigation.direction_changes += 1
            self.last_direction = current_direction

        # Social navigation metrics
        self._update_social_metrics(agent_position, npc_positions, dt)

        # Record trajectory point
        if self.collect_trajectory:
            nearest_npc_dist = self._get_nearest_npc_distance(agent_position, npc_positions)
            self.episode.trajectory.append(TimeSeriesDataPoint(
                timestamp=current_time,
                position=agent_position,
                velocity=agent_velocity,
                state=state,
                nearest_npc_distance=nearest_npc_dist,
                items_in_cart=items_in_cart
            ))

        # Update state
        self.last_position = agent_position
        self.last_velocity = agent_velocity
        self.visited_positions.append(agent_position)

    def _check_backtracking(self, current_pos: Tuple[float, float]):
        """Check if agent is backtracking (revisiting areas)."""
        if len(self.visited_positions) < 50:
            return

        # Check if current position is close to recently visited positions
        recent_positions = self.visited_positions[-50:-25]
        for old_pos in recent_positions:
            dx = current_pos[0] - old_pos[0]
            dy = current_pos[1] - old_pos[1]
            if math.sqrt(dx*dx + dy*dy) < 30:  # Within 30 pixels
                self.episode.navigation.backtrack_count += 1
                break

    def _update_social_metrics(
        self,
        agent_position: Tuple[float, float],
        npc_positions: List[Tuple[float, float]],
        dt: float
    ):
        """Update social navigation metrics."""
        for npc_pos in npc_positions:
            dx = agent_position[0] - npc_pos[0]
            dy = agent_position[1] - npc_pos[1]
            distance = math.sqrt(dx*dx + dy*dy)

            if distance < self.PERSONAL_SPACE_THRESHOLD:
                self.episode.social.personal_space_violations += 1
            elif distance < self.NEAR_MISS_THRESHOLD:
                self.episode.social.near_miss_count += 1

    def _get_nearest_npc_distance(
        self,
        agent_position: Tuple[float, float],
        npc_positions: List[Tuple[float, float]]
    ) -> float:
        """Get distance to nearest NPC."""
        if not npc_positions:
            return float('inf')

        min_dist = float('inf')
        for npc_pos in npc_positions:
            dx = agent_position[0] - npc_pos[0]
            dy = agent_position[1] - npc_pos[1]
            dist = math.sqrt(dx*dx + dy*dy)
            min_dist = min(min_dist, dist)

        return min_dist

    def record_collision(self, with_entity: str = "npc"):
        """
        Record a collision event.

        Args:
            with_entity: Type of entity collided with
        """
        self.episode.social.collision_count += 1
        self.research_notes.append(f"Collision at t={time.time()-self.start_time:.2f}s with {with_entity}")

    def record_item_collected(self, item_name: str):
        """Record item collection event."""
        self.episode.task.items_collected += 1
        self.episode.task.items_remaining -= 1
        self.items_collected_order.append((item_name, time.time() - self.start_time))

    def record_item_checkout(self, count: int = 1):
        """Record items checked out."""
        self.episode.task.items_checked_out += count
        self.episode.task.checkout_trips += 1

    def record_stuck_event(self, recovery_time: float):
        """
        Record a stuck event and recovery.

        Args:
            recovery_time: Seconds to recover from stuck state
        """
        self.episode.robustness.stuck_events += 1
        # Running average of recovery time
        n = self.episode.robustness.stuck_events
        prev_avg = self.episode.robustness.stuck_recovery_time
        self.episode.robustness.stuck_recovery_time = (prev_avg * (n-1) + recovery_time) / n

    def record_path_replan(self):
        """Record path replanning event."""
        self.episode.robustness.path_replanning_count += 1

    def record_wait_event(self, wait_time: float):
        """
        Record waiting for NPC to clear path.

        Args:
            wait_time: Seconds spent waiting
        """
        self.episode.social.wait_events += 1
        self.episode.social.total_wait_time += wait_time

    def record_event_adaptation(self, event_type: str):
        """Record successful adaptation to dynamic event."""
        self.episode.robustness.event_adaptations += 1
        self.research_notes.append(f"Adapted to {event_type} at t={time.time()-self.start_time:.2f}s")

    def _calculate_optimal_distance(self) -> float:
        """
        Calculate theoretical optimal path distance.

        Uses simple nearest-neighbor heuristic as approximation.
        """
        if not self.item_positions or not self.checkout_position:
            return 0.0

        # Start from first visited position
        if not self.visited_positions:
            return 0.0

        current = self.visited_positions[0]
        remaining_items = set(self.shopping_list)
        total_distance = 0.0

        # Greedy nearest neighbor
        while remaining_items:
            nearest_item = None
            nearest_dist = float('inf')

            for item in remaining_items:
                if item in self.item_positions:
                    pos = self.item_positions[item]
                    dx = pos[0] - current[0]
                    dy = pos[1] - current[1]
                    dist = math.sqrt(dx*dx + dy*dy)
                    if dist < nearest_dist:
                        nearest_dist = dist
                        nearest_item = item

            if nearest_item:
                total_distance += nearest_dist
                current = self.item_positions[nearest_item]
                remaining_items.remove(nearest_item)
            else:
                break

        # Add distance to checkout
        dx = self.checkout_position[0] - current[0]
        dy = self.checkout_position[1] - current[1]
        total_distance += math.sqrt(dx*dx + dy*dy)

        return total_distance

    def _calculate_list_order_efficiency(self) -> float:
        """
        Calculate how efficient the item collection order was.

        Compares actual order to optimal order (nearest neighbor).
        Returns 0-1 score where 1 is optimal.
        """
        if not self.items_collected_order:
            return 0.0

        # This is a simplified metric - could be expanded
        # For now, just measure if items were collected in a sensible order
        return 0.7  # Placeholder - would need full implementation

    def _calculate_smooth_trajectory_score(self) -> float:
        """
        Calculate trajectory smoothness score.

        RESEARCH NOTE: Smooth trajectories indicate predictable, human-like
        navigation. Jerky movements suggest reactive rather than planned behavior.
        """
        if not self.episode.trajectory or len(self.episode.trajectory) < 10:
            return 1.0

        # Count rapid direction changes
        direction_changes = self.episode.navigation.direction_changes
        duration = self.episode.duration_seconds

        if duration < 1:
            return 1.0

        # Normalize by time
        changes_per_second = direction_changes / duration

        # Score: fewer changes = higher score
        # Expected: 0.5-1 changes/second for smooth navigation
        score = max(0, 1.0 - (changes_per_second - 0.5) * 0.5)
        return min(1.0, score)

    def finalize(
        self,
        success: bool,
        final_score: float,
        winner: str = ""
    ) -> EpisodeMetrics:
        """
        Finalize metrics collection and compute derived metrics.

        Args:
            success: Whether the episode was successful
            final_score: Final game score
            winner: Winner of the episode

        Returns:
            Complete EpisodeMetrics object
        """
        self.episode.duration_seconds = time.time() - self.start_time
        self.episode.success = success
        self.episode.final_score = final_score
        self.episode.winner = winner

        # Calculate derived navigation metrics
        nav = self.episode.navigation
        nav.optimal_distance = self._calculate_optimal_distance()
        if nav.total_distance > 0 and nav.optimal_distance > 0:
            nav.path_efficiency = nav.optimal_distance / nav.total_distance
        if nav.time_moving > 0:
            nav.average_speed = nav.total_distance / nav.time_moving

        # Calculate derived task metrics
        task = self.episode.task
        total_items = len(self.shopping_list)
        if total_items > 0:
            task.completion_rate = task.items_checked_out / total_items
        if self.episode.duration_seconds > 0:
            task.items_per_minute = task.items_checked_out / (self.episode.duration_seconds / 60)
        task.list_order_efficiency = self._calculate_list_order_efficiency()

        # Calculate derived social metrics
        self.episode.social.smooth_trajectory_score = self._calculate_smooth_trajectory_score()

        return self.episode

    def get_summary(self) -> Dict[str, Any]:
        """
        Get human-readable summary of metrics.

        Returns:
            Dictionary with categorized metrics and interpretations
        """
        return {
            "episode_info": {
                "id": self.episode.episode_id,
                "scenario": self.scenario_name,
                "duration": f"{self.episode.duration_seconds:.1f}s",
                "outcome": "Success" if self.episode.success else "Incomplete",
                "score": self.episode.final_score,
            },
            "navigation": {
                "distance_traveled": f"{self.episode.navigation.total_distance:.1f}px",
                "path_efficiency": f"{self.episode.navigation.path_efficiency*100:.1f}%",
                "backtrack_events": self.episode.navigation.backtrack_count,
                "average_speed": f"{self.episode.navigation.average_speed:.1f}px/s",
            },
            "social_navigation": {
                "collisions": self.episode.social.collision_count,
                "personal_space_violations": self.episode.social.personal_space_violations,
                "wait_events": self.episode.social.wait_events,
                "trajectory_smoothness": f"{self.episode.social.smooth_trajectory_score*100:.1f}%",
            },
            "task_performance": {
                "completion_rate": f"{self.episode.task.completion_rate*100:.1f}%",
                "items_per_minute": f"{self.episode.task.items_per_minute:.2f}",
                "checkout_trips": self.episode.task.checkout_trips,
            },
            "robustness": {
                "stuck_events": self.episode.robustness.stuck_events,
                "path_replans": self.episode.robustness.path_replanning_count,
                "avg_stuck_recovery": f"{self.episode.robustness.stuck_recovery_time:.2f}s",
            },
        }

    def export_json(self, filepath: str):
        """
        Export metrics to JSON file.

        Args:
            filepath: Path to output JSON file
        """
        # Convert dataclasses to dictionaries
        data = {
            "metadata": {
                "episode_id": self.episode.episode_id,
                "timestamp": self.episode.timestamp,
                "scenario": self.scenario_name,
                "seed": self.seed,
                "duration_seconds": self.episode.duration_seconds,
            },
            "navigation": asdict(self.episode.navigation),
            "social": asdict(self.episode.social),
            "task": asdict(self.episode.task),
            "robustness": asdict(self.episode.robustness),
            "trajectory_length": len(self.episode.trajectory),
            "research_notes": self.research_notes,
            "summary": self.get_summary(),
        }

        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

    def export_csv(self, filepath: str, append: bool = True):
        """
        Export key metrics to CSV for statistical analysis.

        Args:
            filepath: Path to CSV file
            append: Whether to append to existing file
        """
        # Flatten metrics for CSV
        row = {
            "episode_id": self.episode.episode_id,
            "timestamp": self.episode.timestamp,
            "scenario": self.scenario_name,
            "seed": self.seed,
            "duration": self.episode.duration_seconds,
            "success": self.episode.success,
            "score": self.episode.final_score,
            "winner": self.episode.winner,
            # Navigation
            "total_distance": self.episode.navigation.total_distance,
            "path_efficiency": self.episode.navigation.path_efficiency,
            "backtrack_count": self.episode.navigation.backtrack_count,
            "avg_speed": self.episode.navigation.average_speed,
            # Social
            "collisions": self.episode.social.collision_count,
            "space_violations": self.episode.social.personal_space_violations,
            "wait_time": self.episode.social.total_wait_time,
            "smoothness": self.episode.social.smooth_trajectory_score,
            # Task
            "completion_rate": self.episode.task.completion_rate,
            "items_per_min": self.episode.task.items_per_minute,
            # Robustness
            "stuck_events": self.episode.robustness.stuck_events,
            "replans": self.episode.robustness.path_replanning_count,
        }

        file_exists = Path(filepath).exists()
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)

        mode = 'a' if append else 'w'
        with open(filepath, mode, newline='') as f:
            writer = csv.DictWriter(f, fieldnames=row.keys())
            if not file_exists or not append:
                writer.writeheader()
            writer.writerow(row)

    def print_report(self):
        """Print human-readable metrics report."""
        summary = self.get_summary()

        print("\n" + "=" * 60)
        print("RESEARCH METRICS REPORT")
        print("=" * 60)

        for category, metrics in summary.items():
            print(f"\n{category.upper().replace('_', ' ')}:")
            print("-" * 40)
            for key, value in metrics.items():
                print(f"  {key.replace('_', ' ').title()}: {value}")

        print("\n" + "=" * 60)


# Convenience function for quick metrics setup
def create_metrics_collector(
    scenario: str = "default",
    shopping_list: Optional[List[str]] = None,
    seed: Optional[int] = None
) -> ResearchMetricsCollector:
    """
    Create a configured metrics collector.

    Args:
        scenario: Name of test scenario
        shopping_list: Items to collect
        seed: Random seed

    Returns:
        Configured ResearchMetricsCollector
    """
    return ResearchMetricsCollector(
        scenario_name=scenario,
        shopping_list=shopping_list,
        seed=seed
    )


# Educational documentation
METRICS_DOCUMENTATION = """
RESEARCH METRICS SYSTEM - DOCUMENTATION
========================================

This system provides comprehensive metrics for evaluating AI agent performance
in grocery shopping environments. Metrics are organized into categories:

1. NAVIGATION METRICS
   - Path efficiency: How close to optimal path? (1.0 = perfect)
   - Backtracking: Unnecessary revisits indicate poor planning
   - Speed: Movement efficiency

2. SOCIAL NAVIGATION METRICS
   - Personal space: Violations indicate poor social awareness
   - Collisions: Direct impact events
   - Waiting: Appropriate response to blocked paths
   - Smoothness: Predictable, human-like movement

3. TASK METRICS
   - Completion rate: Shopping list success
   - Efficiency: Items collected per unit time
   - Order optimization: Smart collection sequencing

4. ROBUSTNESS METRICS
   - Stuck recovery: Ability to handle blocked situations
   - Adaptation: Response to dynamic events
   - Replanning: Frequency of path recalculation

USAGE IN RESEARCH:
-----------------
1. Compare agent performance across scenarios
2. Benchmark against human performance
3. Identify specific capability gaps
4. Track improvement over training

STATISTICAL ANALYSIS:
--------------------
Export to CSV for statistical processing:
- Mean/std for each metric across episodes
- Correlation analysis between metrics
- Performance comparison tests (t-test, ANOVA)

CITATION:
---------
When using these metrics, please cite:
- Navigation efficiency: Hui et al. (2009)
- Social navigation: Kruse et al. (2013)
- Retail analytics: Sorensen (2009)
"""
