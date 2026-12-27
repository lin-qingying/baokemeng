# -*- coding: utf-8 -*-
"""关都地区地图生成器（自下而上：一张张地图场景拼出地区）

输出：
  data/kanto/<id>.txt   每张地图的 ASCII 图块
  data/kanto/kanto.json 地图名、出入口（连通关系）、路牌文字、起始点

图块字符：
  . 草地   , 高草   : 土路   s 沙地   ~ 水   f 花   T 树   R 岩石
  = 横栅栏 ! 竖栅栏 S 路牌  c 崖壁  x 土坎  B 木桥
  k 洞窟地面 # 洞窟岩壁 E 洞口
  H 红屋顶 h 墙 D 门 W 窗   （民居）
  L 蓝屋顶 l 墙 d 门 w 窗   （研究所/博物馆）
  G 绿屋顶 h 墙 D 门 W 窗   （友好商店）
  Y 灰屋顶 h 墙 D 门 W 窗   （道馆）
  g 石板地
"""
import json
import os
import struct
from collections import deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "data", "kanto")
os.makedirs(OUT_DIR, exist_ok=True)

SOLID = set("TR=!ScxHhDWLldwGY#~&")
WALKABLE = lambda ch: ch not in SOLID

TERRAIN_IDS = {
    ".": 0, ",": 1, ":": 2, "~": 3, "s": 4, "f": 5, "T": 6, "R": 7,
    "=": 8, "!": 9, "S": 10, "c": 11, "x": 12, "B": 13, "g": 14,
    "k": 15, "#": 16, "E": 17, "O": 18, "Q": 19,
    "H": 20, "h": 21, "D": 22, "W": 23, "L": 24, "l": 25, "d": 26, "w": 27,
    "G": 28, "Y": 29,
    "V": 30, "U": 31, "I": 32, "Z": 33,
}

STYLES = {
    "house": ("H", "h", "D", "W"),
    "lab": ("L", "l", "d", "w"),
    "shop": ("G", "h", "D", "W"),
    "gym": ("Y", "h", "D", "W"),
}
RIDGE = {"house": "V", "lab": "U", "shop": "I", "gym": "Z"}
STYLE_IDS = {"house": 0, "lab": 1, "shop": 2, "gym": 3}


class Map:
    def __init__(self, mid, name, w, h):
        self.id = mid
        self.name = name
        self.w = w
        self.h = h
        self.g = [["." for _ in range(w)] for _ in range(h)]
        self.signs = {}
        self.exits = []
        self.buildings = []      # 建筑对象: (x, y, w, h, style_id, door_offset)

    def put(self, x, y, ch):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = ch

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.g[y][x]
        return "T"

    def rect(self, x0, y0, x1, y1, ch):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for x in range(min(x0, x1), max(x0, x1) + 1):
                self.put(x, y, ch)

    def border(self):
        self.rect(0, 0, self.w - 1, 0, "T")
        self.rect(0, self.h - 1, self.w - 1, self.h - 1, "T")
        self.rect(0, 0, 0, self.h - 1, "T")
        self.rect(self.w - 1, 0, self.w - 1, self.h - 1, "T")

    # ---- 路径 ----
    def vpath(self, cx, y0, y1, half=1, ch=":"):
        self.rect(cx - half, min(y0, y1), cx + half, max(y0, y1), ch)

    def hpath(self, cy, x0, x1, half=1, ch=":"):
        self.rect(min(x0, x1), cy - half, max(x0, x1), cy + half, ch)

    def path(self, pts, half=1):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 == x1:
                self.vpath(x0, y0, y1, half)
            elif y0 == y1:
                self.hpath(y0, x0, x1, half)
            else:
                raise ValueError("path segments must be orthogonal: %r -> %r" % ((x0, y0), (x1, y1)))

    def link(self, x, y0, y1):
        """1 格宽的连接小路"""
        self.rect(x, min(y0, y1), x, max(y0, y1), ":")

    # ---- 建筑 ----
    def house(self, x, y, w, style="house", door=None):
        """放一栋建筑：屋脊行(y-1) + 瓦面行(y) + 墙行(y+1)。
        建筑作为对象记录在 self.buildings 里（不是画死的贴图），占地格标 '&' 占位。"""
        di = (w - 1) // 2 if door is None else door - x
        self.buildings.append((x, y - 1, w, 3, STYLE_IDS[style], di))
        self.rect(x, y - 1, x + w - 1, y + 1, "&")
        return x + di  # 门所在列

    # ---- 装饰 ----
    def pond(self, x0, y0, x1, y1, rim=1):
        self.rect(x0, y0, x1, y1, "s")
        self.rect(x0 + rim, y0 + rim, x1 - rim, y1 - rim, "~")

    def sign(self, x, y, text, ch="S"):
        self.put(x, y, ch)
        self.signs["%d,%d" % (x, y)] = text

    def exit(self, rect, to, spawn, direction):
        x0, y0, x1, y1 = rect
        # 出入口格：把边界树/草地铺成土路；洞窟的洞口（E）等已有地形保留
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if self.g[y][x] in "T.":
                    self.put(x, y, ":")
        self.exits.append({"rect": list(rect), "to": to, "spawn": list(spawn), "dir": direction})

    def rows(self):
        return ["".join(r) for r in self.g]

    def thicken(self):
        """把紧贴边界树墙的草地补成树，避免边角露出一格草缝"""
        for x in range(1, self.w - 1):
            for y in (1, self.h - 2):
                if self.g[y][x] == ".":
                    self.g[y][x] = "T"
        for y in range(1, self.h - 1):
            for x in (1, self.w - 2):
                if self.g[y][x] == ".":
                    self.g[y][x] = "T"


# =====================================================================
# 地图
# =====================================================================

def map_pallet():
    m = Map("pallet", "真新镇", 44, 32)
    m.border()
    # 北出口 -> 1号道路
    m.exit((20, 0, 22, 0), "route1", (17, 41), "up")
    m.vpath(21, 1, 22)
    # 主街
    m.hpath(21, 4, 37)
    # 南街
    m.hpath(29, 14, 37)
    m.vpath(21, 23, 29)
    # 大木研究所
    dx = m.house(4, 18, 7, "lab")
    m.link(dx, 20, 20)
    m.sign(11, 19, "大木宝可梦研究所：研究宝可梦的地方。")
    # 主角家
    dx = m.house(17, 24, 4, "house")
    m.link(dx, 26, 28)
    m.sign(16, 23, "这是你的家。")
    # 邻居家
    dx = m.house(27, 24, 4, "house")
    m.link(dx, 26, 28)
    m.sign(26, 23, "邻居家。")
    # 花园（栅栏 + 花圃）
    m.rect(4, 24, 11, 24, "=")
    m.rect(4, 25, 4, 26, "!")
    m.rect(11, 25, 11, 26, "!")
    m.rect(4, 27, 11, 27, "=")
    m.put(8, 27, ":")
    m.rect(5, 25, 10, 26, "f")
    # 镇南池塘
    m.pond(36, 26, 42, 31)
    # 花丛
    for x, y in [(13, 23), (14, 23), (15, 23), (24, 23), (25, 23), (13, 30), (14, 30),
                 (15, 30), (17, 30), (24, 30), (25, 30), (33, 30), (34, 30), (37, 30),
                 (38, 30), (39, 30), (12, 22), (38, 22), (39, 22)]:
        if m.get(x, y) == ".":
            m.put(x, y, "f")
    # 树林
    for x0, y0, x1, y1 in [(2, 1, 7, 4), (2, 8, 6, 10), (31, 1, 41, 5), (37, 9, 41, 13),
                           (2, 14, 5, 17), (2, 28, 4, 30), (8, 30, 11, 30), (14, 1, 17, 4),
                           (26, 2, 29, 5), (28, 9, 34, 13), (40, 16, 42, 21), (2, 21, 3, 22)]:
        m.rect(x0, y0, x1, y1, "T")
    # 岩石
    for x, y in [(30, 6), (31, 6), (15, 14), (35, 23), (36, 23)]:
        if m.get(x, y) == ".":
            m.put(x, y, "R")
    # 路牌
    m.sign(13, 22, "真新镇 —— 一切开始的地方。")
    m.sign(28, 3, "1号道路 ↑ 常磐市")
    return m


def map_route1():
    m = Map("route1", "1号道路", 36, 44)
    m.border()
    # 草丛
    for x0, y0, x1, y1 in [(2, 33, 9, 38), (20, 30, 33, 37), (3, 22, 9, 28), (20, 17, 32, 24),
                           (4, 10, 10, 17), (22, 5, 32, 12), (4, 2, 12, 7), (22, 1, 31, 4)]:
        m.rect(x0, y0, x1, y1, ",")
    # 主路（自南向北蜿蜒）
    m.path([(17, 43), (17, 38), (11, 38), (11, 32), (17, 32), (17, 27), (23, 27),
            (23, 21), (16, 21), (16, 15), (20, 15), (20, 9), (17, 9), (17, 0)])
    # 池塘
    m.pond(24, 39, 32, 42)
    # 树林
    for x0, y0, x1, y1 in [(2, 39, 12, 42), (2, 29, 8, 31), (12, 34, 15, 36), (20, 33, 22, 35),
                           (2, 18, 5, 21), (25, 25, 33, 29), (11, 23, 14, 25), (2, 8, 5, 9),
                           (13, 11, 15, 14), (22, 13, 30, 15), (13, 1, 15, 3), (22, 6, 25, 8),
                           (32, 13, 33, 29), (20, 38, 22, 42)]:
        m.rect(x0, y0, x1, y1, "T")
    # 岩石
    for x, y in [(29, 11), (6, 20), (27, 5), (14, 39), (30, 38)]:
        if m.get(x, y) in ".,":
            m.put(x, y, "R")
    # 路牌
    m.sign(18, 40, "1号道路　北：常磐市　南：真新镇")
    m.sign(15, 20, "训练家提示：草丛里会遇到野生宝可梦。")
    m.sign(23, 38, "池塘边凉风习习。")
    # 出入口
    m.exit((16, 43, 18, 43), "pallet", (21, 2), "down")
    m.exit((16, 0, 18, 0), "viridian", (26, 41), "up")
    return m


def map_viridian():
    m = Map("viridian", "常磐市", 56, 44)
    m.border()
    # 三条横街 + 中央纵街
    m.hpath(22, 5, 50)
    m.hpath(31, 5, 50)
    m.hpath(37, 8, 47)
    m.vpath(26, 0, 43)
    # 路 A 北侧：宝可梦中心 / 常磐道馆
    dx = m.house(9, 18, 6, "house")
    m.link(dx, 20, 20)
    m.sign(15, 19, "常磐宝可梦中心：宝可梦可以免费休息。")
    dx = m.house(33, 18, 8, "gym")
    m.link(dx, 20, 20)
    m.sign(32, 19, "常磐道馆　馆主：坂木")
    # 更北的民居
    dx = m.house(9, 13, 4, "house")
    m.link(dx, 15, 20)
    m.sign(13, 14, "常磐市民居。")
    dx = m.house(37, 13, 4, "house")
    m.link(dx, 15, 20)
    # 路 A 南侧：友好商店 / 民居（小路通到路 B）
    dx = m.house(9, 25, 4, "shop")
    m.link(dx, 27, 29)
    m.sign(13, 25, "友好商店：出售各种精灵球和伤药。")
    dx = m.house(36, 25, 4, "house")
    m.link(dx, 27, 29)
    # 路 B 与路 C 之间
    dx = m.house(10, 34, 4, "house")
    m.link(dx, 36, 36)
    m.sign(14, 34, "常磐市民居。")
    dx = m.house(37, 34, 4, "house")
    m.link(dx, 36, 36)
    # 西北小池塘
    m.pond(2, 7, 8, 12)
    # 东南池塘
    m.pond(41, 39, 50, 42)
    # 树林
    for x0, y0, x1, y1 in [(2, 1, 16, 5), (34, 1, 52, 6), (2, 15, 6, 19), (20, 2, 23, 12),
                           (30, 2, 32, 10), (2, 24, 6, 28), (44, 14, 52, 19), (2, 33, 7, 40),
                           (16, 34, 20, 39), (30, 34, 33, 39), (44, 33, 51, 36)]:
        m.rect(x0, y0, x1, y1, "T")
    # 花丛
    for x, y in [(16, 24), (17, 24), (20, 24), (21, 24), (28, 24), (29, 24), (32, 24), (33, 24),
                 (6, 30), (7, 30), (20, 34), (21, 34), (28, 34), (29, 34), (42, 30), (43, 30)]:
        if m.get(x, y) == ".":
            m.put(x, y, "f")
    # 岩石
    for x, y in [(8, 15), (42, 13), (46, 34), (18, 40)]:
        if m.get(x, y) == ".":
            m.put(x, y, "R")
    # 路牌
    m.sign(28, 3, "常磐市 —— 常青之城")
    m.sign(24, 33, "常磐市")
    # 出入口
    m.exit((25, 43, 27, 43), "route1", (17, 2), "down")
    m.exit((25, 0, 27, 0), "route2_south", (17, 37), "up")
    return m


def map_route2_south():
    m = Map("route2_south", "2号道路", 36, 40)
    m.border()
    for x0, y0, x1, y1 in [(3, 27, 9, 31), (21, 27, 32, 35), (3, 13, 9, 22), (21, 11, 32, 21),
                           (3, 2, 10, 10), (21, 2, 31, 8)]:
        m.rect(x0, y0, x1, y1, ",")
    m.path([(17, 39), (17, 32), (11, 32), (11, 24), (18, 24), (18, 16), (13, 16),
            (13, 9), (17, 9), (17, 0)])
    m.pond(23, 34, 30, 37)
    for x0, y0, x1, y1 in [(2, 33, 9, 36), (12, 34, 15, 37), (2, 23, 8, 25), (21, 23, 33, 25),
                           (2, 11, 10, 12), (13, 11, 15, 14), (11, 18, 12, 21), (21, 9, 25, 10),
                           (13, 1, 15, 3), (21, 5, 25, 7), (32, 2, 33, 10), (32, 26, 33, 31)]:
        m.rect(x0, y0, x1, y1, "T")
    for x, y in [(28, 9), (6, 24), (26, 4), (14, 36)]:
        if m.get(x, y) in ".,":
            m.put(x, y, "R")
    m.sign(18, 36, "2号道路　北：常磐森林　南：常磐市")
    m.sign(15, 22, "前方就是常磐森林。")
    m.sign(19, 8, "常磐森林入口")
    m.exit((16, 39, 18, 39), "viridian", (26, 41), "up")
    m.exit((16, 0, 18, 0), "viridian_forest", (23, 41), "up")
    return m


def map_viridian_forest():
    m = Map("viridian_forest", "常磐森林", 48, 44)
    m.border()
    # 整片先铺成树墙，再挖出林间空地
    m.rect(1, 1, 46, 42, "T")
    # 南侧空地
    m.rect(10, 31, 37, 42, ".")
    # 中西空地
    m.rect(8, 15, 31, 28, ".")
    # 东北空地
    m.rect(19, 2, 42, 14, ".")
    # 通道（把空地连起来）
    m.vpath(15, 28, 32)
    m.hpath(29, 15, 32)
    m.vpath(32, 20, 29)
    m.hpath(21, 12, 32)
    m.vpath(12, 12, 21)
    m.hpath(12, 12, 35)
    m.vpath(35, 5, 12)
    m.hpath(6, 23, 35)
    m.vpath(23, 0, 6)
    # 林间小径
    m.path([(23, 43), (23, 37), (15, 37), (15, 29), (32, 29), (32, 21), (12, 21),
            (12, 12), (35, 12), (35, 6), (23, 6), (23, 0)])
    # 高草
    for x0, y0, x1, y1 in [(11, 33, 13, 41), (26, 32, 36, 41), (10, 17, 11, 19), (14, 24, 20, 27),
                           (25, 24, 30, 27), (21, 3, 33, 5), (37, 3, 41, 10), (20, 8, 25, 10)]:
        m.rect(x0, y0, x1, y1, ",")
    # 林中的树丛障碍
    for x0, y0, x1, y1 in [(17, 33, 21, 35), (28, 34, 30, 36), (13, 23, 14, 23), (22, 26, 24, 26),
                           (27, 16, 30, 19), (10, 16, 11, 16), (36, 7, 39, 9), (27, 3, 30, 4),
                           (25, 8, 26, 9), (18, 18, 19, 20)]:
        m.rect(x0, y0, x1, y1, "T")
    m.sign(25, 40, "常磐森林 —— 茂密的森林，注意虫属性宝可梦。")
    m.sign(14, 24, "常磐森林 深处")
    m.sign(24, 4, "出口就在前方。")
    m.exit((22, 43, 24, 43), "route2_south", (17, 2), "down")
    m.exit((22, 0, 24, 0), "route2_north", (17, 33), "up")
    return m


def map_route2_north():
    m = Map("route2_north", "2号道路", 36, 36)
    m.border()
    for x0, y0, x1, y1 in [(3, 24, 9, 32), (21, 22, 32, 32), (3, 10, 9, 20), (21, 9, 32, 20),
                           (3, 1, 10, 6), (21, 1, 31, 5)]:
        m.rect(x0, y0, x1, y1, ",")
    m.path([(17, 35), (17, 30), (11, 30), (11, 22), (18, 22), (18, 14), (12, 14),
            (12, 7), (17, 7), (17, 0)])
    for x0, y0, x1, y1 in [(2, 33, 13, 34), (2, 21, 8, 22), (21, 30, 33, 34), (13, 28, 15, 30),
                           (2, 7, 10, 8), (21, 6, 33, 7), (13, 16, 15, 19), (32, 8, 33, 20)]:
        m.rect(x0, y0, x1, y1, "T")
    for x, y in [(27, 7), (6, 22), (26, 31), (14, 8)]:
        if m.get(x, y) in ".,":
            m.put(x, y, "R")
    m.sign(18, 32, "2号道路　北：深灰市　南：常磐森林")
    m.sign(13, 5, "深灰市就在前方。")
    m.exit((16, 35, 18, 35), "viridian_forest", (23, 2), "down")
    m.exit((16, 0, 18, 0), "pewter", (26, 41), "up")
    return m


def map_pewter():
    m = Map("pewter", "深灰市", 56, 44)
    m.border()
    m.hpath(21, 6, 55)
    m.hpath(31, 6, 50)
    m.hpath(37, 10, 46)
    m.vpath(26, 22, 43)
    # 路 A 北侧：深灰道馆 / 科学博物馆
    dx = m.house(12, 17, 8, "gym")
    m.link(dx, 19, 19)
    m.sign(11, 18, "深灰道馆　馆主：小刚")
    dx = m.house(32, 17, 9, "lab")
    m.link(dx, 19, 19)
    m.sign(41, 18, "深灰科学博物馆：展示着古代宝可梦的化石。")
    # 更北的民居
    dx = m.house(12, 12, 4, "house")
    m.link(dx, 14, 19)
    m.sign(16, 13, "深灰市民居。")
    dx = m.house(36, 12, 4, "house")
    m.link(dx, 14, 19)
    # 路 A 与路 B 之间
    dx = m.house(10, 25, 6, "house")
    m.link(dx, 27, 29)
    m.sign(16, 25, "深灰宝可梦中心。")
    dx = m.house(32, 25, 4, "shop")
    m.link(dx, 27, 29)
    m.sign(36, 25, "友好商店。")
    # 路 B 与路 C 之间
    dx = m.house(11, 34, 4, "house")
    m.link(dx, 36, 36)
    dx = m.house(37, 33, 4, "house")
    m.link(dx, 35, 35)
    # 树林
    for x0, y0, x1, y1 in [(2, 1, 10, 8), (44, 1, 53, 10), (2, 13, 8, 18), (2, 24, 7, 29),
                           (2, 34, 8, 40), (18, 33, 21, 39), (31, 34, 34, 40), (49, 24, 53, 36),
                           (44, 12, 53, 18), (16, 1, 22, 8), (30, 1, 34, 8)]:
        m.rect(x0, y0, x1, y1, "T")
    # 花丛 / 岩石
    for x, y in [(22, 24), (23, 24), (29, 24), (30, 24), (20, 33), (22, 33), (30, 33), (44, 33),
                 (45, 33), (40, 34), (41, 34), (17, 26), (17, 27), (23, 27), (29, 27)]:
        if m.get(x, y) == ".":
            m.put(x, y, "f")
    for x, y in [(23, 12), (29, 13), (42, 24), (47, 21), (20, 9)]:
        if m.get(x, y) == ".":
            m.put(x, y, "R")
    m.sign(28, 17, "深灰市 —— 岩石与灰色的城市")
    m.sign(23, 34, "深灰市")
    m.exit((25, 43, 27, 43), "route2_north", (17, 2), "down")
    m.exit((55, 20, 55, 22), "route3", (2, 19), "right")
    return m


def map_route3():
    m = Map("route3", "3号道路", 64, 40)
    m.border()
    for x0, y0, x1, y1 in [(3, 8, 9, 16), (15, 4, 22, 11), (26, 18, 33, 24), (39, 6, 44, 12),
                           (48, 24, 58, 33), (50, 4, 60, 6), (3, 24, 10, 33), (15, 28, 22, 36),
                           (26, 30, 33, 36)]:
        m.rect(x0, y0, x1, y1, ",")
    m.path([(0, 19), (12, 19), (12, 26), (24, 26), (24, 14), (36, 14), (36, 24),
            (46, 24), (46, 19), (63, 19)])
    # 月见山前的宝可梦中心
    dx = m.house(50, 8, 6, "house")
    m.link(dx, 10, 18)
    m.sign(49, 9, "月见山前的宝可梦中心。")
    # 池塘
    m.pond(40, 31, 46, 36)
    # 山崖
    for x0, y0, x1, y1 in [(2, 1, 14, 2), (24, 1, 47, 2), (53, 1, 61, 2), (2, 37, 13, 38),
                           (35, 37, 46, 38), (52, 37, 61, 38)]:
        m.rect(x0, y0, x1, y1, "c")
    # 土坎
    for x0, y0, x1, y1 in [(14, 21, 20, 21), (38, 17, 42, 17), (48, 28, 52, 28), (4, 20, 8, 20)]:
        m.rect(x0, y0, x1, y1, "x")
    # 树林
    for x0, y0, x1, y1 in [(2, 10, 3, 18), (10, 4, 13, 10), (34, 4, 37, 12), (45, 14, 48, 22),
                           (59, 10, 61, 17), (2, 27, 3, 35), (12, 30, 14, 35), (58, 24, 61, 35),
                           (24, 4, 25, 8), (47, 10, 48, 12)]:
        m.rect(x0, y0, x1, y1, "T")
    # 岩石
    for x, y in [(22, 13), (33, 15), (44, 13), (58, 8), (11, 33), (23, 31), (34, 25)]:
        if m.get(x, y) in ".,":
            m.put(x, y, "R")
    m.sign(2, 17, "3号道路　西：深灰市　东：月见山")
    m.sign(56, 17, "月见山入口")
    m.sign(49, 25, "3号道路")
    m.exit((0, 18, 0, 20), "pewter", (53, 21), "left")
    m.exit((63, 18, 63, 20), "mt_moon", (2, 21), "right")
    return m


def map_mt_moon():
    m = Map("mt_moon", "月见山", 56, 44)
    m.rect(0, 0, 55, 43, "#")
    # 西入口通道 + 第一大厅
    m.rect(0, 20, 9, 22, "k")
    m.rect(8, 13, 23, 31, "k")
    # 中间通道
    m.rect(21, 20, 32, 22, "k")
    # 中央大厅
    m.rect(30, 11, 44, 33, "k")
    # 东通道 + 东厅
    m.rect(42, 20, 47, 22, "k")
    m.rect(46, 15, 55, 27, "k")
    # 岩柱
    for x0, y0, x1, y1 in [(13, 17, 15, 20), (18, 25, 19, 28), (11, 22, 12, 24),
                           (35, 15, 37, 19), (39, 25, 41, 28), (33, 22, 34, 24),
                           (50, 18, 51, 20), (49, 24, 50, 25)]:
        m.rect(x0, y0, x1, y1, "#")
    # 地下湖
    m.rect(31, 28, 35, 31, "~")
    # 洞口
    for y in (20, 21, 22):
        m.put(0, y, "E")
        m.put(55, y, "E")
    # 岩石
    for x, y in [(10, 15), (21, 30), (43, 12), (48, 16), (53, 25), (33, 13)]:
        if m.get(x, y) == "k":
            m.put(x, y, "O")
    m.sign(10, 19, "月见山 —— 据说有陨石坠落的山洞。", "Q")
    m.sign(45, 19, "前方通向4号道路。", "Q")
    m.exit((0, 20, 0, 22), "route3", (61, 19), "left")
    m.exit((55, 20, 55, 22), "route4", (2, 17), "right")
    return m


def map_route4():
    m = Map("route4", "4号道路", 56, 36)
    m.border()
    for x0, y0, x1, y1 in [(3, 4, 8, 12), (13, 14, 20, 21), (25, 14, 32, 21), (37, 4, 42, 9),
                           (46, 4, 52, 12), (3, 26, 8, 32), (13, 28, 20, 33), (26, 27, 32, 33),
                           (46, 25, 52, 32)]:
        m.rect(x0, y0, x1, y1, ",")
    m.path([(0, 17), (10, 17), (10, 24), (22, 24), (22, 11), (34, 11), (34, 24),
            (44, 24), (44, 17), (55, 17)])
    m.pond(36, 27, 43, 33)
    for x0, y0, x1, y1 in [(2, 13, 8, 15), (11, 4, 16, 9), (21, 4, 23, 8), (24, 4, 33, 8),
                           (35, 14, 42, 16), (45, 14, 53, 15), (10, 27, 12, 32), (14, 26, 20, 27),
                           (24, 27, 25, 33), (33, 28, 35, 33), (45, 27, 53, 33)]:
        m.rect(x0, y0, x1, y1, "T")
    for x, y in [(9, 13), (35, 20), (47, 22), (21, 27), (24, 9)]:
        if m.get(x, y) in ".,":
            m.put(x, y, "R")
    m.sign(2, 15, "4号道路　西：月见山　东：华蓝市")
    m.sign(43, 15, "华蓝市就在前方。")
    m.exit((0, 16, 0, 18), "mt_moon", (53, 21), "left")
    m.exit((55, 16, 55, 18), "cerulean", (2, 23), "right")
    return m


def map_cerulean():
    m = Map("cerulean", "华蓝市", 56, 48)
    m.border()
    # 北侧河流 + 桥
    m.rect(4, 7, 51, 9, "~")
    m.rect(25, 6, 27, 10, "B")
    # 北出口路径
    m.vpath(26, 1, 5)
    m.vpath(26, 11, 21)
    # 横街 A（通西边 4 号道路）、B、C
    m.hpath(22, 0, 50)
    m.hpath(31, 6, 50)
    m.hpath(37, 8, 48)
    m.vpath(26, 24, 33)
    # 路 A 北侧：华蓝道馆 / 自行车店
    dx = m.house(10, 18, 8, "gym")
    m.link(dx, 20, 20)
    m.sign(18, 19, "华蓝道馆　馆主：小霞")
    dx = m.house(34, 18, 6, "shop")
    m.link(dx, 20, 20)
    m.sign(33, 19, "华蓝自行车店。")
    # 更北的民居（河边）
    dx = m.house(8, 13, 4, "house")
    m.link(dx, 15, 20)
    m.sign(12, 14, "华蓝市民居。")
    dx = m.house(38, 13, 4, "house")
    m.link(dx, 15, 20)
    # 路 A 与路 B 之间
    dx = m.house(9, 25, 6, "house")
    m.link(dx, 27, 29)
    m.sign(15, 26, "华蓝宝可梦中心。")
    dx = m.house(36, 25, 4, "shop")
    m.link(dx, 27, 29)
    m.sign(40, 26, "友好商店。")
    # 路 B 与路 C 之间
    dx = m.house(10, 33, 4, "house")
    m.link(dx, 35, 35)
    dx = m.house(36, 34, 4, "house")
    m.link(dx, 36, 36)
    # 南侧池塘
    m.pond(40, 39, 48, 44)
    # 树林
    for x0, y0, x1, y1 in [(2, 1, 16, 4), (36, 1, 52, 4), (2, 12, 6, 19), (45, 12, 52, 19),
                           (2, 25, 7, 29), (2, 33, 8, 40), (17, 33, 21, 39), (30, 33, 33, 39),
                           (50, 33, 53, 40), (2, 39, 8, 45), (12, 39, 20, 45), (26, 39, 36, 45)]:
        m.rect(x0, y0, x1, y1, "T")
    # 花丛
    for x, y in [(18, 25), (19, 25), (22, 25), (29, 25), (30, 25), (33, 25), (20, 34), (21, 34),
                 (29, 34), (30, 34), (44, 34), (45, 34), (46, 34), (16, 14), (16, 15), (33, 14),
                 (33, 15), (6, 30), (7, 30)]:
        if m.get(x, y) == ".":
            m.put(x, y, "f")
    for x, y in [(20, 13), (32, 4), (49, 24), (44, 38)]:
        if m.get(x, y) == ".":
            m.put(x, y, "R")
    m.sign(28, 18, "华蓝市 —— 水之都")
    m.sign(27, 3, "24号道路 ↑ 海角")
    m.sign(28, 46, "5号道路（尚未开放）")
    m.sign(53, 24, "9号道路（尚未开放）")
    m.exit((0, 21, 0, 23), "route4", (53, 17), "left")
    m.exit((25, 0, 27, 0), "route24", (14, 41), "up")
    return m


def map_route24():
    m = Map("route24", "24号道路", 28, 44)
    m.border()
    # 长桥跨水
    m.rect(4, 12, 23, 32, "~")
    m.rect(13, 12, 15, 32, "B")
    # 桥北向东拐，接 25 号道路
    m.hpath(13, 13, 27)
    # 南岸小路
    m.vpath(14, 33, 43)
    # 北岸草丛 / 南岸草丛
    for x0, y0, x1, y1 in [(2, 4, 10, 10), (18, 4, 25, 10)]:
        m.rect(x0, y0, x1, y1, ",")
    for x0, y0, x1, y1 in [(2, 35, 10, 42), (18, 35, 25, 42)]:
        m.rect(x0, y0, x1, y1, ",")
    for x0, y0, x1, y1 in [(2, 1, 10, 3), (18, 1, 25, 3), (2, 11, 10, 11), (18, 11, 25, 11),
                           (2, 34, 10, 34), (18, 34, 25, 34)]:
        m.rect(x0, y0, x1, y1, "T")
    m.sign(16, 40, "24号道路　东：25号道路（海角）　南：华蓝市")
    m.sign(12, 11, "金珠大桥")
    m.exit((13, 43, 15, 43), "cerulean", (26, 2), "down")
    m.exit((27, 12, 27, 14), "route25", (2, 15), "right")
    return m


def map_route25():
    m = Map("route25", "25号道路", 56, 32)
    m.border()
    for x0, y0, x1, y1 in [(3, 4, 9, 12), (13, 4, 18, 12), (23, 4, 29, 10), (35, 4, 42, 10),
                           (14, 18, 20, 24), (25, 17, 31, 24)]:
        m.rect(x0, y0, x1, y1, ",")
    m.path([(0, 15), (10, 15), (10, 22), (20, 22), (20, 12), (32, 12), (32, 20),
            (44, 20), (44, 15), (48, 15)])
    # 正辉家（海角小屋）
    dx = m.house(46, 10, 6, "lab")
    m.link(dx, 12, 14)
    m.sign(45, 11, "海角小屋 —— 正辉的家。")
    # 南侧海滩和大海
    m.rect(2, 25, 54, 25, "s")
    m.rect(2, 26, 54, 30, "~")
    # 树林
    for x0, y0, x1, y1 in [(2, 1, 12, 3), (20, 1, 34, 3), (44, 1, 54, 3), (2, 13, 8, 14),
                           (11, 13, 12, 21), (21, 13, 23, 16), (33, 14, 42, 16), (45, 17, 54, 24),
                           (2, 17, 8, 23), (21, 20, 24, 24), (33, 22, 42, 24), (45, 4, 54, 8)]:
        m.rect(x0, y0, x1, y1, "T")
    for x, y in [(21, 9), (33, 17), (43, 12), (12, 17)]:
        if m.get(x, y) in ".,":
            m.put(x, y, "R")
    m.sign(2, 13, "25号道路　东：海角的小屋")
    m.sign(12, 20, "前方是海角。")
    m.exit((0, 14, 0, 16), "route24", (14, 2), "up")
    return m


MAPS = [map_pallet, map_route1, map_viridian, map_route2_south, map_viridian_forest,
        map_route2_north, map_pewter, map_route3, map_mt_moon, map_route4,
        map_cerulean, map_route24, map_route25]


# =====================================================================
# 校验 + 输出
# =====================================================================
def reachable(m, sx, sy):
    if not WALKABLE(m.get(sx, sy)):
        return set()
    seen = {(sx, sy)}
    q = deque([(sx, sy)])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (nx, ny) in seen:
                continue
            if 0 <= nx < m.w and 0 <= ny < m.h and WALKABLE(m.g[ny][nx]):
                seen.add((nx, ny))
                q.append((nx, ny))
    return seen


def inner_tile(rect, w, h):
    x0, y0, x1, y1 = rect
    if y0 == 0:
        return ((x0 + x1) // 2, 1)
    if y1 == h - 1:
        return ((x0 + x1) // 2, h - 2)
    if x0 == 0:
        return (1, (y0 + y1) // 2)
    if x1 == w - 1:
        return (w - 2, (y0 + y1) // 2)
    return (x0, y0)


def compose(maps):
    """把所有子地图按出入口拼成一张连续的大地图（不切场景，一整个地图）"""
    by_id = {m.id: m for m in maps}
    offsets = {"pallet": (0, 0)}
    queue = deque(["pallet"])
    while queue:
        mid = queue.popleft()
        m = by_id[mid]
        ox, oy = offsets[mid]
        for e in m.exits:
            to = e["to"]
            if to in offsets:
                continue
            t = by_id[to]
            back = None
            for te in t.exits:
                if te["to"] == mid:
                    back = te
                    break
            if back is None:
                raise ValueError("no back exit %s -> %s" % (to, mid))
            rx0, ry0, rx1, ry1 = e["rect"]
            bx0, by0, bx1, by1 = back["rect"]
            if ry1 == m.h - 1 and by0 == 0:
                offsets[to] = (ox + rx0 - bx0, oy + m.h)          # 本图南口 -> 对方北口：对方在本图下方
            elif rx1 == m.w - 1 and bx0 == 0:
                offsets[to] = (ox + m.w, oy + ry0 - by0)          # 本图东口 -> 对方西口：对方在本图右侧
            elif rx0 == 0 and bx1 == t.w - 1:
                offsets[to] = (ox - t.w, oy + ry0 - by0)          # 本图西口 -> 对方东口：对方在本图左侧
            elif ry0 == 0 and by1 == t.h - 1:
                offsets[to] = (ox + rx0 - bx0, oy - t.h)          # 本图北口 -> 对方南口：对方在本图上方
            else:
                raise ValueError("cannot align %s -> %s" % (mid, to))
            queue.append(to)
    missing = [m.id for m in maps if m.id not in offsets]
    if missing:
        raise ValueError("maps not connected: %r" % missing)
    min_x = min(v[0] for v in offsets.values())
    min_y = min(v[1] for v in offsets.values())
    offsets = {k: (v[0] - min_x, v[1] - min_y) for k, v in offsets.items()}
    W = max(offsets[k][0] + by_id[k].w for k in offsets)
    H = max(offsets[k][1] + by_id[k].h for k in offsets)
    g = [["T"] * W for _ in range(H)]
    for mid, (ox, oy) in offsets.items():
        m = by_id[mid]
        for y in range(m.h):
            for x in range(m.w):
                g[oy + y][ox + x] = m.g[y][x]
    return g, W, H, offsets


def main():
    maps = [fn() for fn in MAPS]
    for m in maps:
        m.thicken()
    by_id = {m.id: m for m in maps}
    ok = True

    for m in maps:
        # 1) 出入口连通性
        ins = [inner_tile(e["rect"], m.w, m.h) for e in m.exits]
        if ins:
            reach = reachable(m, *ins[0])
            for e, t in zip(m.exits, ins):
                if not WALKABLE(m.get(*t)):
                    print("  [X] %s exit->%s inner tile %r is solid" % (m.id, e["to"], t))
                    ok = False
                elif t not in reach:
                    print("  [X] %s exit->%s inner tile %r unreachable" % (m.id, e["to"], t))
                    ok = False

    # 拼成一张连续大地图
    g, W, H, offsets = compose(maps)

    # 校验：从真新镇起点出发，所有出入口的接缝格都必须能走到
    start_local = (20, 26)
    pox, poy = offsets["pallet"]
    start = (pox + start_local[0], poy + start_local[1])
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in seen and WALKABLE(g[ny][nx]):
                seen.add((nx, ny))
                q.append((nx, ny))
    total = sum(1 for y in range(H) for x in range(W) if WALKABLE(g[y][x]))
    for mid, (ox, oy) in offsets.items():
        m = by_id[mid]
        for e in m.exits:
            rx0, ry0, rx1, ry1 = e["rect"]
            seam = [(ox + x, oy + y) for y in range(ry0, ry1 + 1) for x in range(rx0, rx1 + 1)]
            if not any(t in seen for t in seam):
                print("  [X] %s exit->%s seam %r unreachable in composed map" % (mid, e["to"], seam))
                ok = False
        # 落点也要能走到
        for e in m.exits:
            sx, sy = e["spawn"]
            tgt = by_id.get(e["to"])
            if tgt is None:
                print("  [X] %s exit->%s target missing" % (mid, e["to"]))
                ok = False
                continue
            tox, toy = offsets[e["to"]]
            wt = (tox + sx, toy + sy)
            if not (0 <= wt[0] < W and 0 <= wt[1] < H) or not WALKABLE(g[wt[1]][wt[0]]):
                print("  [X] %s -> %s spawn %r not walkable" % (mid, e["to"], wt))
                ok = False
            elif wt not in seen:
                print("  [X] %s -> %s spawn %r unreachable" % (mid, e["to"], wt))
                ok = False
    print("composed: %dx%d tiles, reachable %d/%d" % (W, H, len(seen), total))

    # 输出二进制地图文件 .kmap（小端，version 2）
    #   头部: magic "KMAP" u16 version=2 u16 tile_size u16 width u16 height
    #   地形层: width*height 字节，每格一个地形编号（TERRAIN_IDS；建筑占地格为 0）
    #   对象层: u16 数量, 每项 u16 x,y,w,h + u8 style + u8 door（建筑对象）
    #   区域表: u16 数量, 每项 u16 x0,y0,x1,y1 + u8 名长 + utf8 名
    #   路牌表: u16 数量, 每项 u16 x,y + u8 文本长 + utf8 文本
    #   起点: u16 x,y
    terrain_bytes = bytearray()
    for row in g:
        for ch in row:
            terrain_bytes.append(TERRAIN_IDS.get(ch, 0))
    areas = [(offsets[mid][0], offsets[mid][1], offsets[mid][0] + by_id[mid].w - 1,
              offsets[mid][1] + by_id[mid].h - 1, by_id[mid].name) for mid in by_id]
    signs = []
    for mid, (ox, oy) in offsets.items():
        for key, text in by_id[mid].signs.items():
            sx, sy = key.split(",")
            signs.append((ox + int(sx), oy + int(sy), text))
    buildings = []
    for mid, (ox, oy) in offsets.items():
        for (bx, by, bw, bh, style, door_off) in by_id[mid].buildings:
            buildings.append((ox + bx, oy + by, bw, bh, style, door_off))
    out = bytearray()
    out += b"KMAP"
    out += struct.pack("<HHHH", 2, 32, W, H)
    out += terrain_bytes
    # 对象层：建筑对象（真实建筑的数据，不是贴图；以后 3D 也能直接用）
    out += struct.pack("<H", len(buildings))
    for (bx, by, bw, bh, style, door_off) in buildings:
        out += struct.pack("<HHHHBB", bx, by, bw, bh, style, door_off)
    out += struct.pack("<H", len(areas))
    for (x0, y0, x1, y1, name) in areas:
        nb = name.encode("utf-8")
        out += struct.pack("<HHHHB", x0, y0, x1, y1, len(nb)) + nb
    out += struct.pack("<H", len(signs))
    for (sx, sy, text) in signs:
        tb = text.encode("utf-8")
        out += struct.pack("<HHB", sx, sy, len(tb)) + tb
    out += struct.pack("<HH", start[0], start[1])
    kmap_path = os.path.join(OUT_DIR, "kanto.kmap")
    with open(kmap_path, "wb") as f:
        f.write(out)
    # 清理旧格式文件
    for old_name in ["kanto_map.txt", "kanto.json"]:
        old_path = os.path.join(OUT_DIR, old_name)
        if os.path.exists(old_path):
            os.remove(old_path)
    for m in maps:
        old = os.path.join(OUT_DIR, m.id + ".txt")
        if os.path.exists(old):
            os.remove(old)
    print("kmap:", kmap_path, len(out), "bytes", W, "x", H)
    print("maps:", len(maps), "ok" if ok else "WITH ERRORS")
    for mid, (ox, oy) in offsets.items():
        m = by_id[mid]
        print("  %-16s %-6s %dx%d  world=(%d,%d)" % (mid, m.name, m.w, m.h, ox, oy))


if __name__ == "__main__":
    main()
