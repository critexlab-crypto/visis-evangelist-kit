# -*- coding: utf-8 -*-
"""フック：最初の2秒で指を止める。案を3つ出させ、見る担当が一番強い物を選び、プログラムが入れ替える。
最初の画面には、大きな見出し（head）を最初のコマから出す（音を消して見ている人にも届く）"""
import re
from split import norm

# 型と「弱い」の根拠：実際に出した動画で、最初に離れなかった人の割合
#   高い：言い直し、逆（表面だけの話、など）、一番（負担が一番大きいのは落とす瞬間）、数字（1兆個、0.02ミリ）
#   低い：〜かもしれません／〜だけではありません／2種類あります／読み分けられます
KIND = {"逆": "みんなが信じている事と、反対の事を言い切る（例：汗は、汚れじゃありません）",
        "言い直し": "いつも使っている物やしている事を、「え？」と思う言葉で言い直す（例：化粧は、肌に載せる異物です）",
        "一番": "一番の時や所を、意外な答えで言い切る（例：肌の負担が一番大きいのは、落とす瞬間です）",
        "数字": "記事にある、驚く数字を最初に出す。何の数字かを、同じ1文の中で言う（例：顔に菌が、1兆個いるんです）",
        "やりがち": "今日もやっている事を当てて、止める（例：汗を洗顔料で落としてませんか？）"}
WEAK = "について|とは(何|なに)|とは[。]?$|の話(です|を|しま)|紹介|解説|かもしれません|だけでは(ありません|ない)|種類(が)?あり|分けて|とは限りません|(大切|大事|重要)です|こんにちは|みなさん|皆さん"
NOT = "(1|一|ひと)つ目|まず|だから|つまり|なお|実は、?今日"


def weak(t, title, kind=""):
    """最初の1文が、指を止める形か"""
    bad = []
    if not 5 <= len(norm(t)) <= 20:
        bad.append(f"フックの案が長い（{len(norm(t))}字。20字まで）: 「{t}」")
    ask = re.search("[？?]|か[。]?$", t) and not (kind in ("", "やりがち") and re.search("て(い)?(ません|ない)", t))   # 問いかけは「〜してませんか？」と当てる物だけ
    if ask or re.search(WEAK, t):
        bad.append(f"フックの案が弱い: 「{t}」。「はい」や「いいえ」で終わる問いかけ、あいまいな言い方、説明の始まりでは指が止まらない。{KIND.get(kind, '')}")
    if re.match(NOT, t):
        bad.append(f"フックの案が、説明から始まっている: 「{t}」")
    if not [w for w in re.findall(r"[一-龥]{1,}|[ァ-ヴー]{3,}|[A-Za-z]{3,}", title) if w != "PR" and w in t]:
        bad.append(f"フックの案だけでは、何の話か分からない（題名と同じ言葉を1つ入れる）: 「{t}」")
    return bad


def check(c):
    """案3つの形。どれが選ばれても、そのまま使えるようにしておく"""
    h, bad = c.get("hooks") or [], []
    if len(h) != 3 or len({x.get("型") for x in h}) != 3 or any(x.get("型") not in KIND for x in h):
        return [f"hooks に、違う型の案を3つ書く。型は {'、'.join(KIND)} から選ぶ"]
    for x in h:
        t, head = x.get("text", ""), x.get("head") or []
        bad += weak(t, c.get("title", ""), x["型"])
        if not 1 <= len(head) <= 2 or any(not 1 <= len(r) <= 8 for r in head):
            bad.append(f"head は、画面に大きく出す見出し。1行8字まで、2行まで: {head}")
        if not x.get("from"):
            bad.append(f"フックの案に、元の文（from）が無い: 「{t}」")
    return bad


def rows(t):
    """文から見出しを作る。「前半、後半」なら2行に。違えば、言葉のまとまり2つ（字の大きさは、長さに合わせて自動で変わる）"""
    import split
    p = t.strip("。？！").split("、")
    return p if len(p) == 2 and all(p) else ["".join(x) for x in split.chunks(t)][:2]


def put(c, n=None):
    """選ばれた案を、最初の文と見出しに入れる。n が無ければ、今入っている案（無ければ1つ目）"""
    h = c["hooks"]
    n = n or next((i for i, x in enumerate(h, 1) if x["text"] == c["lines"][0]["text"]), 1)
    x = h[n - 1]
    c["lines"][0].update({"text": x["text"], "from": x["from"]}); c["head"] = x["head"]
    return n
