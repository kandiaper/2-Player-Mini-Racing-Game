"""2 PLAYER RACING CHALLENGE - compact version (Python + Pygame, no files needed)
P1 (Red): W S A D + LEFT SHIFT nitro | P2 (Blue): arrows + RIGHT SHIFT nitro | P = pause"""
import pygame, random, math, sys
pygame.display.init()
pygame.font.init()
W, H = 1200, 700
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("2 Player Racing Challenge")
clock = pygame.time.Clock()
FONTS = "impact,arialblack,arial"
title_font = pygame.font.SysFont(FONTS, 84)
head_font = pygame.font.SysFont(FONTS, 38)
number_font = pygame.font.SysFont(FONTS, 130)
speed_font = pygame.font.SysFont(FONTS, 32)
font = pygame.font.SysFont("arial", 22, bold=True)
small = pygame.font.SysFont("arial", 16, bold=True)

# ---------- constants ----------
WHITE, BLACK, RED, BLUE = (255, 255, 255), (0, 0, 0), (230, 50, 60), (50, 120, 255)
YELLOW, GREEN, CYAN = (255, 210, 50), (60, 220, 100), (0, 210, 255)
GREY, PANEL, ASPHALT, GRASS = (170, 175, 200), (22, 28, 50), (58, 58, 64), (46, 132, 52)
CX, CY = W // 2, H // 2
OUTER_A, OUTER_B, INNER_A, INNER_B, MID_A, MID_B = 560, 320, 370, 140, 465, 230
LINE_X = 612
CHECKPOINT = pygame.Rect(CX - 150, 30, 300, 190)
LEVELS = {"EASY": (1, 1), "MEDIUM": (2, 6), "HARD": (3, 12)}     # name: (laps, obstacles)
LEVEL_COLORS = {"EASY": GREEN, "MEDIUM": YELLOW, "HARD": RED}
CAR_W, CAR_H = 44, 80
MAX_SPEED, NITRO_SPEED, GRASS_SPEED = 4.2, 6.0, 1.6
ACCEL, BRAKE, FRICTION, NITRO_POWER, TURN = 0.06, 0.15, 0.03, 0.12, 3.2
play_button = pygame.Rect(W // 2 - 130, 390, 260, 64)
level_buttons = {n: pygame.Rect(400 + i * 140, 300, 120, 46) for i, n in enumerate(LEVELS)}
left_button = pygame.Rect(W // 2 - 270, 470, 250, 60)
right_button = pygame.Rect(W // 2 + 20, 470, 250, 60)

# ---------- game variables ----------
state, frame_count, countdown, go_timer, race_frames = "menu", 0, 0, 0, 0
level, total_laps, obstacle_count = "EASY", 1, 1
winner, players, obstacles = None, [], []
background = road_mask = None

# ---------- track helpers ----------
def is_on_road(x, y):
    if not (0 <= x < W and 0 <= y < H):
        return False
    return road_mask.get_at((int(x), int(y)))[0] > 128
def rect_on_road(r):
    pts = [(r.left - 8, r.top - 8), (r.right + 8, r.top - 8), (r.left - 8, r.bottom + 8),
           (r.right + 8, r.bottom + 8), r.center]
    return all(is_on_road(x, y) for x, y in pts)
def heading(angle):
    a = math.radians(angle)
    return math.cos(a), -math.sin(a)          # minus: screen y axis points DOWN
def oval_point(a, b, deg):
    r = math.radians(deg)
    return CX + a * math.cos(r), CY - b * math.sin(r)
def build_background():
    global road_mask
    outer = (CX - OUTER_A, CY - OUTER_B, OUTER_A * 2, OUTER_B * 2)
    inner = (CX - INNER_A, CY - INNER_B, INNER_A * 2, INNER_B * 2)
    road_mask = pygame.Surface((W, H))        # white = road, black = grass
    road_mask.fill(BLACK)
    pygame.draw.ellipse(road_mask, WHITE, outer)
    pygame.draw.ellipse(road_mask, BLACK, inner)
    bg = pygame.Surface((W, H))
    bg.fill(GRASS)
    pygame.draw.ellipse(bg, ASPHALT, outer)
    pygame.draw.ellipse(bg, GRASS, inner)
    for i in range(360):                      # red / white kerbs
        color = RED if (i // 3) % 2 == 0 else WHITE
        for a, b in ((OUTER_A, OUTER_B), (INNER_A, INNER_B)):
            pygame.draw.line(bg, color, oval_point(a, b, i), oval_point(a, b, i + 1), 12)
    for i in range(0, 360, 6):                # dashed middle line
        pygame.draw.line(bg, (235, 235, 235), oval_point(MID_A, MID_B, i), oval_point(MID_A, MID_B, i + 3), 4)
    for y in (535, 625):                      # start boxes
        pygame.draw.rect(bg, (230, 230, 230), (470, y - 26, 100, 52), 2)
    for row in range(15):                     # checkered finish line
        for col in range(2):
            color = WHITE if (row + col) % 2 == 0 else BLACK
            pygame.draw.rect(bg, color, (LINE_X - 12 + col * 12, 490 + row * 12, 12, 12))
    label = small.render("START / FINISH", True, WHITE)
    bg.blit(label, label.get_rect(center=(LINE_X, 470)))
    return bg

# ---------- setup ----------
def make_car_image(color, stripe):
    img = pygame.Surface((CAR_W + 20, CAR_H + 20), pygame.SRCALPHA)
    x, y, cx, bottom = 10, 10, 10 + CAR_W // 2, 10 + CAR_H
    dark = tuple(c // 2 for c in color)
    for wy in (y + 12, bottom - 26):          # wheels
        pygame.draw.rect(img, (15, 15, 15), (x - 5, wy, 9, 18), border_radius=3)
        pygame.draw.rect(img, (15, 15, 15), (x + CAR_W - 4, wy, 9, 18), border_radius=3)
    body = [(cx - 8, y), (cx + 8, y), (x + CAR_W - 4, y + 20), (x + CAR_W, y + 45), (x + CAR_W - 2, bottom - 8),
            (x + CAR_W - 8, bottom), (x + 8, bottom), (x + 2, bottom - 8), (x, y + 45), (x + 4, y + 20)]
    pygame.draw.polygon(img, color, body)
    pygame.draw.polygon(img, dark, body, 2)
    pygame.draw.rect(img, stripe, (cx - 3, y + 3, 6, CAR_H - 14))
    pygame.draw.ellipse(img, (25, 35, 55), (x + 9, y + 28, CAR_W - 18, 28))
    pygame.draw.ellipse(img, (255, 245, 150), (cx - 14, y + 10, 8, 5))
    pygame.draw.ellipse(img, (255, 245, 150), (cx + 6, y + 10, 8, 5))
    return img
def reset_game():
    global players, obstacles, winner, race_frames, go_timer
    winner, race_frames, go_timer = None, 0, 0
    specs = [("PLAYER 1", RED, WHITE, 535, (pygame.K_w, pygame.K_s, pygame.K_a, pygame.K_d, pygame.K_LSHIFT)),
             ("PLAYER 2", BLUE, YELLOW, 625, (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RSHIFT))]
    players = []
    for name, color, stripe, y, keys in specs:
        players.append({"name": name, "color": color, "image": make_car_image(color, stripe),
                        "x": 520, "y": y, "old_x": 520, "angle": 0, "speed": 0, "laps": 0, "progress": 0,
                        "checkpoint": False, "nitro": 100, "nitro_active": False, "stun": 0,
                        "lap_flash": 0, "keys": dict(zip(("up", "down", "left", "right", "nitro"), keys))})
    obstacles, attempts = [], 0               # obstacles: on the road, away from the start and each other
    while len(obstacles) < obstacle_count and attempts < 3000:
        attempts += 1
        x, y = random.randint(50, W - 90), random.randint(40, H - 80)
        rect = pygame.Rect(x, y, 36, 36)
        ok = rect_on_road(rect) and not (350 < x < 700 and y > 430)
        ok = ok and all(math.hypot(o["rect"].x - x, o["rect"].y - y) >= 110 for o in obstacles)
        if ok:
            obstacles.append({"rect": rect, "kind": random.choice(["cone", "tyre"])})
def set_level(name):
    global level, total_laps, obstacle_count
    level = name
    total_laps, obstacle_count = LEVELS[name]
def start_race():
    global state, countdown
    reset_game()
    countdown, state = 180, "countdown"
def go_to_menu():
    global state
    reset_game()
    state = "menu"

# ---------- game logic ----------
def move_player(p, pressed):
    k = p["keys"]
    p["old_x"] = p["x"]
    on_road = is_on_road(p["x"], p["y"])
    if p["stun"] > 0:                         # crashed: spin and lose control
        p["stun"] -= 1
        p["speed"] *= 0.9
        p["angle"] += 18
        p["nitro_active"] = False
    else:
        wants_nitro = pressed[k["nitro"]] and p["nitro"] > 0
        p["nitro_active"] = wants_nitro
        top = NITRO_SPEED if wants_nitro else MAX_SPEED
        if not on_road:
            top = GRASS_SPEED
        if pressed[k["up"]]:
            if p["speed"] < top:
                p["speed"] += ACCEL
        elif pressed[k["down"]]:
            p["speed"] -= BRAKE
        else:
            p["speed"] -= FRICTION
        if wants_nitro:
            if p["speed"] < top:
                p["speed"] += NITRO_POWER
            p["nitro"] -= 0.8
        elif not pressed[k["nitro"]]:
            p["nitro"] = min(100, p["nitro"] + 0.2)
        if p["speed"] > top:                  # above top speed: slow down smoothly
            p["speed"] = max(top, p["speed"] - 0.1)
        p["speed"] = max(0, p["speed"])
        if p["speed"] > 0.3:                  # steer only while moving
            if pressed[k["left"]]:
                p["angle"] += TURN
            if pressed[k["right"]]:
                p["angle"] -= TURN
    dx, dy = heading(p["angle"])
    p["x"] = max(20, min(W - 20, p["x"] + dx * p["speed"]))
    p["y"] = max(40, min(H - 40, p["y"] + dy * p["speed"]))
    # laps: pass the top checkpoint, then cross the finish line
    if CHECKPOINT.collidepoint(int(p["x"]), int(p["y"])):
        p["checkpoint"] = True
    if p["old_x"] < LINE_X <= p["x"] and p["y"] > 480 and p["checkpoint"]:
        p["laps"] += 1
        p["checkpoint"] = False
        p["lap_flash"] = 90
    p["lap_flash"] = max(0, p["lap_flash"] - 1)
    if p["laps"] >= total_laps:               # progress in percent
        p["progress"] = 100
    else:
        theta = math.degrees(math.atan2(-(p["y"] - CY), p["x"] - CX))
        fraction = ((theta + 90) % 360) / 360
        if fraction > 0.8 and not p["checkpoint"]:
            fraction = 0
        p["progress"] = (p["laps"] + fraction) / total_laps * 100
def check_obstacle_hit(p):
    if p["stun"] > 0:
        return
    box = pygame.Rect(int(p["x"]) - 15, int(p["y"]) - 15, 30, 30)
    for item in obstacles:
        if box.colliderect(item["rect"]):
            dx, dy = heading(p["angle"])
            p["x"] -= dx * 45                 # bounce back
            p["y"] -= dy * 45
            p["speed"], p["stun"] = 0, 40
            break
def check_car_bump():
    a, b = players
    dx, dy = b["x"] - a["x"], b["y"] - a["y"]
    dist = math.hypot(dx, dy)
    if dist < 50:
        if dist == 0:
            dx, dy, dist = 1, 0, 1
        px, py = dx / dist * 3, dy / dist * 3
        a["x"] -= px
        a["y"] -= py
        b["x"] += px
        b["y"] += py
        a["speed"] *= 0.97
        b["speed"] *= 0.97
def update_play():
    global race_frames, go_timer, winner, state
    race_frames += 1
    go_timer = max(0, go_timer - 1)
    pressed = pygame.key.get_pressed()
    for p in players:
        move_player(p, pressed)
        check_obstacle_hit(p)
    check_car_bump()
    done = [p for p in players if p["laps"] >= total_laps]
    if len(done) == 2:                        # same frame: the one further right wins
        winner = max(players, key=lambda p: p["x"])
    elif done:
        winner = done[0]
    if winner:
        state = "winner"

# ---------- drawing ----------
def draw_text(msg, f, color, x, y, center=True):
    img = f.render(msg, True, color)
    screen.blit(img, img.get_rect(center=(x, y)) if center else img.get_rect(midleft=(x, y)))
def draw_text_shadow(msg, f, color, x, y):
    draw_text(msg, f, BLACK, x + 4, y + 4)
    draw_text(msg, f, color, x, y)
def draw_button(rect, label, mouse):
    color = (70, 210, 120) if rect.collidepoint(mouse) else (40, 165, 95)
    pygame.draw.rect(screen, (20, 90, 50), (rect.x, rect.y + 5, rect.width, rect.height), border_radius=16)
    pygame.draw.rect(screen, color, rect, border_radius=16)
    pygame.draw.rect(screen, WHITE, rect, 3, border_radius=16)
    draw_text(label, head_font, WHITE, rect.centerx, rect.centery)
def draw_bar(x, y, width, height, fraction, color):
    fraction = max(0, min(1, fraction))
    pygame.draw.rect(screen, (50, 55, 80), (x, y, width, height), border_radius=height // 2)
    if fraction > 0:
        pygame.draw.rect(screen, color, (x, y, int(width * fraction), height), border_radius=height // 2)
    pygame.draw.rect(screen, (200, 205, 230), (x, y, width, height), 2, border_radius=height // 2)
def draw_player_hud(p, x, y):
    box = pygame.Rect(x, y, 410, 95)
    pygame.draw.rect(screen, PANEL, box, border_radius=12)
    pygame.draw.rect(screen, p["color"], box, 3, border_radius=12)
    draw_text(p["name"], font, p["color"], x + 14, y + 20, False)
    flash = p["lap_flash"] > 0 and (p["lap_flash"] // 8) % 2 == 0
    draw_text("LAP %d/%d" % (min(p["laps"] + 1, total_laps), total_laps), font, YELLOW if flash else WHITE, x + 135, y + 20, False)
    draw_bar(x + 14, y + 38, 250, 14, p["progress"] / 100, p["color"])
    draw_text("%d%%" % p["progress"], small, WHITE, x + 272, y + 45, False)
    nitro_color = (255, 150, 0) if p["nitro_active"] else CYAN
    draw_bar(x + 14, y + 62, 250, 12, p["nitro"] / 100, nitro_color)
    draw_text("NITRO", small, nitro_color, x + 272, y + 68, False)
    draw_text(str(int(p["speed"] * 40)), speed_font, WHITE, x + 350, y + 38)
    draw_text("km/h", small, GREY, x + 350, y + 66)
def draw_obstacle(item):
    rect = item["rect"]
    cx, cy = rect.center
    pygame.draw.ellipse(screen, (35, 35, 40), (rect.x + 3, rect.y + 5, 36, 34))
    if item["kind"] == "cone":
        pygame.draw.rect(screen, (30, 30, 30), (rect.x + 1, rect.y + 1, 34, 34), border_radius=4)
        for radius, color in ((15, (255, 120, 20)), (9, WHITE), (5, (255, 120, 20))):
            pygame.draw.circle(screen, color, (cx, cy), radius)
    else:
        for radius, color in ((17, (20, 20, 20)), (11, (90, 90, 95)), (6, (30, 30, 32))):
            pygame.draw.circle(screen, color, (cx, cy), radius)
def draw_race_screen():
    screen.blit(background, (0, 0))
    for item in obstacles:
        draw_obstacle(item)
    for p in players:
        rotated = pygame.transform.rotate(p["image"], p["angle"] - 90)
        screen.blit(rotated, rotated.get_rect(center=(int(p["x"]), int(p["y"]))))
    strip = pygame.Surface((W, 30))
    strip.set_alpha(215)
    strip.fill((12, 15, 30))
    screen.blit(strip, (0, 0))
    screen.blit(strip, (0, H - 30))
    draw_text("TIME  %.1f s" % (race_frames / 60), font, YELLOW, W // 2, 15)
    draw_text("P = PAUSE", small, GREY, W - 90, 15)
    draw_text("P1: W A S D + L-SHIFT nitro   |   P2: ARROWS + R-SHIFT nitro   |   Finish %d laps first!" % total_laps,
              small, GREY, W // 2, H - 15)
    for i, p in enumerate(players):
        draw_player_hud(p, 395, 240 + i * 105)
def draw_overlay(alpha):
    layer = pygame.Surface((W, H))
    layer.set_alpha(alpha)
    layer.fill(BLACK)
    screen.blit(layer, (0, 0))
def draw_controls_box(box, title, color, lines):
    pygame.draw.rect(screen, PANEL, box, border_radius=16)
    pygame.draw.rect(screen, color, box, 3, border_radius=16)
    draw_text(title, head_font, color, box.centerx, box.y + 40)
    for i, (key, action) in enumerate(lines):
        draw_text(key, font, YELLOW, box.x + 25, box.y + 100 + i * 45, False)
        draw_text(action, font, WHITE, box.x + 165, box.y + 100 + i * 45, False)
def draw_menu(mouse):
    screen.blit(background, (0, 0))
    draw_overlay(120)
    pulse = int((math.sin(frame_count * 0.08) + 1) * 30)
    draw_text_shadow("MINI RACING", title_font, (255, 190 + pulse, 40), W // 2, 95)
    draw_text_shadow("C H A L L E N G E", head_font, CYAN, W // 2, 160)
    draw_controls_box(pygame.Rect(60, 215, 330, 270), "PLAYER 1  RED", RED,
                      [("W", "Accelerate"), ("S", "Brake"), ("A / D", "Turn"), ("L-SHIFT", "Nitro boost")])
    draw_controls_box(pygame.Rect(810, 215, 330, 270), "PLAYER 2  BLUE", BLUE,
                      [("UP", "Accelerate"), ("DOWN", "Brake"), ("LEFT / RIGHT", "Turn"), ("R-SHIFT", "Nitro boost")])
    draw_text("SELECT LEVEL", small, WHITE, W // 2, 278)
    for name, rect in level_buttons.items():
        color = LEVEL_COLORS[name]
        if name == level:
            pygame.draw.rect(screen, color, rect, border_radius=12)
        else:
            pygame.draw.rect(screen, PANEL, rect, border_radius=12)
            pygame.draw.rect(screen, color, rect, 3, border_radius=12)
        draw_text(name, font, BLACK if name == level else color, rect.centerx, rect.centery)
    draw_button(play_button, "PLAY", mouse)
    draw_text("%s:  %d lap(s),  %d obstacle(s)" % (level, total_laps, obstacle_count), font, LEVEL_COLORS[level], W // 2, 485)
    draw_text("Grass slows you down", small, GREY, W // 2, 512)
    draw_text("1 / 2 / 3 = level   |   ENTER = play   |   ESC = quit", small, GREY, W // 2, 545)
def draw_end_screen(mouse):                   # used for both PAUSED and the winner screen
    draw_race_screen()
    draw_overlay(170 if state == "paused" else 190)
    if state == "paused":
        draw_text_shadow("PAUSED", title_font, YELLOW, W // 2, 300)
        draw_button(left_button, "RESUME", mouse)
        draw_text("P = resume   |   M = main menu", small, GREY, W // 2, 560)
    else:
        draw_text_shadow("RACE FINISHED!", head_font, YELLOW, W // 2, 175)
        draw_text_shadow(winner["name"] + " WINS!", title_font, winner["color"], W // 2, 255)
        draw_text("Level: %s   |   Race time: %.1f seconds" % (level, race_frames / 60), font, WHITE, W // 2, 330)
        for i, p in enumerate(players):
            draw_text("%s:  %d/%d laps  (%d%%)" % (p["name"], min(p["laps"], total_laps), total_laps, p["progress"]),
                      font, p["color"], W // 2, 375 + i * 35)
        draw_button(left_button, "PLAY AGAIN", mouse)
        draw_text("R = play again   |   M = main menu   |   ESC = quit", small, GREY, W // 2, 565)
    draw_button(right_button, "MAIN MENU", mouse)

# ---------- main program ----------
background = build_background()
reset_game()
LEVEL_KEYS = {pygame.K_1: "EASY", pygame.K_2: "MEDIUM", pygame.K_3: "HARD"}
running = True
while running:
    clock.tick(60)
    frame_count += 1
    mouse = pygame.mouse.get_pos()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            left, right = left_button.collidepoint(event.pos), right_button.collidepoint(event.pos)
            if state == "menu":
                if play_button.collidepoint(event.pos):
                    start_race()
                for name, rect in level_buttons.items():
                    if rect.collidepoint(event.pos):
                        set_level(name)
            elif state == "winner" and left:
                start_race()
            elif state == "paused" and left:
                state = "play"
            elif state in ("winner", "paused") and right:
                go_to_menu()
        elif event.type == pygame.KEYDOWN:
            key = event.key
            if state == "menu":
                if key in (pygame.K_RETURN, pygame.K_SPACE):
                    start_race()
                elif key in LEVEL_KEYS:
                    set_level(LEVEL_KEYS[key])
                elif key == pygame.K_ESCAPE:
                    running = False
            elif state == "countdown" and key == pygame.K_ESCAPE:
                go_to_menu()
            elif state in ("play", "paused") and key in (pygame.K_p, pygame.K_ESCAPE):
                state = "paused" if state == "play" else "play"
            elif state == "paused" and key == pygame.K_m:
                go_to_menu()
            elif state == "winner":
                if key in (pygame.K_r, pygame.K_RETURN):
                    start_race()
                elif key == pygame.K_m:
                    go_to_menu()
                elif key == pygame.K_ESCAPE:
                    running = False
    if state == "menu":
        draw_menu(mouse)
    elif state == "countdown":
        countdown -= 1
        if countdown <= 0:
            go_timer, state = 50, "play"
        draw_race_screen()
        draw_text_shadow("GET READY!", head_font, WHITE, W // 2, 120)
        draw_text_shadow(str((max(countdown, 1) - 1) // 60 + 1), number_font, YELLOW, W // 2, 520)
    elif state == "play":
        update_play()
        draw_race_screen()
        if go_timer > 0:
            draw_text_shadow("GO!", number_font, GREEN, W // 2, 520)
    else:                                     # "paused" or "winner"
        draw_end_screen(mouse)
    pygame.display.flip()
pygame.quit()
sys.exit()
