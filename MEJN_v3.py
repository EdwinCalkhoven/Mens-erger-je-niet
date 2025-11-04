# mens_erger_je_niet.py
import pygame
import random
import sys
import math
import os

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Constants
WINDOW_SIZE = 700
BOARD_SIZE = 500
CELL_SIZE = BOARD_SIZE // 11
SCREEN = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE))
pygame.display.set_caption("Mens Erger Je Niet!")

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 68, 68)
BLUE = (68, 68, 255)
GREEN = (68, 255, 68)
YELLOW = (255, 255, 68)
GRAY = (200, 200, 200)

COLOR_MAP = {
    'RED': RED,
    'BLUE': BLUE,
    'GREEN': GREEN,
    'YELLOW': YELLOW
}

# Maak een 'sounds' directory in dezelfde map als je script
SOUND_DIR = 'sounds'
if not os.path.exists(SOUND_DIR):
    os.makedirs(SOUND_DIR)

# Sound class voor het beheren van geluiden
class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.music_playing = False
        
        # Laad alle geluidseffecten
        try:
            self.sounds['dice'] = pygame.mixer.Sound(os.path.join(SOUND_DIR, 'dice.mp3'))
            self.sounds['move'] = pygame.mixer.Sound(os.path.join(SOUND_DIR, 'move.mp3'))
            self.sounds['capture'] = pygame.mixer.Sound(os.path.join(SOUND_DIR, 'capture.mp3'))
            self.sounds['win'] = pygame.mixer.Sound(os.path.join(SOUND_DIR, 'win.mp3'))
            self.sounds['start'] = pygame.mixer.Sound(os.path.join(SOUND_DIR, 'start.mp3'))
            self.sounds['error'] = pygame.mixer.Sound(os.path.join(SOUND_DIR, 'error.mp3'))
            
            # Stel volume in voor alle geluiden
            for sound in self.sounds.values():
                sound.set_volume(0.3)
                
        except:
            print("Waarschuwing: Sommige geluidsbestanden konden niet worden geladen")
            
    def play_background_music(self):
        try:
            if not self.music_playing:
                pygame.mixer.music.load(os.path.join(SOUND_DIR, 'background.mp3'))
                pygame.mixer.music.set_volume(0.1)
                pygame.mixer.music.play(-1)  # -1 betekent oneindige herhaling
                self.music_playing = True
        except:
            print("Waarschuwing: Achtergrondmuziek kon niet worden geladen")
            
    def stop_background_music(self):
        pygame.mixer.music.stop()
        self.music_playing = False
        
    def play_sound(self, sound_name):
        if sound_name in self.sounds:
            self.sounds[sound_name].play()

class GameState:
    MENU = 0
    PLAYING = 1
    GAME_OVER = 2

class PlayerMenu:
    def __init__(self):
        self.num_players = None
        self.players = []
        self.active_input = ""
        self.current_player_index = 0
        self.input_rect = pygame.Rect(WINDOW_SIZE//4, WINDOW_SIZE//2, WINDOW_SIZE//2, 40)
        self.font = pygame.font.Font(None, 36)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if self.num_players is None:
                if event.key in [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]:
                    self.num_players = int(event.unicode)
                    if self.num_players == 1:
                        # For 1 player, set up one human and one computer player
                        self.players = [""] + ["Computer"] 
                        self.num_players = 1  # Only ask for one name input
                    else:
                        # For 2-4 players, all human
                        self.players = [""] * self.num_players
                    return True
            else:
                if event.key == pygame.K_RETURN and self.active_input:
                    if self.num_players == 1:
                        # For single player, set first player name and complete
                        self.players[0] = self.active_input
                        return False
                    else:
                        # For multiplayer, handle normally
                        self.players[self.current_player_index] = self.active_input
                        self.active_input = ""
                        self.current_player_index += 1
                        if self.current_player_index >= self.num_players:
                            return False
                elif event.key == pygame.K_BACKSPACE:
                    self.active_input = self.active_input[:-1]
                else:
                    if len(self.active_input) < 10 and event.unicode.isprintable():
                        self.active_input += event.unicode
        return True

    def draw(self):
        SCREEN.fill(WHITE)
        if self.num_players is None:
            text = self.font.render("Kies aantal spelers (1-4):", True, BLACK)
            text2 = self.font.render("(1 speler = tegen computer)", True, BLACK)
            text_rect = text.get_rect(center=(WINDOW_SIZE//2, WINDOW_SIZE//3))
            text_rect2 = text2.get_rect(center=(WINDOW_SIZE//2, WINDOW_SIZE//3 + 40))
            SCREEN.blit(text, text_rect)
            SCREEN.blit(text2, text_rect2)
        else:
            text = self.font.render(f"Voer naam in voor speler {self.current_player_index + 1}:", True, BLACK)
            text_rect = text.get_rect(center=(WINDOW_SIZE//2, WINDOW_SIZE//3))
            SCREEN.blit(text, text_rect)

            pygame.draw.rect(SCREEN, GRAY, self.input_rect, 2)
            text_surface = self.font.render(self.active_input, True, BLACK)
            SCREEN.blit(text_surface, (self.input_rect.x + 5, self.input_rect.y + 5))

        pygame.display.flip()

    def reset(self):
        self.num_players = None
        self.players = []
        self.active_input = ""
        self.current_player_index = 0


class MensErgerJeNiet:
    def __init__(self, player_names):
        self.ALL_COLORS = ['RED', 'BLUE', 'GREEN', 'YELLOW']
        # Alleen de kleuren voor actieve spelers
        self.COLORS = self.ALL_COLORS[:len(player_names)]
        self.player_names = player_names
        self.current_player = 0
        self.pawns = self.initialize_pawns()
        self.winner = None
        self.dice_value = None
        self.has_rolled = False
        self.selected_pawn = None
        self.board_offset = (WINDOW_SIZE - BOARD_SIZE) // 2
        self.BOARD_COLOR = (210, 180, 140)  # Beige kleur
        self.game_state = GameState.PLAYING
        self.sound_manager = SoundManager()
        self.sound_manager.play_background_music()
        self.sound_manager.play_sound('start')
        self.last_dice_value = None  
        self.moving_pawn = None      
        self.move_animation = None   
        self.animation_frames = [] 
        
        # Gecorrigeerd pad
        self.BASE_PATH = [
            # Rode kant (links)
            (4, 0), (4, 1), (4, 2), (4, 3), (4, 4),
            # Naar boven (blauwe kant)
            (3, 4), (2, 4), (1, 4), (0, 4),
            # Rechts (blauwe zijde)
            (0, 5), (0, 6),
            # Omlaag
            (1, 6), (2, 6), (3, 6), (4, 6),
            # Rechts (groene kant)
            (4, 7), (4, 8), (4, 9), (4, 10),
            # Omlaag (groene zijde)
            (5, 10), (6, 10),
            # Links
            (6, 9), (6, 8), (6, 7), (6, 6),
            # Omlaag (gele kant)
            (7, 6), (8, 6), (9, 6), (10, 6),
            # Links (gele zijde)
            (10, 5), (10, 4),
            # Omhoog
            (9, 4), (8, 4), (7, 4), (6, 4),
            # Links (terug naar start)
            (6, 3), (6, 2), (6, 1), (6, 0),
            (5, 0)
        ]

        # Gecorrigeerde startposities
        self.START_POS = {
            'RED': [(0, 0), (0, 1), (1, 0), (1, 1)],      # Linksboven
            'BLUE': [(0, 9), (0, 10), (1, 9), (1, 10)],   # Rechtsboven
            'GREEN': [(9, 9), (9, 10), (10, 9), (10, 10)], # Rechtsonder
            'YELLOW': [(9, 0), (9, 1), (10, 0), (10, 1)]   # Linksonder
        }

        # Gecorrigeerde home stretches
        self.HOME_STRETCH = {
            'RED': [(5, 1), (5, 2), (5, 3), (5, 4)],    # Horizontaal naar rechts
            'BLUE': [(1, 5), (2, 5), (3, 5), (4, 5)],   # Verticaal naar beneden
            'GREEN': [(5, 9), (5, 8), (5, 7), (5, 6)],  # Horizontaal naar links
            'YELLOW': [(9, 5), (8, 5), (7, 5), (6, 5)]  # Verticaal naar boven
        }
        
    def reset_game(self):
        self.current_player = 0
        self.pawns = self.initialize_pawns()
        self.winner = None
        self.dice_value = None
        self.has_rolled = False
        self.selected_pawn = None
        self.game_state = GameState.PLAYING
        self.sound_manager.play_sound('start')
        
    def initialize_pawns(self):
        pawns = {}
        for color in self.COLORS:
            pawns[color] = {
                'pawns': [
                    {'id': f"{color}-1", 'position': 'start', 'start_index': 0},
                    {'id': f"{color}-2", 'position': 'start', 'start_index': 1},
                    {'id': f"{color}-3", 'position': 'start', 'start_index': 2},
                    {'id': f"{color}-4", 'position': 'start', 'start_index': 3}
                ]
            }
        return pawns

    def get_board_position(self, pos):
        """Converteert een positie naar pixel-coördinaten op het scherm"""
        x = pos[1] * CELL_SIZE + self.board_offset + CELL_SIZE // 2
        y = pos[0] * CELL_SIZE + self.board_offset + CELL_SIZE // 2
        return (x, y)

    def get_pawn_position(self, pawn, color):
        """Bepaalt de pixel-positie voor een pion"""
        if pawn['position'] == 'start':
            return self.get_board_position(self.START_POS[color][pawn['start_index']])
        elif isinstance(pawn['position'], str) and pawn['position'].startswith('home'):
            home_index = int(pawn['position'].split('-')[1])
            return self.get_board_position(self.HOME_STRETCH[color][home_index])
        else:
            pos = pawn['position']
            offset = self.COLORS.index(color) * 10
            adjusted_pos = (pos + offset) % 40
            return self.get_board_position(self.BASE_PATH[adjusted_pos])

    def get_absolute_position(self, position, color):
        """Converteert een relatieve positie naar een absolute positie"""
        if isinstance(position, str):
            return position
        color_offset = self.COLORS.index(color) * 10
        return (position + 40 - color_offset) % 40

    def get_absolute_board_position(self, position, color):
        """Converteert een relatieve positie naar absolute coördinaten op het bord"""
        if position == 'start' or (isinstance(position, str) and position.startswith('home')):
            return None
            
        color_offset = self.COLORS.index(color) * 10
        absolute_pos = (position + color_offset) % 40
        return self.BASE_PATH[absolute_pos]

    def check_collision(self, position, current_color):
        """Controleert of er een botsing is met andere pionnen op de doelpositie"""
        if not isinstance(position, int):
            return []
        
        target_coords = self.get_absolute_board_position(position, current_color)
        if target_coords is None:
            return []
            
        collided_pawns = []
        
        for color in self.COLORS:
            if color != current_color:
                for pawn in self.pawns[color]['pawns']:
                    if isinstance(pawn['position'], int):
                        pawn_coords = self.get_absolute_board_position(pawn['position'], color)
                        if pawn_coords == target_coords:
                            collided_pawns.append({'color': color, 'pawn': pawn})
        
        return collided_pawns

    def get_possible_moves(self, dice_value):
        """Aangepaste versie die rekening houdt met bezette thuishonk posities"""
        if dice_value is None:
            return []
            
        current_color = self.COLORS[self.current_player]
        possible_moves = []
        
        for pawn in self.pawns[current_color]['pawns']:
            # Als pion al in thuishonk is, kan deze niet meer bewegen
            if isinstance(pawn['position'], str) and pawn['position'].startswith('home'):
                continue
                
            new_position = self.calculate_new_position(pawn, dice_value, current_color)
            if new_position is not None:
                # Check of er geen blokkade is in het thuishonk
                if isinstance(new_position, str) and new_position.startswith('home'):
                    # Tel hoeveel pionnen al in het thuishonk zijn
                    home_pawns = sum(1 for p in self.pawns[current_color]['pawns'] 
                                   if isinstance(p['position'], str) and 
                                   p['position'].startswith('home'))
                    if home_pawns < 4:  # Er moet nog ruimte zijn in het thuishonk
                        possible_moves.append(pawn)
                else:
                    possible_moves.append(pawn)
        
        return possible_moves
    def is_home_position_available(self, color, home_index):
        """Helper functie om te controleren of een thuishonk positie vrij is"""
        for pawn in self.pawns[color]['pawns']:
            if pawn['position'] == f'home-{home_index}':
                return False
        return True
        
    def is_home_position_available(self, color, home_index):
        """Helper functie om te controleren of een thuishonk positie vrij is"""
        for pawn in self.pawns[color]['pawns']:
            if pawn['position'] == f'home-{home_index}':
                return False
        return True

    def count_home_pawns(self, color):
        """Helper functie om te tellen hoeveel pionnen in het thuishonk zijn"""
        return sum(1 for pawn in self.pawns[color]['pawns'] 
                  if isinstance(pawn['position'], str) and 
                  pawn['position'].startswith('home'))
                  
    def create_move_animation(self, pawn, new_position, color):
        """Create animation frames for step-by-step pawn movement with color offset"""
        frames = []
        current_pos = pawn['position']
        steps_to_animate = []
        color_offset = self.COLORS.index(color) * 10
        
        if current_pos == 'start':
            # Van start naar eerste positie (met kleur offset)
            absolute_start = (0 + color_offset) % 40
            steps_to_animate = [absolute_start]
        elif isinstance(new_position, str) and new_position.startswith('home'):
            # Beweging naar thuishonk
            home_index = int(new_position.split('-')[1])
            current_numeric_pos = pawn['position']
            
            # Loop tot het thuishonk entry point voor deze kleur
            while current_numeric_pos <= 39:
                absolute_pos = (current_numeric_pos + color_offset) % 40
                steps_to_animate.append(absolute_pos)
                current_numeric_pos += 1
            steps_to_animate.append(f'home-{home_index}')
        else:
            # Normale beweging over het bord
            current_numeric_pos = current_pos
            target_pos = new_position
            steps_remaining = (target_pos - current_numeric_pos + 40) % 40
            
            for _ in range(steps_remaining):
                current_numeric_pos = (current_numeric_pos + 1) % 40
                absolute_pos = (current_numeric_pos + color_offset) % 40
                steps_to_animate.append(absolute_pos)
        
        # Creëer frames voor elke stap
        frames_per_step = 10  # Aantal frames per positie beweging
        
        for step in steps_to_animate:
            if isinstance(step, str) and step.startswith('home'):
                end_pos = self.get_board_position(self.HOME_STRETCH[color][int(step.split('-')[1])])
            else:
                end_pos = self.get_board_position(self.BASE_PATH[step])
                
            if not frames:  # Eerste stap
                if current_pos == 'start':
                    start_pos = self.get_board_position(self.START_POS[color][pawn['start_index']])
                else:
                    # Begin vanaf de huidige positie met color offset
                    absolute_current = (current_pos + color_offset) % 40
                    start_pos = self.get_board_position(self.BASE_PATH[absolute_current])
            else:
                # Gebruik laatste positie van vorige stap als startpunt
                start_pos = frames[-1]
                
            # Creëer tussenframes voor deze stap
            for i in range(frames_per_step):
                t = i / frames_per_step
                x = start_pos[0] + (end_pos[0] - start_pos[0]) * t
                y = start_pos[1] + (end_pos[1] - start_pos[1]) * t
                frames.append((x, y))
        
        return frames

    def move_pawn(self, pawn_id):
        if not self.has_rolled or self.animation_frames:  # Don't start new move during animation
            return False

        current_color = self.COLORS[self.current_player]
        pawn = next((p for p in self.pawns[current_color]['pawns'] if p['id'] == pawn_id), None)
        
        if not pawn:
            return False

        new_position = self.calculate_new_position(pawn, self.dice_value, current_color)
        if new_position is None:
            self.sound_manager.play_sound('error')
            return False

        # Setup animation
        self.moving_pawn = pawn
        self.animation_frames = self.create_move_animation(pawn, new_position, current_color)
        
        # Store final position and collision info for after animation
        self.final_position = new_position
        self.move_collisions = self.check_collision(new_position, current_color) if isinstance(new_position, int) else []
        
        return True

    def update_animation(self):
        """Update animation state"""
        if self.animation_frames:
            if len(self.animation_frames) > 1:
                self.animation_frames.pop(0)
            else:
                # Animation complete - apply the move
                current_color = self.COLORS[self.current_player]
                
                # Handle captures
                if self.move_collisions:
                    for collision in self.move_collisions:
                        color = collision['color']
                        collided_pawn = collision['pawn']
                        for i, p in enumerate(self.pawns[color]['pawns']):
                            if p['id'] == collided_pawn['id']:
                                self.pawns[color]['pawns'][i]['position'] = 'start'
                    self.sound_manager.play_sound('capture')
                else:
                    self.sound_manager.play_sound('move')
                
                # Update pawn position
                self.moving_pawn['position'] = self.final_position
                
                # Clear animation state
                self.moving_pawn = None
                self.animation_frames = []
                
                # Check for win
                if self.check_win(current_color):
                    self.winner = current_color
                    self.sound_manager.play_sound('win')
                    
                self.next_turn()    


    def roll_dice(self):
        if not self.has_rolled:
            self.dice_value = random.randint(1, 6)
            self.last_dice_value = self.dice_value  # Store the last roll
            self.has_rolled = True
            self.sound_manager.play_sound('dice')
            possible_moves = self.get_possible_moves(self.dice_value)
            if not possible_moves:
                self.sound_manager.play_sound('error')
                pygame.time.wait(500)
                self.next_turn()

    def handle_click(self, pos):
        """Geoptimaliseerde versie van muisklik verwerking"""
        # Check if dice area is clicked
        dice_rect = pygame.Rect(WINDOW_SIZE - 100, WINDOW_SIZE - 100, 60, 60)
        if dice_rect.collidepoint(pos):
            self.roll_dice()
            return

        if not self.has_rolled:
            return

        # Check if a pawn is clicked
        current_color = self.COLORS[self.current_player]
        possible_moves = self.get_possible_moves(self.dice_value)
        
        # Bereken klikgebied
        click_radius = CELL_SIZE // 2
        click_x, click_y = pos

        # Controleer alleen mogelijke zetten
        for pawn in possible_moves:
            pawn_x, pawn_y = self.get_pawn_position(pawn, current_color)
            
            # Gebruik een simpelere afstandsberekening
            if abs(click_x - pawn_x) <= click_radius and abs(click_y - pawn_y) <= click_radius:
                self.move_pawn(pawn['id'])
                return  # Stop direct na het vinden van een geldige zet

    def next_turn(self):
        """Modified next_turn to preserve last dice value"""
        self.has_rolled = False
        self.selected_pawn = None
        if not self.winner:
            self.current_player = (self.current_player + 1) % len(self.COLORS)
            self.dice_value = None

    def check_win(self, color):
        """Controleert of een speler heeft gewonnen"""
        return all(isinstance(p['position'], str) and p['position'].startswith('home') 
                  for p in self.pawns[color]['pawns'])

    def is_current_player_computer(self):
        return self.player_names[self.current_player] == "Computer"

    def make_computer_move(self):
        """Geoptimaliseerde computer zet"""
        if not self.has_rolled:
            self.roll_dice()
            pygame.time.wait(500)  # Verkort de wachttijd
        
        possible_moves = self.get_possible_moves(self.dice_value)
        if possible_moves:
            best_move = None
            
            # Vereenvoudigde move selection logica
            for pawn in possible_moves:
                new_position = self.calculate_new_position(pawn, self.dice_value, self.COLORS[self.current_player])
                if isinstance(new_position, int):
                    if self.check_collision(new_position, self.COLORS[self.current_player]):
                        best_move = pawn
                        break

            if not best_move:
                if self.dice_value == 6:
                    for pawn in possible_moves:
                        if pawn['position'] == 'start':
                            best_move = pawn
                            break

            if not best_move:
                best_move = possible_moves[0]

            pygame.time.wait(200)  # Verkort de wachttijd
            self.move_pawn(best_move['id'])

    def calculate_new_position(self, pawn, steps, color):
        """Aangepaste versie met exacte worp nodig voor thuishonk"""
        if pawn['position'] == 'start':
            return 0 if steps == 6 else None

        if isinstance(pawn['position'], int):
            current_pos = pawn['position']
            new_pos = current_pos + steps
            
            # Bepaal het entry point voor het thuishonk
            home_entry_point = 39  # Zelfde voor alle kleuren
            
            # Als de pion voorbij positie 39 gaat, check voor thuishonk
            if current_pos <= home_entry_point < new_pos:
                # Bereken hoeveel stappen in het thuishonk
                steps_into_home = new_pos - home_entry_point - 1
                
                # Check of het vakje al bezet is
                if steps_into_home < 4:  # Binnen thuishonk bereik
                    target_home_pos = f'home-{steps_into_home}'
                    # Check of deze home positie al bezet is
                    for existing_pawn in self.pawns[color]['pawns']:
                        if existing_pawn['position'] == target_home_pos:
                            return None  # Positie is bezet
                    return target_home_pos
                return None  # Te ver, geen geldige zet
                
            return new_pos % 40
            
        return None

    # [Rest van de originele MensErgerJeNiet class methods blijven hetzelfde]
    # ... [Voeg hier alle andere methods van de originele class toe]

    def draw(self):
        SCREEN.fill(self.BOARD_COLOR)
        
        # 1. Teken het basis pad (wit)
        for pos in self.BASE_PATH:
            x = pos[1] * CELL_SIZE + self.board_offset
            y = pos[0] * CELL_SIZE + self.board_offset
            pygame.draw.rect(SCREEN, WHITE, 
                           (x, y, CELL_SIZE, CELL_SIZE))
            pygame.draw.rect(SCREEN, BLACK, 
                           (x, y, CELL_SIZE, CELL_SIZE), 1)

        # 2. Teken startposities
        for color in self.ALL_COLORS:
            for i, pos in enumerate(self.START_POS[color], 1):
                x = pos[1] * CELL_SIZE + self.board_offset
                y = pos[0] * CELL_SIZE + self.board_offset
                
                pygame.draw.rect(SCREEN, COLOR_MAP[color],
                               (x, y, CELL_SIZE, CELL_SIZE))
                pygame.draw.rect(SCREEN, BLACK,
                               (x, y, CELL_SIZE, CELL_SIZE), 1)
                               
                center_x = x + CELL_SIZE // 2
                center_y = y + CELL_SIZE // 2
                pygame.draw.circle(SCREEN, WHITE, (center_x, center_y), CELL_SIZE//3)
                pygame.draw.circle(SCREEN, BLACK, (center_x, center_y), CELL_SIZE//3, 2)
                
                font = pygame.font.Font(None, 24)
                text = font.render(str(i), True, BLACK)
                text_rect = text.get_rect(center=(center_x, center_y))
                SCREEN.blit(text, text_rect)

        # 3. Teken home stretches
        for color in self.ALL_COLORS:
            for pos in self.HOME_STRETCH[color]:
                x = pos[1] * CELL_SIZE + self.board_offset
                y = pos[0] * CELL_SIZE + self.board_offset
                pygame.draw.rect(SCREEN, COLOR_MAP[color],
                               (x, y, CELL_SIZE, CELL_SIZE))
                pygame.draw.rect(SCREEN, BLACK,
                               (x, y, CELL_SIZE, CELL_SIZE), 1)

        # 4. Teken pionnen
        possible_moves = self.get_possible_moves(self.dice_value) if self.has_rolled else []
        for color in self.COLORS:
            for pawn in self.pawns[color]['pawns']:
                if pawn == self.moving_pawn and self.animation_frames:
                    pos = self.animation_frames[0]
                else:
                    pos = self.get_pawn_position(pawn, color)
                    
                if pawn in possible_moves:
                    pygame.draw.circle(SCREEN, (255, 255, 200), pos, CELL_SIZE//3 + 2)
                
                pygame.draw.circle(SCREEN, COLOR_MAP[color], pos, CELL_SIZE//3)
                pygame.draw.circle(SCREEN, BLACK, pos, CELL_SIZE//3, 2)
                
                font = pygame.font.Font(None, 24)
                number = pawn['id'].split('-')[1]
                text = font.render(number, True, BLACK)
                text_rect = text.get_rect(center=pos)
                SCREEN.blit(text, text_rect)

        # 5. Teken dobbelsteen
        dice_rect = pygame.Rect(WINDOW_SIZE - 100, WINDOW_SIZE - 100, 60, 60)
        pygame.draw.rect(SCREEN, WHITE, dice_rect)
        pygame.draw.rect(SCREEN, BLACK, dice_rect, 2)
        
        font = pygame.font.Font(None, 48)
        if self.dice_value is not None:
            dice_text = str(self.dice_value)
        elif self.last_dice_value is not None:
            dice_text = str(self.last_dice_value)
        else:
            dice_text = "?"
        text = font.render(dice_text, True, BLACK)
        text_rect = text.get_rect(center=dice_rect.center)
        SCREEN.blit(text, text_rect)

        # 6. Teken speler info en instructies
        font = pygame.font.Font(None, 36)
        current_player_name = self.player_names[self.current_player]
        text = font.render(f"Huidige speler: {current_player_name} ({self.COLORS[self.current_player]})", 
                         True, COLOR_MAP[self.COLORS[self.current_player]])
        SCREEN.blit(text, (10, 10))

        font = pygame.font.Font(None, 24)
        if not self.has_rolled:
            if self.dice_value is not None:
                instr = f"Je gooide {self.dice_value}. Geen zetten mogelijk. Klik op de dobbelsteen."
            else:
                instr = "Klik op de dobbelsteen om te gooien"
        else:
            if self.get_possible_moves(self.dice_value):
                instr = f"Je gooide {self.dice_value}. Klik op een pion om te verplaatsen"
            else:
                instr = f"Je gooide {self.dice_value}. Geen zetten mogelijk"
        text = font.render(instr, True, BLACK)
        SCREEN.blit(text, (10, 40))

        # 7. Teken winnaar scherm indien nodig
        if self.winner:
            font = pygame.font.Font(None, 72)
            winner_name = self.player_names[self.COLORS.index(self.winner)]
            text = font.render(f"{winner_name} heeft gewonnen!", True, COLOR_MAP[self.winner])
            text_rect = text.get_rect(center=(WINDOW_SIZE//2, WINDOW_SIZE//2 - 40))
            
            bg_rect = text_rect.copy()
            bg_rect.inflate_ip(20, 20)
            pygame.draw.rect(SCREEN, WHITE, bg_rect)
            pygame.draw.rect(SCREEN, BLACK, bg_rect, 2)
            SCREEN.blit(text, text_rect)

            font = pygame.font.Font(None, 36)
            replay_text = font.render("Nog een spel spelen?", True, BLACK)
            yes_text = font.render("Ja", True, GREEN)
            no_text = font.render("Nee", True, RED)

            replay_rect = replay_text.get_rect(center=(WINDOW_SIZE//2, WINDOW_SIZE//2 + 40))
            yes_rect = yes_text.get_rect(center=(WINDOW_SIZE//2 - 50, WINDOW_SIZE//2 + 80))
            no_rect = no_text.get_rect(center=(WINDOW_SIZE//2 + 50, WINDOW_SIZE//2 + 80))

            SCREEN.blit(replay_text, replay_rect)
            SCREEN.blit(yes_text, yes_rect)
            SCREEN.blit(no_text, no_rect)

            self.yes_button = yes_rect
            self.no_button = no_rect

        pygame.display.flip()
        
    def __del__(self):
        # Cleanup bij afsluiten
        self.sound_manager.stop_background_music()        

# Verplaats deze functie naar buiten de klasse, op het hoogste niveau
def main():
    # Start with player menu
    menu = PlayerMenu()
    clock = pygame.time.Clock()
    game_state = GameState.MENU
    game = None
    
    # Menu loop
    try:
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if game_state == GameState.MENU:
                    if not menu.handle_event(event):
                        game = MensErgerJeNiet(menu.players)
                        game_state = GameState.PLAYING

                elif game_state == GameState.PLAYING:
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        if not game.is_current_player_computer():
                            game.handle_click(event.pos)
                        if game.winner:
                            game_state = GameState.GAME_OVER

                elif game_state == GameState.GAME_OVER:
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        mouse_pos = event.pos
                        if game.yes_button.collidepoint(mouse_pos):
                            game.reset_game()
                            game_state = GameState.PLAYING
                        elif game.no_button.collidepoint(mouse_pos):
                            pygame.quit()
                            sys.exit()

            # Update animations
            if game and game_state == GameState.PLAYING:
                game.update_animation()

            # Computer moves
            if (game_state == GameState.PLAYING and 
                game and 
                game.is_current_player_computer() and 
                not game.winner and 
                not game.animation_frames):  # Only move when no animation is playing
                game.make_computer_move()
                if game.winner:
                    game_state = GameState.GAME_OVER

            # Draw current state
            if game_state == GameState.MENU:
                menu.draw()
            elif game and (game_state == GameState.PLAYING or game_state == GameState.GAME_OVER):
                game.draw()

            clock.tick(60)
    finally:
        # Cleanup bij afsluiten
        pygame.mixer.quit()
        pygame.quit()       

if __name__ == "__main__":
    main()