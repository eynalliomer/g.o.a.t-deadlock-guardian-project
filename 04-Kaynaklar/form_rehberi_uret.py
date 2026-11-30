from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak


OUT = "Deadlock_Guardian_Form_Doldurma_Rehberi.pdf"
FONT = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
if not __import__("os").path.exists(FONT):
    FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
pdfmetrics.registerFont(TTFont("Turkish", FONT))
pdfmetrics.registerFont(TTFont("Turkish-Bold", FONT))

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TRTitle", parent=styles["Title"], fontName="Turkish-Bold", fontSize=19,
                          leading=24, alignment=TA_CENTER, textColor=colors.HexColor("#17365D"), spaceAfter=8))
styles.add(ParagraphStyle(name="TRSub", parent=styles["Normal"], fontName="Turkish", fontSize=10,
                          leading=14, alignment=TA_CENTER, textColor=colors.HexColor("#555555"), spaceAfter=16))
styles.add(ParagraphStyle(name="TRH", parent=styles["Heading2"], fontName="Turkish-Bold", fontSize=13,
                          leading=17, textColor=colors.HexColor("#17365D"), spaceBefore=10, spaceAfter=6))
styles.add(ParagraphStyle(name="TRBody", parent=styles["BodyText"], fontName="Turkish", fontSize=9.5,
                          leading=14, spaceAfter=6))
styles.add(ParagraphStyle(name="TRSmall", parent=styles["BodyText"], fontName="Turkish", fontSize=8.5,
                          leading=12, spaceAfter=4))


def P(text, style="TRBody"):
    return Paragraph(text, styles[style])


def header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Turkish", 8)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(18 * mm, 12 * mm, "Deadlock Guardian - BİM 361 Proje Öneri Formu Rehberi")
    canvas.drawRightString(192 * mm, 12 * mm, f"Sayfa {doc.page}")
    canvas.restoreState()


story = []
story += [P("Deadlock Guardian", "TRTitle"),
          P("BİM 361 İşletim Sistemleri Dersi - Proje Öneri Formu Doldurma Rehberi", "TRSub"),
          P("Bu belge, öğretim üyesinin gönderdiği proje öneri formunun Deadlock Guardian projesi için hangi bilgilerle doldurulacağını gösterir. Öğrenci numarası, e-posta, grup numarası ve teslim tarihi gibi kişisel alanlar boş bırakılmıştır.", "TRBody")]

story += [P("1. Genel bilgiler", "TRH"),
          P("<b>Proje Başlığı:</b> Deadlock Guardian: Deadlock Risk Detection, Detection and Recovery Simulation", "TRBody"),
          P("<b>Grup Adı / No:</b> Deadlock Guardian / Grup [grup numarası]", "TRBody"),
          P("<b>Teslim Tarihi:</b> [öğretim elemanının belirlediği tarih]", "TRBody"),
          P("Not: Grup numarası ve teslim tarihi kesin değilse tahmin yazmayın; arkadaşınız bu alanları ekipten veya hocadan öğrenip doldursun.", "TRSmall")]

story += [P("2. Grup üyeleri", "TRH")]
member_data = [[P("<b>#</b>", "TRSmall"), P("<b>Öğrenci No</b>", "TRSmall"), P("<b>Adı Soyadı</b>", "TRSmall"), P("<b>Bölüm / Sınıf</b>", "TRSmall"), P("<b>E-posta</b>", "TRSmall")],
               [P("1", "TRSmall"), P("[... ]", "TRSmall"), P("Ömer Faruk Eynallı", "TRSmall"), P("[... ]", "TRSmall"), P("[... ]", "TRSmall")],
               [P("2", "TRSmall"), P("[... ]", "TRSmall"), P("Selma Özç", "TRSmall"), P("[... ]", "TRSmall"), P("[... ]", "TRSmall")],
               [P("3", "TRSmall"), P("[... ]", "TRSmall"), P("Lara Elesho", "TRSmall"), P("[... ]", "TRSmall"), P("[... ]", "TRSmall")],
               [P("4", "TRSmall"), P("[... ]", "TRSmall"), P("Bahadır E.", "TRSmall"), P("[... ]", "TRSmall"), P("[... ]", "TRSmall")]]
t = Table(member_data, colWidths=[10*mm, 28*mm, 48*mm, 38*mm, 50*mm], repeatRows=1)
t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#D9EAF7")), ("GRID", (0,0), (-1,-1), .5, colors.HexColor("#B7C9D6")), ("VALIGN", (0,0), (-1,-1), "MIDDLE"), ("FONTNAME", (0,0), (-1,-1), "Turkish"), ("FONTSIZE", (0,0), (-1,-1), 8.5), ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5), ("TOPPADDING", (0,0), (-1,-1), 6), ("BOTTOMPADDING", (0,0), (-1,-1), 6)]))
story += [t, Spacer(1, 6)]

story += [P("3.1. Problem tanımı ve motivasyon", "TRH"),
          P("İşletim sistemlerinde birden fazla process aynı kaynakları kullanırken process'ler birbirlerinin elindeki kaynakları bekleyebilir. Bu durumda sistem ilerleyemez ve deadlock oluşur. Deadlock oluştuğunda hangi process'lerin kilitlendiğini anlamak ve sistemi tekrar çalışır duruma getirmek zorlaşır.", "TRBody"),
          P("Bu projede process-kaynak ilişkilerini basit ve anlaşılır bir simülasyonla incelemeyi amaçlıyoruz. Gerçek işletim sistemi process'lerini yönetmek yerine JSON senaryoları üzerinden kaynak isteme, bekleme, deadlock riski, deadlock tespiti ve recovery işlemlerini göstereceğiz.", "TRBody"),
          P("3.2. Projenin amacı ve temel çıktısı", "TRH"),
          P("Proje tamamlandığında process'lerin kaynak istediği ve kaynak bıraktığı komut satırı tabanlı bir deadlock simülatörü ortaya çıkacaktır. Sistem boş kaynakları process'lere dağıtacak, kaynak yoksa process'leri bekleme kuyruğuna alacak, deadlock riskini analiz edecek, deadlock durumunu tespit edecek ve uygun bir process'i sonlandırarak sistemi kurtaracaktır.", "TRBody"),
          P("Temel çıktı; Python ile geliştirilen, JSON senaryolarını okuyabilen, risk seviyesini gösterebilen, deadlock tespiti ve recovery yapabilen çalışan bir simülasyon programıdır.", "TRBody")]

story += [P("4. İlgili işletim sistemi kavramları", "TRH"),
          P("Formda şu seçeneği işaretleyin:", "TRBody"),
          P("☒ Eşzamanlılık ve Senkronizasyon (Concurrency, Mutex, Semaphores, Deadlock)", "TRBody"),
          P("☒ Süreç ve İş Parçacığı Yönetimi (yalnızca process kavramının simülasyonu)", "TRBody"),
          P("Diğer seçenekleri işaretlemeyin: CPU Scheduling, Memory Management, File Systems, IPC ve I/O. Projede gerçek işletim sistemi process veya thread'leri oluşturulmamaktadır; process kavramı simülasyon nesnesi olarak temsil edilmektedir.", "TRSmall")]

story += [P("5. Teknik altyapı ve yöntem", "TRH"),
          P("<b>Hedef platform / işletim sistemi:</b> Python 3.10 veya üzerini destekleyen macOS, Windows veya Linux ortamı. Geliştirme ortamı macOS.", "TRBody"),
          P("<b>Programlama dili:</b> Python", "TRBody"),
          P("<b>Kütüphaneler / API'lar:</b> Python standart kütüphanesi (dataclasses, json, copy) ve test için pytest. Gerçek POSIX veya pthread API'ları kullanılmamaktadır.", "TRBody"),
          P("<b>Sürüm kontrolü:</b> Git ve GitHub - https://github.com/eynalliomer/deadlock-guardian", "TRBody")]

story += [P("6. Temel modüller ve görev dağılımı", "TRH")]
task_data = [[P("<b>Modül / İş paketi</b>", "TRSmall"), P("<b>Açıklama</b>", "TRSmall"), P("<b>Sorumlu</b>", "TRSmall")],
             [P("Veri modeli ve simülasyon", "TRSmall"), P("Process, Resource, System; request, release, terminate", "TRSmall"), P("Ömer Faruk Eynallı", "TRSmall")],
             [P("Deadlock tespiti", "TRSmall"), P("Bekleme grafiği, döngü arama ve deadlock tespiti", "TRSmall"), P("Selma Özç", "TRSmall")],
             [P("Risk analizi", "TRSmall"), P("Need hesabı, Banker's Algorithm ve risk seviyeleri", "TRSmall"), P("Lara Elesho", "TRSmall")],
             [P("Recovery ve demo", "TRSmall"), P("Victim seçimi, sonlandırma, kaynak bırakma ve CLI demo", "TRSmall"), P("Bahadır E.", "TRSmall")],
             [P("Test, entegrasyon ve dokümantasyon", "TRSmall"), P("Birim testleri, senaryo testleri, README ve sunum", "TRSmall"), P("Tüm ekip", "TRSmall")]]
t2 = Table(task_data, colWidths=[42*mm, 91*mm, 41*mm], repeatRows=1)
t2.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#D9EAF7")), ("GRID", (0,0), (-1,-1), .5, colors.HexColor("#B7C9D6")), ("VALIGN", (0,0), (-1,-1), "MIDDLE"), ("FONTNAME", (0,0), (-1,-1), "Turkish"), ("FONTSIZE", (0,0), (-1,-1), 8.2), ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5), ("TOPPADDING", (0,0), (-1,-1), 6), ("BOTTOMPADDING", (0,0), (-1,-1), 6)]))
story += [t2, Spacer(1, 8), P("7. Öğretim elemanı bölümü", "TRH"), P("Onaylandı / Revizyon Gerekli / Reddedildi seçenekleri, ders sorumlusu notları ve imza-tarih alanları boş bırakılmalıdır.", "TRBody"), P("Hocaya verilecek kısa kapsam cümlesi: Projemiz process-resource ilişkileri üzerinden deadlock yönetimini kapsamakta; deadlock prevention, avoidance, detection ve recovery aşamalarını tek bir simülasyonda göstermektedir.", "TRBody")]

doc = SimpleDocTemplate(OUT, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=16*mm, bottomMargin=19*mm, title="Deadlock Guardian Form Doldurma Rehberi", author="Deadlock Guardian Ekibi")
doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
print(OUT)
