#!/usr/bin/env python3
"""
mini_rogue
端末（CUI）で動く超シンプルなローグライク風ゲーム

目的：
- Pythonの基本構文に慣れる
- 状態管理（位置・HP・スコア）を理解する
- ゲームループの考え方を掴む
"""

import os
import random
import sys
import termios
import tty
from dataclasses import dataclass

# -----------------------------
# ゲーム全体の定数設定
# -----------------------------
W, H = 30, 15          # フィールドの幅と高さ
NUM_WALLS = 40         # ランダム壁の数
NUM_ENEMIES = 3        # 敵の数
TREASURES_TO_WIN = 5  # 勝利条件（宝の取得数）

# -----------------------------
# 画面クリア
# -----------------------------
def clear():
    """端末画面をクリアする"""
    os.system("clear")

# -----------------------------
# 値の範囲制限
# -----------------------------
def clamp(v, lo, hi):
    """
    v を lo〜hi の範囲に収める
    """
    return lo if v < lo else hi if v > hi else v

# -----------------------------
# Enter不要の1文字入力
# -----------------------------
def getch():
    """
    キー入力を1文字だけ取得（Enter不要）
    WSL / Linux 端末用
    """
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return ch

# -----------------------------
# 座標を表すデータ構造
# -----------------------------
@dataclass
class Pos:
    x: int
    y: int

# -----------------------------
# 空いているランダム座標を返す
# -----------------------------
def rand_empty(occupied: set[tuple[int, int]]):
    """
    すでに使われている座標（occupied）を避けて
    ランダムな空きマスを1つ返す
    """
    while True:
        x = random.randint(1, W - 2)
        y = random.randint(1, H - 2)
        if (x, y) not in occupied:
            return Pos(x, y)

# -----------------------------
# マップ生成
# -----------------------------
def build_world():
    """
    壁・プレイヤー・敵・宝を初期配置する
    """
    walls = set()

    # 外周を壁で囲む
    for x in range(W):
        walls.add((x, 0))
        walls.add((x, H - 1))
    for y in range(H):
        walls.add((0, y))
        walls.add((W - 1, y))

    occupied = set(walls)

    # ランダムな内壁を配置
    for _ in range(NUM_WALLS):
        p = rand_empty(occupied)
        walls.add((p.x, p.y))
        occupied.add((p.x, p.y))

    # プレイヤー配置
    player = rand_empty(occupied)
    occupied.add((player.x, player.y))

    # 敵配置
    enemies = []
    for _ in range(NUM_ENEMIES):
        e = rand_empty(occupied)
        occupied.add((e.x, e.y))
        enemies.append(e)

    # 宝配置
    treasure = rand_empty(occupied)

    return walls, player, enemies, treasure

# -----------------------------
# 画面描画
# -----------------------------
def draw(walls, player, enemies, treasure, hp, score, msg):
    """
    現在のゲーム状態を画面に描画
    """
    grid = [["." for _ in range(W)] for _ in range(H)]

    for (x, y) in walls:
        grid[y][x] = "#"
    for e in enemies:
        grid[e.y][e.x] = "E"

    grid[treasure.y][treasure.x] = "T"
    grid[player.y][player.x] = "@"

    print("mini_rogue  |  wasd: move  q: quit")
    print(f"HP:{hp}  SCORE:{score}/{TREASURES_TO_WIN}")
    print(msg if msg else "")

    for row in grid:
        print("".join(row))

# -----------------------------
# 移動処理
# -----------------------------
def try_move(p: Pos, dx, dy, walls):
    """
    壁に当たらない場合のみ移動する
    """
    nx = clamp(p.x + dx, 0, W - 1)
    ny = clamp(p.y + dy, 0, H - 1)

    if (nx, ny) in walls:
        return p  # 移動不可

    return Pos(nx, ny)

# -----------------------------
# 敵の移動AI
# -----------------------------
def step_enemy(e: Pos, player: Pos, walls):
    """
    敵はプレイヤーに近づこうとする（単純追跡）
    """
    dx = 0 if e.x == player.x else (1 if player.x > e.x else -1)
    dy = 0 if e.y == player.y else (1 if player.y > e.y else -1)

    # 横移動 or 縦移動をランダムに選ぶ
    if random.random() < 0.5:
        cand = try_move(e, dx, 0, walls)
        if cand == e:
            cand = try_move(e, 0, dy, walls)
    else:
        cand = try_move(e, 0, dy, walls)
        if cand == e:
            cand = try_move(e, dx, 0, walls)

    return cand

# -----------------------------
# メインループ
# -----------------------------
def main():
    random.seed()

    walls, player, enemies, treasure = build_world()

    hp = 5        # プレイヤー体力
    score = 0     # 宝取得数
    msg = ""      # メッセージ表示用

    while True:
        clear()
        draw(walls, player, enemies, treasure, hp, score, msg)
        msg = ""

        # 勝敗判定
        if hp <= 0:
            print("\nGAME OVER")
            return
        if score >= TREASURES_TO_WIN:
            print("\nYOU WIN! 🎉")
            return

        ch = getch()

        if ch in ("q", "\x03"):  # q または Ctrl+C
            print("\nbye")
            return

        dx = dy = 0
        if ch == "w":
            dy = -1
        elif ch == "s":
            dy = 1
        elif ch == "a":
            dx = -1
        elif ch == "d":
            dx = 1
        else:
            continue

        # プレイヤー移動
        new_player = try_move(player, dx, dy, walls)

        # 宝を取ったか？
        if (new_player.x, new_player.y) == (treasure.x, treasure.y):
            score += 1
            msg = "宝をゲット！ +1"
            occupied = (
                set(walls)
                | {(new_player.x, new_player.y)}
                | {(e.x, e.y) for e in enemies}
            )
            treasure = rand_empty(occupied)

        player = new_player

        # 敵の行動
        enemies = [step_enemy(e, player, walls) for e in enemies]

        # 接触ダメージ
        if any((e.x, e.y) == (player.x, player.y) for e in enemies):
            hp -= 1
            msg = "敵にぶつかった！ HP -1"

# -----------------------------
# エントリーポイント
# -----------------------------
if __name__ == "__main__":
    main()
