"""
Performance Evaluator & Difficulty Adjustment Module
Calculates player efficiency and determines maze parameters
"""

import math
from dataclasses import dataclass, field
from typing import List
from datetime import datetime


@dataclass
class PerformanceLog:
    """Records a single maze attempt"""
    timestamp: str
    maze_size: tuple
    time_taken: float  # seconds
    errors: int  # wrong moves/wall hits
    difficulty_level: int
    efficiency_score: float
    

@dataclass
class PlayerProfile:
    """Tracks player performance across sessions"""
    player_id: str
    skill_score: float = 50.0  # 0-100 scale
    games_played: int = 0
    current_difficulty: int = 1  # 1-10 scale
    performance_history: List[PerformanceLog] = field(default_factory=list)
    
    # Adaptive parameters
    avg_solve_time: float = 60.0
    avg_errors: float = 5.0


class SkillEvaluator:
    """
    AI Skill Scoring Model
    - Calculates player efficiency based on time + errors
    - Adjusts difficulty dynamically
    """
    
    # Weights for scoring
    TIME_WEIGHT = 0.6
    ERROR_WEIGHT = 0.4
    
    # Difficulty boundaries
    MIN_DIFFICULTY = 1
    MAX_DIFFICULTY = 10
    
    # Expected baselines per difficulty level
    BASELINE_TIMES = {
        1: 30, 2: 45, 3: 60, 4: 80, 5: 100,
        6: 130, 7: 160, 8: 200, 9: 250, 10: 300
    }
    
    BASELINE_ERRORS = {
        1: 2, 2: 4, 3: 6, 4: 8, 5: 10,
        6: 13, 7: 16, 8: 20, 9: 25, 10: 30
    }
    
    def __init__(self):
        self.players: dict[str, PlayerProfile] = {}
    
    def get_or_create_player(self, player_id: str) -> PlayerProfile:
        """Get existing player or create new profile"""
        if player_id not in self.players:
            self.players[player_id] = PlayerProfile(player_id=player_id)
        return self.players[player_id]
    
    def calculate_efficiency(
        self, 
        time_taken: float, 
        errors: int, 
        difficulty: int
    ) -> float:
        """
        Calculate efficiency score (0-100)
        Higher score = better performance
        """
        baseline_time = self.BASELINE_TIMES.get(difficulty, 60)
        baseline_errors = self.BASELINE_ERRORS.get(difficulty, 5)
        
        # Time score: ratio of baseline to actual (capped)
        time_ratio = baseline_time / max(time_taken, 1)
        time_score = min(100, time_ratio * 100)
        
        # Error score: penalty for errors above baseline
        if errors <= baseline_errors:
            error_score = 100
        else:
            excess_errors = errors - baseline_errors
            error_score = max(0, 100 - (excess_errors * 10))
        
        # Weighted combination
        efficiency = (
            self.TIME_WEIGHT * time_score + 
            self.ERROR_WEIGHT * error_score
        )
        
        return round(efficiency, 2)
    
    def update_skill_score(
        self, 
        player: PlayerProfile, 
        efficiency: float
    ) -> float:
        """
        Update player's overall skill score using exponential moving average
        """
        alpha = 0.3  # Learning rate
        player.skill_score = (
            alpha * efficiency + 
            (1 - alpha) * player.skill_score
        )
        return player.skill_score
    
    def determine_difficulty_adjustment(
        self, 
        player: PlayerProfile, 
        efficiency: float
    ) -> int:
        """
        Decide whether to increase, decrease, or maintain difficulty
        Returns: -1 (decrease), 0 (maintain), +1 (increase)
        """
        # Check recent performance trend
        recent_games = player.performance_history[-5:]
        
        if len(recent_games) < 2:
            # Not enough data, use efficiency threshold
            if efficiency >= 75:
                return 1
            elif efficiency <= 40:
                return -1
            return 0
        
        # Calculate trend
        recent_scores = [g.efficiency_score for g in recent_games]
        avg_recent = sum(recent_scores) / len(recent_scores)
        
        # Consecutive success/failure detection
        consecutive_high = all(s >= 70 for s in recent_scores[-3:]) if len(recent_scores) >= 3 else False
        consecutive_low = all(s <= 45 for s in recent_scores[-3:]) if len(recent_scores) >= 3 else False
        
        if consecutive_high or (avg_recent >= 75 and efficiency >= 70):
            return 1
        elif consecutive_low or (avg_recent <= 40 and efficiency <= 45):
            return -1
        
        return 0
    
    def evaluate_performance(
        self, 
        player_id: str, 
        time_taken: float, 
        errors: int, 
        maze_size: tuple
    ) -> dict:
        """
        Main evaluation method - processes a completed maze
        Returns updated player stats and next difficulty
        """
        player = self.get_or_create_player(player_id)
        current_diff = player.current_difficulty
        
        # Calculate efficiency
        efficiency = self.calculate_efficiency(time_taken, errors, current_diff)
        
        # Update skill score
        new_skill = self.update_skill_score(player, efficiency)
        
        # Determine difficulty change
        adjustment = self.determine_difficulty_adjustment(player, efficiency)
        new_difficulty = max(
            self.MIN_DIFFICULTY,
            min(self.MAX_DIFFICULTY, current_diff + adjustment)
        )
        
        # Log performance
        log = PerformanceLog(
            timestamp=datetime.now().isoformat(),
            maze_size=maze_size,
            time_taken=time_taken,
            errors=errors,
            difficulty_level=current_diff,
            efficiency_score=efficiency
        )
        player.performance_history.append(log)
        
        # Update player profile
        player.games_played += 1
        player.current_difficulty = new_difficulty
        
        # Update running averages
        player.avg_solve_time = (
            0.2 * time_taken + 0.8 * player.avg_solve_time
        )
        player.avg_errors = (
            0.2 * errors + 0.8 * player.avg_errors
        )
        
        return {
            "efficiency_score": efficiency,
            "skill_score": round(new_skill, 2),
            "previous_difficulty": current_diff,
            "new_difficulty": new_difficulty,
            "adjustment": adjustment,
            "games_played": player.games_played,
            "feedback": self._generate_feedback(efficiency, adjustment)
        }
    
    def _generate_feedback(self, efficiency: float, adjustment: int) -> str:
        """Generate human-readable feedback"""
        if efficiency >= 85:
            perf = "Excellent performance!"
        elif efficiency >= 70:
            perf = "Great job!"
        elif efficiency >= 50:
            perf = "Good effort!"
        else:
            perf = "Keep practicing!"
        
        if adjustment > 0:
            diff_msg = "Increasing difficulty for next maze."
        elif adjustment < 0:
            diff_msg = "Reducing difficulty to match your pace."
        else:
            diff_msg = "Maintaining current difficulty."
        
        return f"{perf} {diff_msg}"
    
    def get_player_stats(self, player_id: str) -> dict:
        """Get comprehensive player statistics"""
        player = self.get_or_create_player(player_id)
        
        history = player.performance_history
        
        return {
            "player_id": player_id,
            "skill_score": round(player.skill_score, 2),
            "current_difficulty": player.current_difficulty,
            "games_played": player.games_played,
            "avg_solve_time": round(player.avg_solve_time, 2),
            "avg_errors": round(player.avg_errors, 2),
            "recent_history": [
                {
                    "timestamp": log.timestamp,
                    "difficulty": log.difficulty_level,
                    "efficiency": log.efficiency_score,
                    "time": log.time_taken,
                    "errors": log.errors
                }
                for log in history[-10:]
            ]
        }
