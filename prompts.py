# -*- coding: utf-8 -*-
"""指示文：種類と場面から、止まった絵と、動かす時の指示を作る。前の動画の指示は使わない。"""
import re
import board, photo

STILL = "止まった絵のままにしない。絵の中の人や物を増やさない。明るさを急に変えない。"
BACK = "容器の裏側を、カメラの正面に向ける。裏には、とても細い灰色の横線が、上から下まで20行ほどぎっしり並ぶ（成分表に見える。字は書かず、線だけ）。何も無い白い面にしない。"
BOTTLE = "容器が写る時は、どの場面でも同じ物：白くて中が見えない円い筒の形、白いふた、高さは手のひらくらい。透明にしない。ロゴや商品名は無い。"
CUT = "前の場面の続き。同じ人、服、場所、光のまま、"
PAPER = "カレンダー|手帳|ノート|新聞|雑誌|書類|カルテ|問診票|説明書|看板|ポスター"   # 絵に描くと、読めない字が出る物（1月2日、32章で2場面だめ）
BASE = "縦長 9:16。画面に文字、字幕、ロゴ、透かしを入れない。手の指は5本。鏡は入れない。"
LOW = "画面の一番下まで、写っている物と背景が、くっきりと、ふつうに見えている。端から端まで、同じ明るさと同じ濃さ。"   # 「ぼかさない、もやにしない」と書くと、逆にもやが出る（12月25日に3回）。してほしい事だけを書く
# しくみの絵の背景。部屋や机を付けると、どの話でも「居間の机に置いた模型」になり、もっさりして、言葉が伝わらない（1月2日）
PLAIN = "背景は、写っている物が引き立つ、明るく澄んだ1色だけ。部屋、家具、机、植物、手は写さない。"
# 背景は設定の back を、全部の場面に付ける。色、光、小物を、絵の型の文に固定で書かない（何を頼んでも同じ絵になる）
WORLD = "食べ物、薬、病院、機械は出さない。"
ROOM = {"白と木": "清潔で明るい朝の部屋。色は白、うすい青、木の色。小物は緑の葉"}   # 設定の「背景」。ここに無い言葉は、そのまま使う
BEAUTY = "VISISという化粧品ブランドの、美容の動画。"   # 人の場面には付けない：化粧品の話を足すと、頼んでいないコットンや容器を手に持つ
# 絵の感じ：設定の look を、全部の場面に同じように付ける。名前: (全体の感じ, 肌や細胞などのしくみの描き方)。ここに無い言葉（水彩画など）は、そのまま使う
LOOK = {"模型": ("本物の部屋と本物の人の写真。肌や体の中のしくみだけ、やさしい色の立体の模型", "やさしい色の立体の模型"),
        "リアル": ("本物をカメラで近くから撮った写真。肌はきめ、水はつや、細胞は透きとおった感じまで、本物らしい質感", "生の肉やむけた皮には見えない、半分透きとおって光る、図鑑の絵のようにきれいな立体")}
PEOPLE, WORKS, HANDS = "人の場面", "しくみ", "手元"                                              # 型に無い話は、何でもこれで見せる。do に、誰かが暮らしの中でしている事を書く
# 「しくみ」の書き方の見本。肌や化粧品の話にすると、そのまま写されて、何の話でも同じ絵になる（1月1日：「バリアは薄い」の絵が、見本の丸いカプセルになった）
MIHON = "畑の土を縦に切った断面。上の薄い層だけが乾いてひび割れ、下の厚い層は水を含んで黒い"
# 絵の型：説明の絵は、ここから選ぶ。名前: (どんな話の時, 絵の文, 動かす文)
CUTS = {
    WORKS: ("目に見えない小さな物、成分、体の中。do に、どんな形の物が、どう並んで、どうなっているかを書く。数や量、上がり下がりは、線や波にすると何の絵か分からないので、ここでは使わず、その元の食べ物や動きを「手元」か「人の場面」で見せて、数は board に出す", "{do}。画面いっぱいに大きく写し、手前から奥まで奥行きがある。やさしい色の立体の模型。横から光が当たり、つやと影がはっきり出る。", "その形のまま、中の物がゆっくり動く。"),
    HANDS: ("手でする事、手に持つ物の話（洗う、塗る、選ぶ、裏を見る、など）。do に、どんな物を、手がどうしているかを書く", "{do}。手と、その物だけを、近くから大きく。", "その動きを、ゆっくり続ける。"),
    PEOPLE: ("上に無い話の全部。気持ち、考え、運動、暮らし、今日やる事。place に場所、do に、人が何をしている所かを書く", "{who}が、{place}で、{do}。手に持つのは、今書いた物だけ。何をしている所か、ひと目で分かる。", "その動きを、ゆっくり続ける。口は閉じたまま。"),
}
SCENE = {
    "narrator": "語り部が1人。カメラを見て、口を閉じて、やさしい表情でほほえんでいる。話してはいない。",
    "sing": "人が1人、歌っている。顔、髪、服は、基準の絵のまま変えない。",
    "show": "人は出さない（手元だけは出してよい）。説明の絵だけ。{show} わかりやすい絵。紙や表を絵に入れない。",
    "all": "出る人が全員いる。横に並び、誰が誰かがはっきり分かる。",
    "one": "{who}だけが1人。",
    "product": "商品だけ。渡した写真の形、色、字をそのまま使う。作り変えない。",
}
# 語り部は口を動かさない：声に口を合わせる道具が無く、動かすと声とずれて不自然になる。声はナレーションとして流す
MOVE = {"narrator": "口は最初から最後まで閉じたまま、ほほえんでいる。ゆっくりうなずき、まばたきをして、手をやさしく動かす。話すしぐさはしない。", "sing": "歌っているように、口と体が動く。カメラはゆっくり動く。",
        "show": "中の物がゆっくり動いて、仕組みが分かる。", "all": "全員が少しだけ動く。口は動かさない。",
        "one": "{who}が話すように、口と表情が動く。", "product": "光がゆっくり動く。商品の形は変えない。"}
# どこから撮るか：話す言葉に合わせて選ぶ。名前: (どんな言葉の時, 絵への指示)
SHOT = {
    "顔の寄り": ("問いかけ、気持ち、まとめ", "正面から、目の高さ。頭から腰まで写り、机が画面の下にくっきり写っている。"),
    "人の引き": ("場所や暮らしの話", "少し離れて、腰から上と部屋が見える。"),
    "肩越し": ("見る、読む、探す", "人の肩の後ろから、手に持った物を一緒にのぞき込む。"),
    "手元の寄り": ("裏返す、塗る、泡立てる、触る", "手と物だけを、近くから大きく。"),
    "物の大写し": ("成分、容器、この部分", "物の一か所だけを、画面いっぱいに大きく。"),
    "真上から": ("比べる、多い少ない、順番、量", "真上から見下ろす。物は、明るい色の平らな机の上に、きちんと置く。洗面台のくぼみ、水の中、床には置かない。"),
    "肌の中": ("肌のしくみ、うるおい、しみ込む", "肌の断面を、立体の模型のように大きく。"),
    "横から": ("今日やる事、洗面所でする動き", "横から、手を伸ばして物を取る所まで見える。"),
}
FACE = {"narrator": {"顔の寄り", "人の引き"}, "sing": {"顔の寄り", "人の引き", "横から"}, "one": {"顔の寄り", "人の引き"}}
KIND = {"blog": {"narrator", "show", "product"}, "skinbook": {"narrator", "show", "product"}, "song": {"sing", "show", "product"},
        "talk": {"all", "one", "show", "product"}}
HARD = {"product", "show"}                                       # 難しい場面：止まった絵で合格してから動かす。別の担当


def order(kind, i, sc, st):
    t = sc["type"]
    if t not in KIND[kind]:
        raise ValueError(f"場面{i + 1}: 「{t}」は、この種類では使えない")
    if kind == "talk" and (i == 0) != (t == "all"):
        raise ValueError("受け答え型は、最初の1枚だけ全員の絵にする")
    who, show = sc.get("who", "主人公"), sc.get("show", "")
    cut = CUTS.get(sc.get("cut")) if t == "show" else None
    whole, model = LOOK.get(st.get("look") or "模型") or (st["look"], "絵")
    people = cut and sc["cut"] == PEOPLE
    if cut:
        show = cut[1].format(who=st.get("character", "大人"), place=sc.get("place", "部屋"), do=sc.get("do", "")).replace(LOOK["模型"][1], model)
    fig = sc.get("fig") if t == "show" else None
    if fig:                                                      # 記事の図を見本に渡して、描き直す
        show = f"見本に渡した絵（{sc['part']}）を、同じ形、同じ並び、同じ色分けのまま、{model}として描き直す。それを画面いっぱいに大きく写し、横から光が当たって、つやと影がはっきり出る。図の文字、番号、矢印、枠、ほかの部分は描かない。"
    if t in ("show",) and not show:
        raise ValueError(f"場面{i + 1}: 何を見せるか（show）が無い")
    person = "" if t in ("show", "product") else f"出る人（基準の絵と同じ顔、髪、体つき）：{st['character']}。"
    place = f"場所：{sc['place']}。" if sc.get("place") else ""
    thing = "" if t == "product" or people and "容器" not in show else BOTTLE if t != "show" or re.search("容器|ボトル|化粧水|裏", show) else "写るのは、今書いた物と、背景の物だけ。"   # 頼んでいない容器を後ろに出さない
    if t in ("narrator", "one", "sing") and show:                         # 人の場面でも、手に持つ物やしぐさは絵に出す
        person += f"{'場所としぐさ' if t == 'sing' else 'しぐさ'}：{show}。"
    back = BACK if t == "show" and re.search("裏側|裏返|裏を|たどる|成分表|表示", show) else ""
    spot = "見せたい物と顔は、少し引いて小さめに、画面の真ん中に置く（頭のてっぺんが、上から4割より下）。その上は、壁や窓だけの、すっきりした背景。" if sc.get("board") or sc.get("head") else "見せたい物と顔は、画面の真ん中より少し上に置く（上から3割から5割の高さ）。"   # 上に字を重ねる場面は、顔を字の下に置く
    room = st.get("back") or "白と木"
    plain = fig or sc.get("cut") == WORKS and cut
    if plain:                                                    # 大きく写す絵に、小さく写す言葉を混ぜない
        thing = ""; spot = "一番大事な所は、画面の真ん中より下。その上は、背景の色だけにする。" if sc.get("board") or sc.get("head") else "一番大事な所は、画面の真ん中。"
    still = BASE + LOW + WORLD + (PLAIN if plain else f"背景：{sc.get('place') or 'その動きを、ふだんする所（流す、洗うなら浴室か洗面台）'}。そこにふだんある物だけを写す。色と光の感じだけ、ほかの場面（{ROOM.get(room, room)}）に似せる。" if cut else f"背景：{ROOM.get(room, room)}。どの場面も、この色と光にそろえる。") + spot + ("" if cut or fig else BEAUTY) + (show if people else SCENE[t].format(show=show, who=who)) + (f"撮り方：{SHOT[sc['shot']][1]}" if sc.get("shot") in SHOT and not cut and not fig else "") + thing + back + person + ("" if cut or fig else "場所：机の上。" if sc.get("shot") == "真上から" else place)
    if t == "show" and sc.get("say"):                            # 話す言葉を、絵を描く人に渡す。渡さないと、話と合わない、どこかで見た絵になる（1月2日）
        still += f"この絵で伝える言葉：「{sc['say']}」。絵だけを見て、この意味が分かるようにする。この言葉を、字では書かない。"
    still += ("" if plain and st.get("look") in (None, *LOOK) else f"絵の感じ：{whole}。どの場面も、この同じ感じにそろえる。") + "血や、生々しい傷は描かない。"   # しくみの絵は、上に model を書いてある。「本物の写真」と書くと、生の肉のような絵になる（1月2日）
    return {"no": i + 1, "type": t, "hard": t in HARD, "still": still,
            "fig": int(fig) if fig else 0, "motion": ((s_ + "。" if (s_ := str(sc.get("move") or "").strip("。")) else cut[2]) if cut else sc["move"] + "形は変えない。" if fig else MOVE[t].format(who=who)) + STILL,
            "sec": round(sc["end"] - sc["start"], 2)}


def look(kind, lines):
    """台本の場面分けの決まり（4種類とも同じ）。だめな所の一覧を返す。1文ごとに、画面に何を見せるかを決めてあるか"""
    bad, before, been, used = [], None, None, set()
    row = [(i, x["scene"]) for i, x in enumerate(lines, 1) if x.get("scene")]
    inside = [s.get("type") == "show" and bool(s.get("fig") or s.get("cut") == WORKS) for _, s in row]
    if kind in ("blog", "skinbook") and len(row) > 1 and inside[-1]:
        bad.append(f"{row[-1][0]}文目: 最後は今日やる事なので、体の中の絵でなく、人がそれをしている所（「手元」か「人の場面」）を見せる。家ですぐできる動きが無い文（〜を見てください、大切です、など）なら、動きのある文に変える")
    if kind != "song":
        bad += [f"{row[n][0]}文目: 体の中やしくみの絵が3つ続いて、同じ絵に見える。この文の話を「人の場面」か「手元」で見せる（例：運動の話 → 走っている人）" for n in range(2, len(row)) if all(inside[n - 2:n + 1])]
    for i, x in enumerate(lines, 1):
        s, t = x.get("scene") or {}, x["text"]
        if x.get("same") and i > 1:                              # 見る担当の直しで2文に分けた続き：前の文と同じ絵のまま話す
            continue
        if not s:
            bad.append(f"{i}文目「{t}」: 画面に何を見せるか（scene）が決まっていない")
            before = None
            continue
        kindof, shot = s.get("type"), s.get("shot")
        cut = s.get("cut") if kindof == "show" else None
        if cut and cut not in CUTS:
            bad.append(f"{i}文目「{t}」: 絵の型「{cut}」は無い。{'、'.join(CUTS)} から選ぶ")
        elif cut:
            if cut == PEOPLE and (len(s.get("do") or "") < 6 or not s.get("place") or re.search("文字|表(?![面皮情])|グラフ|画面|書いて|考えが|気持ちが", s["do"])):
                bad.append(f"{i}文目「{t}」: place に場所、do に、目に見える動きを書く（例：place 駅のホーム、do しゃがんで、くつのひもを結び直している）。頭の中の事は、顔と体の動きで見せる")
            if cut == PEOPLE and s.get("place") and s["place"] == been:
                bad.append(f"{i}文目「{t}」: 前の人の場面と同じ場所「{s['place']}」。同じ絵が続いて見えるので、場所と体の動きを変える")
            been = s.get("place") if cut == PEOPLE else been
            if cut == WORKS and (len(s.get("do") or "") < 12 or re.search("文字|表(?![面皮情])|グラフ|画面|書いて|矢印|記号|曲線|[のるがた]線|線[がのをと]", s["do"])):
                bad.append(f"{i}文目「{t}」: do に、見える形を12字より長く書く（書き方の見本：{MIHON}）。グラフや線は描かない。数や上がり下がりの話は、型を「手元」か「人の場面」に変える")
            if cut in (PEOPLE, HANDS) and (w := re.search(PAPER, s.get("do") or "")):
                bad.append(f"{i}文目「{t}」: 「{w[0]}」は、読めない字が絵に出る。字の付いていない物で、同じ事を見せる")
            if cut == HANDS and len(s.get("do") or "") < 8:
                bad.append(f"{i}文目「{t}」: do に、どんな物を、手がどうしているかを書く")
            if cut == WORKS and any(w in (s.get("do") or "") for w in ("畑の土", "丸いカプセルを半分に切った")):
                bad.append(f"{i}文目「{t}」: 書き方の見本を写している。この文の言っている物の形を書く")
            this = (cut, s.get("do"))
            if this in used:
                bad.append(f"{i}文目「{t}」: 絵の型「{cut}」は、もう使った。同じ絵が何度も出るので、do を変える")
            used.add(this)
        elif kindof == "show" and s.get("fig"):
            pass                                                 # 記事の図：決まりは figs.check
        elif kindof not in ("all", "product") and shot not in SHOT:
            bad.append(f"{i}文目「{t}」: どこから撮るか（shot）が無い。{'、'.join(SHOT)} から選ぶ")
        elif kindof in FACE and shot not in FACE[kindof]:
            bad.append(f"{i}文目: 人が話す場面の shot は {'、'.join(sorted(FACE[kindof]))} のどれか")
        elif i > 1 and kindof == "show" and shot == (lines[i - 2].get("scene") or {}).get("shot"):
            bad.append(f"{i}文目「{t}」: 前の文と同じ所から撮っている。shot を変える")
        near = "".join(y["text"] for y in lines[max(0, i - 2):i + 1])   # 板に出す成分の名前は、声でも言う（見るだけでは伝わらない）
        for w in re.findall("[ァ-ヴー]{5,}", "".join(s.get("board") or [])):
            if w not in near:
                bad.append(f"{i}文目「{t}」: 板の「{w}」を、声で言っていない。「例えば、{w}。」のように文に入れる")
        face = (kindof, s.get("who")) if kindof in ("narrator", "sing", "one") else None
        if face and face == before:
            bad.append(f"{i}文目「{t}」: 前の文と、同じ人の寄りが続いている。間に説明の絵（show）を入れる")
        before = face if kind != "song" or before is None else None  # 歌は、歌う場面が2つまで続いてよい
        if kindof == "product" and s.get("photo") not in photo.URL:
            bad.append(f"{i}文目: 商品は公式の写真を使う。photo に {'、'.join(photo.URL)} のどれかを書く")
        if kindof == "show" and re.search("VISIS|ヴィシス|No\\.?[012]", s.get("show", "")):
            bad.append(f"{i}文目: VISISの商品をAIに描かせない。type を product にして、公式の写真を使う")
        if kindof == "show" and not cut and not s.get("fig"):
            if i > 1 and s.get("show") == (lines[i - 2].get("scene") or {}).get("show"):
                bad.append(f"{i}文目「{t}」: 前の文と同じ絵")
            if re.search("成分表|文字|名前|一覧|ラベル|数字|書いて|書かれ|" + PAPER, s.get("show", "")):
                bad.append(f"{i}文目: 字や表を絵に描かせない（白紙か文字化けになる）。字は board に書く。show は後ろの絵だけにする: 「{s['show']}」")
        if s.get("board"):
            if kindof not in ("show", "product"):
                bad.append(f"{i}文目: board は、説明の絵（show）か商品（product）の時だけ")
            bad += [f"{i}文目: {b}" for b in board.check(s["board"])]
    if sum((x.get("scene") or {}).get("type") == "narrator" for x in lines) > 2:   # 口を動かさないので、同じ顔が何度も出ると止まって見える
        bad.append("語り部が出るのは2場面まで。残りは、話している物が見える説明の絵（cut）に変える")
    return bad


def orders(kind, scenes, st, per_chat=6):
    o = [order(kind, i, s, st) for i, s in enumerate(scenes) if s["type"] != "panel"]   # 字の板だけの場面は、プログラムが作る
    for x, y in zip(o, o[1:]):                                   # 長い場面を分けた続き：同じ人と場所のまま、距離だけ変える
        if scenes[y["no"] - 1].get("type") == scenes[x["no"] - 1].get("type") and x["still"].split(CUT)[0] == y["still"]:
            y["still"] += CUT + ("少し引いた絵。" if CUT not in x["still"] or "少し寄った絵。" in x["still"] else "少し寄った絵。")
    o = [x for x in o if x["type"] != "product"]                 # 商品は、プログラムが公式の写真を動かす。AIに頼む数に入れない
    return [o[i:i + per_chat] for i in range(0, len(o), per_chat)]
