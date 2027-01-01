# -*- coding: utf-8 -*-
"""進める：動画を1本、決まった順番で作る。何度動かしてもよい。次にする事だけを出す。

python run.py start 歌 [話の言葉 か 記事のURL]          使う人の一言から始める（歌、ブログ、肌図鑑、受け答え）。足りない設定と記事を、1つずつ聞く
python run.py new 種類 記事のURL [--maker 担当の名前]   新しく始める
python run.py go フォルダ                                 できる所まで進める
進める役は、出た段の仕事を自分でする。「見る担当1人に頼む」と出た時だけ、新しい担当を1人立てる。
python run.py mite フォルダ                               下見（作った担当が、出す前に自分で使う）
python run.py again フォルダ                              止まった所から続ける（使用者が「続けて」と言った時。1本に1回だけ）
python run.py more フォルダ                               動く絵が6本に届いた後、使用者が「続けて」と言った時
python run.py rescene フォルダ                            歌の場面を変える（使用者が「直して」と言った時。先に song_scenes.json を直す）
python run.py place フォルダ stills 1=場所 ...               絵を作る担当が、できた絵を置く（次の段へは進まない）
python run.py put フォルダ stills 1=場所 2=場所 ...         できた絵（動く絵は clips）を渡して、次の段まで進む
"""
import fcntl, glob, hashlib, json, os, re, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "checks")]
import verify


def guard(a):
    """ほかのプログラムを読む前に、毎回、中身が一覧と同じか見る。違えば自動で取り直して続ける。
    置き場（GitHub）を見に行くのは、新しい動画を始める時の1回だけ（Muse は、外を見るたびに許可のボタンを出す）。見られない時は、古い検査のまま作らないように、止めて使用者に聞く"""
    def fix(net):
        bad = verify.same(net)
        if bad and not os.environ.get("VISIS_FIXED") and verify.repair():
            print("一式が置き場の物と違ったので、自動で取り直しました。続けます:\n" + "\n".join(bad), flush=True)
            sys.exit(subprocess.run([sys.executable, *sys.argv], env={**os.environ, "VISIS_FIXED": "1"}).returncode)
        return bad
    if a[:1] == ["new"] or a[:1] == ["start"] and "http" in a[-1]:
        try:
            fix(True)
        except RuntimeError as e:
            print(f"止めました。置き場を見られないので、道具が最新か分かりません（{e}）。\n[使用者に聞く]「raw.githubusercontent.com を見る許可が出たら『許可する』を押してください」。押してもらったら、同じ命令をもう一度。\n「今の道具のままでいい」と言われた時だけ、頭に VISIS_KIT_URL= を付けて動かす", flush=True); sys.exit(3)
    try:
        bad = fix(False)
    except RuntimeError as e:
        bad = [str(e)]
    if bad:
        print("止めました。使用者に知らせる。作りかけの動画は残っているので、つながったら run.py go で続きから:\n" + "\n".join(bad)); sys.exit(3)


if __name__ == "__main__":
    guard(sys.argv[1:])
import align, figs, hook, join, photo, prompts, review, settings, split, voice
import v1_kind, v7_words, v8_names, v9_source, v11_glyph

WORK = os.environ.get("VISIS_WORK", os.path.join(HERE, "work"))
FIX_MAX, CLIP_MAX, PICS, MAKE = 1, 8, 6, 3
SONG_MAX = 10                                                    # 歌の1場面の長さ。8秒の動く絵を、少しゆっくりにして合わせる
NOAI = ("product", "panel")                                      # プログラムが動かす場面。動く絵6本の数に入れない
STAGES = ["設定", "フック", "台本", "台本のチェック", "薬機法と中身", "声", "テロップ", "チェック1", "絵の指示", "止まった絵", "チェック2", "動く絵", "つなぐ", "チェック3", "ためる"]


ME = "見る担当1人への頼み。自分1人で見る。\n"
# 何も付けないと、exec は10秒で裏に回り、終わったかを見に行くたびに全部読み直す（12月25日の52章で14回）
EXEC = "run.py を動かす時は、exec に yield_ms=300000 を付けて、終わるまで1回で待つ。裏に回った時は、結果が届いたらすぐ続ける。"


# 終わりに必ず出す「次に行く所」。もとの記事の住所で自動で決まる：(声で言う文, 終わりの画面の文, QRの下の字)。声の文は、プログラムが台本の最後に足す
GO = {"blog": ("くわしくは、ブログはこちらへ。", "ブログはこちらへ", "この記事を読む"), "skinbook": ("くわしくは、肌図鑑はこちらへ。", "肌図鑑はこちらへ", "この章を読む"),
      "home": (None, "VISISはこちらへ", "VISISを見る")}
# どの動画でも同じ。悪く言う時の言い方（種類を丸ごと悪く言うと、入れていない所まで悪く言う事になる）
WARUI = "**悪いと言う時は、物の名前でなく、成分の働きで言う**：「〜クリームはだめ」でなく「界面活性剤が、ラメラを溶かす」。会社や商品の名前は出さない。働きは、記事のとおりに言い切る。**「必ず」「安全」「一番」「初めて」は、台本、フックの案、題名、投稿文のどこにも書かない**。"
LYRIC = """記事 {art} を読み、歌詞を書いて {out} に置く。書くのは歌詞だけ。絵や場面は、曲ができてから決めるので、図も見ない。
形: {{"goal":"見た人が、何を分かるようになるか","example":"歌の中で見せる実物を1つ","drafts":[{{"story":["つかみ","わけ","答え"],"lines":[{{"text":"歌詞の1行","from":"article.txt の文を1字も変えずに写す"}}]}} を3案],"title":"PR ...","caption":"...","evidence":[]}}
**3案書く**：切り口を変える（ふだんの場面から始める、みんなが信じている事をひっくり返す、起きる結果から始める、など）。同じ行を使い回さない（ほかの案と同じ行は2行まで）。見る担当が一番良い1案を選ぶ。選んだ後は直さないので、どの案も、そのまま歌にできる出来にする。
**先に、記事の一番言いたい事を1文で決める**。3案とも、切り口が違っても、言いたい事はそれにする。見る担当が、1行ずつ記事の文と並べて、同じ意味かを見る。
**良い歌詞の基準**：
・**from と同じ意味**：短くしてよいが、別の物や別の出来事に変えない（記事が「ダメージになる」なら「傷が増える」にしない）。同じ from を使うのは2行まで（それより多いと、同じ話の繰り返しになる）。
・**記事より強く言わない**：記事が「負担になる」なら「壊す」にしない。「〜の事がある」を「〜だ」にしない。別の文の強い言葉を、ここに持って来ない。
・**言う事は1つだけ**：先に story に、4行ごとの話を1文ずつ、3つ書く。つなげて読むと、1つの話になる事。記事の全部を入れない。story に要らない話は、良い話でも捨てる。
・**12行。4行で1つの話**：1から4行目＝つかみ（見る人のふだんの場面か、え、そうなの？と思う事）、5から8行目＝そのわけ（何がそうするのかを、最初に名前で言う）、9から12行目＝サビ（答え。新しい物の話を出さず、前の8行に出た物だけで締める。最後の2行で、この歌で一番言いたい事を言い切る）。
・**1行が1つの文で、絵が浮かぶ**：「前半、後半」を「、」で分け、合わせて7字から16字。「〜すれば、〜になる」「〜は、〜だ」のように、前半と後半で意味がつながる。名前だけの行（「〜という、〜層」「〜のために、〜剤」）は書かない。
・**韻**：4行のうち3行は、終わりの2音の響き（たい、ない、かい）か、終わりの1字（泣く、付く、ほどく）をそろえる。同じ言葉で終わる行は、4行に2つまで（「溶かす」「溶かす」「溶かす」は、韻ではなく繰り返し）。「ない」で終わる行は、歌の全部で4行まで（「〜ない」ばかりは、韻でなく、暗い歌になる）。
・**どの行も、前の行を受ける**。急に別の物の話を入れない。同じ事を言い直さない。同じ大事な言葉は3行まで。
・{warui}
・**耳で1回聞いて分かる言葉だけ**。声に出して読み、ふつうの日本語で言わない縮め方（「守るで決まる」「壁を一時溶かす」）は直す。むずかしい名前は2つまで。説明の行は作らない。「〜だよ」「〜してね」の話しかけは3行まで。
見本（形だけまねる。言葉は使わない）：「水をやりすぎれば、根っこが泣く／日なたに置けば、つぼみが付く／支えを立てれば、風にもなびく／毎日見てれば、花が咲く」
{rap}**歌い出しの1行目**は、流し見の指を止める言葉。次の型のどれかで、題名と同じ言葉を入れて言い切る（最初の画面に、大きな見出しとしても出る）。
{kinds}"""
RAP = """**この歌はラップ**（使用者の希望：{style}）。韻を、いちばん大事にする：4行のうち3行は、終わりの2音の響き（母音）を、**違う言葉で**そろえる（形の見本：「かじった氷／にぎわう通り／始まる踊り」。この言葉は使わない。この記事の言葉から、響きのそろう言葉を自分で探す）。「守る・見つめる・答える」のように「る」や「す」が同じだけの行は、韻に数えない。同じ言葉で終わる行は、歌の全部で1回だけ。
**韻のために、意味を捨てない**：どの行も、その行だけを友だちに言って、何がどうなのかが通じる文にする。物の名前を2つ並べただけの行（「世界の流れ、肌の負担」）、言葉を足さないと分からない行（「悩みが普段」「自分の目で、肌の課題」）は、韻を踏んでいてもだめ。合う言葉が無ければ、韻の響きの方を変える。
"""
TALK = "(だよ|だね|よね|てね|ようね|です|ます|ません|しよう|みよう|なの|かな)[。！？!?]?$"
# 1本ずつで完結（お客さんが順番を変えて出しても通じるように）。4種類とも同じ
SERIES = "次回|前回|前の動画|次の動画|この前の|昨日の動画|明日の動画|第[0-9０-９一二三四五六七八九十]+[話回]|シリーズ|続きは(また|次|明日)|また(次|明日|今度)"


class Wait(Exception):
    """AIか使用者がする事"""


class Bad(Exception):
    """不合格。直しは1回だけ"""


def jload(p):
    return json.load(open(p, encoding="utf-8"))


def jsave(o, p):
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def lock(d):
    """同じ動画で、run.py が2つ同時に動かないようにする（12月25日：声を作っている間にもう1つ動き、同じ段の見る担当が余分に立った）。前のが終わるまで待つ"""
    f = open(os.path.join(d, ".lock"), "w"); fcntl.flock(f, fcntl.LOCK_EX)
    return f


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]


class Job:
    def __init__(self, d):
        self.d = d = os.path.abspath(d)
        self.sp = os.path.join(d, "state.json")
        self.s = jload(self.sp)
        self.k = self.s["kind"]

    def p(self, *a):
        return os.path.join(self.d, *a)

    def set(self):
        a = settings.load()
        return {**a, **a.get(self.k, {})}

    def keep(self, name, files):
        self.s["ok"][name] = {f: sha(self.p(f)) for f in files}

    def where(self):
        """もとの記事の住所から、終わりに案内する所を決める。受け答え型や歌も、記事から作った時はその記事へ"""
        u = self.s["source"]
        return "skinbook" if "visis.jp/blogs/visis-skin-book" in u or "visis.jp/pages/skin-book" in u else "blog" if "visis.jp/blogs/" in u else "home"

    def url(self, base):
        return f"{base}{'&' if '?' in base else '?'}ref={self.set()['ref']}"

    def mite(self):
        """下見：作った担当が出す前に自分で使う。直しの回数には数えない。先へも進めない"""
        try:
            getattr(self, "st_" + ("動く絵" if STAGES[self.s["at"]] in ("動く絵", "チェック2") else "台本のチェック"))()
        except (Wait, Bad) as e:
            self.why("下見", e); print(f"まだだめ。直してからもう一度:\n{e}"); return 1
        print("プログラムの下見は合格"); return 0

    def why(self, name, e):
        """だめだった理由を、出た文のまま why.txt に残す。後で、どこで一番つまずくかを数えて、最初の頼み方を直すため"""
        with open(self.p("why.txt"), "a", encoding="utf-8") as f:
            f.write(f"【{name}】{e}\n")

    def ruling(self, text):
        """不合格を、止めるか、1回直した後なら出すか決める。薬機法、PR、QR、名前、中身の間違い、壊れた動画は、必ず止める。"""
        name, f = STAGES[self.s["at"]], self.s["fix"].get(STAGES[self.s["at"]], [])
        soft = {"台本のチェック": "最初の1文が|1文が長い", "薬機法と中身": "つながり:|フック:|" + re.escape(review.MEAN) + ":", "チェック1": r"\[不合格\] (8|22) ", "チェック2": "|".join(re.escape(x) + ":" for x in [review.MEAN, *review.ITEMS["stills"]] if not x.startswith("商品")), "チェック3": r"\[不合格\] (14|16|19) |" + "|".join(re.escape(x) + ":" for x in review.ITEMS["moved"])}.get(name)
        ng = [x for x in text.splitlines() if x.startswith("[不合格]")] or [x for x in text.splitlines() if x.strip()]
        if len(f) < self.tries(name) or self.seen(name) in f or not soft or not all(re.match(soft, x) for x in ng) or "調べられない" in text:
            raise Bad(text)
        self.s.setdefault("note", []).append(f"{name}: " + " / ".join(ng)); print(f"[1回直したので進める] {name}: " + " / ".join(ng))

    def tries(self, name):
        """直す回数。歌詞は、選べる案が無い時に、2回まで3案を書き直す"""
        return 2 if self.k == "song" and name == "薬機法と中身" else FIX_MAX

    def seen(self, name):
        key = jload(self.p("script.json")) if os.path.exists(self.p("script.json")) else None
        return hashlib.sha256((name + json.dumps(key, ensure_ascii=False) + self.now(name)).encode()).hexdigest()[:12]

    def give(self, name, todo, files=(), look=(), mite=False, see=False, go=True):
        """作る仕事は、進める役が自分でする（see=False）。見る仕事だけ、新しい担当1人に頼む（see=True）。
        担当に渡すたびに約20万から60万トークンかかるので、作る担当は分けない（12月25日の実測）。控えは task_○○.txt"""
        cmd = f"{sys.executable} {os.path.join(HERE, 'run.py')}"
        t = todo.strip() + ("\n見直し（だめなら直す。2回まで）:" + "".join(f"\n・{x}" for x in look) if look else "")
        t += ("\n見るファイル（1回でまとめて読む）: " + "、".join(files) if files else "") + f"\n終わったら: {cmd} " + (f"mite {self.d} && {cmd} " if mite else "") + f"go {self.d}"
        if not go:
            t = t[:t.rindex("\n終わったら: ")]
        if see:                                                  # 見る担当を待つ間は、同じ返事の中の命令1つで待つ（担当が終わるたびに起きると、そのたびに全部読み直す）
            t = ME + t[:t.rindex("\n終わったら: ")] + "\n道具は3回まで。開く絵は、一覧の1枚（図の一覧があれば、それも）だけ。答えを置いたら「できた」とだけ返す。できない時は、わけを1行で返す。"
        open(self.p(f"task_{name}.txt"), "w", encoding="utf-8").write(t)
        return (f"[見る担当1人に頼む]（担当を立てるのと同じ返事の中で、続けてこれも動かす: {cmd} wait {self.d} {name[7:]}）\n" if see else "[進める役がする]\n") + t

    # ---- 1つずつの段 ----
    def st_設定(self):
        m = settings.missing(settings.load(), "before")
        if m:
            raise Wait("使用者に聞く: " + m[0]["ask"] + "（答えは settings.py set で入れる）")
        if self.k not in settings.load()["kinds"]:
            raise Wait("この種類の設定が無い。settings.py で種類を足す")

    def st_フック(self):
        if not os.path.exists(self.p("hook-line.txt")):          # 前もって調べた形があればそれを、無ければ順番に選ぶ（担当は要らない）
            form = [f"{k}：{v}" for k, v in hook.KIND.items()]
            open(self.p("hook-line.txt"), "w", encoding="utf-8").write("\n".join(form))

    def article(self):
        """元の記事の本文を article.txt に置く。台本の1文ずつを、これと見比べる"""
        if not (os.path.exists(self.p("article.txt")) and os.path.exists(self.p("figs.txt"))):
            try:
                import html, urllib.request
                q = urllib.request.Request(self.s["source"], headers={"User-Agent": "Mozilla/5.0"})
                h = urllib.request.urlopen(q, timeout=240).read().decode("utf-8", "replace")
                m = re.search(r"(?s)<article.*?</article>", h) or re.search(r"(?s)<main.*?</main>", h)
                h = re.sub(r"(?s)<(script|style|svg|nav|form).*?</\1>", "", m.group() if m else h); pics = figs.pick(h)
                h = html.unescape(re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", "", re.sub(r"(?i)<(br|/p|/h\d|/li|/tr|/td|/th|/div)[^>]*>", "\n", h))))
                h = re.sub(r"\s*\n\s*", "\n", h).strip()
                if len(h) < 300:
                    raise OSError("本文が短い")
                open(self.p("article.txt"), "w", encoding="utf-8").write(h); open(self.p("figs.txt"), "w", encoding="utf-8").write("\n".join(pics))
            except (OSError, ValueError):
                raise Wait(f"記事 {self.s['source']} を browser.open で1回だけ開き、本文だけを、1字も変えずに {self.p('article.txt')} に write で置く。同じページから、本文の中の絵の住所（cdn.shopify.com か visis.jp/cdn の .jpg .png .webp）を、上から順に1行に1つ、{self.p('figs.txt')} に置く（その図を見本に、動画の絵を作る。1つも無ければ「なし」と書く）。両方置いたら go")

    def st_台本(self):
        self.article()
        if self.k == "song":
            if not os.path.exists(self.p("script.json")):
                raise Wait(self.give("script", LYRIC.format(rap=RAP.format(style=self.set()["style"]) if "ラップ" in self.set().get("style", "") else "", warui=WARUI, art=self.p("article.txt"), out=self.p("script.json"), kinds="\n".join(f"・{k}：{v}" for k, v in hook.KIND.items())), [self.p("article.txt"), os.path.join(HERE, "checks", "review_yakki.md")],
                                     ["声に出して、手拍子に合わせて歌えるか。1行だけ長い、短いが無いか", "続けて読んで、同じ言葉や同じ話が何度も出ていないか", "歌だけ聞いて、何の話で、何が答えか分かるか", "どの行も、from の文と同じ意味か", "review_yakki.md の1から7を、自分で全部合格にできるか"], True))
            return
        n = figs.get(self.d)
        none = "この記事からは、図が1枚も取れていない。ページに図があるなら、書く前に figs.txt を取り直して go。"
        if not n and none not in self.s.setdefault("note", []):
            self.s["note"].append(none)
        if not os.path.exists(self.p("script.json")):
            cut, shot = review.last(self.d)
            raise Wait(self.give("script", ("" if n else none + "\n") + (f"**前の動画と同じ場面にしない**：絵の型の「{'、'.join(sorted(cut))}」は使わない。" if cut else "") + (f"語り部の shot は「{'、'.join(sorted(prompts.FACE['narrator'] - shot))}」にする。" if len(shot) == 1 else "") + f"""ほかの動画のフォルダの台本は開かない（同じ動画になる）。記事 article.txt を読み、台本を書いて {self.p("script.json")} に置く。
書く前に、goal（見た人が、今日から何をできるようになるか。1文）と example（それを見せる実物の例。1つ）を決める。どの文も、goal に要る物だけにする。
形: {{"goal":"...","example":"...","hooks":[{{"型":"逆","text":"20字まで","head":["8字まで","8字まで"],"from":"article.txt の文を写す"}} を違う型で3つ],"lines":[{{"text":"話す文","from":"article.txt の文を1字も変えずに写す","scene":{{"type":"narrator","shot":"顔の寄り","show":"しぐさ"}} か {{"type":"show","cut":"絵の型","board":[]}} か {{"type":"product","photo":"No.1"}}}}], "title":"PR ...", "caption":"...", "evidence":[]}}
場面の type: """ + "、".join(sorted(prompts.KIND[self.k])) + """。
終わりに「""" + str(GO[self.where()][0] or GO["home"][1]) + """」を、プログラムが足す。だから、最後の文は「今日やる事」で終わらせ、ブログや肌図鑑の案内は自分で書かない。
**フックは案を3つ**。スマホを流し見している人の指を、最初の2秒で止める。型は次から3つ選ぶ。lines の最初の文は、1つ目の案と同じにする。見る担当が一番強い案を選び、プログラムが入れ替えるので、どの案でも2文目につながるように書く。大げさなうそ、怖がらせるだけの言葉はだめ。head は、最初の画面いっぱいに大きく出す見出し。text と同じ事を、もっと短く言い切る（例：「汗は」「汚れじゃない」）。
""" + "\n".join(f"・{k}：{v}" for k, v in hook.KIND.items()) + """
**最初の場面は説明の絵（type "show"）**。人が座ってほほえむ絵から始めない。話の中身が一番分かる、動きのある型を選ぶ。board は付けない（見出しが出るため）。
""" + WARUI + """
**1本で完結させる**：この1本だけを見た人に、全部通じるようにする。前の動画や次の動画の話をしない。
**先に絵を決める**：1文ごとに「この時、画面に何を見せるか」を決めてから、文を書く。""" + review.MEAN + "にする。" + review.HOW + """。同じ人の寄りは続けず、間に説明の絵を入れる。
**絵は全部で6枚まで**（Museの動画の道具は、1回の頼みで6本まで）。1枚の絵で話すのは44字まで。同じ絵のまま次の文を話す時は、scene の代わりに "same": true と、"key"（その文の要点。12字まで。長い場面は、後半が字の板の画面に切り替わり、そこに大きく出る）を書く。最後の絵は、終わりの決まった文も入るので30字まで。
**むずかしい言葉は1本に2つまで**。出したらすぐ、家にある物に例えて説明する（例：「ラメラという、ミルフィーユみたいな層」）。英字の略号は、声にも板にも出さない。中学生が1回聞いて分かる話にする。
**友だちに話すように書く**（声は、書いた文のとおりにしか話せない。ぶつ切りだと不自然な声になる）。1文は15字から40字。「〜って」「たとえば〜があったら、それは」のように、前の文とつなげる。説明の文を並べない。
**元の記事と同じ意味にする**：1文ずつ from と並べて、順番（前の方か後ろの方か）、量、成分の種類、言い切りの強さが同じか見る。続けて言うと別の意味に聞こえる並べ方もしない。
""" + (f"""**説明の絵（type "show"）は、記事の図を元にする**。先に figs.jpg（この記事の図{n}枚。FIG 番号つき）を見て、話の順に、どの図のどこを見せるかを決めてから、文を書く。説明の絵の半分以上は図から選ぶ（写真、グラフ、表は、見本にならないので選ばない。それしか無い記事は、図を使わず、script.json に "photo_only": true と書き、下の型だけで作る）。
形：{{"type":"show","fig":1,"part":"図のどこの何が、どうなっているか","at":[5,30,35,70],"move":"どう動くか","board":[]}}
part は、図の1か所だけを、形が分かるように書く（毛穴、肌、骨など、形のあるしくみだけ。字、記号、人の所は選ばない）。at は、その所の [左, 上, 右, 下]（figs.jpg の赤い目盛りの %）。プログラムがそこだけ切り取って見本にするので、字や人を入れずに、絵だけを囲む。同じ所は1回だけ。図の中の言葉は、board か声で出す。
図に無い話や、字と記号と人の図は、cut に次の型の名前を書く：
""" if n else """**説明の絵（type "show"）は、cut に絵の型の名前を書くだけ**。続けて同じにしない：
""") + "\n".join(f"・{w} → {k}" for k, (w, _, _) in prompts.CUTS.items()) + """
「人の場面」の形：{"type":"show","cut":"人の場面","place":"寝室の窓ぎわ","do":"床に座り、両手をひざに置いて、ゆっくり息を吸っている","board":[]}
「しくみ」の形：{"type":"show","cut":"しくみ","do":\"""" + prompts.MIHON + """\","board":[]}（do は書き方の見本。写さずに、その文の物の形を書く）
語り部（type "narrator"）は2場面まで。口は動かさず、声だけ流れる。shot は「顔の寄り」か「人の引き」。show には、しぐさだけを短く書く（例：首をかしげる）。
**絵の元**：VISISの商品＝type "product"、photo に No.0 か No.1 か No.2（公式の写真をプログラムが動かす）／説明の絵＝記事の図か cut／字と数字＝board。
VISISの商品は、VISISの商品の話をする文だけに出す。成分や他社の話の横に出さない。
成分の名前や数字は board に書く（プログラムが正しい字で板に出し、話した所を光らせる。4行まで、1行12字まで）。""", [self.p("article.txt"), *([self.p("figs.jpg")] if n else []), os.path.join(HERE, "data", "moto.md"), os.path.join(HERE, "checks", "review_yakki.md")],
                                 ["フックの案3つが、どれも「え、そうなの？」か「自分の事だ」と思える強さか。弱い案は、もっと言い切る形に書き直す", "声に出して読んで、前の文から次の文へ話がつながるか", "絵を見ずに声だけ聞いても、話が全部分かるか（「これ」「この名前」とだけ言わない）", "review_yakki.md の1から8を、自分で全部合格にできるか"], True))

    def st_台本のチェック(self, loose=False):
        """歌は3案のうち、検査に通った案だけを残す（2案以上）。直し続けると悪くなるので、選ぶ（12月28日）"""
        self.article(); f = self.p("script.json"); c = jload(f)
        if self.k != "song" or not c.get("drafts"):
            if not c.get("lines"):
                raise Bad("drafts に、歌詞を3案書く")
            return self.one(loose)
        base, ok, ng = {k: v for k, v in c.items() if k not in ("drafts", "lines", "story")}, [], []
        for i, d in enumerate(c["drafts"], 1):
            jsave({**base, **d}, f)
            try:
                same = [x["text"] for x in d["lines"] if any(x["text"] == y["text"] for o in ok for y in o["lines"])]
                if len(same) > 2:
                    raise Bad(f"ほかの案と同じ行が{len(same)}行ある（2行まで）: " + " ／ ".join(same))
                self.one(loose); x = jload(f); base["title"] = x["title"]; ok.append({k: x[k] for k in ("story", "lines")})
            except Bad as e:
                ng.append(f"案{i}「{d['lines'][0]['text']}」:\n{e}")
        if len(ok) < 2:
            jsave(c, f); raise Bad("検査に通った案が足りない（2案以上）。通った案はそのまま、だめな案だけ直すか、新しく書く\n" + "\n".join(ng))
        jsave({**base, "drafts": ok, **ok[0]}, f)

    def one(self, loose=False):
        c = jload(self.p("script.json")); go = GO[self.where()][0] if self.k != "song" else None
        n = kata(c)                                              # 「I型」は「アイ型」と読まれるので、声も画面も「1型」にそろえる
        if n != c:
            c = n; jsave(c, self.p("script.json"))
        if go and c.get("lines") and c["lines"][-1]["text"] != go:   # 「次に行く所」が最後に無ければ、足す
            c["lines"] = [x for x in c["lines"] if x["text"] != go] + [{"text": go, "from": "決まった終わりの文", "same": True, "key": GO[self.where()][1]}]
            jsave(c, self.p("script.json"))
        if "PR" not in c.get("title", ""):                       # 題名のPRは、忘れたらプログラムが付ける
            c["title"] = "PR " + c.get("title", ""); jsave(c, self.p("script.json"))
        hooks = []
        if self.k == "song":                                     # 歌は、歌い出しの1行だけ
            hooks = hook.weak(c["lines"][0]["text"], c.get("title", ""))
        elif self.k != "talk":
            hooks = hook.check(c)
            if not hooks:
                hook.put(c); jsave(c, self.p("script.json"))
            s0 = c["lines"][0].get("scene") or {}
            if s0.get("type") == "narrator" or s0.get("board"):
                hooks.append("最初の場面は、説明の絵（type show、board なし）にする。人が座っている絵では、指が止まらない")
            hooks += v7_words.check([t for x in c.get("hooks") or [] for t in [x.get("text", ""), "".join(x.get("head") or [])]]) + v11_glyph.check([t for x in c.get("hooks") or [] for t in [x.get("text", ""), *(x.get("head") or [])]])
        L = [x["text"] for x in c["lines"]]
        series = [f"1本で完結していない「{m.group()}」: 「{t[:30]}」" for t in L + [c["title"], c["caption"]] for m in re.finditer(SERIES, t)]
        bad = v1_kind.check({"kind": {"skinbook": "skinbook", "talk": "bee"}.get(self.k, self.k)})
        bad += hooks + series + v9_source.check({"source": self.s["source"], "evidence": c.get("evidence")})
        word = settings.load()["card_word"]
        bad += v7_words.check(L + [c["title"], c["caption"], word]) + v8_names.check(L + [c["title"], c["caption"]])
        bad += v11_glyph.check(L + [c["title"], c["caption"], word])
        bad += [f"元の文が書いていない: 「{x['text']}」" for x in c["lines"] if not x.get("from")]
        bad += self.facts(c)
        bad += [f"{k} が無い（{w}）" for k, w in (("goal", "見た人が、今日から何をできるようになるか"), ("example", "見せる実物の例を1つ"), *([("story", "4行ごとの話を1文ずつ、3つ")] if self.k == "song" else [])) if not c.get(k)]
        n = [len(split.norm(t)) for t in L]
        if self.k == "song":
            fr = [x.get("from", "") for x in c["lines"]]
            bad += self.lyric(L, c.get("story") or (), "ラップ" in self.set().get("style", "")) + [f"同じ記事の文から{fr.count(f)}行も書いている（2行まで）: 「{f[:40]}」。同じ話の繰り返しになるので、別の文の話にする" for f in dict.fromkeys(fr) if fr.count(f) > 2]
        if self.k == "talk":
            same = [w for w in re.findall(r"[一-龥]{2,}|[ァ-ヴー]{3,}|[A-Za-z]{3,}", c["title"]) if w in L[0] and w != "PR"]
            ask = re.search(r"[？?]|ません|実は|じつは|知らない|違|なのに|損", L[0])
            if n[0] > 20 or not ask or not same or re.match("(1|一|ひと)つ目|まず|だから|つまり|なお", L[0]):
                bad.append(f"最初の1文がフックになっていない（20字まで。何の話かが分かるように題名と同じ言葉を1つ入れて、問いかけか意外な事実にする）: 「{L[0]}」")
        bad += [f"1文が長い（{k}字。40字まで。2つに分ける）: 「{t}」" for t, k in zip(L, n) if k > 40]
        if self.k in ("blog", "skinbook"):                       # 話し言葉になっているか（ぶつ切りだと、声が不自然になる）
            short = [t for t, k in zip(L[1:-1], n[1:-1]) if k < 11]
            if len(short) > 2:
                bad.append(f"短い文のぶつ切りが多い（{'、'.join(short[:4])}）。「〜って」「だから」「〜があったら、それは」などで、人に話すようにつなげる")
            for a, b, c3 in zip(L, L[1:], L[2:]):
                e = [re.sub("[。、！？!?]", "", x)[-3:] for x in (a, b, c3)]
                if e[0] == e[1] == e[2]:
                    bad.append(f"文の終わりが3回続けて同じ（〜{e[0]}）。「〜よね」「〜なんです」「〜かも」などに変える: 「{c3}」")
            bad += [f"文が途中で切れている: 「{t}」。最後まで話し言葉で言い切る" for t in L[1:-1] if re.search("[一-龥ァ-ヴー][。]?$", t)]
        if self.k != "song":                                     # 歌の場面は、曲ができてから決める
            bad += self.pics(c)
        try:
            jsave([split.chunks(t) for t in L], self.p("chunks.json"))
            sc = [] if self.k == "song" else self.scenes([i for i in range(len(L))], len(L)); prompts.orders(self.k, sc, self.set())
        except ValueError as e:
            bad.append(str(e))
        if loose:                                                # 見る担当の言い換えを入れる時は、字数の少しの超え、フックの形、図の数では止めない（絵が文と同じ事の方が大事）
            bad = [b for b in bad if not re.match("フックの案|歌詞の|head は|最初の1文がフック|短い文のぶつ切り|文の終わりが3回|文が途中で切れて|1文が長い（4[0-9]字|1枚の絵で話す文が長い（(4[5-9]|5[0-4])字|説明の絵[0-9]+場面のうち", b)]
        if bad:
            self.ruling("\n".join(bad))

    def pics(self, c):
        """場面分けの決まり"""
        cut, shot = review.last(self.d) if self.k != "song" else (set(), set()); sc = [x.get("scene") or {} for x in c["lines"]]
        again = [f"前の動画と同じ絵の型: 「{x['cut']}」。ほかの型か、記事の図にする" for x in sc if x.get("cut") in cut]
        again += [f"語り部の写し方が前の動画と同じ（{x['shot']}）。「{'、'.join(sorted(prompts.FACE['narrator'] - shot))}」にする" for x in sc if x.get("type") == "narrator" and len(shot) == 1 and x.get("shot") in shot]
        return again + figs.check(c["lines"], figs.count(self.d), c.get("photo_only")) + prompts.look(self.k, c["lines"]) + v11_glyph.check([t for x in c["lines"] for t in (x.get("scene") or {}).get("board") or []]) + ([] if "scene" in c["lines"][0] else ["最初の文に場面が無い"])

    def lyric(self, L, story=(), rap=False):
        """歌詞の形：長さがそろい、韻を踏み、同じ言葉ばかりでなく、話し言葉でない"""
        import v6_heard
        n, bad = [len(split.norm(t)) for t in L], []
        if len(L) != 12:
            bad.append(f"歌詞の行の数が違う（{len(L)}行。4行の話を3つで、12行）")
        bad += [f"歌詞の1行の長さが違う（{k}字。7字から16字）: 「{t}」" for t, k in zip(L, n) if not 7 <= k <= 16]
        bad += [f"歌詞の行が、前半と後半に分かれていない（「、」を1つ入れる）: 「{t}」" for t in L if len([x for x in re.split("[、 　]", t.strip("、。")) if x]) != 2]
        talk = [t for t in L if re.search(TALK, t)]
        if len(talk) > 3:
            bad.append(f"歌詞の終わりが、話し言葉ばかり（{len(talk)}行。3行まで）: " + " ／ ".join(talk))
        for t in L:                                              # 「守るが先だ」「守るで決まる」。動きの言葉を、そのまま物の名前のように使っている
            k = list(split._t.tokenize(t)); w = [x for x in k if not x.part_of_speech.startswith("記号")]
            for n, (a, b) in enumerate(zip(w, w[1:])):           # 「洗うが、乾く」は続きの「が」なので通す。後ろに動きの言葉が無い「守るが、大切」は止める
                c_, on = w[n + 2:], f"{a.surface}{b.surface}、" in t
                if a.part_of_speech.startswith("動詞") and a.infl_form == "基本形" and b.surface in ("が", "を", "で") and c_ and c_[0].part_of_speech.startswith(("名詞", "動詞", "形容詞", "副詞")) and not (b.surface == "が" and on and any(x.part_of_speech.startswith("動詞") for x in c_)):
                    bad.append(f"ふつうの日本語でない縮め方: 「{t}」。「{a.surface}事{b.surface}」のように言うか、言い方を変える")
        words = {}
        for t in L:
            for w in set(re.findall("[一-龥]{2,}|[ァ-ヴー]{2,}|[A-Za-z]{3,}", t)):
                words.setdefault(w, []).append(t)
        bad += [f"歌詞の中に「{w}」が{len(v)}行ある（3行まで）。別の言い方か、別の話に変える" for w, v in words.items() if len(v) > 3]
        row = {"ア": "アカガサザタダナハバパマヤャラワァ", "イ": "イキギシジチヂニヒビピミリィ", "ウ": "ウクグスズツヅヌフブプムユュルゥヴ", "エ": "エケゲセゼテデネヘベペメレェ", "オ": "オコゴソゾトドノホボポモヨョロヲォ"}
        def tail(t):
            """終わりの1音と、終わりの2音の響き（母音）"""
            m = re.findall("[ァ-ヴー][ャュョァィゥェォ]?", v6_heard.kana(t)); v = []
            for x in m:
                v.append(v[-1] if x == "ー" and v else next((k for k, w in row.items() if x[-1] in w), x))
            return m[-1:], v[-2:]
        no = [t for t in L if re.search("ない[。]?$", t)]
        if len(no) > 4:
            bad.append(f"「ない」で終わる行が{len(no)}行ある（4行まで）。「〜になる」「〜が泣く」のように、見える姿で言う")
        half = lambda t: re.split("[、 　]", t.strip("、。"))
        hs = [x for t in L for x in half(t)]
        bad += [f"「{x}」が{hs.count(x)}回ある。同じ言葉の繰り返しは、韻ではない。響きの同じ、別の言葉にする" for x in dict.fromkeys(hs) if x and hs.count(x) > 1]
        for i in range(0, len(L), 4):
            w = [[k.surface for k in split._t.tokenize(half(t)[-1])][-1] for t in L[i:i + 4]]
            bad += [f"歌詞の{i + 1}行目からの4行で、「{x}」で終わる行が{w.count(x)}行ある（2行まで）。響きの同じ、別の言葉にする" for x in dict.fromkeys(w) if w.count(x) > 2 and x != "ない"]
        if rap:                                                  # 「普段」「判断」を何度も使うと、韻ではなく繰り返しになる
            w = [[k.surface for k in split._t.tokenize(half(t)[-1])][-1] for t in L]
            bad += [f"「{x}」で終わる行が{w.count(x)}行ある。ラップでは、同じ言葉で終わるのは1回だけ。響きの同じ、別の言葉にする" for x in dict.fromkeys(w) if w.count(x) > 1]
            bad += [f"韻の見本の言葉「{x}」を写している。この記事の話の言葉にする" for x in dict.fromkeys(w) if x in ("氷", "通り", "踊り")]
        who = re.findall("([一-龥]{2,}|[ァ-ヴー]{3,})が", story[1]) if len(story) > 1 else []
        if who and not any((w[-1] if "一" <= w[-1] <= "龥" else w[-5:]) in "".join(L[4:8]) for w in who):   # 「水と油混ぜて、ラメラを溶かす」では、何が溶かすのか分からない
            bad.append(f"5から8行目に、何がそうするのか（story の「{'、'.join(who)}」）が出ていない。5行目で「〜が、〜を〜」と名前で言う")
        front = "".join(L[:8])
        for t in L[8:]:                                          # サビで、急に別の物の話が出ていないか
            m = re.match("(.+?)[はも]$", half(t)[0]); x = [w for w in re.findall("[一-龥]{2,}|[ァ-ヴー]{3,}", m.group(1)) if w not in ("近道", "秘密", "今日", "今夜", "毎日", "自分")] if m else []
            if x and not any(c in front for c in (x[-1] if re.match("[一-龥]", x[-1]) else [x[-1]])):
                bad.append(f"サビに、前の8行に無い「{x[-1]}」の話が出ている: 「{t}」。この歌の話で締める")
        for i in range(0, len(L), 4):
            e = [tail(t) for t in L[i:i + 4]]
            if len(e) == 4 and max(sum(x[k] == y[k] for y in e) for x in e for k in ((1,) if rap else (0, 1))) < 3:
                bad.append(f"歌詞の{i + 1}行目からの4行で、行の終わりがそろっていない（{'、'.join(re.split('[、 　]', t.strip('、。'))[-1] for t in L[i:i + 4])}）。3行は、終わりの2音の響き{'（母音）を、違う言葉でそろえる。ラップなので、終わりの1字だけでは足りない' if rap else 'か、終わりの1字をそろえる'}")
        return bad

    def facts(self, c):
        """元の記事との見比べ。from が本当に記事にある文か。絵の枚数と、1枚で話す長さ"""
        bad, z = [], lambda t: re.sub(r"[\s、。，．・「」『』（）()！？!?：:]", "", t)
        art = z(open(self.p("article.txt"), encoding="utf-8").read()) if os.path.exists(self.p("article.txt")) else None
        L = c["lines"]
        for x in L + [h for h in c.get("hooks") or [] if h.get("text") != L[0]["text"]] if art else []:
            f = x.get("from", "")
            if x["text"] == (GO[self.where()][0]) or f.startswith("http") and f in (c.get("evidence") or []):
                continue
            part = [z(p) for p in re.split(r"[。\n]|／|\.\.\.|…", f) if len(z(p)) >= 4]
            if not part or any(p not in art for p in part):
                bad.append(f"元の記事に無い文が from にある: 「{x['text']}」 ← 「{f[:40]}」")
        bad += [f"key が無い（その文の要点。12字まで）: 「{x['text']}」" for x in L if x.get("same") and not x.get("key") and self.k != "song" and not x.get("swap")]
        bad += [f"絵の型（cut）が無い: 「{x['text']}」。記事の図（fig、part、at、move）か、{'、'.join(prompts.CUTS)} から選ぶ" for x in L if (x.get("scene") or {}).get("type") == "show" and not x["scene"].get("cut") and not x["scene"].get("fig")]
        hw, seen = jload(os.path.join(HERE, "data", "facts.json"))["むずかしい言葉"]["言葉"], {}
        for i, x in enumerate(L):
            for w in hw:
                if w in x["text"] and not any(w in v for v in seen):
                    seen[w] = x["text"] + (L[i + 1]["text"] if i + 1 < len(L) else "")
        if len(seen) > 2:
            bad.append(f"むずかしい言葉が多い（{'、'.join(seen)}）。2つまで。ほかは、ふだんの言葉に言い換える")
        for w, t in seen.items():
            if self.k != "song" and not re.search("という|の事|のこと|まるで|みたい|ような|つまり|混ぜる|くっつ", t):
                bad.append(f"「{w}」の説明が無い。出した文か次の文で、家にある物に例えて説明する（例：「ラメラという、ミルフィーユみたいな層があります。」）")
        for x in L:
            for t in [x["text"]] + ((x.get("scene") or {}).get("board") or []) + [x.get("key") or ""]:
                if re.search(r"(?<![A-Za-z])(?!VISIS|PEG|PR|AEG|AAA|UV)[A-Z]{3,}", t):
                    bad.append(f"素人に分からない略号: 「{t}」。ふだんの言葉にする")
        if self.k == "blog" or self.k == "skinbook":
            pic, n = [], 0
            for x in L:
                if x.get("scene") or not pic:
                    pic.append(""); n += (x.get("scene") or {}).get("type") not in NOAI
                pic[-1] += x["text"]
            if n > 6:
                bad.append(f"絵が{n}枚ある（6枚まで）。同じ絵で話せる文は \"same\": true にする")
            bad += [f"1枚の絵で話す文が長い（{len(split.norm(t))}字。44字まで）: 「{t[:30]}」" for t in pic if len(split.norm(t)) > 44]
        return bad

    def st_薬機法と中身(self):
        """見る担当が書いた言い換えを、プログラムがそのまま入れる（別の担当に書き直させると、また外す。12月25日に2回起きた）。
        中身、つながり、フック：入れたら進む。薬機法の4つ：入れた後、新しい担当がもう一度見て、合格するまで進まない（2回まで）"""
        f = self.p("script.json")
        bad = review.read("yakki", [f], self.d, self.s["maker"])
        if self.k != "song" and bad and not bad[0].startswith(("まだ", "見た後", "作った")):   # 歌詞は、1行ずつ言い換えると流れと韻が壊れるので、書いた人が頭から書き直す
            only = all(b.startswith(review.MEAN) for b in bad)       # 絵の違いだけ
            hard, n = any(b.startswith(tuple(x + ":" for x in review.ITEMS["yakki"][:4])) for b in bad), self.s.get("swap", 0)
            old = open(f, encoding="utf-8").read()
            why = ""

            def put(text, pics):
                """入れて、検査に通れば None。だめなら元に戻して、わけを返す"""
                open(f, "w", encoding="utf-8").write(old)
                if not review.swap(f, self.p("review_yakki.json"), text, pics) or open(f, encoding="utf-8").read() == old:
                    open(f, "w", encoding="utf-8").write(old); return "入れる所が無い"
                try:
                    Job.st_台本のチェック(self, True)
                except Bad as e:
                    open(f, "w", encoding="utf-8").write(old); return str(e)

            def best():
                """全部。だめなら、通る直しだけを1つずつ足していく（1つの直しのせいで、良い直しまで捨てない）。絵の入れ替えは1回だけ"""
                nonlocal why
                for pics in ((False,) if n else (True, False)):
                    why = put(True, pics)
                    if not why:
                        return [True, pics]
                    keep = []
                    for i in range(len(jload(self.p("review_yakki.json")).get("直し") or [])):
                        e = put(keep + [i], pics); why = e or why
                        keep += [] if e else [i]
                    if (keep or pics) and not put(keep, pics):
                        return [keep, pics]
            how = best() if n < 2 else None
            if how:
                self.s["swap"], self.s["script"] = n + 1, sha(f)
                self.s.setdefault("note", []).append("台本: 見る担当の言い換えを入れた: " + " / ".join(bad) + (f"（入らなかった直しがある: {why}）" if why else ""))
                print("[自動の直し] 見る担当の言い換えを、台本に入れた")
                if not hard:
                    self.pick(f)
                    return self.keep("台本", ["script.json"])
            if why and not how:                                  # 1つも合わなかった時だけ出す。途中で「不合格」と出すと、合格しているのに止まる（12月31日）
                self.s.setdefault("note", []).append("台本: 見る担当の言い換えが、そのままでは入らなかった: " + why)
            if only:                                             # 絵だけの違いでは止めない。入れ替えの案が使えなければ、元の絵のまま進む
                self.s.setdefault("note", []).append("台本: " + " / ".join(bad)); self.pick(f)
                return self.keep("台本", ["script.json"])
        self.look("yakki", [f], ["元の記事か章の文", "足したエビデンス"], also=[figs.mark(self.d, jload(f)["lines"])] if figs.count(self.d) else [])
        self.pick(f)
        self.keep("台本", ["script.json"])

    def pick(self, f):
        """見る担当が選んだフックの案を、最初の文と見出しに入れる"""
        c = jload(f)
        if c.get("drafts"):
            n = int(str(jload(self.p("review_yakki.json"))["一番良い案"]).strip("案 番")); c.update(c.pop("drafts")[n - 1])
            self.s.setdefault("note", []).append(f"歌詞は案{n}（見る担当が選んだ）")
            jsave(c, f); jsave([split.chunks(x["text"]) for x in c["lines"]], self.p("chunks.json")); self.s["script"] = sha(f)
        if not c.get("hooks"):
            return
        a = str(jload(self.p("review_yakki.json")).get("フックの番号", "1")).strip()
        n = hook.put(c, int(a) if a in ("1", "2", "3") else None)
        jsave(c, f); jsave([split.chunks(x["text"]) for x in c["lines"]], self.p("chunks.json"))
        self.s["script"] = sha(f)
        self.s.setdefault("note", []).append(f"フックは{n}番「{c['hooks'][n - 1]['text']}」（見る担当が3つから選んだ）")

    def st_声(self):
        if self.k == "song":
            if not os.path.exists(self.p("voice.wav")):
                L, src = [x["text"] for x in jload(self.p("script.json"))["lines"]], next(iter(sorted(glob.glob(self.p("song.*")))), None)
                if self.s.get("lyric") != sha(self.p("script.json")):
                    raise Wait("使用者に、この歌詞をそのまま見せる。直したい所があれば、" + self.p("script.json") + " の text だけを直して go（検査からやり直す）。「いいよ」と言われたら " + f"{sys.executable} {os.path.join(HERE, 'run.py')} lyric {self.d}\n" + "\n".join(L))
                if not src:
                    import v6_heard
                    open(self.p("suno.txt"), "w", encoding="utf-8").write("\n\n".join(f"[{k}]\n" + "\n".join(v6_heard.say(t) for t in L[i:i + 4]) for i, k in ((0, "Verse"), (4, "Verse"), (8, "Chorus"))))
                    like = self.set().get("style") or "J-POP"; who = "" if re.search("男|女", like) else "男性の声、" if "男" in self.set().get("character", "") else "女性の声、"
                    raise Wait(f"""使用者に、次をそのまま渡す。曲が届いたら {self.p("song.mp3")}（wav なら song.wav）に置いて go。
曲を作ってください。1. Suno を開き、歌詞を自分で入れる形（Custom）にする。 2. 歌詞の所に、下の歌詞を貼る。 3. 曲の感じの所に「{who}{like}、はっきりした日本語、イントロなし、短い曲」と入れる（好きな感じに変えてよい）。 4. できた曲を聞いて、言葉がはっきり聞こえて、読み間違いが無い物を選び、ここに送る。PRに使うので、仕事で使ってよい契約（有料）の時に作った曲にする。
{open(self.p("suno.txt"), encoding="utf-8").read()}""")
                try:
                    a, b = align.song_cut(src, L, self.p("voice.wav"), self.p("tail.wav"))
                except ValueError as e:
                    os.replace(src, self.p("old_" + os.path.basename(src))); raise Wait(f"使用者に伝える：{e}。新しい曲を {src} に置いて go")
                jsave([a, b], self.p("song_times.json"))
        elif not os.path.exists(self.p("voice.wav")):
            voice.make([x["text"] for x in jload(self.p("script.json"))["lines"]], self.set()["voice"], self.d, who=self.set().get("character", ""))
        self.keep("声", ["voice.wav"])

    def key(self, x):
        """字の板に出す要点。台本の key が無ければ、文を短い言葉に分けて出す"""
        if x.get("key"):
            return [x["key"][:12]]
        t = ["".join(c) if isinstance(c, (list, tuple)) else c for c in split.chunks(x["text"])]
        return [w[:12] for w in t][:3]

    def scenes(self, starts, end, most=None):
        """most: 1つの場面の長さの上限（秒）。超える時は、文の切れ目で自動で分ける（1本のクリップは長くできない）"""
        out = []
        for x, t in zip(jload(self.p("script.json"))["lines"], starts):
            if x.get("scene"):
                if out:
                    out[-1]["end"] = t
                out.append({**x["scene"], "start": 0 if not out else t, "say": ""})
            out[-1]["say"] += x["text"]
        out[-1]["end"] = end
        head = hook.rows(jload(self.p("script.json"))["lines"][0]["text"]) if self.k == "song" else jload(self.p("script.json")).get("head")   # 歌は、歌い出しの1行をそのまま出す
        if head:
            out[0]["head"] = head
        if most:
            cut = []
            for s in out:
                a = s["start"]
                while s["end"] - a > most:
                    near = [t for t in starts if a + 1.5 < t <= a + most and s["end"] - t > 1.5]
                    if not near:
                        break
                    cut.append({**s, "start": a, "end": near[-1]}); a = near[-1]
                    if self.k != "song":                         # 長い場面の後半は、字の板の場面に切り替える
                        i = max(k for k, t in enumerate(starts) if t <= a + .01); L = jload(self.p("script.json"))["lines"]
                        cut[-1]["say"] = "".join(x["text"] for x, t in zip(L, starts) if cut[-1]["start"] <= t + .01 and t < a - .01)
                        cut[-1].pop("head", None) if len(cut) > 1 else None
                        s = {"type": "panel", "board": self.key(L[i]), "say": "".join(x["text"] for x, t in zip(L, starts) if a - .01 <= t < s["end"] - .01), "end": s["end"]}
                cut.append({**s, "start": a, "end": s["end"]})
            out = cut
        return out

    def song_max(self, starts, end):
        """1場面の長さの上限。行の数と曲の長さで、どう分けても10秒を超える曲は、いちばん短く分けた時の長さまで"""
        ts = [0, *starts[1:], end]; best = {0: 0}
        for _ in range(PICS):
            best = {**best, **{b: min([max(v, ts[b] - ts[a]) for a, v in best.items() if a < b] + [best.get(b, 1e9)]) for b in range(1, len(ts))}}
        return max(SONG_MAX, round(best[len(ts) - 1] + .1, 1))

    def song_scenes(self, starts, end):
        """歌の場面：曲の本当の時刻に合わせて決める。歌詞（script.json）に入れ、前の物は使わない"""
        f, c = self.p("song_scenes.json"), jload(self.p("script.json")); L, n = c["lines"], len(c["lines"])
        ts = [*starts[1:], end]; why = []; lim = self.song_max(starts, end)
        if os.path.exists(f):
            for x in L:
                x.pop("scene", None); x.pop("same", None)
            try:
                got = {int(k): v for k, v in jload(f).items()}
            except (ValueError, AttributeError):
                got = {}
            for i, x in enumerate(L, 1):
                x.update({"scene": got[i]} if i in got else {"same": True})
            on = sorted(k for k in got if 1 <= k <= n)
            if on and on[0] == 1:
                why = self.pics(c) + [b for b in self.facts(c) if b.startswith("絵の型")]
                for a, b in zip(on, [*on[1:], n + 1]):
                    if (t := ts[b - 2] - (starts[a - 1] if a > 1 else 0)) > lim and b - a > 1:
                        why.append(f"{a}行目からの場面が長い（{t:.1f}秒。{lim}秒まで）。途中の行で場面を変える")
                if len(on) > PICS:
                    why.append(f"場面が多い（{len(on)}。{PICS}つまで。7つ目からは動かない絵になる）")
            else:
                why = ["1行目の場面が無い"]
            if not why:
                why = [f"{k}行目の「しくみ」に move が無い。歌詞の言う事が、目の前でどう起きるかを書く（書き方の見本：乾いた土に、ひびが端から広がっていく。写さない）" for k in on if got[k].get("cut") == prompts.WORKS and len(str(got[k].get("move") or "")) < 6]
            if not why:
                why = self.see_scenes(f, c)
            if not why:
                jsave(c, self.p("script.json")); self.s["script"] = self.s["lyric"] = sha(self.p("script.json")); return
        n_ = figs.get(self.d)
        raise Wait(self.give("scenes", ("だめな所:\n" + "\n".join(why) + "\n" if why else "") + f"""歌の場面を決めて、{f} に置く。歌詞は変えない。
形: {{"1":{{場面}},"3":{{場面}}}}（番号は、その場面が始まる行。次の番号の行まで、同じ場面が続く）。場面は{PICS}つまで、1つは{lim}秒まで。
歌詞と、歌う時刻:
""" + "\n".join(f"{i}. {a:.1f}〜{b:.1f}秒 {x['text']}" for i, (x, a, b) in enumerate(zip(L, starts, ts), 1)) + """
**1行目は説明の絵**。人が歌う場面は {"type":"sing","shot":"人の引き","show":"場所、しぐさ、表情"} で3つまで。shot は「顔の寄り」「人の引き」「横から」。場面ごとに場所を変える。人の顔、髪、服は、人の設定と基準の絵のまま変えない。残りは、その行の言っている物が見える説明の絵。歌詞が「両手」「2つ」と言う時は、絵も同じ数にする。
""" + (f"""説明の絵は、記事の図（figs.jpg、{n_}枚）に合う物があれば使う：{{"type":"show","fig":1,"part":"図のどこの何が、どうなっているか","at":[左,上,右,下],"move":"どう動くか"}}。at は赤い目盛りの %。字、記号、人は囲まない。無ければ cut：
""" if n_ else """説明の絵：{"type":"show","cut":"絵の型"}。同じ型は1回だけ：
""") + "\n".join(f"・{w} → {k}" for k, (w, _, _) in prompts.CUTS.items()) + """
「人の場面」は place と do（目に見える動き）、「しくみ」は do（見える形を12字より長く）と move（それが、目の前でどう起きるか）も書く。
**どの行も、その行の言う物が、言う事になっている所を見せる**。絵を描く前に、別の担当が1行ずつ見る。" + review.SHOWN + "1つの場面に2行入る時は、両方が見える1枚にするか、場面を分ける。VISISの商品は、商品の話の行だけ {"type":"product","photo":"No.1"}。""", [self.p("figs.jpg")] if n_ else []))

    def see_scenes(self, f, c):
        """歌の場面を、絵を描く前に、別の担当が歌詞と1行ずつ見比べる。絵ができてからだと、同じ指示で描き直すだけで直らない（1月1日）"""
        bad = review.read_scenes(f, c["lines"], self.d, self.s["maker"])
        if bad and bad[0].startswith("まだ"):
            box = [figs.mark(self.d, c["lines"])] if any((x.get("scene") or {}).get("fig") for x in c["lines"]) else []
            review.ask_scenes(f, c["lines"], self.d)
            raise Wait(self.give("review_scenes", f"{self.p('ask_scenes.json')} を読み、書いてある通りに見て、{self.p('review_scenes.json')} に答えを置く。直さない。場面を決めた担当がしてはいけない。", [self.p("ask_scenes.json"), *box], see=True))
        if bad:
            h, seen = sha(f), self.s.setdefault("scbad", [])
            if h not in seen:
                seen.append(h)
            if len(seen) > 3:
                self.s["stop"] = "歌の場面が、3回直しても歌詞と合わない\n" + "\n".join(bad)
                print("止めました。使用者に聞く:\n" + self.s["stop"]); raise Wait(self.s["stop"])
        return bad

    def st_テロップ(self):
        try:
            subs, starts = align.build(self.p("voice.wav"), jload(self.p("chunks.json")), **({"times": lambda *_: jload(self.p("song_times.json"))} if self.k == "song" else {}))
        except ValueError as e:
            raise Bad(str(e))
        if self.k == "song" and not any(x.get("scene") for x in jload(self.p("script.json"))["lines"]):
            self.song_scenes(starts, join.dur(self.p("voice.wav")))
        jsave(subs, self.p("subs.json")); sc = self.scenes(starts, (e_ := join.dur(self.p("voice.wav"))), self.song_max(starts, e_) if self.k == "song" else CLIP_MAX)
        long = [x["say"][:24] for x in sc if x["type"] != "product" and x["end"] - x["start"] > CLIP_MAX + .05]
        if self.k in ("blog", "skinbook") and (long or sum(x["type"] not in NOAI for x in sc) > PICS):
            raise Bad(f"動く絵は{PICS}本まで、1本{CLIP_MAX}秒まで。長すぎる文を短くするか、2文に分ける: " + " / ".join(long))
        jsave(sc, self.p("scenes.json"))

    def st_チェック1(self):
        c = jload(self.p("script.json"))
        open(self.p("script.txt"), "w", encoding="utf-8").write("\n".join(x["text"] for x in c["lines"]))
        jsave({"kind": {"talk": "bee"}.get(self.k, self.k), "source": self.s["source"], "evidence": c.get("evidence") or []}, self.p("meta.json"))
        try:
            self.tool("check_voice_subs.py", self.d)
        except Bad as e:
            if self.k == "song":                                 # 曲がだめな時は、歌詞はそのままで、別の曲をもらう
                for f in [*glob.glob(self.p("song.*")), self.p("voice.wav"), self.p("song_scenes.json")]:
                    os.path.exists(f) and os.replace(f, self.p("old_" + os.path.basename(f)))
                c["lines"] = [{k: v for k, v in x.items() if k not in ("scene", "same")} for x in c["lines"]]; jsave(c, self.p("script.json"))
                self.s["script"] = self.s["lyric"] = sha(self.p("script.json")); self.s["ok"].pop("声", None); self.s["at"] = STAGES.index("声")
                raise Wait(f"使用者に伝える：この曲は使えません。歌詞は同じで、別の曲をお願いします。曲は {self.p('song.mp3')} に置いて go\n{e}")
            # 読み間違いは、その文だけ全部かなにして、1回だけ自動で録り直す
            no = sorted({int(x) - 1 for x in re.findall(r"読み間違い (\d+)文目", str(e))})
            if not no:
                raise
            if self.s.get("reread"):
                raise Bad(f"{e}\nかなで渡しても、この声では正しく読めない。その言葉だけ、同じ意味の、別のふだんの言葉に変える（例：「乾燥に導くんです」→「乾燥してしまうんです」）")
            self.s["reread"] = no; self.why("声の録り直し", e)
            print(f"[自動の直し] 読み間違いがあったので、{[i + 1 for i in no]}文目を録り直す")
            voice.make([x["text"] for x in c["lines"]], self.set()["voice"], self.d, no, self.set().get("character", ""))
            self.keep("声", ["voice.wav"]); self.st_テロップ()
            self.tool("check_voice_subs.py", self.d)
        self.keep("チェック1", ["voice.wav", "subs.json", "scenes.json"])

    def tool(self, f, *a):
        r = subprocess.run([sys.executable, os.path.join(HERE, "checks", f), *a], capture_output=True, text=True)
        open(self.p("log_" + f[:-3] + ".txt"), "w", encoding="utf-8").write(r.stdout + r.stderr)
        if r.returncode == 2 or r.returncode < 0:
            raise Wait("調べられなかった（合格にしない）:\n" + r.stdout[-600:])
        if r.returncode:
            self.ruling(r.stdout)

    def st_絵の指示(self):
        for f in ("stills", "clips"):
            os.makedirs(self.p(f), exist_ok=True)
        new, old = prompts.orders(self.k, jload(self.p("scenes.json")), self.set()), {}
        if os.path.exists(self.p("orders.json")):
            old = {o["no"]: o["still"] for b in jload(self.p("orders.json")) for o in b}
        now = {o["no"]: o["still"] for b in new for o in b}
        for n in set(old) | set(now):                            # 場面が変わったら、同じ番号でも前の絵は使わない
            if old.get(n) != now.get(n):
                for f in ("stills", "clips"):
                    for p in glob.glob(self.p(f, f"{n:02d}.*")):
                        os.replace(p, self.p(f, "old_" + os.path.basename(p)))
        jsave(new, self.p("orders.json"))
        figs.crop(self.d, jload(self.p("scenes.json")))
        for i, sc in enumerate(jload(self.p("scenes.json")), 1):
            if sc["type"] == "product":
                try:
                    photo.make(sc["photo"], sc["end"] - sc["start"], self.p("clips", f"{i:02d}.mp4"), self.p("stills", f"{i:02d}.png"))
                except OSError as e:
                    raise Wait(f"商品の写真が取れない（{e}）。visis.jp への許可をもらって、もう一度 go")

    def files(self, folder):
        n = len(jload(self.p("scenes.json")))
        return [next(iter(sorted(glob.glob(self.p(folder, f"{i + 1:02d}.*")))), None) for i in range(n)]

    def need(self, folder, what):
        no = [i + 1 for i, (f, s) in enumerate(zip(self.files(folder), jload(self.p("scenes.json")))) if not f and s["type"] != "panel"]
        if no:
            still = folder == "stills"
            if still and not os.path.exists(self.p("base.png")) and settings.cast(self.k):   # いつも同じ人にする
                shutil.copyfile(settings.cast(self.k), self.p("base.png"))
            no = no if still else self.left(no)
            pick = [o for chat in jload(self.p("orders.json")) for o in chat if o["no"] in no]
            body = "\n".join(f"場面{o['no']:02d} → {self.p(folder, '%02d' % o['no'])}.{'png' if still else 'mp4'}" + ("" if still else f"（{min(o['sec'] + .3, CLIP_MAX):.1f}秒より長く。もとの絵: {self.p('stills', '%02d' % o['no'])}.*）") + (f"（見本に渡す絵 images: {self.p('figs', 'cut_%02d.png' % o['no'])}）" if still and o.get("fig") else "") + f"\n  {o['still'].replace(prompts.BASE + prompts.LOW + prompts.WORLD, '') if still else o['motion'].replace(prompts.STILL, '')}" for o in pick)
            ref = f"出る人の基準の絵: {self.p('base.png')}（無ければ先に1枚作ってここに置き、全部の場面で見本に使う）。" if still else f"動画の道具は、1回の返事で全部同時に呼ぶ（1回の頼みで6本まで）。その同じ返事の中で、続けてこれも動かして待つ: {sys.executable} {os.path.join(HERE, 'run.py')} nap 100\n"
            same = f"どの場面の文にも、頭にこれを付ける：{prompts.BASE + prompts.LOW + prompts.WORLD if still else prompts.STILL}\n"
            run = f"{sys.executable} {os.path.join(HERE, 'run.py')}"
            if still and len(no) > MAKE:                         # 絵の道具は、1人の1回の返事で4回まで。3枚ずつ2人に分け、1回ずつ余らせておく
                if not os.path.exists(self.p("base.png")) and any(x["type"] not in ("show", *NOAI) or x.get("cut") == prompts.PEOPLE for x in jload(self.p("scenes.json"))):
                    raise Wait(f"[進める役がする]\n出る人の基準の絵を1枚だけ作り、{self.p('base.png')} に置いて go。縦長 9:16、{self.set().get('character', '')}。背景：{prompts.ROOM.get(self.set().get('back') or '白と木') or self.set()['back']}。正面から、口を閉じてほほえむ。字は入れない。絵の感じ：{(prompts.LOOK.get(self.set().get('look') or '模型') or (self.set()['look'],))[0]}")
                parts, out = [no[i:i + MAKE] for i in range(0, len(no), MAKE)], []
                for k, part in enumerate(parts, 1):
                    t = f"""絵を作る担当{k}への頼み。自分1人で作る。下に担当は立てない。
絵を{len(part)}枚、1回の返事で全部同時に作る。文は変えずに、そのまま使う。絵の道具は全部で4回まで使える（余りの1回は、作れなかった時のやり直しだけに使う）。
{"見本に渡す、出る人の基準の絵: " + self.p('base.png') + "（人が出る場面だけ）" if os.path.exists(self.p("base.png")) else ""}
{same}
{self.orders_of(part)}
できたら、この1つの命令で渡して「できた」とだけ返す。作れなかった番号があれば、番号とわけを1行で返す: {run} place {self.d} stills {" ".join(f"{n}=場所" for n in part)}
{EXEC}"""
                    open(self.p(f"task_make{k}.txt"), "w", encoding="utf-8").write(t); out.append(t)
                raise Wait(f"[絵を作る担当{len(parts)}人に、同時に頼む]（{len(parts)}人を立てるのと同じ返事の中で、続けてこれも動かす: {run} wait {self.d} make）\nそれぞれに、このファイルを読んでその通りにするように頼む: " + "、".join(self.p(f"task_make{k}.txt") for k in range(1, len(parts) + 1)))
            hand = f"全部できたら、できた物の場所をこの1つの命令で渡す（複写、一覧、次の段まで進む。自分では見直さない）: {sys.executable} {os.path.join(HERE, 'run.py')} put {self.d} {folder} " + " ".join(f"{n}=場所" for n in no)
            raise Wait(self.give(folder, f"{what}。文は変えずに、そのまま使う。{ref}{same}\n{body}\n{hand}", go=False))
        return self.files(folder)

    def orders_of(self, no):
        """場面の番号ごとの、絵の文"""
        return "\n".join(f"場面{o['no']:02d}" + (f"（見本に渡す絵 images: {self.p('figs', 'cut_%02d.png' % o['no'])}）" if o.get("fig") else "") + "\n  " + o["still"].replace(prompts.BASE + prompts.LOW + prompts.WORLD, "") for chat in jload(self.p("orders.json")) for o in chat if o["no"] in no)

    def st_止まった絵(self):
        for s, f in zip(jload(self.p("scenes.json")), self.files("stills")):
            if f and s.get("fig") and photo.pasted(f):           # 図をそのまま貼った絵は、字が切れ、ほかの場面とも合わない
                os.replace(f, self.p("stills", "old_" + os.path.basename(f)))
        self.need("stills", "止まった絵を作る。見本の図は、そのまま貼らずに、必ず絵の道具で描き直す")

    def st_チェック2(self):
        self.look("stills", [f for f in self.need("stills", "止まった絵") if f], also=[self.p("scenes.json")])

    def look(self, kind, files, extra=("基準の絵", "商品の写真"), also=()):
        bad = review.read(kind, files, self.d, self.s["maker"])
        if bad and bad[0].startswith(("まだ", "見た後")):
            review.ask(kind, files, self.d, extra)
            if kind != "yakki":                                  # 1枚の一覧にして見せる（1つずつ開くと、そのたびに全部読み直す）
                base = [self.p("base.png")] if os.path.exists(self.p("base.png")) else []
                also = [*also, review.sheet([*base, *files], self.p(f"sheet_{kind}.jpg"), 12 if kind == "moved" else 1)]
            raise Wait(self.give(f"review_{kind}", f"{self.p(f'ask_{kind}.json')} を読み、書いてある通りに見て、{self.p(f'review_{kind}.json')} に答えを置く。直さない。作った担当がしてはいけない。", [self.p(f"ask_{kind}.json")] + ([*files, self.p("article.txt"), os.path.join(HERE, "checks", "review_yakki.md")] if kind == "yakki" else []) + list(also), see=True))
        if bad:
            self.ruling("\n".join(bad))

    def used(self):
        """今までに作った動く絵の数（作り直して外した物も入れる）。プログラムが動かす場面は数えない"""
        return len(glob.glob(self.p("clips", "old_*"))) + sum(1 for s, f in zip(jload(self.p("scenes.json")), self.files("clips")) if f and s["type"] not in NOAI)

    def left(self, no):
        """動画の道具は、使用者の1回の頼みで6本まで。残りの分だけ頼む。足りない時は、使用者の「続けて」を待つ（新しい頼みになり、また6本作れる）"""
        n = PICS - (self.used() - self.s.get("used0", 0))
        if n < min(len(no), PICS):
            raise Wait(f"[使用者に聞く]\n動く絵は1回の頼みで6本までなので、残り{len(no)}本はまだ作らない。使用者にこの1行だけを言って、返事を待つ: 「動く絵があと{len(no)}本です。『続けて』と言ってください」\n「続けて」と言われたら、これを動かす: {sys.executable} {os.path.join(HERE, 'run.py')} more {self.d}")
        return no[:n]

    def more(self):
        """使用者が「続けて」と言った後。新しい頼みなので、6本を数え直す"""
        self.s["used0"] = self.used()
        return self.go()

    def st_動く絵(self):
        im = None
        for i, (s, f) in enumerate(zip(jload(self.p("scenes.json")), self.files("stills")), 1):
            im = f or im
            if s["type"] == "panel" and im and not os.path.exists(self.p("clips", f"{i:02d}.mp4")):
                photo.panel(im, s["end"] - s["start"], self.p("clips", f"{i:02d}.mp4"))
        self.need("clips", "合格した絵を動かす")
        sc = jload(self.p("scenes.json"))
        short = [f"場面{i + 1}: {join.dur(c):.1f}秒しかない（{s['end'] - s['start']:.1f}秒要る）" for i, (s, c) in enumerate(zip(sc, self.files("clips"))) if join.dur(c) * (join.SLOW if self.k == "song" else 1) + .04 < s["end"] - s["start"]]
        if short:
            raise Bad("\n".join(short))

    def st_つなぐ(self):
        st = self.set()
        for f, h in self.s["ok"]["チェック1"].items():
            if sha(self.p(f)) != h:
                raise Wait(f"{f} が、チェック1に合格した後で変わっている。{f} を元に戻すか、チェック1からやり直す")
        home = "https://visis.jp/"
        art = self.s["source"] if self.where() != "home" else home
        qr = [{"label": "無料の肌診断", "url": self.url("https://visis.jp/pages/member-registration")},
              {"label": GO[self.where()][2], "url": self.url(art)}]
        jsave([q["url"] for q in qr], self.p("qr.json"))
        bgm = (self.p("tail.wav") if os.path.exists(self.p("tail.wav")) else None) if self.k == "song" else next(iter(glob.glob(self.p("bgm.*"))), None) if self.k == "talk" or st.get("bgm") not in (None, "なし") else None
        join.join(jload(self.p("scenes.json")), self.files("clips"), self.p("voice.wav"), jload(self.p("subs.json")), {"word": st["card_word"], "qr": qr, "go": GO[self.where()][1]},
                  {"text": st["color_text"], "now": st["color_now"]}, self.p("final.mp4"), bgm, self.s.get("soft") or (), self.k == "song")

    def st_チェック3(self):
        t = lambda: self.tool("check_final.py", self.p("final.mp4"), self.p("voice.wav"), self.p("qr.json"))
        try:
            t()
        except Bad as e:                                         # チカチカだけの時は、つなぎ目ならプログラムがなめらかにつなぎ直し、絵の中ならその場面を外して作り直しに回す
            ng = [x for x in str(e).splitlines() if x.startswith("[不合格]")]
            at = [float(x) for x in re.findall(r"([\d.]+)秒: 画面がチカッとする", str(e))]
            if not at or any("14 " not in x for x in ng):
                raise
            sc = jload(self.p("scenes.json")); ends = [x["end"] for x in sc]
            seam = [y for y in ends if any(abs(y - x) < .3 for x in at)]
            if seam and not self.s.get("soft"):
                self.s["soft"] = seam; self.s.setdefault("note", []).append("つなぎ目のチカチカを、なめらかにつなぎ直した")
                self.st_つなぐ(); t(); return self.end3()
            for i, x in enumerate(sc, 1):
                if x["type"] not in NOAI and any(x["start"] + .3 <= y <= x["end"] - .3 for y in at):
                    for p in glob.glob(self.p("clips", f"{i:02d}.*")):
                        os.replace(p, self.p("clips", "old_" + os.path.basename(p)))
                    raise Bad(f"場面{i:02d} の動く絵がチカッとする。前の動く絵は外したので、run.py go で出る文で、この1本だけ作り直す。\n{e}")
            raise
        self.end3()

    def end3(self):
        self.look("moved", [self.p("final.mp4")], also=[self.p("scenes.json")])
        self.keep("チェック3", ["final.mp4", "script.json"])

    def st_ためる(self):
        c, stock = jload(self.p("script.json")), os.path.join(WORK, "stock")
        os.makedirs(stock, exist_ok=True)
        url = self.url(self.s["source"] + ("&" if "?" in self.s["source"] else "?") + "utm_source=evangelist")
        cap = c["caption"]                                       # 投稿文の中のタグは抜いて、#PR の後ろに並べる
        tags = [t for t in dict.fromkeys(re.findall(r"[#＃]([^\s#＃]+)", cap) + list(c.get("tags", []))) if t.upper() != "PR"]
        cap = re.sub(r"[ 　]*[#＃][^\s#＃]+", "", cap).strip()
        post = {"kind": self.k, "folder": self.d, "sha": sha(self.p("final.mp4")), "title": c["title"], "caption": f"{cap}\n{url}\n#PR" + "".join(" #" + t for t in tags), "posted": None}
        jsave(post, self.p("post.json")); self.tool("check_post.py", self.p("post.json"))
        jsave(post, os.path.join(stock, os.path.basename(self.d) + ".json"))
        if os.path.exists(self.p("base.png")) and not settings.cast(self.k):   # 次の動画も、同じ人にする
            settings.face(self.k, self.p("base.png"))

    # ---- 進める ----
    def go(self):
        if self.s.get("stop"):
            return self.end("止まっています。使用者に聞く: " + self.s["stop"], 3)
        sp = self.p("script.json")
        if os.path.exists(sp) and self.s["at"] > STAGES.index("台本のチェック") and self.s.get("script") != sha(sp):
            if "voice" in str(self.s["ok"].get("声")):
                return self.end("声を作った後で台本が変わっている。台本を元に戻すか、新しく始める", 1)
            self.s["at"] = STAGES.index("台本のチェック")
        while self.s["at"] < len(STAGES):
            name = STAGES[self.s["at"]]
            try:
                getattr(self, "st_" + name)()
            except Wait as e:
                return self.end(f"【{name}】次にする事:\n{e}", 0)
            except Bad as e:
                self.why(name, e); seen = self.seen(name)
                f = self.s["fix"].setdefault(name, [])
                if seen not in f:
                    f.append(seen)
                if len(f) > (4 if name == "台本のチェック" else self.tries(name)):       # 台本の機械の検査は、作った本人がその場で直すので4回まで。見る担当の不合格は1回
                    self.s["stop"] = f"「{name}」が、1回直しても不合格\n{e}"
                    return self.end("止めました。もう直さない。使用者に聞く:\n" + self.s["stop"], 3)
                n = {"テロップ": "script.json", "チェック1": "script.json", "台本のチェック": "script.json", "薬機法と中身": "script.json", "チェック2": "stills", "動く絵": "clips", "チェック3": "clips"}.get(name)
                how = "\n" + self.give("naosu", (f"選べる案が無かった。下の「書き直しの向き」に合わせて、drafts に3案を新しく書く（前の案の言い換えにしない）。一番言いたい事は、弱めずに残す。基準は {self.p('task_script.txt')} のまま。直した物は、同じ名前で {self.p(n)} に置く。" if self.k == "song" and name == "薬機法と中身" else f"だめな所と、それに合わせて前後だけを直す。「言い換え」があれば、その通りにする。ほかは変えない。直した物は、同じ名前で {self.p(n)} に置く。") + f"\nだめな所:\n{e}" + ("" if n == "script.json" or not os.path.exists(self.p("orders.json")) else "\n" + self.orders_of(sorted({int(x) for x in re.findall(r"場面0?(\d+)", str(e))}))), [], ["だめと言われた所が、本当に直ったか", "直した所の前後が、おかしくなっていないか"], n == "script.json") if n else ""
                back = {"テロップ": "台本のチェック", "チェック1": "台本のチェック", "チェック3": "動く絵"}.get(name)
                if back:                                         # だめな所を作った段まで戻って、もう一度見てもらう
                    self.s["at"] = STAGES.index(back)
                    if back == "台本のチェック":                 # 台本が変わるので、声も作り直す
                        self.s["ok"].pop("声", None); self.s.pop("reread", None)
                        if self.k != "song" and os.path.exists(self.p("voice.wav")):
                            os.replace(self.p("voice.wav"), self.p("old_voice.wav"))
                    how += f"\n直したら run.py go。「{back}」に戻って、もう一度チェックする"
                return self.end(f"【{name}】不合格。だめな所だけ、1回だけ直す:\n{e}{how}", 1)
            print(f"[済] {name}")
            if name == "台本のチェック":
                self.s["script"] = sha(sp)
            self.s["at"] += 1
            jsave(self.s, self.sp)                               # 1段終わるたびに残す
        return self.end("できました。ためた動画に入れました。使用者にこう伝える：「次の1本は、新しいチャットを開いて頼んでください」" + "".join("\n気になる所: " + x for x in self.s.get("note", [])), 0)

    def again(self):
        """使用者が「続けて」と言った時か、一式を直した後だけ。止まった段から、もう1回だけ続ける。合格の決まりは変わらない"""
        if not self.s.get("stop"):
            return self.end("止まっていない。run.py go で進む", 0)
        if self.s.get("again"):
            return self.end("続きは1本に1回だけ。使用者に聞く: " + self.s["stop"], 3)
        self.s.setdefault("note", []).append("止まった所から続けた: " + self.s.pop("stop").splitlines()[0]); self.s["again"] = True
        self.s["fix"].pop(STAGES[self.s["at"]], None)
        return self.go()

    def now(self, name):
        """今の材料の印。同じ物をもう一度見ただけなら、直しの回数に数えない。"""
        fs = {"チェック2": self.files("stills") if os.path.exists(self.p("scenes.json")) else [], "動く絵": self.files("clips") if os.path.exists(self.p("scenes.json")) else [],
              "チェック3": [self.p("final.mp4")], "チェック1": [self.p("voice.wav"), self.p("subs.json")]}.get(name, [])
        return "".join(sha(f) for f in fs if f and os.path.exists(f))

    def rescene(self):
        """歌の場面を変える（使用者が「直して」と言った時）。song_scenes.json を直してから動かす。変わった場面の絵だけ作り直し、ほかの絵と曲は使い回す"""
        if self.k != "song" or "声" not in self.s["ok"]:
            return self.end("歌の動画で、曲ができた後だけ使える", 1)
        c = jload(self.p("script.json")); c["lines"] = [{k: v for k, v in x.items() if k not in ("scene", "same")} for x in c["lines"]]; jsave(c, self.p("script.json"))
        self.s["script"] = self.s["lyric"] = sha(self.p("script.json")); self.s["fix"] = {}
        self.s["used0"] = self.used()                            # 新しい頼みなので、動く絵の6本は数え直す
        for k in ("soft", "stop", "again", "scbad"):
            self.s.pop(k, None)
        self.s["at"] = STAGES.index("テロップ")
        return self.go()

    def recast(self):
        """人や絵の感じを変えて、絵だけを最初から作り直す。台本（歌詞）、声（曲）は使い回す。前の物は old_ に残す"""
        if "声" not in self.s["ok"]:
            return self.end("まだ声（曲）が無い。run.py go で進む", 1)
        o = self.p("old_" + time.strftime("%Y%m%d_%H%M%S")); os.makedirs(o)
        for f in [*map(self.p, ("stills", "clips", "base.png", "scenes.json", "song_scenes.json", "orders.json", "review_stills.json", "review_moved.json", "final.mp4", "post.json")), os.path.join(WORK, "stock", os.path.basename(self.d) + ".json")]:
            if os.path.exists(f):
                os.replace(f, os.path.join(o, ("stock_" if "stock" in f.split(os.sep)[-2:] else "") + os.path.basename(f)))
        if self.k == "song":
            c = jload(self.p("script.json")); c["lines"] = [{k: v for k, v in x.items() if k not in ("scene", "same")} for x in c["lines"]]; jsave(c, self.p("script.json"))
            self.s["script"] = self.s["lyric"] = sha(self.p("script.json"))
        self.s["ok"] = {k: v for k, v in self.s["ok"].items() if k in ("台本", "声")}; self.s["fix"] = {}
        for k in ("soft", "stop", "again", "scbad"):
            self.s.pop(k, None)
        self.s["at"] = STAGES.index("テロップ")
        return self.go()

    def end(self, msg, code):
        jsave(self.s, self.sp); print(msg)
        return code


ROMA = {k: str(i) for i, ks in enumerate(("I Ⅰ", "II Ⅱ", "III Ⅲ", "IV Ⅳ", "V Ⅴ", "VI Ⅵ", "VII Ⅶ", "VIII Ⅷ", "IX Ⅸ", "X Ⅹ"), 1) for k in ks.split()}


def kata(x, key=""):
    """台本の中のローマ数字の「○型」を、ふつうの数字にする。元の文（from）は、記事と見比べるのでそのまま"""
    if isinstance(x, dict):
        return {k: kata(v, k) for k, v in x.items()}
    if isinstance(x, list):
        return [kata(v, key) for v in x]
    return re.sub("(?<![A-Za-z])([IVXⅠ-Ⅹ]+)(?=型)", lambda m: ROMA.get(m[1], m[1]), x) if isinstance(x, str) and key != "from" else x


def articles(kind, word=None):
    """まだこの種類で使っていない記事を3つ。みんなが同じ話にならないように、順番は毎回変える"""
    import html, random, urllib.request
    b = "visis-skin-book" if kind == "skinbook" else "visis-de-beauty"
    a = []
    for p in (1, 2, 3):                                          # 1ページに30本ずつ
        q = urllib.request.Request(f"https://visis.jp/blogs/{b}.atom?page={p}", headers={"User-Agent": "Mozilla/5.0"})
        t = urllib.request.urlopen(q, timeout=240).read().decode("utf-8", "replace")
        n = [(html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", n)).strip(), u) for e in re.findall(r"(?s)<entry>.*?</entry>", t) for n in re.findall(r"(?s)<title>(.*?)</title>", e)[:1] for u in re.findall(r'<link[^>]*href="([^"]+)"', e)[:1]]
        if not set(n) - set(a):
            break
        a += [x for x in n if x not in a]
    done = {s["source"].split("?")[0] for s in map(jload, glob.glob(os.path.join(WORK, "*", "state.json"))) if s["kind"] == kind}
    a = [x for x in a if x[1] not in done]; hit = [x for x in a if word and word in x[0]]
    return random.sample(hit or a, min(3, len(hit or a)))


def start(a):
    """使う人の一言から始める。足りない事を1つだけ出す"""
    me = " ".join([sys.executable, os.path.join(HERE, "run.py"), "start"]); st = f"{sys.executable} {os.path.join(HERE, 'settings.py')} set"
    kind = settings.kind_of(a[0]) if a else None
    if not kind:
        print(f"[使用者に聞く]\n「どの動画を作りますか？ブログ、肌図鑑、歌から選べます。初めてなら、ブログか肌図鑑がおすすめです」\n答えを入れて動かす: {me} ブログ"); return 0
    s = settings.load(); had = s.get("kinds") or []
    if kind not in had:
        settings.put("kinds", had + [kind])
    m = [x for x in settings.missing(settings.load(), "before") if x["kind"] in (None, kind)]
    if m:
        x = m[0]; d = {"ask3": "「おまかせ」と言われたら、案を3つ出して選んでもらう", None: ""}.get(x["default"], f"「おまかせ」と言われたら {x['default']}")
        print(f"[使用者に聞く]（あと{len(m)}つ）\n{x['ask']}\n{d}\n答えを覚える: {st} {x['key']} 答え{' ' + x['kind'] if x['kind'] else ''}\nその後、もう一度: {me} {' '.join(a)}"); return 0
    if len(a) > 1 and "http" in a[-1]:
        d = new(kind, a[-1]); print(d); return Job(d).go()
    try:
        c = articles(kind, a[1] if len(a) > 1 else None)
    except OSError:
        c = []
    suno = f"先に伝える：「歌は、歌詞ができたら、あなたが Suno で曲を作ります。PRに使うので、有料の契約が要ります。無ければ、ブログか肌図鑑にしましょう」\nラップなど、曲の感じを言われたら、先に覚える: {st} style '言われた感じ' song\n" if kind == "song" else ""
    print(f"[使用者に聞く]\n{suno}" + ("「どの話にしますか？番号で答えてください」\n" + "\n".join(f"{i}. {n}\n   {u}" for i, (n, u) in enumerate(c, 1)) + f"\n別の話がいいと言われたら、その言葉を入れてもう一度: {me} {settings.KINDS[kind]} 言葉" if c else "「作りたい記事のページの住所（URL）を貼ってください」") + f"\n決まったら: {me} {settings.KINDS[kind]} 記事のURL")
    return 0


def new(kind, src, maker="進める役"):
    kind = settings.kind_of(kind) or kind
    if kind not in settings.KINDS:
        sys.exit("種類は blog skinbook song talk のどれか")
    base = d = os.path.join(WORK, time.strftime("%Y%m%d_%H%M%S_") + kind)
    n = 1
    while os.path.exists(d):                                     # まとめて作る時に、名前がぶつからないようにする
        n += 1; d = f"{base}_{n}"
    os.makedirs(d)
    jsave({"kind": kind, "source": src, "maker": maker, "at": 0, "ok": {}, "fix": {}}, os.path.join(d, "state.json"))
    return d


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    if not a or a[0] == "start":
        sys.exit(start(a[1:]))
    if a[0] == "new":
        d = new(a[1], a[2], opt("--maker", "進める役")); print(d + ""); sys.exit(Job(d).go())
    if a[0] == "go" and os.environ.get("VISIS_FIXED"):           # 違う物で合格したかもしれないので、1つ前のチェックからやり直す
        j = Job(a[1]); j.s["at"] = max([i for i, n in enumerate(STAGES) if "チェック" in n and i <= j.s["at"]] or [0]); jsave(j.s, j.sp)
    if a[0] == "mite":
        sys.exit(Job(a[1]).mite())
    if a[0] == "nap":
        time.sleep(min(int(a[1]), 110)); print("待った。できた物を置く"); sys.exit(0)
    if a[0] in ("go", "put", "place", "again"):
        held = lock(a[1])
    if a[0] == "wait" and a[2] == "make":                        # 絵を作る担当の絵が全部そろうまで待って、そのまま次の段へ
        for _ in range(int(os.environ.get("VISIS_WAIT", 100)) // 2 + 1):
            if all(f or s["type"] == "panel" for f, s in zip(Job(a[1]).files("stills"), jload(Job(a[1]).p("scenes.json")))):
                held = lock(a[1]); sys.exit(Job(a[1]).go())
            time.sleep(2)
        print("絵がまだそろわない。担当が「できた」と返していなければ、同じ命令をもう一度: " + " ".join([sys.executable, *sys.argv]) + "\n担当が作れなかったと返したら: go（足りない番号だけ、進める役が作る文が出る）"); sys.exit(0)
    if a[0] == "wait":                                           # 見る担当の答えが置かれるまで待って、そのまま次の段へ
        j = Job(a[1]); ask, ans = j.p(f"ask_{a[2]}.json"), j.p(f"review_{a[2]}.json")
        for _ in range(int(os.environ.get("VISIS_WAIT", 100)) // 2 + 1):
            try:
                if jload(ans).get("印") == jload(ask)["印"]:
                    held = lock(a[1])
                    sys.exit(Job(a[1]).go())
            except (OSError, ValueError):
                pass
            time.sleep(2)
        print("見る担当の答えがまだ。同じ命令をもう一度: " + " ".join([sys.executable, *sys.argv])); sys.exit(0)
    if a[0] == "lyric":                                          # 使用者が、歌詞に「いいよ」と言った時だけ
        held = lock(a[1]); j = Job(a[1]); j.s["lyric"] = sha(j.p("script.json")); sys.exit(j.go())
    if a[0] == "again":
        sys.exit(Job(a[1]).again())
    if a[0] in ("put", "place"):                                            # できた絵や動く絵を、番号=場所 で受け取り、置き場へ写して、次の段へ進む
        j = Job(a[1])
        for x in a[3:]:
            n, _, src = x.partition("="); src = os.path.expanduser(src)
            if not n.isdigit() or not os.path.exists(src):
                print(f"場所が違う: {x}"); sys.exit(1)
            for old in glob.glob(j.p(a[2], f"{int(n):02d}.*")):
                if os.path.abspath(old) != os.path.abspath(src):
                    os.replace(old, j.p(a[2], "old_" + os.path.basename(old)))
            to = j.p(a[2], f"{int(n):02d}" + (os.path.splitext(src)[1].lower() or ".png"))
            if os.path.abspath(src) != os.path.abspath(to):
                shutil.copyfile(src, to + ".tmp"); os.replace(to + ".tmp", to)
        if a[0] == "place":                                      # 絵を作る担当が使う。置くだけで、次の段へは進まない
            print("置いた。「できた」とだけ返す"); sys.exit(0)
        sys.exit(j.go())
    if a[0] == "more":
        held = lock(a[1]); sys.exit(Job(a[1]).more())
    if a[0] == "recast":
        held = lock(a[1]); sys.exit(Job(a[1]).recast())
    if a[0] == "rescene":
        held = lock(a[1]); sys.exit(Job(a[1]).rescene())
    sys.exit(Job(a[1]).go())
