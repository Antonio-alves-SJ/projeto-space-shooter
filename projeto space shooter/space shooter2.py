import pygame
import cv2
import mediapipe as mp
import sys
import random

# Inicializar o pygame
pygame.init()

# Configurações da tela
WIDTH, HEIGHT = 1000, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Shooter - Controle Facial")

# Cores
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)

# FPS do jogo
clock = pygame.time.Clock()
FPS = 200
# Configurações do Mediapipe
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True)

# Carregar imagens
background_image = pygame.image.load("background.png")  # Substitua pelo caminho correto
background_image = pygame.transform.scale(background_image, (WIDTH, HEIGHT))

player_image = pygame.image.load("player.png")  # Substitua pelo caminho correto
player_image = pygame.transform.scale(player_image, (50, 50))  # Ajuste o tamanho conforme necessário

# Classe do jogador
class Player(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = player_image  # Substituir o retângulo pela imagem
        self.rect = self.image.get_rect()
        self.rect.center = (WIDTH // 2, HEIGHT - 50)
        self.speed = 5

    def update(self, move_direction):
        if move_direction == "left" and self.rect.left > 0:
            self.rect.x -= self.speed
        if move_direction == "right" and self.rect.right < WIDTH:
            self.rect.x += self.speed

    def shoot(self):
        bullet = Bullet(self.rect.centerx, self.rect.top)
        bullets.add(bullet)

# Classe do projétil
class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = pygame.Surface((10, 20))
        self.image.fill(YELLOW)
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.speed = -7

    def update(self):
        self.rect.y += self.speed
        if self.rect.bottom < 0:
            self.kill()

# Classe do inimigo
class Enemy(pygame.sprite.Sprite):
    def __init__(self, speed):
        super().__init__()
        self.image = pygame.Surface((50, 50))
        self.image.fill(RED)
        self.rect = self.image.get_rect()
        self.rect.x = random.randint(0, WIDTH - self.rect.width)
        self.rect.y = random.randint(-100, -40)
        self.speed = speed

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:
            self.rect.x = random.randint(0, WIDTH - self.rect.width)
            self.rect.y = random.randint(-100, -40)

# Grupos de sprites
player = Player()
player_group = pygame.sprite.GroupSingle(player)
bullets = pygame.sprite.Group()
enemies = pygame.sprite.Group()

# Pontuação inicial
score = 0
enemy_speed = 2

# Variável para controlar o disparo
can_shoot = True
shoot_delay = 500  # Em milissegundos
last_shot_time = pygame.time.get_ticks()

# Função para atualizar a velocidade dos inimigos
def update_enemy_speed():
    global enemy_speed
    enemy_speed = 2 + score // 50  # Incrementa a velocidade a cada 50 pontos
    for enemy in enemies:
        enemy.speed = enemy_speed

# Gerar inimigos
def create_enemies():
    for _ in range(8):
        enemy = Enemy(enemy_speed)
        enemies.add(enemy)

create_enemies()

# Função para exibir a pontuação
def display_score():
    font = pygame.font.Font(None, 36)
    score_text = font.render(f"Pontuação: {score}", True, WHITE)
    screen.blit(score_text, (10, 10))

# Tela de Game Over
def game_over_screen(final_score):
    screen.fill(BLACK)
    font = pygame.font.Font(None, 74)
    game_over_text = font.render("GAME OVER", True, RED)
    score_text = font.render(f"Pontuação Final: {final_score}", True, WHITE)

    screen.blit(game_over_text, (WIDTH // 4, HEIGHT // 3))
    screen.blit(score_text, (WIDTH // 4, HEIGHT // 2))

    pygame.display.flip()
    pygame.time.wait(3000)  # Espera 3 segundos antes de fechar o jogo

# Loop principal do jogo
def main():
    global score, can_shoot, last_shot_time
    running = False
    cap = cv2.VideoCapture(0)

    # Tela de início
    while not running:
        screen.fill(BLACK)
        font = pygame.font.Font(None, 74)
        title_text = font.render("Pressione 'S' para iniciar", True, WHITE)
        screen.blit(title_text, (WIDTH // 4, HEIGHT // 3))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_s:
                    running = True

        pygame.display.flip()
        clock.tick(FPS)

    # Início do jogo
    while running:
        clock.tick(FPS)
        screen.blit(background_image, (0, 0))  # Desenha o fundo

        # Capturar quadro da câmera
        ret, frame = cap.read()
        if not ret:
            print("Erro ao acessar a câmera.")
            break

        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(rgb_frame)

        move_direction = None
        smile_detected = False

        # Processar pontos do rosto
        if results.multi_face_landmarks:
            for face_landmarks in results.multi_face_landmarks:
                nose = face_landmarks.landmark[1]

                left_mouth = face_landmarks.landmark[61]
                right_mouth = face_landmarks.landmark[291]

                # Mapeando direção do nariz para mover a nave
                nose_x = nose.x
                if nose_x < 0.4:
                    move_direction = "left"
                elif nose_x > 0.6:
                    move_direction = "right"

                # Detectar sorriso
                mouth_distance = right_mouth.x - left_mouth.x
                if mouth_distance > 0.05:
                    smile_detected = True

        # Atualizar jogador
        player_group.update(move_direction)

        # Atirar ao sorrir (com controle de tempo)
        if smile_detected and can_shoot:
            player.shoot()
            can_shoot = False
            last_shot_time = pygame.time.get_ticks()

        # Verificar se já passou o tempo de delay para permitir outro disparo
        if not can_shoot and pygame.time.get_ticks() - last_shot_time > shoot_delay:
            can_shoot = True

        # Atualizar projéteis e inimigos
        bullets.update()
        enemies.update()

        # Verificar colisões
        hits = pygame.sprite.groupcollide(enemies, bullets, True, True)
        for hit in hits:
            score += 10  # Incrementa a pontuação por cada abate
            new_enemy = Enemy(enemy_speed)
            enemies.add(new_enemy)
            update_enemy_speed()  # Atualizar a velocidade dos inimigos

        if pygame.sprite.spritecollide(player, enemies, False):
            running = False  # Termina o jogo

        # Desenhar na tela
        player_group.draw(screen)
        bullets.draw(screen)
        enemies.draw(screen)

        # Exibir pontuação
        display_score()

        # Mostrar vídeo da câmera (opcional)
        cv2.imshow("Controle Facial", frame)

        # Atualizar a tela
        pygame.display.flip()

        # Eventos do jogo
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    # Exibir tela de Game Over
    game_over_screen(score)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
