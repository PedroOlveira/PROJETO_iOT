import pygame
import sys
import time
import importlib

from joystick_client import JoystickState, start_joystick_client

# Lista de jogos: (nome exibido, NOME DO MÓDULO Python)
# Os arquivos devem estar no MESMO diretório que o main_menu.py
GAMES = [
    ("Pong",          "pong_client"),
    ("Snake",         "snake_client"),
    ("Arkanoid",      "arkanoid_client"),
    ("Flappy Bird",   "flappy_client"),
    ("Space Shooter", "shooter_client"),
    ("Frogger",       "frogger_client"),
    ("Pac-Man",       "pacman_client"),
]

WIDTH, HEIGHT = 1280, 720

def run_menu():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("ESP32 ARCADE - MENU")
    clock = pygame.time.Clock()

    font_title = pygame.font.SysFont(None, 64)
    font_item  = pygame.font.SysFont(None, 40)
    font_hint  = pygame.font.SysFont(None, 28)

    # joystick state
    js = JoystickState()
    _sock = start_joystick_client(js)

    selected = 0
    last_move_time = 0
    move_delay = 0.25  # segundos entre moves no menu
    btn_was_pressed = False

    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)

        now = time.time()

        # navegação pelo joystick (jy: -1 cima, 1 baixo)
        if js.jy == -1 and now - last_move_time > move_delay:
            selected = (selected - 1) % len(GAMES)
            last_move_time = now
        elif js.jy == 1 and now - last_move_time > move_delay:
            selected = (selected + 1) % len(GAMES)
            last_move_time = now

        # botão: borda de subida (0 -> 1)
        btn_pressed_now = (js.btn == 1)
        if btn_pressed_now and not btn_was_pressed:
            # seleciona jogo
            game_name, game_module_name = GAMES[selected]
            print(f"Iniciando jogo: {game_name} ({game_module_name})")

            try:
                module = importlib.import_module(game_module_name)
                # chama a função run(js) dentro do módulo do jogo
                module.run(js)
            except ModuleNotFoundError:
                print(f"⚠ Módulo {game_module_name} não encontrado (arquivo {game_module_name}.py).")
            except AttributeError:
                print(f"⚠ Módulo {game_module_name} não tem função run(js).")
            except Exception as ex:
                print(f"Erro ao executar {game_module_name}: {ex}")

            # ao sair do jogo, o loop continua e volta pro menu

        btn_was_pressed = btn_pressed_now

        # desenhar menu
        screen.fill((0, 0, 0))

        title_surf = font_title.render("ESP32 ARCADE", True, (255, 255, 0))
        screen.blit(title_surf, (WIDTH // 2 - title_surf.get_width() // 2, 40))

        hint_surf = font_hint.render("Use o joystick para navegar e o botão para selecionar", True, (180, 180, 180))
        screen.blit(hint_surf, (WIDTH // 2 - hint_surf.get_width() // 2, 110))

        base_y = 160
        for idx, (name, _) in enumerate(GAMES):
            color = (255, 255, 255) if idx == selected else (160, 160, 160)
            prefix = "> " if idx == selected else "  "
            txt = font_item.render(prefix + name, True, color)
            screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, base_y + idx * 40))

        pygame.display.flip()
        clock.tick(60)

if __name__ == "__main__":
    run_menu()
