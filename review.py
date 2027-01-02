# -*- coding: utf-8 -*-
"""別のAIが見るチェック（薬機法と中身／絵の重なり・人物・商品／動いた後の重なり）の答えを受け取る。
見た物の印（ハッシュ）が今の物と同じで、全部の項目に答えがある時だけ合格。書いたAI・作ったAIは答えられない。"""
import hook
import hashlib, json, os, re
import figs
from prompts import CUTS
HERE = os.path.dirname(os.path.abspath(__file__))

# 絵の決まりはこの1つだけ。どの章でも同じ。言葉ごとの決まり（流す話には水、など）を、あとから足さない
MEAN = "絵が、その文の言っている事と同じ"
CLEAR = "文と反対の絵や、何か分からない物になった絵、生の肉やむけた皮に見える絵、場所がおかしい絵（居間でシャワーなど）が無い（話している物が映っていれば合格）"

SHOWN = "文の言う物と、絵の物が、同じ物である事（バリアの文に、丸いカプセルは別の物）。その物が、文の言う事になっている事（薄い → 薄さが分かる。塗る → 塗っている所。見比べる → 2つが並んで、違いが見える。壊す → 何が、何を壊しているか、両方が見える）。物が置いてあるだけの絵、粒や丸などの記号で代わりにした絵、難しい所を避けて別の簡単な物にした絵はだめ。"
HOW = SHOWN + "「〜ない」の文は、その言葉のままの姿（届きません → 届いていない所）。「やめて」「控えて」は、代わりにする正しいやり方の姿（強い洗いをやめて → 泡でやさしく洗う）。1枚で2文を話す時は、1文目の言葉に合っていればよい"
NOT = re.compile("なければ|なきゃ|なくて|ない(?!ん?です?か)|じゃありません|ません(?!か)|やめ|止め|ずに|控え|減ら")   # 打ち消しの文。プログラムが印を付ける


LIFE = "暮らしの場面"                                            # 歌のつかみ（1から4行目）だけ、記事の文が無くてよい
FACE = "字と顔が重ならない"                                      # 見る担当は顔の高さだけ答え、字の置き場はプログラムが決める
ITEMS = {"yakki": ["効き目", "病気や悩み", "約束", "ほかの会社", "中身", "つながり", "フック", MEAN],
         "stills": ["基準の絵（一覧の BASE）と、どの場面も同じ人（顔、髪、年齢、絵の感じ）", "商品の場面だけ、商品の形と色と字が写真と同じ（ほかの場面の入れ物や紙は、無地でよい。商品の場面が1つも無い動画は、合格と答える）", "手や体がおかしくない", "絵の中に、文字化けや変な字が無い（容器の裏の細い横線は、字でなくてよい）", CLEAR, "白紙の紙や表、もやで消えた所が無い（裏を見せる場面で、容器の裏が真っ白でない。容器が透明でない。どの場面も同じ容器）"],
         "moved": ["テロップが顔や口に重ならない", "人物が変わらない", "語り部の口が、話すように動いていない（声とずれて見えるので、閉じたままが正しい。歌と受け答え型は動いてよい）", "絵の中に、文字化けや変な字が無い（容器の裏の細い横線は、字でなくてよい）", CLEAR]}


def mark(paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(open(p, "rb").read())
    return h.hexdigest()[:16]


def shows(kind, folder):
    """台本の時に、1場面ずつ答えてもらう、説明の絵の番号と文。絵の入れ替えはここの1回だけ（何度も直すと、合っていた絵まで崩れる。12月26日）"""
    p = os.path.join(folder, "scenes.json")
    if kind == "stills" and json.load(open(os.path.join(folder, "state.json"), encoding="utf-8"))["kind"] == "song":   # 歌は、曲の後に場面が決まるので、絵ができた時に見比べる
        return {str(i): s["say"] for i, s in enumerate(json.load(open(p, encoding="utf-8")), 1) if s["type"] == "show"}
    if kind != "yakki":
        return {}
    L = json.load(open(os.path.join(folder, "script.json"), encoding="utf-8"))["lines"]
    x = []
    for i, y in enumerate(L):                                    # 同じ絵のまま話す続きの文も、その絵の文に入れる
        more = next((k for k in range(i + 1, len(L)) if L[k].get("scene")), len(L))
        x.append((y.get("scene") or {}, "".join(z["text"] for z in L[i:more] if z.get("from") != "決まった終わりの文")))
    return {str(i): t for i, (s, t) in enumerate(x, 1) if s.get("type") == "show"}


def scene(s, fix, n=0):
    """見る担当が選んだ絵（型の名前か、図の場所）に入れ替えた、新しい場面。使えない物（図の字や箱の所など）や、今と同じ物なら None"""
    fix = {"cut": fix} if isinstance(fix, str) else fix if isinstance(fix, dict) else {}
    keep = {k: v for k, v in s.items() if k not in ("cut", "do", "place", "fig", "part", "at", "move", "show", "shot")}
    if s.get("type") != "show":
        return None
    new = {k: fix[k] for k in (("fig", "part", "at", "move") if fix.get("fig") else ("cut", "do", "place")) if fix.get(k)}
    if not (new.get("cut") in CUTS if "fig" not in new else len(new) == 4) or new.get("cut") == "人の場面" and not (new.get("do") and new.get("place")) or new.get("cut") in ("しくみ", "手元") and not new.get("do") or all(s.get(k) == v for k, v in new.items()):
        return None
    new = {**keep, **new}
    return None if new.get("fig") and figs.check([{"text": "", "scene": new}], n) else new


def verses(kind, folder):
    """歌詞の案ごとの行。歌詞でなければ空"""
    st = os.path.join(folder, "state.json")
    if kind != "yakki" or not os.path.exists(st) or json.load(open(st, encoding="utf-8"))["kind"] != "song":
        return {}
    c = json.load(open(os.path.join(folder, "script.json"), encoding="utf-8"))
    return {str(n): [x["text"] for x in d["lines"]] for n, d in enumerate(c.get("drafts") or [c], 1)}


def words(kind, folder):
    """話す動画の、1文ずつ意味を答えてもらう文（決まった終わりの文は除く）。まとめて「分かるか」と聞くと、「お金の先が見える」のような、何の事か分からない文が通る（1月2日）"""
    if kind != "yakki" or verses(kind, folder):
        return {}
    L = json.load(open(os.path.join(folder, "script.json"), encoding="utf-8"))["lines"]
    return {str(i): x["text"] for i, x in enumerate(L, 1) if x.get("from") != "決まった終わりの文"}


def told(x, near):
    """何の話か（何が、例えの中身）が、その文か1つ前の文に、本当に書いてあるか。「通じるか」と聞くだけだと、中身を知っている担当は、分からない文も通す（1月2日の「届けるために、ドアをこじ開けるんです」）"""
    z = lambda t: re.sub(r"[\s、。「」『』（）()！？!?]", "", str(t))
    who, like = z(x["何が"]), [z(p.split("＝")[1]) for p in re.split("[、,]", str(x["例え"]).replace("=", "＝")) if "＝" in p]
    return (who == "見る人" or who in z(near)) and all(w and w in z(near) for w in like)


def passed(folder):
    """前に別の担当が合格にした歌詞の行（使用者が一部だけ直した時）。無ければ空"""
    return json.load(open(os.path.join(folder, "state.json"), encoding="utf-8")).get("okd") or []


def items(kind, each):
    """歌詞だけの時（場面がまだ無い）は、絵の項目を抜く。歌の絵は、1場面ずつの見比べに替える"""
    return [MEAN if i == CLEAR and each else i for i in ITEMS[kind] if i != MEAN or each]


def nums(paths):
    return [str(int(os.path.basename(p)[:2])) for p in paths]


def faces(folder):
    """見る担当が答えた、場面の番号ごとの顔の [上, 下]（%）"""
    p = os.path.join(folder, "review_stills.json")
    return json.load(open(p, encoding="utf-8")).get("場面の顔") or {} if os.path.exists(p) else {}


def over(folder):
    """字が顔にかかって、よける所も無い場面"""
    import board
    a, out = faces(folder), []
    for i, s in enumerate(json.load(open(os.path.join(folder, "scenes.json"), encoding="utf-8")), 1):
        y = a.get(str(i))
        if y and (y[0] < 73 and y[1] > 66 or (h := board.high(s)) and not board.spot(h, board.face(y))):
            out.append(f"場面{i:02d} は、顔が大きすぎるか低すぎて、字を置く所が無い。顔をもっと小さく、画面の真ん中に")
    return out


def ask(kind, paths, folder, extra=()):
    each, song = shows(kind, folder), verses(kind, folder)
    q = {"見る人": "台本や絵を作ったのとは別の、新しい担当", "渡すファイル": [os.path.abspath(p) for p in paths] + ([os.path.join(HERE, "checks", "review_yakki.md")] if kind == "yakki" else []), "一緒に渡す物": list(extra), "印": mark(paths), **({"言っていい効き目": json.load(open(os.path.join(HERE, "checks", "rules.json"), encoding="utf-8"))["ok_effects"]} if kind == "yakki" else {}), "項目": items(kind, each),
         "答え方": {"印": "上と同じ物", "見た担当": "担当の名前", "結果": {i: "合格 か だめ" for i in items(kind, each)}, "わけ": "だめな所と、言い換えや直し方を1つ", **({"場面の顔": {n: "[おでこの上, あごの下] を、その絵の一番上を0、一番下を100とした数字2つで。大きい顔1つだけ。顔が無い絵は []" for n in nums(paths)}} if kind == "stills" else {}), **({"場面ごと": {n: {"絵だけ見ると": "文を読む前に、絵（" + ("一覧の、その番号の絵" if kind == "stills" else "scene の part、move、cut、place、do。図は、figs_box.jpg の、その番号の赤い枠の中だけ") + "）だけで、何がいくつ、どうなっている所か", "文の意味": f"「{t}」が、何がどうなると言っているか", "同じ": "はい か いいえ", **({"印": "打ち消しの文。「届きません」なら、届いていない所が見える絵。「やめて」なら、代わりにする正しいやり方の絵"} if NOT.search(t) else {})} for n, t in each.items()},
                    **({"場面の直し": {"番号": "「いいえ」の場面だけ書く。文は変えずに、絵を文に合わせる。記事の図（figs_box.jpg）に合う所があれば {fig: 図の番号, part: 図のどこの何か（毛穴や肌など、形のある所だけ。字、箱、矢印、印の所はだめ。物がどこにあって、どこには無いかまで書く）, at: 使う所の [左, 上, 右, 下]（赤い目盛りの %。字や顔を入れない）, move: どう動くか}。無ければ {cut: 次から1つ}（「人の場面」の時は、place: 前の人の場面と違う場所、do: 目に見える体の動き、も書く。「しくみ」の時は、do: 見える形、「手元」の時は、do: どんな物を、手がどうしているか、も書く）：" + "、".join(c for c in CUTS)}} if kind == "yakki" else {})} if each else {}), **({"記事の一番言いたい事": {"先に": "歌詞を見る前に article.txt だけを最後まで読み、1文で", "記事の文": "それが一番はっきり書いてある文を、1字も変えずに写す"}, "一番良い案": "案の番号を、必ず1つ。薬機法の1から4に触れる案は選ばない。記事の一番言いたい事が、1回聞いて一番はっきり伝わり、口ずさみたくなる案。「結果」は、選んだ案（と題名、投稿文）についてだけ答える", "歌の言いたい事": {"1文で": "選んだ案を通して読んで、一番言っている事", "記事と同じ": "はい か いいえ", "わけ": "歌詞だけを読み（記事と story は見ない）、1から4行目の出来事がなぜ起きたかを、5から8行目の言葉だけで「〜のは、〜だから」と1文で書く。5から8行目に、そのわけが無ければ「無い」（自分で補わない）", "1つの話": "はい か いいえ。サビ（9から12行目）が、そのわけから出てくる答えで、つかみの場面に戻っていれば「はい」。正しい事を並べただけなら「いいえ」"}, "1行ずつ": {"1から12まで、選んだ案の行の番号": {"行": "歌詞の1行を写す", "記事の文": "その行のもとになった文を article.txt から1字も変えずに写す（書いた人の from をうのみにしない）。1から4行目で、人の毎日の場面と気持ちだけを言う行は「暮らしの場面」と書く（肌や成分の働き、効き目を少しでも言っていたら、記事の文を写す）", "何が": "この行は、何が（誰が）どうなる話か。その言葉を、この行か、すぐ前の2行から、そのまま写す。歌っている人や見ている人がする事なら「見る人」。どこにも書いていなければ「無い」（自分で補わない）", "記事の意味": "その文は、何がどうなると言っているか", "行の意味": "歌詞のその行だけを聞くと、何がどうなると聞こえるか", "同じ": "はい か いいえ。短くするのは良い。別の物や別の出来事に変わっていたら「いいえ」（記事は「ダメージになる」なのに「傷が増える」など）", "強さ": "同じ か 記事より強い。写した1文だけと比べる（前後の文を足して考えない）。記事が「負担になる」なのに「壊す」、「〜の事がある」なのに「〜だ」は「記事より強い」", "日本語": "ふつう か おかしい。その1行だけを友だちに言って、何がどうなのかが通じるかで決める。言葉を足して、よい方に読まない。ふだんの話で言わない縮め方（「守るが先だ」「悩みが普段」など）、「が」「を」「に」が抜けた行（「土に水やる」）、物の名前を並べただけの行（「世界の流れ、肌の負担」）は、韻を踏んでいても「おかしい」"}}, "要約": {"A": "最初の1行だけで、何の話だと思ったか", "B": "全部で、見た人が何を分かるようになるか"}} if song else {}), **({"1文ずつ": {n: {"文": t, "何が": "記事を開く前に書く。この文は、何が（誰が）どうなる話か。その言葉を、この文か1つ前の文から、そのまま写す。見ている人がする事なら「見る人」。どちらの文にも書いていなければ「無い」（自分で補わない）", "例え": "例えの言葉があれば「ドア＝玄関」のように、＝の右に何の事かを、この文か1つ前の文からそのまま写す。書いていなければ「ドア＝無い」。例えが無い文は「-」", "通じる": "はい か いいえ。何の事を言っているかが、その文と、その前の文だけで分かれば「はい」。言葉を足して読まないと分からない文（電車の話の「切符の先が長い」など）、何の数か、1日か1回かが分からない数は「いいえ」", "前から": "前の文と、どの言葉でつながるか（だから、でも、たとえば、次に、など）。1文目は「始まり」。前の文と別の話に変わっていれば「切れている」"} for n, t in words(kind, folder).items()}} if words(kind, folder) else {}), **({"フックの番号": "script.json の hooks の3つを読み比べ、スマホを流し見している人の指が、最初の2秒で一番止まる案の番号（1から3）。薬機法に触れる案、記事に無い案、2文目につながらない案は選ばない", "直し": [{"今の文": "だめな文を1字も変えずに写す（台本の1文か、題名か、投稿文の全部）", "新しい文": "そのまま入れ替えられる、直した文の全部。今の文より5字までしか長くしない（1枚の絵の話が長くなると、後半が字だけの画面になる）。友だちに話すような話し言葉、2文に分けたい時は文を2つ入れたリスト（2文は同じ絵のまま話す）。台本に無い、むずかしい言葉を新しく足さない"}], "要約": {"A": "最初の1文だけで、何の話だと思ったか", "B": "全部で、見た人が何を分かるようになるか"}} if kind == "yakki" and not song else {})},
         "答えの置き場": f"review_{kind}.json", "決まり": (f"この歌詞は、前に別の担当が全部見て合格した。今回見るのは、使用者が直した行だけ：{'、'.join(new)}。1行ずつも、その行だけ答える。「結果」も、その行のせいでだめになる時だけ「だめ」。" if (new := [f"{i}「{t}」" for i, t in enumerate(song["1"], 1) if t not in passed(folder)] if song and passed(folder) else []) else "") + (MEAN + "か：" + HOW + "。" if each else "これは歌詞。絵はまだ無い。checks/review_yakki.md は、1から4（薬機法）だけを使い、迷ったら「だめ」。5から8は話す動画の決まりなので使わない。「中身」は、記事と反対の意味か、記事に無い事だけを「だめ」（短く言うので、細かい条件、数字、「一時的に」などが落ちるのは良い）。「フック」は1行目だけを見る。「つながり」は、選んだ案に、ほかの行とつながらない別の話の行がある時だけ「だめ」。script.json は、プログラムが直す。" if song else "") + ("" if song else "先に script.json だけを読み、「1文ずつ」を埋める。その後で記事を開く。「いいえ」の文は「直し」に、記事の言葉で、何の事かを省かずに言い直した文を書く。迷ったら「だめ」。だめにした所は全部「直し」に書く。プログラムがそのまま入れるので、それを入れれば全部合格になる文にする。script.json は、プログラムが直す。薬機法は checks/review_yakki.md を読む" if kind == "yakki" else "迷ったら「だめ」。直すのは、この後の段。渡された一覧の絵を開いて、番号順に1場面ずつ見る。テロップは1字ずつ出て色が変わる作りなので、出かけの薄い字や、文の途中のコマは正常")}
    json.dump(q, open(os.path.join(folder, f"ask_{kind}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return q


def ask_scenes(f, L, folder):
    """歌の場面を、絵を描く前に、歌詞と1行ずつ見比べてもらう"""
    row, now = {}, {}
    for i, x in enumerate(L, 1):
        now = x.get("scene") or now
        row[str(i)] = {"この行の絵": {k: v for k, v in now.items() if k != "board"}, "行の物": f"「{x['text']}」が言っている物の名前", "行の出来事": "それが、どうなる、何をする", "絵の物": "この絵に描かれる物の名前（図は figs_box.jpg の赤い枠の中）", "絵の出来事": "絵の中で、それがどうなっているか", "同じ": "はい か いいえ", "直し": "「いいえ」の時だけ。何が、どうなっている絵にするか"}
    json.dump({"見る人": "場面を決めたのとは別の、新しい担当", "印": mark([f]), "答え方": {"印": "上と同じ物", "見た担当": "担当の名前", "1行ずつ": row}, "答えの置き場": "review_scenes.json",
               "決まり": "絵はまだ無い。指示の言葉だけで見る。「はい」の条件：" + SHOWN + "人が歌う場面（type が sing）は、歌う顔を見せる所なので、場所かしぐさが、その場面の中の1行に合っていれば、その場面の行は全部「はい」。商品の写真の場面は、商品の話の行なら「はい」。迷ったら「いいえ」"}, open(os.path.join(folder, "ask_scenes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def read_scenes(f, L, folder, maker):
    p = os.path.join(folder, "review_scenes.json")
    a = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    row = a.get("1行ずつ") or {}
    if a.get("印") != mark([f]) or not a.get("見た担当") or a["見た担当"] == maker:
        return ["まだ見ていない"]
    if any(not all((row.get(str(i)) or {}).get(k) for k in ("行の物", "行の出来事", "絵の物", "絵の出来事")) or row[str(i)].get("同じ") not in ("はい", "いいえ") for i in range(1, len(L) + 1)):
        return ["まだ見ていない（1行ずつの答えが、全部に無い）"]
    return [f"{i}行目「{x['text']}」: 歌詞は「{r['行の物']}が、{r['行の出来事']}」、絵は「{r['絵の物']}が、{r['絵の出来事']}」。直し: {r.get('直し', '')}" for i, x in enumerate(L, 1) for r in [row[str(i)]] if r["同じ"] == "いいえ"]


def read(kind, paths, folder, maker):
    p = os.path.join(folder, f"review_{kind}.json")
    if not os.path.exists(p):
        return ["まだ見ていない"]
    a = json.load(open(p, encoding="utf-8"))
    if a.get("印") != mark(paths):
        return ["見た後に中身が変わっている。もう一度見る"]
    if not a.get("見た担当") or a["見た担当"] == maker:
        return ["作った担当が自分で見ている"]
    r, y = a.get("結果", {}), a.get("要約") or {}
    if kind == "yakki" and not (y.get("A") and y.get("B")):
        return ["まだ見ていない（要約のAとBが無い）"]
    line, L = a.get("1文ずつ") or {}, words(kind, folder)
    if any(not (isinstance(line.get(n), dict) and line[n].get("何が") and line[n].get("例え") and line[n].get("前から") and line[n].get("通じる") in ("はい", "いいえ")) for n in L):
        return ["まだ見ていない（1文ずつの答えが、全部の文に無い）"]
    lost = [t for n, t in L.items() if line[n]["通じる"] == "いいえ" or "切れて" in line[n]["前から"] or not told(line[n], L.get(str(int(n) - 1), "") + t)]
    if lost:                                                     # 「合格」と書いてあっても、1文でも通じないか、話が切れていれば不合格
        fixed = {str(x.get("今の文", "")).strip() for x in a.get("直し") or [] if isinstance(x, dict) and x.get("新しい文")}
        if set(lost) - fixed:
            return ["まだ見ていない（「通じる」が「いいえ」、「前から」が「切れている」、「何が」か「例え」の言葉が台本に無い、のどれかの文に、直した文が無い: " + "、".join(f"「{t}」" for t in lost if t not in fixed) + "）"]
        r = {**r, "つながり": "だめ（聞いても何の事か分からないか、前の文と話が切れている: " + "、".join(f"「{t}」" for t in lost) + "）"}
    if kind == "stills":
        y = a.get("場面の顔") or {}
        if any(not isinstance(v := y.get(n), list) or v and not (len(v) == 2 and all(isinstance(x, (int, float)) for x in v) and 0 <= v[0] < v[1] <= 100) for n in nums(paths)):
            return ["まだ見ていない（場面の顔の高さが、全部の場面に無い）"]
    each, no = a.get("場面ごと") or {}, shows(kind, folder)
    if any(not (isinstance(each.get(n), dict) and each[n].get("絵だけ見ると") and each[n].get("同じ") in ("はい", "いいえ")) for n in no):
        return ["まだ見ていない（場面ごとの答えが、全部の場面に無い）"]
    song = verses(kind, folder)
    if song:
        L = song.get(str(a.get("一番良い案", "")).strip("案 番"))
        if not L:
            return ["まだ見ていない（一番良い案の番号が無い）"]
        z = lambda t: re.sub(r"[\s、。，．・「」『』（）()！？!?：:]", "", str(t))
        art = z(open(os.path.join(folder, "article.txt"), encoding="utf-8").read())
        top, say, row = a.get("記事の一番言いたい事") or {}, a.get("歌の言いたい事") or {}, a.get("1行ずつ") or {}
        if not isinstance(top, dict) or len(z(top.get("記事の文", ""))) < 6 or z(top["記事の文"]) not in art or say.get("記事と同じ") not in ("はい", "いいえ") or say.get("1つの話") not in ("はい", "いいえ") or not say.get("わけ"):
            return ["まだ見ていない（記事の一番言いたい事が article.txt の文のままで写されていないか、歌の言いたい事の答えが無い）"]
        A, L = L, {i: t for i, t in enumerate(L, 1) if t not in passed(folder)}
        for i, t in L.items():                                   # まとめて「合格」と書けないように、1行ずつ記事の文と並べる（1月1日）
            x = row.get(str(i)) or {}
            if z(x.get("行", "")) != z(t) or (z(x.get("記事の文", "")) != LIFE if i < 5 else True) and (len(z(x.get("記事の文", ""))) < 6 or z(x["記事の文"]) not in art) or not x.get("何が") or not x.get("記事の意味") or not x.get("行の意味") or x.get("同じ") not in ("はい", "いいえ") or x.get("日本語") not in ("ふつう", "おかしい") or x.get("強さ") not in ("同じ", "記事より強い"):
                return [f"まだ見ていない（1行ずつの {i}「{t}」に、article.txt の文のままの写しか、答えが無い）"]
        far = ([f"歌は「{say.get('1文で', '')}」、記事は「{top['記事の文']}」"] if say["記事と同じ"] == "いいえ" else []) + [f"「{t}」は「{row[str(i)]['行の意味']}」と聞こえる。記事は「{row[str(i)]['記事の文']}」" for i, t in L.items() if row[str(i)]["同じ"] == "いいえ"]
        who = lambda i: z(row[str(i)]["何が"])
        odd = [f"「{t}」" for i, t in L.items() if row[str(i)]["日本語"] == "おかしい"] + [f"「{t}」（何の話かの言葉が、この行にも前の2行にも無い）" for i, t in L.items() if who(i) != "見る人" and who(i) not in z("".join(A[max(0, i - 3):i]))]
        odd += [] if say["1つの話"] == "はい" and re.search("のは.+から", str(say["わけ"])) else ["全体（正しい事を並べただけで、1つの話になっていない。つかみの出来事の理由を、わけで言い、サビで答える）"]
        far += [f"「{t}」は、記事の「{row[str(i)]['記事の文']}」より強い言い方" for i, t in L.items() if row[str(i)]["強さ"] == "記事より強い"]
        if far or odd:
            r = {**r, "中身": "だめ（" + " ／ ".join((["記事と意味が違う: " + "、".join(far)] if far else []) + (["ふつうの日本語でない: " + "、".join(odd)] if odd else [])) + "）"}
    off = [n for n in no if each[n]["同じ"] == "いいえ"]
    if off:                                                      # 「合格」と書いてあっても、1場面でも違えば不合格
        r = {**r, MEAN: "だめ（" + "、".join(f"{f'場面{n}' if kind == 'stills' else f'{n}番'}「{no[n]}」に、{each[n]['絵だけ見ると']}" for n in off) + "）"}
    return [f"{i}: {r.get(i, '答えが無い')} {' '.join(str(a.get('わけ', '')).split())}" for i in items(kind, no) if r.get(i) != "合格"] + ([f"{FACE}: だめ（{'、'.join(x)}）"] if kind == "stills" and (x := over(folder)) else [])


def sheet(files, out, shots=1):
    """絵や動画を、番号順に並べた1枚の一覧にする。動画は shots コマずつ（1つの動画だけの時は、全体を等しく分ける）"""
    import subprocess, tempfile
    from PIL import Image, ImageDraw
    got = []
    with tempfile.TemporaryDirectory(dir=os.path.dirname(out)) as t:
        for n, f in enumerate(files, 1):
            if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                got.append(("BASE" if os.path.basename(f) == "base.png" else os.path.basename(f)[:2], Image.open(f).convert("RGB"))); continue
            sec = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout or 0)
            for k in range(shots):
                at, p = sec * (k + .5) / shots, os.path.join(t, f"{n}_{k}.jpg")
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", f, "-frames:v", "1", p], check=True)
                got.append((f"{os.path.basename(f)[:2]} {at:.1f}s" if len(files) > 1 else f"{at:.1f}s", Image.open(p).convert("RGB").copy()))
        cols = 6 if shots > 1 else 5
        w, h = 330, 586
        im = Image.new("RGB", (cols * w, -(-len(got) // cols) * (h + 22)), "white"); d = ImageDraw.Draw(im)
        for i, (name, g) in enumerate(got):
            g.thumbnail((w - 4, h)); x, y = i % cols * w, i // cols * (h + 22)
            d.text((x + 4, y + 5), name, fill="black"); im.paste(g, (x + 2, y + 20))
        im.save(out, quality=88)
    return out


def left(rows, old, new):
    """言い換えで消えた言葉が残っている行を、画面の字（board）からも外す"""
    gone = [w for w in re.findall(r"[一-龥々]+|[ァ-ヴー]{2,}", old) if w not in new]
    return [r for r in rows if not any(w in r for w in gone)]


def swap(script, answer, text=True, pics=True):
    """見る担当の「直し」を、台本、題名、投稿文にそのまま入れる。text が番号のリストなら、その番号の直しだけ。1つでも入れる所が見つからなければ、何も変えない"""
    c, fix = json.load(open(script, encoding="utf-8")), json.load(open(answer, encoding="utf-8")).get("直し") or []
    fix = [fix[i] for i in text] if isinstance(text, list) else fix if text else []
    done = False
    pics = json.load(open(answer, encoding="utf-8")).get("場面の直し") if pics else {}
    for n, f in (pics.items() if isinstance(pics, dict) else []):  # 文の番号がずれる前に、絵から入れ替える
        if str(n).isdigit() and 1 <= int(n) <= len(c["lines"]):
            new = scene(c["lines"][int(n) - 1].get("scene") or {}, f, figs.count(os.path.dirname(os.path.abspath(script))))
            if new:
                c["lines"][int(n) - 1]["scene"], done = new, True
    for x in fix:
        old, new = str(x.get("今の文", "")).strip(), x.get("新しい文")
        new = [t.strip() for t in (new if isinstance(new, list) else [new]) if t and t.strip()]
        at = [i for i, y in enumerate(c["lines"]) if y["text"].strip() == old]
        for h in c.get("hooks") or []:                           # フックの案も一緒に直す
            if h["text"].strip() == old and new:
                h["head"] = h["head"] if left(h["head"], old, "".join(new)) == h["head"] else hook.rows(new[0]); h["text"] = new[0]   # 1行だけ残ると、意味が通らない
                at = at or [None]
        if not old or not new:
            return False
        if at == [None]:
            continue
        if at:
            y = c["lines"][at[0]]
            sc = y.get("scene") or {}
            if sc.get("board"):
                sc["board"] = left(sc["board"], old, "".join(new))
            c["lines"][at[0]:at[0] + 1] = [{**y, "text": t} if i == 0 else {"text": t, "from": y.get("from", ""), "same": True} for i, t in enumerate(new)]
        elif old in (c["title"].strip(), c["caption"].strip()):
            k = "title" if old == c["title"].strip() else "caption"
            c[k] = "".join(new)
        else:
            return False
    if fix or done:
        json.dump(c, open(script, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return bool(fix) or done
