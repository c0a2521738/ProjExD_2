import os
import sys
import random
import time
import math
import pygame as pg


WIDTH, HEIGHT = 1100, 650
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数：こうかとんRectかばくだんRect
    戻り値：タプル（横方向判定結果，縦方向判定結果）
    画面内ならTrue，画面外ならFalse
    """
    yoko, tate = True, True                             # 初期値
    if (obj_rct.left < 0) or (WIDTH < obj_rct.right):   # 横方向の判定
        yoko = False
    if (obj_rct.top < 0) or (HEIGHT < obj_rct.bottom):  # 縦方向の判定
        tate = False
    return yoko, tate


def gameover(screen: pg.Surface) -> None:
    """
    引数：画面Surface
    戻り値：なし
    呼び出されたらゲームオーバー画面を表示
    """
    # 1. 黒い矩形
    go_img = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(go_img, (0, 0, 0), pg.Rect(0, 0, WIDTH, HEIGHT))

    # 2. 透明度
    go_img.set_alpha(200)

    # 3. 白文字のGame Over
    fonto = pg.font.Font(None, 80)            # フォントサイズ80のFontオブジェクトを作成
    txt = fonto.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect()
    txt_rct.center = WIDTH // 2, HEIGHT // 2  # 文字の中心を画面の中心に置く
    go_img.blit(txt, txt_rct)                 # 文字を描画

    # 4. こうかとん
    kk_cry_img = pg.image.load("fig/8.png")
    kk_rct_left = kk_cry_img.get_rect()     # rectを取得
    kk_rct_left.midright = txt_rct.midleft  # 左のこうかとんの右端を文字の左端に
    kk_rct_left.move_ip(-20, 0)             # 位置の微調整

    kk_rct_right = kk_cry_img.get_rect()
    kk_rct_right.midleft = txt_rct.midright  # 右のこうかとんの左端を文字の右端に
    kk_rct_right.move_ip(+20, 0)             # 位置の微調整

    go_img.blit(kk_cry_img, kk_rct_left)     # こうかとん(左)を描画
    go_img.blit(kk_cry_img, kk_rct_right)    # こうかとん(右)を描画

    # 5. screenに貼る
    screen.blit(go_img, [0, 0])

    # 6. 表示して5秒待つ
    pg.display.update()
    time.sleep(5)


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    引数：なし
    戻り値：タプル（大きさの異なる爆弾Surfaceのリスト，加速度のリスト）
    爆弾の大きさと加速度を10段階ずつ用意する
    """
    bb_imgs = []                                                # 爆弾Surface(大きさ)
    for r in range(1, 11):
        bb_img = pg.Surface((20*r, 20*r))
        pg.draw.circle(bb_img, (255, 0, 0), (10*r, 10*r), 10*r)
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)

    bb_accs = [a for a in range(1, 11)]                         # 爆弾の加速度
    return bb_imgs, bb_accs


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    引数：なし
    戻り値：辞書（キー：移動量タプル，値：その向きのこうかとんSurface）
    押下キーの移動量の合計ごとに、向きを変えたこうかとん画像を用意する
    """
    kk_img = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)  # 左向き
    kk_flip_img = pg.transform.flip(kk_img, True, False)                # 右向き

    kk_dict = {
        ( 0,  0): pg.transform.rotozoom(kk_img, 0, 1),         # キー入力なし
        (+5,  0): pg.transform.rotozoom(kk_flip_img, 0, 1),    # 右
        (+5, -5): pg.transform.rotozoom(kk_flip_img, 45, 1),   # 右上
        ( 0, -5): pg.transform.rotozoom(kk_flip_img, 90, 1),   # 上
        (-5, -5): pg.transform.rotozoom(kk_img, -45, 1),       # 左上
        (-5,  0): pg.transform.rotozoom(kk_img, 0, 1),         # 左
        (-5, +5): pg.transform.rotozoom(kk_img, 45, 1),        # 左下
        ( 0, +5): pg.transform.rotozoom(kk_img, 90, 1),        # 下
        (+5, +5): pg.transform.rotozoom(kk_flip_img, -45, 1),  # 右下
    }
    return kk_dict


def calc_orientation(org: pg.Rect, dst: pg.Rect, current_xy: tuple[float, float]) -> tuple[float, float]:
    """
    引数：爆弾Rect，こうかとんRect，計算前の移動方向タプル
    戻り値：タプル（横方向の移動量，縦方向の移動量）
    爆弾からこうかとんへの方向を、ノルム√50に正規化して返す
    距離が300未満なら、慣性として計算前の方向を返す
    """
    x_diff = dst.centerx - org.centerx                   # 横方向の差
    y_diff = dst.centery - org.centery                   # 縦方向の差

    xy_norm = math.sqrt(pow(x_diff, 2) + pow(y_diff, 2)) # ノルム

    if xy_norm < 300:
        return current_xy

    x_diff = x_diff / xy_norm * math.sqrt(50)            # xの正規化(ノルムを√50に揃える)
    y_diff = y_diff / xy_norm * math.sqrt(50)            # yの正規化(ノルムを√50に)

    return x_diff, y_diff


def main():
    # 変数の初期化
    clock = pg.time.Clock()                              # clockオブジェクト作成
    tmr = 0                                              # 経過フレーム数(初期値)
    vx, vy = +5, +5                                      # 爆弾の移動速度(初期値)
    bb_imgs, bb_accs = init_bb_imgs()                    # 爆弾の大きさ、加速度を取得
    kk_imgs = get_kk_imgs()                              # 向きごとの画像の辞書(こうかとん)

    # タイトル
    pg.display.set_caption("逃げろ！こうかとん")

    # 画面の初期化
    screen = pg.display.set_mode((WIDTH, HEIGHT))        # 画面Surface定義
    bg_img = pg.image.load("fig/pg_bg.jpg")              # 背景Surface定義

    # 爆弾の初期化
    bb_img = pg.Surface((20, 20))                        # 爆弾Surface(20×20)
    pg.draw.circle(bb_img, (255, 0, 0), (10, 10), 10)    # 半径10の赤い円を描画
    bb_img.set_colorkey((0, 0, 0))                       # 黒を透明に
    bb_rct = bb_img.get_rect()                           # rct定義
    bb_x = random.randint(10, WIDTH-10)                  # 乱数(x座標)
    bb_y = random.randint(10, HEIGHT-10)                 # 乱数(y座標)
    bb_rct.center = bb_x, bb_y                           # rctに座標付与

    # こうかとんの初期化
    kk_img = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)  # 画像surface
    kk_rct = kk_img.get_rect()                                          # rct取得
    kk_rct.center = 300, 200                                            # 初期座標

    # ループ処理
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
        screen.blit(bg_img, [0, 0])                         # 背景の描画

        # 押下キーに応じた移動処理(こうかとん)
        key_lst = pg.key.get_pressed()                      # キー入力を取得
        sum_mv = [0, 0]                                     # 移動量の初期化
        for key, mv in DELTA.items():                       # キー入力に応じた移動量を辞書DELTAから取得
            if key_lst[key]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        kk_rct.move_ip(sum_mv)                              # 移動(こうかとん)

        # 画面外にはみ出た場合の処理(こうかとん)
        if check_bound(kk_rct) != (True, True):             # check_boundで判定
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])          # 更新前の位置に戻す

        # 移動方向に応じた画像切り替え(こうかとん)
        kk_img = kk_imgs[tuple(sum_mv)]
        screen.blit(kk_img, kk_rct)                         # こうかとん描画

        # 爆弾の大きさ(時間経過で変化)
        bb_img = bb_imgs[min(tmr//500, 9)]                  # 500フレームごとに拡大
        bb_rct.width = bb_img.get_rect().width              # 爆弾rctの横幅更新
        bb_rct.height = bb_img.get_rect().height            # 爆弾rctの高さ更新
        bb_rct.clamp_ip(pg.Rect(0, 0, WIDTH, HEIGHT))       # 拡大ではみ出た分を画面内に戻す

        # 爆弾の移動処理
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy)) # こうかとんへ近づく
        avx = vx*bb_accs[min(tmr//500, 9)]                  # x方向への加速度(時間経過で変化)
        avy = vy*bb_accs[min(tmr//500, 9)]                  # y方向への加速度(時間経過で変化)
        bb_rct.move_ip(avx, avy)                            # rct座標の移動(爆弾)

        # 跳ね返り処理(爆弾)
        yoko, tate = check_bound(bb_rct)                    # check_boundで判定
        if not yoko:                                        # 横方向にはみ出た場合
            vx *= -1
        if not tate:                                        # 縦方向にはみ出た場合
            vy *= -1
        screen.blit(bb_img, bb_rct)

        pg.display.update()
        tmr += 1
        clock.tick(50)                                      # 50fps

        # 衝突判定(こうかとん,爆弾)
        if kk_rct.colliderect(bb_rct):                      # 衝突したらゲームオーバー画面を表示してreturn
            gameover(screen)
            return


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()