import pygame
import sys
import random

# Tela
W, H = 1280, 720

# Tamanho dos blocos
BRICK_ROWS = 6
BRICK_COLS = 10
BRICK_W = W // BRICK_COLS
BRICK_H = 20

# Paddle
PADDLE_W = 80
PADDLE_H = 12
PADDLE_Y = H - 30
PADDLE_SPEED = 6

# Bola
BALL_SIZE = 10
BALL_SPEED = 4


def run(js):
    pygame.display.set_caption("ARKANOID - ESP32 ARCADE")
    screen = pygame.display.set_mode((W, H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 32)
    font_big = pygame.font.SysFont(None, 48)

    # Criar blocos
    bricks = []
    colors = [(255,60,60), (255,128,0), (255,200,0), (0,180,255), (0,255,128), (200,0,255)]
    for row in range(BRICK_ROWS):
        for col in range(BRICK_COLS):
            rect = pygame.Rect(col * BRICK_W, 80 + row * BRICK_H, BRICK_W - 2, BRICK_H - 2)
            bricks.append((rect, colors[row % len(colors)]))

    # Paddle
    paddle_x = W // 2 - PADDLE_W // 2

    # Bola
    ball_x = W // 2
    ball_y = H // 2
    ball_vx = BALL_SPEED * (1 if random.random() < 0.5 else -1)
    ball_vy = -BALL_SPEED

    score = 0
    paused = False
    game_over = False
    btn_frames = 0

    running = True
    while running:
        dt = clock.tick(60)

        # Eventos de janela
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                running = False

        # ----------------------
        # JOYSTICK
        # ----------------------
        jx = js.jx   # -1 esquerda / 1 direita
        btn = js.btn

        # Botão: pausa / return
        if btn == 1:
            btn_frames += 1
        else:
            if 1 <= btn_frames <= 30 and not game_over:
                paused = not paused
            btn_frames = 0

        # segurou 2s → volta menu
        if btn_frames >= 120:
            running = False

        # ----------------------
        # MOVIMENTO PADDLE
        # ----------------------
        if not paused and not game_over:
            paddle_x += jx * PADDLE_SPEED
            paddle_x = max(0, min(W - PADDLE_W, paddle_x))

        # ----------------------
        # FÍSICA DA BOLA
        # ----------------------
        if not paused and not game_over:
            ball_x += ball_vx
            ball_y += ball_vy

            # colisões paredes
            if ball_x < 0:
                ball_x = 0
                ball_vx *= -1
            if ball_x + BALL_SIZE > W:
                ball_x = W - BALL_SIZE
                ball_vx *= -1

            if ball_y < 0:
                ball_y = 0
                ball_vy *= -1

            # paddle
            paddle_rect = pygame.Rect(paddle_x, PADDLE_Y, PADDLE_W, PADDLE_H)
            ball_rect = pygame.Rect(ball_x, ball_y, BALL_SIZE, BALL_SIZE)

            if ball_rect.colliderect(paddle_rect):
                ball_vy = -abs(ball_vy)
                # efeito de controle — rebate mais forte dependendo do ponto
                hit_pos = (ball_x + BALL_SIZE/2) - (paddle_x + PADDLE_W/2)
                ball_vx = hit_pos * 0.15

            # blocos
            remove_list = []
            for rect, color in bricks:
                if ball_rect.colliderect(rect):
                    remove_list.append((rect, color))
                    score += 1
                    ball_vy *= -1
                    break
            for r in remove_list:
                bricks.remove(r)

            # Perdeu
            if ball_y > H:
                game_over = True

            # Ganhou
            if len(bricks) == 0:
                game_over = True

        # ----------------------
        # DESENHO
        # ----------------------
        screen.fill((0, 0, 0))

        # BRICKS
        for rect, color in bricks:
            pygame.draw.rect(screen, color, rect)

        # PADDLE
        pygame.draw.rect(screen, (255, 255, 255),
                         (paddle_x, PADDLE_Y, PADDLE_W, PADDLE_H))

        # BALL
        pygame.draw.rect(screen, (255, 255, 255),
                         (ball_x, ball_y, BALL_SIZE, BALL_SIZE))

        # SCORE
        txt = font.render(f"Score: {score}", True, (255, 255, 255))
        screen.blit(txt, (10, 10))

        # PAUSA
        if paused and not game_over:
            ptxt = font_big.render("PAUSADO", True, (255, 255, 0))
            screen.blit(ptxt, (W // 2 - ptxt.get_width() // 2,
                               H // 2 - ptxt.get_height()))

        # GAME OVER
        if game_over:
            gotxt = font_big.render("GAME OVER!", True, (255, 100, 100))
            inst = font.render("Segure o botão para voltar ao menu", True, (220, 220, 220))
            screen.blit(gotxt, (W // 2 - gotxt.get_width() // 2, H // 2 - 40))
            screen.blit(inst, (W // 2 - inst.get_width() // 2, H // 2 + 10))

        pygame.display.flip()

    return
