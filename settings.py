# -*- coding: utf-8 -*-
"""設定：聞くのは、紹介コード、出る人、背景だけ。動画の事は作る前、投稿の事は動画がたまった後。
python settings.py next            次に聞く事を1つ出す
python settings.py face 種類 絵の場所  いつも出る人を、この絵の人にする
python settings.py set 項目 値 [種類]  覚える（例: set ref ABC123 ／ set voice auto blog）。ref=ABC123 や blog.voice=auto の形でもよい
"""
import json, os, re, sys, time

# 道具の部品は、専用の場所（VENV）に入れる。機械に元からある部品とぶつからず、一式を新しくしても入れ直さない
VENV = os.environ.get("VISIS_VENV", os.path.join(os.path.expanduser("~"), ".cache", "visis-venv"))
PY = os.path.join(VENV, "bin", "python")


def move():
    """専用の場所があれば、どの命令も、そこの Python で動かし直す。もう専用の場所の中なら何もしない"""
    if sys.prefix == sys.base_prefix and os.path.exists(PY) and os.path.dirname(os.path.abspath(sys.argv[0])) == os.path.dirname(os.path.abspath(__file__)):
        sys.stdout.flush(); os.execv(PY, [PY, *sys.orig_argv[1:]])


move()

# 一時置き場。Muse の /tmp は 512MB しか無く、道具を入れる時も動画を作る時もあふれるので、広い所を使う
TMP = os.path.join(os.path.expanduser("~"), ".cache", "visis-tmp")
os.makedirs(TMP, exist_ok=True)
os.environ["TMPDIR"] = TMP

KINDS = {"blog": "ブログ", "skinbook": "肌図鑑", "song": "歌", "talk": "受け答え型"}
MEDIA = {"instagram": ("インスタグラム", r"instagram\.com"), "threads": ("スレッズ", r"threads\.(net|com)"), "x": ("X", r"x\.com|twitter\.com"), "youtube": ("YouTube", r"youtube\.com|youtu\.be"), "tiktok": ("TikTok", r"tiktok\.com")}
FILE = os.environ.get("VISIS_SETTINGS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "my-settings.json"))
SAY = {"skinbook": "肌図鑑|図鑑", "song": "歌|音楽|曲|ソング", "talk": "受け答え|会話", "blog": "ブログ|記事"}   # 使う人の言い方


def kind_of(word):
    """「歌の動画を作って」のような言葉から、種類を決める。分からなければ None"""
    w = str(word or "").strip()
    return w if w in KINDS else next((k for k, p in SAY.items() if re.search(p, w)), None)


# 項目, 種類ごとか, いつ, 聞く言葉, 決めなかった時
WHICH = "どの動画を作りますか？ブログ、肌図鑑、歌から選べます。初めてなら、ブログか肌図鑑がおすすめです"
ASK = [
    ("ref", False, "before", "あなたの紹介コードを教えてください。QRとURLに入ります。", None),
    ("kinds", False, "before", WHICH + "。歌は、曲を作る Suno というサービスの有料の契約が要ります（無料で作った曲は、PRには使えません）。受け答え型もありますが、2話、3話先まで考えるので難しいです。", None),
    ("character", True, "before", "{k}の動画に出る人は、どんな人ですか？女性か男性か、年、髪、服など（例：40代の女性、短い黒い髪、紺のシャツ）。おまかせでもいいです。", "40代の日本人の女性、肩までの黒い髪、白いシャツ"),
    ("voice", True, "before", "{k}の声を選んでください。見本を聞いて、番号で答えてください。おまかせなら、おすすめの声にします。（AIへ：先に voice.py mihon 女性 か voice.py mihon 男性 で見本を作り、聞けるように渡す。番号と感じの一覧も見せる）", "auto"),
    ("bgm", True, "before", "{k}に、うしろの音楽を入れますか？", "なし"),
    ("color_text", False, "before", "テロップの字の色は？おまかせなら白です。", "#FFFFFF"),
    ("color_now", False, "before", "話している所の字の色は？おまかせなら黄色です。", "#FFE600"),
    ("look", False, "before", "絵の感じは、どんなのがいいですか？「模型」「リアル」のほか、「水彩画」「手描きの絵本」など、何でも言ってください。おまかせなら模型です。（AIへ：作品、作家、キャラクター、会社の名前は使わず、見た目の言葉に直して入れる）", "模型"),
    ("back", False, "before", "人が出る場面の背景は、どんな所がいいですか？（例：白と木の明るい部屋）。おまかせでもいいです。", "白と木"),
    ("card_word", False, "before", "動画の終わりに出す一言を、10字までで決めてください。どの話の動画にも同じ物が出るので、何の話でも合う言葉にします。おまかせなら「肌のこと、知ろう」です。", "肌のこと、知ろう"),
    ("account", True, "after", "{k}の動画は、どこの、どのアカウントに出しますか？インスタグラム、スレッズ、X、YouTube、TikTok から、1つでも、いくつでも選べます。ほかの種類と同じでも、分けてもいいです。（AIへ：instagram=名前,x=名前 の形で入れる）", None),
    ("see", False, "after", "動画を出す前に、1本ずつ自分で見ますか？「見る」なら、見て「いいよ」と言った物だけが出ます。「見ない」なら、検査に合格した物がそのまま出ます。おまかせなら「見る」です。", "見る"),
    ("every_days", True, "after", "{k}は、何日に1回出しますか？", None),
    ("time", True, "after", "{k}は、何時に出しますか？", None),
]
VOICES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "voices.json"), encoding="utf-8"))["声"]
AUTO = ("voice", "bgm", "color_text", "color_now", "look", "card_word")   # 聞かない。決めてある物を使い、使う人が言った時だけ変える（1月2日：聞くのは、紹介コード、出る人、背景だけ）
FREE = {"style": True}                                          # 聞かない。言われた時だけ覚える（曲の感じ。「韻を踏んだラップ、渋い大人の女性の声」など）
SKIP = {("song", "voice"), ("song", "bgm")}                      # 歌はSunoの曲だけ


CAST = os.environ.get("VISIS_CAST", os.path.join(os.path.dirname(os.path.abspath(__file__)), "my-cast"))
EITHER = ("look", "back")                                        # 全部同じでも、種類ごとに変えてもよい


def cast(kind):
    """その種類にいつも出る人の絵。1本ごとに描き直すと、同じ言葉で頼んでも別の人になる。無ければ None"""
    p = os.path.join(CAST, f"{kind}.png")
    return p if os.path.exists(p) else None


def face(kind, src=None):
    """いつも出る人の絵を決める。src が無ければ、今の絵を外す（次の1本で新しく決まる）"""
    kind = kind_of(kind) or kind
    if kind not in KINDS:
        raise ValueError(f"種類は {'、'.join(KINDS)} のどれかです")
    from PIL import Image
    im = Image.open(src).convert("RGB") if src else None
    os.makedirs(CAST, exist_ok=True)
    if cast(kind):
        os.replace(cast(kind), os.path.join(CAST, f"old_{kind}_{time.strftime('%Y%m%d_%H%M%S')}.png"))
    if im:
        im.save(os.path.join(CAST, f"{kind}.png"))


def places(v):
    """instagram=名前,x=名前 → {投稿先: 名前}"""
    return {k.strip().lower(): n.strip() for k, _, n in (x.partition("=") for x in str(v).split(","))}


def load():
    s = json.load(open(FILE, encoding="utf-8")) if os.path.exists(FILE) else {}
    for key, per, _, _, dflt in ASK:
        for box in ([s.setdefault(k, {}) for k in s.get("kinds") or [] if (k, key) not in SKIP] if per else [s]) if key in AUTO else []:
            if box.get(key) in (None, "", []):
                box[key] = dflt
    return s


def missing(s, when):
    out = []
    for key, per, w, q, dflt in ASK:
        if w != when:
            continue
        for k in (s.get("kinds") or []) if per else [None]:
            if (k, key) in SKIP:
                continue
            if (s.get(k, {}) if k else s).get(key) in (None, "", []):
                out.append({"key": key, "kind": k, "ask": q.format(k=KINDS.get(k, "")), "default": dflt})
    return out


def check(key, v):
    if key == "ref" and not re.fullmatch(r"[A-Za-z0-9_-]{2,40}", v):
        return "紹介コードは、英字と数字だけです"
    if key == "kinds" and (not v or any(k not in KINDS for k in v)):
        return "種類は blog skinbook song talk のどれかです"
    if key.startswith("color") and not re.fullmatch(r"#[0-9A-Fa-f]{6}", v):
        return "色は #FFE600 の形で書きます"
    if key == "card_word" and not 1 <= len(v) <= 10:
        return "一言は10字までです"
    if key in ("look", "back", "style") and not 1 <= len(v) <= 60:
        return "絵の感じ、背景、曲の感じは、60字までの言葉です"
    if key == "voice" and str(v) not in ("auto", "おまかせ") and str(v) not in {str(x) for y in VOICES for x in (y["番号"], y["voice"])}:
        return "声は、見本の番号か、おまかせ（auto）で決めます"
    if key == "account" and any(k not in MEDIA or not n for k, n in places(v).items()):
        return f"投稿先は instagram=名前,x=名前 の形です。使えるのは {'、'.join(MEDIA)}"
    if key == "see" and v not in ("見る", "見ない"):
        return "「見る」か「見ない」です"
    if key == "every_days" and not (str(v).isdigit() and 1 <= int(v) <= 30):
        return "1から30の数字です"
    if key == "time" and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", v):
        return "時刻は 08:00 の形です"
    return None


def put(key, v, kind=None):
    per = {**{a[0]: a[1] for a in ASK}, **FREE}; kind = kind_of(kind) or kind
    if key not in per:
        raise ValueError(f"知らない項目: {key}。使えるのは {'、'.join(per)}")
    if per[key] != bool(kind) and not (kind and key in EITHER) or (kind and kind not in KINDS):
        raise ValueError(f"{key} は" + ("種類も書きます。例: set " + key + " 値 blog" if per[key] else "種類を書きません"))
    if key == "kinds" and isinstance(v, str):
        v = [kind_of(x) or x for x in re.split("[,、]", v)]
    bad = check(key, v)
    if bad:
        raise ValueError(bad)
    s = load(); was = (s.get(kind, {}) if kind else s).get(key)
    (s.setdefault(kind, {}) if kind else s)[key] = v
    if key in ("character", "look") and was not in (None, v):    # 人や絵の感じを変えたら、前の人の絵は使わない
        for k in [kind] if kind else KINDS:
            if cast(k) and not (key == "look" and not kind and s.get(k, {}).get("look")):
                face(k)
    json.dump(s, open(FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if sys.argv[1] == "face":                                    # face 種類 絵の場所：いつも出る人を、この絵の人にする
        try:
            face(sys.argv[2], sys.argv[3]); print("覚えました。この種類の動画は、いつもこの人が出ます")
        except (ValueError, OSError) as e:
            print("だめ:", e); sys.exit(1)
    elif sys.argv[1] == "set":
        try:
            for x in [a.split("=", 1) for a in sys.argv[2:]] if "=" in sys.argv[2] else [sys.argv[2:5]]:
                kind, _, key = x[0].rpartition(".")
                put(key, x[1], kind or (x[2] if len(x) > 2 else None))
            print("覚えました")
        except ValueError as e:
            print("だめ:", e); sys.exit(1)
    else:
        m = missing(load(), sys.argv[2] if len(sys.argv) > 2 else "before")
        print(json.dumps(m[0], ensure_ascii=False) if m else "全部そろっています")
