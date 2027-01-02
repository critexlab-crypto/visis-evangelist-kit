# -*- coding: utf-8 -*-
"""記事の棚：ホームページのブログと肌図鑑の文章と図を、GitHub の「articles」という棚に写しておき、動画はそこから読む。
動画を1本始めるたびに visis.jp を見に行くと、Muse がそのたびに「許可しますか？」で止まるため（1月2日）。
python shelf.py build 置き場   写し直す（GitHub が1日1回、自動で動かす。人は何もしない。置き場に前の棚があれば、前に取った図は使い回す）
"""
import hashlib, html, io, json, os, re, sys, time, urllib.parse, urllib.request
URL = os.environ.get("VISIS_SHELF", "https://raw.githubusercontent.com/critexlab-crypto/visis-evangelist-kit/articles/")
BLOG = {"blog": "visis-de-beauty", "skinbook": "visis-skin-book"}
SITE = "https://visis.jp/blogs/"


def load(u, wait=240):
    for i in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=wait if i == 0 else 30).read()
        except OSError as e:
            err = e; time.sleep(2 * i)
    raise OSError(str(err))


def body(h):
    """記事のページから、本文の文章と、本文の中の図の住所"""
    import figs
    m = re.search(r"(?s)<article.*?</article>", h) or re.search(r"(?s)<main.*?</main>", h)
    h = re.sub(r"(?s)<(script|style|svg|nav|form).*?</\1>", "", m.group() if m else h); pics = figs.pick(h)
    h = html.unescape(re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", "", re.sub(r"(?i)<(br|/p|/h\d|/li|/tr|/td|/th|/div)[^>]*>", "\n", h))))
    h = re.sub(r"\s*\n\s*", "\n", h).strip()
    if len(h) < 300:
        raise OSError("本文が短い")
    return h, pics


def name(u):
    """記事の住所 → 棚の中の名前。棚に無い種類のページなら None"""
    m = re.match(r"https://visis\.jp/blogs/([^/?#]+)/([^/?#]+)", u)
    return f"{m[1]}/" + re.sub(r"[^A-Za-z0-9_-]", "", urllib.parse.unquote(m[2]))[:60] + "-" + hashlib.sha256(urllib.parse.unquote(m[2]).encode()).hexdigest()[:6] if m and m[1] in BLOG.values() else None


def read(u):
    """記事1話分。棚に無ければ OSError"""
    n = name(u)
    if not n:
        raise OSError("棚に無い")
    x = json.loads(load(URL + n + ".json"))
    return x["text"], [URL + p for p in x["figs"]]


def titles(kind):
    """全部の記事の [題名, 住所]。新しい順"""
    return [tuple(x) for x in json.loads(load(URL + BLOG[kind] + "/index.json"))]


def build(out):
    import figs
    from PIL import Image
    for b in BLOG.values():
        seen, p = [], 0
        while p < 60:                                            # 一覧のページを、新しい記事が出なくなるまで
            p += 1; t = load(f"{SITE}{b}?page={p}").decode("utf-8", "replace")
            new = [x for x in dict.fromkeys(re.findall(rf"/blogs/{b}/([^\"'?#/<>\s\\]+)", t)) if x not in seen and x != "tagged" and not x.endswith(".atom")]
            if not new:
                break
            seen += new; time.sleep(.5)
        d = os.path.join(out, b); os.makedirs(d, exist_ok=True); old = os.path.join(d, "index.json")
        had, index, keep = len(json.load(open(old, encoding="utf-8"))) if os.path.exists(old) else 0, [], {"index.json"}
        for h in seen:
            u = f"{SITE}{b}/{h}"
            try:
                page = load(u).decode("utf-8", "replace"); text, pics = body(page)
            except OSError as e:
                print(f"取れない: {u}（{e}）"); continue
            m = re.search(r'<meta property="og:title" content="([^"]*)"', page) or re.search(r"(?s)<title>(.*?)</title>", page)
            n, put = name(u), []
            for src in figs.wash(pics):
                f = f"{b}/p-{hashlib.sha256(src.encode()).hexdigest()[:16]}.jpg"; to = os.path.join(out, f)
                try:
                    if not os.path.exists(to):
                        im = Image.open(io.BytesIO(load(src + "?width=1200"))).convert("RGB")
                        if min(im.size) < 400:                   # 飾りの小さな絵
                            continue
                        im.thumbnail((1200, 1600)); im.save(to, quality=82)
                    put.append(f); keep.add(os.path.basename(f))
                except (OSError, ValueError) as e:
                    print(f"図が取れない: {src}（{e}）")
            json.dump({"url": u, "text": text, "figs": put}, open(os.path.join(out, n + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
            keep.add(os.path.basename(n) + ".json"); index.append([html.unescape(m[1]).strip() if m else h, u]); time.sleep(.3)
        if len(index) < max(10, had * .8):                       # ホームページにつながらない日に、棚を空にしない
            sys.exit(f"{b}: {len(index)}話しか取れなかった（前は{had}話）。前の棚のままにする")
        json.dump(index, open(old, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        for f in os.listdir(d):                                  # ホームページから消えた記事は、棚からも消す
            if f not in keep:
                os.remove(os.path.join(d, f))
        print(f"{b}: {len(index)}話、図{sum(f.startswith('p-') for f in keep)}枚、{sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)) / 1e6:.1f}MB")


if __name__ == "__main__":
    build(sys.argv[2])
