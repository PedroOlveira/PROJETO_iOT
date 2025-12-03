import pygame
import sys
import random

# Tela e grid
W, H = 1280, 720
CELL = 20
COLS = W // CELL   # 32
ROWS = H // CELL   # 18

PLAYER_LIVES = 3
MOVE_COOLDOWN = 0.15  # segundos entre passos do joystick


def run(js):
    pygame.display.set_caption("FROGGER - ESP32 ARCADE")
    screen = pygame.display.set_mode((W, H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 28)
    font_big = pygame.font.SysFont(None, 48)

    # ---------------------------
    # LAYOUT DAS LINHAS (Y em "linhas do grid")
    # ---------------------------
    GOAL_ROW = 1         # meta (linha superior)
    ROAD_ROWS = [4, 6, 8, 10]   # faixas de rua
    START_ROW = ROWS - 2  # linha de início (segura)

    # ---------------------------
    # ESTADO DO JOGADOR
    # ---------------------------
    def reset_player():
        return COLS // 2, START_ROW

    player_col, player_row = reset_player()
    lives = PLAYER_LIVES
    score = 0
    paused = False
    game_over = False

    btn_frames = 0
    move_timer = 0.0

    # ---------------------------
    # CARROS
    # cada carro: [x_em_pixels, largura_px, row, vel_px_por_frame]
    # ---------------------------
    cars = []

    def spawn_cars():
        nonlocal cars
        cars = []
        for row in ROAD_ROWS:
            direction = random.choice([-1, 1])
            base_speed = random.uniform(1.5, 3.0)
            # cria alguns carros espalhados
            for i in range(4):
                x = random.randint(0, W)
                w = random.randint(40, 70)
                vx = base_speed * direction
                cars.append([x, row, w, vx])

    spawn_cars()

    running = True
    total_time = 0.0

    while running:
        dt = clock.tick(60) / 1000.0
        total_time += dt
        move_timer -= dt
        if move_timer < 0:
            move_timer = 0

        # ---------------------------
        # EVENTOS DA JANELA
        # ---------------------------
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                running = False  # volta ao menu

        # ---------------------------
        # JOYSTICK
        # ---------------------------
        jx = js.jx  # -1 esquerda, 1 direita
        jy = js.jy  # -1 cima, 1 baixo
        btn = js.btn

        # Botão: pausa / retorno
        if btn == 1:
            btn_frames += 1
        else:
            # clique curto
            if 1 <= btn_frames <= 30 and not game_over:
                paused = not paused
            # clique curto em game over -> reinicia o jogo
            if 1 <= btn_frames <= 30 and game_over:
                game_over = False
                lives = PLAYER_LIVES
                score = 0
                player_col, player_row = reset_player()
                spawn_cars()
            btn_frames = 0

        # segurar ~2s -> volta pro menu
        if btn_frames >= 120:
            running = False

        # ---------------------------
        # MOVIMENTO DO JOGADOR (grid)
        # ---------------------------
        if not paused and not game_over:
            moved = False
            if move_timer == 0:
                if jx == -1:
                    if player_col > 0:
                        player_col -= 1
                        moved = True
                elif jx == 1:
                    if player_col < COLS - 1:
                        player_col += 1
                        moved = True

                if jy == -1:
                    if player_row > 0:
                        player_row -= 1
                        moved = True
                elif jy == 1:
                    if player_row < ROWS - 1:
                        player_row += 1
                        moved = True

            if moved:
                move_timer = MOVE_COOLDOWN

        # ---------------------------
        # FÍSICA DOS CARROS
        # ---------------------------
        if not paused and not game_over:
            for car in cars:
                car[0] += car[3]  # x += vx
                # Wrapping dos carros
                if car[3] > 0 and car[0] > W + 50:
                    car[0] = -50
                elif car[3] < 0 and car[0] < -50:
                    car[0] = W + 50

            # ---------------------------
            # COLISÃO JOGADOR x CARRO
            # ---------------------------
            px = player_col * CELL
            py = player_row * CELL
            frog_rect = pygame.Rect(px + 2, py + 2, CELL - 4, CELL - 4)

            hit = False
            for x, row, w, vx in cars:
                if row == player_row:
                    car_rect = pygame.Rect(int(x), row * CELL, w, CELL)
                    if frog_rect.colliderect(car_rect):
                        hit = True
                        break

            if hit:
                lives -= 1
                if lives <= 0:
                    game_over = True
                # volta pra posição inicial
                player_col, player_row = reset_player()

            # ---------------------------
            # CHEGOU NA META?
            # ---------------------------
            if player_row <= GOAL_ROW and not game_over:
                score += 1
                player_col, player_row = reset_player()
                # Aumenta levemente a "dificuldade" na próxima
                for car in cars:
                    car[3] *= 1.1

        # ---------------------------
        # DESENHO
        # ---------------------------
        screen.fill((0, 0, 0))

        # ÁREA DE META
        pygame.draw.rect(
            screen, (0, 80, 150),
            (0, GOAL_ROW * CELL, W, CELL)
        )

        # ÁREAS DE RUA
        for r in ROAD_ROWS:
            pygame.draw.rect(
                screen, (40, 40, 40),
                (0, r * CELL, W, CELL)
            )

        # ÁREA DE INÍCIO
        pygame.draw.rect(
            screen, (0, 100, 0),
            (0, START_ROW * CELL, W, CELL)
        )

        # Carros
        for x, row, w, vx in cars:
            color = (200, 0, 0) if vx > 0 else (255, 150, 0)
            pygame.draw.rect(
                screen,
                color,
                (int(x), row * CELL + 4, w, CELL - 8)
            )

        # Frog
        px = player_col * CELL
        py = player_row * CELL
        pygame.draw.rect(
            screen,
            (0, 255, 0),
            (px + 2, py + 2, CELL - 4, CELL - 4)
        )
        # olhos :)
        pygame.draw.circle(screen, (0, 0, 0), (px + CELL//3, py + CELL//3), 2)
        pygame.draw.circle(screen, (0, 0, 0), (px + 2*CELL//3, py + CELL//3), 2)

        # HUD
        hud = font.render(f"Pontos: {score}   Vidas: {lives}", True, (255, 255, 255))
        screen.blit(hud, (10, 10))

        inst = font.render("Curto: pausa / restart | Segure: menu", True, (180,180,180))
        screen.blit(inst, (10, H - 28))

        # PAUSA
        if paused and not game_over:
            ptxt = font_big.render("PAUSADO", True, (255, 255, 0))
            screen.blit(ptxt, (W // 2 - ptxt.get_width() // 2,
                               H // 2 - ptxt.get_height()))

        # GAME OVER
        if game_over:
            gotxt = font_big.render("GAME OVER", True, (255, 80, 80))
            inst2 = font.render("Clique curto: reinicia | Segure: menu", True, (220, 220, 220))
            screen.blit(gotxt, (W // 2 - gotxt.get_width() // 2, H // 2 - 50))
            screen.blit(inst2, (W // 2 - inst2.get_width() // 2, H // 2 + 5))

        pygame.display.flip()

    # fim → volta ao menu
    return
