import pygame
import sys

# Configurações da tela e do jogo
W, H = 1280, 720
PADDLE_W = 8
PADDLE_H = 80
BALL_R = 6

PADDLE_SPEED = 4
BALL_SPEED_X = 3
BALL_SPEED_Y = 2

def run(js):
    """
    js: instância de JoystickState vinda do main_menu
    atributos:
      js.jx -> -1,0,1 (horizontal, não usado aqui)
      js.jy -> -1,0,1 (vertical)
      js.btn -> 0 ou 1 (botão pressionado)
    """
    pygame.display.set_caption("PONG - ESP32 ARCADE")
    screen = pygame.display.set_mode((W, H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 48)

    # Estado inicial
    ball_x = W // 2
    ball_y = H // 2
    vx = BALL_SPEED_X
    vy = BALL_SPEED_Y

    p1_y = H // 2
    p2_y = H // 2

    score1 = 0
    score2 = 0

    paused = False
    btn_frames = 0  # para detectar clique curto x segurar

    running = True
    while running:
        # Eventos de janela (fechar / ESC volta pro menu)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                running = False  # volta pro menu

        # Leitura do joystick
        jy = js.jy
        btn = js.btn

        # Controle de botão:
        # - clique curto: alterna pausa
        # - segurar (2s aprox) -> sair pro menu
        if btn == 1:
            btn_frames += 1
        else:
            # se soltou e foi um toque rápido, alterna pausa
            if 1 <= btn_frames <= 30:
                paused = not paused
            btn_frames = 0

        # segurar o botão por ~2 segundos (120 frames a 60 FPS) -> volta pro menu
        if btn_frames >= 120:
            running = False  # sai do jogo e volta ao menu

        if not paused:
            # Player 1 – joystick (esquerda)
            if jy == -1:
                p1_y -= PADDLE_SPEED
            elif jy == 1:
                p1_y += PADDLE_SPEED

            p1_y = max(PADDLE_H // 2, min(H - PADDLE_H // 2, p1_y))

            # Player 2 – "IA" simples (segue a bola)
            if ball_y < p2_y:
                p2_y -= 2
            elif ball_y > p2_y:
                p2_y += 2

            p2_y = max(PADDLE_H // 2, min(H - PADDLE_H // 2, p2_y))

            # Movimento da bola
            ball_x += vx
            ball_y += vy

            # Colisão com as bordas superior e inferior
            if ball_y <= BALL_R or ball_y >= H - BALL_R:
                vy = -vy

            # Colisão com o paddle da esquerda (Player 1)
            if (ball_x - BALL_R <= 20 and
                p1_y - PADDLE_H // 2 < ball_y < p1_y + PADDLE_H // 2):
                vx = abs(vx)

            # Colisão com o paddle da direita (Player 2)
            if (ball_x + BALL_R >= W - 20 and
                p2_y - PADDLE_H // 2 < ball_y < p2_y + PADDLE_H // 2):
                vx = -abs(vx)

            # Pontuação
            if ball_x < 0:
                score2 += 1
                ball_x = W // 2
                ball_y = H // 2
                vx = BALL_SPEED_X
                vy = BALL_SPEED_Y

            if ball_x > W:
                score1 += 1
                ball_x = W // 2
                ball_y = H // 2
                vx = -BALL_SPEED_X
                vy = BALL_SPEED_Y

        # Desenho
        screen.fill((0, 0, 0))

        # Bola
        pygame.draw.circle(screen, (255, 255, 255), (int(ball_x), int(ball_y)), BALL_R)

        # Paddles
        pygame.draw.rect(
            screen, (255, 255, 255),
            (20 - PADDLE_W // 2, int(p1_y) - PADDLE_H // 2, PADDLE_W, PADDLE_H)
        )
        pygame.draw.rect(
            screen, (255, 255, 255),
            (W - 20 - PADDLE_W // 2, int(p2_y) - PADDLE_H // 2, PADDLE_W, PADDLE_H)
        )

        # Placar
        txt = font.render(f"{score1} : {score2}", True, (255, 255, 255))
        screen.blit(txt, (W // 2 - txt.get_width() // 2, 10))

        # Indicador de pausa
        if paused:
            ptxt = font.render("PAUSADO", True, (255, 255, 0))
            screen.blit(ptxt, (W // 2 - ptxt.get_width() // 2, H // 2 - 20))

        pygame.display.flip()
        clock.tick(60)

    # Sai do jogo -> volta para o menu (run_menu continua)
    return
