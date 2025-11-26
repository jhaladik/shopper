class ScoringSystem:
    """Calculates scores based on configurable criteria."""

    def __init__(self):
        # Weight factors (can be adjusted per level)
        self.time_weight = 1.0       # Points per second (lower is better)
        self.distance_weight = 0.1   # Points per pixel traveled
        self.items_weight = 100.0    # Points per item collected
        self.bonus_first = 500.0     # Bonus for finishing first

    def configure(self, time_weight: float = 1.0, distance_weight: float = 0.1,
                  items_weight: float = 100.0, bonus_first: float = 500.0):
        """Configure scoring weights."""
        self.time_weight = time_weight
        self.distance_weight = distance_weight
        self.items_weight = items_weight
        self.bonus_first = bonus_first

    def calculate_score(self, time_elapsed: float, distance_traveled: float,
                        items_collected: int, finished_first: bool,
                        completed: bool) -> dict:
        """Calculate final score."""
        # Base score from items
        item_score = items_collected * self.items_weight

        # Time penalty (more time = lower score)
        time_penalty = time_elapsed * self.time_weight

        # Distance penalty (more distance = lower score)
        distance_penalty = distance_traveled * self.distance_weight

        # First place bonus
        first_bonus = self.bonus_first if finished_first else 0

        # Completion bonus
        completion_bonus = 1000 if completed else 0

        # Total score
        total = max(0, item_score + first_bonus + completion_bonus - time_penalty - distance_penalty)

        return {
            'total': int(total),
            'item_score': int(item_score),
            'time_penalty': int(time_penalty),
            'distance_penalty': int(distance_penalty),
            'first_bonus': int(first_bonus),
            'completion_bonus': int(completion_bonus),
            'time_elapsed': round(time_elapsed, 1),
            'distance_traveled': int(distance_traveled),
            'items_collected': items_collected,
            'completed': completed,
        }

    def compare_scores(self, player_score: dict, ai_score: dict) -> str:
        """Compare two scores and return winner."""
        if player_score['completed'] and not ai_score['completed']:
            return 'player'
        if ai_score['completed'] and not player_score['completed']:
            return 'ai'
        if player_score['total'] > ai_score['total']:
            return 'player'
        if ai_score['total'] > player_score['total']:
            return 'ai'
        return 'tie'
