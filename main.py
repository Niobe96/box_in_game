"""
2D 자동 전투 시뮬레이터 (Auto Battle Simulator) - Customization
"""

import pygame
import math
import random
import sys
import os
import shutil
import tkinter as tk
from tkinter import filedialog as fd

# ═══════════════════════════════════════════════════
# 상수 정의
# ═══════════════════════════════════════════════════
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
FPS = 60

COLOR_BG = (15, 15, 25)
COLOR_BG_GRID = (25, 25, 40)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_RED = (255, 60, 60)
COLOR_BLUE = (60, 120, 255)
COLOR_YELLOW = (255, 220, 50)
COLOR_HP_BG = (40, 40, 50)
COLOR_HP_RED = (220, 50, 50)
COLOR_HP_BLUE = (50, 130, 220)
COLOR_HP_BORDER = (80, 80, 100)

P1_COLOR = (255, 80, 80)
P1_COLOR_DARK = (180, 40, 40)
P1_COLOR_GLOW = (255, 120, 120)
P1_PROJ_COLOR = (255, 100, 60)
P1_PROJ_GLOW = (255, 160, 80)
P1_ARM_COLOR = (255, 100, 100)
P1_ARM_GLOW = (255, 150, 130)

P2_COLOR = (80, 140, 255)
P2_COLOR_DARK = (40, 80, 180)
P2_COLOR_GLOW = (120, 170, 255)
P2_PROJ_COLOR = (60, 140, 255)
P2_PROJ_GLOW = (100, 180, 255)
P2_ARM_COLOR = (100, 150, 255)
P2_ARM_GLOW = (140, 180, 255)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIRS = {
    'characters': os.path.join(BASE_DIR, "characters"),
    'weapons': os.path.join(BASE_DIR, "weapons"),
    'projectiles': os.path.join(BASE_DIR, "projectiles"),
    'sounds': os.path.join(BASE_DIR, "sounds"),
    'hit_effects': os.path.join(BASE_DIR, "hit_effects"),
    'hit_sounds': os.path.join(BASE_DIR, "hit_sounds"),
}

for d in DIRS.values():
    os.makedirs(d, exist_ok=True)

IMAGE_EXTS = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp')
SOUND_EXTS = ('.wav', '.ogg', '.mp3')

# ═══════════════════════════════════════════════════
# 파일/에셋 유틸리티
# ═══════════════════════════════════════════════════
def get_files_in_dir(path, extensions):
    res = ['기본(Default)']
    if os.path.exists(path):
        for f in os.listdir(path):
            if f.lower().endswith(extensions):
                res.append(f)
    return res

def upload_file(category):
    """tkinter filedialog 열고 파일 복사 후 파일명 반환"""
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    
    exts = SOUND_EXTS if 'sound' in category else IMAGE_EXTS
    file_types = [("Media Files", "*" + " *".join(exts)), ("All files", "*.*")]
    
    file_path = fd.askopenfilename(title=f"{category} 파일 선택", filetypes=file_types)
    root.destroy()
    
    if file_path:
        dest_dir = DIRS.get(category)
        if dest_dir:
            file_name = os.path.basename(file_path)
            dest_path = os.path.join(dest_dir, file_name)
            try:
                shutil.copy(file_path, dest_path)
                return file_name
            except Exception as e:
                print(f"[Error] 파일 복사 실패: {e}")
    return None

def load_image(folder_key, filename, size, circular=False):
    if filename == '기본(Default)' or not filename:
        return None
    path = os.path.join(DIRS[folder_key], filename)
    if not os.path.exists(path):
        return None
    try:
        img = pygame.image.load(path).convert_alpha()
        w, h = img.get_size()
        if circular:
            crop_size = min(w, h)
            crop_x, crop_y = (w - crop_size) // 2, (h - crop_size) // 2
            img = img.subsurface(pygame.Rect(crop_x, crop_y, crop_size, crop_size))
            scaled = pygame.transform.smoothscale(img, (size, size))
            res = pygame.Surface((size, size), pygame.SRCALPHA)
            pygame.draw.circle(res, (255, 255, 255, 255), (size // 2, size // 2), size // 2)
            res.blit(scaled, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            return res
        else:
            scale = size / max(w, h)
            return pygame.transform.smoothscale(img, (int(w * scale), int(h * scale)))
    except:
        return None

def load_sound(folder_key, filename):
    if filename == '기본(Default)' or not filename:
        return None
    path = os.path.join(DIRS[folder_key], filename)
    if os.path.exists(path):
        try:
            return pygame.mixer.Sound(path)
        except:
            pass
    return None

def lerp_angle(a, b, t):
    diff = b - a
    while diff > math.pi: diff -= 2 * math.pi
    while diff < -math.pi: diff += 2 * math.pi
    return a + diff * t

# ═══════════════════════════════════════════════════
# 클래스 (이펙트/투사체/팔/캐릭터)
# ═══════════════════════════════════════════════════
class Particle:
    def __init__(self, x, y, color, custom_img=None):
        self.x = x
        self.y = y
        self.custom_img = custom_img
        
        self.lifetime = 22
        self.max_lifetime = 22
        
        if custom_img:
            # 커스텀 이미지가 있으면 제자리에서 커졌다가 사라짐
            self.dx = 0
            self.dy = 0
            self.size = 10
        else:
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2.0, 6.0)
            self.dx = math.cos(angle) * speed
            self.dy = math.sin(angle) * speed
            self.color = color
            self.size = random.uniform(2, 6)

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.dx *= 0.94
        self.dy *= 0.94
        self.lifetime -= 1
        if self.custom_img:
            self.size += 1.5

    def draw(self, surface):
        if self.lifetime <= 0: return
        alpha_ratio = self.lifetime / self.max_lifetime
        
        if self.custom_img:
            w, h = self.custom_img.get_size()
            scale = self.size / max(w, h)
            scaled = pygame.transform.smoothscale(self.custom_img, (int(w*scale), int(h*scale)))
            scaled.set_alpha(int(255 * alpha_ratio))
            rect = scaled.get_rect(center=(int(self.x), int(self.y)))
            surface.blit(scaled, rect)
        else:
            r = min(255, int(self.color[0] * alpha_ratio))
            g = min(255, int(self.color[1] * alpha_ratio))
            b = min(255, int(self.color[2] * alpha_ratio))
            draw_size = max(1, int(self.size * alpha_ratio))
            pygame.draw.circle(surface, (r, g, b), (int(self.x), int(self.y)), draw_size)

class DamageText:
    def __init__(self, x, y, damage, color, font):
        self.x = x
        self.y = y
        self.damage = damage
        self.color = color
        self.lifetime = 50
        self.max_lifetime = 50
        self.dy = -2.5
        self.font = font

    def update(self):
        self.y += self.dy
        self.dy *= 0.96
        self.lifetime -= 1

    def draw(self, surface):
        if self.lifetime <= 0: return
        r, g, b = self.color
        text_surf = self.font.render(f"-{self.damage}", True, (r, g, b))
        outline = self.font.render(f"-{self.damage}", True, COLOR_BLACK)
        tx = int(self.x) - text_surf.get_width() // 2
        ty = int(self.y)
        surface.blit(outline, (tx + 1, ty + 1))
        surface.blit(outline, (tx - 1, ty - 1))
        surface.blit(text_surf, (tx, ty))

class Projectile:
    def __init__(self, x, y, angle, damage, owner, color, glow_color, custom_img=None, is_melee=False, source_arm=None):
        self.x = x
        self.y = y
        self.angle = angle
        self.damage = damage
        self.owner = owner
        self.color = color
        self.glow_color = glow_color
        self.custom_img = custom_img
        
        self.is_melee = is_melee
        self.source_arm = source_arm
        
        self.size = 6
        self.speed = 10.5 if not is_melee else 0
        self.alive = True
        self.dx = math.cos(angle) * self.speed
        self.dy = math.sin(angle) * self.speed
        
        self.trail = []
        self.lifetime = 2 if is_melee else 9999
        
        if self.custom_img:
            self.rotated_img = pygame.transform.rotate(self.custom_img, -math.degrees(self.angle))

    @property
    def rect(self):
        sz = self.size if not self.custom_img else self.custom_img.get_width() // 2
        return pygame.Rect(int(self.x - sz), int(self.y - sz), sz * 2, sz * 2)

    def move(self):
        if self.is_melee:
            self.lifetime -= 1
            if self.lifetime <= 0:
                self.alive = False
            return
            
        if not self.custom_img:
            self.trail.append((self.x, self.y))
            if len(self.trail) > 8: self.trail.pop(0)

        self.x += self.dx
        self.y += self.dy
        if self.x < -50 or self.x > SCREEN_WIDTH + 50 or self.y < -50 or self.y > SCREEN_HEIGHT + 50:
            self.alive = False

    def draw(self, surface):
        if self.is_melee: return # 보이지 않는 타격 판정 (무기 자체 렌더링에 의존)
        if self.custom_img:
            rect = self.rotated_img.get_rect(center=(int(self.x), int(self.y)))
            surface.blit(self.rotated_img, rect)
        else:
            for i, (tx, ty) in enumerate(self.trail):
                ratio = (i + 1) / len(self.trail) if self.trail else 1
                ts = max(1, int(self.size * ratio * 0.6))
                tc = (int(self.glow_color[0]*ratio*0.4), int(self.glow_color[1]*ratio*0.4), int(self.glow_color[2]*ratio*0.4))
                pygame.draw.circle(surface, tc, (int(tx), int(ty)), ts)
            pygame.draw.circle(surface, self.glow_color, (int(self.x), int(self.y)), self.size + 3)
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.size)
            pygame.draw.circle(surface, COLOR_WHITE, (int(self.x), int(self.y)), max(1, self.size // 2))

    def check_collision(self, character):
        if self.owner == character.player_id:
            return False
        return self.rect.colliderect(character.rect)

class Arm:
    def __init__(self, side, color, glow_color, weapon_image=None):
        self.side = side
        self.color = color
        self.glow_color = glow_color
        self.length = 24
        self.thickness = 5
        self.hand_radius = 5
        self.weapon_image = weapon_image

        if side == 'right':
            self.current_angle = 0
        else:
            self.current_angle = math.pi
        self.rotation_speed = 0.08

    def update(self):
        self.current_angle += self.rotation_speed
        if self.current_angle > math.pi * 2:
            self.current_angle -= math.pi * 2

    def get_shoulder_pos(self, cx, cy, char_size):
        offset_x = char_size * 0.75 * (1 if self.side == 'right' else -1)
        offset_y = -char_size * 0.05
        return cx + offset_x, cy + offset_y

    def get_hand_pos(self, cx, cy, char_size):
        sx, sy = self.get_shoulder_pos(cx, cy, char_size)
        hx = sx + math.cos(self.current_angle) * self.length
        hy = sy + math.sin(self.current_angle) * self.length
        return hx, hy

    def draw(self, surface, cx, cy, char_size):
        sx, sy = self.get_shoulder_pos(cx, cy, char_size)
        hx, hy = self.get_hand_pos(cx, cy, char_size)
        isx, isy = int(sx), int(sy)
        ihx, ihy = int(hx), int(hy)

        pygame.draw.line(surface, self.glow_color, (isx, isy), (ihx, ihy), self.thickness + 2)
        pygame.draw.line(surface, self.color, (isx, isy), (ihx, ihy), self.thickness)
        pygame.draw.circle(surface, self.color, (isx, isy), self.thickness // 2 + 1)
        
        if self.weapon_image:
            rot_image = pygame.transform.rotate(self.weapon_image, -math.degrees(self.current_angle))
            rect = rot_image.get_rect(center=(ihx, ihy))
            surface.blit(rot_image, rect)
        else:
            gl = 20
            gt = 6
            ex = ihx + math.cos(self.current_angle) * gl
            ey = ihy + math.sin(self.current_angle) * gl
            pygame.draw.line(surface, self.glow_color, (ihx, ihy), (int(ex), int(ey)), gt + 2)
            pygame.draw.line(surface, (150, 150, 150), (ihx, ihy), (int(ex), int(ey)), gt)
            pygame.draw.circle(surface, self.glow_color, (ihx, ihy), self.hand_radius)
            pygame.draw.circle(surface, self.color, (ihx, ihy), self.hand_radius - 1)

class Character:
    def __init__(self, x, y, dx, dy, player_id, name, conf, colors):
        self.hp = conf['hp']
        self.max_hp = conf['hp']
        self.attack_power = conf['atk']
        self.speed = conf['speed']
        self.attack_cooldown = conf['cooldown']
        self.arms_count = conf['arms'] # 1 or 2
        self.atk_type = conf.get('atk_type', '원거리 (Ranged)')
        
        self.x, self.y = float(x), float(y)
        self.dx, self.dy = dx * (self.speed/4.5), dy * (self.speed/4.5) # scaling base speed
        self.size = 32
        self.alive = True
        self.last_attack_time = 0
        self.player_id = player_id
        self.name = name

        self.color = colors['color']
        self.color_dark = colors['dark']
        self.color_glow = colors['glow']
        self.proj_color = colors['proj']
        self.proj_glow = colors['proj_glow']
        self.hp_color = colors['hp']

        self.hit_flash = 0
        self.pulse_timer = 0
        self.tilt_angle = 0

        # Load Custom Images
        diam = self.size * 2
        self.sprite_right = load_image('characters', conf['char_img'], diam, circular=True)
        if self.sprite_right:
            self.sprite_left = pygame.transform.flip(self.sprite_right, True, False)
            self.has_sprite = True
            self.flash_overlay = pygame.Surface((diam, diam), pygame.SRCALPHA)
            pygame.draw.circle(self.flash_overlay, (255, 255, 255, 160), (diam//2, diam//2), diam//2)
        else:
            self.has_sprite = False

        weapon_img = load_image('weapons', conf['weapon_img'], int(self.size * 1.5))
        self.proj_img = load_image('projectiles', conf['proj_img'], self.size)
        self.hit_effect_img = load_image('hit_effects', conf['effect_img'], self.size * 2)

        # Arms
        self.arms = []
        if self.arms_count >= 1:
            self.arms.append(Arm('right', colors['arm'], colors['arm_glow'], weapon_img))
        if self.arms_count == 2:
            self.arms.append(Arm('left', colors['arm'], colors['arm_glow'], weapon_img))

        sw, sh = int(self.size * 1.8), int(self.size * 0.5)
        self.shadow = pygame.Surface((sw, sh), pygame.SRCALPHA)
        pygame.draw.ellipse(self.shadow, (0, 0, 0, 35), self.shadow.get_rect())

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.size), int(self.y - self.size), self.size * 2, self.size * 2)

    def move(self, sx, sy):
        if not self.alive: return
        self.x += self.dx
        self.y += self.dy

        if self.x - self.size <= 0: self.x, self.dx = self.size, -self.dx
        elif self.x + self.size >= sx: self.x, self.dx = sx - self.size, -self.dx

        if self.y - self.size <= 0: self.y, self.dy = self.size, -self.dy
        elif self.y + self.size >= sy: self.y, self.dy = sy - self.size, -self.dy

        target_tilt = self.dx * 1.5
        self.tilt_angle += (target_tilt - self.tilt_angle) * 0.1
        self.pulse_timer += 0.06
        if self.hit_flash > 0: self.hit_flash -= 1

        for a in self.arms: a.update()

    def fire_projectile(self, current_time):
        if not self.alive or (current_time - self.last_attack_time < self.attack_cooldown):
            return []
        self.last_attack_time = current_time
        projs = []
        offset = 15
        
        for a in self.arms:
            hx, hy = a.get_hand_pos(self.x, self.y, self.size)
            lx = hx + math.cos(a.current_angle) * offset
            ly = hy + math.sin(a.current_angle) * offset
            is_melee = ('근거리' in self.atk_type)
            projs.append(Projectile(lx, ly, a.current_angle, self.attack_power, self.player_id,
                                    self.proj_color, self.proj_glow, self.proj_img, is_melee=is_melee, source_arm=a))
        return projs

    def take_damage(self, damage):
        self.hp -= damage
        self.hit_flash = 10
        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def draw(self, surface):
        if not self.alive: return
        cx, cy = int(self.x), int(self.y)

        surface.blit(self.shadow, (cx - self.shadow.get_width()//2, cy + self.size - self.shadow.get_height()//4))

        # 뒤쪽 팔 (이동방향 기준 뒤쪽)
        for a in self.arms:
            if (self.dx >= 0 and a.side == 'left') or (self.dx < 0 and a.side == 'right'):
                a.draw(surface, self.x, self.y, self.size)

        pulse = math.sin(self.pulse_timer)*0.3 + 0.7
        gs = int(self.size + 6*pulse)
        gc = (int(self.color_glow[0]*0.25*pulse), int(self.color_glow[1]*0.25*pulse), int(self.color_glow[2]*0.25*pulse))
        pygame.draw.circle(surface, gc, (cx, cy), gs)

        if self.has_sprite:
            sprite = self.sprite_left if self.dx < 0 else self.sprite_right
            if abs(self.tilt_angle) > 0.3:
                r_img = pygame.transform.rotate(sprite, -self.tilt_angle)
                surface.blit(r_img, r_img.get_rect(center=(cx, cy)))
            else:
                surface.blit(sprite, (cx - self.size, cy - self.size))
            if self.hit_flash > 0:
                surface.blit(self.flash_overlay, (cx - self.size, cy - self.size))
            pygame.draw.circle(surface, COLOR_WHITE if self.hit_flash>0 else self.color_glow, (cx, cy), self.size, 2)
        else:
            bc = COLOR_WHITE if self.hit_flash > 0 else self.color
            pts = [(cx, cy - self.size), (cx + self.size, cy), (cx, cy + self.size), (cx - self.size, cy)]
            inner_pts = [(cx, cy - self.size*0.55), (cx + self.size*0.55, cy), (cx, cy + self.size*0.55), (cx - self.size*0.55, cy)]
            pygame.draw.polygon(surface, bc, pts)
            pygame.draw.polygon(surface, self.color_dark, inner_pts)
            pygame.draw.polygon(surface, self.color_glow, pts, 2)

        # 앞쪽 팔
        for a in self.arms:
            if (self.dx >= 0 and a.side == 'right') or (self.dx < 0 and a.side == 'left'):
                a.draw(surface, self.x, self.y, self.size)

        # 체력바
        bw, bh = 54, 6
        hx, hy = cx - bw//2, cy - self.size - 18
        pygame.draw.rect(surface, COLOR_HP_BG, (hx-1, hy-1, bw+2, bh+2), border_radius=3)
        hr = self.hp / self.max_hp
        cw = int(bw * hr)
        if cw > 0:
            c = self.hp_color if hr >= 0.3 else COLOR_RED
            pygame.draw.rect(surface, c, (hx, hy, cw, bh), border_radius=2)
        pygame.draw.rect(surface, COLOR_HP_BORDER, (hx-1, hy-1, bw+2, bh+2), width=1, border_radius=3)

# ═══════════════════════════════════════════════════
# UI 컴포넌트
# ═══════════════════════════════════════════════════
class Button:
    def __init__(self, x, y, w, h, text, font, color, hover_color):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.font = font
        self.color = color
        self.hover_color = hover_color
        self.is_hovered = False

    def draw(self, surface):
        c = self.hover_color if self.is_hovered else self.color
        pygame.draw.rect(surface, c, self.rect, border_radius=5)
        pygame.draw.rect(surface, COLOR_WHITE, self.rect, width=2, border_radius=5)
        surf = self.font.render(self.text, True, COLOR_WHITE)
        surface.blit(surf, (self.rect.centerx - surf.get_width()//2, self.rect.centery - surf.get_height()//2))

    def check_hover(self, pos):
        self.is_hovered = self.rect.collidepoint(pos)
        return self.is_hovered

class Picker:
    def __init__(self, x, y, w, label, font, items, current_idx=0):
        self.rect = pygame.Rect(x, y, w, 30)
        self.label = label
        self.font = font
        self.items = items
        self.idx = current_idx if current_idx < len(self.items) else 0
        self.btn_l = pygame.Rect(x + w//2, y, 30, 30)
        self.btn_r = pygame.Rect(x + w - 30, y, 30, 30)

    def draw(self, surface):
        ls = self.font.render(self.label, True, COLOR_WHITE)
        surface.blit(ls, (self.rect.x, self.rect.y + 5))
        
        pygame.draw.rect(surface, (60,60,80), self.btn_l, border_radius=3)
        pygame.draw.rect(surface, (60,60,80), self.btn_r, border_radius=3)
        
        l_arr = self.font.render("<", True, COLOR_WHITE)
        r_arr = self.font.render(">", True, COLOR_WHITE)
        surface.blit(l_arr, (self.btn_l.centerx - l_arr.get_width()//2, self.btn_l.centery - l_arr.get_height()//2))
        surface.blit(r_arr, (self.btn_r.centerx - r_arr.get_width()//2, self.btn_r.centery - r_arr.get_height()//2))
        
        val_str = str(self.items[self.idx])
        
        # 파일명일 경우 너무 길면 자르기
        if len(val_str) > 12: val_str = val_str[:12] + "..."
        
        vs = self.font.render(val_str, True, COLOR_YELLOW)
        cx = (self.btn_l.right + self.btn_r.left) // 2
        surface.blit(vs, (cx - vs.get_width()//2, self.rect.y + 5))

    def handle_click(self, pos):
        if self.btn_l.collidepoint(pos) and len(self.items) > 0:
            self.idx = (self.idx - 1) % len(self.items)
            return True
        elif self.btn_r.collidepoint(pos) and len(self.items) > 0:
            self.idx = (self.idx + 1) % len(self.items)
            return True
        return False
    
    def get_val(self):
        return self.items[self.idx]

class NumberInput:
    def __init__(self, x, y, w, label, font, initial_val):
        self.rect = pygame.Rect(x, y, w, 30)
        self.label = label
        self.font = font
        self.input_rect = pygame.Rect(x + w//2, y, w//2, 30)
        self.val = initial_val
        self.text = str(initial_val)
        self.active = False

    def draw(self, surface):
        ls = self.font.render(self.label, True, COLOR_WHITE)
        surface.blit(ls, (self.rect.x, self.rect.y + 5))
        
        color = (100, 100, 130) if self.active else (60, 60, 80)
        pygame.draw.rect(surface, color, self.input_rect, border_radius=3)
        pygame.draw.rect(surface, COLOR_WHITE if self.active else (100, 100, 120), self.input_rect, width=2, border_radius=3)
        
        display_text = self.text
        if self.active and pygame.time.get_ticks() % 1000 < 500:
            display_text += "|"
            
        ts = self.font.render(display_text, True, COLOR_YELLOW)
        surface.blit(ts, (self.input_rect.x + 10, self.input_rect.y + 5))

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.input_rect.collidepoint(event.pos):
                self.active = True
            else:
                self.active = False
        elif event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.unicode.isdigit() or event.unicode == '.':
                if event.unicode == '.' and '.' in self.text:
                    return
                self.text += event.unicode
            
            try:
                if self.text and self.text != '.':
                    self.val = float(self.text) if '.' in self.text else int(self.text)
            except ValueError:
                pass

    def get_val(self):
        try:
            return float(self.text) if '.' in self.text else int(self.text)
        except ValueError:
            return self.val

def create_number_sequence(start, end, step):
    if isinstance(step, float):
        res = []
        c = start
        while c <= end:
            res.append(round(c, 1))
            c += step
        return res
    return list(range(start, end + step, step))

# ═══════════════════════════════════════════════════
# State: Main Menu
# ═══════════════════════════════════════════════════
def main_menu(screen, font, large_font):
    clock = pygame.time.Clock()
    
    def get_opts(cat): return get_files_in_dir(DIRS[cat], SOUND_EXTS if 'sound' in cat else IMAGE_EXTS)
    
    hp_opts = create_number_sequence(50, 500, 10)
    atk_opts = create_number_sequence(1, 50, 1)
    spd_opts = create_number_sequence(2.0, 10.0, 0.5)
    cd_opts = create_number_sequence(50, 1000, 10)
    arm_opts = [1, 2]
    type_opts = ['원거리 (Ranged)', '근거리 (Melee)']
    
    # State Dictionaries
    p1_state = {
        'char': get_opts('characters'), 'weap': get_opts('weapons'),
        'proj': get_opts('projectiles'), 'eff': get_opts('hit_effects'), 'snd': get_opts('hit_sounds')
    }
    p2_state = {k: v.copy() for k, v in p1_state.items()}
    
    # Setup Pickers Player 1
    p1_pickers = {
        'char': Picker(50, 120, 350, "캐릭터 이미지", font, p1_state['char']),
        'weap': Picker(50, 160, 350, "무기 이미지", font, p1_state['weap']),
        'proj': Picker(50, 200, 350, "투사체 이미지", font, p1_state['proj']),
        'eff': Picker(50, 240, 350, "피격 이펙트", font, p1_state['eff']),
        'snd': Picker(50, 280, 350, "피격 사운드", font, p1_state['snd']),
        'arms': Picker(50, 320, 350, "무기 장착 (손 갯수)", font, arm_opts, 1), # 2 arms idx = 1
        'type': Picker(50, 360, 350, "전투 타입", font, type_opts, 0),
        'hp': NumberInput(50, 400, 350, "체력 (HP)", font, 100),
        'atk': NumberInput(50, 440, 350, "공격력", font, 10),
        'speed': NumberInput(50, 480, 350, "이동 속도", font, 4.5),
        'cd': NumberInput(50, 520, 350, "공격 쿨다운", font, 180)
    }
    
    # Setup Pickers Player 2
    p2_pickers = {
        'char': Picker(550, 120, 350, "캐릭터 이미지", font, p2_state['char']),
        'weap': Picker(550, 160, 350, "무기 이미지", font, p2_state['weap']),
        'proj': Picker(550, 200, 350, "투사체 이미지", font, p2_state['proj']),
        'eff': Picker(550, 240, 350, "피격 이펙트", font, p2_state['eff']),
        'snd': Picker(550, 280, 350, "피격 사운드", font, p2_state['snd']),
        'arms': Picker(550, 320, 350, "무기 장착 (손 갯수)", font, arm_opts, 1),
        'type': Picker(550, 360, 350, "전투 타입", font, type_opts, 0),
        'hp': NumberInput(550, 400, 350, "체력 (HP)", font, 100),
        'atk': NumberInput(550, 440, 350, "공격력", font, 10),
        'speed': NumberInput(550, 480, 350, "이동 속도", font, 4.5),
        'cd': NumberInput(550, 520, 350, "공격 쿨다운", font, 180)
    }

    start_btn = Button(SCREEN_WIDTH//2 - 100, 580, 200, 50, "🚀 BATTLE START", large_font, (40, 150, 40), (60, 200, 60))
    
    # Upload Buttons
    up_btns = [
        Button(410, 120, 60, 28, "업로드", font, (100, 100, 150), (130, 130, 200)),
        Button(410, 160, 60, 28, "업로드", font, (100, 100, 150), (130, 130, 200)),
        Button(410, 200, 60, 28, "업로드", font, (100, 100, 150), (130, 130, 200)),
        Button(410, 240, 60, 28, "업로드", font, (100, 100, 150), (130, 130, 200)),
        Button(410, 280, 60, 28, "업로드", font, (100, 100, 150), (130, 130, 200)),
    ]
    up_cats = ['characters', 'weapons', 'projectiles', 'hit_effects', 'hit_sounds']

    def refresh_lists():
        for i, cat in enumerate(up_cats):
            new_list = get_opts(cat)
            
            # Maintain index if possible
            p1_val = p1_pickers[cat[:4]].get_val()
            p2_val = p2_pickers[cat[:4]].get_val()

            p1_pickers[cat[:4]].items = new_list
            p2_pickers[cat[:4]].items = new_list

            if p1_val in new_list: p1_pickers[cat[:4]].idx = new_list.index(p1_val)
            else: p1_pickers[cat[:4]].idx = 0
            
            if p2_val in new_list: p2_pickers[cat[:4]].idx = new_list.index(p2_val)
            else: p2_pickers[cat[:4]].idx = 0

    while True:
        pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
                
            for k in ['hp', 'atk', 'speed', 'cd']:
                p1_pickers[k].handle_event(event)
                p2_pickers[k].handle_event(event)
                
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1: # Left click
                    if start_btn.is_hovered:
                        return extract_config(p1_pickers), extract_config(p2_pickers)
                    
                    for k in ['char', 'weap', 'proj', 'eff', 'snd', 'arms', 'type']:
                        p1_pickers[k].handle_click(pos)
                        p2_pickers[k].handle_click(pos)
                    
                    for i, b in enumerate(up_btns):
                        if b.is_hovered:
                            uploaded = upload_file(up_cats[i])
                            if uploaded:
                                refresh_lists()

        # Update hovers
        start_btn.check_hover(pos)
        for b in up_btns: b.check_hover(pos)

        # Draw
        screen.fill((20, 20, 30))
        
        title = large_font.render("⚔️ 2D Auto Battle Simulator Custom UI ⚔️", True, COLOR_YELLOW)
        screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 30))
        
        p1t = large_font.render("Player 1 (RED) Configuration", True, P1_COLOR_GLOW)
        screen.blit(p1t, (50, 80))
        
        p2t = large_font.render("Player 2 (BLUE) Configuration", True, P2_COLOR_GLOW)
        screen.blit(p2t, (550, 80))

        for p in p1_pickers.values(): p.draw(screen)
        for p in p2_pickers.values(): p.draw(screen)
        for b in up_btns: b.draw(screen)

        start_btn.draw(screen)

        pygame.display.flip()
        clock.tick(30)

def extract_config(pickers):
    return {
        'char_img': pickers['char'].get_val(),
        'weapon_img': pickers['weap'].get_val(),
        'proj_img': pickers['proj'].get_val(),
        'effect_img': pickers['eff'].get_val(),
        'sound': pickers['snd'].get_val(),
        'arms': pickers['arms'].get_val(),
        'atk_type': pickers['type'].get_val(),
        'hp': pickers['hp'].get_val(),
        'atk': pickers['atk'].get_val(),
        'speed': pickers['speed'].get_val(),
        'cooldown': pickers['cd'].get_val()
    }

# ═══════════════════════════════════════════════════
# State: Battle
# ═══════════════════════════════════════════════════
def draw_background(surface):
    surface.fill(COLOR_BG)
    for x in range(0, SCREEN_WIDTH, 50): pygame.draw.line(surface, COLOR_BG_GRID, (x, 0), (x, SCREEN_HEIGHT))
    for y in range(0, SCREEN_HEIGHT, 50): pygame.draw.line(surface, COLOR_BG_GRID, (0, y), (SCREEN_WIDTH, y))

def run_battle(screen, c1, c2, font_hud):
    clock = pygame.time.Clock()
    font_dmg = pygame.font.SysFont("malgungothic", 20, bold=True)
    
    snd1 = load_sound('sounds', 'attack1.wav') or load_sound('sounds', 'attack1.ogg')
    snd2 = load_sound('sounds', 'attack2.wav') or load_sound('sounds', 'attack2.ogg')
    hit_snd_global = load_sound('sounds', 'hit.wav') or load_sound('sounds', 'hit.ogg')
    vic_snd = load_sound('sounds', 'victory.wav') or load_sound('sounds', 'victory.ogg')

    p1_hit_snd = load_sound('hit_sounds', c1['sound'])
    p2_hit_snd = load_sound('hit_sounds', c2['sound'])

    col1 = {'color':P1_COLOR, 'dark':P1_COLOR_DARK, 'glow':P1_COLOR_GLOW, 'proj':P1_PROJ_COLOR, 'proj_glow':P1_PROJ_GLOW, 'hp':COLOR_HP_RED, 'arm':P1_ARM_COLOR, 'arm_glow':P1_ARM_GLOW}
    col2 = {'color':P2_COLOR, 'dark':P2_COLOR_DARK, 'glow':P2_COLOR_GLOW, 'proj':P2_PROJ_COLOR, 'proj_glow':P2_PROJ_GLOW, 'hp':COLOR_HP_BLUE, 'arm':P2_ARM_COLOR, 'arm_glow':P2_ARM_GLOW}

    player1 = Character(150, 200, 1, 1, 1, "Player 1", c1, col1)
    player2 = Character(SCREEN_WIDTH-150, SCREEN_HEIGHT-200, -1, -1, 2, "Player 2", c2, col2)

    projectiles = []
    particles = []
    damage_texts = []
    game_over = False
    winner_name = ""
    winner_color = COLOR_WHITE

    running = True
    while running:
        current_time = pygame.time.get_ticks()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE: running = False

        if not game_over:
            player1.move(SCREEN_WIDTH, SCREEN_HEIGHT)
            player2.move(SCREEN_WIDTH, SCREEN_HEIGHT)

            # Character Collision Processing (Elastic Physics)
            dx = player1.x - player2.x
            dy = player1.y - player2.y
            dist = math.hypot(dx, dy)
            min_dist = player1.size + player2.size

            if dist < min_dist and dist != 0:
                nx = dx / dist
                ny = dy / dist
                overlap = min_dist - dist

                # Mass weighting by Max HP
                m1 = player1.max_hp
                m2 = player2.max_hp
                total_m = m1 + m2

                # Position separation to avoid getting stuck inside each other
                player1.x += nx * (overlap * (m2 / total_m))
                player1.y += ny * (overlap * (m2 / total_m))
                player2.x -= nx * (overlap * (m1 / total_m))
                player2.y -= ny * (overlap * (m1 / total_m))

                # Velocity vectors
                v1n = player1.dx * nx + player1.dy * ny
                v2n = player2.dx * nx + player2.dy * ny

                v1t_x = player1.dx - v1n * nx
                v1t_y = player1.dy - v1n * ny
                v2t_x = player2.dx - v2n * nx
                v2t_y = player2.dy - v2n * ny

                # 1D Elastic Collision along normal vector
                v1n_after = (v1n * (m1 - m2) + 2 * m2 * v2n) / total_m
                v2n_after = (v2n * (m2 - m1) + 2 * m1 * v1n) / total_m

                player1.dx = v1t_x + v1n_after * nx
                player1.dy = v1t_y + v1n_after * ny
                player2.dx = v2t_x + v2n_after * nx
                player2.dy = v2t_y + v2n_after * ny

            projs1 = player1.fire_projectile(current_time)
            if projs1:
                projectiles.extend(projs1)
                if snd1: snd1.play()

            projs2 = player2.fire_projectile(current_time)
            if projs2:
                projectiles.extend(projs2)
                if snd2: snd2.play()

            for proj in projectiles:
                proj.move()
                if not proj.alive: continue
                
                # Check Collision
                hit_target = None
                hit_color = None
                hit_effect_img = None
                hit_snd = None

                if proj.check_collision(player2):
                    hit_target, hit_color, hit_effect_img = player2, P1_PROJ_GLOW, player2.hit_effect_img
                    hit_snd = p2_hit_snd
                elif proj.check_collision(player1):
                    hit_target, hit_color, hit_effect_img = player1, P2_PROJ_GLOW, player1.hit_effect_img
                    hit_snd = p1_hit_snd

                if hit_target:
                    hit_target.take_damage(proj.damage)
                    proj.alive = False
                    
                    if hit_snd: hit_snd.play()
                    elif hit_snd_global: hit_snd_global.play()

                    # Melee Recoil (Deflect angle)
                    if getattr(proj, 'is_melee', False) and getattr(proj, 'source_arm', None):
                        # 역방향으로 튕기도록 각도를 크게 빼줌
                        proj.source_arm.current_angle -= max(math.pi * 0.25, 0.8)

                    if hit_effect_img:
                        particles.append(Particle(proj.x, proj.y, None, custom_img=hit_effect_img))
                    else:
                        for _ in range(10): particles.append(Particle(proj.x, proj.y, hit_color))
                    
                    dt_color = P1_COLOR_GLOW if hit_target == player2 else P2_COLOR_GLOW
                    damage_texts.append(DamageText(hit_target.x, hit_target.y - hit_target.size, proj.damage, dt_color, font_dmg))

            projectiles = [p for p in projectiles if p.alive]
            for p in particles: p.update()
            particles = [p for p in particles if p.lifetime > 0]
            for dt in damage_texts: dt.update()
            damage_texts = [dt for dt in damage_texts if dt.lifetime > 0]

            if not player1.alive:
                game_over, winner_name, winner_color = True, player2.name, P2_COLOR_GLOW
                if vic_snd: vic_snd.play()
            elif not player2.alive:
                game_over, winner_name, winner_color = True, player1.name, P1_COLOR_GLOW
                if vic_snd: vic_snd.play()

        # Render
        draw_background(screen)
        for proj in projectiles: proj.draw(screen)
        for p in particles: p.draw(screen)
        player1.draw(screen)
        player2.draw(screen)
        for dt in damage_texts: dt.draw(screen)

        # HUD
        hud_y, bar_w, bar_h = 15, 300, 22
        def draw_hp(x, y, name, color, w_color, hp, max_hp, is_right=False):
            ts = font_hud.render(name, True, w_color)
            screen.blit(ts, (x if not is_right else x + bar_w - ts.get_width(), hud_y - 2))
            pygame.draw.rect(screen, COLOR_HP_BG, (x, y, bar_w, bar_h), border_radius=4)
            r = hp / max_hp
            cw = int(bar_w * r)
            if cw > 0:
                c = color if r >= 0.3 else COLOR_RED
                pygame.draw.rect(screen, c, (x if not is_right else x + bar_w - cw, y, cw, bar_h), border_radius=4)
            pygame.draw.rect(screen, COLOR_HP_BORDER, (x, y, bar_w, bar_h), width=2, border_radius=4)
            hts = font_hud.render(f"{hp}/{max_hp}", True, COLOR_WHITE)
            screen.blit(hts, (x + bar_w//2 - hts.get_width()//2, y + 2))

        draw_hp(20, hud_y+26, player1.name, COLOR_HP_RED, P1_COLOR_GLOW, player1.hp, player1.max_hp)
        draw_hp(SCREEN_WIDTH-bar_w-20, hud_y+26, player2.name, COLOR_HP_BLUE, P2_COLOR_GLOW, player2.hp, player2.max_hp, True)

        if game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(150); overlay.fill(COLOR_BLACK)
            screen.blit(overlay, (0, 0))
            wf = pygame.font.SysFont("malgungothic", 56, bold=True)
            sf = pygame.font.SysFont("malgungothic", 24)
            wt = wf.render(f"🏆 {winner_name} 승리!", True, winner_color)
            st = sf.render("ESC: 메뉴로 돌아가기", True, COLOR_WHITE)
            screen.blit(wt, (SCREEN_WIDTH//2 - wt.get_width()//2, SCREEN_HEIGHT//2 - 60))
            screen.blit(st, (SCREEN_WIDTH//2 - st.get_width()//2, SCREEN_HEIGHT//2 + 20))

        pygame.display.flip()
        clock.tick(FPS)

def main():
    try:
        pygame.init()
    except Exception as e:
        print(f"Failed to load pygame: {e}")
        return

    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("⚔️ 2D 자동 전투 시뮬레이터 UI 기반")
    font = pygame.font.SysFont("malgungothic", 16)
    large_font = pygame.font.SysFont("malgungothic", 24, bold=True)

    while True:
        # 1. Main Menu State
        p1_conf, p2_conf = main_menu(screen, font, large_font)
        
        # 2. Battle State
        run_battle(screen, p1_conf, p2_conf, font)

if __name__ == "__main__":
    main()
