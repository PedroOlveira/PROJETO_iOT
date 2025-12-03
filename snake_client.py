import pygame
import sys
import random

# Tela e grid
W, H = 1280, 720
CELL = 20  # tamanho do quadrado
COLS = W // CELL  # 32
ROWS = H // CELL  # 18

SNAKE_SPEED = 8  # "ticks" por segundo

def run(js):
    """
    js: JoystickState vindo do main_menu
      js.jx -> -1,0,1 (esquerda/direita)
      js.jy -> -1,0,1 (cima/baixo)
      js.btn -> 0 ou 1 (botão)
    """

    pygame.display.set_caption("SNAKE - ESP32 ARCADE")
    screen = pygame.display.set_mode((W, H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 32)
    font_big = pygame.font.SysFont(None, 48)

    # Estado inicial da cobrinha
    snake = [(COLS // 2, ROWS // 2),
             (COLS // 2 - 1, ROWS // 2),
             (COLS // 2 - 2, ROWS // 2)]
    direction = (1, 0)  # indo pra direita
    pending_dir = direction

    def random_food():
        while True:
            pos = (random.randint(0, COLS - 1), random.randint(0, ROWS - 1))
            if pos not in snake:
                return pos

    food = random_food()
    score = 0
    paused = False
    game_over = False

    btn_frames = 0

    # Controle de tempo do movimento da snake
    move_timer = 0.0
    move_interval = 1.0 / SNAKE_SPEED

    running = True
    while running:
        dt = clock.tick(60) / 1000.0  # delta em segundos

        # Eventos da janela
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                # ESC volta pro menu
                running = False

        # --- Leitura joystick ---
        jx = js.jx
        jy = js.jy
        btn = js.btn

        # --- Botão: pausa e retorno ao menu ---
        if btn == 1:
            btn_frames += 1
        else:
            # clique curto -> alterna pausa
            if 1 <= btn_frames <= 30 and not game_over:
                paused = not paused
            btn_frames = 0

        # segurar ~2s -> voltar pro menu
        if btn_frames >= 120:
            running = False  # sai do jogo

        # --- Direção da cobra (se não estiver pausado ou morto) ---
        if not paused and not game_over:
            # só troca direção se for uma direção válida (não oposta)
            if jx == -1 and direction != (1, 0):
                pending_dir = (-1, 0)
            elif jx == 1 and direction != (-1, 0):
                pending_dir = (1, 0)
            elif jy == -1 and direction != (0, 1):
                pending_dir = (0, -1)
            elif jy == 1 and direction != (0, -1):
                pending_dir = (0, 1)

            # Atualiza timer e move quando passar o intervalo
            move_timer += dt
            if move_timer >= move_interval:
                move_timer -= move_interval
                direction = pending_dir

                # calcula nova cabeça
                head_x, head_y = snake[0]
                dx, dy = direction
                new_head = (head_x + dx, head_y + dy)

                # colisão com borda
                if (new_head[0] < 0 or new_head[0] >= COLS or
                        new_head[1] < 0 or new_head[1] >= ROWS or
                        new_head in snake):
                    game_over = True
                else:
                    # anda
                    snake.insert(0, new_head)
                    # come ou só anda
                    if new_head == food:
                        score += 1
                        food = random_food()
                    else:
                        snake.pop()

        # --- DESENHO ---
        screen.fill((0, 0, 0))

        # desenha food
        fx, fy = food
        pygame.draw.rect(
            screen, (255, 0, 0),
            (fx * CELL, fy * CELL, CELL, CELL)
        )

        # desenha cobra
        for i, (x, y) in enumerate(snake):
            rect = (x * CELL, y * CELL, CELL, CELL)
            color = (0, 255, 0) if i == 0 else (0, 180, 0)
            pygame.draw.rect(screen, color, rect)

        # score
        txt = font.render(f"Score: {score}", True, (255, 255, 255))
        screen.blit(txt, (10, 10))

        # pausa
        if paused and not game_over:
            ptxt = font_big.render("PAUSADO", True, (255, 255, 0))
            screen.blit(
                ptxt,
                (W // 2 - ptxt.get_width() // 2, H // 2 - ptxt.get_height())
            )

        # game over
        if game_over:
            gotxt = font_big.render("GAME OVER", True, (255, 0, 0))
            inst = font.render("Segure o botao p/ voltar ao menu", True, (200, 200, 200))
            screen.blit(
                gotxt,
                (W // 2 - gotxt.get_width() // 2, H // 2 - gotxt.get_height())
            )
            screen.blit(
                inst,
                (W // 2 - inst.get_width() // 2, H // 2 + 10)
            )

        pygame.display.flip()

    # fim do loop: volta pro menu
    return
