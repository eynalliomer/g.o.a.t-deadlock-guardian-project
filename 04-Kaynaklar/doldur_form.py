from pathlib import Path
from shutil import copy2

from docx import Document
from docx.shared import Pt


source = Path("/Users/eyna/Downloads/işletim sistemleri hoca.DOCX")
output = Path("/Users/eyna/Desktop/isletim-sistemleri-proje/Deadlock_Guardian_Proje_Oneri_Formu_Doldurulmus.docx")
copy2(source, output)
doc = Document(output)


def set_paragraph(index, text):
    paragraph = doc.paragraphs[index]
    paragraph.clear()
    run = paragraph.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(10.5)


set_paragraph(3, "Proje Başlığı: Deadlock Guardian: Deadlock Risk Detection, Detection and Recovery Simulation")
set_paragraph(4, "Grup Adı / No: Goat")
set_paragraph(5, "Teslim Tarihi: 21 / 10 / 2026")

members = [
    ("1", "202403011082", "Bahadır Efe", "Yazılım Mühendisliği / 3. sınıf", "202403011082@dogus.edu.tr"),
    ("2", "202403011054", "Ömer Faruk Eynallı", "Yazılım Mühendisliği / 3. sınıf", "202403011054@dogus.edu.tr"),
    ("3", "202403011021", "Selma Özçallı", "Yazılım Mühendisliği / 3. sınıf", "202403011021@dogus.edu.tr"),
    ("4", "202403011077", "Lara Lesho", "Yazılım Mühendisliği / 3. sınıf", "202403011077@dogus.edu.tr"),
]
member_table = doc.tables[0]
for row_index, values in enumerate(members, start=1):
    for col_index, value in enumerate(values):
        cell = member_table.cell(row_index, col_index)
        cell.text = value
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.name = "Arial"
                run.font.size = Pt(9)

problem = (
    "İşletim sistemlerinde birden fazla process aynı kaynakları kullanırken process'ler "
    "birbirlerinin elindeki kaynakları bekleyebilir. Bu durumda sistem ilerleyemez ve deadlock "
    "oluşur. Deadlock oluştuğunda hangi process'lerin kilitlendiğini anlamak ve sistemi tekrar "
    "çalışır duruma getirmek zorlaşır.\n\n"
    "Bu projede process-kaynak ilişkilerini basit ve anlaşılır bir simülasyonla incelemeyi "
    "amaçlıyoruz. Gerçek işletim sistemi process'lerini yönetmek yerine JSON senaryoları üzerinden "
    "kaynak isteme, bekleme, deadlock riski, deadlock tespiti ve recovery işlemlerini göstereceğiz."
)
set_paragraph(10, problem)

purpose = (
    "Proje tamamlandığında process'lerin kaynak istediği ve kaynak bıraktığı komut satırı tabanlı "
    "bir deadlock simülatörü ortaya çıkacaktır. Sistem boş kaynakları process'lere dağıtacak, "
    "kaynak yoksa process'leri bekleme kuyruğuna alacak, deadlock riskini analiz edecek, deadlock "
    "durumunu tespit edecek ve uygun bir process'i sonlandırarak sistemi kurtaracaktır.\n\n"
    "Temel çıktı; Python ile geliştirilen, JSON senaryolarını okuyabilen, risk seviyesini "
    "gösterebilen, deadlock tespiti ve recovery yapabilen çalışan bir simülasyon programıdır."
)
set_paragraph(14, purpose)
set_paragraph(11, "")
set_paragraph(15, "")

set_paragraph(20, "[X] Süreç ve İş Parçacığı Yönetimi (Process kavramının simülasyonu)")
set_paragraph(22, "[X] Eşzamanlılık ve Senkronizasyon (Concurrency, Mutex, Semaphores, Deadlock)")
set_paragraph(33, "Not: Projede gerçek işletim sistemi process veya thread'leri oluşturulmamaktadır; process kavramı simülasyon nesnesi olarak temsil edilmektedir.")

set_paragraph(35, "Hedef Platform / İşletim Sistemi: Python 3.10 veya üzerini destekleyen macOS, Windows veya Linux ortamı; geliştirme ortamı macOS.")
set_paragraph(37, "Kullanılacak Programlama Dili: Python")
set_paragraph(39, "Kullanılacak Kütüphaneler / API'lar: Python standart kütüphanesi (dataclasses, json, copy) ve test için pytest. Gerçek POSIX veya pthread API'ları kullanılmayacaktır.")
set_paragraph(41, "Sürüm Kontrol Sistemi: Git ve GitHub - https://github.com/eynalliomer/deadlock-guardian")

tasks = [
    ("Veri modeli ve simülasyon", "Process, Resource, System yapıları; request, release ve terminate işlemleri", "Ömer Faruk Eynallı"),
    ("Deadlock tespiti", "Bekleme grafiği, döngü arama ve deadlock tespiti", "Selma Özçallı"),
    ("Risk analizi", "Need hesabı, Banker's Algorithm ve risk seviyeleri", "Lara Lesho"),
    ("Recovery ve demo", "Victim seçimi, process sonlandırma, kaynak bırakma ve komut satırı demosu", "Bahadır Efe"),
    ("Test ve entegrasyon", "Birim testleri, senaryo testleri ve modüllerin birlikte çalışması", "Tüm ekip"),
    ("Dokümantasyon ve sunum", "README, mimari belge, proje raporu ve sunum hazırlığı", "Tüm ekip"),
]
task_table = doc.tables[1]
for row_index, values in enumerate(tasks, start=1):
    for col_index, value in enumerate(values):
        cell = task_table.cell(row_index, col_index)
        cell.text = value
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.name = "Arial"
                run.font.size = Pt(8.5)

# Remove the template's drafting note from the footer of the source document.
for section in doc.sections:
    for footer in (section.footer, section.first_page_footer, section.even_page_footer):
        for paragraph in footer.paragraphs:
            if "Taslak Gemini" in paragraph.text:
                paragraph.clear()

doc.save(output)
print(output)
