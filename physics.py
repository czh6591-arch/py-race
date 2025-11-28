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

#Physics module for dynamic driving physics

import pygame
from pygame.locals import *
import math
import maps

# Ground friction types
GROUND_TYPES = {
    'asphalt': {'friction': 0.95, 'steering': 1.60, 'max_speed': 11.5, 'acceleration': 0.095},
    'ice': {'friction': 0.85, 'steering': 2.0, 'max_speed': 13.0, 'acceleration': 0.07, 'drift_time': 0.0},
    'mud': {'friction': 0.75, 'steering': 1.2, 'max_speed': 9.0, 'acceleration': 0.06}
}

# Default ground type
DEFAULT_GROUND = 'asphalt'

# Car physics class
class CarPhysics:
    def __init__(self, car):
        self.car = car
        self.ground_type = DEFAULT_GROUND
        self.previous_ground = DEFAULT_GROUND
        self.drift_start_time = 0.0
        self.is_drifting = False
        self.is_out_of_control = False
        self.out_of_control_time = 0.0
        self.last_time = pygame.time.get_ticks()

    def update(self):
        current_time = pygame.time.get_ticks()
        dt = (current_time - self.last_time) / 1000.0
        self.last_time = current_time

        # Update ground type based on current position
        self.update_ground_type()

        # Apply ground friction
        self.apply_friction(dt)

        # Update drift state
        self.update_drift_state(dt)

        # Update out of control state
        self.update_out_of_control_state(dt)

    def update_ground_type(self):
        # Get current position
        x = int(self.car.x + pygame.display.Info().current_w / 2)
        y = int(self.car.y + pygame.display.Info().current_h / 2)

        # Get tile coordinates
        tile_x = x // 1000
        tile_y = y // 1000

        # Get ground type from maps module
        self.ground_type = maps.get_ground_type(tile_x, tile_y)

    def set_ground_type(self, ground_type):
        if ground_type in GROUND_TYPES:
            self.ground_type = ground_type

    def apply_friction(self, dt):
        # Get ground properties
        ground = GROUND_TYPES[self.ground_type]

        # Apply friction to speed
        self.car.speed *= ground['friction']

        # Update car properties based on ground type
        self.car.maxspeed = ground['max_speed']
        self.car.acceleration = ground['acceleration']
        self.car.steering = ground['steering']

    def update_drift_state(self, dt):
        # Check if car is drifting (steering while moving)
        if abs(self.car.speed) > 0.1 and (self.car.steerleft or self.car.steerright):
            # On ice, accumulate drift time
            if self.ground_type == 'ice':
                if not self.is_drifting:
                    self.drift_start_time = pygame.time.get_ticks()
                    self.is_drifting = True
                else:
                    drift_duration = (pygame.time.get_ticks() - self.drift_start_time) / 1000.0
                    if drift_duration >= 2.0:
                        self.is_out_of_control = True
                        self.out_of_control_time = pygame.time.get_ticks()
        else:
            self.is_drifting = False

    def update_out_of_control_state(self, dt):
        # Check if car is out of control
        if self.is_out_of_control:
            out_of_control_duration = (pygame.time.get_ticks() - self.out_of_control_time) / 1000.0
            if out_of_control_duration >= 1.0:
                self.is_out_of_control = False
            else:
                # Random steering while out of control
                self.car.dir += (pygame.time.get_ticks() % 3) - 1
                if self.car.dir > 360:
                    self.car.dir = 0
                elif self.car.dir < 0:
                    self.car.dir = 360

    def get_ground_type(self):
        return self.ground_type

    def is_out_of_control(self):
        return self.is_out_of_control
