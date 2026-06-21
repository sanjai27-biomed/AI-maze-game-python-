"""
Main Flask Application
Web server for the AI Maze Game
"""

from flask import Flask, render_template, jsonify, request, session
import uuid
import time

from maze_engine import MazeGenerator
from skill_evaluator import SkillEvaluator

app = Flask(__name__)
app.secret_key = 'maze-game-secret-key-change-in-production'

# Initialize game components
maze_generator = MazeGenerator()
skill_evaluator = SkillEvaluator()

# Store active game states
active_games: dict = {}


@app.route('/')
def index():
    """Serve the main game page"""
    return render_template('index.html')


@app.route('/api/new-game', methods=['POST'])
def new_game():
    """Start a new game for a player"""
    # Get or create player ID
    player_id = session.get('player_id')
    if not player_id:
        player_id = str(uuid.uuid4())
        session['player_id'] = player_id
    
    # Get player's current difficulty
    player = skill_evaluator.get_or_create_player(player_id)
    difficulty = player.current_difficulty
    
    # Generate maze
    maze_data = maze_generator.generate(difficulty)
    
    # Create game session
    game_id = str(uuid.uuid4())
    active_games[game_id] = {
        "player_id": player_id,
        "maze_data": maze_data,
        "start_time": time.time(),
        "errors": 0,
        "moves": 0,
        "player_position": list(maze_data["start"])
    }
    
    return jsonify({
        "game_id": game_id,
        "maze": maze_data["maze"],
        "width": maze_data["width"],
        "height": maze_data["height"],
        "start": maze_data["start"],
        "end": maze_data["end"],
        "difficulty": difficulty,
        "player_stats": skill_evaluator.get_player_stats(player_id)
    })


@app.route('/api/move', methods=['POST'])
def make_move():
    """Process a player move"""
    data = request.json
    game_id = data.get('game_id')
    direction = data.get('direction')  # 'up', 'down', 'left', 'right'
    
    if game_id not in active_games:
        return jsonify({"error": "Game not found"}), 404
    
    game = active_games[game_id]
    maze = game["maze_data"]["maze"]
    pos = game["player_position"]
    
    # Direction mapping
    directions = {
        'up': (-1, 0),
        'down': (1, 0),
        'left': (0, -1),
        'right': (0, 1)
    }
    
    if direction not in directions:
        return jsonify({"error": "Invalid direction"}), 400
    
    dy, dx = directions[direction]
    new_row, new_col = pos[0] + dy, pos[1] + dx
    
    # Check if valid move
    height = game["maze_data"]["height"]
    width = game["maze_data"]["width"]
    
    valid_move = False
    hit_wall = False
    
    if 0 <= new_row < height and 0 <= new_col < width:
        if maze[new_row][new_col] == 0:  # Path
            game["player_position"] = [new_row, new_col]
            game["moves"] += 1
            valid_move = True
        else:
            game["errors"] += 1
            hit_wall = True
    else:
        game["errors"] += 1
        hit_wall = True
    
    # Check win condition
    end = game["maze_data"]["end"]
    won = game["player_position"] == list(end)
    
    response = {
        "valid_move": valid_move,
        "hit_wall": hit_wall,
        "position": game["player_position"],
        "moves": game["moves"],
        "errors": game["errors"],
        "won": won
    }
    
    return jsonify(response)


@app.route('/api/complete', methods=['POST'])
def complete_game():
    """Complete a game and evaluate performance"""
    data = request.json
    game_id = data.get('game_id')
    
    if game_id not in active_games:
        return jsonify({"error": "Game not found"}), 404
    
    game = active_games[game_id]
    
    # Calculate time taken
    time_taken = time.time() - game["start_time"]
    
    # Evaluate performance
    result = skill_evaluator.evaluate_performance(
        player_id=game["player_id"],
        time_taken=time_taken,
        errors=game["errors"],
        maze_size=(game["maze_data"]["width"], game["maze_data"]["height"])
    )
    
    # Clean up game
    del active_games[game_id]
    
    return jsonify({
        "time_taken": round(time_taken, 2),
        "errors": game["errors"],
        "moves": game["moves"],
        **result
    })


@app.route('/api/hint', methods=['POST'])
def get_hint():
    """Get a hint for the current position"""
    data = request.json
    game_id = data.get('game_id')
    
    if game_id not in active_games:
        return jsonify({"error": "Game not found"}), 404
    
    game = active_games[game_id]
    pos = tuple(game["player_position"])
    
    # Using hint counts as an error (small penalty)
    game["errors"] += 0.5
    
    # Get hint from maze generator
    maze_generator.maze = game["maze_data"]["maze"]
    maze_generator.height = game["maze_data"]["height"]
    maze_generator.width = game["maze_data"]["width"]
    maze_generator.end = game["maze_data"]["end"]
    
    hint = maze_generator.get_hint(pos)
    
    return jsonify({
        "hint": hint,
        "current_position": game["player_position"]
    })


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get player statistics"""
    player_id = session.get('player_id')
    if not player_id:
        return jsonify({"error": "No player session"}), 404
    
    return jsonify(skill_evaluator.get_player_stats(player_id))


@app.route('/api/performance-log', methods=['GET'])
def get_performance_log():
    """Get detailed performance log for the player"""
    player_id = session.get('player_id')
    if not player_id:
        return jsonify({"error": "No player session"}), 404
    
    stats = skill_evaluator.get_player_stats(player_id)
    
    return jsonify({
        "player_id": player_id,
        "summary": {
            "total_games": stats["games_played"],
            "current_skill": stats["skill_score"],
            "current_difficulty": stats["current_difficulty"],
            "average_time": stats["avg_solve_time"],
            "average_errors": stats["avg_errors"]
        },
        "history": stats["recent_history"],
        "difficulty_progression": [
            h["difficulty"] for h in stats["recent_history"]
        ]
    })


if __name__ == '__main__':
    app.run(debug=True, port=5000)
