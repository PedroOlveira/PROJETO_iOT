import pygame
import sys
import random

W, H = 1280, 720

# Física do pássaro
GRAVITY = 0.35
JUMP_STRENGTH = -6.5

# Tubos
PIPE_W = 60
PIPE_GAP = 170 
PIPE_SPEED = 3
PIPE_INTERVAL = 150

# Configuração dos canos móveis
PIPE_V_SPEED = 2.0        # Velocidade vertical
MOVING_PIPE_FREQ = 15     # A cada quantos canos aparece um móvel?

def run(js):
    pygame.mixer.init()
    
    pygame.display.set_caption("FLAPPY BIRD - ESP32 ARCADE")
    screen = pygame.display.set_mode((W, H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 48)

    # --- CARREGAMENTO DE ASSETS ---
    usar_imagens = False
    usar_sons = False
    
    try:
        bg_img = pygame.image.load('background.png').convert()
        bg_img = pygame.transform.scale(bg_img, (W, H))
        
        bird_img_original = pygame.image.load('bird.png').convert_alpha()
        bird_img_original = pygame.transform.scale(bird_img_original, (45, 32)) 
        
        pipe_img_original = pygame.image.load('pipe.png').convert_alpha()
        pipe_img_original = pygame.transform.scale(pipe_img_original, (PIPE_W, pipe_img_original.get_height()))
        
        usar_imagens = True
        print("Imagens carregadas!")
    except FileNotFoundError:
        print("Imagens não encontradas. Usando gráficos manuais.")

    try:
        sound_point = pygame.mixer.Sound('point.mp3')
        sound_hit = pygame.mixer.Sound('hit.mp3')
        usar_sons = True
        print("Sons carregados!")
    except FileNotFoundError:
        print("Sons não encontrados.")

    # Estado inicial
    bird_x = 120
    bird_y = H // 2
    bird_vy = 0

    pipes = [] 
    score = 0

    # Contadores
    frame_counter = 0
    pipes_created_count = 0 # Conta quantos canos já criamos para saber a hora do "Boss"

    paused = False
    dead = False 

    btn_frames = 0 
    running = True

    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit(0)
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                running = False 

        jy = js.jy
        btn = js.btn

        if btn == 1: btn_frames += 1
        else:
           if 1 <= btn_frames <= 30: paused = not paused
           btn_frames = 0
        if btn_frames >= 120: running = False

        if not paused:
            if jy == -1: bird_vy = JUMP_STRENGTH
            
            bird_vy += GRAVITY
            bird_y += bird_vy

            if bird_y < 0: bird_y = 0; bird_vy = 0
            if bird_y > H: 
                if not dead and usar_sons: sound_hit.play()
                running = False

            # ---- GERAR TUBOS ----
            frame_counter += 1
            if frame_counter >= PIPE_INTERVAL:
                frame_counter = 0
                gap_y = random.randint(150, H - 150)
                
                # Incrementa o contador de canos criados
                pipes_created_count += 1
                
                # LÓGICA DO CANO MÓVEL:
                # Se o número do cano for múltiplo da frequência (ex: 15, 30, 45...)
                if pipes_created_count % MOVING_PIPE_FREQ == 0:
                    # Sorteia se começa subindo ou descendo
                    dir_y = random.choice([-1, 1]) 
                    print(f"Cuidado! O cano {pipes_created_count} é móvel!") # Debug no console
                else:
                    # Fica parado (velocidade vertical 0)
                    dir_y = 0
                
                pipes.append([W, gap_y, dir_y]) 

            # ---- MOVER TUBOS ----
            for p in pipes:
                p[0] -= PIPE_SPEED # Move esquerda
                
                # Se dir_y for 0, isso aqui não faz nada (cano parado)
                # Se for 1 ou -1, ele move
                p[1] += p[2] * PIPE_V_SPEED

                # Colisão vertical (Bate e Volta) apenas se for cano móvel (dir != 0)
                if p[2] != 0:
                    if p[1] < 100:
                        p[1] = 100
                        p[2] = 1 # Desce
                    elif p[1] > H - 100:
                        p[1] = H - 100
                        p[2] = -1 # Sobe

            pipes = [p for p in pipes if p[0] > -PIPE_W]

            # Colisões
            hitbox_size = 24
            bird_rect = pygame.Rect(bird_x - hitbox_size//2, bird_y - hitbox_size//2, hitbox_size, hitbox_size)

            for x, gap_y, _ in pipes:
                top_rect = pygame.Rect(x, 0, PIPE_W, gap_y - PIPE_GAP // 2)
                bottom_rect = pygame.Rect(x, gap_y + PIPE_GAP // 2, PIPE_W, H)

                if bird_rect.colliderect(top_rect) or bird_rect.colliderect(bottom_rect):
                    if not dead:
                        if usar_sons: sound_hit.play()
                        dead = True
                    running = False 

                if x + PIPE_W < bird_x and x + PIPE_W + PIPE_SPEED >= bird_x:
                    score += 1
                    if usar_sons: sound_point.play()

        # ---- DESENHO ----
        if usar_imagens:
            screen.blit(bg_img, (0, 0))
        else:
            screen.fill((135, 206, 235))

        # Loop de desenho
        for x, gap_y, _ in pipes:
            if usar_imagens:
                top_pipe_img = pygame.transform.flip(pipe_img_original, False, True)
                top_pipe_img = pygame.transform.scale(top_pipe_img, (PIPE_W, int(gap_y - PIPE_GAP // 2)))
                screen.blit(top_pipe_img, (x, 0))

                bottom_pipe_img = pygame.transform.scale(pipe_img_original, (PIPE_W, int(H - (gap_y + PIPE_GAP // 2))))
                screen.blit(bottom_pipe_img, (x, gap_y + PIPE_GAP // 2))
            else:
                pygame.draw.rect(screen, (34, 139, 34), (x, 0, PIPE_W, gap_y - PIPE_GAP // 2))
                pygame.draw.rect(screen, (0, 100, 0), (x, 0, PIPE_W, gap_y - PIPE_GAP // 2), 3)
                pygame.draw.rect(screen, (34, 139, 34), (x, gap_y + PIPE_GAP // 2, PIPE_W, H))
                pygame.draw.rect(screen, (0, 100, 0), (x, gap_y + PIPE_GAP // 2, PIPE_W, H), 3)

        if usar_imagens:
            angle = -bird_vy * 3 
            rotated_bird = pygame.transform.rotozoom(bird_img_original, angle, 1)
            bird_draw_rect = rotated_bird.get_rect(center=(bird_x, bird_y))
            screen.blit(rotated_bird, bird_draw_rect)
        else:
            pygame.draw.circle(screen, (255, 215, 0), (int(bird_x), int(bird_y)), 15) 

        txt = font.render(str(score), True, (255, 255, 255))
        txt_shadow = font.render(str(score), True, (0, 0, 0))
        screen.blit(txt_shadow, (W // 2 - txt.get_width() // 2 + 2, 12))
        screen.blit(txt, (W // 2 - txt.get_width() // 2, 10))

        if paused:
            ptxt = font.render("PAUSADO", True, (255, 255, 0))
            screen.blit(ptxt, (W // 2 - ptxt.get_width() // 2, H // 2 - 20))

        pygame.display.flip()
        clock.tick(60)
    return