# -*- coding: utf-8 -*-
"""記事の棚：ホームページのブログと肌図鑑の文章と図を、GitHub の「articles」に写し、それを丸ごと手元に置いて、動画はそこから読む。
Muse は、外（visis.jp も GitHub も）を見るたびに「許可しますか？」で止まる。だから、動画を作る時は外を見ない（1月2日）。
外を見るのは、週に1回、道具と棚を新しくする時だけ（run.py の guard）。
python shelf.py build 置き場   写し直す（GitHub が1日1回、自動で動かす。人は何もしない。置き場に前の棚があれば、前に取った図は使い回す）
"""
import hashlib, html, io, json, os, re, shutil, sys, tarfile, tempfile, time, urllib.parse, urllib.request
URL = os.environ.get("VISIS_SHELF", "https://raw.githubusercontent.com/critexlab-crypto/visis-evangelist-kit/articles/")
PACK = os.environ.get("VISIS_SHELF_PACK", "https://codeload.github.com/critexlab-crypto/visis-evangelist-kit/tar.gz/refs/heads/articles")
DIR = os.environ.get("VISIS_SHELF_DIR", os.path.join(os.path.expanduser("~"), ".cache", "visis-shelf"))
BLOG = {"blog": "visis-de-beauty", "skinbook": "visis-skin-book"}
SITE = "https://visis.jp/blogs/"


def load(u, wait=240):
    """手元の棚にあれば、そこから。無ければ外へ取りに行く"""
    p = os.path.join(DIR, u[len(URL):]) if u.startswith(URL) else None
    if p and os.path.exists(p):
        return open(p, "rb").read()
    for i in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=wait if i == 0 else 30).read()
        except OSError as e:
            err = e; time.sleep(30 * (i + 1) if getattr(e, "code", 0) == 429 and i < 2 else 2 * i)    # 429＝「一度に見すぎ」。少し休んでから見る
    raise OSError(str(err))


def sync():
    """棚を丸ごと手元に取る。途中で切れても、前の棚は残る"""
    b = load(PACK); t = tempfile.mkdtemp(dir=os.path.dirname(DIR) if os.path.isdir(os.path.dirname(DIR)) else None)
    try:
        with tarfile.open(fileobj=io.BytesIO(b)) as f:
            for m in f:
                n = m.name.split("/", 1)[-1]                     # 頭の「置き場の名前/」を外す
                if m.isfile() and re.fullmatch(r"visis-(de-beauty|skin-book)/[A-Za-z0-9_-]+\.(json|jpg)", n):
                    os.makedirs(os.path.join(t, os.path.dirname(n)), exist_ok=True); open(os.path.join(t, n), "wb").write(f.extractfile(m).read())
        if any(not os.path.exists(os.path.join(t, x, "index.json")) for x in BLOG.values()):
            raise OSError("棚の中身がそろっていない")
        shutil.rmtree(DIR, ignore_errors=True); os.makedirs(os.path.dirname(DIR), exist_ok=True); shutil.move(t, DIR)
    finally:
        shutil.rmtree(t, ignore_errors=True)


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
        back = {x[1]: x[0] for x in json.load(open(old, encoding="utf-8"))} if os.path.exists(old) else {}
        had, index, keep, miss = len(back), [], {"index.json"}, 0
        for h in seen:
            u = f"{SITE}{b}/{h}"
            try:
                page = load(u).decode("utf-8", "replace"); text, pics = body(page)
            except OSError as e:
                print(f"取れない: {u}（{e}）"); was = os.path.join(out, name(u) + ".json")
                if os.path.exists(was):                          # 今日だけ取れない記事は、前の写しのまま残す
                    x = json.load(open(was, encoding="utf-8")); keep |= {os.path.basename(f) for f in [was, *x["figs"]]}; index.append([back.get(u, h), u]); miss += 1
                continue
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
            keep.add(os.path.basename(n) + ".json"); index.append([html.unescape(m[1]).strip() if m else h, u]); time.sleep(2)
        if len(index) - miss < max(10, had * .8):                       # ホームページにつながらない日に、棚を空にしない
            sys.exit(f"{b}: {len(index) - miss}話しか取れなかった（前は{had}話）。前の棚のままにする")
        json.dump(index, open(old, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        for f in os.listdir(d):                                  # ホームページから消えた記事は、棚からも消す
            if f not in keep:
                os.remove(os.path.join(d, f))
        print(f"{b}: {len(index)}話、図{sum(f.startswith('p-') for f in keep)}枚、{sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)) / 1e6:.1f}MB")


if __name__ == "__main__":
    build(sys.argv[2])
