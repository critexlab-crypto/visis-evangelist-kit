# -*- coding: utf-8 -*-
"""最初から最後まで通す試験。声と絵は試験用。声の聞き取り（8と9）だけは、時刻合わせの道具が要るので、ここでは見ない。"""
import glob, json, os, re, shutil, subprocess, sys, tempfile, time
import numpy as np
from PIL import Image
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = tempfile.mkdtemp(); os.environ.update(VISIS_KIT_URL="", VISIS_WORK=T, VISIS_SHELF_DIR=T + "/shelf0", VISIS_SETTINGS=T + "/s.json", VISIS_CAST=T + "/cast", VISIS_TTS=f"{sys.executable} {K}/tests/tts_stub.py --voice {{voice}} --in {{text}} --out {{out}}")
sys.path.insert(0, K)
import align, post, review, run, settings
import datetime as D
ng = []
def ok(name, c):
    print(("[OK] " if c else "[NG] ") + name); c or ng.append(name)
real = run.Job.tool
def tool(self, f, *a):
    if f != "check_voice_subs.py":
        return real(self, f, *a)
run.Job.tool = tool
align.build.__defaults__ = (lambda v, t: json.load(open(os.path.dirname(v) + "/times.json")),)
class Jx(run.Job):
    def article(self):
        open(self.p("article.txt"), "w").write("元の記事の文です。成分は多い順に書きます。" + "".join(f"歌の文その{i}です。" for i in range(12)))
def J(d): return Jx(d)
def st(d): return json.load(open(d + "/state.json"))
def name(d): return run.STAGES[st(d)["at"]] if st(d)["at"] < len(run.STAGES) else "終わり"
def answer(d, kind, **ch):
    q = json.load(open(f"{d}/ask_{kind}.json")); r = {i: "合格" for i in q["項目"]}; r.update(ch.get("r", {}))
    each = {n: {"絵だけ見ると": "手が動く所", "文の意味": "同じ", "同じ": "いいえ" if n in ch.get("no", {}) else "はい"} for n in q["答え方"].get("場面ごと", {})}
    sl = review.verses(kind, d).get(ch.get("best", "2")) or list(review.verses(kind, d).values() or [[]])[-1]
    one = {str(i): {"行": x, "何が": x[:3], "記事の文": "元の記事の文です。", "記事の意味": "a", "行の意味": "b", "同じ": "はい", "強さ": "同じ", "日本語": "ふつう", **ch.get("one", {}).get(i, {})} for i, x in enumerate(sl, 1)}
    wd = {n: {"文": x, "何が": "無い" if n in ch.get("who_", ()) else x[:3], "例え": ch.get("like", {}).get(n, "-"), "前から": "切れている" if n in ch.get("cut", ()) else "だから", "通じる": "いいえ" if n in ch.get("lost", ()) else "はい"} for n, x in review.words(kind, d).items()}
    json.dump({"印": q["印"], "1文ずつ": wd, "直し": ch.get("fix", []), "1行ずつ": one, "記事の一番言いたい事": {"先に": "a", "記事の文": ch.get("top", "成分は多い順に書きます。")}, "歌の言いたい事": {"1文で": "成分表", "記事と同じ": ch.get("same", "はい"), "1つの話": ch.get("story", "はい"), "わけ": ch.get("why", "頬が乾くのは、膜が減るから")}, "見た担当": ch.get("who", "確かめる担当"), "一番良い案": ch.get("best", "2"), "結果": r, "場面ごと": each, "場面の直し": ch.get("no", {}), "わけ": "", "場面の顔": {n: ch.get("face", {}).get(n, []) for n in q["答え方"].get("場面の顔", {})}, "要約": {"A": "成分表の話", "B": "成分表の見方"}}, open(f"{d}/review_{kind}.json", "w"), ensure_ascii=False)
def seen(d, no=(), who="場面を見る担当"):
    """歌の場面を、絵の前に見比べる答え"""
    q = json.load(open(d + "/ask_scenes.json")); json.dump({"印": q["印"], "見た担当": who, "1行ずつ": {k: {"行の物": "成分表", "行の出来事": "裏にある", "絵の物": "丸い玉" if int(k) in no else "成分表", "絵の出来事": "置いてある" if int(k) in no else "裏にある", "同じ": "いいえ" if int(k) in no else "はい", "直し": "裏を見る手"} for k in q["答え方"]["1行ずつ"]}}, open(d + "/review_scenes.json", "w"), ensure_ascii=False)
HK = lambda t: [{"型": "やりがち", "text": t, "head": ["成分表は", "見ないと損"], "from": "元の記事の文です。"}, {"型": "逆", "text": "成分表は、飾りじゃありません。", "head": ["成分表は", "飾りじゃない"], "from": "元の記事の文です。"}, {"型": "山場", "text": "成分表で一番多いのは、水なんです。", "head": ["一番多い", "のは水"], "from": "元の記事の文です。"}]
L = [("化粧品の裏の成分表、見てませんか？", dict(type="show", cut="手元", do="棚の白い容器を1本、手が取っている")), ("実は、多い順に並んでいるんです。", dict(type="show", cut="しくみ", do="丸い粒が、2列に並んだ膜の断面。間に水がある", board=["前の方＝多い", "後ろ＝少ない"])),
     ("だから、最初の方だけ見ます。", dict(type="narrator", place="明るい部屋", shot="顔の寄り")), ("今夜、1本だけ見てください。", dict(type="show", cut="手元", do="手の甲に、指で化粧水をのばしている"))]
def script(d, lines=L, **k):
    json.dump({"goal": "成分表を見られる", "example": "化粧水", "hooks": k.get("hooks", HK(lines[0][0])), "lines": [{"text": t, "from": "元の記事の文です。", **({"scene": s} if s else {})} for t, s in lines], "title": k.get("title", "PR 化粧品の成分表"), "caption": "成分表の見方です。"}, open(d + "/script.json", "w"), ensure_ascii=False)
def clips(d, sec=None):
    for i, s in enumerate(json.load(open(d + "/scenes.json"))):
        n = sec or s["end"] - s["start"] + .5
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"gradients=s=720x1280:type={['radial', 'linear', 'circular'][i % 3]}:nb_colors=4:seed={11 + i * 7}:speed=0.02:d={n:.2f}:r=30", "-pix_fmt", "yuv420p", f"{d}/clips/{i + 1:02d}.mp4"], check=True)
        Image.new("RGB", (720, 1280), (200, 180 + i, 170)).save(f"{d}/stills/{i + 1:02d}.png")
e = run.new("song", "x"); json.dump({"lines": [{"text": str(i), **({"scene": {"type": "sing"}} if i == 0 else {})} for i in range(8)]}, open(e + "/script.json", "w"))
z = J(e).scenes([i * 3.5 for i in range(8)], 28, run.CLIP_MAX); o = [y for x in run.prompts.orders("song", z, {"character": "女性"}) for y in x]
ok(f"長い場面は自動で分ける {[round(s['end'] - s['start'], 1) for s in z]}", all(s["end"] - s["start"] <= 8 for s in z) and all(a["end"] == b["start"] for a, b in zip(z, z[1:])) and z[-1]["end"] == 28 and len({y["still"] for y in o[:3]}) == 3)
import split; sys.path.insert(0, K + "/checks"); import v4_breaks, v11_glyph
import board, photo, numpy as np, cv2
_s3 = lambda c: [{"text": "あ" * i, "scene": {"type": "show", "cut": x, "place": f"庭{i}", "do": f"汗のつぶが肌の上に{i}つ並んで光っている"}} for i, x in enumerate(c, 1)]
ok("最後の今日やる事は、体の中の絵にしない", any("今日やる事なので" in b for b in run.prompts.look("blog", _s3(["手元", "しくみ"]))) and not any("今日やる事なので" in b for b in run.prompts.look("blog", _s3(["しくみ", "手元"]))))
ok("しくみの絵は、続けて2つまで", any("3つ続いて" in b for b in run.prompts.look("blog", _s3(["しくみ"] * 3))) and not any("3つ続いて" in b for b in run.prompts.look("blog", _s3(["しくみ", "しくみ", "手元", "しくみ"]))))
_b = run.prompts.order("blog", 0, {"type": "show", "cut": "手元", "do": "腕をシャワーで流している手", "start": 0, "end": 3}, {"character": "女性", "back": "夕方の居間"})["still"]; ok("手元の絵の場所は、設定の部屋でなく、その動きをする所", "背景：その動きを、ふだんする所" in _b and "背景：夕方の居間" not in _b)
_lk = lambda do: run.prompts.look("blog", [{"text": "血糖の波は変わります。", "scene": {"type": "show", "cut": "しくみ", "do": do}}])
ok("しくみに、線のグラフは描かせない", _lk("血糖が急に高く上がる線と、緩やかに上がる線の2つを並べる") and not _lk("血管の中を赤い粒が流れ、白い糖の粒が壁にくっついている"))
ok("見出しは、顔が無ければ上", board.spot(490, None) == (300, 1)); y, k = board.spot(490, board.face([20, 40])); ok(f"顔にかかる見出しは、顔とテロップの間に置く {y:.0f} {k:.2f}", y > 40 * 19.2 and y + 490 * k <= 1251); ok("顔が大きすぎて置けない時は、作り直し", board.spot(490, board.face([12, 62])) is None)
im = cv2.GaussianBlur(np.random.default_rng(1).integers(0, 255, (1920, 1080, 3), np.uint8), (0, 0), 12); im = cv2.normalize(im, None, 0, 255, cv2.NORM_MINMAX); fr = cv2.GaussianBlur(im, (0, 0), 60); fr[480:, 135:945] = cv2.resize(im, (810, 1440))
ok("ふつうの絵は通す", not photo.framed(im)); ok("縮めて枠に貼った動く絵を見つける", photo.framed(fr))
for t, want in [("その化粧水の成分表、見た事ありますか？", 0), ("VISISのNo.0は、1%の話です。「髙橋」さん", 0), ("邵ｺ阮呻ｽ檎ｸｺ縺ｯ化粧水", 1), ("化粧\ufffd水", 1), ("今日は\U0001f9f4の話", 1), ("成分???見て", 1)]:
    r = v11_glyph.check([t]); ok(f"文字化け {'止める' if want else '通す'} {t.encode('unicode_escape').decode()[:20]}", bool(r) == bool(want))
for t in ["運動は、良いことじゃありません。", "土台は、1型コラーゲンなんです。", "汗は、足すものじゃありません。", "非イオンだから優しい、とは限りません。", "配合量が1%以下の成分は、順番がばらばらです。", "つい、放っておいていませんか？"]:
    c = split.chunks(t); ok("分け方とチェックが合う " + "/".join("".join(x) for x in c), not v4_breaks.check([t], [{"text": "".join(x)} for x in c]) and not any("".join(x).startswith("%") for x in c))
def back(at, f, want, nm):
    e = run.new("blog", "x"); j = J(e); j.s["at"] = run.STAGES.index(at); script(e); open(e + "/voice.wav", "w").write("x"); j.s["ok"]["声"] = {"voice.wav": "x"}
    def bad(self=None): raise run.Bad("わざとだめ")
    setattr(j, "st_" + at, bad); j.now = lambda n: ""; j.s["script"] = run.sha(e + "/script.json"); r = j.go()
    ok(nm, r == 1 and name(e) == want and (os.path.exists(e + "/voice.wav") == (want == "動く絵")) and os.path.exists(e + "/task_naosu.txt"))
back("チェック1", 0, "台本のチェック", "チェック1がだめなら、台本を見る所へ戻る"); back("チェック3", 0, "動く絵", "チェック3がだめなら、動く絵へ戻る")
def rule(at, text, want, nm, fixed=True):
    j = J(run.new("blog", "x")); j.s["at"] = run.STAGES.index(at); j.s["fix"] = {at: ["前"]} if fixed else {}
    try: j.ruling(text); r = "進む"
    except run.Bad: r = "止まる"
    ok(f"{nm} → {r}", r == want)
rule("チェック1", "[不合格] 8 声との時刻\n  × ずれ", "進む", "時刻の細かいずれ、1回直した後"); rule("チェック1", "[不合格] 8 声との時刻", "止まる", "時刻のずれ、まだ直していない", False)
rule("チェック1", "[不合格] 3 薬機法\n[不合格] 8 声との時刻", "止まる", "薬機法は直した後でも"); rule("チェック3", "[不合格] 23 PRの透かし", "止まる", "PRは直した後でも"); rule("チェック3", "[不合格] 20 終わりのカード", "止まる", "QRは直した後でも")
rule("チェック3", "[不合格] 14 チカチカ", "進む", "チカチカ、直した後"); rule("薬機法と中身", "効き目: だめ x", "止まる", "効き目の言い過ぎは直した後でも"); rule("薬機法と中身", "つながり: だめ x", "進む", "つながり、直した後"); rule("台本のチェック", "使えない言葉「治る」", "止まる", "使えない言葉は直した後でも")
rule("チェック2", "作った担当が自分で見ている", "止まる", "作った担当が自分で見たら"); rule("チェック2", "商品の場面だけ、商品の形と色と字が写真と同じ: だめ", "止まる", "商品の形の違いは")
import voice, v6_heard as _h; _L = ["層の重なりが、大切です", "だから、肌を乾燥に導くんです", "脂質の層は、油分の層です", "敏感肌の人は、もう10%下げて読みます"]; _P = [_h.want(x) for x in _L]
_hr, _pp, _pp2 = _h.hear, ["成分は、量の多い順に書いてあります。", "三つ目は、自分の肌に合うかです。"], {0: ["x"], 1: ["x"]}
_h.hear = lambda au: [_h.want(_pp[0])] if len(au) < 40000 else [_h.want("明日の天気は晴れでしょう")]; ok("「違う」と出た文は、その文だけ聞き直す。正しければ外し、違えば残す", list(_h.again(np.zeros(16000 * 9, "f4"), _pp, _pp2, [(0, 2), (3, 8)])) == [1]); _h.hear = _hr
_v = lambda t, k: any(not _h.odd([w], [_h.want(k)]) for w in _h.ways(t))
ok("読みの辞書の間違いで、正しい声を止めない", _v("油が多い分、乳化の役目に加えて、形を保つ成分も入ります。", "あぶらがおおいぶん、にゅうかのやくめにくわえて、かたちをたもつせいぶんもはいります。") and _v("長く置く物ではない、という前提で見てください。", "ながくおくものではない、とゆうぜんていでみてください。"))
ok("辞書が2つでも、本当の読み間違いは止まる", not _v("油が多い分、乳化の役目に加えて、形を保つ成分も入ります。", "あぶらがおおいぶん、ちちかのやくめにくわえて、かたちをたもつせいぶんもはいります。") and not _v("皮膚の表面の、薄い膜です。", "かわふのひょうめんの、うすいまくです。"))
_aki = lambda t: any(not _h.odd([w], [_h.want(t.replace("章", "あきら"))]) for w in _h.ways(t))
ok("「章」を人の名前「あきら」と読んだ声は止まり、「しょう」は通る", not _aki("章にせず") and not _aki("三つとも章にせず、場所で分けます。") and _v("章にせず", "しょうにせず") and _v("三つとも章にせず、場所で分けます。", "みっつともしょうにせず、ばしょでわけます。"))
_s5 = "疾患は一つずつ章にせず、仕組みで分ける。"; _k5 = voice.all_kana(_s5)
ok("正しく「しょう」と読んだ声を、録り直しで「あきら」にしない " + _k5, "ショー" in _k5 and not _aki(_s5) and not _h.odd([_h.want(_s5)], [_h.want("しっかんわひとつずつしょうにせず、しくみでわける")]) and voice.reading("学と剛") == "がくとごう")
ok("「低刺激」は、言葉の説明なら通り、効き目として言えば止まる", not run.v7_words.check(["低刺激は、昔よりマイルドなだけです。", "「低刺激」と書いてあります。"]) and all(run.v7_words.check([x]) for x in ("低刺激で安心です。", "低刺激の化粧水です。", "無刺激です。")))
ok("人の名前の読みもある1字の漢字だけ、声にはかなで渡す", voice.reading("一つの章にせず、力を抜く。角質層は、99%です。") == "一つのしょうにせず、ちからを抜く。角質層は、99%です。" and voice.reading("肌と水と油の、2人の膜") == "肌と水と油の、2人の膜")
import review as _rv, tempfile as _tf
_ud = _tf.mkdtemp(); json.dump({"lines": [{"text": "あ", "scene": {"type": "show", "cut": "手元", "do": "棚の白い容器を1本、手が取っている"}}, {"text": "い", "scene": {"type": "show", "cut": "しくみ"}}]}, open(_ud + "/script.json", "w"), ensure_ascii=False)
_wj = run.Job.__new__(run.Job); _wj.p = lambda *a: os.path.join(_ud, *a); _wj.why("声", "理由A"); _wj.why("台本のチェック", "理由B")
ok("だめだった理由を、出た文のまま残す", open(_ud + "/why.txt", encoding="utf-8").read() == "【声】理由A\n【台本のチェック】理由B\n")
ok("小数点の数字と年は、かなで渡す", voice.reading("角質層は、0.02ミリです。") == "角質層は、レーテンゼロニーミリです。" and voice.reading("2025年に、3人") == "ニセンニジューゴネンに、3人")
import verify as _vf; ok("試験がだめな時は、だめな試験の理由だけを出す", _vf.why("[OK] あ\n    × い\n[NG] う\n    [合格] え\n    × お\n[OK] か\n    [調べられない] Error", "") == ["[NG] う", "    × お"])
def _say(*w): return sum([_h.want(x) for x in w], [])
_good, _cut = _say(*_L), _P[0] + _P[1] + _P[2] + _P[3][:4] + _P[3][24:]
ok("声：正しい読みは通る。1回だけの書き取りの抜けでは止まらない", not _h.odd(_P, [_good] * 3) and not _h.odd(_P, [_cut, _good, _good]) and not _h.odd(_P, [_cut, _cut, _good]))
_bad = _say("層のおもなりが、大切です", "だから、肌を乾燥にみちぶんです", "脂質の層は、ゆぶんぶんの層です", _L[3]); ok("声：表に無い言葉の読み間違いも、全部見つける " + str(sorted(_h.odd(_P, [_bad] * 3))), sorted(_h.odd(_P, [_bad] * 3)) == [0, 1, 2])
ok("声：書き取りが抜けた回があっても、間違いは見逃さない", 2 in _h.odd(_P, [_bad, _bad, _P[0] + _P[1] + _P[2][14:]]) and list(_h.odd(_P, [_cut] * 3)) == [3])
_k = _P[2]; _y = [_k[:18] + ["b", "u", "N"] + _k[18:], _k[12:15] + ["b", "u", "N"] + _k[15:], _k[:13] + ["y", "u", "b", "u", "N", "m", "u", "N"] + _k[18:]]; ok("声：聞こえ方が回ごとに少し違っても、「ゆぶんぶん」を見つける", list(_h.odd([_k], _y)) == [0] and not _h.odd([_k], [*_y[:2], _k]))
ok("声：回ごとに違う所が抜けただけなら、止まらない", not _h.odd([_k], [_k[13:], _k[:16] + _k[23:], _k[13:]]))
rule("チェック1", "[不合格] 9 声と台本", "止まる", "読み間違いは、直した後でも")
import review as _r, prompts as _p
ok("言い換えで消えた言葉は、画面の字からも消える", _r.left(["今夜やる事", "泡でやさしく洗う"], "今夜は、泡でこすらずやさしく洗ってください。", "今夜は、洗いすぎないように洗ってください。") == ["今夜やる事"])
ok("消えていない字は残る", _r.left(["前の方＝多い"], "前の方が多いです。", "前の方が、多く入っています。") == ["前の方＝多い"])
_n = [{"text": "あ", "scene": dict(type="narrator", shot="顔の寄り")}, {"text": "い", "scene": dict(type="show", cut="手元", do="棚の白い容器を1本、手が取っている")}, {"text": "う", "scene": dict(type="narrator", shot="顔の寄り")}, {"text": "え", "scene": dict(type="show", cut="手元", do="手の甲に、指で化粧水をのばしている")}]
ok("語り部2場面は通る", not any("2場面まで" in b for b in _p.look("blog", _n)))
ok("語り部3場面は止まる", any("2場面まで" in b for b in _p.look("blog", _n + [_n[0]])))
import figs as _fg, io as _io
_im = Image.new("RGB", (1600, 900), (200, 220, 240)); _fg.load = lambda name: _im.copy()
FU = "https://visis.jp/blogs/visis-skin-book/21-acne#top"; fd = run.new("skinbook", FU); C = "https://cdn.shopify.com/s/files/1/0733/5880/3093/files/"
H = f'<p>文</p><img class="a" src="{C}a.jpg?v=1&amp;width=800" alt=""><img data-src="//visis.jp/cdn/shop/articles/b-c.webp?v=2"><img src="{C}a.jpg?v=9"><img src="{C}d.png"><img src="https://example.com/x.jpg"><img src="{C}icon.svg">'
open(fd + "/figs.txt", "w").write("\n".join(_fg.pick(H))); ok("記事の図の住所を、記事を読んだ時に取る（同じ物、よその絵、飾りは外す）", [u.split("/3093/")[1] for u in _fg.names(fd)] == ["files/a.jpg", "articles/b-c.webp", "files/d.png"])
ok("記事の図を取って、1枚に並べる", _fg.get(fd) == 3 and _fg.count(fd) == 3 and Image.open(fd + "/figs.jpg").height > 1900); open(T + "/figs.txt", "w").write("なし"); ok("図が無い記事は0枚。登録の一覧も残っていない", not _fg.names(T) and not os.path.exists(run.HERE + "/data/figs.json"))
ok("写真だけの記事は、図を使わなくても通る", not _fg.check([{"text": "あ", "scene": dict(type="show", cut="手元", do="手の甲に、指で化粧水をのばしている")}], 3, True))

try: run.Job(run.new("blog", "http://127.0.0.1:9/x")).article(); r = ""
except run.Wait as e: r = str(e)
ok("記事を開けない時は、本文と図の住所を1回で頼む", "article.txt" in r and "figs.txt" in r)
_s = lambda **k: {"text": "あ", "scene": dict(type="show", **({"at": [5, 20, 35, 70]} if k.get("fig") else {}), **k)}; _g1 = _s(fig=1, part="左の段、左から2番目の毛穴", move="黒い栓が大きくなる。"); _g2 = _s(fig=2, part="左の段の、毛穴が詰まった所", move="粒が増える。")
ok("図は1つ使えば通る", not _fg.check([_s(cut="手元", do="両手の上で、白い泡をころがしている"), _s(cut="手元", do="手の甲に、指で化粧水をのばしている"), _g1], 3)); ok("図を1つも使わないと止まる", any("1つも使っていない" in b for b in _fg.check([_s(cut="手元", do="両手の上で、白い泡をころがしている"), _s(cut="手元", do="手の甲に、指で化粧水をのばしている")], 3)))
ok("無い図、短い part、同じ所の2回は止まる", len(_fg.check([_s(fig=9, part="毛穴", move=""), _g1, _g1], 3)) >= 4); ok("図が無い記事は、言葉の型で通る", not _fg.check([_s(cut="しくみ", do="丸い粒が、2列に並んだ膜の断面。間に水がある"), _s(cut="手元", do="手の甲に、指で化粧水をのばしている")], 0))
_o = prompts.order("skinbook", 0, {**_g1["scene"], "start": 0, "end": 3}, {"character": "x"}) if "prompts" in globals() else __import__("prompts").order("skinbook", 0, {**_g1["scene"], "start": 0, "end": 3}, {"character": "x"})
ok("絵の文は、図のその所を描き直す形になる", "見本に渡した絵（左の段、左から2番目の毛穴）" in _o["still"] and _o["fig"] == 1 and _o["motion"].startswith("黒い栓が大きくなる。") and "字" not in _o["still"].split("見本に渡した絵")[1].split("）を")[0])
try: J(fd).st_台本()
except (run.Wait, run.Bad): pass
json.dump({"kind": "skinbook"}, open(fd + "/x.json", "w")); open(fd + "/article.txt", "w").write("元の記事の文です。" * 60); J(fd).go(); tt = open(fd + "/task_script.txt").read(); ok("台本の頼みに、図を先に見る事と、図の一覧が入る", "figs.jpg" in tt and "1つは必ず使う" in tt and "→ 肌の荒れ" not in tt and "→ 手元" in tt)
q = lambda a: _fg.check([_s(fig=1, part="左の段、左から2番目の毛穴", move="ゆれる。") if a is None else {"text": "あ", "scene": dict(type="show", fig=1, part="左の段、左から2番目の毛穴", move="ゆれる。", at=a)}], 3); ok("図の場所の数字が無い、広すぎる時は止まる", not q(None) and q([]) and q([0, 0, 100, 100]) and q([5, 5, 6, 90]))
ok("箱や字の所を選ぶと止まる", any("人の場面" in b for b in _fg.check([_s(fig=1, part="右半分の、酸素が届かないの箱", move="ゆれる。")], 3)))
_F = lambda f, p: dict(type="show", fig=f, part=p, at=[5, 20, 35, 70], move="黒い栓が、少しずつ大きくなる。")
jsv = lambda o, p: json.dump(o, open(p, "w"), ensure_ascii=False); jsv([[{"no": 1, "still": "え", "fig": 1}, {"no": 2, "still": "え", "fig": 0}]], fd + "/orders.json"); oo = J(fd).orders_of([1, 2]); ok("絵を作る担当に、図の場所が渡る", oo.count("figs/cut_01.png") == 1)
import hook as _h, numpy as _np
_c = lambda h: {"title": "PR 汗は肌を守る", "hooks": h, "lines": [{"text": h[0]["text"], "from": "x"}]}
_g = [{"型": "逆", "text": "汗は、汚れじゃありません。", "head": ["汗は", "汚れじゃない"], "from": "x"}, {"型": "言い直し", "text": "汗を嫌うと、肌は損します。", "head": ["汗を嫌うと", "損します"], "from": "x"}, {"型": "やりがち", "text": "その汗、洗顔料で落としてませんか？", "head": ["その汗", "洗いすぎ"], "from": "x"}]
import urllib.request as _ur, io as _io
_uo, _sl, _n9 = _ur.urlopen, run.time.sleep, [0]; run.time.sleep = lambda s: None
def _net(r, timeout=0, **k):
    _n9[0] += 1
    if _n9[0] == 1 or _n9[1:] == ["切"]: raise OSError("切れた")
    return _io.BytesIO(json.dumps([["季節の肌荒れの正体", "https://visis.jp/blogs/visis-de-beauty/kisetsu"], ["久しぶりの、モニター開始", "https://visis.jp/blogs/visis-de-beauty/m"]]).encode())
_ur.urlopen = _net; os.makedirs(run.WORK, exist_ok=True); _a1 = run.articles("blog"); _n9.append("切"); _a2 = run.articles("blog")
import shelf as _sh
_png = _io.BytesIO(); _np_im = Image.new("RGB", (900, 700), (10, 120, 200)); _np_im.save(_png, "PNG"); _hit = []
def _site(r, timeout=0, **k):
    u = r.full_url; _hit.append(u)
    if "?page=" in u: return _io.BytesIO((''.join(f'<a href="/blogs/visis-skin-book/{i}-hada">x</a><a href="/blogs/visis-de-beauty/b{i}#c">x</a>' for i in range(1, 13)) if u.endswith("page=1") else "").encode())
    if "cdn.shopify" in u: return _io.BytesIO(_png.getvalue())
    if u.startswith(_sh.URL): return open(_sd + "/" + u[len(_sh.URL):], "rb")
    return _io.BytesIO(('<meta property="og:title" content="第1章 肌 &amp; 水"><article><p>' + "肌の一番外側は角質です。" * 40 + '</p><img src="//visis.jp/cdn/shop/files/a.jpg?v=1"><img src="https://x.com/z.jpg"></article>').encode())
_ur.urlopen = _site; _sd = tempfile.mkdtemp(); _sh.build(_sd); _c1 = sum("cdn.shopify" in u for u in _hit); open(_sd + "/visis-skin-book/old.json", "w").write("{}"); _sh.build(_sd)
def _busy(r, *a, **k):
    if r.full_url.endswith("/5-hada"): raise __import__("urllib.error").error.HTTPError(r.full_url, 429, "Too Many Requests", {}, None)
    return _site(r)
_ur.urlopen = _busy; _sh.build(_sd); _ur.urlopen = _site; ok("ホームページに断られた記事は、前の写しのまま棚に残る", len(_sh.titles("skinbook")) == 12 and "角質です" in _sh.read("https://visis.jp/blogs/visis-skin-book/5-hada")[0])
_hit.clear(); _tt, _fg9 = _sh.read("https://visis.jp/blogs/visis-skin-book/3-hada"); _all = _sh.titles("skinbook")
ok("記事の棚：ブログと肌図鑑を全部写し、図は1回だけ取り、消えた記事は棚からも消す", len(_all) == 12 and _all[0][0] == "第1章 肌 & 水" and _c1 == 2 and not os.path.exists(_sd + "/visis-skin-book/old.json"))
_e9 = run.new("skinbook", "https://visis.jp/blogs/visis-skin-book/3-hada"); run.Job(_e9).article(); ok("動画は棚から読み、visis.jp を見に行かない", "角質です" in open(_e9 + "/article.txt").read() and _fg.names(_e9) == _fg9 and len(_fg9) == 1 and _fg.get(_e9) == 1 and all(u.startswith(_sh.URL) for u in _hit)); __import__("shutil").rmtree(_e9)
_ur.urlopen, run.time.sleep = _uo, _sl
ok("記事の一覧は、通信が1回失敗しても取れ、つながらない時は前の一覧を使う " + str(_a1), len(_a1) == 1 and "季節" in _a1[0][0] and _a2 == _a1)
ok("おまかせの記事に、お知らせとお客さんの感想は出さない", all(run.re.search(run.NOTICE, x) for x in ("肌図鑑の「疾患」が完成しました", "【動画再編集】動画を新しく修正しました。", "酒さ診断されたお客様の、その後", "VISISお客様からの嬉しいお便り")) and not any(run.re.search(run.NOTICE, x) for x in ("自分の化粧品を、裏の成分表で見分ける方法", "季節の肌荒れの正体", "「紫外線が老化の8割」は、どこから来た数字か")))
ok("強いフックの案3つは通る " + str(_h.check(_c(_g))), not _h.check(_c(_g)))
ok("あいさつや「〜について」から始まるフックは止まる", all(any("始まっている" in b for b in _h.check(_c([{**_g[0], "text": t}, *_g[1:]]))) for t in ["みなさん、汗はかきますか？", "汗の役目について話します。"]))
ok("題名と違う言葉や「大切です」だけでは、止めない（強さは見る担当が見る）", not _h.check(_c([{**_g[0], "text": "流したその水が、大切です。"}, *_g[1:]])))
ok("同じ型の案は止まる", bool(_h.check(_c([_g[0], _g[0], _g[1]])))); ok("案が2つでは止まる", bool(_h.check(_c(_g[:2])))); ok("長い見出しは止まる", any("head" in b for b in _h.check(_c([{**_g[0], "head": ["汗は汚れではありません"]}, *_g[1:]]))))
_x = _c(_g); ok("選ばれた案に入れ替わる", _h.put(_x, 2) == 2 and _x["lines"][0]["text"] == _g[1]["text"] and _x["head"] == ["汗を嫌うと", "損します"] and _h.put(_x) == 2)
import board as _b; _f = _np.zeros((1920, 1080, 3), _np.uint8); _hd = _b.Head([{"head": ["汗は", "汚れじゃない"], "end": 2.0}], {"text": "#FFFFFF", "now": "#FFE600"}); _hd.paint(_f, 0); _f2 = _np.zeros((1920, 1080, 3), _np.uint8); _hd.paint(_f2, 2.0)
ok("見出しは最初のコマから大きく出て、次の場面では消える", (_f.max(2) > 200).mean() > .02 and _f2.max() == 0 and _f[1200:].max() == 0)
N = dict(type="narrator", shot="顔の寄り"); SH = lambda x, *b, shot="手元の寄り": dict(type="show", show=x, shot=shot, board=list(b))
TK = lambda w: dict(type="one", who=w, shot="顔の寄り")
b = run.prompts.look("talk", [{"text": "あ", "scene": TK("天使")}, {"text": "い", "scene": TK("天使")}]); ok("受け答え型も、同じ人が続くと止まる", len(b) == 1)
b = run.prompts.look("song", [{"text": "あ", "scene": dict(type="sing")}] * 3); ok("歌は2つまで続いてよい", len(b) >= 1)
for nm, ln, want in [("語り部が続く", [("あ" * 20, N), ("い" * 20, N)], "続いて"), ("絵が決まっていない", [("あ", N), ("い", None)], "決まっていない"), ("撮り方が無い", [("あ", dict(type="show", show="容器"))], "どこから"), ("同じ所から続けて撮る", [("あ", SH("容器")), ("い", SH("泡"))], "同じ所から"), ("表を絵に描かせる", [("あ", SH("成分表を指さす手"))], "描かせない"), ("名前を声で言わない", [("例えば、この名前。", SH("容器", "ポリソルベート80"))], "声で言って"), ("名前を声で言う", [("例えば、ポリソルベート。", SH("容器", "ポリソルベート80"))], None), ("板が長すぎる", [("あ", SH("容器", "あ" * 13))], "12字まで"),
                     ("語り部と絵の交互", [("あ" * 20, N), ("い" * 20, SH("容器を裏返す手", "多い順")), ("う" * 20, N)], None)]:
    b = run.prompts.look("blog", [{"text": t, "scene": s} for t, s in ln]); ok(f"{nm} → {'止まる' if b else '通す'}", (want in "".join(b)) if want else not b)
import photo; photo.KEEP = T + "/ph"; os.makedirs(photo.KEEP); im = Image.new("RGB", (900, 1200), (235, 230, 225)); im.paste((20, 40, 80), (350, 200, 550, 1000)); im.save(photo.KEEP + "/No.0.png")
photo.make("No.0", 2, T + "/ph.mp4", T + "/ph.png"); ok("商品の写真を動かす", 2 <= run.join.dur(T + "/ph.mp4") < 2.6)
b = run.prompts.look("blog", [{"text": "あ", "scene": dict(type="product", photo="No.0")}, {"text": "い", "scene": SH("VISISの化粧水のボトル")}]); ok("VISISの商品をAIに描かせると止まる", len(b) == 1)
z = [dict(type="narrator", shot="顔の寄り", start=0, end=2), dict(type="product", photo="No.0", start=2, end=4), dict(type="show", show="手", shot="横から", start=4, end=6)]; ok("商品はAIに頼む数に入らない", [o["no"] for b in run.prompts.orders("blog", z, {"character": "女性"}) for o in b] == [1, 3])
def fast(at, lines):                                             # at番目の字から3字だけ、とても早口
    n = sum(len(w) for ln in lines for c in ln for w in c); t, a, b = 0, [], []
    for i in range(n):
        a.append(t); t += .06 if at <= i < at + 3 else .15; b.append(t)
    return align.build("", lines, lambda v, x: (a, b))[0]
for nm, at, ln in [("短い枚は隣とまとめる", 0, [[["今日"], ["お話し", "します"]]]), ("まとめられない時は1語もらう", 0, [[["今日は"], ["お風呂で", "のんびり"]]])]:
    try: r = fast(at, ln); ok(nm + " " + "/".join(x["text"] for x in r), all(x["end"] - x["start"] >= .3 and len(x["text"]) <= 10 for x in r) and "".join(x["text"] for x in r) == "".join(w for c in ln[0] for w in c))
    except ValueError as e: ok(nm + str(e), False)
S = "https://visis.jp/blogs/visis-de-beauty/clean-beauty"
d = run.new("blog", S); J(d).go(); ok("設定が無いと始まらない", name(d) == "設定")
try: settings.put("card_word", "とても長い一言は入りません"); ok("長い一言は入らない", False)
except ValueError: ok("長い一言は入らない", True)
for a in [("ref", "A1B2C3"), ("back", "白と木"), ("kinds", "blog"), ("character", "40代の女性、黒い髪", "blog"), ("voice", "auto", "blog"), ("bgm", "なし", "blog"), ("color_text", "#FFFFFF"), ("color_now", "#FFE600"), ("look", "模型"), ("card_word", "あなたの肌は？")]: settings.put(*a)
ok("動画の設定がそろう", not settings.missing(settings.load(), "before")); ok("投稿の設定はまだ", len(settings.missing(settings.load(), "after")) == 4)
J(d).go(); ok("台本で待つ", name(d) == "台本")
script(d, [("この化粧水でシミが消えます。", L[0][1])]); f0 = json.dumps(st(d)["fix"]); r = J(d).mite(); ok("下見でだめと分かり、直しの回数に数えない", r == 1 and json.dumps(st(d)["fix"]) == f0); r = J(d).go(); ok("薬機法で止まる", r == 1 and name(d) == "台本のチェック")
r = J(d).go(); ok("同じ物を見直しても、直しに数えない", r == 1); _o2 = d + "_old"; shutil.copytree(d, _o2); _s2_ = st(_o2); _s2_.pop("v2"); _s2_["at"] += 1; json.dump(_s2_, open(_o2 + "/state.json", "w")); ok("前の道具で始めた動画も、同じ段から続く", name(_o2) != name(d) and run.STAGES[J(_o2).s["at"]] == name(d))
for nm, t in [("説明から始まる台本は止まる", "1つ目の決まりです。"), ("長い文は止まる", "化粧品の容器や箱には、入っている成分を全部書くという決まりがありますが、例外が2つあるので気をつけましょう。")]:
    e = run.new("blog", S); J(e).go(); script(e, [(t, L[0][1])]); r = J(e).go(); ok(nm, r == 1 and name(e) == "台本のチェック")
script(d); J(d).go(); ok("別のAIを待つ", name(d) == "薬機法と中身" and os.path.exists(d + "/ask_yakki.json"))
answer(d, "yakki", who="進める役"); d2 = d + "x"; shutil.copytree(d, d2); r = J(d2).go(); ok("書いた担当が自分で見たら不合格", r in (1, 3))
answer(d, "yakki"); x = json.load(open(d + "/script.json")); x["lines"][0]["text"] = x["hooks"][0]["text"] = "化粧品の成分表、買う前に見てませんか？"; json.dump(x, open(d + "/script.json", "w"), ensure_ascii=False)
J(d).go(); ok("見た後に台本を変えたら、見直しになる", name(d) == "薬機法と中身" and not st(d).get("stop")); script(d); J(d).go(); answer(d, "yakki"); J(d).go()
ok("見る担当が選ばなければ1つ目の案", json.load(open(d + "/script.json"))["lines"][0]["text"] == L[0][0])
tk = open(d + "/task_yakki_x.txt").read() if os.path.exists(d + "/task_yakki_x.txt") else open(d + "/task_review_yakki.txt").read(); ok("見る担当は go を動かさない。進める役が1つの命令で待つ", "run.py go" not in tk and "答えの置き場" in tk and "別の担当" in tk)
ok("声とテロップを作って、絵で待つ", name(d) == "止まった絵"); o = json.load(open(d + "/orders.json")); J(d).go(); ok("人の基準の絵が無ければ、先に1枚だけ作る", not os.path.exists(d + "/task_make1.txt")); Image.new("RGB", (720, 1280), (90, 90, 90)).save(d + "/base.png"); J(d).go()
m1, m2 = [open(d + f"/task_make{k}.txt").read() for k in (1, 2)]; ok("止まった絵は、3枚までずつ2人に分け、1回余らせる", all(f"場面0{i}" in m1 for i in (1, 2, 3)) and "場面04" not in m1 and "場面04" in m2 and "場面01" not in m2 and "4回まで" in m1 and m1.count("手の指は5本") == 1 and not os.path.exists(d + "/task_make3.txt"))
mk = d + "_mk"; shutil.copytree(d, mk); src = T + "/m.png"; Image.new("RGB", (720, 1280), (7, 8, 9)).save(src); W = subprocess.Popen([sys.executable, K + "/run.py", "wait", mk, "make"], stdout=subprocess.PIPE, text=True)
q1 = subprocess.run([sys.executable, K + "/run.py", "place", mk, "stills", f"1={src}", f"2={src}", f"3={src}"], capture_output=True, text=True); time.sleep(4); ok("1人目だけでは進まない", W.poll() is None and q1.returncode == 0 and name(mk) == "止まった絵")
subprocess.run([sys.executable, K + "/run.py", "place", mk, "stills", f"4={src}"]); wo = W.communicate(timeout=120)[0]; ok("2人とも置いたら、見る担当の段へ進む", name(mk) == "チェック2" and "見る担当1人に頼む" in wo); w2 = run.prompts.order("blog", 0, dict(type="show", cut="人の場面", place="洗面所", do="容器を手に持ち、裏側をこちらに向けている", start=0, end=3), {"character": "女性"})["still"]; ok("裏を見せる場面は、線の指示が入り、逆の指示が無い", "横線" in w2 and "透明にしない" in w2 and "字を絵に入れない" not in w2)
ok("テロップは全部10字まで", all(len(s["text"]) <= 10 for s in json.load(open(d + "/subs.json"))))
clips(d, .5); J(d).go(); ok("チェック2で待つ", name(d) == "チェック2")
u = d + "_u"; shutil.copytree(d, u); aq = json.load(open(u + "/ask_stills.json")); ok("止まった絵の時は、絵の入れ替えを頼まない", "場面ごと" not in aq["答え方"] and "場面の直し" not in aq["答え方"])
answer(u, "stills", r={review.CLEAR: "だめ"}); s0 = open(u + "/orders.json").read(); r = J(u).go(); ok("文と反対の絵は、1回だけ直しに回り、台本の絵の決め方は変わらない", r == 1 and open(u + "/orders.json").read() == s0 and not st(u).get("stop"))
y = d + "_y"; shutil.copytree(d, y); sy = st(y); sy["at"] = run.STAGES.index("薬機法と中身"); sy["swap"] = 0; sy["ok"] = {}; json.dump(sy, open(y + "/state.json", "w")); os.path.exists(y + "/review_yakki.json") and os.remove(y + "/review_yakki.json"); J(y).go()
answer(y, "yakki", no={"4": {"cut": "手元", "do": "腕の上を、水がさらさら流れている"}}); q = json.load(open(y + "/review_yakki.json")); ok("全部「合格」と書いても、1場面が「いいえ」なら不合格", any("4番" in b for b in review.read("yakki", [y + "/script.json"], y, "進める役")))
q8 = json.loads(json.dumps(q)); q8["場面ごと"].pop("2"); json.dump(q8, open(y + "/review_yakki.json", "w"), ensure_ascii=False); ok("1場面でも答えが抜けていたら、見た事にしない", review.read("yakki", [y + "/script.json"], y, "進める役")[0].startswith("まだ"))
q["場面の直し"] = {"4": {"cut": "無い型"}}; json.dump(q, open(y + "/review_yakki.json", "w"), ensure_ascii=False); b4 = open(y + "/script.json").read(); J(y).go(); ok("絵だけの違いで、案が使えない時は、元の絵のまま止まらずに進む", json.loads(b4)["lines"][3]["scene"] == json.load(open(y + "/script.json"))["lines"][3]["scene"] and run.STAGES.index(name(y)) > run.STAGES.index("薬機法と中身") and not st(y).get("stop"))
for t, want in [("詰まらなければニキビにならないんです", 1), ("皮脂を取り切る強い洗いを止めてみてください", 1), ("ニキビの入口は、皮脂じゃありません", 1), ("こすらずに洗います", 1), ("見ずに買ってませんか？", 1), ("成分表、見た事ありませんか？", 0), ("ふさがれると酸素が届かず、アクネ菌が増えます", 0), ("増えたアクネ菌で、炎症が起きます", 0)]: ok(f"打ち消しの印 {t}", bool(review.NOT.search(t)) == bool(want))
q = run.kata({"lines": [{"text": "土台はI型コラーゲンで、Ⅲ型とVII型もあります。", "from": "I型コラーゲン", "scene": {"board": ["I型"]}}]})["lines"][0]; ok("ローマ数字の型は、声も画面も数字になる " + q["text"], q["text"] == "土台は1型コラーゲンで、3型と7型もあります。" and q["scene"]["board"] == ["1型"] and q["from"] == "I型コラーゲン" and run.kata("AI型とVISIS") == "AI型とVISIS")
e = run.new("blog", "https://visis.jp/blogs/visis-de-beauty/x"); script(e, [("化粧品の成分表は、I型の話です。", L[0][1])] + L[1:]); J(e).go(); ok("台本のチェックを通ると、台本の字が直っている", "1型の話" in open(e + "/script.json").read() and "I型" not in open(e + "/script.json").read())
q = run.prompts.order("blog", 0, dict(type="show", cut="人の場面", place="明るい部屋", do="椅子の前で、ゆっくりスクワットをしている", start=0, end=3), {"character": "40代の女性"})["still"]; ok("人の場面は、書いた事を人がする", "40代の女性が、明るい部屋で、椅子の前で、ゆっくりスクワットをしている" in q and "人は出さない" not in q)
q = lambda **k: run.prompts.look("skinbook", [{"text": "今日は5分、座ってみてください。", "scene": dict(type="show", cut="人の場面", **k)}]); ok("人の場面は、場所と目に見える動きが無いと止まる", q() and q(do="床に座って目を閉じている") and q(place="居間", do="頭のそばに考えが浮かんでいる") and not q(place="居間", do="床に座って目を閉じている"))
q = lambda *c: run.prompts.look("blog", [{"text": "あ", "scene": dict(type="show", **x)} for x in c]); _w = dict(cut="しくみ", do="肌の表面を切った断面。うすい膜が1枚、水を押さえている")
ok("書き方の見本を、そのまま写したら止まる", "見本を写している" in "".join(q({**_w, "do": run.prompts.MIHON})) and not q(_w)); ok("しくみの動きは、書いた事が起きる", "端からはがれていく。" in run.prompts.order("song", 0, dict(type="show", start=0, end=3, move="膜が、端からはがれていく", **_w), {})["motion"] and "ゆっくり動く" in run.prompts.order("blog", 0, dict(type="show", start=0, end=3, **_w), {})["motion"])
ok("しくみは、形を書かないと止まる", q(dict(cut="しくみ")) and q(_w, _w))
import tempfile as _t, shutil as _s2; _k = _t.mkdtemp() + "/kit"; _s2.copytree(run.HERE, _k, ignore=_s2.ignore_patterns("work", "__pycache__")); open(_k + "/my-settings.json", "w").write("私の設定"); open(_k + "/figs.py", "a").write("#古い"); os.makedirs(_k + "/work"); open(_k + "/work/a", "w").write("動画")
_c = subprocess.run([sys.executable, run.HERE + "/verify.py", "into", _k], capture_output=True, text=True); ok("一式の入れ替えで、設定と作りかけは残る", "全部合格" in _c.stdout and "figs.py" in _c.stdout and [open(_k + x).read() for x in ("/my-settings.json", "/work/a")] == ["私の設定", "動画"])
q = lambda a, b: run.prompts.look("skinbook", [{"text": "あ", "scene": dict(type="show", cut="人の場面", place=p, do=f"目を閉じて座っている{i}")} for i, p in enumerate((a, b))]); ok("人の場面が続く時、同じ場所だと止まる", q("居間", "居間") and not q("居間", "庭のベンチ"))
q = lambda **k: run.prompts.order("skinbook", 0, {"type": "show", "cut": "人の場面", "place": "居間", "do": "目を閉じて座っている", "start": 0, "end": 3, **k}, {"character": "女性"})["still"]; ok("見出しが出る場面は顔を下げ、人の場面に化粧品を足さない", "4割より下" in q(head=["あ"]) and "3割から5割" not in q(head=["あ"]) and "3割から5割" in q() and not __import__("re").search("化粧品|コットン|タオル", q()))
q = lambda p: _fg.check([{"text": "あ", "scene": dict(type="show", fig=1, part=p, at=[5, 20, 35, 70], move="ゆれる。")}], 3); ok("図の記号や人は選べず、しくみは選べる", all(q(p) for p in ("左の段、頭の上に浮かぶ考えの雲", "左の段、シーソーの上がった方の側", "右の段、座って目を閉じた女性の姿", "右半分、素肌の顔の頬にツヤの光がある所", "右半分に並ぶ、3つの丸い印", "上の、湿度が下がっていくグラフの線")) and not any(q(p) for p in ("右半分の横向きの顔の骨、目のくぼみ", "左の段の、肌の断面のすき間", "左から2番目の、ふさがった毛穴")))
q = {l: [run.prompts.order("skinbook", 0, {**x, "type": "show", "start": 0, "end": 3}, {"character": "女性", "look": l})["still"] for x in (dict(fig=1, part="左の段の、肌の断面", move="光る。"), dict(cut="しくみ", do="丸い粒が、2列に並んだ膜の断面。間に水がある"), dict(cut="人の場面", do="窓の外を見ている"))] for l in ("模型", "リアル", "水彩画")}; ok("頼まれた絵の感じは全部の場面に付き、しくみの絵には「本物の写真」を付けない", all("絵の感じ：" + run.prompts.LOOK[l][0] in q[l][2] and all(run.prompts.LOOK[l][1] in x and "写真" not in x for x in q[l][:2]) for l in ("模型", "リアル")) and "やさしい色の立体の模型" in q["模型"][0] and not any("模型" in x for l in ("リアル", "水彩画") for x in q[l]) and all("絵の感じ：水彩画" in x for x in q["水彩画"]))
q = [run.prompts.order("skinbook", 0, {**x, "type": "show", "start": 0, "end": 3}, {"character": "女性", "back": "夕方のリビング、色はこげ茶"})["still"] for x in [dict(cut="人の場面", place="ソファ", do="座っている"), dict(cut="手元", do="容器の裏を指でなぞる"), dict(fig=1, part="肌の断面", move="光る。"), dict(cut="しくみ", do="うすい膜が1枚")]]; ok("人と手元の場面は設定の背景、しくみと図は部屋の無い背景", all(("夕方のリビング" in x) == (i < 2) and ("部屋、家具、机" in x) == (i > 1) and "朝の部屋" not in x for i, x in enumerate(q)))
q = lambda o: run.prompts.look("skinbook", [{"text": "あ", "scene": dict(type="show", cut="手元", do=o)}]); ok("読めない字が出る物（カレンダー、手帳）は、絵に選べない", any("読めない字" in b for b in q("カレンダーの日付を、指でなぞっている")) and any("読めない字" in b for b in q("手帳を机の上で開いている")) and not q("白い塗り薬を、指の先に少しのせている"))
try: settings.put("look", "あ" * 61); ok("長すぎる絵の感じは入らない", False)
except ValueError: ok("長すぎる絵の感じは入らない", True)
ok("絵の決まりは1つだけで、見る担当と台本の頼みが同じ文を使う", review.HOW in json.load(open(d + "/ask_yakki.json"))["決まり"] and "場面ごと" in json.load(open(d + "/ask_yakki.json"))["答え方"] and review.MEAN not in review.ITEMS["stills"] + review.ITEMS["moved"])
answer(d, "stills"); r = J(d).go(); ok("短い絵は止まる", r == 1 and name(d) == "動く絵")
clips(d); t = time.time(); _so = _io.StringIO()
with __import__("contextlib").redirect_stdout(_so): J(d).go()
print("   つなぐ時間", round(time.time() - t), "秒"); ok("チェック3の別のAIを待つ" + ("" if name(d) == "チェック3" else f"（{name(d)}：{_so.getvalue()[-300:]}）".replace("\n", " ")), name(d) == "チェック3")

os.remove(fd + "/orders.json"); zz = json.load(open(fd + "/state.json")); zz["kind"] = "blog"; json.dump(zz, open(fd + "/state.json", "w"), ensure_ascii=False); script(fd, [("化粧品の裏の成分表、見てませんか？", _F(1, "左の段、左から2番目の毛穴。出口が黒い")), ("実は、多い順に並んでいるんですよ。", _F(1, "左の段、右端の毛穴。黄色い粒")), ("見つけた時は、だから安心ですよね。", dict(type="narrator", shot="顔の寄り", place="明るい部屋")), ("今夜は、手に取って見てみてください。", dict(type="show", cut="手元", do="棚の白い容器を1本、手が取っている"))]); rr = J(fd).go()
ok("図を使った台本が、台本のチェックを通って先へ進む " + str(json.load(open(fd + "/state.json")).get("fix")), rr == 0 and name(fd) == "薬機法と中身")
answer(fd, "yakki", no={"2": {"fig": 2, "at": [5, 20, 35, 70], "part": "左の段の、開いている毛穴。中に何も無い", "move": "皮脂が外へ流れる。"}}); J(fd).go(); fs = json.load(open(fd + "/script.json"))["lines"]; ok("文と反対の絵は、絵を作る前に、台本の所で入れ替わる", fs[1]["scene"].get("fig") == 2 and "開いている" in fs[1]["scene"]["part"] and fs[0]["scene"]["fig"] == 1 and fs[1]["text"].startswith("実は"))
z = json.load(open(fd + "/script.json")); fz = fd + "z"; shutil.copytree(fd, fz); fig2 = json.loads(json.dumps(z)); zs = json.load(open(fz + "/state.json")); zs["at"] = run.STAGES.index("薬機法と中身"); zs["ok"] = {}; zs["swap"] = 0; json.dump(zs, open(fz + "/state.json", "w"), ensure_ascii=False)
os.path.exists(fz + "/review_yakki.json") and os.remove(fz + "/review_yakki.json"); J(fz).go(); answer(fz, "yakki", no={"1": {"fig": 1, "at": [5, 20, 35, 70], "part": "右半分の「乾燥」と書いた箱", "move": "光る。"}, "2": {"cut": "宇宙"}, "4": {"cut": "手元", "do": "両手の上で、白い泡をころがしている"}}); J(fz).go(); fs = json.load(open(fz + "/script.json"))["lines"]
ok("使えない案（字の箱、無い型）は飛ばして、使える案だけ入れて進む", fs[0]["scene"]["fig"] == 1 and fs[1]["scene"].get("cut") != "宇宙" and "泡" in fs[3]["scene"].get("do", "") and name(fz) == "止まった絵" and not st(fz).get("stop"))
rule("薬機法と中身", review.MEAN + ": だめ x", "進む", "絵の違い、直した後"); rule("薬機法と中身", review.MEAN + ": だめ x\n約束: だめ", "止まる", "絵の違いと薬機法の両方、直した後でも")
Image.new("RGB", (720, 1280), (90, 90, 90)).save(fd + "/base.png"); J(fd).go(); mm = open(fd + "/task_make1.txt").read() if os.path.exists(fd + "/task_make1.txt") else ""; ok("声の後、絵を作る担当の頼みに、図の場所と描き直す文が入る", name(fd) == "止まった絵" and mm.count("figs/cut_01.png") == 1 and mm.count("figs/cut_02.png") == 1 and Image.open(fd + "/figs/cut_01.png").size == (480, 450) and os.path.exists(fd + "/figs_box.jpg") and "左から2番目の毛穴" in mm)
e = d + "_lk"; shutil.copytree(d, e); h1 = run.lock(e); t0 = time.time(); q = subprocess.Popen([sys.executable, K + "/run.py", "go", e], stdout=subprocess.PIPE, text=True); time.sleep(4); alive = q.poll() is None; h1.close(); out = q.communicate(timeout=300)[0]
ok("同じ動画で2つ同時に動かない（前のが終わるまで待つ）", alive and q.returncode is not None); ok("待ち時間の付け方が、担当への頼みにある", "300000" in m1)
e = d + "_put"; shutil.copytree(d, e); src = T + "/made.png"; Image.new("RGB", (720, 1280), (1, 2, 3)).save(src)
q = subprocess.run([sys.executable, K + "/run.py", "put", e, "stills", "2=" + src], capture_output=True, text=True); ok("できた絵を put で渡すと置き場に入る " + q.stdout[-60:], open(src, "rb").read() == open(e + "/stills/02.png", "rb").read() and os.path.exists(e + "/stills/old_02.png"))
q = subprocess.run([sys.executable, K + "/run.py", "put", e, "stills", "2=/nai.png"], capture_output=True, text=True); ok("無い絵を渡すと止まる", q.returncode == 1)
for nm, tt, want in [("つなぎ目のチカチカは、自分でつなぎ直す", "seam", "soft"), ("絵の中のチカチカは、その動く絵だけ外す", "mid", "old")]:
    e = d + "_f" + tt; shutil.copytree(d, e); j = J(e); sc = json.load(open(e + "/scenes.json")); at = sc[1]["end"] if tt == "seam" else (sc[1]["start"] + sc[1]["end"]) / 2; n0 = [0]
    def fake(f, *a, _n=n0, _t=at):
        _n[0] += 1
        if _n[0] == 1: raise run.Bad(f"[不合格] 14 チカチカ\n  × {_t:.1f}秒: 画面がチカッとする（明るさが急に変わる）")
    j.tool = fake; j.s["at"] = run.STAGES.index("チェック3"); j.go(); ok(nm, (j.s.get("soft") and name(e) == "チェック3") if want == "soft" else (os.path.exists(e + "/clips/old_02.mp4") and not os.path.exists(e + "/clips/02.mp4") and name(e) == "動く絵"))
answer(d, "moved"); J(d).go(); ok("最後まで通る", name(d) == "終わり"); ok("1本目に出た人を、次からも使う", settings.cast("blog") is not None)
q = run.new("blog", "x"); json.dump({"lines": [{"text": f"{i}番目の文です。", **({"scene": {"type": "show", "show": str(i)}} if i != 1 else {"same": True})} for i in range(7)]}, open(q + "/script.json", "w")); j = J(q)
ob, od = run.align.build, run.join.dur; run.join.dur = lambda p: 45.0; open(q + "/chunks.json", "w").write("[]")
run.align.build = lambda *x: ([], [0, 5, 10, 17, 24, 31, 38]); j.st_テロップ()
z = json.load(open(q + "/scenes.json")); ok("声が予定より長くなった時だけ、後半は字の板になり、動く絵は6本のまま", [x["type"] for x in z] == ["show", "panel"] + ["show"] * 5 and z[1]["board"] and z[1]["say"] == "1番目の文です。" and z[0]["say"] == "0番目の文です。" and z[1]["start"] == 5)
run.align.build = lambda *x: ([], [0, 5, 20, 25, 30, 35, 40])
try: j.st_テロップ(); r = "進む"
except run.Bad: r = "止まる"
ok("分けられない長い場面は、絵を作る前に止まる", r == "止まる"); run.align.build, run.join.dur = ob, od
j.s["ok"]["チェック1"] = {}; os.makedirs(q + "/clips"); os.makedirs(q + "/stills")
json.dump([dict(type="show", show=str(i), start=i * 2, end=i * 2 + 2, say=f"{i}番目の文です。") for i in range(7)], open(q + "/scenes.json", "w"))
for i in range(6): open(q + f"/clips/0{i + 1}.mp4", "w").write("x")
from PIL import Image as _I; import numpy as _n
_I.fromarray(_n.random.default_rng(1).integers(0, 255, (480, 270, 3), "uint8")).save(q + "/stills/03.png"); os.replace(q + "/clips/03.mp4", q + "/clips/old_03.mp4")
r = ""
try: j.st_動く絵()
except run.Wait as x: r = str(x)
ok("6本使った後の作り直しは、止まった絵で代わりにせず「続けて」を待つ", "『続けて』" in r and " more " in r and not os.path.exists(q + "/clips/03.mp4"))
j.s["used0"] = j.used(); r = ""; json.dump([[dict(no=3, sec=2, still="絵", motion="動き")]], open(q + "/orders.json", "w"))
try: j.need("clips", "動かす")
except run.Wait as x: r = str(x)
ok("「続けて」の後は、足りない物だけを頼む", "3=場所" in open(q + "/task_clips.txt").read() and "『続けて』" not in r)
j.s["used0"] = j.used() - 5; r = ""
try: j.left([3, 4])
except run.Wait as x: r = str(x)
ok("残り1本の時に2本は頼まない", "『続けて』" in r and j.left([3]) == [3]); j.s["used0"] = 0
_I.new("RGB", (270, 480), (218, 230, 240)).save(q + "/flat.png"); ok("図をそのまま貼った絵が分かる", run.photo.pasted(q + "/flat.png") and not run.photo.pasted(q + "/stills/03.png"))
import f3_still, f0_video
z = [dict(type="narrator", shot="顔の寄り", show="容器を手に持つ", start=0, end=2), dict(type="show", show="容器を並べる", shot="真上から", place="洗面所", start=2, end=4)]; oz = [q["still"] for b in run.prompts.orders("blog", z, {"character": "女性"}) for q in b]
ok("語り部のしぐさも絵に出る", "しぐさ：容器を手に持つ" in oz[0]); ok("真上からの絵は机の上", "場所：机の上" in oz[1] and "場所：洗面所" not in oz[1])
CT = lambda c, d="": dict(type="show", cut=c, **({"do": d} if d else {}))
for nm, ln, want in [("無い型", [("あ", CT("宇宙"))], "は無い"), ("同じ絵が続く", [("あ", CT("手元", "容器の裏を指でなぞる")), ("い", CT("手元", "容器の裏を指でなぞる"))], "もう使った"), ("何をしているかが無い手元", [("あ", CT("手元"))], "手がどうしているか"), ("違う絵が続く", [("あ", CT("手元", "容器の裏を指でなぞる")), ("い", CT("手元", "両手で白い泡をころがす"))], None)]:
    b = run.prompts.look("blog", [{"text": x, "scene": s} for x, s in ln]); ok(f"絵の型 {nm} → {'止まる' if b else '通す'}", (want in "".join(b)) if want else not b)
for c in run.prompts.CUTS:
    q = run.prompts.order("blog", 0, dict(type="show", cut=c, do="両手で白い泡をころがしている", say="泡で、やさしく洗います。", start=0, end=3), {"character": "女性", "back": "夜のリビング"}); ok(f"型「{c}」の絵に、話す言葉が入り、しくみには部屋を付けない", "「泡で、やさしく洗います。」" in q["still"] and ("夜のリビング" in q["still"]) == (c != "しくみ") and "美容の動画" not in q["still"] and "横線" not in q["still"])
ok("声：おまかせは、出る人に合わせる", voice.pick("auto", "30代の女性").endswith("5597_ja_jp_feafc247") and "8380" in voice.pick("auto", "40代の男性") and "3850" in voice.pick(4))
try: settings.put("voice", "かわいい声", "blog"); ok("見本に無い声は入らない", False)
except ValueError: ok("見本に無い声は入らない", True)
settings.put("voice", "3", "blog"); ok("声は番号で選べる", settings.load()["blog"]["voice"] == "3"); settings.put("voice", "auto", "blog")
os.makedirs(T + "/mihon", exist_ok=True); json.dump([[["番です", "見本の声です"]]], open(T + "/mihon/chunks.json", "w")); ok("声の見本が1本にまとまる", run.join.dur(voice.sample("女性", T + "/mihon")) > 5)
def tk(ts, want, nm):
    e = run.new("blog", "https://visis.jp/blogs/visis-de-beauty/x"); j = J(e); script(e, [("化粧品の成分表、見てませんか？", L[0][1])] + [(x, L[1 + i % 2][1]) for i, x in enumerate(ts)])
    try: j.st_台本のチェック(); b = ""
    except run.Bad as x: b = str(x)
    ok(f"話し言葉：{nm} → {'止まる' if want in b else '通す'}", want in b)
tk(["裏に字があります。", "多い順です。", "名前があります。", "悪くないです。"], "ぶつ切り", "短い文ばかり")
def tired(c):                                                    # 2回直しても、好みの決まりだけが残った時
    e = run.new("blog", "https://visis.jp/blogs/visis-de-beauty/x"); j = J(e); script(e, c); j.s["fix"]["台本のチェック"] = ["a", "b"]
    try: j.st_台本のチェック(); return ""
    except run.Bad as x: return str(x)
_sh = [("化粧品の成分表、見てませんか？", L[0][1])] + [(x, L[1 + i % 2][1]) for i, x in enumerate(["裏に字があります。", "多い順です。", "名前があります。", "悪くないです。"])]
_pe = run.new("blog", "https://visis.jp/blogs/visis-de-beauty/x"); _pj = J(_pe); script(_pe, [("化粧品の成分表、見てませんか", L[0][1]), ("裏に小さい字が並んでいるんです", L[1][1])])
try: _pj.st_台本のチェック()
except run.Bad: pass
_pc = json.load(open(_pe + "/script.json")); ok("文の終わりの「。」は、プログラムが付ける", all(x["text"][-1] in "。？" for x in _pc["lines"] + _pc["hooks"]))
ok("好みの決まりでは、2回直したら止めずに進む", "ぶつ切り" not in tired(_sh)); ok("薬機法は、何回直しても止まる", "使えない言葉" in tired([_sh[0], ("これでシミが消えます。", L[1][1]), *_sh[2:]]))
e = d + "_tag"; shutil.copytree(d, e); s0 = st(e); s0["at"] = run.STAGES.index("ためる"); json.dump(s0, open(e + "/state.json", "w")); c = json.load(open(e + "/script.json")); c["caption"] = "成分表の見方です。 #VISIS #成分表"; json.dump(c, open(e + "/script.json", "w")); j = J(e); j.s["script"] = run.sha(e + "/script.json"); j.go()
q = json.load(open(e + "/post.json")); ok("投稿文のタグは #PR の後ろへ並べ直す", q["caption"].endswith("#PR #VISIS #成分表") and "見方です。\n" in q["caption"] and name(e) == "終わり")
def ft(lines, want, nm, **k):
    e = run.new("blog", "https://visis.jp/blogs/visis-de-beauty/x"); j = J(e); j.article(); script(e, lines); c = json.load(open(e + "/script.json"))
    if k.get("same"): c["lines"][1]["same"] = True
    for x, f in zip(c["lines"], k.get("frm", [])): x["from"] = f
    b = "\n".join(j.facts(c)); ok(f"{nm} → {'止まる' if b else '通す'}", (want in b) if want else not b)
ft([("あ" * 5, SH("好きな絵"))], "絵の型（cut）が無い", "絵を自由に書いた")
ft([("ラメラという層です。", L[0][1]), ("脂質の事です。乳化の事です。", L[1][1])], "多い", "むずかしい言葉が3つ"); ft([("体温が0.5度上がるだけで、肌は乾きます。", L[0][1])], None, "小数はそのまま言える"); ft([("SLSで下がりました。", L[0][1])], "分からない略号", "英字の略号"); ft([("VISISのNo.0は、ナンバーゼロです。", L[0][1])], None, "VISISとNo.0")
ft(L, None, "記事にある文だけの台本"); ft(L, "元の記事に無い文", "記事に無い文を元にした", frm=["記事に無い、作った文です"]); ft(L, "元の記事に無い文", "元の文が短すぎる", frm=["成分"])
ft([("あ" * 5, L[i % 2][1]) for i in range(7)], "5枚まで", "絵が7枚"); ft([("あ" * 30, L[0][1]), ("い" * 20, L[1][1])], None, "絵2枚"); ft([("あ" * 45, L[0][1])], "40字まで", "1枚の絵で話しすぎ")
def sw(fix, res, nm, want, times=1):
    e = run.new("blog", "https://visis.jp/blogs/visis-de-beauty/x"); script(e); j = J(e); j.s["at"] = run.STAGES.index("薬機法と中身"); j.s["script"] = run.sha(e + "/script.json")
    j.st_声 = lambda: (_ for _ in ()).throw(run.Wait("声")); r = None
    for _ in range(times):
        j.go(); answer(e, "yakki", r=res); z = json.load(open(e + "/review_yakki.json")); z["直し"] = fix; z["わけ"] = "a\nb"; json.dump(z, open(e + "/review_yakki.json", "w")); r = j.go()
    ok(nm + " → " + name(e), name(e) == want); return json.load(open(e + "/script.json")), st(e)
c, q = sw([{"今の文": "だから、最初の方だけ見ます。", "新しい文": ["例えば、ポリソルベート。", "水と油を混ぜる成分です。"]}], {"中身": "だめ"}, "言い換えをそのまま入れて進む", "声"); ok("2文に分けて入った", [x["text"] for x in c["lines"]][2:4] == ["例えば、ポリソルベート。", "水と油を混ぜる成分です。"] and not q.get("stop"))
c, q = sw([{"今の文": "だから、最初の方だけ見ます。", "新しい文": "最初の方を見ます。"}], {"効き目": "だめ"}, "薬機法は、入れた後にもう一度見る", "薬機法と中身"); ok("前の答えでは通らない", c["lines"][2]["text"] == "最初の方を見ます。")
c, q = sw([{"今の文": "台本に無い文", "新しい文": "あ"}], {"中身": "だめ"}, "入れる所が無い直しは入れない", "薬機法と中身"); ok("台本は変わらない", c["lines"][2]["text"] == L[2][0])
c, q = sw([{"今の文": "だから、最初の方だけ見ます。", "新しい文": "これでシミが消えます。"}], {"中身": "だめ"}, "言い換えが使えない言葉なら入れない", "薬機法と中身"); ok("使えない言葉は台本に入らない", c["lines"][2]["text"] == L[2][0])
c, q = sw([{"今の文": "だから、最初の方だけ見ます。", "新しい文": "これでシミが消えます。"}, {"今の文": "今夜、1本だけ見てください。", "新しい文": "今夜、化粧水を1本、裏返して見てください。"}], {"中身": "だめ"}, "使えない直しが1つあっても、ほかの直しは入れて進む", "声"); ok("良い直しだけが台本に入り、使えない方は元のまま", [y["text"] for y in c["lines"]][2:4] == [L[2][0], "今夜、化粧水を1本、裏返して見てください。"] and any("入らなかった直しがある" in y for y in q["note"]))
for kd, u, want in [("blog", "https://visis.jp/blogs/visis-de-beauty/x", "blog"), ("skinbook", "https://visis.jp/pages/skin-book-53", "skinbook"), ("skinbook", "https://visis.jp/blogs/visis-skin-book/ch7", "skinbook"), ("talk", "https://visis.jp/blogs/visis-skin-book/ch7", "skinbook"), ("talk", "https://visis.jp/blogs/visis-de-beauty/x", "blog"), ("talk", "https://visis.jp/", "home"), ("song", "https://visis.jp/pages/visis-natural-skin-revitalization-method", "home")]:
    ok(f"終わりの案内 {kd} {u[16:40]} → {want}", J(run.new(kd, u)).where() == want)
c = json.load(open(d + "/script.json")); ok("終わりに声で案内する", c["lines"][-1]["text"] == run.GO["blog"][0] and [x["text"] for x in c["lines"]].count(run.GO["blog"][0]) == 1)
import re; ok("1本で完結しない言い方を見つける", all(re.search(run.SERIES, x) for x in ("続きは次の動画で", "前回の話です", "第3話", "また明日")) and not any(re.search(run.SERIES, x) for x in ("肌図鑑の第53章です", "まだ知らない事", "次に、手を洗います")))
c, q = sw([{"今の文": "だから、最初の方だけ見ます。", "新しい文": "だ" * 47}], {"中身": "だめ"}, "長すぎる言い換えは入れない", "薬機法と中身")
c, q = sw([{"今の文": L[0][0], "新しい文": "化粧品の成分表に、見分ける目印があります。"}], {"フック": "だめ"}, "フックの形が少し違うだけなら、言い換えを入れて進む", "声")
e = run.new("blog", "https://visis.jp/blogs/visis-de-beauty/x"); script(e); j = J(e); j.s["at"] = run.STAGES.index("台本のチェック"); j.s["stop"] = "x"; j.st_薬機法と中身 = lambda: (_ for _ in ()).throw(run.Wait("待つ"))
ok("止まった所から続けられる", j.go() == 3 and j.again() == 0 and name(e) == "薬機法と中身"); j.s["stop"] = "y"; ok("続けるのは1回だけ", j.again() == 3)
e = run.new("blog", "https://visis.jp/blogs/visis-de-beauty/x"); json.dump({"印": "a"}, open(e + "/ask_yakki.json", "w")); json.dump({"印": "b"}, open(e + "/review_yakki.json", "w"))
W = lambda: subprocess.run([sys.executable, K + "/run.py", "wait", e, "yakki"], capture_output=True, text=True, env={**os.environ, "VISIS_WAIT": "2"}).stdout
ok("古い答えでは進まない", "まだ" in W()); json.dump({"印": "a"}, open(e + "/review_yakki.json", "w")); w = W(); ok("答えが置かれたら、そのまま次の段へ", "まだ。同じ" not in w and "【" in w)
now = D.datetime(2027, 1, 5, 9, 0); ok("投稿の設定を聞く", "アカウント" in post.nxt(now)[1])
for v, w in [("使用者", True), ("line=あ", True), ("instagram=", True), ("instagram=使用者,x=@siyosya", False)]: ok(f"投稿先の形 {v} → {'だめ' if w else '覚える'}", bool(settings.check("account", v)) == w)
for a in [("see", "見る"), ("account", "instagram=使用者,x=@siyosya", "blog"), ("every_days", "2", "blog"), ("time", "08:00", "blog")]: settings.put(*a)
r, w = post.nxt(now); ok("見ていない動画は出ない", r is None and "まだ見ていない動画が" in w)
PS = lambda *a: subprocess.run([sys.executable, K + "/post.py", *a], capture_output=True, text=True); _w = PS("look").stdout; ok("見せる物が一覧に出る", "final.mp4" in _w and "#PR" in _w)
for _p, _x in post.items(): PS("ok", _p, "いいよ")
ok("見た後は、一覧に出ない", "まだ見ていない動画は無い" in PS("look").stdout); _p = post.items()[0][0]; _x = json.load(open(_p)); _c0 = _x["caption"]; _x["caption"] = "違う文" + _c0; post.save(_p, _x); ok("見た後に文が変わったら、もう一度見せる", _p in PS("look").stdout); _x["caption"] = _c0; post.save(_p, _x)
r, w = post.nxt(now); ok("投稿する物が出る", bool(r) and "#PR" in r["caption"] and "ref=A1B2C3" in r["caption"]); ok("時刻の前は出ない", post.nxt(now.replace(hour=7))[0] is None)
v = d + "/final.mp4"; shutil.copy(v, T + "/keep.mp4"); open(v, "ab").write(b"x"); ok("合格の後に変えた動画は、いいよと言っても出ない", (post.nxt(now)[0] or {}).get("file") != r["file"] and PS("ok", r["file"], "いいよ").returncode == 1); settings.put("see", "見ない"); ok("合格の後に変えた動画は、見ない設定でも出ない", "変わって" in post.nxt(now)[1]); settings.put("see", "見る"); shutil.copy(T + "/keep.mp4", v)
p = r["file"]; x = json.load(open(p)); x["posted"] = "2027-01-04T08:00:00"; json.dump(x, open(p, "w"), ensure_ascii=False); shutil.copy(p, p.replace(".json", "b.json")); y = json.load(open(p)); y["posted"] = None; json.dump(y, open(p.replace(".json", "b.json"), "w"), ensure_ascii=False)
ok("2日に1回を守る", post.nxt(now)[0] is None and post.nxt(now + D.timedelta(days=1))[0] is not None)
# ---- 置き場（GitHub）から新しくなるか、切れても止まらないか、手元の中身が変えられたら止まるか
import functools, http.server, threading
_new, _me = T + "/okiba", T + "/mine"; [shutil.copytree(K, x, ignore=shutil.ignore_patterns("work", "__pycache__", "my-*")) for x in (_new, _me)]
open(_new + "/data/moto.md", "a").write("\n新しい決まり"); subprocess.run([sys.executable, _new + "/verify.py", "--write"], capture_output=True)
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
import tarfile as _tar
with _tar.open(_new + "/pack.tgz", "w:gz") as _tt: [_tt.add(_sd + "/" + b, "kit-articles/" + b) for b in ("visis-skin-book", "visis-de-beauty")]
_sv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Q, directory=_new)); threading.Thread(target=_sv.serve_forever, daemon=True).start()
_en = {**os.environ, "VISIS_KIT_URL": f"http://127.0.0.1:{_sv.server_port}/files.json", "VISIS_WORK": T + "/w2", "VISIS_SHELF_PACK": "PACK", "VISIS_SHELF_DIR": T + "/shelf2", "no_proxy": "127.0.0.1"}; _en["VISIS_SHELF_PACK"] = _en["VISIS_KIT_URL"].replace("files.json", "pack.tgz"); _run = lambda *a: subprocess.run([sys.executable, _me + "/run.py", *a], capture_output=True, text=True, env=_en)
_o = _run("nap", "0"); ok("途中の命令は、置き場を見に行かない", _o.returncode == 0 and "新しい決まり" not in open(_me + "/data/moto.md").read())
_o = _run("new", "blog", S); ok("新しい動画を始める時に、置き場の新しい物に変わる", "自動で取り直しました" in _o.stdout and "新しい決まり" in open(_me + "/data/moto.md").read())
ok("その時に、記事の棚も丸ごと手元に来る", os.path.exists(T + "/shelf2/visis-skin-book/index.json") and os.path.exists(T + "/shelf2/checked") and glob.glob(T + "/shelf2/visis-skin-book/p-*.jpg"))
open(_new + "/data/moto.md", "a").write("\n2つ目"); subprocess.run([sys.executable, _new + "/verify.py", "--write"], capture_output=True); _o = _run("new", "blog", S); ok("1週間は、始める時も外を見に行かない", "2つ目" not in open(_me + "/data/moto.md").read() and "取り直しました" not in _o.stdout)
_o = _run("update"); ok("「新しくして」と言われたら、すぐ新しくなる", "2つ目" in open(_me + "/data/moto.md").read() and "新しくしました" in _o.stdout); os.utime(T + "/shelf2/checked", (1, 1))
open(_me + "/hook.py", "a").write("#"); _o = _run("nap", "0"); ok("手元の中身が変えられたら、取り直して続ける", _o.returncode == 0 and not open(_me + "/hook.py").read().endswith("#"))
_sv.shutdown(); _sv.server_close(); _o = _run("new", "blog", S); ok("置き場を見られない時は、古い道具のまま作らずに止まる", _o.returncode == 3 and "許可する" in _o.stdout and "次にする事" not in _o.stdout); _o = subprocess.run([sys.executable, K + "/run.py", "new", "blog", S], capture_output=True, text=True, env={**os.environ, "VISIS_KIT_URL": ""}); ok("「今の道具のままでいい」と言われた時は、進む", "次にする事" in _o.stdout)
_o = subprocess.run([sys.executable, _me + "/verify.py", "--quick"], capture_output=True, text=True, env=_en); ok("最初の確かめは、置き場につながらなくても通る", "全部合格" in _o.stdout)
open(_me + "/hook.py", "a").write("#"); _o = _run("nap", "0"); ok("中身が変えられていて、取り直せない時は止まる", _o.returncode == 3)
# ---- 歌：曲をもらって、前と後ろを切り、最後まで通す
import v6_heard, soundfile as _sf
_g = v6_heard.match(["アイウエオ", "カキクケコ"], "アイウエオララカキクケコ", [i * 1.0 for i in range(12)]); ok("歌：聞き取りから、行の始まりが分かる", _g == [(0.0, 1.0), (7.0, 1.0)])
_q = lambda s, r=.8, n=6: v6_heard.check_song([(i * 3.0, r) for i in range(n)], ["あ"] * n, [i * 3.0 + (s if i == 2 else .4) for i in range(n)])
ok("歌：3秒ずれた行は止まり、0.4秒の差は通す", len(_q(3)) == 1 and "遅い" in _q(3)[0] and "早い" in _q(-3)[0] and not _q(.4)); ok("歌：歌詞と違う曲は止まる", "合っていない" in _q(.4, .3)[0])
ok("歌：歌に無い行は止まる", any("歌に無い" in b for b in v6_heard.check_song([(i * 3.0, .9 if i else .1) for i in range(6)], ["あ"] * 6, [i * 3.0 for i in range(6)])))
try: v6_heard.check_song([(None, .8)] * 6, ["あ"] * 6, [0] * 6); ok("歌：時刻が分からない時は合格にしない", False)
except RuntimeError: ok("歌：時刻が分からない時は合格にしない", True)
_ct, _la, _ld = align.char_times, v6_heard.lines_at, __import__("common").load_audio; sys.modules["common"].load_audio = lambda p: np.zeros(16000 * 30, "f4")
_n = [0]
def _fake(au, t):
    _n[0] += 1
    return ([1., 2, 3, 4, 5, 6, 20, 21], [1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 20.5, 21.5]) if _n[0] == 1 else ([.4, 1.4], [.9, 1.9])
align.char_times = _fake; v6_heard.lines_at = lambda au, s: [(1.1, 1), (3.2, 1), (12.0, 1), (20.1, 1)]
a_, b_ = align.song_times("x", ["ああ", "いい", "うう", "ええ"]); ok(f"歌：間奏で当て間違えた行だけ、当て直す {a_}", [round(x, 1) for x in a_] == [1, 2, 3, 4, 12, 13, 20, 21] and _n[0] == 2)
align.char_times, v6_heard.lines_at, sys.modules["common"].load_audio = _ct, _la, _ld
settings.put("kinds", "blog,song"); settings.put("character", "20代の女性", "song"); ok("歌の設定に、声と音楽は聞かない", not settings.missing(settings.load(), "before"))
SL = ["成分表は、飾りじゃない", "多い順だと、誰も知らない", "小さい字でも、怖くない", "前の方だけ、見ればいい", "裏に返して、読んでいく", "一番前は、水が続く", "後ろに行けば、量が引く", "その次に来る、長い名", "買う前に見る、裏の文字", "肌の答えは、そこにある", "順番だけで、中身が分かる", "迷った時は、裏を見る"]
SC = {"1": dict(type="show", cut="手元", do="棚の白い容器を1本、手が取っている"), "3": dict(type="sing", shot="人の引き", show="夜の部屋で歌う"), "5": dict(type="show", cut="手元", do="手の甲に、指で化粧水をのばしている"), "7": dict(type="sing", shot="顔の寄り", show="朝の庭で歌う"), "9": dict(type="show", cut="手元", do="腕の上を、水がさらさら流れている"), "11": dict(type="show", cut="手元", do="両手の上で、白い泡をころがしている")}
sg = run.new("song", S); J(sg).go(); _t0 = open(sg + "/task_script.txt").read(); ok("悪く言う時の言い方は、話す動画と歌で同じ1文", run.WARUI in _t0 and run.WARUI in open(d + "/task_script.txt").read()); ok("ラップと言われていなければ、ラップの決まりは出ない", "ラップ" not in _t0); ok("歌の台本の頼みは、歌詞だけで、図も絵も頼まない", "書くのは歌詞だけ" in _t0 and "友だちに話すように" not in _t0 and "figs.jpg" not in _t0)
SL2 = ["成分表の字は、小さくて見ない", "箱の表だけ、眺めて買いたい", "裏に書いてる、名前は固い", "読まずに塗れば、中身は見えない", "並びの順番が、量を教える", "多い物から、前に見える", "後ろの方ほど、わずかに添える", "知ってる人だけ、違いを数える", "順番ひとつで、答えが分かる", "名前を追うより、量で分かる", "箱を裏返せば、すぐに見つかる", "選ぶ目が育ち、毎日が変わる"]
def songscript(ls, *more): script(sg, [(x, None) for x in ls], title="PR 成分表の歌"); c = json.load(open(sg + "/script.json")); [c.pop(k, 0) for k in ("hooks", "head", "lines")]; c["drafts"] = [{"story": ["a", "字を見ないのは、小さいから", "c"], "lines": [{"text": x, "from": f"歌の文その{i}です。"} for i, x in enumerate(q)]} for q in (ls, *more)]; json.dump(c, open(sg + "/script.json", "w"), ensure_ascii=False)
_ly = lambda ls: "\n".join(run.Job.lyric(None, ls)); ok("良い歌詞は通る " + _ly(SL), not _ly(SL))
ok("OKをもらった歌の韻は通る", not [b for q in (["答えたい", "入ってないかい", "足りない", "ちゃんと見なさい"], ["バリアが泣く", "ダメージが付く", "汚れはほどく", "力が効く"], ["悪夢が再来", "信じた時代", "危険のサイン", "もうバイバイ"]) for b in run.Job.lyric(None, q) if "そろって" in b])
for nm, ls, w in [("短い歌詞", SL[:8], "行の数"), ("韻が無い", ["朝の光で、洗った顔", "夜の部屋に、残る息", "君の手から、消えたうつ", "遠い昔の、青い夢", *SL[4:]], "そろっていない"), ("同じ言葉の繰り返しだけ", ["バリアを溶かす", "ラメラを溶かす", "薄皮を溶かす", "遠い昔の、青い夢", *SL[4:]], "そろっていない"), ("長い行", [SL[0] + "と本当に思っているんだ", *SL[1:]], "長さが違う")]:
    ok(f"歌詞の検査：{nm} → 止まる", w in _ly(ls))
songscript(SL); _c9 = json.load(open(sg + "/script.json")); _c9["drafts"][0]["story"][1] = "流動性は大きさで変わる"; json.dump(_c9, open(sg + "/script.json", "w"), ensure_ascii=False); _o9 = _io.StringIO()
with __import__("contextlib").redirect_stdout(_o9): _r9 = J(sg).mite()
ok("わけが、つかみの出来事の理由になっていない歌詞は止まる", _r9 == 1 and "話の順" in _o9.getvalue())
songscript(SL[:6], SL[:6]); ok("歌詞が短すぎると止まる", J(sg).mite() == 1 and len(json.load(open(sg + "/script.json"))["drafts"]) == 2); songscript(SL, [*SL[:4], *SL2[4:]]); ok("似すぎた案は落として、1案でも残れば進む", J(sg).mite() == 0 and len(json.load(open(sg + "/script.json"))["drafts"]) == 1); songscript(SL2, SL[:6], SL); J(sg).go(); _q = json.load(open(sg + "/ask_yakki.json")); ok("見る担当に、言っていい効き目の一覧が届く", "肌を整える" in _q["言っていい効き目"]); ok("歌詞を見る担当に、絵の項目を頼まない", review.MEAN not in _q["項目"] and "場面ごと" not in _q["答え方"])
json.dump({"印": _q["印"], "見た担当": "歌を見る担当", "一番良い案": "2", "結果": {i: "合格" for i in _q["項目"]}, "要約": {"A": "a", "B": "b"}}, open(sg + "/review_yakki.json", "w"), ensure_ascii=False); ok("歌詞を1行ずつ答えていなければ、見た事にしない。同じ歌詞を2回は見させない", "4行ずつ" not in _q["答え方"] and "直し" not in _q["答え方"] and review.read("yakki", [sg + "/script.json"], sg, "進める役")[0].startswith("まだ見ていない"))
answer(sg, "yakki", who="歌を見る担当", best="9"); ok("選んだ案の番号が無ければ、見た事にしない", "番号が無い" in review.read("yakki", [sg + "/script.json"], sg, "進める役")[0])
_z = sg + "_w"; shutil.copytree(sg, _z)
_rd = lambda **k: (answer(_z, "yakki", who="歌を見る担当", **k), " ".join(review.read("yakki", [_z + "/script.json"], _z, "進める役")))[1]
ok("歌詞が記事と合っていれば通る", not _rd()); ok("つかみの行は、暮らしの場面でよい", not _rd(one={2: {"記事の文": "暮らしの場面"}}))
for nm, k, w in [("何の話かの言葉が無い行（長く乗るほど潤いが逃げる）", dict(one={6: {"何が": "無い"}}), "前の2行にも無い"), ("正しい事を並べただけの歌", dict(story="いいえ"), "並べただけ"), ("つかみの出来事のわけが、歌詞に無い", dict(why="無い"), "並べただけ"), ("わけの行を、暮らしの場面と言い逃れる", dict(one={6: {"記事の文": "暮らしの場面"}}), "写しか"), ("1行でも記事と意味が違う（ダメージ → 傷が増える）", dict(one={6: {"同じ": "いいえ", "行の意味": "傷の数が増える"}}), "傷の数が増える"), ("ふつうの日本語でない行", dict(one={1: {"日本語": "おかしい"}}), "ふつうの日本語でない"), ("歌の言いたい事が、記事と違う", dict(same="いいえ"), "歌は「成分表」"), ("記事に無い文を、写したと書いた", dict(one={3: {"記事の文": "記事のどこにも無い文です"}}), "まだ見ていない（1行ずつの 3"), ("1行ずつの答えが抜けた", dict(one={12: {"同じ": ""}}), "まだ見ていない（1行ずつの 12"), ("記事の一番言いたい事を、作文した", dict(top="記事のどこにも無い文です"), "まだ見ていない（記事の一番"), ("違う行を写した", dict(one={2: {"行": "別の行"}}), "まだ見ていない（1行ずつの 2"), ("記事より強い言い方（負担になる → 壊す）", dict(one={5: {"強さ": "記事より強い"}}), "より強い言い方"), ("強さの答えが抜けた", dict(one={5: {"強さ": ""}}), "まだ見ていない（1行ずつの 5")]:
    ok(f"歌詞と記事の見比べ：{nm} → 止まる", w in _rd(**k))
_ky = "良い成分より、守るが先だ|朝の手の甲、見比べてみる|片方に塗り、片方と比べる|違いは自分の、目で確かめる|バリア機能は、表面にある|壊れてしまえば、傷が増える|良い成分でも、傷にもなる|足すのは後で、順番がある|朝の光の下で、並べて見る|片方だけ塗り、違いを見る|足すより先に、守ると決める|守るが答えと、肌で分かる".split("|")
_b = _ly(_ky); ok("1月1日の歌詞は、「守るが先だ」「守るが答え」で止まる", "「守る事が」" in _b and _b.count("縮め方") == 2 and not any("縮め方" in _ly([y] * 12) for y in ("塗るのが、近道になる", "洗うが、乾いてしまう", "守る事が、答えになる", "足すより先に、守ると決める")))
_b = _ly("乾きのわけは、バリアにある|ケアしてもなお、乾きが残る|くすみもシミも、同じに重なる|同じだからと、流してしまう|わけは作り方、配合にあった|界面活性剤が、負担をかける|pH調整剤も、負担が増える|薄皮のバリアは、壊れやすくなる|卵の薄皮を、そっと守る|負担をかけず、優しく育てる|足すより守るを、大切と知る|バリアを守るが、圧倒的に大切".split("|")); ok("「、」をはさんだ縮め方（守るを、大切と知る／守るが、圧倒的に大切）も止まる", _b.count("縮め方") == 2)
_ex = re.findall("例：([^）]*)）", "".join(__import__("hook").KIND.values())) + [run.prompts.MIHON, run.RHYME[True], run.LYRIC[run.LYRIC.index("見本"):run.LYRIC.index("**歌い出し")]]
ok("ひな形の見本は、美容の話でなく、自分の決まりにも触れない", len(_ex) == 8 and not re.search("肌|化粧|バリア|洗顔|シミ|カプセル|水分", "".join(_ex)) and not __import__("v7_words").check(_ex[:5]))
_rp = "0.02ミリだけ、バリアは薄い|片手だけに塗り、見比べたい|朝に手を洗い、太陽で見たい|広告でなく、自分の目が頼り|合成界面活性剤、薄皮を壊す|乳化する働き、薄皮を壊す|配合のしかたが、負担を増やす|薄皮壊れれば、効果はマイナス|成分より先に、バリアを守る|手の甲同士を、目で確かめる|太陽の下で、違いを見つめる|バリアを守ることが、答えになる".split("|"); _b = "\n".join(run.Job.lyric(None, _rp, True))
ok("ラップは、「る」だけの韻では止まる", "9行目からの4行で、韻が" in _b and "9行目からの4行で、韻が" not in _ly(_rp) and not [b for b in run.Job.lyric(None, ["悪夢が、再来", "信じた、時代", "危険の、正体", "もう、バイバイ"], True) if "そろって" in b])
_w1 = "乾く肌こそ守るバリアが大切|ケアをしても乾くばかり|シミやくすみも悩みは尽きない|みんな同じで当たり前みたい|合成界面活性剤が肌の負担になる|その薄さに負担が重なる|バリアが壊れれば効果はマイナス|良い成分でもマイナスに転ぶ|片方の手の甲だけに塗ろう|もう片方の甲と見比べよう|太陽の下で両手を並べよう|バリアを守る方が足すより大事".split("|")
ok("決まりの多さで落ちていた歌詞が通る（「、」が無い、「う」で終わる行、同じ言葉）" + str(run.Job.lyric(None, _w1, True)), not run.Job.lyric(None, _w1, True) and not __import__("hook").weak("足すほど良くなる、それは逆だ"))
_f = ["朝の光で、洗った顔", "夜の部屋に、残る息", "君の手から、消えたうつ", "遠い昔の、青い夢"]; songscript([*_f, *SL[4:]], [*_f, *SL2[4:]]); _j = J(sg); _r1 = _j.mite(); _j.s["fix"]["台本のチェック"] = ["a", "b"]; ok("韻が2回だめでも、止まらずに見る担当へ進む", _r1 == 1 and _j.mite() == 0)
songscript(SL2, SL[:6], SL); J(sg).go()
answer(_z, "yakki", who="歌を見る担当", one={3: {"日本語": "おかしい"}}); J(_z).go(); _t = open(_z + "/task_naosu.txt").read(); ok("だめな行があれば、その行だけを1回直す", name(_z) == "薬機法と中身" and "だめと言われた行だけを書き直す" in _t and not st(_z).get("stop"))
_c3 = json.load(open(_z + "/script.json")); _c3["drafts"][1]["lines"][2]["text"] = "小さい字だから、誰も見ない"; json.dump(_c3, open(_z + "/script.json", "w"), ensure_ascii=False); J(_z).go(); answer(_z, "yakki", who="歌を見る担当", one={3: {"日本語": "おかしい"}}); _o = subprocess.run([sys.executable, K + "/run.py", "go", _z], capture_output=True, text=True).stdout; ok("1回直してもまだ気になる行は、止めずに、使用者に歌詞と一緒に見せる " + name(_z), name(_z) == "声" and not st(_z).get("stop") and "気になった所" in _o and "誰も見ない" in _o)
shutil.rmtree(_z); shutil.copytree(sg, _z); answer(_z, "yakki", who="歌を見る担当", r={"病気や悩み": "だめ"}); J(_z).go(); _c3 = json.load(open(_z + "/script.json")); _c3["drafts"][1]["lines"][2]["text"] = "小さい字だから、誰も見ない"; json.dump(_c3, open(_z + "/script.json", "w"), ensure_ascii=False); J(_z).go(); answer(_z, "yakki", who="歌を見る担当", r={"病気や悩み": "だめ"}); J(_z).go(); ok("薬機法は、直しても、だめなら必ず止める", bool(st(_z).get("stop"))); shutil.rmtree(_z)
ok("投稿文の、薬の言い方は止まる", all(__import__("v7_words").check([t]) for t in ("バリア機能の回復", "ターンオーバーの正常化")))
answer(sg, "yakki", who="歌を見る担当"); J(sg).go()
_c2 = json.load(open(sg + "/script.json")); ok("見る担当が選んだ案だけが残る", "drafts" not in _c2 and [x["text"] for x in _c2["lines"]] == SL)
_z = sg + "_e"; shutil.copytree(sg, _z); open(_z + "/figs.txt", "w").write("なし"); _ln = lambda *a: subprocess.run([sys.executable, K + "/run.py", "lyric", _z, *a], capture_output=True, text=True).stdout; _ln("3=小さい字だから、誰も見ない"); _q = json.load(open(_z + "/ask_yakki.json")); _t = [x["text"] for x in json.load(open(_z + "/script.json"))["lines"]]
ok("使用者が1行だけ直したら、その行だけを見る", name(_z) == "薬機法と中身" and _t[2] == "小さい字だから、誰も見ない" and "3「小さい字だから" in _q["決まり"] and "1「" not in _q["決まり"])
_r = json.load(open(_z + "/review_yakki.json")); _r["印"] = _q["印"]; _r["一番良い案"] = "1"; _r["見た担当"] = "別の担当"; _r["1行ずつ"] = {"3": {**_r["1行ずつ"]["3"], "行": _t[2]}}; json.dump(_r, open(_z + "/review_yakki.json", "w"), ensure_ascii=False); J(_z).go()
ok("直した行が合格なら、もう聞かずに曲へ進む", name(_z) == "声" and os.path.exists(_z + "/suno.txt") and "誰も見ない" in open(_z + "/suno.txt").read() and not st(_z).get("okd")); ok("行の番号が違えば、直さない", "直せない" in _ln("13=あ")); shutil.rmtree(_z)
ok("歌詞は、使用者が「いいよ」と言うまで、曲を頼まない", name(sg) == "声" and not os.path.exists(sg + "/suno.txt")); subprocess.run([sys.executable, K + "/run.py", "lyric", sg], capture_output=True)
ok("頼みの文は仕様書の形で、相手のふるまいを縛る言葉を入れない", not re.search("とだけ返す|見直さない|頼みの文は変えず", open(K + "/run.py", encoding="utf-8").read().split('# 頼みの文は、仕様書の形')[0] + open(K + "/run.py", encoding="utf-8").read().split("ME = ", 1)[1]))
_w = d + "_w"; shutil.copytree(d, _w); _sw = st(_w); _sw["at"] = run.STAGES.index("薬機法と中身"); _sw["ok"] = {}; _sw["swap"] = 0; json.dump(_sw, open(_w + "/state.json", "w")); os.remove(_w + "/review_yakki.json"); J(_w).go(); _wr = lambda: review.read("yakki", [_w + "/script.json"], _w, "進める役"); _wt = json.load(open(_w + "/script.json"))["lines"][2]["text"]
answer(_w, "yakki"); ok("全部の文が通じれば合格", not _wr()); answer(_w, "yakki", lost=("3",)); ok("通じない文に、直した文が無ければ、見た事にしない", "直した文が無い" in _wr()[0])
answer(_w, "yakki", who_=("3",)); _a = _wr(); ok("書き漏れは、見る担当がその場で分かる", "直した文が無い" in J(_w).lack("yakki") and subprocess.run([sys.executable, run.HERE + "/run.py", "see", _w, "yakki"], capture_output=True).returncode == 1); answer(_w, "yakki", like={"3": "ドア＝ラメラ"}); ok("何が、と例えの中身が台本に無い文は、合格と書いてあっても止まる", "直した文が無い" in _a[0] and "直した文が無い" in _wr()[0])
answer(_w, "yakki", cut=("3",)); ok("前の文と話が切れた文も、直した文が無ければ、見た事にしない", "直した文が無い" in _wr()[0])
answer(_w, "yakki", lost=("3",), fix=[{"今の文": _wt, "新しい文": "だから成分表は、量が多い最初の方だけを見ます。"}]); _wb = _wr(); _jw = J(_w); _jw.st_薬機法と中身(); ok("聞いて何の事か分からない文は止まり、言い直した文に入れ替わって進む " + str(_wb), any(b.startswith("つながり") and "何の事か分からない" in b for b in _wb) and "量が多い最初の方" in open(_w + "/script.json").read())
shutil.rmtree(_w)
_gv = run.Job(sg); ok("長い頼みの文は、画面に出さずにファイルに置く", "秘密の文" not in _gv.give("x", "秘密の文") + _gv.give("review_x", "秘密の文", see=True) and "秘密の文" in open(sg + "/task_x.txt").read() and "task_review_x.txt" in _gv.give("review_x", "秘密の文", see=True)); os.remove(sg + "/task_x.txt"); os.remove(sg + "/task_review_x.txt")
ok("道具の出力は、命令でなく「使用者に聞く」の形にそろえる（安全チェックで止まらない）", not re.search("使用者に(、|伝える|こう)|そのまま見せる", open(K + "/run.py", encoding="utf-8").read()))
ok("歌詞ができたら、曲を待つ（" + name(sg) + "）", name(sg) == "声" and os.path.exists(sg + "/suno.txt") and [len(x.split("\n")) for x in open(sg + "/suno.txt").read().split("\n\n")] == [5, 5, 5] and "[Chorus]" in open(sg + "/suno.txt").read())
_tt = np.arange(48000 * 50) / 48000; _x = (.1 + .3 * (np.sin(_tt * 2) > 0)) * np.sin(_tt * 2 * np.pi * (300 + 40 * np.sin(_tt * 5))); _sf.write(sg + "/song.wav", _x, 48000)
_N = sum(len(run.split.norm(t)) for t in SL)
align.song_cut.__defaults__ = (None, lambda p, s: ([10 + i * .28 for i in range(_N)], [10.25 + i * .28 for i in range(_N)]), lambda p: False)
J(sg).go(); ok("曲ができてから、時刻と一緒に場面を頼む", name(sg) == "テロップ" and "秒 成分表は、飾りじゃない" in open(sg + "/task_scenes.txt").read())
json.dump({"1": SC["1"]}, open(sg + "/song_scenes.json", "w"), ensure_ascii=False); J(sg).go(); ok("長すぎる場面は、決め直しになる", "場面が長い" in open(sg + "/task_scenes.txt").read() and name(sg) == "テロップ")
json.dump({**SC, "5": dict(type="show", cut="しくみ", do="薄い膜が1枚、上から押されて破れかけている")}, open(sg + "/song_scenes.json", "w"), ensure_ascii=False); J(sg).go(); ok("「しくみ」に、どう起きるか（move）が無ければ止まる", "move が無い" in open(sg + "/task_scenes.txt").read())
json.dump(SC, open(sg + "/song_scenes.json", "w"), ensure_ascii=False); J(sg).go(); ok("絵を描く前に、場面を歌詞と1行ずつ見比べる", name(sg) == "テロップ" and len(json.load(open(sg + "/ask_scenes.json"))["答え方"]["1行ずつ"]) == 12 and "wait" in run.Job(sg).give("review_scenes", "x", see=True) and not glob.glob(sg + "/stills/*"))
seen(sg, who="進める役"); J(sg).go(); ok("場面を決めた担当の答えでは進まない", name(sg) == "テロップ")
_h0 = open(sg + "/ask_scenes.json").read(); seen(sg, (1, 2)); J(sg).go(); _t = open(sg + "/task_scenes.txt").read(); ok("物が違う絵（丸い玉）は、描く前に決め直し", name(sg) == "テロップ" and "絵は「丸い玉が、置いてある」" in _t and "裏を見る手" in _t and not os.path.exists(sg + "/orders.json"))
_z = sg + "_s"; shutil.copytree(sg, _z)
for _i in range(4):
    json.dump({**SC, "3": {**SC["3"], "show": f"部屋{_i}で歌う"}}, open(_z + "/song_scenes.json", "w"), ensure_ascii=False); J(_z).go(); st(_z).get("stop") or (seen(_z, (1,)), J(_z).go())
ok("場面は、2回直したら行き止まりにせずに進む", not st(_z).get("stop") and name(_z) != "テロップ" and "歌の場面" in str(st(_z).get("note"))); shutil.rmtree(_z)
seen(sg); J(sg).go(); _v = run.join.dur(sg + "/voice.wav"); _sb = json.load(open(sg + "/subs.json")) if os.path.exists(sg + "/subs.json") else [{"start": 99}]
ok(f"歌の前と後ろを切り、3秒以内に歌い出す（{_v:.1f}秒、{_sb[0]['start']:.1f}秒から）{name(sg)}", abs(_v - (_N * .28 + 1.9)) < .3 and _sb[0]["start"] < 1 and name(sg) == "止まった絵")
_z = sg + "_z"; shutil.copytree(sg, _z); _j = J(_z); _j.s["at"] = run.STAGES.index("チェック1"); _j.tool = lambda *a: (_ for _ in ()).throw(run.Bad("[不合格] 9 声と台本\n 歌が、歌詞と合っていない")); _j.go(); ok("曲がだめな時は、歌詞はそのままで、別の曲をもらう", name(_z) == "声" and os.path.exists(_z + "/old_song.wav") and not os.path.exists(_z + "/voice.wav") and "scene" not in json.load(open(_z + "/script.json"))["lines"][0] and not st(_z).get("stop"))
clips(sg); J(sg).go(); _q = json.load(open(sg + "/ask_stills.json")); _n = _q["答え方"]["場面ごと"]; ok("歌は、絵ができた後に、歌詞と1場面ずつ見比べる", review.MEAN in _q["項目"] and review.CLEAR not in _q["項目"] and _n and all(json.load(open(sg + "/scenes.json"))[int(i) - 1]["type"] == "show" for i in _n) and "場面の直し" not in _q["答え方"] and review.SHOWN in _q["決まり"])
_z = sg + "_n"; shutil.copytree(sg, _z); J(_z).go(); answer(_z, "stills", no={next(iter(_n)): 1}, who="歌を見る担当"); J(_z).go(); ok("歌詞と違う絵が1つでもあれば、「合格」と書いてあっても作り直し", name(_z) == "チェック2" and "場面" in open(_z + "/task_naosu.txt").read()); shutil.rmtree(_z)
answer(sg, "stills", who="歌を見る担当"); J(sg).go(); ok("歌も、つないでチェック3まで進む " + name(sg), name(sg) == "チェック3" and os.path.exists(sg + "/final.mp4"))
answer(sg, "moved", who="歌を見る担当"); J(sg).go(); ok("歌も、最後まで通る " + name(sg), name(sg) == "終わり")
import common as _cm; _au, _vl = _cm.load_audio(sg + "/final.mp4"), run.join.dur(sg + "/voice.wav"); _rm = lambda a, b: float(np.sqrt((_au[int((_vl + a) * 16000):int((_vl + b) * 16000)] ** 2).mean()))
ok(f"歌の終わりの画面でも、曲が続いて、最後は静かに消える（{_rm(.2, 1.5):.3f} → {_rm(3.7, 4):.3f}）", _rm(.2, 1.5) > .02 and _rm(3.7, 4) < _rm(.2, 1.5) / 2)
ok("歌がまた始まる曲は、そこを使わない", align.song_tail(sg + "/song.wav", 30, sg + "/t.wav", lambda p: True) is None and not os.path.exists(sg + "/t.wav"))
settings.put("style", "韻を踏んだラップ、渋い大人の女性の声", "song"); _z = run.new("song", S); J(_z).go(); ok("ラップと言われたら、歌詞の頼みに韻の決まりが出る", "この歌はラップ" in open(_z + "/task_script.txt").read()); shutil.rmtree(_z)
_x = json.load(open(T + "/s.json")); _x["song"].pop("style"); json.dump(_x, open(T + "/s.json", "w"), ensure_ascii=False)
# ---- 歌の場面の長さと数がぶつからない
_m = lambda n, t, tail=0: J(sg).song_max([i * t for i in range(n)], n * t + tail)
ok("どんな行の数でも、6場面に分けられる", _m(12, 4.3, 2) == 10.7 and _m(12, 3.5) == 10 and _m(14, 3.6) <= 12 and _m(13, 3.85) <= 12)
# ---- いつも同じ人
Image.new("RGB", (720, 1280), (10, 20, 200)).save(T + "/char.png"); settings.face("song", T + "/char.png"); _px = lambda p: Image.open(p).convert("RGB").getpixel((5, 5))
_o = subprocess.run([sys.executable, K + "/run.py", "recast", sg], capture_output=True, text=True); ok("人を変えると、曲と歌詞はそのままで、場面から決め直す", name(sg) == "テロップ" and os.path.exists(sg + "/voice.wav") and not os.path.exists(sg + "/final.mp4") and not os.path.exists(T + "/stock/" + os.path.basename(sg) + ".json") and "scene" not in json.load(open(sg + "/script.json"))["lines"][0])
json.dump({"1": SC["1"], "4": SC["3"], "7": SC["5"], "10": SC["7"]}, open(sg + "/song_scenes.json", "w"), ensure_ascii=False); J(sg).go(); seen(sg); J(sg).go(); ok("決めた人の絵を、そのまま基準に使う（新しく描かない）", name(sg) == "止まった絵" and _px(sg + "/base.png") == (10, 20, 200) and "base.png" in open(sg + "/task_make1.txt").read())
ok("歌の場面は10秒まで", max(x["end"] - x["start"] for x in json.load(open(sg + "/scenes.json"))) > 8.2); clips(sg, 8); J(sg).go(); ok("見る担当の一覧に、基準の絵も入る", Image.open(sg + "/sheet_stills.jpg").size[0] == 330 * 5 and "BASE" in open(sg + "/ask_stills.json").read()); answer(sg, "stills", who="歌を見る担当"); J(sg).go(); ok("8秒の動く絵が、10秒までの場面に合う " + name(sg), name(sg) == "チェック3"); answer(sg, "moved", who="歌を見る担当"); J(sg).go(); ok("作り直しも、最後まで通る", name(sg) == "終わり")
_y = sg + "_y"; shutil.copytree(sg, _y); clips(_y, 8); _b4 = run.Job(_y).files("stills"); _w = json.load(open(_y + "/song_scenes.json")); _w["4"]["show"] = "朝の庭で、両手を並べて歌う"; json.dump(_w, open(_y + "/song_scenes.json", "w"), ensure_ascii=False); open(_y + "/clips/old_01.mp4", "w").close(); J(_y).rescene(); seen(_y); J(_y).go(); _st, _cl = run.Job(_y).files("stills"), run.Job(_y).files("clips")
ok("歌の1場面だけ変えると、その絵だけ作り直し、曲とほかの絵は使い回す " + name(_y), name(_y) == "止まった絵" and _st[1] is None and _cl[1] is None and all(_st[i] and _cl[i] for i in (0, 2, 3)) and os.path.exists(_y + "/voice.wav") and run.Job(_y).left([2]) == [2])
ok("歌の見出しは、歌い出しの1行の両方が出る", json.load(open(_y + "/scenes.json"))[0]["head"] == ["成分表は", "飾りじゃない"] and _h.rows("ブランドより、信頼は中身") == ["ブランドより", "信頼は中身"])
settings.put("character", "50代の女性", "song"); ok("人の設定を変えたら、前の人の絵は使わない", settings.cast("song") is None and any(x.startswith("old_song") for x in os.listdir(settings.CAST)))
settings.put("look", "3Dアニメ", "song"); ok("絵の感じは、種類ごとに変えられる", run.Job(sg).set()["look"] == "3Dアニメ" and settings.load()["look"] == "模型")
align.song_cut.__defaults__ = (None, lambda p, s: ([10 + i for i in range(_N)], [10.5 + i for i in range(_N)]), lambda p: False)
try: align.song_cut(sg + "/song.wav", SL, sg + "/x.wav"); ok("長すぎる歌は止まる", False)
except ValueError: ok("長すぎる歌は止まる", True)
import check_post as _cp; _u = lambda q: _cp.url({"caption": "あ https://visis.jp/blogs/a/b?" + q}); ok("紹介コードの無いURLは投稿しない", _u("utm_source=evangelist") and not _u("utm_source=evangelist&ref=A1B2C3"))
import v7_words as _v7; ok("値段は言わない", all(_v7.check([t]) for t in ("今なら3,980円です", "20%割引")) and not _v7.check(["円を描くように塗ります"]))
settings.put("kinds", "blog"); settings.put("time", "00:00", "blog"); [os.remove(_p) for _p, _ in post.items()[1:]]
_p, _x = post.items()[0]; _x["posted"] = None; post.save(_p, _x); settings.put("ref", "ZZ99"); ok("紹介コードを変えたら、前のコードの動画は出ない", post.nxt(now)[0] is None and "まだ見ていない動画は無い" in PS("look").stdout); settings.put("ref", "A1B2C3")
_o = PS("next").stdout; ok("渡す文に、アカウントと、Xの短い文と、1回だけの決まりが入る", "「@siyosya」" in _o and "Xの文" in _o and "もう一度は出さない" in _o)
_o = PS("next").stdout; ok("答えが無いまま、もう一度動いても、同じ物を渡さない", "もう一度は出さない" in _o and "今出す動画" not in _o)
ok("違うサイトのURLは受け取らない", PS("done", _p, "instagram", "https://example.com/p/1").returncode == 1 and PS("done", _p, "youtube", "https://youtu.be/a").returncode == 1)
PS("done", _p, "instagram", "https://www.instagram.com/reel/abc/"); _o = PS("next").stdout; ok("片方だけ残っても、出した方は出さない", "の x。" in _o); PS("fail", _p, "x", "アカウントが違った"); _x = post.items()[0][1]; ok("結果が残り、同じ動画は二度と出ない", _x["done"]["x"].startswith("出せなかった") and "今出す動画" not in PS("next").stdout)
ok("Xの字の数え方", post.weight("PR あ\nhttps://visis.jp/blogs/visis-de-beauty/abc?ref=A1B2C3") == 3 + 2 + 1 + 23)
import contextlib, io, urllib.request as _ur
_sf, _uo = settings.FILE, _ur.urlopen; settings.FILE = T + "/start.json"
def st(*a):
    b = io.StringIO()
    with contextlib.redirect_stdout(b): run.start(list(a))
    return b.getvalue()
ok("使う人の言い方から、種類が分かる", [settings.kind_of(w) for w in ("歌の動画を作って", "音楽", "肌図鑑の動画を作って", "ブログの動画", "blog", "こんにちは")] == ["song", "song", "skinbook", "blog", "blog", None])
ok("種類を言わない時は、種類を聞く", "どの動画を作りますか" in st() and "どの動画を作りますか" in st("こんにちは"))
_q1 = st("歌の動画を作って"); ok("最初に聞くのは、紹介コード、出る人、背景の3つだけで、1回でまとめて聞く", all(w in _q1 for w in ("紹介コード", "出る人", "背景", "song.character=答え", "1. ", "3. ")) and "4. " not in _q1 and not re.search("テロップ|一言|音楽を|声を", _q1) and settings.load()["kinds"] == ["song"])
for _k, _v in dict(ref="A1B2C3", back="白と木").items(): settings.put(_k, _v)
settings.put("character", "40代の女性", "歌"); ok("聞かない設定は、決めてある物が入り、言われたら変わる", settings.load()["card_word"] == "肌のこと、知ろう" and settings.load()["color_now"] == "#FFE600" and not settings.put("color_now", "#00FFAA") and settings.load()["color_now"] == "#00FFAA")
_at = json.dumps([[f"話{i}", f"https://visis.jp/blogs/visis-de-beauty/a{i}"] for i in range(5)])
_ur.urlopen = lambda *a, **k: io.BytesIO(_at.encode()); _o = st("歌"); ok("設定がそろうと、記事を3つ出す。歌は Suno の事を先に伝える", _o.count("/visis-de-beauty/a") == 3 and "Suno" in _o and "Suno" not in st("歌", "x").split("どの話")[1])
ok("言った言葉の記事だけを出す", st("歌", "話4").count("/visis-de-beauty/a") == 1 and "/a4" in st("歌", "話4"))
_d = run.new("歌", "https://visis.jp/blogs/visis-de-beauty/a4?ref=A1B2C3"); ok("もう使った記事は出さない", run.Job(_d).k == "song" and "/a4" not in "".join(st("歌") for _ in range(12)))
def _no(*a, **k): raise OSError("x")
_ur.urlopen = _no; _wk, run.WORK = run.WORK, T + "/empty"; os.makedirs(run.WORK); run.time.sleep, _sl = (lambda s: None), run.time.sleep; _o = st("歌"); run.WORK, run.time.sleep = _wk, _sl; ok("記事の一覧が取れない時は、先に許可を押してもらい、だめならURLを聞く", "許可する" in _o and "URL" in _o); settings.FILE, _ur.urlopen = _sf, _uo
_vb = T + "/vt/bin"; os.makedirs(_vb); open(_vb + "/python", "w").write('#!/bin/sh\necho "専用 $@"\n'); os.chmod(_vb + "/python", 0o755); _ve = {**os.environ, "VISIS_VENV": T + "/vt"}; _base = os.path.join(sys.base_prefix, "bin", "python3")
ok("部品の専用の場所があれば、どの命令もそこで動かし直す", all(subprocess.run([_base, f"{K}/{f}.py", "x y"], capture_output=True, text=True, env=_ve).stdout == f"専用 {K}/{f}.py x y\n" for f in ("run", "setup", "verify", "voice", "settings", "post")))
ok("専用の場所が無ければ、そのまま動く", "専用" not in subprocess.run([_base, f"{K}/settings.py", "next"], capture_output=True, text=True, env={**_ve, "VISIS_VENV": T + "/nai"}).stdout)
shutil.copy(v, tempfile.gettempdir() + "/visis_last.mp4"); print("試験の間違い:", len(ng), ng); shutil.rmtree(T)
sys.exit(bool(ng))
