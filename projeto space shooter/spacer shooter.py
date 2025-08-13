import pygame
import cv2
import mediapipe as mp
import sys
import random
import socket

# Inicializar o pygame
pygame.init()

# Configurações da tela
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Shooter - Controle Facial")

# Cores
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)

# FPS do jogo
clock = pygame.time.Clock()
FPS = 60

# Configurações do Mediapipe
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(refine_landmarks=True)

# Configuração do servidor Socket
HOST = '192.168.137.1'  # IP local
PORT = 5555       # Porta de comunicação

server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.bind((HOST, PORT))
server_socket.listen(1)
print("Aguardando conexão do cliente...")

conn, addr = server_socket.accept()
print(f"Conexão estabelecida com {addr}")



player_image = pygame.image.load("spaceship.png")  # Caminho para a imagem da nave
player_image = pygame.transform.scale(player_image, (50, 50))  # Ajusta o tamanho da nave

# Classe do jogador com imagem
class Player(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = player_image  # Usando a imagem da nave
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

# Loop principal do jogo
def main():
    global score
    running = True
    cap = cv2.VideoCapture(0)

    while running:
        clock.tick(FPS)
        screen.fill(BLACK)

        # Capturar quadro da câmera
        ret, frame = cap.read()
        if not ret:
            print("Erro ao acessar a câmera.")
            break

        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(rgb_frame)

        move_direction = "none"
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

        # Enviar dados para o cliente Unity
        data_to_send = f"{move_direction},{int(smile_detected)}\n"
        conn.sendall(data_to_send.encode())

        # Atualizar jogador
        player_group.update(move_direction)

        # Atirar ao sorrir
        if smile_detected:
            player.shoot()

        # Atualizar projéteis e inimigos
        bullets.update()
        enemies.update()

        # Verificar colisões
        hits = pygame.sprite.groupcollide(enemies, bullets, True, True)
        for hit in hits:
            score += 10
            new_enemy = Enemy(enemy_speed)
            enemies.add(new_enemy)
            update_enemy_speed()

        if pygame.sprite.spritecollide(player, enemies, False):
            running = False

        # Desenhar na tela
        player_group.draw(screen)
        bullets.draw(screen)
        enemies.draw(screen)

        # Atualizar a tela
        pygame.display.flip()

        # Eventos do jogo
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

    cap.release()
    conn.close()
    cv2.destroyAllWindows()
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
