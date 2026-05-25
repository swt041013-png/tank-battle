import tkinter as tk
import random
import math

CANVAS_W = 800
CANVAS_H = 600
CELL = 40
COLS = CANVAS_W // CELL
ROWS = CANVAS_H // CELL

DIRS = {
    'Up':    (0, -1),
    'Down':  (0,  1),
    'Left':  (-1, 0),
    'Right': ( 1, 0),
}

class Bullet:
    def __init__(self, x, y, dx, dy, owner):
        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.owner = owner  # 'player' or 'enemy'
        self.alive = True
        self.speed = 8

    def move(self):
        self.x += self.dx * self.speed
        self.y += self.dy * self.speed
        if self.x < 0 or self.x > CANVAS_W or self.y < 0 or self.y > CANVAS_H:
            self.alive = False


class Tank:
    def __init__(self, col, row, color, direction='Up'):
        self.col = col
        self.row = row
        self.color = color
        self.direction = direction
        self.alive = True
        self.shoot_cooldown = 0

    @property
    def x(self):
        return self.col * CELL + CELL // 2

    @property
    def y(self):
        return self.row * CELL + CELL // 2

    def get_rect(self):
        half = CELL // 2 - 2
        return self.x - half, self.y - half, self.x + half, self.y + half

    def shoot(self):
        if self.shoot_cooldown > 0:
            return None
        self.shoot_cooldown = 20
        dx, dy = DIRS[self.direction]
        owner = 'player' if self.color == '#4CAF50' else 'enemy'
        return Bullet(self.x, self.y, dx, dy, owner)

    def try_move(self, direction, walls):
        dc, dr = DIRS[direction]
        nc = self.col + dc
        nr = self.row + dr
        self.direction = direction
        if 0 <= nc < COLS and 0 <= nr < ROWS and (nc, nr) not in walls:
            self.col = nc
            self.row = nr


class EnemyTank(Tank):
    def __init__(self, col, row):
        super().__init__(col, row, '#F44336', random.choice(list(DIRS.keys())))
        self.move_timer = 0
        self.move_interval = random.randint(20, 50)

    def ai_update(self, walls, player, bullets):
        self.move_timer += 1
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.move_interval = random.randint(20, 50)

            # 尝试朝玩家方向移动
            dc = player.col - self.col
            dr = player.row - self.row

            choices = []
            if abs(dc) >= abs(dr):
                choices = [('Right' if dc > 0 else 'Left'), ('Down' if dr > 0 else 'Up')]
            else:
                choices = [('Down' if dr > 0 else 'Up'), ('Right' if dc > 0 else 'Left')]
            choices += random.sample(list(DIRS.keys()), 2)

            for d in choices:
                c2, r2 = self.col + DIRS[d][0], self.row + DIRS[d][1]
                if 0 <= c2 < COLS and 0 <= r2 < ROWS and (c2, r2) not in walls:
                    self.direction = d
                    self.col = c2
                    self.row = r2
                    break

        # 随机射击
        if random.random() < 0.02:
            b = self.shoot()
            if b:
                bullets.append(b)


class Game:
    def __init__(self, root):
        self.root = root
        self.root.title("坦克大战")
        self.root.resizable(False, False)

        self.canvas = tk.Canvas(root, width=CANVAS_W, height=CANVAS_H, bg='#1a1a2e')
        self.canvas.pack()

        self.info_frame = tk.Frame(root, bg='#16213e')
        self.info_frame.pack(fill=tk.X)
        self.score_label = tk.Label(self.info_frame, text="得分: 0", fg='white', bg='#16213e', font=('Arial', 14, 'bold'))
        self.score_label.pack(side=tk.LEFT, padx=10, pady=4)
        self.lives_label = tk.Label(self.info_frame, text="生命: ♥♥♥", fg='#F44336', bg='#16213e', font=('Arial', 14, 'bold'))
        self.lives_label.pack(side=tk.LEFT, padx=10)
        self.level_label = tk.Label(self.info_frame, text="关卡: 1", fg='#FFD700', bg='#16213e', font=('Arial', 14, 'bold'))
        self.level_label.pack(side=tk.RIGHT, padx=10)

        self.keys = set()
        self.root.bind('<KeyPress>', self.on_key_press)
        self.root.bind('<KeyRelease>', self.on_key_release)
        self.root.bind('<space>', self.on_space)

        self.score = 0
        self.lives = 3
        self.level = 1
        self.game_over = False
        self.paused = False

        self.init_level()
        self.loop()

    def init_level(self):
        self.walls = self.generate_walls()
        self.player = Tank(COLS // 2, ROWS - 2, '#4CAF50', 'Up')
        self.bullets = []
        enemy_count = 3 + self.level * 2
        self.enemies = []
        positions = [(1, 1), (COLS - 2, 1), (COLS // 2, 1),
                     (1, ROWS // 2), (COLS - 2, ROWS // 2),
                     (COLS // 4, 1), (3 * COLS // 4, 1)]
        random.shuffle(positions)
        for i in range(min(enemy_count, len(positions))):
            c, r = positions[i]
            if (c, r) not in self.walls:
                self.enemies.append(EnemyTank(c, r))

    def generate_walls(self):
        walls = set()
        # 边界砖块
        for c in range(COLS):
            walls.add((c, 0))
            walls.add((c, ROWS - 1))
        for r in range(ROWS):
            walls.add((0, r))
            walls.add((COLS - 1, r))
        # 随机内部墙
        for _ in range(COLS * ROWS // 6):
            c = random.randint(1, COLS - 2)
            r = random.randint(1, ROWS - 2)
            # 保留出生点
            if (c, r) not in [(COLS // 2, ROWS - 2), (COLS // 2, ROWS - 3)]:
                walls.add((c, r))
        return walls

    def on_key_press(self, e):
        self.keys.add(e.keysym)
        if e.keysym == 'p':
            self.paused = not self.paused
        if e.keysym == 'r' and self.game_over:
            self.restart()

    def on_key_release(self, e):
        self.keys.discard(e.keysym)

    def on_space(self, e):
        if not self.game_over and not self.paused and self.player.alive:
            b = self.player.shoot()
            if b:
                self.bullets.append(b)

    def restart(self):
        self.score = 0
        self.lives = 3
        self.level = 1
        self.game_over = False
        self.init_level()

    def update(self):
        if self.game_over or self.paused:
            return

        # 玩家移动
        if self.player.alive:
            if self.player.shoot_cooldown > 0:
                self.player.shoot_cooldown -= 1
            for key in ['Up', 'Down', 'Left', 'Right', 'w', 's', 'a', 'd']:
                mapped = key
                if key == 'w': mapped = 'Up'
                elif key == 's': mapped = 'Down'
                elif key == 'a': mapped = 'Left'
                elif key == 'd': mapped = 'Right'
                if key in self.keys or mapped in self.keys:
                    self.player.try_move(mapped, self.walls)
                    break

        # 敌人 AI
        for e in self.enemies:
            if e.alive:
                if e.shoot_cooldown > 0:
                    e.shoot_cooldown -= 1
                e.ai_update(self.walls, self.player, self.bullets)

        # 子弹移动
        for b in self.bullets:
            b.move()

        # 碰撞检测
        to_remove_bullets = []
        for b in self.bullets:
            if not b.alive:
                to_remove_bullets.append(b)
                continue

            bx, by = b.x, b.y
            bc = int(bx // CELL)
            br = int(by // CELL)

            # 打墙
            if (bc, br) in self.walls:
                b.alive = False
                to_remove_bullets.append(b)
                continue

            # 玩家子弹打敌人
            if b.owner == 'player':
                for e in self.enemies:
                    if e.alive and abs(bx - e.x) < CELL - 4 and abs(by - e.y) < CELL - 4:
                        e.alive = False
                        b.alive = False
                        self.score += 100
                        to_remove_bullets.append(b)
                        break

            # 敌人子弹打玩家
            elif b.owner == 'enemy' and self.player.alive:
                if abs(bx - self.player.x) < CELL - 4 and abs(by - self.player.y) < CELL - 4:
                    b.alive = False
                    to_remove_bullets.append(b)
                    self.lives -= 1
                    if self.lives <= 0:
                        self.player.alive = False
                        self.game_over = True
                    else:
                        # 重置玩家位置
                        self.player.col = COLS // 2
                        self.player.row = ROWS - 2

        self.bullets = [b for b in self.bullets if b not in to_remove_bullets]

        # 移除死亡敌人
        self.enemies = [e for e in self.enemies if e.alive]

        # 过关
        if not self.enemies:
            self.level += 1
            self.init_level()

        # 更新标签
        self.score_label.config(text=f"得分: {self.score}")
        self.lives_label.config(text="生命: " + "♥" * max(0, self.lives))
        self.level_label.config(text=f"关卡: {self.level}")

    def draw(self):
        self.canvas.delete('all')

        # 绘制地板格子
        for c in range(COLS):
            for r in range(ROWS):
                x1, y1 = c * CELL, r * CELL
                x2, y2 = x1 + CELL, y1 + CELL
                self.canvas.create_rectangle(x1, y1, x2, y2, fill='#0f3460', outline='#16213e', width=1)

        # 绘制墙
        for (c, r) in self.walls:
            x1, y1 = c * CELL + 1, r * CELL + 1
            x2, y2 = (c + 1) * CELL - 1, (r + 1) * CELL - 1
            self.canvas.create_rectangle(x1, y1, x2, y2, fill='#533483', outline='#7a4dbc', width=1)
            # 砖块纹理
            mid_x = (x1 + x2) // 2
            mid_y = (y1 + y2) // 2
            self.canvas.create_line(x1, mid_y, x2, mid_y, fill='#6a55a0', width=1)
            self.canvas.create_line(mid_x, y1, mid_x, mid_y, fill='#6a55a0', width=1)

        # 绘制玩家
        if self.player.alive:
            self.draw_tank(self.player)

        # 绘制敌人
        for e in self.enemies:
            self.draw_tank(e)

        # 绘制子弹
        for b in self.bullets:
            color = '#FFFF00' if b.owner == 'player' else '#FF6600'
            self.canvas.create_oval(b.x - 4, b.y - 4, b.x + 4, b.y + 4, fill=color, outline='white')

        # 暂停提示
        if self.paused:
            self.canvas.create_rectangle(250, 250, 550, 350, fill='#000000', outline='#FFD700', width=3)
            self.canvas.create_text(400, 300, text="已暂停  按 P 继续", fill='#FFD700', font=('Arial', 22, 'bold'))

        # 游戏结束
        if self.game_over:
            self.canvas.create_rectangle(150, 220, 650, 380, fill='#000000', outline='#F44336', width=3)
            self.canvas.create_text(400, 265, text="游戏结束", fill='#F44336', font=('Arial', 28, 'bold'))
            self.canvas.create_text(400, 315, text=f"最终得分: {self.score}", fill='white', font=('Arial', 18))
            self.canvas.create_text(400, 355, text="按 R 重新开始", fill='#4CAF50', font=('Arial', 16))

    def draw_tank(self, tank):
        x, y = tank.x, tank.y
        half = CELL // 2 - 3
        c = tank.color

        # 车身
        self.canvas.create_rectangle(x - half, y - half, x + half, y + half,
                                     fill=c, outline='white', width=1)

        # 炮管方向
        d = tank.direction
        bx, by = x, y
        if d == 'Up':    bx, by = x, y - half - 8
        elif d == 'Down': bx, by = x, y + half + 8
        elif d == 'Left': bx, by = x - half - 8, y
        elif d == 'Right': bx, by = x + half + 8, y

        # 炮管
        self.canvas.create_line(x, y, bx, by, fill='white', width=5, capstyle=tk.ROUND)

        # 炮塔圆圈
        self.canvas.create_oval(x - 7, y - 7, x + 7, y + 7, fill='white', outline=c, width=2)

    def loop(self):
        self.update()
        self.draw()
        self.root.after(33, self.loop)  # ~30 FPS


if __name__ == '__main__':
    root = tk.Tk()
    game = Game(root)
    root.mainloop()
