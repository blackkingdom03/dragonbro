#!/usr/bin/env python3
"""动作要领数据生成器。

改动作的姿势或要点文字，只改这个文件，然后运行：
    python3 scripts/guide.py
它会把 www/index.html 里 /*GUIDE-DATA-START*/ 和 /*GUIDE-DATA-END*/ 之间的内容整体替换掉。

坐标约定
- 画布单位跟 SVG 一样：x 往右变大，y 往下变大。
- 角度用“度”，0 = 朝右，90 = 朝上，-90 = 朝下，180 = 朝左。
- 侧面图里人默认面朝右。
- 身体各段长度固定（见下面的常量），所以只要给“髋的位置 + 各段朝向”，
  关节坐标就自动算出来，不会出现手臂忽长忽短。
- 手或脚要落在某个固定点（比如握杠、踩踏板）时，用 ik() 反算肘或膝的位置。

每个动作至少两帧：f[0] 是起始姿势，f[1] 是动作另一端。
tm（节奏）：
- ecc：从起始到另一端慢、回来快（卧推、深蹲这类“先下放”的动作）
- con：从起始到另一端快、回来慢（引体向上这类“先发力”的动作）
- cyc：多帧匀速循环（跑步、骑行）
- hold：静止（平板支撑）
"""
import json, math, re, pathlib

TL, UL, FL, TH, SH, FT, HD = 38, 18, 18, 30, 30, 11, 13


def d(a):
    r = math.radians(a)
    return (math.cos(r), -math.sin(r))


def add(p, a, L):
    v = d(a)
    return (p[0] + v[0] * L, p[1] + v[1] * L)


def ik(root, tgt, L1, L2, side):
    """两段肢体：根在 root，末端要到 tgt。side=1 或 -1 决定肘/膝弯向哪边。"""
    dx, dy = tgt[0] - root[0], tgt[1] - root[1]
    dist = max(1e-6, min(math.hypot(dx, dy), L1 + L2 - 0.01))
    ux, uy = dx / dist, dy / dist
    a = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    mx, my = root[0] + ux * a, root[1] + uy * a
    return (mx - uy * h * side, my + ux * h * side)


def ang(p, q):
    return math.degrees(math.atan2(-(q[1] - p[1]), q[0] - p[0]))


def pose(P, t, arm=None, arm2=None, leg=None, leg2=None, sw=0, hw=0, hd=0,
         W1=None, W2=None, A1=None, A2=None, ab=1, ab2=None, lb=-1, lb2=None,
         ft=None, ft2=None, S=None, H=None, R1=None, R2=None):
    """算出一帧所有关节。
    arm=(大臂角, 小臂角)；leg=(大腿角, 小腿角, 脚角)。
    给了 W1/W2（手的位置）就用 ik 反算肘；给了 A1/A2（脚踝位置）就反算膝。
    sw/hw：正面图里肩、髋的半宽。"""
    J = {}
    J['P'] = P
    J['S'] = S if S else add(P, t, TL)
    J['H'] = H if H else add(J['S'], t + hd, HD)
    J['R1'] = R1 if R1 else (J['S'][0] - sw, J['S'][1])
    J['R2'] = R2 if R2 else (J['S'][0] + sw, J['S'][1])
    J['Q1'] = (P[0] - hw, P[1])
    J['Q2'] = (P[0] + hw, P[1])
    ab2 = ab if ab2 is None else ab2
    lb2 = lb if lb2 is None else lb2
    for n, a, W, b in (('1', arm, W1, ab), ('2', arm2, W2, ab2)):
        R = J['R' + n]
        if W is not None:
            E = ik(R, W, UL, FL, b)
            J['E' + n], J['W' + n] = E, W
        elif a is not None:
            E = add(R, a[0], UL)
            J['E' + n], J['W' + n] = E, add(E, a[1], FL)
    for n, l, A, b, f in (('1', leg, A1, lb, ft), ('2', leg2, A2, lb2, ft2)):
        Q = J['Q' + n]
        if A is not None:
            K = ik(Q, A, TH, SH, b)
            J['K' + n], J['A' + n] = K, A
            J['T' + n] = add(A, f if f is not None else 0, FT)
        elif l is not None:
            K = add(Q, l[0], TH)
            Aa = add(K, l[1], SH)
            J['K' + n], J['A' + n], J['T' + n] = K, Aa, add(Aa, l[2], FT)
    return {k: [round(v[0], 1), round(v[1], 1)] for k, v in J.items()}


# ---------- 常用器材（静止不动的灰色部分） ----------
def floor(y, x1=20, x2=180):
    return f'<path class="fl" d="M{x1} {y}H{x2}"/>'


def bench(x1, x2, y, fy):
    return (f'<rect class="gq" x="{x1}" y="{y}" width="{x2 - x1}" height="7" rx="3"/>'
            f'<path class="gq" d="M{x1 + 8} {y + 7}V{fy}M{x2 - 8} {y + 7}V{fy}"/>' + floor(fy + 1, x1 - 15, x2 + 40))


def gs(dd):  # 粗灰线：靠背、座椅、立柱
    return f'<path class="gs" d="{dd}"/>'


STAND = dict(P=(100, 68), t=90, leg=(-90, -90, 0))
G = {}

# =============== 胸 ===============
G['卧推'] = dict(tm='ecc', hi=['torso'], view='侧面',
    f=[pose((100, 90), 180, arm=(90, 90), leg=(-10, -100, 0)),
       pose((100, 90), 180, arm=(-55, 90), leg=(-10, -100, 0))],
    att=[dict(k='c', at='W1', r=8, cls='pl', dy=-3)],
    gear=bench(40, 122, 95, 126),
    cue=['肩胛骨往后夹、往下沉，上背贴紧凳面，臀部全程不离凳',
         '杠铃放到乳头线附近，下放时小臂始终垂直地面',
         '双脚踩实地面；推起时杠铃往肩膀上方回走，路线是一条斜线'],
    err='手肘张到和身体成 90°（俯视像个“T”字），肩膀前侧最容易伤。大臂和身体保持约 45°–70°')

G['上斜卧推'] = dict(tm='ecc', hi=['torso'], view='侧面',
    f=[pose((105, 95), 145, arm=(90, 90), leg=(-15, -100, 0)),
       pose((105, 95), 145, arm=(-70, 95), leg=(-15, -100, 0))],
    att=[dict(k='c', at='W1', r=8, cls='pl', dy=-3)],
    gear=gs('M112 104L66 72') + gs('M86 105H118') + gs('M102 105V133') + floor(134, 50, 160),
    cue=['凳子调到 30°–45°，再高就变成肩推了',
         '杠铃落在锁骨下方的上胸，下放时小臂垂直地面',
         '肩胛骨后夹下沉，大臂和身体约 45°–60°'],
    err='凳子调得太陡（超过 45°），主要练到的变成肩膀前侧，上胸反而吃不上力')

G['哑铃卧推'] = dict(tm='ecc', hi=['torso'], view='侧面',
    f=[pose((100, 90), 180, arm=(90, 90), leg=(-10, -100, 0)),
       pose((100, 90), 180, arm=(-70, 90), leg=(-10, -100, 0))],
    att=[dict(k='c', at='W1', r=5, cls='db')],
    gear=bench(40, 122, 95, 126),
    cue=['下放到哑铃在胸部两侧、大臂略低于凳面，胸口有拉伸感',
         '推起时两只哑铃往中间靠拢，但不要互相碰撞',
         '手腕保持直立，哑铃压在小臂正上方'],
    err='只做上半程、下放太浅。哑铃卧推的优势就是幅度比杠铃大，做浅了等于白选哑铃')

# 哑铃飞鸟：从脚这头看过去，肩膀是一条横线
fly_top = pose((100, 88), 90, S=(100, 88), H=(100, 88), sw=16, arm=(80, 80), arm2=(100, 100))
fly_bot = pose((100, 88), 90, S=(100, 88), H=(100, 88), sw=16, arm=(195, 170), arm2=(-15, 10))
for fr in (fly_top, fly_bot):
    for k in ('Q1', 'Q2', 'P'):
        fr.pop(k, None)
G['哑铃飞鸟'] = dict(tm='ecc', hi=['shl'], view='从脚这头看', front=True, headBack=True,
    f=[fly_top, fly_bot],
    att=[dict(k='c', at='W1', r=5, cls='db'), dict(k='c', at='W2', r=5, cls='db')],
    gear=f'<rect class="gq" x="88" y="93" width="24" height="7" rx="3"/>' + gs('M100 100V126') + floor(127, 40, 160),
    cue=['手肘始终保持微屈，像抱一棵大树，角度从头到尾不变',
         '往两侧打开到胸口有明显拉伸感、大臂和身体差不多平齐就停',
         '用胸部把手臂“合抱”回来，顶点两只哑铃不碰撞'],
    err='下放时手肘越弯越多，飞鸟变成了卧推；或者开得太低，肩关节被过度拉伸')

pu_t = pose((90, 100), 15, arm=(-90, -90), leg=(195, 195, -45))
_W = tuple(pu_t['W1'])
_T = tuple(pu_t['T1'])
# 下放时脚尖不动、手不动，身体整体放低
_P2 = (_T[0] + 51.4, _T[1] - 12.7)
pu_b = pose(_P2, 4, W1=_W, ab=1, leg=(184, 184, -45))
G['俯卧撑'] = dict(tm='ecc', hi=['torso'], view='侧面',
    f=[pu_t, pu_b],
    gear=floor(round(_W[1] + 3)),
    cue=['双手比肩略宽，手掌在肩膀正下方稍外',
         '从头到脚跟一条直线，收紧腹部和臀部',
         '下放到胸口离地一拳，手肘和身体约 45°'],
    err='塌腰或撅屁股，只有手臂在动、身体像被折起来，腰最先难受')

# =============== 三头 / 胸：双杠 ===============
dip_W = (100, 76)
_P = (100 - 38 * math.cos(math.radians(80)), 40 + 38 * math.sin(math.radians(80)))
dip_t = pose(_P, 80, W1=dip_W, ab=1, leg=(-100, -150, -90))
_S2 = (103, 64)
_P2 = (_S2[0] - 38 * math.cos(math.radians(70)), _S2[1] + 38 * math.sin(math.radians(70)))
dip_b = pose(_P2, 70, W1=dip_W, ab=1, leg=(-100, -150, -90))
G['双杠臂屈伸'] = dict(tm='ecc', hi=['uarm'], view='侧面',
    f=[dip_t, dip_b],
    gear=gs('M78 80H150') + gs('M88 80V138M140 80V138'),
    cue=['身体略向前倾，手肘朝正后方弯，不要往两边外翻',
         '下到大臂和地面差不多平行就停，再往下肩膀前侧压力陡增',
         '撑起时手臂伸直但不锁死，肩膀下沉、别耸肩'],
    err='下得过深、肩膀耸到耳朵边。肩关节前侧是双杠最常见的受伤部位')

# =============== 背 ===============
G['引体向上'] = dict(tm='con', hi=['torso'], view='侧面',
    f=[pose((100, 92), 90, S=(100, 52), H=(106, 42), W1=(100, 14), ab=1, leg=(-84, -100, 0)),
       pose((97, 62), 90, S=(99, 22), H=(105, 6), W1=(100, 14), ab=1, leg=(-84, -100, 0))],
    gear=gs('M55 14H150') + gs('M60 14V0M145 14V0'),
    cue=['正手握，握距比肩略宽，从手臂完全伸直的悬垂开始',
         '先沉肩（肩膀远离耳朵），再用手肘往下、往后拉，像把手肘塞进裤兜',
         '拉到下巴过杠，再用 1–2 秒控制着放到手臂伸直'],
    err='甩腿借力、只做半程（手臂不伸直就拉下一个）。宁可少做几个，也要每个都从伸直开始')

lp_s = pose((95, 95), 100, W1=None, arm=(95, 95), leg=(0, -90, 0))
_S = tuple(lp_s['S'])
lp_e = pose((95, 95), 104, W1=(_S[0] + 9, _S[1] + 3), ab=-1, leg=(0, -90, 0))
G['高位下拉'] = dict(tm='con', hi=['torso'], view='侧面',
    f=[lp_s, lp_e],
    att=[dict(k='l', p=(88, -6), at='W1', cls='cb'), dict(k='seg', at='W1', d=(-10, 0, 10, 0), cls='gb')],
    gear=gs('M70 101H112') + gs('M88 101V130') + gs('M112 88H134') + floor(131, 50, 160),
    cue=['握距比肩宽一拳，大腿被挡垫压紧，上身后仰约 10°–15°',
         '先沉肩，再把横杆拉到锁骨和上胸的位置',
         '回放时让手臂伸直、肩膀被拉起来，感受背阔肌被拉长'],
    err='把杆拉到脖子后面，或者上身大幅后仰，把下拉做成了借力的划船')

# 杠铃划船：髋往后坐，上身前倾约 40°
row_s = pose((80, 80), 40, arm=(-90, -90), A1=(100, 126), ft=0)
_S = row_s['S']
_mid = (80 + 0.7 * (_S[0] - 80), 80 + 0.7 * (_S[1] - 80))
row_e = pose((80, 80), 40, W1=(_mid[0] + 3, _mid[1] + 6), ab=1, A1=(100, 126), ft=0)
G['杠铃划船'] = dict(tm='con', hi=['torso'], view='侧面',
    f=[row_s, row_e],
    att=[dict(k='c', at='W1', r=8, cls='pl')],
    gear=floor(128, 50, 160),
    cue=['屈髋把上身压到和地面约 45° 或更低，背部挺直，膝盖微屈',
         '杠铃贴着大腿拉向肚脐上方，手肘往后上方走',
         '顶点挤一下肩胛骨，再控制放下，全程上身角度不变'],
    err='上身随着发力一起抬起来，划船变成了耸肩加半个硬拉')

sr_s = pose((80, 100), 82, arm=(0, 0), A1=(136, 106), ft=80)
sr_e = pose((80, 100), 92, W1=(96, 80), ab=1, A1=(136, 106), ft=80)
G['坐姿划船'] = dict(tm='con', hi=['torso'], view='侧面',
    f=[sr_s, sr_e],
    att=[dict(k='l', p=(170, 92), at='W1', cls='cb')],
    gear=gs('M58 106H96') + gs('M76 106V128') + gs('M141 94V122') + gs('M170 70V128') + floor(129, 40, 185),
    cue=['腰背挺直坐稳，膝盖微屈，不要锁死',
         '把手柄拉向肚脐，手肘贴着身体往后走，最后挤紧肩胛骨',
         '回放时手臂伸直、肩胛骨往前送，但上身不跟着前后大幅摆'],
    err='靠上身往后仰去拽，身体摆动的幅度比手臂还大')

_S = (108, 80)
_P = (_S[0] - 38 * math.cos(math.radians(32)), _S[1] + 38 * math.sin(math.radians(32)))
dl_s = pose(_P, 32, W1=(104, 115), ab=-1, A1=(100, 126), ft=0)
dl_e = pose((100, 67), 90, arm=(-92, -92), A1=(100, 126), ft=0)
G['硬拉'] = dict(tm='con', hi=['thigh', 'torso'], view='侧面',
    f=[dl_s, dl_e],
    att=[dict(k='c', at='W1', r=12, cls='pl', dx=1)],
    gear=floor(128, 50, 160),
    cue=['杠铃贴着小腿、在脚掌中间正上方，起始时肩膀略在杠铃前方',
         '吸气收紧腹部、背部挺直，用腿蹬地把杠铃拉起，杠铃全程贴身',
         '站直时髋部伸展到位就停，不要往后仰'],
    err='弓着背拉（尤其下背先塌下去）。这是硬拉受伤的头号原因，重量再轻也不行')

hy_s = pose((95, 70), 45, arm=(-75, 75), leg=(-135, -135, -45))
hy_e = pose((95, 70), -55, arm=(-175, -25), leg=(-135, -135, -45))
G['山羊挺身'] = dict(tm='ecc', hi=['torso', 'thigh'], view='侧面',
    f=[hy_s, hy_e],
    gear=gs('M92 78L104 66') + gs('M98 72L72 128') + '<circle class="gq" cx="48" cy="111" r="5"/>' + gs('M52 116L60 128') + floor(129, 30, 150),
    cue=['挡垫卡在髋骨下方，让髋部能自由弯曲',
         '下放时背部保持挺直，慢慢往下',
         '起身到身体和腿成一条直线就停'],
    err='起身超过直线、往后过度反弓，下背被挤压。终点是“一条直线”，不是“越高越好”')

# =============== 肩 ===============
G['肩推'] = dict(tm='con', hi=['uarm'], view='侧面',
    f=[pose(**STAND, W1=(109, 31), ab=1),
       pose(**STAND, arm=(90, 90))],
    att=[dict(k='c', at='W1', r=8, cls='pl', dy=-2)],
    gear=floor(130, 60, 150),
    cue=['起始时杠铃在锁骨上，小臂垂直，手肘略在杠铃前方',
         '收紧臀部和腹部，杠铃直线往上推，经过脸时头稍微往后让',
         '推到顶点时杠铃在头顶正上方，耳朵和手臂在一条线上'],
    err='腰往后大幅反弓借力，肩推变成了“站着的上斜卧推”，下背压力很大')

LR = dict(P=(100, 68), t=90, sw=14, hw=7, leg=(-90, -90, 180), leg2=(-90, -90, 0))
G['侧平举'] = dict(tm='con', hi=['uarm'], view='正面', front=True,
    f=[pose(**LR, arm=(-100, -98), arm2=(-80, -82)),
       pose(**LR, arm=(180, 192), arm2=(0, -12))],
    att=[dict(k='c', at='W1', r=4.5, cls='db'), dict(k='c', at='W2', r=4.5, cls='db')],
    gear=floor(130, 50, 150),
    cue=['手肘微屈，用手肘带着哑铃往两侧抬',
         '抬到和肩膀一样高就停，手腕不要高过手肘',
         '放下时控制住，不要靠身体晃动起势'],
    err='耸肩把哑铃“提”上去，斜方肌抢了活，肩膀中间的三角肌反而没练到')

fp_s = pose(**STAND, arm=(4, 0))
fp_e = pose(**STAND, W1=(106, 19), ab=-1)
G['面拉'] = dict(tm='con', hi=['uarm'], view='侧面',
    f=[fp_s, fp_e],
    att=[dict(k='l', p=(166, 22), at='W1', cls='cb')],
    gear=gs('M170 0V130') + floor(131, 60, 185),
    cue=['绳索固定点略高于眉毛，双手掌心相对握住绳子',
         '往脸的方向拉，同时把绳子两端往两边分开，手肘抬到和肩同高或更高',
         '结束时双手在耳朵两侧，像双臂“秀肌肉”的姿势'],
    err='手肘垂下去往下拉，面拉变成了划船，肩膀后侧和肩袖都没练到')

SH_ = dict(P=(100, 68), t=90, H=(100, 17), hw=7, leg=(-90, -90, 180), leg2=(-90, -90, 0))
G['耸肩'] = dict(tm='con', hi=['shl'], view='正面', front=True,
    f=[pose(**SH_, S=(100, 30), sw=15, arm=(-90, -90), arm2=(-90, -90)),
       pose(**SH_, S=(100, 23), sw=15, arm=(-90, -90), arm2=(-90, -90))],
    att=[dict(k='c', at='W1', r=4.5, cls='db'), dict(k='c', at='W2', r=4.5, cls='db')],
    gear=floor(130, 50, 150),
    cue=['双手自然垂在身体两侧，肩膀笔直地往上耸向耳朵',
         '顶点停 1 秒，再慢慢放到底',
         '手臂全程只当“挂钩”，不要弯手肘'],
    err='肩膀画圈转动。转肩不会多练到斜方肌，只会多磨肩关节')

# =============== 手臂 ===============
def curl(a):
    return pose(**STAND, arm=(-90, a))
G['杠铃弯举'] = dict(tm='con', hi=['uarm'], view='侧面',
    f=[curl(-88), curl(78)],
    att=[dict(k='c', at='W1', r=8, cls='pl')],
    gear=floor(130, 60, 150),
    cue=['大臂贴住身体两侧，手肘位置全程不动',
         '弯举到小臂接近竖直，顶点挤紧二头肌',
         '下放用 2 秒，放到手臂接近伸直再开始下一次'],
    err='身体前后晃、用腰把杠铃甩上去。重量越大越明显，二头反而练得越少')
G['哑铃弯举'] = dict(tm='con', hi=['uarm'], view='侧面',
    f=[curl(-88), curl(78)],
    att=[dict(k='c', at='W1', r=5, cls='db')],
    gear=floor(130, 60, 150),
    cue=['大臂贴住身体，手肘位置全程不动',
         '边往上弯边把掌心转向肩膀（手腕外旋），顶点挤紧二头肌',
         '下放用 2 秒，放到手臂接近伸直'],
    err='手肘往前跑，弯举变成了前平举，肩膀在替二头发力')
G['锤式弯举'] = dict(tm='con', hi=['uarm', 'farm'], view='侧面',
    f=[curl(-88), curl(78)],
    att=[dict(k='c', at='W1', r=5, cls='db')],
    gear=floor(130, 60, 150),
    cue=['掌心相对握哑铃（像拿锤子），全程不转手腕',
         '大臂贴住身体，只有小臂在动',
         '弯到小臂接近竖直，下放用 2 秒'],
    err='身体晃动借力、手肘往前跑。锤式练的是肱肌和前臂，靠甩就全浪费了')

tp_s = pose(**dict(STAND, t=84), arm=(-86, 48))
tp_e = pose(**dict(STAND, t=84), arm=(-86, -84))
G['绳索下压'] = dict(tm='con', hi=['uarm'], view='侧面',
    f=[tp_s, tp_e],
    att=[dict(k='l', p=(128, -8), at='W1', cls='cb')],
    gear=gs('M132 -12V130') + floor(131, 60, 160),
    cue=['上身稍微前倾，大臂贴紧身体，只有小臂在动',
         '往下压到手臂完全伸直，顶点挤一下三头肌',
         '回放到小臂和地面平行或略高，手肘别往前跑'],
    err='手肘离开身体、用肩膀和体重往下压，三头只练到一半')

G['窄距卧推'] = dict(tm='ecc', hi=['uarm'], view='侧面',
    f=[pose((100, 90), 180, arm=(90, 90), leg=(-10, -100, 0)),
       pose((100, 90), 180, arm=(-62, 96), leg=(-10, -100, 0))],
    att=[dict(k='c', at='W1', r=8, cls='pl', dy=-3)],
    gear=bench(40, 122, 95, 126),
    cue=['握距和肩差不多宽，不要更窄',
         '手肘贴近身体下放，杠铃落在胸骨下段',
         '推起时想着用三头肌把手臂“伸直”'],
    err='握距窄到两手挨在一起，手腕和手肘承受很大的扭力，三头也没多练到')

# =============== 腿 ===============
G['深蹲'] = dict(tm='ecc', hi=['thigh'], view='侧面',
    f=[pose((97, 68), 90, S=(100, 32), H=(104, 19), W1=(92, 36), ab=-1, A1=(92, 128), ft=0),
       pose((78, 101), 45, S=(103, 75), H=(112, 64), W1=(97, 78), ab=-1, A1=(92, 128), ft=0)],
    att=[dict(k='c', at='W1', r=8, cls='pl')],
    gear=floor(130, 50, 150),
    cue=['杠放在上背的肌肉上，不压脖子；深吸一口气、收紧腹部再往下蹲',
         '髋和膝一起弯，膝盖朝脚尖方向，超过脚尖没关系',
         '蹲到大腿至少和地面平行；整只脚踩实，杠铃始终在脚掌中间的正上方'],
    err='起身时屁股先抬、胸口还没起来，深蹲变成“弯腰抬”，压力全压到下背。起身时胸和臀一起上升')

bs_s = pose((97, 68), 92, arm=(-50, -20), A1=(92, 122), ft=0)
bs_e = pose((80, 98), 75, arm=(-30, -5), A1=(92, 122), ft=0)
G['腰带深蹲'] = dict(tm='ecc', hi=['thigh'], view='侧面',
    f=[bs_s, bs_e],
    att=[dict(k='l', p=None, at='P', to=(0, 26), cls='cb'), dict(k='c', at='P', r=8, cls='pl', dy=34)],
    gear=gs('M60 124H84M104 124H130') + gs('M130 124V50') + floor(140, 40, 160),
    cue=['腰带系在髋部，上身可以比杠铃深蹲更直',
         '蹲到大腿平行或更低，膝盖始终朝脚尖方向',
         '手扶把手只是为了平衡，不要用手往上拉'],
    err='下蹲时膝盖往里扣。重量全挂在髋上，膝盖内扣会被放大')

lg_s = pose((80, 100), 132, arm=(-60, -10), A1=(118, 62), ft=135)
lg_e = pose((80, 100), 132, arm=(-60, -10), A1=(100, 76), ft=135)
G['腿举'] = dict(tm='ecc', hi=['thigh'], view='侧面',
    f=[lg_s, lg_e],
    att=[dict(k='seg', at='A1', d=(-6, -14, 14, 6), cls='gb')],
    gear=gs('M86 108L52 78') + gs('M70 108H100') + gs('M86 108V132') + floor(133, 40, 160),
    cue=['下背和臀部全程贴紧靠背',
         '双脚踩在踏板中间、与肩同宽，下放到膝盖约 90°',
         '推起时腿不要完全锁死，膝盖留一点弯'],
    err='下放太深，骨盆卷起、屁股离开座椅，压力转到下背')

lu_s = pose((95, 70), 90, arm=(-90, -90), A1=(121, 126), ft=0, A2=(70, 121), lb2=-1, ft2=-60)
lu_e = pose((95, 96), 90, arm=(-90, -90), A1=(121, 126), ft=0, A2=(70, 121), lb2=-1, ft2=-60)
G['箭步蹲'] = dict(tm='ecc', hi=['thigh'], view='侧面',
    f=[lu_s, lu_e],
    att=[dict(k='c', at='W1', r=5, cls='db')],
    gear=floor(131, 40, 160),
    cue=['步幅够大，下蹲到前后膝盖都约 90°，后膝接近地面',
         '上身直立，重心压在前脚的整只脚掌上',
         '前膝朝脚尖方向，用前脚蹬地站起来'],
    err='步子太小，前膝远远冲过脚尖、脚跟离地，压力全跑到膝盖上')

le_s = pose((90, 95), 98, arm=(-100, -40), leg=(0, -90, 0))
le_e = pose((90, 95), 98, arm=(-100, -40), leg=(0, 4, 90))
G['腿屈伸'] = dict(tm='con', hi=['thigh'], view='侧面',
    f=[le_s, le_e],
    att=[dict(k='c', at='A1', r=5, cls='pad', dx=3, dy=-3)],
    gear=gs('M72 102H122') + gs('M76 102L70 52') + gs('M96 102V132') + floor(133, 40, 160),
    cue=['调好座椅，让膝盖对准机器的转轴',
         '把腿伸到完全伸直，顶点停 1 秒，挤紧大腿前侧',
         '下放用 2 秒，不要让配重片砸下来'],
    err='用甩的力量把腿踢上去，靠惯性完成，膝盖反复受冲击')

lc_s = pose((90, 88), 0, arm=(-70, -10), leg=(180, 180, -90))
lc_e = pose((90, 88), 0, arm=(-70, -10), leg=(180, 78, 170))
G['腿弯举'] = dict(tm='con', hi=['thigh'], view='侧面',
    f=[lc_s, lc_e],
    att=[dict(k='c', at='A1', r=5, cls='pad', dx=-2, dy=-6)],
    gear=f'<rect class="gq" x="62" y="93" width="84" height="7" rx="3"/>' + gs('M76 100V128M134 100V128') + floor(129, 20, 170),
    cue=['趴好后膝盖刚好在凳子边缘外，滚轴压在脚踝上方',
         '腹部和髋部贴紧凳面，弯到小腿接近竖直',
         '下放时控制住，回到腿接近伸直'],
    err='屁股翘起来借力，其实是腰在代偿，大腿后侧没练到')

rdl_s = pose((100, 68), 90, arm=(-90, -90), A1=(100, 126), ft=0)
rdl_e = pose((72, 74), 22, arm=(-90, -90), A1=(100, 126), ft=0)
G['罗马尼亚硬拉'] = dict(tm='ecc', hi=['thigh'], view='侧面',
    f=[rdl_s, rdl_e],
    att=[dict(k='c', at='W1', r=8, cls='pl')],
    gear=floor(128, 50, 160),
    cue=['膝盖微屈后就固定这个角度，动作从“屁股往后推”开始',
         '杠铃贴着大腿往下滑，背部始终挺直，感觉大腿后侧被拉紧',
         '下到小腿中段或拉伸感最强的位置，再夹臀把髋往前推回站直'],
    err='弯腰去够地面。下降靠的是屁股往后移，不是背往下弯')

_S = (60, 88)
def hipthrust(t):
    P = (_S[0] - 38 * math.cos(math.radians(t)), _S[1] + 38 * math.sin(math.radians(t)))
    plate = (P[0], P[1] - 9)
    return pose(P, t, S=_S, W1=(plate[0] - 3, plate[1] - 2), ab=1, A1=(125, 126), lb=-1, ft=0)
G['臀推'] = dict(tm='con', hi=['thigh'], view='侧面',
    f=[hipthrust(140), hipthrust(176)],
    att=[dict(k='c', at='P', r=8, cls='pl', dy=-9)],
    gear=f'<rect class="gq" x="18" y="92" width="42" height="7" rx="3"/>' + gs('M28 99V128M50 99V128') + floor(129, 10, 160),
    cue=['上背（肩胛骨下沿）靠在凳边，双脚踩地、与肩同宽',
         '顶点时小腿垂直地面，躯干和大腿成一条直线，用力夹臀停 1 秒',
         '下巴微收，视线跟着身体走，下放到臀部接近地面'],
    err='顶点挺腰、肋骨往外翻，用下背反弓代替了臀部发力')

def abd(k1, k2, a1, a2):
    J = pose((100, 92), 90, sw=14, hw=10, arm=(-100, -75), arm2=(-80, -105), A1=a1, A2=a2)
    J['K1'], J['K2'] = list(k1), list(k2)
    J['T1'] = [a1[0] - 7, a1[1]]
    J['T2'] = [a2[0] + 7, a2[1]]
    return J
G['髋外展'] = dict(tm='con', hi=['thigh'], view='正面', front=True,
    f=[abd((94, 102), (106, 102), (94, 127), (106, 127)),
       abd((72, 99), (128, 99), (77, 126), (123, 126))],
    att=[dict(k='c', at='K1', r=5, cls='pad', dx=-7), dict(k='c', at='K2', r=5, cls='pad', dx=7)],
    gear=f'<rect class="gq" x="78" y="96" width="44" height="7" rx="3"/>' + gs('M100 103V128') + floor(129, 40, 160),
    cue=['背靠紧靠背，挡垫贴在膝盖外侧',
         '用臀部外侧把腿往外推开，推到最大幅度停 1 秒',
         '回收时慢慢控制，配重片不要撞在一起'],
    err='身体前后晃动借力，或者回收太快、只做半程')

def raise_(heel_up):
    T = (110, 110)
    fa = -55 if heel_up else 25
    A = (T[0] - FT * math.cos(math.radians(fa)), T[1] + FT * math.sin(math.radians(fa)))
    P = (A[0], A[1] - 60)
    return pose(P, 90, arm=(-90, -90), leg=(-90, -90, fa))
G['提踵'] = dict(tm='con', hi=['shin'], view='侧面',
    f=[raise_(False), raise_(True)],
    gear=f'<rect class="gq" x="104" y="112" width="40" height="18" rx="3"/>' + floor(131, 60, 170),
    cue=['前脚掌踩在台阶边缘，脚跟悬空',
         '脚跟先充分下放到小腿后侧有拉伸感，再踮到最高停 1 秒',
         '膝盖伸直但不锁死，全程慢速，不要弹'],
    err='上下弹得飞快、幅度只有一半，小腿几乎没练到')

# =============== 核心 ===============
cr_s = pose((100, 120), 180, arm=(150, 0), leg=(60, -65, 0))
cr_e = pose((100, 120), 152, arm=(122, -28), leg=(60, -65, 0))
G['卷腹'] = dict(tm='con', hi=['torso'], view='侧面',
    f=[cr_s, cr_e],
    gear=floor(125, 30, 160),
    cue=['下背贴住地面，下巴和胸口之间留一个拳头的距离',
         '用腹部把肩胛骨卷离地面，想象肋骨往骨盆方向靠',
         '顶点停 1 秒再慢慢放下，肩膀不完全着地就开始下一次'],
    err='双手抱头往前拽脖子，脖子酸了，腹部还没感觉')

hl_s = pose((100, 90), 90, S=(100, 52), H=(106, 42), W1=(100, 14), ab=1, leg=(-90, -90, -20))
hl_e = pose((100, 90), 96, W1=(100, 14), ab=1, leg=(2, 2, 70))
G['悬垂举腿'] = dict(tm='con', hi=['torso'], view='侧面',
    f=[hl_s, hl_e],
    gear=gs('M55 14H150') + gs('M60 14V0M145 14V0'),
    cue=['先沉肩、收紧腹部，身体不要晃',
         '用腹部把腿抬到至少和地面平行，进阶可以抬到脚碰杠',
         '腿慢慢放下，落下时身体别跟着荡'],
    err='靠身体前后荡腿，每一次都是惯性在做功，腹部没练到')

pl = pose((87.6, 115.6), 10, W1=(145, 127), ab=-1, leg=(190, 190, -35))
pl['E1'] = [125, 127]
pl['S'] = [125, 109]
pl['R1'] = pl['R2'] = [125, 109]
pl['H'] = [137, 106]
G['平板支撑'] = dict(tm='hold', hi=['torso'], view='侧面',
    f=[pl, pl],
    gear=floor(132, 15, 170),
    cue=['手肘在肩膀正下方，小臂平放在地上',
         '收紧腹部和臀部，从头到脚跟成一条直线',
         '正常呼吸，不要憋气'],
    err='塌腰（腰往下沉）或者屁股撅得太高。前者伤下背，后者等于在偷懒')

# =============== 有氧 ===============
def run(fw):
    a = dict(P=(100, 70), t=84)
    f1, f2 = ((-60, -110, 0), (-125, -175, -100)) if fw else ((-125, -175, -100), (-60, -110, 0))
    a1, a2 = ((-55, 40), (-130, -60)) if fw else ((-130, -60), (-55, 40))
    return pose(**a, leg=f1, leg2=f2, arm=a2, arm2=a1)
G['跑步'] = dict(tm='cyc', dur=1.0, hi=[], view='侧面',
    f=[run(True), run(False)],
    gear=floor(133, 40, 170),
    cue=['落地时脚落在身体正下方附近，不要把脚远远甩到前面',
         '步子小一点、频率快一点（大约每分钟 170–180 步），比大步跨更护膝',
         '上身微微前倾，手臂前后摆，不要横着甩过身体'],
    err='跨大步、脚跟重重砸地（“刹车式落地”），每一步的冲击都由膝盖接住')

def cyc(deg):
    C, r = (112, 112), 12
    p1 = (C[0] + r * math.cos(math.radians(deg)), C[1] - r * math.sin(math.radians(deg)))
    p2 = (C[0] - r * math.cos(math.radians(deg)), C[1] + r * math.sin(math.radians(deg)))
    return pose((92, 66), 58, W1=(136, 62), ab=-1, A1=p1, ft=-10, A2=p2, lb2=-1, ft2=-10)
G['骑行'] = dict(tm='cyc', dur=1.2, hi=['thigh'], view='侧面',
    f=[cyc(a) for a in (90, 0, -90, 180)],
    gear=('<circle class="wh" cx="60" cy="116" r="17"/><circle class="wh" cx="160" cy="116" r="17"/>'
          '<circle class="wh" cx="112" cy="112" r="4"/>' + gs('M60 116L92 70L112 112L160 116L140 62M92 70L140 70') +
          gs('M84 68H100') + floor(134, 30, 190)),
    cue=['坐垫高度：踩到最低点时膝盖还有一点弯（约 25°–35°）',
         '前脚掌踩在踏板上，整条腿往下踩、往后带',
         '上身放松、手臂不锁死，膝盖和脚尖方向一致、不往里扣'],
    err='坐垫太低，膝盖一直大角度弯着蹬，骑久了膝盖前侧疼')

def jump(up):
    dy = -7 if up else 0
    A = (100, 128 + dy)
    return pose((100, 69 + dy), 90, arm=(-110, -45), A1=A, ft=-25 if up else -5)
jr_s, jr_e = jump(False), jump(True)
G['跳绳'] = dict(tm='cyc', dur=0.7, hi=['shin'], view='侧面',
    f=[jr_s, jr_e],
    att=[dict(k='rope')],
    gear=floor(132, 50, 150),
    cue=['只跳离地面 2–3 厘米，用前脚掌轻轻落地',
         '靠手腕转绳，大臂贴着身体，不要用整条手臂抡',
         '膝盖保持微屈来缓冲，落地越轻越好'],
    err='跳得太高、脚跟砸地。跳不了多久，小腿和膝盖就先受不了')

def swim(a):
    J = pose((80, 80), 0, arm=(0, 0) if a else (-100, -160), arm2=(-100, -160) if a else (0, 0),
             leg=(176, 184, 180), leg2=(186, 178, 180), hd=-8)
    if not a:
        J['K1'], J['K2'] = J['K2'], J['K1']
        J['A1'], J['A2'] = J['A2'], J['A1']
        J['T1'], J['T2'] = J['T2'], J['T1']
    return J
G['游泳'] = dict(tm='cyc', dur=1.6, hi=[], view='侧面',
    f=[swim(True), swim(False)],
    gear='<path class="wt" d="M10 74Q25 70 40 74T70 74T100 74T130 74T160 74T190 74"/>',
    cue=['身体平躺在水面，头自然放低、眼睛看池底',
         '手入水后先往前伸展，再屈肘往后推水，一直推到大腿旁边',
         '打腿从髋部发力，膝盖微屈、脚踝放松；转头换气，不要抬头'],
    err='抬头换气，身体跟着下沉变成斜的，阻力一下子变大')


def jump_rope(fr, up):
    W = fr['W1']
    lo = 128 + (16 if not up else -4)
    if up:
        return f"M{W[0]} {W[1]}C{W[0] - 30} {W[1] - 40} {W[0] - 30} {W[1] - 95} {W[0] - 8} {W[1] - 70}"
    return f"M{W[0]} {W[1]}C{W[0] - 10} {lo} {W[0] - 18} {lo} {W[0] - 40} {W[1] + 6}"


def bbox(g):
    xs, ys = [], []
    for fr in g['f']:
        for k, v in fr.items():
            xs.append(v[0]); ys.append(v[1])
    m = re.findall(r'-?\d+(?:\.\d+)?', ''.join(re.findall(r'[MLHVQTC][^MLHVQTCz"]*', g.get('gear', ''))))
    return min(xs), min(ys), max(xs), max(ys)


def build():
    out = {}
    for name, g in G.items():
        g = dict(g)
        for fr in g['f']:
            for k in list(fr):
                if fr[k] is None:
                    del fr[k]
        att = []
        for a in g.get('att', []):
            a = dict(a)
            if a['k'] == 'rope':
                a = dict(k='path', cls='rp', d=[jump_rope(g['f'][0], False), jump_rope(g['f'][1], True)])
            if a.get('to') is not None:
                a['d'] = [f"M{fr[a['at']][0]} {fr[a['at']][1]}L{fr[a['at']][0] + a['to'][0]} {fr[a['at']][1] + a['to'][1]}" for fr in g['f']]
                a = dict(k='path', cls=a['cls'], d=a['d'])
            att.append(a)
        g['att'] = att
        x1, y1, x2, y2 = bbox(g)
        pad = 18
        w, h = x2 - x1 + 2 * pad, y2 - y1 + 2 * pad
        side = max(w, h * 1.25)
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        g['vb'] = f"{round(cx - side / 2)} {round(cy - side / 2.5)} {round(side)} {round(side / 1.25)}"
        out[name] = g
    return out


if __name__ == '__main__':
    root = pathlib.Path(__file__).resolve().parent.parent
    html = root / 'www' / 'index.html'
    s = html.read_text(encoding='utf8')
    data = json.dumps(build(), ensure_ascii=False, separators=(',', ':'))
    block = '/*GUIDE-DATA-START*/const GUIDE=' + data + ';/*GUIDE-DATA-END*/'
    s2, n = re.subn(r'/\*GUIDE-DATA-START\*/.*?/\*GUIDE-DATA-END\*/', lambda m: block, s, flags=re.S)
    assert n == 1, '没找到 GUIDE-DATA 标记'
    html.write_text(s2, encoding='utf8')
    print(f'写入 {len(G)} 个动作，数据 {len(data) // 1024} KB')
