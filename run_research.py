#!/usr/bin/env python3
"""
Research Mode Launcher
======================

Entry point for running the grocery shopping AI testing environment
in research mode with full metrics and educational overlays.

Usage:
    python run_research.py                    # Default benchmark scenario
    python run_research.py --scenario nav_basic
    python run_research.py --scenario social_crowded --seed 123
    python run_research.py --list-scenarios

Available scenarios:
    Navigation: nav_basic, nav_multi_item, nav_obstacles, nav_complex
    Social: social_sparse, social_moderate, social_crowded, social_mixed
    Task: task_quick, task_full, task_budget, task_substitution
    Robustness: robust_events, robust_chaos, robust_stuck
    Comprehensive: comp_realistic, comp_stress, comp_benchmark
"""

import argparse
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def list_scenarios():
    """Print all available scenarios."""
    from src.scenarios.research_scenarios import SCENARIOS, ScenarioType

    print("\n" + "=" * 60)
    print("AVAILABLE RESEARCH SCENARIOS")
    print("=" * 60)

    categories = {
        "Navigation": [],
        "Social": [],
        "Task": [],
        "Robustness": [],
        "Comprehensive": [],
    }

    for scenario_type, config in SCENARIOS.items():
        name = scenario_type.value
        if name.startswith("nav_"):
            categories["Navigation"].append((name, config))
        elif name.startswith("social_"):
            categories["Social"].append((name, config))
        elif name.startswith("task_"):
            categories["Task"].append((name, config))
        elif name.startswith("robust_"):
            categories["Robustness"].append((name, config))
        else:
            categories["Comprehensive"].append((name, config))

    for category, scenarios in categories.items():
        if scenarios:
            print(f"\n{category.upper()}:")
            print("-" * 40)
            for name, config in scenarios:
                print(f"  {name}")
                print(f"    {config.name}")
                print(f"    Difficulty: {config.difficulty.name}")
                print(f"    Tests: {config.research_question}")
                print()


def run_research_game(scenario: str, seed: int, events: str, overlay: bool):
    """Run the research game with specified configuration."""
    from src.research_game import ResearchGame, ResearchConfig

    config = ResearchConfig(
        scenario=scenario,
        enable_metrics=True,
        show_educational_overlay=overlay,
        seed=seed,
        event_scenario=events,
    )

    print("\n" + "=" * 60)
    print("GROCERY SHOPPING AI RESEARCH ENVIRONMENT")
    print("=" * 60)
    print(f"Scenario: {scenario}")
    print(f"Random Seed: {seed}")
    print(f"Event Scenario: {events}")
    print(f"Educational Overlay: {overlay}")
    print("=" * 60)
    print("\nControls:")
    print("  WASD/Arrows - Move player")
    print("  Z - Toggle zone overlays")
    print("  N - Toggle NPC info")
    print("  M - Toggle metrics panel")
    print("  R - Restart scenario")
    print("  ESC - Exit")
    print("\n" + "=" * 60)

    game = ResearchGame(config)
    game.run()


def main():
    parser = argparse.ArgumentParser(
        description="Grocery Shopping AI Research Environment",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        "--scenario", "-s",
        default="comp_benchmark",
        help="Scenario to run (default: comp_benchmark)"
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility (default: 42)"
    )

    parser.add_argument(
        "--events", "-e",
        choices=["calm", "normal", "chaotic"],
        default="normal",
        help="Event frequency scenario (default: normal)"
    )

    parser.add_argument(
        "--no-overlay",
        action="store_true",
        help="Disable educational overlay"
    )

    parser.add_argument(
        "--list-scenarios", "-l",
        action="store_true",
        help="List all available scenarios"
    )

    args = parser.parse_args()

    if args.list_scenarios:
        list_scenarios()
        return

    try:
        run_research_game(
            scenario=args.scenario,
            seed=args.seed,
            events=args.events,
            overlay=not args.no_overlay
        )
    except KeyboardInterrupt:
        print("\nResearch session ended.")
    except Exception as e:
        print(f"\nError: {e}")
        print("\nRun with --list-scenarios to see available options.")
        sys.exit(1)


if __name__ == "__main__":
    main()
