"""Deadlock Guardian · Kod El Kitabı üreticisi.

    python 04-Kaynaklar/kod_el_kitabi/uret.py                         # PDF'i üretir
    python 04-Kaynaklar/kod_el_kitabi/uret.py --kontrol               # açıklamalar kodla uyumlu mu?
    python 04-Kaynaklar/kod_el_kitabi/uret.py --iskelet src/risk.py   # açıklama dosyası iskeleti
    python 04-Kaynaklar/kod_el_kitabi/uret.py --doldur aciklamalar/risk.md   # yeni blokların (@000000) hash'i

Kitap üç kaynaktan birleşir:
  bolumler/NN_*.html    elle yazılan bölümler (ad sırasıyla); içlerindeki yer tutucular doldurulur
  aciklamalar/*.md      kaynak dosya başına satır aralığı açıklamaları (kod dosyadan canlı okunur)
  sekiller.py           gerçek motor çalıştırılarak üretilen şekiller (film şeritleri, zaman çizelgesi)

Her açıklama bloğu kapsadığı satırların kısa özetini (hash) taşır: kod değişir de açıklama
değişmezse --kontrol ve tests/test_kod_el_kitabi.py hata verir; kitap sessizce eskimez.
"""
import hashlib
import html
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

HAZIRLAYANLAR = []  # kapakta görünecek adlar, ör. ["Ad Soyad"]; boşsa bu satır hiç basılmaz

KITAP = Path(__file__).resolve().parent
KOK = KITAP.parents[1]
CIKTI = KOK / "04-Kaynaklar" / "Deadlock_Guardian_Kod_El_Kitabi.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
GITHUB = "github.com/eynalliomer/g.o.a.t-deadlock-guardian-project"

# Satır satır açıklanması zorunlu dosyalar; diğerlerinde yalnızca açıklanan bloklar basılır.
CEKIRDEK = ["src/process.py", "src/resource.py", "src/event_log.py", "src/turkish.py", "src/detection.py",
            "src/bankers.py", "src/risk.py", "src/recovery.py", "src/engine.py", "src/explain.py"]

BLOK = re.compile(r"^## (\d+)-(\d+) @([0-9a-f]{6})\s*(?:·\s*(.*))?$")
KUTU = re.compile(r"^## (neden|sunum|dikkat)(?::\s*(.*))?$")
YER = re.compile(r"<!--(DOSYA|SEKIL) ([^ ]+?)-->")


def ozet(satirlar) -> str:
    """Satırların kısa parmak izi (sağdaki boşluklar yok sayılır)."""
    return hashlib.sha1("\n".join(s.rstrip() for s in satirlar).encode("utf-8")).hexdigest()[:6]


@dataclass
class Blok:
    bas: int
    son: int
    hash: str
    baslik: str
    metin: str = ""


@dataclass
class Aciklama:
    kaynak: str
    giris: str = ""
    bloklar: list = field(default_factory=list)
    kutular: list = field(default_factory=list)  # [(tür, başlık, metin)]


def oku(md_path) -> Aciklama:
    satirlar = Path(md_path).read_text(encoding="utf-8").splitlines()
    a = Aciklama(kaynak=satirlar[0].removeprefix("# ").strip())
    hedef = None  # metnin eklendiği yer: None (giriş), Blok ya da kutu listesi
    giris = []
    for line in satirlar[1:]:
        m, k = BLOK.match(line), KUTU.match(line)
        if m:
            hedef = Blok(int(m[1]), int(m[2]), m[3], (m[4] or "").strip())
            a.bloklar.append(hedef)
        elif k:
            hedef = [k[1], (k[2] or "").strip(), ""]
            a.kutular.append(hedef)
        elif hedef is None:
            giris.append(line)
        elif isinstance(hedef, Blok):
            hedef.metin += line + "\n"
        else:
            hedef[2] += line + "\n"
    a.giris = "\n".join(giris)
    a.kutular = [tuple(k) for k in a.kutular]
    return a


def aciklama_dosyalari():
    return {oku(p).kaynak: p for p in sorted((KITAP / "aciklamalar").glob("*.md"))}


def _araliklar(sayilar) -> str:
    """[3, 4, 5, 9] → "3-5, 9" """
    parcalar, bas = [], None
    for i, n in enumerate(sayilar):
        if bas is None:
            bas = n
        if i + 1 == len(sayilar) or sayilar[i + 1] != n + 1:
            parcalar.append(str(bas) if bas == n else f"{bas}-{n}")
            bas = None
    return ", ".join(parcalar)


def kontrol() -> list:
    """Açıklamalar kodla uyumlu mu? Hata mesajları listesi (boş = sorun yok)."""
    hatalar = []
    dosyalar = aciklama_dosyalari()
    for kaynak in CEKIRDEK:
        if kaynak not in dosyalar:
            hatalar.append(f"{kaynak}: açıklama dosyası yok")
    for kaynak, md in dosyalar.items():
        yol = KOK / kaynak
        if not yol.exists():
            hatalar.append(f"{md.name}: kaynak bulunamadı ({kaynak})")
            continue
        kod = yol.read_text(encoding="utf-8").splitlines()
        kaplanan, onceki = set(), 0
        for b in oku(md).bloklar:
            yer = f"{kaynak}:{b.bas}-{b.son}"
            if not 1 <= b.bas <= b.son <= len(kod):
                hatalar.append(f"{yer}: aralık dosyanın dışında ({len(kod)} satır)")
                continue
            if b.bas <= onceki:
                hatalar.append(f"{yer}: bloklar sırasız ya da çakışıyor")
            if ozet(kod[b.bas - 1:b.son]) != b.hash:
                hatalar.append(f"{yer}: kod değişti (beklenen @{b.hash}, şimdi @{ozet(kod[b.bas - 1:b.son])})")
            onceki = b.son
            kaplanan.update(range(b.bas, b.son + 1))
        if kaynak in CEKIRDEK:
            eksik = [i for i, s in enumerate(kod, start=1) if s.strip() and i not in kaplanan]
            if eksik:
                hatalar.append(f"{kaynak}: açıklamasız satırlar {_araliklar(eksik)}")
    return hatalar


BASLANGIC = re.compile(r"^\s*(def |class |async def |function |@|  [a-zA-Z_]+\(.*\) \{$)")


def iskelet(kaynak: str, en_cok: int = 8) -> str:
    """Açıklama dosyası iskeleti: boş satırlarda ve fonksiyon başlarında bölünmüş, en çok 8 satırlık bloklar."""
    kod = (KOK / kaynak).read_text(encoding="utf-8").splitlines()
    bloklar, bas = [], None
    for i, s in enumerate(kod, start=1):
        if not s.strip():
            if bas is not None:
                bloklar.append((bas, i - 1))
                bas = None
            continue
        if bas is not None and (BASLANGIC.match(s) and not BASLANGIC.match(kod[i - 2]) or i - bas >= en_cok):
            bloklar.append((bas, i - 1))
            bas = None
        if bas is None:
            bas = i
    if bas is not None:
        bloklar.append((bas, len(kod)))
    satirlar = [f"# {kaynak}", ""]
    for b, s in bloklar:
        satirlar += [f"## {b}-{s} @{ozet(kod[b - 1:s])} · ", ""]
    return "\n".join(satirlar)


def doldur(md_path) -> int:
    """Yeni yazılan blokların (@000000) hash'ini hesaplar; var olan hash'lere dokunmaz
    (böylece kod değişince eskiyen bir açıklama sessizce "onaylanmış" olmaz). Doldurulan blok sayısını döner."""
    md_path = Path(md_path)
    satirlar = md_path.read_text(encoding="utf-8").splitlines()
    kod = (KOK / oku(md_path).kaynak).read_text(encoding="utf-8").splitlines()
    sayi = 0
    for i, line in enumerate(satirlar):
        m = BLOK.match(line)
        if m and m[3] == "000000":
            satirlar[i] = line.replace("@000000", "@" + ozet(kod[int(m[1]) - 1:int(m[2])]), 1)
            sayi += 1
    md_path.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    return sayi


# ---------------------------------------------------------------- render

def satir_ici(s: str) -> str:
    """Tek satırlık metin: HTML kaçışı, `kod`, **kalın**."""
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)


def md(metin: str) -> str:
    """Küçük markdown: paragraf, "- " listesi, **kalın**, `kod`."""
    parcalar = []
    for par in re.split(r"\n\s*\n", metin.strip()):
        satirlar = par.splitlines()
        if satirlar and all(s.startswith("- ") for s in satirlar):
            parcalar.append("<ul>" + "".join(f"<li>{satir_ici(s[2:])}</li>" for s in satirlar) + "</ul>")
        elif par.strip():
            parcalar.append(f"<p>{satir_ici(' '.join(s.strip() for s in satirlar))}</p>")
    return "\n".join(parcalar)


def renkli(kaynak: str) -> list:
    """Dosyanın tamamını Pygments ile renklendirir; satır başına HTML listesi (çok satırlı dizgiler bozulmaz)."""
    from pygments import highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import get_lexer_for_filename
    kod = (KOK / kaynak).read_text(encoding="utf-8")
    cikti = highlight(kod, get_lexer_for_filename(kaynak), HtmlFormatter(nowrap=True))
    return cikti.split("\n")


def kimlik(metin: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", metin.lower()).strip("-")


KUTU_ADI = {"neden": "Neden böyle yaptık?", "sunum": "Sunumda böyle anlat", "dikkat": "Dikkat"}


def dosya_bolumu(kaynak: str) -> str:
    a = oku(aciklama_dosyalari()[kaynak])
    satirlar = renkli(kaynak)
    toplam = len((KOK / kaynak).read_text(encoding="utf-8").splitlines())
    cekirdek = kaynak in CEKIRDEK
    kapsam = "satır satır" if cekirdek else "seçilmiş bloklar"
    out = [f'<section class="dosya" id="dosya-{kimlik(kaynak)}">',
           f'<h2 class="dosya-baslik"><span class="yol">{html.escape(kaynak)}</span>'
           f'<span class="etiket">{toplam} satır · {kapsam}</span></h2>']
    if a.giris.strip():
        out.append(f'<div class="kutu amac"><div class="kutu-baslik">Bu dosya ne yapar?</div>{md(a.giris)}</div>')
    kaynak_satirlari = (KOK / kaynak).read_text(encoding="utf-8").splitlines()

    def atlandi(bas, son):  # yalnızca boş satırlar atlanıyorsa işaret koyma
        if any(s.strip() for s in kaynak_satirlari[bas - 1:son]):
            out.append(f'<div class="atlandi">⋯ satır {bas}–{son} bu kitapta gösterilmiyor</div>')

    onceki = 0
    for i, b in enumerate(a.bloklar, start=1):
        if not cekirdek and b.bas > onceki + 1:
            atlandi(onceki + 1, b.bas - 1)
        kod = "".join(f'<div class="sl"><span class="no">{n}</span><span class="sk">{satirlar[n - 1] or " "}</span></div>'
                      for n in range(b.bas, b.son + 1))
        baslik = f'<span class="blok-baslik">{satir_ici(b.baslik)}</span>' if b.baslik else ""
        out.append(f'<div class="blok"><div class="kod">{kod}</div>'
                   f'<div class="not"><span class="isaret">{i}</span>{baslik}{md(b.metin)}</div></div>')
        onceki = b.son
    if not cekirdek and onceki < toplam:
        atlandi(onceki + 1, toplam)
    for tur, baslik, metin in a.kutular:
        alt = f'<div class="kutu-alt">{satir_ici(baslik)}</div>' if baslik else ""
        out.append(f'<div class="kutu {tur}"><div class="kutu-baslik">{KUTU_ADI[tur]}</div>{alt}{md(metin)}</div>')
    out.append("</section>")
    return "\n".join(out)


def birlestir(sayfalar=None) -> str:
    """Bölümleri birleştirir, yer tutucuları doldurur, başlıklara kimlik verir. Dönen: (HTML, içindekiler başlıkları)."""
    import sekiller
    parcalar = [p.read_text(encoding="utf-8") for p in sorted((KITAP / "bolumler").glob("*.html"))]
    govde = "\n".join(parcalar)

    def doldur(m):
        if m[1] == "DOSYA":
            return dosya_bolumu(m[2])
        return getattr(sekiller, m[2])()
    govde = YER.sub(doldur, govde)
    govde = govde.replace("<!--HAZIRLAYANLAR-->", (
        '<p class="hazirlayanlar"><b>Hazırlayanlar:</b> ' + html.escape(", ".join(HAZIRLAYANLAR)) + "</p>")
        if HAZIRLAYANLAR else "")

    basliklar = []  # [(seviye, kimlik, içindekiler metni, ham metin)]

    def isaretle(m):
        seviye, attrs, metin = m[1], m[2] or "", m[3]
        if 'id="' not in attrs:
            attrs += f' id="b{len(basliklar)}-{seviye}"'
        bid = re.search(r'id="([^"]+)"', attrs)[1]
        # İçindekiler metni: bölüm etiketi ("Bölüm 4") numara olur, dosya başlığındaki satır sayısı atılır.
        bno = re.search(r'<span class="bno">Bölüm (\w+)</span>', metin)
        ham = re.sub(r"<[^>]+>", "", re.sub(r'<span class="(bno|etiket)">.*?</span>', "", metin)).strip()
        duz = (f"{bno[1]}. " if bno else "") + ham
        if "noToc" not in attrs:
            basliklar.append(("d" if "dosya-baslik" in attrs else seviye, bid, duz, ham))
        return f'<h{seviye}{attrs}>{metin}</h{seviye}>'
    govde = re.sub(r"<h([12])((?: [^>]*)?)>(.*?)</h\1>", isaretle, govde, flags=re.S)

    # Bölüm etiketi CSS ile çizilir (::before): PDF yer imi adına karışmasın ("BÖLÜM 4BÖLÜM 4Çekirdek…" olmasın).
    govde = re.sub(r'<span class="bno">(.*?)</span>', lambda m: f'<span class="bno" data-bno="{m[1]}"></span>', govde)
    toc = ['<nav class="icindekiler">']
    for i, (seviye, bid, duz, _) in enumerate(basliklar):
        sayfa = (sayfalar or {}).get(i, "")
        toc.append(f'<a class="t{seviye}" href="#{bid}"><span>{html.escape(duz)}</span>'
                   f'<span class="nokta"></span><span class="sn">{sayfa}</span></a>')
    toc.append("</nav>")
    govde = govde.replace("<!--ICINDEKILER-->", "\n".join(toc))
    from pygments.formatters import HtmlFormatter
    css = (KITAP / "sablon.css").read_text(encoding="utf-8") + HtmlFormatter(style="friendly").get_style_defs(".sk")
    sayfa_html = (f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Deadlock Guardian · Kod El Kitabı'
                  f'</title><style>{css}</style></head><body>{govde}</body></html>')
    return sayfa_html, [ham for _, _, _, ham in basliklar]


def _bas(html_metni: str, hedef: Path):
    with tempfile.TemporaryDirectory() as d:
        sayfa = Path(d) / "kitap.html"
        # Görseller göreli yolla (gorseller/...) verilir: HTML'i kitap klasörüne göre çözmek için base.
        sayfa.write_text(html_metni.replace("<head>", f'<head><base href="{KITAP.as_uri()}/">', 1),
                         encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--generate-pdf-document-outline", "--allow-file-access-from-files",
                        f"--print-to-pdf={hedef}", sayfa.as_uri()],
                       check=True, capture_output=True, timeout=180)


def _sade(metin: str) -> str:
    return re.sub(r"\W+", "", metin).casefold()


def sayfa_numaralari(pdf: Path, basliklar: list) -> dict:
    """İçindekiler başlığı sırası → sayfa numarası.

    Chrome başlıklardan PDF yer imi ağacı (outline) üretir; yer imleri de başlıklar da belge sırasındadır.
    Yer imleri sırayla gezilir ve her biri sıradaki başlığın metnini içeriyorsa o başlığın sayfası olur
    (içindekilere girmeyen başlıklar atlanır)."""
    import pypdfium2 as pdfium
    belge, bulunan, i = pdfium.PdfDocument(str(pdf)), {}, 0
    try:
        for yer_imi in belge.get_toc(max_depth=6):
            hedef = yer_imi.get_dest()
            if i < len(basliklar) and hedef is not None and _sade(basliklar[i]) in _sade(yer_imi.get_title()):
                bulunan[i] = hedef.get_index() + 1
                i += 1
    finally:
        belge.close()
    return bulunan


def pdf(hedef: Path = CIKTI) -> Path:
    """İki geçiş: önce basıp başlıkların sayfalarını bul, sonra içindekiler numaralarıyla yeniden bas."""
    sayfa, basliklar = birlestir()
    _bas(sayfa, hedef)
    sayfalar = sayfa_numaralari(hedef, basliklar)
    if len(sayfalar) != len(basliklar):
        raise RuntimeError(f"İçindekiler: {len(basliklar)} başlıktan {len(sayfalar)} tanesinin sayfası bulunabildi")
    _bas(birlestir(sayfalar)[0], hedef)
    son = sayfa_numaralari(hedef, basliklar)
    if son != sayfalar:  # numaralar sayfa akışını değiştirdiyse bir tur daha
        _bas(birlestir(son)[0], hedef)
    return hedef


def main(argv):
    sys.path.insert(0, str(KITAP))
    sys.path.insert(0, str(KOK))
    if "--doldur" in argv:
        for yol in argv[argv.index("--doldur") + 1:]:
            print(yol, doldur(yol), "blok")
        return 0
    if "--iskelet" in argv:
        print(iskelet(argv[argv.index("--iskelet") + 1]))
        return 0
    hatalar = kontrol()
    for h in hatalar:
        print("✗", h)
    if "--kontrol" in argv:
        print("Açıklamalar kodla uyumlu." if not hatalar else f"{len(hatalar)} sorun.")
        return 1 if hatalar else 0
    if hatalar:
        print("Önce açıklamaları düzelt (--kontrol).")
        return 1
    print("PDF:", pdf())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
