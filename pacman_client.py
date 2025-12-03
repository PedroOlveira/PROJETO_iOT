# pacman_client.py
# Pac-Man simplificado para ESP32 ARCADE (joystick)
# Janela 1280x720, jogo interno 640x360 (escalado 2x)

import pygame
import sys
import random
import math

# -------------------------------------------------
# DIMENSÕES
# -------------------------------------------------
SCREEN_W, SCREEN_H = 1280, 720      # janela
GAME_W, GAME_H     = 640, 360       # área lógica do jogo

TILE = 20
COLS = GAME_W // TILE               # 32
ROWS = GAME_H // TILE               # 18

PAC_SPEED = 2.5       # pixels por frame (no espaço lógico 640x360)
GHOST_SPEED = 2.0
FRIGHTENED_SPEED = 1.4
POWER_DURATION = 600   # frames ~ 10s

# -------------------------------------------------
# MAPA (18 linhas, ~28 colunas -> normalizado p/ 32)
# -------------------------------------------------
# Legend:
# '#' wall
# '.' pellet
# 'o' power pellet
# ' ' empty / corridor
LEVEL_MAP = [
    "############################",  # 28 cols -> vamos padronizar p/ 32
    "#............##............#",
    "#.####.#####.##.#####.####.#",
    "#o####.#####.##.#####.####o#",
    "#.####.#####.##.#####.####.#",
    "#..........................#",
    "#.####.##.########.##.####.#",
    "#.####.##.########.##.####.#",
    "#......##....##....##......#",
    "######.##### ## #####.######",
    "     #.##### ## #####.#     ",
    "######.##          ##.######",
    "#............##............#",
    "#.####.#####.##.#####.####.#",
    "#o..##................##..o#",
    "###.##.##.########.##.##.###",
    "#......##....##....##......#",
    "############################"
]

def normalize_map(level_map):
    norm = []
    for row in level_map:
        if len(row) < COLS:
            pad = COLS - len(row)
            left = pad // 2
            right = pad - left
            norm.append(" " * left + row + " " * right)
        else:
            norm.append(row[:COLS])
    return norm

LEVEL_MAP = normalize_map(LEVEL_MAP)  # 18 linhas x 32 colunas

# -------------------------------------------------
# UTILITÁRIOS
# -------------------------------------------------
DIRS = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
}
OPPOSITE = {
    (0, -1): (0, 1),
    (0, 1): (0, -1),
    (-1, 0): (1, 0),
    (1, 0): (-1, 0),
}

def manhattan(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

def pixel_to_cell(px, py):
    return int(px // TILE), int(py // TILE)

def cell_center(cx, cy):
    return cx * TILE + TILE/2, cy * TILE + TILE/2

def is_wall(grid, cx, cy):
    if cx < 0 or cx >= COLS or cy < 0 or cy >= ROWS:
        return True
    return grid[cy][cx] == '#'

def wrap_cell(cx, cy):
    # wrap horizontal (túnel)
    if cx < 0:
        cx = COLS - 1
    elif cx >= COLS:
        cx = 0
    return cx, cy

# -------------------------------------------------
# FANTASMA
# -------------------------------------------------
class Ghost:
    def __init__(self, cx, cy, color, scatter_target):
        self.cx = cx
        self.cy = cy
        self.x, self.y = cell_center(cx, cy)
        self.color = color
        self.dir = (0, 0)
        self.target = scatter_target
        self.state = "chase"  # chase / scatter / frightened
        self.frightened_timer = 0
        self.speed = GHOST_SPEED

    def set_frightened(self):
        self.state = "frightened"
        self.frightened_timer = POWER_DURATION
        self.speed = FRIGHTENED_SPEED

    def update_state(self):
        if self.state == "frightened":
            self.frightened_timer -= 1
            if self.frightened_timer <= 0:
                self.state = "chase"
                self.speed = GHOST_SPEED

    def at_center(self):
        cx, cy = pixel_to_cell(self.x, self.y)
        cxc, cyc = cell_center(cx, cy)
        return abs(self.x - cxc) < 1 and abs(self.y - cyc) < 1

    def possible_moves(self, grid):
        cx, cy = pixel_to_cell(self.x, self.y)
        moves = []
        for d in DIRS.values():
            nx, ny = cx + d[0], cy + d[1]
            nx, ny = wrap_cell(nx, ny)
            if not is_wall(grid, nx, ny):
                moves.append(d)
        return moves

    def choose_dir(self, grid, target_cell):
        moves = self.possible_moves(grid)
        if not moves:
            return (0, 0)

        # evita reverter se tiver alternativas
        if self.dir and OPPOSITE.get(self.dir) in moves and len(moves) > 1:
            moves = [m for m in moves if m != OPPOSITE[self.dir]]

        if self.state == "frightened":
            return random.choice(moves)

        best = None
        best_d = 1e9
        for m in moves:
            cx, cy = pixel_to_cell(self.x, self.y)
            nx, ny = cx + m[0], cy + m[1]
            nx, ny = wrap_cell(nx, ny)
            d = manhattan((nx, ny), target_cell)
            if d < best_d:
                best_d = d
                best = m
        return best if best else moves[0]

    def step(self, grid, target_cell):
        self.update_state()
        if self.at_center():
            chosen = self.choose_dir(grid, target_cell)
            self.dir = chosen
        self.x += self.dir[0] * self.speed
        self.y += self.dir[1] * self.speed
        # wrap horizontal no espaço lógico
        if self.x < 0:
            self.x = GAME_W + self.x
        elif self.x >= GAME_W:
            self.x = self.x - GAME_W
        self.cx, self.cy = pixel_to_cell(self.x, self.y)

# -------------------------------------------------
# JOGO
# -------------------------------------------------
def run(js):
    pygame.display.set_caption("PAC-MAN - ESP32 ARCADE")
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    # surface interna na resolução do jogo
    game_surf = pygame.Surface((GAME_W, GAME_H))

    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 36)

    grid = [list(row) for row in LEVEL_MAP]

    # pellets
    pellets = set()
    power_pellets = set()
    for y in range(ROWS):
        for x in range(COLS):
            c = grid[y][x]
            if c == '.':
                pellets.add((x, y))
            elif c == 'o':
                power_pellets.add((x, y))

    # spawn Pac-Man
    pac_cx, pac_cy = 14, 11
    pac_x, pac_y = cell_center(pac_cx, pac_cy)
    pac_dir = (0, 0)
    desired_dir = (0, 0)

    # Fantasmas
    ghosts = [
        Ghost(14, 7, (255, 0, 0),        (COLS-2, 1)),         # red
        Ghost(13, 7, (255, 184, 255),    (1, 1)),              # pink
        Ghost(15, 7, (0, 255, 255),      (COLS-2, ROWS-2)),    # cyan
        Ghost(16, 7, (255, 184, 82),     (1, ROWS-2)),         # orange
    ]

    score = 0
    lives = 3
    paused = False
    btn_frames = 0
    running = True
    power_timer = 0

    def tile_free(cx, cy):
        cx, cy = wrap_cell(cx, cy)
        return not is_wall(grid, cx, cy)

    def js_to_dir(js_state):
        if js_state.jx == -1:
            return (-1, 0)
        if js_state.jx == 1:
            return (1, 0)
        if js_state.jy == -1:
            return (0, -1)
        if js_state.jy == 1:
            return (0, 1)
        return (0, 0)

    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                running = False

        # joystick
        btn = js.btn

        # botão: pausa / sair
        if btn == 1:
            btn_frames += 1
        else:
            if 1 <= btn_frames <= 30:
                paused = not paused
            btn_frames = 0
        if btn_frames >= 120:
            running = False

        if not paused:
            # direção desejada
            d = js_to_dir(js)
            if d != (0, 0):
                desired_dir = d

            pac_cx, pac_cy = pixel_to_cell(pac_x, pac_y)
            center_x, center_y = cell_center(pac_cx, pac_cy)
            aligned = abs(pac_x - center_x) < 1 and abs(pac_y - center_y) < 1

            # tentar virar
            if desired_dir != (0, 0):
                nx, ny = pac_cx + desired_dir[0], pac_cy + desired_dir[1]
                nx, ny = wrap_cell(nx, ny)
                if tile_free(nx, ny) and (aligned or pac_dir == (0, 0)):
                    pac_dir = desired_dir

            # se alinhado e bloqueado, para
            if pac_dir != (0, 0) and aligned:
                nx, ny = pac_cx + pac_dir[0], pac_cy + pac_dir[1]
                nx, ny = wrap_cell(nx, ny)
                if not tile_free(nx, ny):
                    pac_dir = (0, 0)

            # move pac-man (no espaço lógico)
            pac_x += pac_dir[0] * PAC_SPEED
            pac_y += pac_dir[1] * PAC_SPEED
            # wrap horizontal
            if pac_x < 0:
                pac_x = GAME_W + pac_x
            elif pac_x >= GAME_W:
                pac_x = pac_x - GAME_W
            pac_cx, pac_cy = pixel_to_cell(pac_x, pac_y)

            # pellets (quando está perto do centro da célula)
            if abs(pac_x - (pac_cx*TILE + TILE/2)) < 6 and abs(pac_y - (pac_cy*TILE + TILE/2)) < 6:
                if (pac_cx, pac_cy) in pellets:
                    pellets.remove((pac_cx, pac_cy))
                    score += 10
                if (pac_cx, pac_cy) in power_pellets:
                    power_pellets.remove((pac_cx, pac_cy))
                    score += 50
                    power_timer = POWER_DURATION
                    for g in ghosts:
                        g.set_frightened()

            if power_timer > 0:
                power_timer -= 1

            # alvo dos fantasmas
            for i, g in enumerate(ghosts):
                if g.state != "frightened":
                    if i == 0:
                        target = pixel_to_cell(pac_x, pac_y)
                    elif i == 1:
                        px, py = pixel_to_cell(pac_x, pac_y)
                        ahead = (px + pac_dir[0]*4, py + pac_dir[1]*4)
                        ahead = wrap_cell(ahead[0], ahead[1])
                        target = ahead
                    elif i == 2:
                        target = g.target
                    else:
                        if manhattan(pixel_to_cell(g.x, g.y), pixel_to_cell(pac_x, pac_y)) > 8:
                            target = pixel_to_cell(pac_x, pac_y)
                        else:
                            target = g.target
                else:
                    target = (random.randint(0, COLS-1), random.randint(0, ROWS-1))

                g.step(grid, target)

            # colisões com fantasmas
            for g in ghosts:
                dist = math.hypot(g.x - pac_x, g.y - pac_y)
                if dist < 14:
                    if g.state == "frightened":
                        score += 200
                        # "respawn" no centro da casa
                        g.x, g.y = cell_center(14, 7)
                        g.cx, g.cy = 14, 7
                        g.state = "chase"
                        g.speed = GHOST_SPEED
                    else:
                        lives -= 1
                        pac_x, pac_y = cell_center(14, 11)
                        pac_dir = (0, 0)
                        desired_dir = (0, 0)
                        for gg in ghosts:
                            gg.x, gg.y = cell_center(gg.cx, gg.cy)
                        pygame.time.delay(600)
                        if lives <= 0:
                            running = False

            # vitória
            if not pellets and not power_pellets:
                game_surf.fill((0, 0, 0))
                vtxt = font.render("YOU WIN!", True, (255, 255, 0))
                game_surf.blit(vtxt, (GAME_W//2 - vtxt.get_width()//2,
                                      GAME_H//2 - 20))
                scaled = pygame.transform.scale(game_surf, (SCREEN_W, SCREEN_H))
                screen.blit(scaled, (0, 0))
                pygame.display.flip()
                pygame.time.delay(1500)
                running = False

        # -------------------------------------------------
        # RENDER NA SURFACE DE JOGO
        # -------------------------------------------------
        game_surf.fill((0, 0, 0))

        # paredes
        for y in range(ROWS):
            for x in range(COLS):
                if grid[y][x] == '#':
                    pygame.draw.rect(game_surf, (33, 33, 255),
                                     (x*TILE, y*TILE, TILE, TILE))

        # pellets
        for (cx, cy) in pellets:
            px, py = cell_center(cx, cy)
            pygame.draw.circle(game_surf, (200, 200, 200), (int(px), int(py)), 3)
        for (cx, cy) in power_pellets:
            px, py = cell_center(cx, cy)
            pygame.draw.circle(game_surf, (255, 184, 82), (int(px), int(py)), 6)

        # pac-man
        pygame.draw.circle(game_surf, (255, 255, 0), (int(pac_x), int(pac_y)), 10)

        # ghosts
        for g in ghosts:
            col = g.color
            if g.state == "frightened":
                col = (0, 0, 255)
            pygame.draw.circle(game_surf, col, (int(g.x), int(g.y)), 10)
            pygame.draw.circle(game_surf, (255, 255, 255),
                               (int(g.x + g.dir[0]*3), int(g.y + g.dir[1]*3)), 3)

        # HUD (desenhado na resolução 640x360)
        score_txt = font.render(f"SCORE: {score}", True, (255, 255, 255))
        lives_txt = font.render(f"LIVES: {lives}", True, (255, 255, 255))
        game_surf.blit(score_txt, (10, GAME_H-40))
        game_surf.blit(lives_txt, (GAME_W-140, GAME_H-40))

        if paused:
            ptxt = font.render("PAUSADO", True, (255, 255, 0))
            game_surf.blit(ptxt, (GAME_W//2 - ptxt.get_width()//2,
                                  GAME_H//2 - 20))

        # -------------------------------------------------
        # ESCALA PARA 1280x720 E MOSTRA NA TELA
        # -------------------------------------------------
        scaled = pygame.transform.scale(game_surf, (SCREEN_W, SCREEN_H))
        screen.blit(scaled, (0, 0))
        pygame.display.flip()
        clock.tick(60)

    return
