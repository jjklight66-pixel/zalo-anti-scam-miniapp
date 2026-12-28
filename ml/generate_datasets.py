"""Generate realistic Vietnamese + global datasets for URL and Scam Message ML training."""

import csv
import random
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
URLS_CSV = DATA_DIR / "urls.csv"
MESSAGES_CSV = DATA_DIR / "scam_messages_vi.csv"


def generate_urls_csv(n_per_class: int = 1000) -> None:
    rng = random.Random(2026)

    benign_official = [
        "https://www.vietcombank.com.vn/ca-nhan/the",
        "https://techcombank.com.vn/khach-hang-ca-nhan/tai-khoan",
        "https://www.mbbank.com.vn/chi-tiet/san-pham",
        "https://www.bidv.com.vn/vn/ca-nhan/dich-vu",
        "https://dichvucong.gov.vn/p/home/dvc-trang-chu.html",
        "https://chinhphu.vn/tin-tuc-su-kien",
        "https://bocongan.gov.vn/tin-tuc",
        "https://zalo.me/pc",
        "https://mini.zalo.me/docs/framework",
        "https://shopee.vn/flash_sale",
        "https://tiki.vn/dien-thoai-may-tinh-bang",
        "https://www.lazada.vn/khuyen-mai",
        "https://momo.vn/huong-dan-su-dung",
        "https://zalopay.vn/uu-dai",
        "https://vnexpress.net/kinh-doanh",
        "https://tuoitre.vn/cong-nghe.htm",
        "https://www.google.com/search?q=tra+cuu+ma+so+thue",
        "https://www.youtube.com/watch?v=abc123xyz",
        "https://github.com/tiangolo/fastapi",
        "https://vi.wikipedia.org/wiki/An_to%C3%A0n_th%C3%B4ng_tin",
    ]

    # Hard benign edge cases (mention brand names in news/blog or have long query strings)
    benign_edge_cases = [
        "https://vnexpress.net/canh-bao-gia-mao-vietcombank-4781234.html",
        "https://tuoitre.vn/thu-doan-lua-dao-vneid-moi-2026.htm",
        "https://blog.shopee.vn/huong-dan-nhan-hang-an-toan",
        "https://tinhte.vn/thread/danh-gia-ung-dung-mbbank-moi.3812901/",
        "https://thuvienphapluat.vn/van-ban/dichvucong-huong-dan-cap-nhat.aspx",
        "https://cafef.vn/techcombank-ra-mat-tinh-nang-bao-mat-moi.chn",
        "https://genk.vn/cach-phong-tranh-link-doc-hai-tren-zalo.chn",
        "https://bit.ly/3xDemoSafeLink",
        "https://docs.python.org/3/library/urllib.parse.html",
        "https://stackoverflow.com/questions/123456/fastapi-login-auth",
    ]

    malicious_templates = [
        "http://vneid-capnhat-thongtin{idx}.xyz/login",
        "http://vietcombank-xacthuc{idx}.top/otp-verify",
        "https://mbbank-khoataikhoan{idx}.icu/signin",
        "http://103.45.{a}.{b}/app-vneid-{idx}.apk",
        "http://dichvucong-bocongan{idx}.click/xacthuc.apk",
        "https://shopee-nhanthuong{idx}.vip/claim?id={r}",
        "http://bidv.login.auth-verify{idx}.site/bank/otp",
        "https://techcombank-support{idx}.cc/capnhat-sinh-trac-hoc",
        "http://xn--vitcombank-{idx}a.xyz/login",
        "http://evn-thanhtoan-dien{idx}.online/check-bill?user={r}",
        "https://tiktok-viecnhe-luongcao{idx}.buzz/register",
        "http://sacombank-verify-info{idx}.tk/auth/login.php",
        "http://198.51.{a}.{b}/download/dichvucong.apk",
        "https://zalopay-trungthuong{idx}.work/nhan-qua",
        "http://agribank-hoantien{idx}.info/verify?token=tk{r}",
        "http://thue-tncn-hoantien{idx}.site/nhap-otp",
        "https://acb-xacthuc-nhanh{idx}.club/login/step2",
        "http://vpbank.check-account{idx}.gq/verify",
        "https://momo-tangqua-tri-an{idx}.xyz/dang-nhap",
        "http://congan-trieutap-online{idx}.icu/hoso.apk",
    ]

    # Subtle phishing edge cases (use .com / .vn-like patterns or fewer obvious flags)
    malicious_edge_cases = [
        "https://vietcombank-support-vn.com/tai-khoan",
        "https://dichvucong-tructuyen-vn.com/ho-so",
        "https://capnhat-sinhtrachoc.com/xac-nhan",
        "https://nhanqua-tri-an-khachhang.net/dang-ky",
        "https://mbbank-cs-khachhang.org/ho-tro",
        "https://tuyendung-ctv-online.net/ung-tuyen",
    ]

    rows = []
    for i in range(n_per_class):
        if i % 5 == 0:
            u = rng.choice(benign_edge_cases)
        else:
            u = rng.choice(benign_official)
            if rng.random() < 0.4:
                sep = "&" if "?" in u else "?"
                u = f"{u}{sep}utm_source=zalo&ref={rng.randint(10, 999)}"
        rows.append((u, 0))

        if i % 6 == 0:
            u_bad = rng.choice(malicious_edge_cases) + f"?id={rng.randint(100, 9999)}"
        else:
            tpl = rng.choice(malicious_templates)
            u_bad = tpl.format(
                idx=rng.choice(["", "24h", "vn", "2026", str(rng.randint(1, 99))]),
                a=rng.randint(10, 250),
                b=rng.randint(1, 250),
                r=rng.randint(1000, 99999),
            )
        rows.append((u_bad, 1))

    rng.shuffle(rows)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with URLS_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["url", "label"])
        writer.writerows(rows)
    print(f"Generated {len(rows)} URLs -> {URLS_CSV}")


def generate_messages_csv(n_per_class: int = 300) -> None:
    rng = random.Random(2026)

    safe_messages = [
        ("an_toan", "TK 1903xxxx8812 GD: +2.500.000VND luc 09:15 28/12. So du: 15.200.000VND. ND: Chuyen tien hoc phi."),
        ("an_toan", "Ma OTP cua Quy khach la 482910. Tuyet doi khong chia se ma OTP cho bat ky ai, ke ca nhan vien ngan hang."),
        ("an_toan", "Chao ban, minh la shipper giao don hang Shopee ma DH88219. Ban co nha khong minh giao hang nhe, don da thanh toan roi."),
        ("an_toan", "Bo me oi con moi chuyen khoan 3 trieu tien an thang nay vao tai khoan me roi nhe, me kiem tra giup con."),
        ("an_toan", "Thong bao lich thi ket thuc hoc phan ky 1: Sinh vien xem phong thi tren cong thong tin dao tao cua nha truong."),
        ("an_toan", "Dien luc TP thong bao chi so cong to dien thang 12 la 215 kWh, so tien 485.000d. Quy khach thanh toan qua app ngan hang hoac vi dien tu chinh thuc."),
        ("an_toan", "Chuc mung sinh nhat ban nhe! Toi nay 7h gap nhau o quan cu nha."),
        ("an_toan", "Canh bao tu Cong an: Nguoi dan tuyet doi khong cai dat file .apk tu nguon la va khong chuyen tien cho nguoi tu xung can bo dieu tra."),
        ("an_toan", "Don hang Lazada cua ban da den buu cuc quan Cau Giay va se duoc giao trong hom nay."),
        ("an_toan", "Ngan hang Vietcombank thong bao nang cap he thong tu 00h00 den 02h00 ngay mai. Quy khach luu y sap xep giao dich."),
    ]

    scam_messages = [
        ("gia_danh_cong_an", "Thong bao khan: Chung toi la Canh sat dieu tra Bo Cong An. So CCCD cua ong/ba co lien quan den duong day rua tien. De nghi bam vao link http://congan-hoso.icu de xac minh va chuyen tien vao tai khoan tam giu trong 2 gio."),
        ("gia_danh_cong_an", "Thong bao tu Cong an phuong: Tai khoan VNeID muc 2 cua ban bi loi dong bo. Vui long tai app tai vneid-capnhat.xyz/app.apk de cap nhat ngay, neu khong se bi khoa dinh danh."),
        ("gia_danh_ngan_hang", "Vietcombank: Tai khoan cua quy khach co dau hieu dang nhap bat thuong va se bi khoa sau 30 phut. Truy cap http://vietcombank-xacthuc.top nhap OTP de mo khoa."),
        ("gia_danh_ngan_hang", "MBBank thong bao ban chua cap nhat sinh trac hoc. Nhan vao link https://mbbank-khoataikhoan.icu de xac thuc ngay, tranh mat tien trong tai khoan."),
        ("shipper_gia", "Alo don hang cua ban giao khong thanh cong do sai dia chi. Ban ket ban Zalo va chuyen truoc 15.000d phi giao lai vao STK 190399998888 de shipper giao gap."),
        ("shipper_gia", "Shopee thong bao ban da trung phan qua tri an khach hang 2 trieu dong. Nhan vao shopee-nhanthuong.vip va dong phi van chuyen 50k de nhan qua."),
        ("viec_nhe_luong_cao", "Tuyen CTV lam viec tai nha: Chi can xem video TikTok va tha tim, thu nhap 500k - 1.5 trieu/ngay. Nhan luong ngay qua tai khoan, dang ky tai tiktok-viecnhe.buzz."),
        ("viec_nhe_luong_cao", "Cong ty tuyen cong tac vien danh gia san pham Shopee, khong can kinh nghiem. Chi can nap truoc 200k lam nhiem vu se duoc hoan von + hoa hong 25%."),
        ("dau_tu_tai_chinh", "Ho tro vay von online lai suat 0%, giai ngan trong 5 phut khong can the chap. Chi can dong phi bao hiem ho so 500k truoc khi nhan tien."),
        ("trung_thuong", "Chuc mung so dien thoai cua ban da trung giai dac biet xe may SH va 50 trieu tien mat tu chuong trinh tri an. Lien he gap va chuyen le phi ho so de nhan giai."),
    ]

    fillers = ["", " Vui long phan hoi som.", " Xin cam on.", " Gap lam roi.", ""]
    rows = []
    for _ in range(n_per_class):
        cat_s, txt_s = rng.choice(safe_messages)
        rows.append((txt_s + rng.choice(fillers), cat_s, 0))

        cat_m, txt_m = rng.choice(scam_messages)
        rows.append((txt_m + rng.choice(fillers), cat_m, 1))

    rng.shuffle(rows)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with MESSAGES_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "category", "label"])
        writer.writerows(rows)
    print(f"Generated {len(rows)} messages -> {MESSAGES_CSV}")


if __name__ == "__main__":
    generate_urls_csv()
    generate_messages_csv()
