#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""poster_plate.py — 把字体"刻"在一块拉丝铝板上，用程序合成出实拍感。

不依赖任何 3D 软件：这是一套离屏渲染管线。
  1. 高度场：板面（大尺度起伏 + 拉丝各向异性 + 划痕）减去字形的雕刻深度，
     边缘再叠一圈倒角，得到 h(x, y)
  2. 法线：n = normalize(−∂h/∂x, −∂h/∂y, 1)
  3. 光照：主光（左上，暖） + 轮廓光（右侧，冷） + 环境渐变做金属反射，
     GGX 高光，粗糙度按拉丝方向调制（各向异性）
  4. 后期：ACES 近似色调映射、泛光、暗角、色散、胶片颗粒

字形栅格化用的是我们自己的 TTF，所以刻的确实是这套字。
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "fonts" / "dataCerebrumDisplay-Regular.ttf"
FONT_BOLD = ROOT / "fonts" / "dataCerebrumDisplay-Bold.ttf"
OUT = ROOT / "docs" / "poster-plate.png"

W, H = 1600, 1000


# ------------------------------------------------------------------ 纹理
def value_noise(shape, sigma, rng):
    n = rng.standard_normal(shape)
    return gaussian_filter(n, sigma)


def brushed(shape, rng, strength=1.0):
    """拉丝：纵向静止、横向模糊的噪声 → 各向异性条纹。"""
    n = rng.standard_normal(shape)
    streak = gaussian_filter1d(n, sigma=1.2, axis=1)      # 横向拉长
    streak = gaussian_filter1d(streak, sigma=26, axis=0)  # 纵向压扁
    streak /= max(np.abs(streak).max(), 1e-6)
    coarse = value_noise(shape, 60, rng)
    coarse /= max(np.abs(coarse).max(), 1e-6)
    return (streak * 0.75 + coarse * 0.25) * strength


def scratches(shape, rng, count=140):
    """细划痕：随机角度的短线，做成一个可加的浮雕。"""
    h, w = shape
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    for _ in range(count):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        ang = rng.normal(-0.25, 0.10)                    # 大体沿拉丝方向
        ln = rng.uniform(30, 420)
        wd = rng.choice([1, 1, 1, 2])
        v = int(rng.uniform(40, 120))
        d.line([(x, y), (x + np.cos(ang) * ln, y + np.sin(ang) * ln)], fill=v, width=wd)
    a = np.asarray(img, dtype=np.float32) / 255.0
    return gaussian_filter(a, 0.6)


def text_mask(size, text, font_path, weight_px, y_center, tracking=0):
    """把一段文字栅格化成 0..1 的掩膜（用 PIL + 我们的 TTF）。"""
    img = Image.new("L", (size[1], size[0]), 0)   # PIL 要 (宽, 高)
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(str(font_path), weight_px)
    # 逐字绘制以支持字距
    widths = [d.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = (size[1] - total) / 2.0          # size = (高, 宽)
    for ch, wdt in zip(text, widths):
        d.text((x, y_center), ch, font=font, fill=255, anchor="lm")
        x += wdt + tracking
    a = np.asarray(img, dtype=np.float32) / 255.0
    return a, total


# ------------------------------------------------------------------ 光照
def normals_from_height(h, scale=1.0):
    gy, gx = np.gradient(h)
    n = np.dstack((-gx * scale, -gy * scale, np.ones_like(h)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n


def ggx(ndoth, rough):
    a = np.clip(rough, 0.02, 1.0) ** 2
    a2 = a * a
    denom = (ndoth ** 2) * (a2 - 1.0) + 1.0
    return a2 / (np.pi * np.maximum(denom, 1e-6) ** 2 + 1e-9)


def shade(n, albedo, rough, light_dirs, light_cols, env_top, env_bot, f0, ao=1.0,
          spec_ao=1.0):
    """金属着色：漫反射占比很小，主要靠环境反射与高光；ao 用来压暗凹槽底部。"""
    v = np.array([0.0, 0.0, 1.0])
    ndotv = np.clip((n * v).sum(2), 1e-4, 1.0)
    fres = f0 + (1 - f0) * (1 - ndotv) ** 5

    r = 2 * (n * v).sum(2, keepdims=True) * n - v
    t = np.clip(r[..., 1] * 0.5 + 0.5, 0.0, 1.0)
    env = env_bot + (env_top - env_bot) * t[..., None]
    window = np.exp(-((r[..., 1] - 0.40) ** 2) / 0.015) * 0.55
    env = env + window[..., None] * np.array([0.95, 0.97, 1.0])

    alc = albedo * ao[..., None]
    col = alc * env * (0.18 + 0.82 * fres[..., None]) * 0.42
    for ld, lc in zip(light_dirs, light_cols):
        ld = np.asarray(ld, dtype=np.float32)
        ld /= np.linalg.norm(ld)
        ndotl = np.clip((n * ld).sum(2), 0.0, 1.0)
        hvec = ld + v
        hvec /= np.linalg.norm(hvec)
        ndoth = np.clip((n * hvec).sum(2), 0.0, 1.0)
        spec = (ggx(ndoth, rough) * ndotl * fres * spec_ao)[..., None]
        col = col + lc * (alc * ndotl[..., None] * 0.10 + spec * 2.6)
    return col


# ------------------------------------------------------------------ 实拍后期
def _homography(src, dst):
    """解出 dst → src 的 3x3 单应矩阵（PIL 需要的是反向映射）。"""
    A = []
    b = []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        b.extend([u, v])
    A = np.asarray(A, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    coeffs = np.linalg.solve(A, b)
    return np.append(coeffs, 1.0).reshape(3, 3)      # h33 = 1


def photo_stage(img, plate_alpha, rng, tilt=0.055, pad=150):
    """把板面放进一个有台面、有阴影、有景深的场景里。"""
    h, w = img.shape[:2]
    H2, W2 = h + 2 * pad, w + 2 * pad

    # --- 台面：暗场渐变 + 微噪
    yy, xx = np.mgrid[0:H2, 0:W2].astype(np.float32)
    bg = np.empty((H2, W2, 3), dtype=np.float32)
    top = np.array([0.055, 0.058, 0.065])
    bot = np.array([0.012, 0.012, 0.014])
    grad = (yy / H2)[..., None]
    bg[:] = top * (1 - grad) + bot * grad
    bg += gaussian_filter(rng.standard_normal((H2, W2)), 1.0)[..., None] * 0.004

    # --- 透视
    s = [(0, 0), (w, 0), (w, h), (0, h)]
    # 上边略窄、下边略宽，再加一点旋转 → 俯拍
    inset = w * 0.035
    d = [(pad + inset + 12, pad + 6),
         (pad + w - inset - 2, pad + 26),
         (pad + w + 18, pad + h + 8),
         (pad - 6, pad + h - 14)]
    M = _homography(s, d)
    coeffs = (M[0, 0], M[0, 1], M[0, 2], M[1, 0], M[1, 1], M[1, 2], M[2, 0], M[2, 1])

    def warp(arr):
        chans = []
        for c in range(arr.shape[2]):
            im = Image.fromarray((np.clip(arr[..., c], 0, 1) * 255).astype(np.uint8))
            chans.append(np.asarray(im.transform((W2, H2), Image.PERSPECTIVE, coeffs,
                                                 Image.BICUBIC), dtype=np.float32) / 255.0)
        return np.dstack(chans)

    plate_rgb = warp(img)
    alpha = warp(np.dstack([plate_alpha] * 3))[..., 0]

    # --- 接触阴影 + 台面反射
    shadow = gaussian_filter(np.roll(np.roll(alpha, 52, axis=0), 26, axis=1), 38) ** 0.75
    bg *= (1.0 - 0.94 * shadow[..., None])

    refl_src = np.flipud(img) * np.array([0.35, 0.35, 0.38])
    refl = warp(refl_src) * 0.30
    refl_fade = np.clip((yy - (pad + h * 0.9)) / (h * 0.7), 0, 1)[..., None]
    refl *= (1 - refl_fade)
    refl = gaussian_filter(refl, (5, 5, 0))
    bg = bg * (1 - 0.55 * (1 - refl_fade)) + refl * 0.55 * (1 - refl_fade)

    out = bg * (1 - alpha[..., None]) + plate_rgb * alpha[..., None]

    # --- 景深：远侧（上方）轻微失焦
    if tilt > 0:
        far = np.clip((pad + h * 0.55 - yy) / (h * 0.9), 0, 1)[..., None]
        blurred = gaussian_filter(out, (2.6, 2.6, 0))
        out = out * (1 - far * 0.85) + blurred * (far * 0.85)

    # --- 收尾：暗角、色散、颗粒
    vig = 1.0 - 0.5 * (((xx - W2 / 2) / (W2 / 2)) ** 2 + ((yy - H2 / 2) / (H2 / 2)) ** 2) * 0.6
    out *= np.clip(vig, 0.30, 1.0)[..., None]

    yy2, xx2 = np.mgrid[0:H2, 0:W2].astype(np.float32)
    out[..., 0] = map_coordinates(out[..., 0], [yy2, xx2 - 0.6], order=1, mode="nearest")
    out[..., 2] = map_coordinates(out[..., 2], [yy2, xx2 + 0.6], order=1, mode="nearest")

    out += rng.normal(0, 0.020, out.shape)
    return np.clip(out, 0, 1)

def aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0)


# ------------------------------------------------------------------ 主流程
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="dataCerebrum")
    ap.add_argument("--out", default=str(OUT).replace(".png", ".jpg"))
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--flat", action="store_true",
                    help="不做透视/景深，输出正投影的板面（扫描感）")
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    shape = (H, W)

    # --- 板面高度场
    plate = value_noise(shape, 220, rng) * 0.35            # 轻微不平
    plate += brushed(shape, rng, 0.16)                      # 拉丝条纹
    plate += scratches(shape, rng, 160) * 0.05             # 细划痕

    # 板的边界：圆角矩形，外面是更暗的背景（略微凹下去）
    yy, xx = np.mgrid[0:H, 0:W]
    margin, radius = 34, 46
    inside = (xx > margin) & (xx < W - margin) & (yy > margin) & (yy < H - margin)
    # 圆角
    for cx, cy in ((margin + radius, margin + radius), (W - margin - radius, margin + radius),
                   (margin + radius, H - margin - radius),
                   (W - margin - radius, H - margin - radius)):
        circle = ((xx - cx) ** 2 + (yy - cy) ** 2) <= radius ** 2
        inside |= circle
    edge = gaussian_filter(inside.astype(np.float32), 1.2)
    rim = np.abs(gaussian_filter(inside.astype(np.float32), 3.0) - edge)   # 板缘倒角带
    plate += (edge - 0.5) * 3.0                              # 倒角
    plate += rim * 2.2                                       # 倒角高光棱

    # --- 雕刻：字号按板宽自适应，保证不裁切
    probe, _ = text_mask(shape, args.text, FONT_BOLD, 200, H * 0.5, tracking=-14)
    cols = np.where(probe.max(axis=0) > 0.2)[0]
    span = (cols[-1] - cols[0] + 1) if len(cols) else W
    target = (W - 2 * margin) * 0.78
    px = int(200 * target / span)
    mask, text_w = text_mask(shape, args.text, FONT_BOLD, px, H * 0.5, tracking=-14 * px / 200)
    soft = gaussian_filter(mask, 1.2)                         # 侧壁：短而陡
    depth = 12.5
    bevel = (gaussian_filter(mask, 4.0) - soft)               # 仅用于侧壁朝向与 AO
    # 关键：不要再加 +bevel*N —— 那会在笔画外缘造出凸脊，看起来像贴片而不是铣出来的槽
    h = plate - depth * soft
    # 侧壁的朝向决定明暗：主光在左上，右下侧壁应偏暗（阴影），左上侧壁提亮
    wall = np.clip(bevel, 0, None)
    lit = np.clip(-np.gradient(h, axis=1) - np.gradient(h, axis=0), 0, None)

    # 第二行小字（激光蚀刻），更浅
    small, _ = text_mask(shape, "DC-001  ·  877 CODEPOINTS  ·  fnSPPL 1.0",
                         FONT, 24, H * 0.5 + px * 0.62, tracking=5)
    h -= 1.4 * gaussian_filter(small, 0.9)

    # 凹槽环境光遮蔽：底部压暗、侧壁略暗，凹槽里更粗糙（机加工面）
    ao = 1.0 - 0.90 * soft + 0.10 * wall        # 只压暗槽底；侧壁明暗由高光决定
    ao = np.clip(gaussian_filter(ao, 0.9), 0.30, 1.15)

    # --- 法线与材质
    n = normals_from_height(h, 1.0)
    brush_dir = brushed(shape, rng, 1.0)
    rough = 0.32 + 0.12 * brush_dir + 0.12 * soft
    rough = np.clip(gaussian_filter(rough, 0.8), 0.16, 0.92)

    # 使用痕迹：几处指纹油污与磕碰
    smudge = gaussian_filter(rng.standard_normal(shape), 45) * 0.035
    albedo = np.dstack([0.50, 0.525, 0.555]) * (1.0 + 0.24 * brush_dir[..., None] + smudge[..., None])
    albedo *= (0.55 + 0.45 * edge[..., None])                 # 板外变暗
    albedo *= (1.0 + 0.55 * rim[..., None])                    # 倒角高光棱提亮
    albedo *= (1.0 - 0.34 * soft[..., None])                    # 槽底比板面暗

    col = shade(n,
                albedo=albedo, rough=rough,
                light_dirs=[(-0.62, -0.72, 0.32), (0.9, -0.2, 0.18)],
                light_cols=[np.array([1.00, 0.97, 0.90]) * 2.1,
                            np.array([0.58, 0.74, 1.00]) * 0.75],
                env_top=np.array([0.42, 0.45, 0.50]),
                env_bot=np.array([0.03, 0.03, 0.04]),
                f0=0.86, ao=ao, spec_ao=(1.0 - 0.78 * soft))

    # 丝印橙色（只在第二行的区域里，覆盖金属色）
    silks = gaussian_filter(small, 0.6) > 0.35
    col[silks] = col[silks] * 0.25 + np.array([1.0, 0.35, 0.08]) * 0.55

    # --- 后期
    col = aces(col * 0.92)
    bloom = gaussian_filter(np.clip(col - 0.75, 0, None), 14) * 0.9
    col = np.clip(col + bloom, 0, 1)

    vy, vx = np.mgrid[0:H, 0:W]
    vig = 1.0 - 0.55 * (((vx - W / 2) / (W / 2)) ** 2 + ((vy - H / 2) / (H / 2)) ** 2) * 0.5
    col *= np.clip(vig, 0.25, 1.0)[..., None]

    # 线性 → sRGB，再进实拍后期
    srgb = np.clip(col, 0, 1) ** (1 / 2.2)

    if args.flat:
        srgb[..., 0] = map_coordinates(srgb[..., 0], [vy, vx - 0.7], order=1, mode="nearest")
        srgb[..., 2] = map_coordinates(srgb[..., 2], [vy, vx + 0.7], order=1, mode="nearest")
        srgb += rng.normal(0, 0.020, srgb.shape)
        srgb = np.clip(srgb, 0, 1)
        img = Image.fromarray((srgb * 255).astype(np.uint8))
    else:
        plate_alpha = np.clip(gaussian_filter(inside.astype(np.float32), 1.0), 0, 1)
        photo = photo_stage(srgb, plate_alpha, rng)
        img = Image.fromarray((photo * 255).astype(np.uint8))
    if args.out.lower().endswith((".jpg", ".jpeg")):
        img.save(args.out, quality=92, subsampling=1, optimize=True)
    else:
        img.save(args.out)
    print("写出 %s (%dx%d)" % (args.out, img.width, img.height))


if __name__ == "__main__":
    main()
