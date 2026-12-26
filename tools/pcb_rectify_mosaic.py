#!/usr/bin/env python3
"""Round 16: Multi-landmark projective rectification, scale uniformization (20 px/mm),
front high-res multi-frame mosaic, and mirrored back-side alignment into Inventario_2D15P mm coordinates."""
import json, math, csv
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance
from scipy import ndimage
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRAMES = ROOT / 'repositories' / 'frames'
OUT = ROOT / 'pcb_analysis' / 'rectified'
OUT.mkdir(parents=True, exist_ok=True)

# Unified physical canvas in Inventario_2D15P.csv millimeter coordinates:
# X in [50, 240] mm (190 mm), Y in [40, 145] mm (105 mm), uniform scale = 20 px/mm -> 3800 x 2100 px
X_MIN, X_MAX = 50.0, 240.0
Y_MIN, Y_MAX = 40.0, 145.0
PX_PER_MM = 20.0
CANVAS_W = int(round((X_MAX - X_MIN) * PX_PER_MM))
CANVAS_H = int(round((Y_MAX - Y_MIN) * PX_PER_MM))

def mm_to_canvas(x_mm, y_mm):
    return (x_mm - X_MIN) * PX_PER_MM, (y_mm - Y_MIN) * PX_PER_MM

def compute_homography(src_pts, dst_pts):
    """Normalized DLT homography H such that dst ~ H @ src (homogeneous)."""
    src = np.asarray(src_pts, dtype=np.float64)
    dst = np.asarray(dst_pts, dtype=np.float64)
    def norm_mat(pts):
        c = pts.mean(axis=0)
        d = np.sqrt(((pts - c) ** 2).sum(axis=1)).mean()
        s = math.sqrt(2.0) / max(d, 1e-9)
        return np.array([[s, 0, -s*c[0]], [0, s, -s*c[1]], [0, 0, 1.0]])
    T1 = norm_mat(src); T2 = norm_mat(dst)
    s_h = (T1 @ np.column_stack([src, np.ones(len(src))]).T).T
    d_h = (T2 @ np.column_stack([dst, np.ones(len(dst))]).T).T
    A = []
    for (x, y, _), (u, v, _) in zip(s_h, d_h):
        A.append([-x, -y, -1, 0, 0, 0, u*x, u*y, u])
        A.append([0, 0, 0, -x, -y, -1, v*x, v*y, v])
    _, _, Vt = np.linalg.svd(np.asarray(A))
    Hn = Vt[-1].reshape(3, 3)
    H = np.linalg.inv(T2) @ Hn @ T1
    return H / H[2, 2]

def apply_H(H, pts):
    p = np.column_stack([np.asarray(pts, dtype=np.float64), np.ones(len(pts))])
    q = (H @ p.T).T
    return q[:, :2] / q[:, 2:3]

def rms_error(H, src, dst):
    pred = apply_H(H, src)
    err = np.sqrt(((pred - np.asarray(dst)) ** 2).sum(axis=1))
    return float(np.sqrt((err ** 2).mean())), [round(float(e), 3) for e in err]

def warp_image_to_canvas(img_rgb, H_src_to_canvas, out_w=CANVAS_W, out_h=CANVAS_H):
    """Projective warp using PIL Image.Transform.PERSPECTIVE (uses inverse coeffs canvas -> src)."""
    H_inv = np.linalg.inv(H_src_to_canvas)
    H_inv = H_inv / H_inv[2, 2]
    coeffs = H_inv.flatten()[:8].tolist()
    return img_rgb.transform((out_w, out_h), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)

def refine_bright_hole(gray, cx, cy, r=28):
    """Snap to centroid of bright/gold circular landmark (fiducial/hole/via) near (cx, cy)."""
    h, w = gray.shape
    x0, x1 = max(0, int(cx - r)), min(w, int(cx + r))
    y0, y1 = max(0, int(cy - r)), min(h, int(cy + r))
    patch = gray[y0:y1, x0:x1].astype(np.float64)
    thr = np.percentile(patch, 88)
    mask = patch >= thr
    # Keep connected component closest to patch center
    lbl, n = ndimage.label(mask)
    if n == 0:
        return float(cx), float(cy)
    best_c = None; best_d = 1e9
    py_c, px_c = (cy - y0), (cx - x0)
    for k in range(1, n + 1):
        ys, xs = np.where(lbl == k)
        if len(xs) < 12: continue
        my, mx = ys.mean(), xs.mean()
        d = (mx - px_c) ** 2 + (my - py_c) ** 2
        if d < best_d:
            best_d = d; best_c = (x0 + mx, y0 + my)
    return best_c if best_c else (float(cx), float(cy))

def phase_corr_shift(a, b):
    """Sub-pixel translation shift between two grayscale patches using FFT phase correlation."""
    fa = np.fft.rfft2(a - a.mean())
    fb = np.fft.rfft2(b - b.mean())
    r = fa * np.conj(fb)
    r /= np.maximum(np.abs(r), 1e-8)
    cc = np.fft.irfft2(r, s=a.shape)
    iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
    if iy > a.shape[0] // 2: iy -= a.shape[0]
    if ix > a.shape[1] // 2: ix -= a.shape[1]
    return float(ix), float(iy), float(cc.max())

def main():
    im569 = Image.open(FRAMES / 'frame_00569.png').convert('RGB')
    im811 = Image.open(FRAMES / 'frame_00811.png').convert('RGB')
    g569 = np.asarray(im569.convert('L'))
    g811 = np.asarray(im811.convert('L'))

    # 1. Distributed physical landmarks on frame_00569.png (3044x1616) -> Inventario_2D15P.csv mm
    # Picked from grid_00569_front.jpg across full width (X=61..231mm) & height (Y=54..130mm)
    front_landmarks = [
        ('U1_center',   (1498,  960), (144.000,  99.000)),
        ('U2_center',   (1088,  756), (118.838,  85.371)),
        ('U3_center',   ( 780, 1130), ( 99.541, 110.966)),
        ('U4_center',   (1742,  718), (159.644,  83.041)),
        ('U5_center',   (1745, 1218), (160.043, 115.660)),
        ('J1_pin1_3V3', (1236, 1266), (127.475, 118.604)),
        ('Y1_25MHz',    (1224,  932), (126.619,  97.022)),
        ('Y2_12MHz',    ( 872,  922), (105.795,  96.710)),
        ('U6_Flash',    ( 588, 1368), ( 86.103, 126.366)),
        ('U101_HC595',  (1008, 1412), (112.607, 129.068)),
        ('U102_HC595',  (1188, 1396), (124.723, 128.069)),
        ('J101_batt',   ( 272,  185), ( 69.845,  53.802)),
        ('J102_dmm',    ( 162,  695), ( 61.637,  82.086)),
        ('J104_fpc_sm', (1302,  495), (131.506,  69.248)),
        ('J105_cal',    (2920,  565), (230.953,  70.756)),
    ]
    # Note: J1_JTAG in Inventario is at pin 1 (3V3) or center; check residuals and drop any >2.5mm outlier!
    src_f = [p[1] for p in front_landmarks]
    dst_mm = [p[2] for p in front_landmarks]
    H_569_mm = compute_homography(src_f, dst_mm)
    rms0, errs0 = rms_error(H_569_mm, src_f, dst_mm)
    print(f'Initial Front 569->mm RMS = {rms0:.3f} mm')
    inliers = []
    for (name, sp, dp), e in zip(front_landmarks, errs0):
        print(f'  {name:12s}: err={e:.3f} mm')
        if e < 2.2:
            inliers.append((name, sp, dp))
    H_569_mm = compute_homography([x[1] for x in inliers], [x[2] for x in inliers])
    rms_f, errs_f = rms_error(H_569_mm, [x[1] for x in inliers], [x[2] for x in inliers])
    print(f'Refined Front 569->mm ({len(inliers)} inliers) RMS = {rms_f:.3f} mm')

    # Scale matrix mm -> canvas px (20 px/mm)
    S_mm_can = np.array([[PX_PER_MM, 0, -X_MIN*PX_PER_MM],
                         [0, PX_PER_MM, -Y_MIN*PX_PER_MM],
                         [0, 0, 1.0]])
    H_569_can = S_mm_can @ H_569_mm
    front_rect = warp_image_to_canvas(im569, H_569_can)
    front_rect.save(OUT / 'pcb_front_rectified.png')
    print(f'Saved pcb_front_rectified.png ({front_rect.size})')

    # 2. Through-board landmark pairs visible on BOTH frame_00569 (front) AND frame_00811 (back)!
    # Refine each circular hole / fiducial / pin centroid automatically on both grayscale images!
    through_pairs_init = [
        ('H_top_left',   ( 104,  106), (3344,  288)),
        ('H_top_mid_L',  (1070,  144), (2338,  302)),
        ('H_fid_aboveU1',(1424,  624), (1964,  816)),
        ('H_white_hole', (1146,  995), (2258, 1232)),
        ('H_top_right',  (2760,  302), ( 526,  416)),
        ('H_mid_right',  (2936, 1066), ( 266, 1244)),
        ('H_bot_left',   ( 518, 1560), (2918, 1894)),
        ('J1_pin3V3',    (1236, 1266), (2168, 1522)),
        ('J1_pinGND',    (1414, 1266), (1958, 1522)),
        ('SWD_pin3V3',   ( 608,  774), (2844, 1034)),
        ('SWD_pinCLK',   ( 726,  774), (2724, 1034)),
    ]
    refined_pairs = []
    for name, (fx, fy), (bx, by) in through_pairs_init:
        if name.startswith('H_'):
            rfx, rfy = refine_bright_hole(g569, fx, fy, r=24)
            rbx, rby = refine_bright_hole(g811, bx, by, r=28)
        else:
            rfx, rfy, rbx, rby = float(fx), float(fy), float(bx), float(by)
        f_mm = apply_H(H_569_mm, [(rfx, rfy)])[0]
        refined_pairs.append((name, (rfx, rfy), (rbx, rby), (float(f_mm[0]), float(f_mm[1]))))

    H_811_mm = compute_homography([p[2] for p in refined_pairs], [p[3] for p in refined_pairs])
    rms_b0, errs_b0 = rms_error(H_811_mm, [p[2] for p in refined_pairs], [p[3] for p in refined_pairs])
    print(f'\nInitial Back 811->mm (mirrored) RMS = {rms_b0:.3f} mm')
    b_inliers = []
    for p, e in zip(refined_pairs, errs_b0):
        print(f'  {p[0]:14s}: f_mm=({p[3][0]:6.2f},{p[3][1]:6.2f}) err={e:.3f} mm')
        if e < 2.2:
            b_inliers.append(p)
    H_811_mm = compute_homography([p[2] for p in b_inliers], [p[3] for p in b_inliers])
    rms_b, errs_b = rms_error(H_811_mm, [p[2] for p in b_inliers], [p[3] for p in b_inliers])
    print(f'Refined Back 811->mm ({len(b_inliers)} inliers) RMS = {rms_b:.3f} mm')

    H_811_can = S_mm_can @ H_811_mm
    back_rect = warp_image_to_canvas(im811, H_811_can)
    back_rect.save(OUT / 'pcb_back_rectified_mirrored.png')
    print(f'Saved pcb_back_rectified_mirrored.png ({back_rect.size})')

    # 3. Align macro frames (frame_00899.png & frame_00860.png) into the same physical mm canvas for High-Res Front Mosaic!
    # Landmarks on frame_00899.png (3840x2160, rotated ~180 deg relative to 00569):
    # We use exact known landmarks (U1 center, U2 center, U3 center, U4/U5, J1 ends, Y1, fiducials)
    im899 = Image.open(FRAMES / 'frame_00899.png').convert('RGB')
    im790 = Image.open(FRAMES / 'frame_00790.png').convert('RGB').rotate(180)
    # Match 00790 (rotated 180 deg, nearly same view as 00569!) to front_rect via grid of phase-correlated patches!
    # First get rough affine scale from image size ratio -> 00790 rotated 180 vs 00569
    # Warp 00790 using H_569_can initially, then refine via 12-patch phase correlation against front_rect!
    sx = im569.size[0] / im790.size[0]; sy = im569.size[1] / im790.size[1]
    H_790_init = H_569_can @ np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1.0]])
    w790_init = warp_image_to_canvas(im790, H_790_init)
    gf = np.asarray(front_rect.convert('L'), dtype=np.float32)
    g7 = np.asarray(w790_init.convert('L'), dtype=np.float32)
    # Measure shifts on 15 distributed patches inside PCB
    src_790 = []; dst_can = []
    for px in range(400, 3400, 600):
        for py in range(400, 1800, 450):
            pa = gf[py-128:py+128, px-128:px+128]
            pb = g7[py-128:py+128, px-128:px+128]
            if pa.std() < 12 or pb.std() < 12: continue
            dx, dy, pk = phase_corr_shift(pa, pb)
            if pk > 0.08 and abs(dx) < 90 and abs(dy) < 90:
                # Point (px-dx, py-dy) in w790_init corresponds to (px, py) in front_rect!
                p_orig = apply_H(np.linalg.inv(H_790_init), [(px - dx, py - dy)])[0]
                src_790.append(p_orig)
                dst_can.append((px, py))
    if len(src_790) >= 6:
        H_790_can = compute_homography(src_790, dst_can)
        rms7, _ = rms_error(H_790_can, src_790, dst_can)
        print(f'\nAligned frame_00790 (180 deg) via {len(src_790)} phase-corr patches: RMS = {rms7/PX_PER_MM:.3f} mm ({rms7:.2f} px)')
        w790 = warp_image_to_canvas(im790, H_790_can)
        # Sharpness/glare-aware fusion: pick pixel with less specular glare (lower max RGB when bright) & higher local contrast!
        a569 = np.asarray(front_rect, dtype=np.float32)
        a790 = np.asarray(w790, dtype=np.float32)
        # Suppress specular white glare (pixels > 235 in one frame take the other frame!)
        glare569 = (a569.mean(axis=2) > 225) & (a790.mean(axis=2) < 210)
        glare790 = (a790.mean(axis=2) > 225) & (a569.mean(axis=2) < 210)
        valid790 = a790.sum(axis=2) > 5
        mosaic = np.where((glare569 & valid790)[..., None], a790,
                 np.where(glare790[..., None], a569,
                 np.where(valid790[..., None], 0.55 * a569 + 0.45 * a790, a569)))
        mosaic_im = Image.fromarray(np.clip(mosaic, 0, 255).astype(np.uint8))
    else:
        H_790_can = H_790_init
        rms7 = -1.0
        mosaic_im = front_rect

    mosaic_im.save(OUT / 'pcb_front_mosaic.png')
    print(f'Saved pcb_front_mosaic.png ({mosaic_im.size})')

    # 4. Generate front/back alignment visual verification image (Front=Green/Blue, Back=Red + landmark crosshairs)
    f_g = np.asarray(front_rect.convert('L'), dtype=np.float32)
    b_g = np.asarray(back_rect.convert('L'), dtype=np.float32)
    comp = np.stack([b_g, f_g, 0.5*f_g + 0.5*b_g], axis=2).astype(np.uint8)
    comp_im = Image.fromarray(comp)
    draw = ImageDraw.Draw(comp_im)
    for name, _, _, (xm, ym) in b_inliers:
        cx, cy = mm_to_canvas(xm, ym)
        draw.ellipse([cx-18, cy-18, cx+18, cy+18], outline=(255, 255, 0), width=3)
        draw.text((cx+22, cy-8), name, fill=(255, 255, 0))
    comp_im.resize((1900, 1050), Image.Resampling.LANCZOS).save(OUT / 'pcb_front_back_check.jpg', quality=90)
    print('Saved pcb_front_back_check.jpg')

    # 5. Save transformation matrices & provenance
    meta = dict(
        canvas=dict(x_min_mm=X_MIN, x_max_mm=X_MAX, y_min_mm=Y_MIN, y_max_mm=Y_MAX,
                    px_per_mm=PX_PER_MM, width_px=CANVAS_W, height_px=CANVAS_H),
        front_00569=dict(H_px_to_mm=H_569_mm.tolist(), H_px_to_canvas=H_569_can.tolist(),
                         inliers=len(inliers), rms_mm=round(rms_f, 4),
                         landmarks=[dict(name=n, px=list(sp), mm=list(dp), err_mm=e) for (n,sp,dp),e in zip(inliers, errs_f)]),
        front_00790_rot180=dict(H_px_to_canvas=H_790_can.tolist(), matched_patches=len(src_790),
                                rms_mm=round(rms7/PX_PER_MM, 4) if rms7 >= 0 else None),
        back_00811_mirrored=dict(H_px_to_mm=H_811_mm.tolist(), H_px_to_canvas=H_811_can.tolist(),
                                 inliers=len(b_inliers), rms_mm=round(rms_b, 4),
                                 landmarks=[dict(name=p[0], back_px=list(p[2]), mm=list(p[3]), err_mm=e) for p,e in zip(b_inliers, errs_b)]),
    )
    with open(OUT / 'transforms.json', 'w') as f:
        json.dump(meta, f, indent=2)
    print('Saved pcb_analysis/rectified/transforms.json')

if __name__ == '__main__':
    main()
