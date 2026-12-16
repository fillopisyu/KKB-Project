"""Kurgusal ornek veri uretir: Ornek Boya Apre A.S. gercek bir sirket degildir.

Kasim ayinda uretim duserken kuyu suyu 5.200 m3 fazla cikar, yillik rapor bu farki yazmaz.
"""
import json, os
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer
H = os.path.dirname(os.path.abspath(__file__))
AY = ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"]
uretim = [610,585,625,605,618,640,655,480,628,622,598,575]
seb = [6200,5900,6400,6100,6300,6600,6900,5200,6500,6400,6200,6000]
kuyu = [11800,11200,12100,11900,12300,12800,13100,9600,12400,12200,16900,11300]
geri = [1500,1600,1700,1800,1900,2100,2200,1700,2300,2400,2500,2600]
elek = [412,398,421,405,399,418,436,342,415,409,402,396]
wb = Workbook(); ws = wb.active; ws.title = "Üretim ve Su 2025"
ws.append(["Ay","Üretim (ton kumaş)","Şebeke suyu (m³)","Kuyu suyu (m³)","Geri kazanılan su (m³)","Toplam su tüketimi (m³)"])
for a,u,s,k,g in zip(AY,uretim,seb,kuyu,geri): ws.append([a,u,s,k,g,s+k+g])
T = sum(seb)+sum(kuyu)+sum(geri)
ws.append(["2025 YILI TOPLAM",sum(uretim),sum(seb),sum(kuyu),sum(geri),T])
w2 = wb.create_sheet("Elektrik Tüketimi 2025"); w2.append(["Ay","Elektrik tüketimi (MWh)"])
for a,e in zip(AY,elek): w2.append([a,e])
w2.append(["2025 YILI TOPLAM",sum(elek)]); wb.save(os.path.join(H,"tuketim_verileri_2025.xlsx"))
pdfmetrics.registerFont(TTFont("A","C:/Windows/Fonts/arial.ttf")); pdfmetrics.registerFont(TTFont("AB","C:/Windows/Fonts/arialbd.ttf"))
h = ParagraphStyle("h",fontName="AB",fontSize=16,leading=22,spaceAfter=10); p = ParagraphStyle("p",fontName="A",fontSize=11,leading=17,spaceAfter=10)
S = [[("Örnek Boya Apre A.Ş.<br/>Sürdürülebilirlik Raporu 2025",h),("Bu rapor kurgusal bir şirkete aittir ve yalnızca yazılım tanıtımı için hazırlanmıştır.",p),("Şirketimiz 2009 yılından beri Denizli'de pamuklu kumaş boyama ve apre hizmeti vermektedir. Tesisimizde 184 kişi çalışmaktadır. Rapor, 1 Ocak - 31 Aralık 2025 dönemini kapsar.",p)],
 [("Çevre Yönetimi",h),("Tesisimiz ISO 14001:2015 Çevre Yönetim Sistemi belgesine sahiptir. Belge Mart 2024'te yenilenmiştir ve Mart 2027'ye kadar geçerlidir.",p),("Çevre politikamız yönetim kurulu tarafından onaylanmıştır ve her yıl gözden geçirilir.",p)],
 [("Su ve Atık Su Yönetimi",h),("Üretimde kullanılan su üç kaynaktan sağlanır: şebeke suyu, tesis içindeki kuyu suyu ve arıtma tesisinden geri kazanılan su. 2025 yılında toplam su tüketimimiz 241.400 m³ olarak gerçekleşmiştir.",p),("Atık su, tesis içindeki biyolojik arıtma ünitesinde arıtılır ve deşarj öncesinde günlük olarak KOİ, pH ve renk ölçümü yapılır. 2025 yılında mevzuat sınırlarını aşan bir deşarj olmamıştır.",p)],
 [("Emisyonlar",h),("2025 yılında Kapsam 1 emisyonlarımız 3.180 ton CO2e, Kapsam 2 emisyonlarımız 2.096 ton CO2e olarak hesaplanmıştır. Kapsam 1 emisyonlarının ana kaynağı buhar kazanlarında kullanılan doğal gazdır.",p)]]
fl = []
for i,s in enumerate(S):
    fl += [x for t,st in s for x in (Paragraph(t,st),Spacer(1,4))] + ([PageBreak()] if i<len(S)-1 else [])
SimpleDocTemplate(os.path.join(H,"surdurulebilirlik_raporu_2025.pdf"),pagesize=A4,leftMargin=70,rightMargin=70,topMargin=70).build(fl)
open(os.path.join(H,"web","index.html"),"w",encoding="utf8").write("""<!doctype html><html lang="tr"><meta charset="utf-8"><title>Su Hedeflerimiz - Örnek Boya Apre</title><body style="font-family:Arial;max-width:720px;margin:40px auto;line-height:1.6">
<h1>Su Hedeflerimiz</h1><p><small>Kurgusal şirket, yalnızca yazılım tanıtımı içindir.</small></p>
<p>Örnek Boya Apre A.Ş. olarak 2030 yılına kadar geri kazanılan suyun toplam su tüketimi içindeki payını yüzde 35'e çıkarmayı hedefliyoruz.</p>
<p>Bu hedefi üretim, bakım ve çevre birimlerinden oluşan altı kişilik Su Verimliliği Kurulu takip eder. Kurul her ay toplanır.</p></body></html>""")
E_ = lambda *o: [{"answerId":i+1,"answerDescription":x} for i,x in enumerate(o)]
Q = [("Rapordaki 2025 toplam su tüketimi, aylık tüketim kayıtlarıyla aynı mı? Değilse fark kaç m³?","openText",[]),
 ("Ton kumaş başına su tüketimi hangi ayda belirgin şekilde artmış ve o ay ton başına kaç m³ olmuş?","openText",[]),
 ("2025'te bir ton kumaş üretmek için toplam kaç kg CO2e salınmış? (Kapsam 1 ve Kapsam 2 birlikte)","openText",[]),
 ("Tesisin ISO 14001 belgesi 2027 yılının tamamını kapsıyor mu?","singleChoice",E_("Evet","Hayır","Tesisin belgesi yok")),
 ("2030 hedefine ulaşmak için geri kazanılan suyun toplam tüketimdeki payı 2025'e göre kaç puan artmalı?","openText",[]),
 ("Tesiste 2025 yılında kaç ton tehlikeli atık oluştu?","openText",[])]
json.dump({"formId":"ornek-su-formu","formTitle":"2025 su ve çevre bilgi formu","questions":[{"questionId":i+1,"questionDescription":q,"questionType":t,"answers":a} for i,(q,t,a) in enumerate(Q)]},open(os.path.join(H,"sorular.json"),"w",encoding="utf8"),ensure_ascii=False,indent=2)
oran = [(s_+k+g)/u for u,s_,k,g in zip(uretim,seb,kuyu,geri)]
print("BEKLENEN CEVAPLAR")
print("1. Hayir, fark", T-241400, "m3 (kayit", T, "rapor 241400)")
print("2.", AY[oran.index(max(oran))], round(max(oran),1), "m3/ton, diger aylar", round(min(oran),1), "-", round(sorted(oran)[-2],1))
print("3.", round((3180+2096)*1000/sum(uretim),1), "kg CO2e/ton")
print("4. Hayir, Mart 2027'de bitiyor")
print("5.", round(35-100*sum(geri)/T,1), "puan (2025 payi yuzde", round(100*sum(geri)/T,2), ")")
print("6. Belgelerde yok")
