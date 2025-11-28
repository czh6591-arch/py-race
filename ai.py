#The MIT License (MIT)

#Copyright (c) 2012 Robin Duda, (chilimannen)
#Copyright (c) 2023 Your Name

#Permission is hereby granted, free of charge, to any person obtaining a copy
#of this software and associated documentation files (the "Software"), to deal
#in the Software without restriction, including without limitation the rights
#to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#copies of the Software, and to permit persons to whom the Software is
#furnished to do so, subject to the following conditions:

#The above copyright notice and this permission notice shall be included in
#all copies or substantial portions of the Software.

#THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
#THE SOFTWARE.

#AI module for AI-controlled cars

import pygame
from pygame.locals import *
import math
import random
import maps

# AI driving styles
AI_STYLES = {
    'aggressive': {'speed_multiplier': 1.2, 'steering_multiplier': 1.1, 'brake_threshold': 0.3},
    'defensive': {'speed_multiplier': 0.9, 'steering_multiplier': 0.9, 'brake_threshold': 0.5},
    'adaptive': {'speed_multiplier': 1.0, 'steering_multiplier': 1.0, 'brake_threshold': 0.4}
}

# AI car class
class AICar(pygame.sprite.Sprite):
    def __init__(self, style='aggressive'):
        pygame.sprite.Sprite.__init__(self)
        self.style = style
        self.settings = AI_STYLES[self.style]
        
        # Car properties
        self.image = pygame.Surface((50, 30))
        self.image.fill((255, 0, 0))  # Red color for AI cars
        self.rect = self.image.get_rect()
        self.x = 0
        self.y = 0
        self.dir = 0
        self.speed = 0
        self.max_speed = 10.0 * self.settings['speed_multiplier']
        self.acceleration = 0.1 * self.settings['speed_multiplier']
        self.deceleration = 0.15 * self.settings['speed_multiplier']
        self.steering = 2.0 * self.settings['steering_multiplier']
        
        # AI properties
        self.path = []
        self.path_index = 0
        self.path_update_time = pygame.time.get_ticks()
        self.path_update_interval = 3000  # 3 seconds
        self.blocked = False
        self.blocked_time = 0
        self.last_position = (0, 0)
        self.stuck_time = 0
        
        # Player interaction
        self.passed_player_count = 0
        self.last_player_position = (0, 0)
        self.player_distance = float('inf')
        
        # Find a valid spawn position
        self.find_spawn()

    def find_spawn(self):
        # Find a valid road tile to spawn
        while True:
            x = random.randint(0, 9)
            y = random.randint(0, 9)
            if maps.map_1[y][x] != maps.null:
                self.x = x * 1000 + 500
                self.y = y * 1000 + 500
                break

    def update(self, player_x, player_y):
        # Update AI logic
        self.update_ai(player_x, player_y)
        
        # Update car position
        self.update_position()

    def update_ai(self, player_x, player_y):
        # Update player position and distance
        self.last_player_position = (player_x, player_y)
        self.player_distance = math.hypot(self.x - player_x, self.y - player_y)
        
        # Check if player passed this car
        if self.check_player_passed():
            self.passed_player_count += 1
            
            # Adjust AI behavior if passed twice
            if self.passed_player_count >= 2:
                self.settings['speed_multiplier'] *= 1.1
                self.settings['steering_multiplier'] *= 1.05
                self.max_speed = 10.0 * self.settings['speed_multiplier']
                self.acceleration = 0.1 * self.settings['speed_multiplier']
                self.deceleration = 0.15 * self.settings['speed_multiplier']
                self.steering = 2.0 * self.settings['steering_multiplier']
                self.passed_player_count = 0
        
        # Update path every 3 seconds
        if pygame.time.get_ticks() - self.path_update_time > self.path_update_interval:
            self.generate_path(player_x, player_y)
            self.path_update_time = pygame.time.get_ticks()
        
        # Follow the generated path
        if self.path:
            self.follow_path()
        
        # Check if car is stuck
        if self.is_stuck():
            self.handle_stuck()
        
        # Adaptive AI logic
        if self.style == 'adaptive':
            # Adjust speed and steering based on player distance
            if self.player_distance < 500:
                # Player is close, increase speed and steering
                self.settings['speed_multiplier'] = min(1.3, self.settings['speed_multiplier'] + 0.01)
                self.settings['steering_multiplier'] = min(1.2, self.settings['steering_multiplier'] + 0.005)
            else:
                # Player is far, decrease speed and steering to save resources
                self.settings['speed_multiplier'] = max(0.8, self.settings['speed_multiplier'] - 0.01)
                self.settings['steering_multiplier'] = max(0.8, self.settings['steering_multiplier'] - 0.005)
            
            # Update car properties based on new settings
            self.max_speed = 10.0 * self.settings['speed_multiplier']
            self.acceleration = 0.1 * self.settings['speed_multiplier']
            self.deceleration = 0.15 * self.settings['speed_multiplier']
            self.steering = 2.0 * self.settings['steering_multiplier']

    def check_player_passed(self):
        # Check if player has passed this car
        # Calculate player position relative to AI car
        dx = self.last_player_position[0] - self.x
        dy = self.last_player_position[1] - self.y
        
        # Calculate angle between AI car direction and player position
        ai_dir_rad = math.radians(90 - self.dir)
        player_angle = math.atan2(dy, dx)
        
        # Calculate angle difference
        angle_diff = abs(player_angle - ai_dir_rad)
        if angle_diff > math.pi:
            angle_diff = 2 * math.pi - angle_diff
        
        # If player is in front of AI car and angle is within 90 degrees, consider passed
        if angle_diff < math.pi / 2:
            # Calculate distance to player
            distance = math.hypot(dx, dy)
            if distance < 100:  # Player is close enough
                return True
        
        return False

    def generate_path(self, target_x, target_y):
        # Generate a path using A* algorithm
        # Convert coordinates to tile indices
        start_tile = (int(self.x // 1000), int(self.y // 1000))
        target_tile = (int(target_x // 1000), int(target_y // 1000))
        
        # Check if start or target is out of bounds
        if not (0 <= start_tile[0] < 10 and 0 <= start_tile[1] < 10):
            return
        if not (0 <= target_tile[0] < 10 and 0 <= target_tile[1] < 10):
            return
        
        # Check if start or target is not a road tile
        if maps.map_1[start_tile[1]][start_tile[0]] == maps.null:
            return
        if maps.map_1[target_tile[1]][target_tile[0]] == maps.null:
            return
        
        # A* algorithm implementation
        open_set = []
        closed_set = set()
        
        # Create start node
        start_node = {
            'position': start_tile,
            'parent': None,
            'g': 0,
            'h': math.hypot(start_tile[0] - target_tile[0], start_tile[1] - target_tile[1]),
            'f': 0
        }
        start_node['f'] = start_node['g'] + start_node['h']
        open_set.append(start_node)
        
        while open_set:
            # Find node with lowest f value
            current_node = min(open_set, key=lambda node: node['f'])
            
            # Check if we reached the target
            if current_node['position'] == target_tile:
                # Reconstruct path
                path = []
                while current_node:
                    # Convert tile to world coordinates
                    world_x = current_node['position'][0] * 1000 + 500
                    world_y = current_node['position'][1] * 1000 + 500
                    path.append((world_x, world_y))
                    current_node = current_node['parent']
                
                # Reverse path to get from start to target
                self.path = path[::-1]
                return
            
            # Remove current node from open set
            open_set.remove(current_node)
            closed_set.add(current_node['position'])
            
            # Generate neighbors
            neighbors = []
            directions = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
            
            for dx, dy in directions:
                neighbor_x = current_node['position'][0] + dx
                neighbor_y = current_node['position'][1] + dy
                
                # Check if neighbor is within bounds
                if 0 <= neighbor_x < 10 and 0 <= neighbor_y < 10:
                    # Check if neighbor is a road tile
                    if maps.map_1[neighbor_y][neighbor_x] != maps.null:
                        neighbors.append((neighbor_x, neighbor_y))
            
            # Process neighbors
            for neighbor in neighbors:
                if neighbor in closed_set:
                    continue
                
                # Calculate g value
                g = current_node['g'] + math.hypot(neighbor[0] - current_node['position'][0], neighbor[1] - current_node['position'][1])
                
                # Find neighbor in open set
                neighbor_node = next((n for n in open_set if n['position'] == neighbor), None)
                
                if not neighbor_node or g < neighbor_node['g']:
                    # Create or update neighbor node
                    if not neighbor_node:
                        neighbor_node = {
                            'position': neighbor,
                            'parent': None,
                            'g': 0,
                            'h': 0,
                            'f': 0
                        }
                        open_set.append(neighbor_node)
                    
                    neighbor_node['parent'] = current_node
                    neighbor_node['g'] = g
                    neighbor_node['h'] = math.hypot(neighbor[0] - target_tile[0], neighbor[1] - target_tile[1])
                    neighbor_node['f'] = neighbor_node['g'] + neighbor_node['h']
        
        # If no path found, generate a random path
        self.path = []
        current_x, current_y = self.x, self.y
        
        for _ in range(5):  # Generate 5 waypoints
            # Randomly choose a direction
            dx = random.choice([-1000, 0, 1000])
            dy = random.choice([-1000, 0, 1000])
            
            # Ensure we stay within map bounds
            new_x = max(0, min(9000, current_x + dx))
            new_y = max(0, min(9000, current_y + dy))
            
            # Ensure we stay on road tiles
            tile_x = new_x // 1000
            tile_y = new_y // 1000
            if maps.map_1[tile_y][tile_x] == maps.null:
                continue
            
            self.path.append((new_x, new_y))
            current_x, current_y = new_x, new_y
        
        # Add target (player position) as final waypoint
        self.path.append((target_x, target_y))

    def follow_path(self):
        # Follow the generated path
        if self.path_index >= len(self.path):
            return
        
        target_x, target_y = self.path[self.path_index]
        
        # Calculate direction to target
        dx = target_x - self.x
        dy = target_y - self.y
        distance = math.hypot(dx, dy)
        
        if distance < 100:  # Close enough to target
            self.path_index += 1
            return
        
        # Calculate angle to target
        angle = math.degrees(math.atan2(dy, dx))
        angle = (angle + 360) % 360
        
        # Adjust direction towards target
        angle_diff = (angle - self.dir + 360) % 360
        if angle_diff > 180:
            angle_diff -= 360
        
        self.dir += angle_diff * 0.05  # Smooth steering
        self.dir = self.dir % 360
        
        # Accelerate towards target
        if self.speed < self.max_speed:
            self.speed += self.acceleration
        
        # Brake if target is too close
        if distance < 500 and self.speed > 0:
            self.speed -= self.deceleration
        
        # Avoid walls
        self.avoid_walls()

    def avoid_walls(self):
        # Check if car is about to hit a wall
        # Convert car position to tile indices
        tile_x = int(self.x // 1000)
        tile_y = int(self.y // 1000)
        
        # Check adjacent tiles for walls
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        
        for dx, dy in directions:
            neighbor_x = tile_x + dx
            neighbor_y = tile_y + dy
            
            # Check if neighbor is within bounds
            if 0 <= neighbor_x < 10 and 0 <= neighbor_y < 10:
                # Check if neighbor is a wall
                if maps.map_1[neighbor_y][neighbor_x] == maps.null:
                    # Calculate distance to wall
                    wall_x = neighbor_x * 1000 + 500
                    wall_y = neighbor_y * 1000 + 500
                    distance = math.hypot(self.x - wall_x, self.y - wall_y)
                    
                    if distance < 200:  # Close to wall
                        # Steer away from wall
                        if dx > 0:  # Wall to the right
                            self.dir += 2
                        elif dx < 0:  # Wall to the left
                            self.dir -= 2
                        elif dy > 0:  # Wall below
                            self.dir += 2
                        elif dy < 0:  # Wall above
                            self.dir -= 2
                        
                        # Reduce speed
                        self.speed *= 0.5

    def is_stuck(self):
        # Check if car is stuck (not moving)
        current_position = (int(self.x), int(self.y))
        if current_position == self.last_position:
            self.stuck_time += 1
            if self.stuck_time > 60:  # Stuck for 1 second (60 frames)
                return True
        else:
            self.stuck_time = 0
            self.last_position = current_position
        
        return False

    def handle_stuck(self):
        # Handle stuck car by reversing and changing direction
        self.speed = -self.max_speed * 0.5
        self.dir += random.choice([-45, 45])  # Change direction by 45 degrees
        self.dir = self.dir % 360
        self.stuck_time = 0

    def update_position(self):
        # Update car position based on speed and direction
        rad = math.radians(90 - self.dir)
        self.x += self.speed * math.cos(rad)
        self.y -= self.speed * math.sin(rad)
        
        # Update rect position
        self.rect.center = (self.x, self.y)
        
        # Get ground type
        tile_x = int(self.x // 1000)
        tile_y = int(self.y // 1000)
        ground_type = maps.get_ground_type(tile_x, tile_y)
        
        # Apply ground type effects
        if ground_type == 'asphalt':
            self.speed *= 0.95  # Normal friction
        elif ground_type == 'ice':
            self.speed *= 0.99  # Low friction
        elif ground_type == 'mud':
            self.speed *= 0.90  # High friction

    def draw(self, screen, cam_x, cam_y):
        # Draw the AI car
        rotated_image = pygame.transform.rotate(self.image, self.dir)
        rotated_rect = rotated_image.get_rect(center=self.rect.center)
        screen.blit(rotated_image, (rotated_rect.x - cam_x, rotated_rect.y - cam_y))
