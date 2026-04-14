"""
2D 자동 전투 시뮬레이터 (Auto Battle Simulator) - Enhanced
==========================================================
- 캐릭터 이미지 자동 로드 (characters/ 폴더)
- 팔 컴포넌트 + 공격 애니메이션
- 사운드 시스템 (sounds/ 폴더)
- 대각선 이동 + 벽 바운싱
- 삼각함수 기반 유도 투사체
"""

import pygame
import math
import random
import sys
import os

# ═══════════════════════════════════════════════════
# 상수 정의 (Constants)
# ═══════════════════════════════════════════════════

SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
FPS = 60

# 색상 정의
COLOR_BG = (15, 15, 25)
COLOR_BG_GRID = (25, 25, 40)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_RED = (255, 60, 60)
COLOR_BLUE = (60, 120, 255)
COLOR_YELLOW = (255, 220, 50)
COLOR_GREEN = (80, 220, 80)
COLOR_HP_BG = (40, 40, 50)
COLOR_HP_RED = (220, 50, 50)
COLOR_HP_BLUE = (50, 130, 220)
COLOR_HP_BORDER = (80, 80, 100)

# 플레이어 1 (빨강 계열)
P1_COLOR = (255, 80, 80)
P1_COLOR_DARK = (180, 40, 40)
P1_COLOR_GLOW = (255, 120, 120)
P1_PROJ_COLOR = (255, 100, 60)
P1_PROJ_GLOW = (255, 160, 80)
P1_ARM_COLOR = (255, 100, 100)
P1_ARM_GLOW = (255, 150, 130)

# 플레이어 2 (파랑 계열)
P2_COLOR = (80, 140, 255)
P2_COLOR_DARK = (40, 80, 180)
P2_COLOR_GLOW = (120, 170, 255)
P2_PROJ_COLOR = (60, 140, 255)
P2_PROJ_GLOW = (100, 180, 255)
P2_ARM_COLOR = (100, 150, 255)
P2_ARM_GLOW = (140, 180, 255)

# 캐릭터 설정 (속도 1.5배 적용)
CHAR_SIZE = 32
CHAR_HP = 100
CHAR_ATTACK = 10
CHAR_SPEED = 4.5          # 3 * 1.5
ATTACK_COOLDOWN = 180     # 360도 회전 난사 속도

# 투사체 설정 (속도 1.5배 적용)
PROJ_SPEED = 10.5          # 7 * 1.5
PROJ_SIZE = 6

# 파티클 설정
PARTICLE_COUNT = 10
PARTICLE_LIFETIME = 22

# 팔 설정
ARM_LENGTH = 24
ARM_THICKNESS = 5
ARM_HAND_RADIUS = 5
ARM_ATTACK_DURATION = 28   # 프레임 수

# 에셋 경로
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHARACTERS_DIR = os.path.join(BASE_DIR, "characters")
SOUNDS_DIR = os.path.join(BASE_DIR, "sounds")
WEAPONS_DIR = os.path.join(BASE_DIR, "weapons")

# 지원 이미지 확장자
IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp')


# ═══════════════════════════════════════════════════
# 유틸리티 함수
# ═══════════════════════════════════════════════════

def load_character_image(image_path, diameter):
    """
    캐릭터 이미지를 로드하고 원형으로 자동 변환.
    - 정사각형으로 중앙 크롭
    - 지정 크기로 리사이즈
    - 원형 마스크 적용
    """
    if not image_path or not os.path.exists(image_path):
        return None

    try:
        original = pygame.image.load(image_path).convert_alpha()
        w, h = original.get_size()

        # 정사각형 중앙 크롭
        if w != h:
            crop_size = min(w, h)
            crop_x = (w - crop_size) // 2
            crop_y = (h - crop_size) // 2
            original = original.subsurface(
                pygame.Rect(crop_x, crop_y, crop_size, crop_size)
            )

        # 지정 크기로 스케일
        scaled = pygame.transform.smoothscale(original, (diameter, diameter))

        # 원형 마스크 적용
        result = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        pygame.draw.circle(
            result, (255, 255, 255, 255),
            (diameter // 2, diameter // 2), diameter // 2
        )
        result.blit(scaled, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

        return result
    except Exception as e:
        print(f"[WARNING] 이미지 로드 실패: {image_path} - {e}")
        return None


def find_character_image(player_id):
    """
    characters/ 폴더에서 플레이어 이미지를 자동 탐색.
    player1.png, player1.jpg 등 'player1' 또는 'p1'으로 시작하는 파일 탐색.
    """
    if not os.path.exists(CHARACTERS_DIR):
        return None

    search_prefixes = [f"player{player_id}", f"p{player_id}", f"char{player_id}"]

    for filename in os.listdir(CHARACTERS_DIR):
        name_lower = filename.lower()
        ext = os.path.splitext(name_lower)[1]
        if ext not in IMAGE_EXTENSIONS:
            continue
        name_only = os.path.splitext(name_lower)[0]
        for prefix in search_prefixes:
            if name_only == prefix or name_only.startswith(prefix):
                return os.path.join(CHARACTERS_DIR, filename)

    return None

def load_weapon_image(image_path, size):
    """
    무기 이미지를 로드 (비율을 유지하며 스케일링)
    """
    if not image_path or not os.path.exists(image_path):
        return None

    try:
        original = pygame.image.load(image_path).convert_alpha()
        w, h = original.get_size()
        scale = size / max(w, h)
        scaled = pygame.transform.smoothscale(original, (int(w * scale), int(h * scale)))
        return scaled
    except Exception as e:
        print(f"[WARNING] 무기 이미지 로드 실패: {image_path} - {e}")
        return None

def find_weapon_image(player_id):
    """
    weapons/ 폴더에서 플레이어의 무기 이미지를 자동 탐색.
    weapon1.png, w1.png, gun1.png 등 탐색.
    """
    if not os.path.exists(WEAPONS_DIR):
        return None

    search_prefixes = [f"weapon{player_id}", f"w{player_id}", f"gun{player_id}"]

    for filename in os.listdir(WEAPONS_DIR):
        name_lower = filename.lower()
        ext = os.path.splitext(name_lower)[1]
        if ext not in IMAGE_EXTENSIONS:
            continue
        name_only = os.path.splitext(name_lower)[0]
        for prefix in search_prefixes:
            if name_only == prefix or name_only.startswith(prefix):
                return os.path.join(WEAPONS_DIR, filename)

    return None

def lerp_angle(a, b, t):
    """두 각도 사이를 부드럽게 보간 (최단 경로)"""
    diff = b - a
    # 최단 경로 보정
    while diff > math.pi:
        diff -= 2 * math.pi
    while diff < -math.pi:
        diff += 2 * math.pi
    return a + diff * t


def ease_out_back(t):
    """오버슈트 이징 (탄력적인 공격 느낌)"""
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * pow(t - 1, 3) + c1 * pow(t - 1, 2)


def ease_out_cubic(t):
    """부드러운 감속 이징"""
    return 1 - pow(1 - t, 3)


# ═══════════════════════════════════════════════════
# 사운드 매니저 (Sound Manager)
# ═══════════════════════════════════════════════════

class SoundManager:
    """
    sounds/ 폴더에서 사운드를 자동 로드.
    파일이 없으면 무음으로 작동.
    
    지원 파일:
      - attack1.wav / attack1.ogg : 플레이어 1 공격
      - attack2.wav / attack2.ogg : 플레이어 2 공격
      - hit.wav / hit.ogg         : 피격
      - victory.wav / victory.ogg : 승리
    """

    def __init__(self):
        self.sounds = {}
        self.enabled = False

        try:
            pygame.mixer.init()
            self.enabled = True
        except Exception:
            print("[INFO] 오디오 장치를 초기화할 수 없습니다. 무음 모드로 작동합니다.")
            return

        sound_names = ['attack1', 'attack2', 'hit', 'victory']
        sound_exts = ['.wav', '.ogg', '.mp3']

        for name in sound_names:
            for ext in sound_exts:
                path = os.path.join(SOUNDS_DIR, name + ext)
                if os.path.exists(path):
                    try:
                        self.sounds[name] = pygame.mixer.Sound(path)
                        print(f"[OK] 사운드 로드: {name}{ext}")
                    except Exception as e:
                        print(f"[WARNING] 사운드 로드 실패: {path} - {e}")
                    break

    def play(self, name):
        """사운드 재생 (파일이 없으면 무시)"""
        if self.enabled and name in self.sounds:
            self.sounds[name].play()


# ═══════════════════════════════════════════════════
# 파티클 클래스 (Particle Effects)
# ═══════════════════════════════════════════════════

class Particle:
    """피격 시 발생하는 파티클 이펙트"""

    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2.0, 6.0)
        self.dx = math.cos(angle) * speed
        self.dy = math.sin(angle) * speed
        self.color = color
        self.lifetime = PARTICLE_LIFETIME
        self.max_lifetime = PARTICLE_LIFETIME
        self.size = random.uniform(2, 6)

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.dx *= 0.94
        self.dy *= 0.94
        self.lifetime -= 1

    def draw(self, surface):
        if self.lifetime <= 0:
            return
        alpha_ratio = self.lifetime / self.max_lifetime
        r = min(255, int(self.color[0] * alpha_ratio))
        g = min(255, int(self.color[1] * alpha_ratio))
        b = min(255, int(self.color[2] * alpha_ratio))
        size = max(1, int(self.size * alpha_ratio))
        pygame.draw.circle(surface, (r, g, b), (int(self.x), int(self.y)), size)

    def is_alive(self):
        return self.lifetime > 0


# ═══════════════════════════════════════════════════
# 데미지 텍스트 클래스 (Floating Damage Text)
# ═══════════════════════════════════════════════════

class DamageText:
    """피격 시 표시되는 데미지 숫자"""

    def __init__(self, x, y, damage, color):
        self.x = x
        self.y = y
        self.damage = damage
        self.color = color
        self.lifetime = 50
        self.max_lifetime = 50
        self.dy = -2.5
        self.font = pygame.font.SysFont("malgungothic", 20, bold=True)

    def update(self):
        self.y += self.dy
        self.dy *= 0.96
        self.lifetime -= 1

    def draw(self, surface):
        if self.lifetime <= 0:
            return
        alpha_ratio = self.lifetime / self.max_lifetime
        r = min(255, int(self.color[0]))
        g = min(255, int(self.color[1]))
        b = min(255, int(self.color[2]))
        text_surface = self.font.render(f"-{self.damage}", True, (r, g, b))
        outline = self.font.render(f"-{self.damage}", True, COLOR_BLACK)
        tx = int(self.x) - text_surface.get_width() // 2
        ty = int(self.y)
        surface.blit(outline, (tx + 1, ty + 1))
        surface.blit(outline, (tx - 1, ty - 1))
        surface.blit(text_surface, (tx, ty))

    def is_alive(self):
        return self.lifetime > 0


# ═══════════════════════════════════════════════════
# 팔 클래스 (Arm Component)
# ═══════════════════════════════════════════════════

class Arm:
    """
    캐릭터 팔 컴포넌트
    - 360도 계속 회전하며 총을 들고 있음
    """

    def __init__(self, side, color, glow_color, weapon_image=None):
        self.side = side
        self.color = color
        self.glow_color = glow_color
        self.length = ARM_LENGTH
        self.thickness = ARM_THICKNESS
        self.hand_radius = ARM_HAND_RADIUS
        self.weapon_image = weapon_image

        # 360도 회전을 위한 초기 각도 및 속도 설정
        if side == 'right':
            self.current_angle = 0
            self.rotation_speed = 0.08
        else:
            self.current_angle = math.pi
            self.rotation_speed = 0.08

    def update(self):
        """매 프레임 업데이트: 360도 회전"""
        self.current_angle += self.rotation_speed
        if self.current_angle > math.pi * 2:
            self.current_angle -= math.pi * 2
        elif self.current_angle < 0:
            self.current_angle += math.pi * 2

    def get_shoulder_pos(self, cx, cy, char_size):
        """어깨 위치 계산 (캐릭터 중심 기준)"""
        offset_x = char_size * 0.75 * (1 if self.side == 'right' else -1)
        offset_y = -char_size * 0.05
        return cx + offset_x, cy + offset_y

    def get_hand_pos(self, cx, cy, char_size):
        """손 위치 계산 (투사체 발사 지점)"""
        sx, sy = self.get_shoulder_pos(cx, cy, char_size)
        hx = sx + math.cos(self.current_angle) * self.length
        hy = sy + math.sin(self.current_angle) * self.length
        return hx, hy

    def draw(self, surface, cx, cy, char_size):
        """팔 및 무기 렌더링"""
        sx, sy = self.get_shoulder_pos(cx, cy, char_size)
        hx, hy = self.get_hand_pos(cx, cy, char_size)

        isx, isy = int(sx), int(sy)
        ihx, ihy = int(hx), int(hy)

        # 팔 글로우
        pygame.draw.line(surface, self.glow_color,
                         (isx, isy), (ihx, ihy), self.thickness + 2)
        # 팔 본체
        pygame.draw.line(surface, self.color,
                         (isx, isy), (ihx, ihy), self.thickness)
        # 어깨 관절
        pygame.draw.circle(surface, self.color, (isx, isy), self.thickness // 2 + 1)
        
        # 무기 렌더링
        if self.weapon_image:
            # -math.degrees로 변환하여 회전 적용
            rot_image = pygame.transform.rotate(self.weapon_image, -math.degrees(self.current_angle))
            rect = rot_image.get_rect(center=(ihx, ihy))
            surface.blit(rot_image, rect)
        else:
            # 무기 이미지가 없을 경우: 기본 형태의 총 (직사각형)
            gun_length = 20
            gun_thickness = 6
            gun_end_x = ihx + math.cos(self.current_angle) * gun_length
            gun_end_y = ihy + math.sin(self.current_angle) * gun_length
            # 총열 글로우
            pygame.draw.line(surface, self.glow_color, (ihx, ihy), (int(gun_end_x), int(gun_end_y)), gun_thickness + 2)
            # 총열
            pygame.draw.line(surface, (150, 150, 150), (ihx, ihy), (int(gun_end_x), int(gun_end_y)), gun_thickness)
            
            # 총을 잡은 손 (주먹)
            pygame.draw.circle(surface, self.glow_color, (ihx, ihy), self.hand_radius)
            pygame.draw.circle(surface, self.color, (ihx, ihy), self.hand_radius - 1)


# ═══════════════════════════════════════════════════
# 투사체 클래스 (Projectile)
# ═══════════════════════════════════════════════════

class Projectile:
    """
    투사체/스킬 클래스
    - 발사 시 목표 방향으로 직선 이동
    - 궤적(trail) 이펙트
    """

    def __init__(self, x, y, angle, damage, owner, color, glow_color):
        self.x = x
        self.y = y
        self.damage = damage
        self.owner = owner
        self.color = color
        self.glow_color = glow_color
        self.size = PROJ_SIZE
        self.speed = PROJ_SPEED
        self.alive = True

        self.dx = math.cos(angle) * self.speed
        self.dy = math.sin(angle) * self.speed

        # 궤적
        self.trail = []
        self.trail_max = 8

    @property
    def rect(self):
        return pygame.Rect(
            int(self.x - self.size), int(self.y - self.size),
            self.size * 2, self.size * 2
        )

    def move(self):
        self.trail.append((self.x, self.y))
        if len(self.trail) > self.trail_max:
            self.trail.pop(0)

        self.x += self.dx
        self.y += self.dy

        if (self.x < -50 or self.x > SCREEN_WIDTH + 50 or
                self.y < -50 or self.y > SCREEN_HEIGHT + 50):
            self.alive = False

    def draw(self, surface):
        # 궤적
        for i, (tx, ty) in enumerate(self.trail):
            ratio = (i + 1) / len(self.trail) if self.trail else 1
            trail_size = max(1, int(self.size * ratio * 0.6))
            tc = (
                int(self.glow_color[0] * ratio * 0.4),
                int(self.glow_color[1] * ratio * 0.4),
                int(self.glow_color[2] * ratio * 0.4)
            )
            pygame.draw.circle(surface, tc, (int(tx), int(ty)), trail_size)

        # 글로우
        pygame.draw.circle(surface, self.glow_color,
                           (int(self.x), int(self.y)), self.size + 3)
        # 본체
        pygame.draw.circle(surface, self.color,
                           (int(self.x), int(self.y)), self.size)
        # 중심 하이라이트
        pygame.draw.circle(surface, COLOR_WHITE,
                           (int(self.x), int(self.y)), max(1, self.size // 2))

    def check_collision(self, character):
        if self.owner == character.player_id:
            return False
        return self.rect.colliderect(character.rect)


# ═══════════════════════════════════════════════════
# 캐릭터 클래스 (Character)
# ═══════════════════════════════════════════════════

class Character:
    """
    캐릭터 클래스
    - 이미지 자동 로드 및 원형 변환
    - 팔 컴포넌트 (좌/우)
    - 대각선 이동 + 벽 바운싱
    - 자동 투사체 발사
    """

    def __init__(self, x, y, dx, dy, player_id, name,
                 color, color_dark, color_glow,
                 proj_color, proj_glow, hp_color,
                 arm_color, arm_glow):
        # 상태
        self.hp = CHAR_HP
        self.max_hp = CHAR_HP
        self.attack_power = CHAR_ATTACK
        self.alive = True

        # 위치 / 이동
        self.x = float(x)
        self.y = float(y)
        self.dx = dx
        self.dy = dy
        self.speed = CHAR_SPEED
        self.size = CHAR_SIZE

        # 전투
        self.attack_cooldown = ATTACK_COOLDOWN
        self.last_attack_time = 0

        # 식별
        self.player_id = player_id
        self.name = name

        # 색상
        self.color = color
        self.color_dark = color_dark
        self.color_glow = color_glow
        self.proj_color = proj_color
        self.proj_glow = proj_glow
        self.hp_color = hp_color

        # 애니메이션
        self.hit_flash = 0
        self.pulse_timer = 0
        self.tilt_angle = 0  # 기울기 (이동 방향)

        # ─── 이미지 로드 ───
        image_path = find_character_image(player_id)
        diameter = self.size * 2
        sprite = load_character_image(image_path, diameter)

        if sprite:
            self.sprite_right = sprite
            self.sprite_left = pygame.transform.flip(sprite, True, False)
            self.has_sprite = True
            print(f"[OK] Player {player_id} 이미지 로드 완료: {os.path.basename(image_path)}")
        else:
            self.sprite_right = None
            self.sprite_left = None
            self.has_sprite = False
            print(f"[INFO] Player {player_id} 이미지 없음 → 기본 다이아몬드 형태 사용")

        # 피격 시 흰색 오버레이 (스프라이트용)
        if self.has_sprite:
            self.flash_overlay = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
            pygame.draw.circle(
                self.flash_overlay, (255, 255, 255, 160),
                (diameter // 2, diameter // 2), diameter // 2
            )

        # ─── 무기 이미지 로드 ───
        weapon_path = find_weapon_image(player_id)
        weapon_sprite = load_weapon_image(weapon_path, int(self.size * 1.5))

        if weapon_sprite:
            print(f"[OK] Player {player_id} 무기 이미지 로드 완료: {os.path.basename(weapon_path)}")
        else:
            print(f"[INFO] Player {player_id} 무기 이미지 없음 → 기본 총기 형태 사용")

        # ─── 팔 컴포넌트 생성 ───
        self.left_arm = Arm('left', arm_color, arm_glow, weapon_sprite)
        self.right_arm = Arm('right', arm_color, arm_glow, weapon_sprite)

        # 그림자 서피스 (캐시)
        shadow_w = int(self.size * 1.8)
        shadow_h = int(self.size * 0.5)
        self.shadow_surface = pygame.Surface((shadow_w, shadow_h), pygame.SRCALPHA)
        pygame.draw.ellipse(
            self.shadow_surface, (0, 0, 0, 35),
            self.shadow_surface.get_rect()
        )

    @property
    def rect(self):
        return pygame.Rect(
            int(self.x - self.size), int(self.y - self.size),
            self.size * 2, self.size * 2
        )

    def move(self, screen_width, screen_height):
        if not self.alive:
            return

        self.x += self.dx
        self.y += self.dy

        # 벽 바운싱
        if self.x - self.size <= 0:
            self.x = self.size
            self.dx *= -1
        elif self.x + self.size >= screen_width:
            self.x = screen_width - self.size
            self.dx *= -1

        if self.y - self.size <= 0:
            self.y = self.size
            self.dy *= -1
        elif self.y + self.size >= screen_height:
            self.y = screen_height - self.size
            self.dy *= -1

        # 이동 방향에 따른 기울기
        target_tilt = self.dx * 1.5
        self.tilt_angle += (target_tilt - self.tilt_angle) * 0.1

        self.pulse_timer += 0.06
        if self.hit_flash > 0:
            self.hit_flash -= 1

        # 팔 업데이트
        self.left_arm.update()
        self.right_arm.update()

    def fire_projectile(self, current_time):
        if not self.alive:
            return []
        if current_time - self.last_attack_time < self.attack_cooldown:
            return []

        self.last_attack_time = current_time
        projs = []
        launch_offset = 15

        # 왼쪽 팔 투사체 (현재 팔이 바라보는 각도로 발사)
        l_hx, l_hy = self.left_arm.get_hand_pos(self.x, self.y, self.size)
        l_angle = self.left_arm.current_angle
        l_lx = l_hx + math.cos(l_angle) * launch_offset
        l_ly = l_hy + math.sin(l_angle) * launch_offset
        projs.append(Projectile(
            x=l_lx, y=l_ly, angle=l_angle,
            damage=self.attack_power,
            owner=self.player_id,
            color=self.proj_color,
            glow_color=self.proj_glow
        ))

        # 오른쪽 팔 투사체
        r_hx, r_hy = self.right_arm.get_hand_pos(self.x, self.y, self.size)
        r_angle = self.right_arm.current_angle
        r_lx = r_hx + math.cos(r_angle) * launch_offset
        r_ly = r_hy + math.sin(r_angle) * launch_offset
        projs.append(Projectile(
            x=r_lx, y=r_ly, angle=r_angle,
            damage=self.attack_power,
            owner=self.player_id,
            color=self.proj_color,
            glow_color=self.proj_glow
        ))

        return projs

    def take_damage(self, damage):
        self.hp -= damage
        self.hit_flash = 10
        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def draw(self, surface):
        if not self.alive:
            return

        cx, cy = int(self.x), int(self.y)

        # ─── 그림자 ───
        sw = self.shadow_surface.get_width()
        sh = self.shadow_surface.get_height()
        surface.blit(self.shadow_surface,
                     (cx - sw // 2, cy + self.size - sh // 4))

        # ─── 뒤쪽 팔 (dx 기준으로 뒤에 있는 팔) ───
        if self.dx >= 0:
            self.left_arm.draw(surface, self.x, self.y, self.size)
        else:
            self.right_arm.draw(surface, self.x, self.y, self.size)

        # ─── 본체 렌더링 ───
        # 글로우 (펄스)
        pulse = math.sin(self.pulse_timer) * 0.3 + 0.7
        glow_size = int(self.size + 6 * pulse)
        glow_color = (
            int(self.color_glow[0] * 0.25 * pulse),
            int(self.color_glow[1] * 0.25 * pulse),
            int(self.color_glow[2] * 0.25 * pulse)
        )
        pygame.draw.circle(surface, glow_color, (cx, cy), glow_size)

        if self.has_sprite:
            # ─── 스프라이트 렌더링 ───
            sprite = self.sprite_left if self.dx < 0 else self.sprite_right
            diameter = self.size * 2

            # 기울기 적용
            if abs(self.tilt_angle) > 0.3:
                rotated = pygame.transform.rotate(sprite, -self.tilt_angle)
                rr = rotated.get_rect(center=(cx, cy))
                surface.blit(rotated, rr)
            else:
                surface.blit(sprite, (cx - self.size, cy - self.size))

            # 피격 플래시
            if self.hit_flash > 0:
                surface.blit(self.flash_overlay, (cx - self.size, cy - self.size))

            # 테두리 링
            border_color = COLOR_WHITE if self.hit_flash > 0 else self.color_glow
            pygame.draw.circle(surface, border_color, (cx, cy), self.size, 2)

        else:
            # ─── 기본 다이아몬드 형태 ───
            draw_color = COLOR_WHITE if self.hit_flash > 0 else self.color
            points = [
                (cx, cy - self.size),
                (cx + self.size, cy),
                (cx, cy + self.size),
                (cx - self.size, cy),
            ]
            pygame.draw.polygon(surface, draw_color, points)
            inner = self.size * 0.55
            inner_pts = [
                (cx, cy - inner),
                (cx + inner, cy),
                (cx, cy + inner),
                (cx - inner, cy),
            ]
            pygame.draw.polygon(surface, self.color_dark, inner_pts)
            pygame.draw.polygon(surface, self.color_glow, points, 2)

        # ─── 앞쪽 팔 ───
        if self.dx >= 0:
            self.right_arm.draw(surface, self.x, self.y, self.size)
        else:
            self.left_arm.draw(surface, self.x, self.y, self.size)

        # ─── 체력바 ───
        hp_bar_w = 54
        hp_bar_h = 6
        hp_x = cx - hp_bar_w // 2
        hp_y = cy - self.size - 18

        pygame.draw.rect(surface, COLOR_HP_BG,
                         (hp_x - 1, hp_y - 1, hp_bar_w + 2, hp_bar_h + 2),
                         border_radius=3)
        hp_ratio = self.hp / self.max_hp
        cur_w = int(hp_bar_w * hp_ratio)
        if cur_w > 0:
            hpc = self.hp_color if hp_ratio >= 0.3 else COLOR_RED
            pygame.draw.rect(surface, hpc,
                             (hp_x, hp_y, cur_w, hp_bar_h),
                             border_radius=2)
        pygame.draw.rect(surface, COLOR_HP_BORDER,
                         (hp_x - 1, hp_y - 1, hp_bar_w + 2, hp_bar_h + 2),
                         width=1, border_radius=3)

        # ─── 이름 ───
        font_small = pygame.font.SysFont("malgungothic", 12)
        name_surf = font_small.render(self.name, True, self.color_glow)
        surface.blit(name_surf,
                     (cx - name_surf.get_width() // 2, hp_y - 16))


# ═══════════════════════════════════════════════════
# 렌더링 함수
# ═══════════════════════════════════════════════════

def draw_background(surface):
    """격자 배경"""
    surface.fill(COLOR_BG)
    grid_spacing = 50
    for x in range(0, SCREEN_WIDTH, grid_spacing):
        pygame.draw.line(surface, COLOR_BG_GRID, (x, 0), (x, SCREEN_HEIGHT))
    for y in range(0, SCREEN_HEIGHT, grid_spacing):
        pygame.draw.line(surface, COLOR_BG_GRID, (0, y), (SCREEN_WIDTH, y))


def draw_hud(surface, player1, player2, font):
    """상단 HUD"""
    hud_y = 15
    bar_w = 300
    bar_h = 22

    # Player 1 (왼쪽)
    p1_name = font.render(player1.name, True, P1_COLOR_GLOW)
    surface.blit(p1_name, (20, hud_y - 2))

    p1_bx, p1_by = 20, hud_y + 26
    pygame.draw.rect(surface, COLOR_HP_BG,
                     (p1_bx, p1_by, bar_w, bar_h), border_radius=4)
    p1_r = player1.hp / player1.max_hp
    p1_w = int(bar_w * p1_r)
    if p1_w > 0:
        c = COLOR_HP_RED if p1_r >= 0.3 else COLOR_RED
        pygame.draw.rect(surface, c, (p1_bx, p1_by, p1_w, bar_h), border_radius=4)
    pygame.draw.rect(surface, COLOR_HP_BORDER,
                     (p1_bx, p1_by, bar_w, bar_h), width=2, border_radius=4)
    ht1 = font.render(f"{player1.hp}/{player1.max_hp}", True, COLOR_WHITE)
    surface.blit(ht1, (p1_bx + bar_w // 2 - ht1.get_width() // 2, p1_by + 2))

    # Player 2 (오른쪽)
    p2_bx = SCREEN_WIDTH - bar_w - 20
    p2_name = font.render(player2.name, True, P2_COLOR_GLOW)
    surface.blit(p2_name, (SCREEN_WIDTH - 20 - p2_name.get_width(), hud_y - 2))

    pygame.draw.rect(surface, COLOR_HP_BG,
                     (p2_bx, p1_by, bar_w, bar_h), border_radius=4)
    p2_r = player2.hp / player2.max_hp
    p2_w = int(bar_w * p2_r)
    if p2_w > 0:
        c = COLOR_HP_BLUE if p2_r >= 0.3 else COLOR_RED
        pygame.draw.rect(surface, c,
                         (p2_bx + bar_w - p2_w, p1_by, p2_w, bar_h),
                         border_radius=4)
    pygame.draw.rect(surface, COLOR_HP_BORDER,
                     (p2_bx, p1_by, bar_w, bar_h), width=2, border_radius=4)
    ht2 = font.render(f"{player2.hp}/{player2.max_hp}", True, COLOR_WHITE)
    surface.blit(ht2, (p2_bx + bar_w // 2 - ht2.get_width() // 2, p1_by + 2))

    # VS
    vs_font = pygame.font.SysFont("malgungothic", 28, bold=True)
    vs_text = vs_font.render("VS", True, COLOR_YELLOW)
    surface.blit(vs_text, (SCREEN_WIDTH // 2 - vs_text.get_width() // 2, hud_y + 10))


def draw_game_over(surface, winner_name, winner_color):
    """승리 화면"""
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    overlay.set_alpha(150)
    overlay.fill(COLOR_BLACK)
    surface.blit(overlay, (0, 0))

    font_large = pygame.font.SysFont("malgungothic", 56, bold=True)
    font_sub = pygame.font.SysFont("malgungothic", 24)

    win_text = font_large.render(f"🏆 {winner_name} 승리!", True, winner_color)
    surface.blit(win_text,
                 (SCREEN_WIDTH // 2 - win_text.get_width() // 2,
                  SCREEN_HEIGHT // 2 - 60))

    sub_text = font_sub.render("ESC: 종료  |  R: 재시작", True, COLOR_WHITE)
    surface.blit(sub_text,
                 (SCREEN_WIDTH // 2 - sub_text.get_width() // 2,
                  SCREEN_HEIGHT // 2 + 20))


# ═══════════════════════════════════════════════════
# 메인
# ═══════════════════════════════════════════════════

def create_players():
    """플레이어 생성"""
    p1 = Character(
        x=150, y=200,
        dx=CHAR_SPEED, dy=CHAR_SPEED,
        player_id=1, name="Player 1",
        color=P1_COLOR, color_dark=P1_COLOR_DARK, color_glow=P1_COLOR_GLOW,
        proj_color=P1_PROJ_COLOR, proj_glow=P1_PROJ_GLOW,
        hp_color=COLOR_HP_RED,
        arm_color=P1_ARM_COLOR, arm_glow=P1_ARM_GLOW
    )
    p2 = Character(
        x=SCREEN_WIDTH - 150, y=SCREEN_HEIGHT - 200,
        dx=-CHAR_SPEED, dy=-CHAR_SPEED,
        player_id=2, name="Player 2",
        color=P2_COLOR, color_dark=P2_COLOR_DARK, color_glow=P2_COLOR_GLOW,
        proj_color=P2_PROJ_COLOR, proj_glow=P2_PROJ_GLOW,
        hp_color=COLOR_HP_BLUE,
        arm_color=P2_ARM_COLOR, arm_glow=P2_ARM_GLOW
    )
    return p1, p2


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("⚔️ 2D 자동 전투 시뮬레이터")
    clock = pygame.time.Clock()
    font_hud = pygame.font.SysFont("malgungothic", 16, bold=True)

    # 사운드 매니저
    sound = SoundManager()

    # 게임 오브젝트
    player1, player2 = create_players()
    projectiles = []
    particles = []
    damage_texts = []
    game_over = False
    winner_name = ""
    winner_color = COLOR_WHITE

    print("\n============================================")
    print("  2D Auto Battle Simulator START!")
    print("  - R: Restart  |  ESC: Quit")
    print("  - Character images: characters/ folder")
    print("    (player1.png, player2.png)")
    print("  - Weapon images: weapons/ folder")
    print("    (weapon1.png, weapon2.png)")
    print("  - Sounds: sounds/ folder")
    print("    (attack1.wav, attack2.wav, hit.wav, victory.wav)")
    print("============================================\n")

    os.makedirs(WEAPONS_DIR, exist_ok=True)

    running = True
    while running:
        current_time = pygame.time.get_ticks()

        # ═══ 이벤트 ═══
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    player1, player2 = create_players()
                    projectiles.clear()
                    particles.clear()
                    damage_texts.clear()
                    game_over = False
                    winner_name = ""

        if not game_over:
            # ═══ 업데이트 ═══
            player1.move(SCREEN_WIDTH, SCREEN_HEIGHT)
            player2.move(SCREEN_WIDTH, SCREEN_HEIGHT)

            # 투사체 발사
            projs1 = player1.fire_projectile(current_time)
            if projs1:
                projectiles.extend(projs1)
                sound.play('attack1')

            projs2 = player2.fire_projectile(current_time)
            if projs2:
                projectiles.extend(projs2)
                sound.play('attack2')

            # 투사체 이동
            for proj in projectiles:
                proj.move()

            # 충돌 검사
            for proj in projectiles:
                if not proj.alive:
                    continue

                if proj.check_collision(player2):
                    player2.take_damage(proj.damage)
                    proj.alive = False
                    sound.play('hit')
                    for _ in range(PARTICLE_COUNT):
                        particles.append(Particle(proj.x, proj.y, P1_PROJ_GLOW))
                    damage_texts.append(
                        DamageText(player2.x, player2.y - player2.size,
                                   proj.damage, P1_COLOR_GLOW))

                elif proj.check_collision(player1):
                    player1.take_damage(proj.damage)
                    proj.alive = False
                    sound.play('hit')
                    for _ in range(PARTICLE_COUNT):
                        particles.append(Particle(proj.x, proj.y, P2_PROJ_GLOW))
                    damage_texts.append(
                        DamageText(player1.x, player1.y - player1.size,
                                   proj.damage, P2_COLOR_GLOW))

            projectiles = [p for p in projectiles if p.alive]

            for p in particles:
                p.update()
            particles = [p for p in particles if p.is_alive()]

            for dt in damage_texts:
                dt.update()
            damage_texts = [dt for dt in damage_texts if dt.is_alive()]

            # 승패 판정
            if not player1.alive:
                game_over = True
                winner_name = player2.name
                winner_color = P2_COLOR_GLOW
                sound.play('victory')
            elif not player2.alive:
                game_over = True
                winner_name = player1.name
                winner_color = P1_COLOR_GLOW
                sound.play('victory')

        # ═══ 렌더 ═══
        draw_background(screen)

        for proj in projectiles:
            proj.draw(screen)

        for p in particles:
            p.draw(screen)

        player1.draw(screen)
        player2.draw(screen)

        for dt in damage_texts:
            dt.draw(screen)

        draw_hud(screen, player1, player2, font_hud)

        if game_over:
            draw_game_over(screen, winner_name, winner_color)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
