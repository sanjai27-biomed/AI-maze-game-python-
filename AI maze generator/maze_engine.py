"""
Maze Generator Engine
Creates mazes with complexity based on difficulty level
"""

import random
from typing import List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class MazeConfig:
    """Configuration for maze generation"""
    width: int
    height: int
    branching_factor: float  # 0.0 to 1.0
    dead_end_ratio: float  # 0.0 to 1.0
    loop_probability: float  # 0.0 to 1.0


class MazeGenerator:
    """
    Generates mazes with adjustable complexity
    Uses recursive backtracking with modifications for difficulty
    """
    
    # Difficulty to maze parameters mapping
    DIFFICULTY_PARAMS = {
        1:  {"size": (11, 11),  "branching": 0.2, "dead_ends": 0.1, "loops": 0.3},
        2:  {"size": (13, 13),  "branching": 0.25, "dead_ends": 0.15, "loops": 0.25},
        3:  {"size": (15, 15),  "branching": 0.3, "dead_ends": 0.2, "loops": 0.2},
        4:  {"size": (17, 17),  "branching": 0.35, "dead_ends": 0.25, "loops": 0.15},
        5:  {"size": (19, 19),  "branching": 0.4, "dead_ends": 0.3, "loops": 0.12},
        6:  {"size": (21, 21),  "branching": 0.45, "dead_ends": 0.35, "loops": 0.1},
        7:  {"size": (25, 25),  "branching": 0.5, "dead_ends": 0.4, "loops": 0.08},
        8:  {"size": (29, 29),  "branching": 0.55, "dead_ends": 0.45, "loops": 0.05},
        9:  {"size": (33, 33),  "branching": 0.6, "dead_ends": 0.5, "loops": 0.03},
        10: {"size": (37, 37),  "branching": 0.65, "dead_ends": 0.55, "loops": 0.01},
    }
    
    # Direction vectors: (dy, dx)
    DIRECTIONS = [(0, 2), (2, 0), (0, -2), (-2, 0)]
    
    def __init__(self):
        self.maze: List[List[int]] = []
        self.width = 0
        self.height = 0
        self.start: Tuple[int, int] = (0, 0)
        self.end: Tuple[int, int] = (0, 0)
    
    def get_config_for_difficulty(self, difficulty: int) -> MazeConfig:
        """Get maze configuration based on difficulty level"""
        params = self.DIFFICULTY_PARAMS.get(
            difficulty, 
            self.DIFFICULTY_PARAMS[5]
        )
        
        return MazeConfig(
            width=params["size"][0],
            height=params["size"][1],
            branching_factor=params["branching"],
            dead_end_ratio=params["dead_ends"],
            loop_probability=params["loops"]
        )
    
    def generate(self, difficulty: int) -> dict:
        """
        Generate a maze for the given difficulty level
        Returns maze data including grid, start, end positions
        """
        config = self.get_config_for_difficulty(difficulty)
        
        self.width = config.width
        self.height = config.height
        
        # Initialize maze with walls (1 = wall, 0 = path)
        self.maze = [[1 for _ in range(self.width)] for _ in range(self.height)]
        
        # Generate maze using recursive backtracking
        self._carve_maze(1, 1, config)
        
        # Add loops based on difficulty (easier = more loops/shortcuts)
        self._add_loops(config.loop_probability)
        
        # Set start and end positions
        self.start = (1, 1)
        self.end = (self.height - 2, self.width - 2)
        
        # Ensure start and end are paths
        self.maze[self.start[0]][self.start[1]] = 0
        self.maze[self.end[0]][self.end[1]] = 0
        
        # Calculate solution path length
        solution_length = self._find_solution_length()
        
        return {
            "maze": self.maze,
            "width": self.width,
            "height": self.height,
            "start": self.start,
            "end": self.end,
            "difficulty": difficulty,
            "solution_length": solution_length,
            "config": {
                "branching": config.branching_factor,
                "dead_ends": config.dead_end_ratio,
                "loops": config.loop_probability
            }
        }
    
    def _carve_maze(self, row: int, col: int, config: MazeConfig):
        """Recursive backtracking maze generation"""
        self.maze[row][col] = 0
        
        # Randomize directions
        directions = self.DIRECTIONS.copy()
        random.shuffle(directions)
        
        # Apply branching factor - higher means more random order
        if random.random() > config.branching_factor:
            # Sort to prefer certain directions (creates longer corridors)
            directions.sort(key=lambda d: abs(d[0]) + abs(d[1]))
        
        for dy, dx in directions:
            new_row, new_col = row + dy, col + dx
            
            # Check bounds
            if (1 <= new_row < self.height - 1 and 
                1 <= new_col < self.width - 1 and 
                self.maze[new_row][new_col] == 1):
                
                # Carve passage
                self.maze[row + dy // 2][col + dx // 2] = 0
                self._carve_maze(new_row, new_col, config)
    
    def _add_loops(self, loop_probability: float):
        """Add loops to reduce dead ends (easier navigation)"""
        for row in range(2, self.height - 2):
            for col in range(2, self.width - 2):
                if self.maze[row][col] == 1:
                    # Check if this wall separates two path cells
                    if random.random() < loop_probability:
                        neighbors = self._count_path_neighbors(row, col)
                        if neighbors >= 2:
                            self.maze[row][col] = 0
    
    def _count_path_neighbors(self, row: int, col: int) -> int:
        """Count adjacent path cells"""
        count = 0
        for dy, dx in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            nr, nc = row + dy, col + dx
            if 0 <= nr < self.height and 0 <= nc < self.width:
                if self.maze[nr][nc] == 0:
                    count += 1
        return count
    
    def _find_solution_length(self) -> int:
        """BFS to find shortest path length"""
        from collections import deque
        
        queue = deque([(self.start[0], self.start[1], 0)])
        visited = {self.start}
        
        while queue:
            row, col, dist = queue.popleft()
            
            if (row, col) == self.end:
                return dist
            
            for dy, dx in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nr, nc = row + dy, col + dx
                if (0 <= nr < self.height and 
                    0 <= nc < self.width and 
                    self.maze[nr][nc] == 0 and 
                    (nr, nc) not in visited):
                    visited.add((nr, nc))
                    queue.append((nr, nc, dist + 1))
        
        return -1  # No solution found
    
    def get_hint(self, player_pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        """Get next step hint using BFS"""
        from collections import deque
        
        queue = deque([(player_pos[0], player_pos[1], [player_pos])])
        visited = {player_pos}
        
        while queue:
            row, col, path = queue.popleft()
            
            if (row, col) == self.end:
                if len(path) > 1:
                    return path[1]  # Next step
                return None
            
            for dy, dx in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                nr, nc = row + dy, col + dx
                if (0 <= nr < self.height and 
                    0 <= nc < self.width and 
                    self.maze[nr][nc] == 0 and 
                    (nr, nc) not in visited):
                    visited.add((nr, nc))
                    queue.append((nr, nc, path + [(nr, nc)]))
        
        return None
