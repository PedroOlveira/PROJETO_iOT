import pygame
import sys
import random

# Tela
W, H = 1280, 720

# Nave do jogador
PLAYER_W = 40
PLAYER_H = 20
PLAYER_Y = H - 40
PLAYER_SPEED = 5

# Tiros do jogador
BULLET_W = 4
BULLET_H = 10
BULLET_SPEED = 8
SHOT_INTERVAL = 0.2  # segundos entre tiros

# Inimigos
ENEMY_W = 30
ENEMY_H = 20
ENEMY_SPEED_MIN = 1.5
ENEMY_SPEED_MAX = 3.0
ENEMY_SPAWN_INTERVAL = 0.8  # segundos

PLAYER_LIVES = 3


def run(js):
    pygame.display.set_caption("SPACE SHOOTER - ESP32 ARCADE")
    screen = pygame.display.set_mode((W, H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 28)
    font_big = pygame.font.SysFont(None, 48)

    # Estado inicial
    player_x = W // 2 - PLAYER_W // 2
    lives = PLAYER_LIVES
    score = 0

    bullets = []   # cada bullet = [x, y]
    enemies = []   # cada enemy  = [x, y, vy]

    last_shot_time = 0.0
    last_spawn_time = 0.0

    btn_frames = 0
    game_over = False

    running = True
    total_time = 0.0

    while running:
        dt = clock.tick(60) / 1000.0  # delta em segundos
        total_time += dt

        # Eventos da janela
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit(0)
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                running = False  # volta pro menu

        # ----------------------
        # LEITURA DO JOYSTICK
        # ----------------------
        jx = js.jx   # -1 esquerda / 1 direita / 0 neutro
        btn = js.btn

        # Botão: segurar para voltar ao menu
        if btn == 1:
            btn_frames += 1
        else:
            btn_frames = 0

        if btn_frames >= 120:  # ~2s segurando
            running = False

        # ----------------------
        # LÓGICA (se não game_over)
        # ----------------------
        if not game_over:
            # Movimento da nave
            player_x += jx * PLAYER_SPEED
            player_x = max(0, min(W - PLAYER_W, player_x))

            # Tiro (auto-fire enquanto segura o botão)
            if btn == 1 and total_time - last_shot_time > SHOT_INTERVAL:
                last_shot_time = total_time
                bx = player_x + PLAYER_W // 2 - BULLET_W // 2
                by = PLAYER_Y
                bullets.append([bx, by])

            # Spawn de inimigos
            if total_time - last_spawn_time > ENEMY_SPAWN_INTERVAL:
                last_spawn_time = total_time
                ex = random.randint(0, W - ENEMY_W)
                ey = -ENEMY_H
                vy = random.uniform(ENEMY_SPEED_MIN, ENEMY_SPEED_MAX)
                enemies.append([ex, ey, vy])

            # Atualizar tiros
            for b in bullets:
                b[1] -= BULLET_SPEED
            bullets = [b for b in bullets if b[1] + BULLET_H > 0]

            # Atualizar inimigos
            for en in enemies:
                en[1] += en[2]

            # Verificar colisões tiro x inimigo
            new_enemies = []
            for ex, ey, vy in enemies:
                enemy_rect = pygame.Rect(ex, ey, ENEMY_W, ENEMY_H)
                hit = False
                for b in bullets:
                    bullet_rect = pygame.Rect(b[0], b[1], BULLET_W, BULLET_H)
                    if bullet_rect.colliderect(enemy_rect):
                        hit = True
                        score += 10
                        b[1] = -999  # marca tiro para remoção
                        break
                if not hit:
                    new_enemies.append([ex, ey, vy])
            enemies = new_enemies
            bullets = [b for b in bullets if b[1] > -100]

            # Verificar colisão inimigo x jogador ou saída da tela
            player_rect = pygame.Rect(player_x, PLAYER_Y, PLAYER_W, PLAYER_H)
            new_enemies = []
            for ex, ey, vy in enemies:
                enemy_rect = pygame.Rect(ex, ey, ENEMY_W, ENEMY_H)
                if enemy_rect.colliderect(player_rect) or ey > H:
                    lives -= 1
                    if lives <= 0:
                        game_over = True
                else:
                    new_enemies.append([ex, ey, vy])
            enemies = new_enemies

        # ----------------------
        # DESENHO
        # ----------------------
        screen.fill((5, 5, 20))

        # Estrelas de fundo fake
        for i in range(60):
            sx = (i * 37 + int(total_time * 50)) % W
            sy = (i * 73 + int(total_time * 80)) % H
            screen.fill((255, 255, 255), (sx, sy, 1, 1))

        # Nave do jogador
        pygame.draw.rect(
            screen,
            (0, 200, 255),
            (player_x, PLAYER_Y, PLAYER_W, PLAYER_H)
        )
        # "bico" da nave
        pygame.draw.polygon(
            screen,
            (0, 255, 200),
            [
                (player_x + PLAYER_W // 2, PLAYER_Y - 8),
                (player_x + 5, PLAYER_Y),
                (player_x + PLAYER_W - 5, PLAYER_Y)
            ]
        )

        # Tiros
        for bx, by in bullets:
            pygame.draw.rect(screen, (255, 255, 0), (bx, by, BULLET_W, BULLET_H))

        # Inimigos
        for ex, ey, vy in enemies:
            pygame.draw.rect(screen, (255, 80, 80), (ex, ey, ENEMY_W, ENEMY_H))
            pygame.draw.rect(screen, (255, 200, 200), (ex+6, ey+4, ENEMY_W-12, ENEMY_H-8))

        # HUD
        hud = font.render(f"Score: {score}   Vidas: {lives}", True, (255, 255, 255))
        screen.blit(hud, (10, 10))

        inst = font.render("Segure o botao para voltar ao menu", True, (180, 180, 180))
        screen.blit(inst, (10, H - 28))

        # Game Over
        if game_over:
            gotxt = font_big.render("GAME OVER", True, (255, 80, 80))
            screen.blit(gotxt, (W//2 - gotxt.get_width()//2, H//2 - 40))
            small = font.render("Segure o botao para voltar ao menu", True, (220, 220, 220))
            screen.blit(small, (W//2 - small.get_width()//2, H//2 + 5))

        pygame.display.flip()

    # Sai do jogo → volta pro menu
    return
