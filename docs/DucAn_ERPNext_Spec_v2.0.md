# TÀI LIỆU ĐẶC TẢ TRIỂN KHAI ERPNext — CÔNG TY CP THÉP ĐỨC AN

> **Phiên bản:** 2.0
> **Ngày:** 27/03/2026
> **Trạng thái:** DỰ THẢO — Chờ Đức An Steel phê duyệt
> **Tư vấn triển khai:** Larry — ERPNext/Frappe Consultant
> **Nền tảng:** ERPNext v16 trên Frappe Framework v16

---

## MỤC LỤC

1. [Thông tin doanh nghiệp](#1-thông-tin-doanh-nghiệp)
2. [Phạm vi dự án & Mục tiêu](#2-phạm-vi-dự-án--mục-tiêu)
3. [Danh mục sản phẩm & Nguyên vật liệu](#3-danh-mục-sản-phẩm--nguyên-vật-liệu)
4. [Hệ thống kho & Barcode truy xuất nguồn gốc](#4-hệ-thống-kho--barcode-truy-xuất-nguồn-gốc)
5. [Quy trình kinh doanh](#5-quy-trình-kinh-doanh)
6. [Sản xuất & Định mức](#6-sản-xuất--định-mức)
7. [Barem thép & Cân thực tế](#7-barem-thép--cân-thực-tế)
8. [Kế toán tích hợp & Hóa đơn điện tử](#8-kế-toán-tích-hợp--hóa-đơn-điện-tử)
9. [Phê duyệt & Cảnh báo Telegram](#9-phê-duyệt--cảnh-báo-telegram)
10. [Báo cáo & Dashboard](#10-báo-cáo--dashboard)
11. [Phân quyền & Bảo mật](#11-phân-quyền--bảo-mật)
12. [Giao diện Việt hóa & Đặc thù ngành](#12-giao-diện-việt-hóa--đặc-thù-ngành)
13. [Lộ trình triển khai](#13-lộ-trình-triển-khai)
14. [Phụ lục: Danh mục xác nhận](#14-phụ-lục-danh-mục-xác-nhận)

---

## 1. Thông tin doanh nghiệp

| Hạng mục                | Nội dung                                                                                               |
| ----------------------- | ------------------------------------------------------------------------------------------------------ |
| Tên công ty             | **CÔNG TY CP THÉP ĐỨC AN**                                                                             |
| Mã số thuế              | 0901126456                                                                                             |
| Địa chỉ                 | Đường N1, KCN Yên Mỹ II, TT. Yên Mỹ, Huyện Yên Mỹ, Tỉnh Hưng Yên                                       |
| Viết tắt ERP            | `DA`                                                                                                   |
| Ngành nghề              | Gia công, sản xuất và kinh doanh thép: sàn deck, xà gồ C/Z, tôn lợp, thép hộp, thép tấm, phụ kiện thép |
| Mô hình sản xuất        | **Kết hợp MTO + MTS** (Sản xuất theo đơn hàng + Sản xuất tồn kho)                                      |
| Cơ sở                   | 1 nhà máy (kho NVL, xưởng SX, kho thành phẩm trong cùng khuôn viên)                                    |
| Tiền tệ                 | VND                                                                                                    |
| Năm tài chính           | 01/01 – 31/12                                                                                          |
| Phần mềm hiện tại       | MISA (hóa đơn VAT), Vacom (kế toán nội bộ), Zalo + giấy tay (vận hành)                                 |
| Số user giai đoạn 1     | ~10 người                                                                                              |
| User tổng quy mô đầy đủ | 20–50 người                                                                                            |
| Yêu cầu đặc biệt        | Giám đốc đi công tác nhiều → cần phê duyệt từ xa qua Telegram, xem báo cáo trên điện thoại             |

### 1.1. Phòng ban & Phân bổ người dùng

| Phòng ban          | Mã  | Số user (giai đoạn 1) | Module ERPNext chính          |
| ------------------ | --- | --------------------- | ----------------------------- |
| Ban Giám đốc       | BGD | 1–2                   | Dashboard, Phê duyệt, Báo cáo |
| Kinh doanh (Sales) | KD  | 2–3                   | Bán hàng, CRM                 |
| Kế toán            | KT  | 2–3                   | Kế toán, Hóa đơn điện tử      |
| Kho / Vật tư       | KHO | 2–3                   | Kho, Mua hàng, Barcode        |
| Sản xuất           | SX  | 2–3                   | Sản xuất, Lệnh SX             |
| Giao hàng          | GH  | 1–2                   | Xuất kho, Giao hàng           |

---

## 2. Phạm vi dự án & Mục tiêu

### 2.1. Mục tiêu tổng thể

1. **Thay thế hoàn toàn** MISA + Vacom + sổ tay/Zalo bằng một hệ thống ERPNext duy nhất
2. **Truy xuất nguồn gốc 2 chiều** bằng barcode/serial: từ NVL → thành phẩm và từ thành phẩm → NVL
3. **Quản lý sản xuất linh hoạt**: hỗ trợ cả sản xuất theo BOM lẫn sản xuất linh hoạt (xả cuộn trước, quyết định sản phẩm sau)
4. **Tính giá chính xác**: Báo giá theo barem thép, xuất hóa đơn theo cân thực tế
5. **Cảnh báo tự động**: thông báo Telegram khi có bất thường về tỷ lệ nhập/xuất, tồn kho thấp, chờ phê duyệt
6. **Kế toán tích hợp**: kế toán nội bộ + xuất hóa đơn điện tử (hóa đơn đỏ) trực tiếp từ ERP
7. **Giao diện Việt hóa** hoàn toàn, đặc thù ngành thép

### 2.2. Phạm vi module

| Module                   | Trong phạm vi    | Ghi chú                                       |
| ------------------------ | ---------------- | --------------------------------------------- |
| Mua hàng (Buying)        | ✅               | Bao gồm đặt cọc, claim NCC                    |
| Bán hàng (Selling)       | ✅               | Barem thép, cân thực tế                       |
| Kho & Barcode (Stock)    | ✅               | Serial/Batch, truy xuất 2 chiều               |
| Sản xuất (Manufacturing) | ✅               | BOM + sản xuất linh hoạt                      |
| Kế toán (Accounts)       | ✅               | Thông tư 99, thay MISA + Vacom                |
| Hóa đơn điện tử          | ✅               | Tích hợp Mắt Bão (có sẵn app einvoice)        |
| CRM                      | ✅               | Quản lý khách hàng, cơ hội                    |
| Dashboard & Báo cáo      | ✅               | Báo cáo giám đốc, sản xuất, kho               |
| Telegram Bot             | ✅               | Phê duyệt, cảnh báo, tổng kết ngày            |
| Nhân sự (HR)             | ⏳ Giai đoạn sau | Chấm công, lương — triển khai sau khi ổn định |
| Website                  | ❌               | Không trong phạm vi                           |

---

## 3. Danh mục sản phẩm & Nguyên vật liệu

### 3.1. Nhóm sản phẩm (Item Groups)

```
Tất cả nhóm hàng
├── Nguyên Vật Liệu (NVL)
│   ├── Cuộn tôn mạ kẽm (GI Coils)
│   ├── Cuộn tôn mạ màu (PPGI/PPGL Coils)
│   ├── Cuộn thép cán nóng (HRC)
│   ├── Cuộn thép cán nguội (CRC)
│   └── Phụ kiện mua ngoài (bu lông, tán, nương, chóp mái...)
├── Bán Thành Phẩm (BTP)
│   ├── Thanh cắt dọc (Slit Strips)
│   └── Tấm cắt (Cut-to-length Sheets)
├── Thành Phẩm (TP)
│   ├── Sàn Deck (nhiều profile theo yêu cầu KH)
│   ├── Xà Gồ C (nhiều specs: C200, C250, C300, C450...)
│   ├── Xà Gồ Z (nhiều specs)
│   ├── Tôn Lợp / Tôn Sóng (Roofing Sheets)
│   ├── Thép Hộp mạ kẽm (sản xuất hoặc mua về)
│   ├── Thép Tấm (vừa là TP bán, vừa là BTP nội bộ)
│   ├── Kẻ Bó Sàn Deck (phụ kiện, SX hoặc mua)
│   ├── Chóp Mái (SX hoặc mua về bán)
│   └── Phụ kiện thành phẩm khác (nương, ma kèm...)
└── Phế Liệu (PL)
    ├── Biên cắt (Edge Trim)
    └── Đầu thừa (End Cuts)
```

**Đặc điểm quan trọng:**

- Nhiều sản phẩm có tính **kép**: vừa là thành phẩm để bán, vừa là bán thành phẩm nội bộ (thép tấm, thanh cắt dọc)
- Nhiều sản phẩm vừa **sản xuất** vừa **mua về** bán lại (thép hộp, kẻ bó, chóp mái, phụ kiện)
- Sàn deck và xà gồ có **nhiều kích thước/profile** khác nhau tùy yêu cầu khách hàng, không cố định
- Phế liệu cũng được quản lý bằng serial/lô và **bán cho đại lý phế liệu**

### 3.2. Thuộc tính sản phẩm (Item Attributes)

Tất cả các thuộc tính sau **đều cần track** trong hệ thống:

| Thuộc tính            | Áp dụng cho  | Ví dụ                                |
| --------------------- | ------------ | ------------------------------------ |
| Mã sản phẩm           | Tất cả       | NVL-GI-050-1219, TP-DECK-75-100      |
| Độ dày (mm)           | NVL, TP      | 0.45, 0.5, 0.8, 1.0, 1.15, 2.0       |
| Khổ rộng (mm)         | NVL, BTP     | 1000, 1212, 1219, 1250               |
| Chiều dài (mm)        | TP           | 6000, 8000, 11500                    |
| Mác thép              | NVL          | SPHC, G300, SS400                    |
| Độ mạ / Lớp phủ       | NVL, TP      | Z08, Z12, RAL5015                    |
| Tiêu chuẩn            | NVL          | AS 1397, JIS G3302                   |
| Profile               | Sàn Deck     | PM50909, PM61009, PM76010            |
| Tiết diện             | Xà gồ        | C200×50×20, C450×50×20, Z200×50×20   |
| Trọng lượng tịnh (kg) | NVL (cuộn)   | 4334, 5600                           |
| Trọng lượng tổng (kg) | NVL (cuộn)   | 4340, 5610                           |
| Nhà sản xuất          | NVL          | Hòa Phát Dung Quất, Hòa Phát Phố Nối |
| Số cuộn NCC           | NVL          | 39M22401260871                       |
| Barem tỉ trọng        | Theo nhóm SP | Do nhà sản xuất cung cấp             |
| Màu sắc               | Tôn mạ màu   | Xanh, Đỏ, Trắng...                   |
| Xử lý bề mặt          | NVL          | Passivated, Oiled                    |

### 3.3. Quy tắc mã sản phẩm

| Nhóm            | Format                             | Ví dụ                    |
| --------------- | ---------------------------------- | ------------------------ |
| NVL - Cuộn GI   | `NVL-GI-{dày}-{rộng}`              | NVL-GI-115-1212          |
| NVL - Cuộn PPGI | `NVL-PPGI-{dày}-{màu}`             | NVL-PPGI-045-RAL5015     |
| NVL - Cuộn HRC  | `NVL-HRC-{dày}-{rộng}`             | NVL-HRC-200-1250         |
| NVL - Cuộn CRC  | `NVL-CRC-{dày}-{rộng}`             | NVL-CRC-080-1000         |
| BTP - Strip     | `BTP-STRIP-{dày}-{rộng}`           | BTP-STRIP-050-200        |
| BTP - Tấm cắt   | `BTP-TAM-{dày}-{rộng}`             | BTP-TAM-115-245          |
| TP - Sàn Deck   | `TP-DECK-{profile}-{dày}`          | TP-DECK-PM760-100        |
| TP - Xà gồ C    | `TP-XG-C{cao}x{rộng}x{viền}-{dày}` | TP-XG-C450x50x20-20      |
| TP - Xà gồ Z    | `TP-XG-Z{cao}x{rộng}x{viền}-{dày}` | TP-XG-Z200x50x20-20      |
| TP - Tôn lợp    | `TP-TON-{sóng}-{dày}-{màu}`        | TP-TON-5S-045-XANH       |
| TP - Thép hộp   | `TP-HOP-{cao}x{rộng}-{dày}`        | TP-HOP-40x80-15          |
| TP - Thép tấm   | `TP-TAM-{dày}-{rộng}`              | TP-TAM-115-1212          |
| TP - Kẻ bó      | `TP-KEBO-{dày}-{rộng}`             | TP-KEBO-095-345          |
| TP - Chóp mái   | `TP-CHOP-{loại}`                   | TP-CHOP-GOI              |
| PL - Phế liệu   | `PL-{loại}`                        | PL-BIEN-CAT, PL-DAU-THUA |
| PK - Phụ kiện   | `PK-{loại}`                        | PK-BULONG-M12, PK-NUONG  |

### 3.4. Cấu trúc kho

```
Công ty CP Thép Đức An - DA
├── DA-NVL - DA          # Kho Nguyên Vật Liệu (cuộn tôn, thép cuộn)
├── DA-BTP - DA          # Kho Bán Thành Phẩm (strip, tấm cắt)
├── DA-TP - DA           # Kho Thành Phẩm (deck, xà gồ, tôn, thép hộp)
├── DA-PL - DA           # Kho Phế Liệu (biên cắt, đầu thừa)
├── DA-PK - DA           # Kho Phụ Kiện (bu lông, nương, chóp mái mua ngoài)
└── DA-WIP - DA          # Khu vực sản xuất (Work-in-Progress)
```

---

## 4. Hệ thống kho & Barcode truy xuất nguồn gốc

### 4.1. Nguyên tắc quản lý

**Toàn bộ vật tư trong nhà máy đều được quản lý bằng barcode theo số serial và lô (batch):**

| Loại hàng                   | Phương thức quản lý | Đơn vị serial              | Ví dụ                     |
| --------------------------- | ------------------- | -------------------------- | ------------------------- |
| Cuộn NVL                    | Serial Number       | Per cuộn                   | SN: DA-NVL-20260325-001   |
| Bán thành phẩm (strip, tấm) | Serial hoặc Batch   | Per cuộn strip hoặc lô tấm | SN: DA-BTP-20260325-001   |
| Thành phẩm (xà gồ, deck)    | Serial Number       | Per thanh / per tấm        | SN: DA-TP-20260325-001    |
| Thành phẩm (tôn, thép tấm)  | Serial hoặc Batch   | Per tấm hoặc lô            | SN: DA-TP-20260325-050    |
| Phế liệu                    | Batch (Lô)          | Per ca/ngày/cuộn gốc       | Batch: DA-PL-20260325-CA1 |
| Phụ kiện mua ngoài          | Batch (Lô)          | Per đợt nhập               | Batch: DA-PK-20260325-001 |

**Nhà máy sẽ in nhãn barcode** để dán lên sản phẩm/vật tư (có trường hợp không dán nhưng vẫn lưu trong hệ thống).

### 4.2. Truy xuất nguồn gốc 2 chiều

Đây là **yêu cầu trọng tâm** của Giám đốc:

#### Chiều xuôi: NVL → Thành phẩm

> _"Cuộn NVL serial này đã sản xuất ra được bao nhiêu sản phẩm gì, các sản phẩm đó đang ở đâu (tồn kho / đã bán / đang giao), phế liệu bao nhiêu kg?"_

```
Cuộn NVL: DA-NVL-20260325-001 (NVL-HRC-200-1250, 4334 kg, Hòa Phát Dung Quất)
├── Lệnh SX: WO-2026-00036
│   ├── TP: 22 thanh Xà Gồ C450×50×20 (serial DA-TP-001 → DA-TP-022)
│   │   ├── 15 thanh → Đã giao KH: Cty Thành Đạt (DN-2026-00045)
│   │   ├── 5 thanh → Tồn kho DA-TP
│   │   └── 2 thanh → Đang giao (DN-2026-00048, chưa xác nhận)
│   └── PL: 85 kg biên cắt (Batch DA-PL-20260325-CA1)
│       └── Đã bán: KH Phế Liệu Minh Phát (SI-2026-00120)
└── Tồn cuộn: 500 kg còn lại → Lưu kho DA-NVL, chờ lệnh SX tiếp
```

#### Chiều ngược: Thành phẩm → NVL

> _"Đơn hàng giao cho khách đã lấy nguyên liệu từ những cuộn serial nào?"_

```
Đơn giao hàng: DN-2026-00045 (KH: Cty Thành Đạt)
├── 15 thanh Xà Gồ C450 (serial DA-TP-001 → DA-TP-015)
│   └── Lệnh SX: WO-2026-00036
│       └── Cuộn NVL: DA-NVL-20260325-001 (NVL-HRC-200-1250, Hòa Phát Dung Quất, Lot J3260100023)
└── 90 tờ Sàn Deck PM760 (serial DA-TP-100 → DA-TP-189)
    └── Lệnh SX: WO-2026-00035
        ├── Cuộn NVL: DA-NVL-20260320-005 (NVL-GI-095-1000, 5200 kg)
        └── Cuộn NVL: DA-NVL-20260322-002 (NVL-GI-095-1000, 5100 kg) ← nối cuộn
```

### 4.3. Thiết bị barcode cần trang bị

| Thiết bị                                 | Số lượng đề xuất | Vị trí                                   |
| ---------------------------------------- | ---------------- | ---------------------------------------- |
| Máy in nhãn barcode công nghiệp          | 2                | Kho NVL (1), Khu đóng gói (1)            |
| Máy quét barcode cầm tay (kết nối Wi-Fi) | 4–6              | Kho NVL, xưởng SX, kho TP, khu giao hàng |
| Máy tính bảng (tablet) cho công nhân     | 2–3              | Xưởng SX, khu đóng gói                   |

> ⚠ **XÁC NHẬN:** Đức An cần trang bị thiết bị barcode mới. ERP sẽ cung cấp chức năng tạo mã, in nhãn, quét mã. Đề xuất cụ thể thiết bị sẽ được cung cấp riêng.

### 4.4. Luồng barcode trong quy trình

```
1. NHẬP KHO NVL
   Cuộn tôn đến → Tạo Serial Number trên ERP → In nhãn barcode → Dán lên cuộn → Nhập kho DA-NVL

2. XẢ CUỘN → SẢN XUẤT
   Quét barcode cuộn NVL → Tạo Stock Entry (chuyển NVL → WIP) → Sản xuất
   → Mỗi thành phẩm ra → Tạo Serial Number → In nhãn → Nhập kho DA-TP
   → Phế liệu → Tạo Batch → Nhập kho DA-PL

3. XUẤT KHO BÁN
   Quét barcode thành phẩm → Tạo Delivery Note → Liên kết Serial → Cân thực tế → Giao hàng

4. BÁN PHẾ LIỆU
   Quét barcode lô phế liệu → Cân → Tạo Sales Invoice → Giao
```

---

## 5. Quy trình kinh doanh

### 5.1. Quy trình Mua hàng (Buying Flow)

Quy trình mua hàng thực tế (xác nhận từ bảng trắng văn phòng Đức An):

```
① Yêu cầu đặt hàng (NV Sales / Kho đề xuất)
    │
    ▼
② Phê duyệt (Giám đốc duyệt 100% đơn mua NVL)
    │
    ▼
③ Hợp đồng / Đơn mua (Purchase Order)
    │    Ghi rõ: Nguyên tắc mua bán, điều khoản
    │
    ▼
④ Đặt cọc (0% / X% / 100%)
    │    → Tạo Payment Entry (loại: Advance Payment)
    │    → Track trên công nợ NCC
    │
    ▼
⑤ Nhập kho + QC
    │    → Purchase Receipt
    │    → Bắt buộc tạo mã barcode (Serial Number)
    │    → Kiểm tra chất lượng: đúng mác thép, đúng quy cách, bề mặt
    │    → Nếu lỗi: Trả lại NCC / Đổi hàng / Claim bồi thường
    │
    ▼
⑥ Thanh toán & Quản lý công nợ
     → Payment Entry (trừ đặt cọc)
     → Đối chiếu công nợ theo đơn hàng và theo NCC
```

**Đặc điểm quan trọng:**

- **Đặt cọc (Advance Payment)**: Cần track trên ERP để theo dõi công nợ chính xác. Hỗ trợ đặt cọc linh hoạt: 0%, tỷ lệ %, hoặc 100%.
- **QC khi nhập kho**: Kiểm tra chất lượng ngay khi nhận hàng. Nếu phát hiện lỗi → tạo đơn claim NCC (có thể phát sinh trong/sau sản xuất khi phát hiện NVL lỗi).
- **Claim NCC**: Tạo Debit Note hoặc Purchase Return khi NVL lỗi. Ghi nhận lịch sử claim theo NCC.

### 5.2. Quy trình Bán hàng — Sản xuất theo đơn (MTO)

```
[Yêu cầu KH / Bản vẽ công trình]
    │
    ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ Cơ hội       │────▶│  Báo giá     │────▶│ Đơn hàng     │
│ (Opportunity)│     │ (Quotation)  │     │ (Sales Order) │
└──────────────┘     └──────────────┘     └──────┬────────┘
                      Tính theo BAREM              │ GĐ phê duyệt (Telegram)
                      (dày×rộng×dài×barem)         │
                    ┌──────────────────────────────┤
                    ▼                              ▼
            ┌──────────────┐           ┌─────────────────┐
            │ Lệnh SX      │           │ Yêu cầu vật tư  │ (nếu thiếu NVL)
            │ (Work Order) │           │ → Đơn mua hàng  │
            └──────┬───────┘           └─────────────────┘
                   │
                   ▼
            ┌──────────────┐
            │  Công đoạn   │ (Job Card per Operation)
            │  (Job Card)  │
            └──────┬───────┘
                   │
                   ▼
            ┌──────────────────────┐
            │ Phiếu kho            │
            │ (Stock Entry:        │
            │  Manufacture)        │
            │ NVL tiêu hao → TP   │
            └──────┬───────────────┘
                   │
                   ▼
            ┌──────────────┐     ┌────────────────┐     ┌───────────────┐
            │ Phiếu giao   │────▶│ Hóa đơn bán   │────▶│ Thu tiền      │
            │ (Delivery    │     │ (Sales Invoice)│     │ (Payment      │
            │  Note + CÂN) │     │ Theo CÂN THỰC │     │  Entry)       │
            └──────────────┘     └────────────────┘     └───────────────┘
```

### 5.3. Quy trình Bán hàng — Bán từ tồn kho (MTS)

```
[Kế hoạch SX / Reorder Level]
    │
    ▼
┌────────────────────────┐
│ Lệnh SX (Work Order)  │  ← không gắn Sales Order
└──────────┬─────────────┘
           ▼
┌──────────────────────┐
│ Sản xuất → Nhập kho  │  → DA-TP
└──────────────────────┘

[Khi có đơn hàng]
    │
    ▼
┌──────────────┐     ┌──────────────┐     ┌────────────────┐
│ Đơn hàng     │────▶│ Phiếu giao   │────▶│ Hóa đơn bán   │
│ (Sales Order)│     │ (DN + CÂN)   │     │ (theo cân thực)│
└──────────────┘     └──────────────┘     └────────────────┘
```

### 5.4. Các loại phiếu kho (Stock Entry)

| Mục đích                    | Loại phiếu                        | Kho nguồn         | Kho đích          |
| --------------------------- | --------------------------------- | ----------------- | ----------------- |
| Nhập NVL từ NCC             | Material Receipt                  | —                 | DA-NVL            |
| Chuyển NVL vào SX           | Material Transfer for Manufacture | DA-NVL            | DA-WIP            |
| Nhập thành phẩm từ SX       | Manufacture                       | (tiêu hao DA-WIP) | DA-TP hoặc DA-BTP |
| Chuyển kho nội bộ           | Material Transfer                 | Any               | Any               |
| Nhập phế liệu               | Material Transfer                 | DA-WIP            | DA-PL             |
| BTP thành NVL (tái sử dụng) | Material Transfer                 | DA-BTP            | DA-WIP            |
| Điều chỉnh tồn kho          | Stock Reconciliation              | —                 | —                 |

---

## 6. Sản xuất & Định mức

### 6.1. Các công đoạn sản xuất

```
┌─────────────┐   ┌──────────────┐   ┌────────────────┐   ┌─────────────┐   ┌──────────┐   ┌──────────┐
│ 1. Xả cuộn  │──▶│ 2. Cắt dọc   │──▶│ 3. Cán định    │──▶│ 4. Cắt theo │──▶│ 5. Đột   │──▶│ 6. Đóng  │
│  (Uncoil)   │   │  (Slitting)  │   │    hình        │   │  chiều dài  │   │  lỗ/Dập  │   │  gói     │
│             │   │              │   │ (Roll Forming) │   │ (Cut-to-len)│   │ (Punch)  │   │ (Pack)   │
└─────────────┘   └──────────────┘   └────────────────┘   └─────────────┘   └──────────┘   └──────────┘
  Máy xả cuộn      Máy cắt dọc       Máy cán (DECK/      Flying Shear      Máy đột lỗ   Thủ công/
  + Cầu trục        (Slitter)         PURLIN/TÔN/HỘP)     (tích hợp)        / Máy dập    Bán tự động
```

> Không phải sản phẩm nào cũng qua tất cả công đoạn — xem bảng Routing bên dưới.

### 6.2. Máy móc (Workstations)

| Mã                 | Tên máy               | Sản phẩm chính | Ghi chú                     |
| ------------------ | --------------------- | -------------- | --------------------------- |
| WS-DECOILER        | Máy xả cuộn           | Tất cả         | Kết hợp cầu trục nâng cuộn  |
| WS-SLITTER         | Máy cắt dọc (Slitter) | Strip, Xà gồ   | Sinh phế liệu biên cắt      |
| WS-ROLLFORM-DECK   | Máy cán sàn deck      | Sàn deck       | Tích hợp flying shear       |
| WS-ROLLFORM-PURLIN | Máy cán xà gồ C/Z     | Xà gồ          | Tích hợp flying shear       |
| WS-ROLLFORM-TON    | Máy cán tôn lợp/sóng  | Tôn lợp        | Tích hợp flying shear       |
| WS-ROLLFORM-HOP    | Máy cán thép hộp      | Thép hộp       | Cần xác nhận chi tiết       |
| WS-PUNCH           | Máy đột lỗ / dập      | Xà gồ, Deck    | Đột lỗ bu lông, dập gân     |
| WS-PACKING         | Trạm đóng gói         | Tất cả TP      | Xếp chồng, bó dây, dán nhãn |

> ⚠ **XÁC NHẬN:** Chi phí giờ máy (hour_rate) cần Đức An cung cấp số liệu thực tế. Hiện dùng ước tính chuẩn ngành.

### 6.3. Quy trình SX theo sản phẩm (Routings)

| Routing      | Sản phẩm       | Các công đoạn                                                      |
| ------------ | -------------- | ------------------------------------------------------------------ |
| RT-DECK      | Sàn Deck       | Xả cuộn → Cán (WS-DECK) → Cắt → Đóng gói                           |
| RT-PURLIN    | Xà Gồ C/Z      | Xả cuộn → Cắt dọc → Cán (WS-PURLIN) → Cắt → Đột lỗ (\*) → Đóng gói |
| RT-TON       | Tôn lợp/sóng   | Xả cuộn → Cán (WS-TÔN) → Cắt → Đóng gói                            |
| RT-HOP       | Thép hộp       | Xả cuộn → Cắt dọc → Cán (WS-HỘP) → Cắt → Đóng gói                  |
| RT-SLIT-ONLY | BTP strip/tấm  | Xả cuộn → Cắt dọc                                                  |
| RT-CUT-ONLY  | Thép tấm cắt   | Xả cuộn → Cắt theo kích thước                                      |
| RT-KEBO      | Kẻ bó sàn deck | Xả cuộn → Cắt → Uốn → Đóng gói                                     |

(\*) Đột lỗ: Không phải đơn hàng nào cũng yêu cầu (lệnh SX #36 ghi "Không đột lỗ")

### 6.4. Sản xuất linh hoạt (Flexible Manufacturing)

**Vấn đề:** Quy trình SX thực tế của Đức An không phải lúc nào cũng tuân theo BOM cứng nhắc. Có hai kịch bản:

**Kịch bản A — Sản xuất theo BOM (tiêu chuẩn):**

> Đã có đơn hàng cụ thể → Tạo Work Order với BOM → Xả cuộn → Sản xuất → Nhập kho

**Kịch bản B — Sản xuất linh hoạt (xả trước, quyết định sau):**

> Xả cuộn tôn ra → Tùy tồn kho/đơn hàng → Quyết định cán thành deck, xà gồ, hay cắt tấm bán

**Giải pháp ERPNext:**

- Kịch bản A: Sử dụng Work Order + BOM tiêu chuẩn
- Kịch bản B: Sử dụng Stock Entry (Material Transfer) để chuyển NVL từ DA-NVL → DA-WIP. Sau đó khi quyết định sản phẩm, tạo Work Order từ WIP inventory. Liên kết serial NVL gốc được giữ nguyên để truy xuất.

**Trường hợp đặc biệt — 1 lệnh SX dùng nhiều cuộn:**

> Khi cuộn trước hết, nối cuộn mới → hệ thống cho phép ghi nhiều serial NVL đầu vào cho 1 Stock Entry.

### 6.5. BOM mẫu

#### BOM: Sàn Deck profile 75mm - 1.0mm (per 1 Mét)

| Thành phần                | Mã              | Số lượng | ĐVT | Ghi chú         |
| ------------------------- | --------------- | -------- | --- | --------------- |
| NVL: Cuộn GI 1.0mm×1000mm | NVL-GI-100-1000 | 12.5     | Kg  | Tính theo barem |
| Phế liệu: Biên cắt        | PL-BIEN-CAT     | 0.5      | Kg  | ~3.5% hao hụt   |

> ⚠ **XÁC NHẬN:** Định mức NVL (kg NVL per đơn vị TP) cần Đức An cung cấp số liệu thực tế cho từng loại sản phẩm. Hệ số hao hụt 3–5% là ước tính, cần xác nhận theo từng máy/sản phẩm.

---

## 7. Barem thép & Cân thực tế

### 7.1. Nguyên tắc

| Giai đoạn                        | Cách tính trọng lượng                     | Mục đích                         |
| -------------------------------- | ----------------------------------------- | -------------------------------- |
| **Báo giá** (Quotation)          | Tính theo **barem** (công thức lý thuyết) | Ước tính giá cho khách hàng      |
| **Sản xuất** (Work Order)        | Theo BOM định mức                         | Lập kế hoạch NVL                 |
| **Xuất hóa đơn** (Sales Invoice) | Theo **cân thực tế**                      | Tính tiền chính xác, ghi hóa đơn |

### 7.2. Công thức barem

```
Trọng lượng (kg) = Dài (m) × Rộng (m) × Dày (mm) × Barem tỉ trọng (kg/m²/mm)
```

**Barem tỉ trọng** do nhà sản xuất cung cấp, khác nhau theo loại thép:

| Loại thép             | Barem tỉ trọng (tham khảo) | Ghi chú           |
| --------------------- | -------------------------- | ----------------- |
| Thép carbon (HRC/CRC) | 7.85 kg/m²/mm              | Tiêu chuẩn        |
| Tôn mạ kẽm (GI)       | ~7.85 + lớp mạ             | Tùy độ mạ Z08/Z12 |
| Tôn mạ màu (PPGI)     | ~7.85 + lớp mạ + sơn       | Tùy loại          |

**Yêu cầu ERPNext:**

- Lưu barem theo nhóm sản phẩm / theo Item
- Giao diện nhập tham số barem **tiện dụng**, cho phép thiết lập nhanh theo nhóm
- Báo giá: Tự động tính trọng lượng từ kích thước + barem → ra đơn giá/kg → tổng tiền
- Hóa đơn: Nhập số cân thực tế → tính tiền theo số thực

### 7.3. Quy trình cân

Hiện tại:

- Cân khi **xuất kho bán** (thành phẩm và phế liệu)
- Cân chưa kết nối máy tính (nhập tay)
- **Tương lai**: kết nối cân điện tử trực tiếp với ERP

### 7.4. Quản lý chênh lệch barem vs thực tế

Hệ thống cần ghi nhận và so sánh:

- **Trọng lượng barem** (tính toán lý thuyết từ kích thước)
- **Trọng lượng cân thực tế** (khi xuất kho)
- **Chênh lệch %** = (Thực tế - Barem) / Barem × 100

→ Dữ liệu này phục vụ cho cảnh báo tỷ lệ (#20) và báo cáo hao hụt.

---

## 8. Kế toán tích hợp & Hóa đơn điện tử

### 8.1. Phạm vi kế toán

ERPNext sẽ **thay thế hoàn toàn** MISA và Vacom:

| Chức năng                     | Phần mềm cũ   | ERPNext                                           |
| ----------------------------- | ------------- | ------------------------------------------------- |
| Xuất hóa đơn VAT (hóa đơn đỏ) | MISA          | Sales Invoice → Hóa đơn điện tử qua Mắt Bão       |
| Kế toán nội bộ                | Vacom         | Accounts module (sổ cái, công nợ, ngân hàng)      |
| Báo cáo tài chính             | Vacom/MISA    | Financial Statements, Accounts Receivable/Payable |
| Đối chiếu ngân hàng           | Thủ công      | Bank Reconciliation                               |
| Quản lý công nợ               | Thủ công/Zalo | Accounts Receivable/Payable + Dashboard           |

### 8.2. Hệ thống tài khoản

- Áp dụng theo **Thông tư 99** (mới nhất)
- Hệ thống tài khoản chi tiết sẽ được thiết lập sau khi Đức An cung cấp bảng tài khoản hiện tại từ Vacom/MISA

> ⚠ **XÁC NHẬN:** Cần Đức An export bảng hệ thống tài khoản từ Vacom hoặc MISA để mapping sang ERPNext.

### 8.3. Hóa đơn điện tử — Tích hợp Mắt Bão

Sử dụng app `einvoice` đã có sẵn trong hệ thống:

| Hạng mục          | Chi tiết                                    |
| ----------------- | ------------------------------------------- |
| Nhà cung cấp HĐĐT | **Mắt Bão** (đã tích hợp sẵn)               |
| Loại hóa đơn      | Hóa đơn GTGT (hóa đơn đỏ)                   |
| Trigger           | Từ Sales Invoice đã submit → Phát hành HĐĐT |
| Lưu trữ           | Lưu trên ERP + portal Mắt Bão               |

### 8.4. Quản lý đặt cọc & Công nợ

```
Đặt cọc mua NVL:
  Purchase Order → Payment Entry (Advance) → Trừ vào Purchase Invoice khi thanh toán cuối

Công nợ khách hàng:
  Sales Invoice → Theo dõi outstanding_amount → Aging report (0-30, 30-60, 60-90, >90 ngày)

Công nợ NCC:
  Purchase Invoice → Payment Entry → Đối chiếu theo PO
```

### 8.5. Dữ liệu cần migrate

| Dữ liệu                | Nguồn            | Ưu tiên |
| ---------------------- | ---------------- | ------- |
| Danh sách khách hàng   | MISA/Vacom/Excel | Cao     |
| Danh sách NCC          | MISA/Vacom/Excel | Cao     |
| Số dư đầu kỳ (công nợ) | Vacom            | Cao     |
| Tồn kho mở             | Kiểm kê thực tế  | Cao     |
| Hệ thống tài khoản     | Vacom            | Cao     |
| Lịch sử giao dịch      | Không migrate    | —       |

> ⚠ **XÁC NHẬN:** Đức An cần chuẩn bị file Excel danh sách KH, NCC, tồn kho mở và số dư công nợ đầu kỳ.

---

## 9. Phê duyệt & Cảnh báo Telegram

### 9.1. Workflow phê duyệt

#### Đơn hàng bán (Sales Order)

```
Draft → [NV KD gửi duyệt] → Chờ duyệt → [GĐ duyệt/từ chối qua Telegram] → Đã duyệt / Từ chối
```

#### Đơn mua hàng (Purchase Order)

```
Draft → [Kho gửi duyệt] → Chờ duyệt → [GĐ duyệt 100%] → Đã duyệt
```

> GĐ duyệt 100% đơn mua NVL (theo yêu cầu Đức An)

#### Thanh toán (Payment Entry)

```
Draft → [Kế toán gửi duyệt] → Chờ duyệt → [GĐ duyệt] → Đã duyệt
```

> ⚠ **XÁC NHẬN:** Ngưỡng phê duyệt cụ thể (VD: PO > 100M cần GĐ, ≤ 100M trưởng kho duyệt được) — cần Đức An xác nhận.

### 9.2. Cảnh báo Telegram

| Sự kiện                             | Người nhận    | Mức độ | Nội dung                                 |
| ----------------------------------- | ------------- | ------ | ---------------------------------------- |
| Đơn hàng chờ duyệt                  | GĐ            | 🔴 Cao | KH, giá trị, công trình, link duyệt      |
| Đơn mua chờ duyệt                   | GĐ            | 🔴 Cao | NCC, giá trị, link duyệt                 |
| Thanh toán chờ duyệt                | GĐ            | 🔴 Cao | Bên nhận, số tiền, link duyệt            |
| SX hoàn thành                       | GĐ, Trưởng SX | 🟡 TB  | Sản phẩm, số lượng, WO                   |
| Giao hàng xong                      | GĐ            | 🟡 TB  | KH, công trình, DN                       |
| NVL sắp hết (dưới reorder level)    | GĐ, Kho       | 🔴 Cao | Tên NVL, tồn hiện tại, mức tối thiểu     |
| **Chênh lệch nhập/xuất bất thường** | GĐ            | 🔴 Cao | Xem mục 9.3                              |
| Tổng kết ngày                       | GĐ            | 🟡 TB  | Doanh thu, sản lượng, công nợ, chờ duyệt |

### 9.3. Cảnh báo tỷ lệ nhập/xuất bất thường

Theo yêu cầu Giám đốc — cảnh báo khi phát hiện bất thường:

| Loại cảnh báo                   | Điều kiện                                   | Ví dụ                             |
| ------------------------------- | ------------------------------------------- | --------------------------------- |
| Nhập kho vượt PO                | Số lượng nhập > PO × (1 + tỷ lệ cho phép %) | PO: 10 tấn, nhập 11 tấn, vượt 10% |
| Xuất kho vượt SO                | Số lượng giao > SO × (1 + tỷ lệ cho phép %) | SO: 100 thanh, giao 115 thanh     |
| Hao hụt SX vượt BOM             | NVL tiêu hao > BOM × (1 + tỷ lệ cho phép %) | BOM: 12.5 kg/m, thực tế: 15 kg/m  |
| Chênh lệch cân barem vs thực tế | Abs(thực tế - barem) > tỷ lệ cho phép %     | Barem: 500 kg, thực tế: 540 kg    |

> ⚠ **XÁC NHẬN:** Tỷ lệ % cho phép cho từng loại cảnh báo cần Đức An xác nhận (ước tính: 5% cho nhập/xuất, 3-5% cho hao hụt SX).

---

## 10. Báo cáo & Dashboard

### 10.1. Dashboard Giám đốc

Thiết kế tối ưu cho xem trên **điện thoại di động**:

**Số liệu nhanh (Number Cards):**

- Doanh thu hôm nay / tháng này
- Sản lượng SX hôm nay (kg)
- Đơn hàng chờ duyệt
- Công nợ phải thu
- PO chờ duyệt

**Biểu đồ:**

- Doanh thu 30 ngày (Line chart)
- Top 5 khách hàng tháng này (Bar chart)
- Sản lượng theo dòng sản phẩm (Donut chart)

**Lối tắt:**

- Phê duyệt đơn hàng
- Phê duyệt mua hàng
- Lệnh SX đang chạy

### 10.2. Báo cáo đặc thù

| Báo cáo                                       | Tần suất     | Mô tả                                                     |
| --------------------------------------------- | ------------ | --------------------------------------------------------- |
| **Truy xuất NVL → TP** (Forward traceability) | Theo yêu cầu | Từ serial cuộn NVL → liệt kê tất cả TP, BTP, PL đã tạo ra |
| **Truy xuất TP → NVL** (Reverse traceability) | Theo yêu cầu | Từ đơn giao hàng → liệt kê serial NVL đã sử dụng          |
| Hệ số hao hụt thực tế                         | Hàng tuần    | So sánh NVL tiêu hao thực tế vs BOM định mức theo WO      |
| Lãi gộp theo công trình                       | Theo dự án   | Doanh thu - (NVL + SX + Vận chuyển) per Project           |
| Báo cáo SX hàng ngày                          | Hàng ngày    | Sản lượng theo ca, máy, sản phẩm, người vận hành          |
| Tồn kho NVL theo serial                       | Real-time    | Danh sách cuộn tồn kho, chi tiết thuộc tính               |
| Công nợ phải thu aging                        | Hàng tuần    | Phân loại theo 0-30, 30-60, 60-90, >90 ngày               |
| Doanh thu theo nhân viên KD                   | Hàng tháng   | Sales Analytics by Sales Person                           |
| Chênh lệch barem vs thực tế                   | Hàng tuần    | So sánh trọng lượng tính toán vs cân thực tế              |
| Báo cáo claim NCC                             | Theo yêu cầu | Lịch sử claim, tỷ lệ lỗi theo NCC                         |

### 10.3. Báo cáo sản xuất hàng ngày

Giữ format tương tự mẫu giấy hiện tại của Đức An, nhưng số liệu lấy tự động từ Job Card:

| Cột             | Nguồn dữ liệu                          |
| --------------- | -------------------------------------- |
| Ca sản xuất     | Job Card → shift                       |
| Đơn vị sản xuất | Job Card → workstation                 |
| Tên sản phẩm    | Work Order → production_item           |
| Quy cách        | Item → attributes (dày, rộng, profile) |
| Chiều dài       | Custom field trên Job Card             |
| Mặt hàng loại   | Item Group                             |
| Số lượng TP     | Job Card → total_completed_qty         |
| Phế phẩm        | Stock Entry → scrap items              |
| Trọng lượng     | Cân thực tế hoặc tính barem            |
| Người vận hành  | Job Card → employee                    |

---

## 11. Phân quyền & Bảo mật

### 11.1. Vai trò (Role Profiles)

| Vai trò          | Roles ERPNext                                                                   |
| ---------------- | ------------------------------------------------------------------------------- |
| GĐ - Giám đốc    | Director, Sales Manager, Stock Manager, Manufacturing Manager, Accounts Manager |
| KD - Kinh doanh  | Sales User, Sales Manager                                                       |
| KT - Kế toán     | Accounts User, Accounts Manager                                                 |
| KHO - Kho vật tư | Stock User, Stock Manager, Purchase User                                        |
| SX - Sản xuất    | Manufacturing User, Manufacturing Manager                                       |
| GH - Giao hàng   | Stock User                                                                      |
| CN - Công nhân   | Manufacturing User (chỉ Job Card)                                               |

### 11.2. Ma trận phân quyền

| Chứng từ         | GĐ      | KD   | KT   | KHO  | SX   | GH   | CN             |
| ---------------- | ------- | ---- | ---- | ---- | ---- | ---- | -------------- |
| Sales Order      | R/Duyệt | CRUD | R    | R    | R    | R    | —              |
| Quotation        | R       | CRUD | —    | —    | —    | —    | —              |
| Purchase Order   | R/Duyệt | —    | R    | CRUD | R    | —    | —              |
| Purchase Receipt | R       | —    | R    | CRUD | —    | —    | —              |
| Sales Invoice    | R       | R    | CRUD | —    | —    | —    | —              |
| Purchase Invoice | R       | —    | CRUD | R    | —    | —    | —              |
| Payment Entry    | R/Duyệt | —    | CRUD | —    | —    | —    | —              |
| Work Order       | R       | R    | —    | R    | CRUD | —    | R              |
| Job Card         | R       | —    | —    | —    | CRUD | —    | R/W (của mình) |
| BOM              | R       | R    | —    | R    | CRUD | —    | R              |
| Stock Entry      | R       | —    | —    | CRUD | CRU  | —    | —              |
| Delivery Note    | R       | R    | R    | CRUD | —    | CRUD | —              |
| Item             | R       | R    | R    | CRUD | R    | —    | —              |

C=Tạo, R=Xem, U=Sửa, D=Xóa

---

## 12. Giao diện Việt hóa & Đặc thù ngành

### 12.1. Nguyên tắc giao diện

- **100% Việt hóa**: Tất cả label, menu, nút bấm, thông báo, báo cáo đều bằng tiếng Việt
- **Đặc thù ngành thép**: Dùng thuật ngữ ngành (cuộn tôn, xả cuộn, cán, đột lỗ, barem, mác thép...) thay vì thuật ngữ ERP chung chung
- **Tối ưu mobile**: Dashboard và các form phê duyệt phải dùng tốt trên điện thoại
- **Đơn giản**: Ẩn các field/module không dùng, chỉ hiện những gì phòng ban cần

### 12.2. Việt hóa các thuật ngữ chính

| Thuật ngữ ERPNext | Tiếng Việt ngành thép |
| ----------------- | --------------------- |
| Item              | Vật tư / Sản phẩm     |
| Item Group        | Nhóm hàng             |
| Warehouse         | Kho                   |
| Sales Order       | Đơn hàng bán          |
| Purchase Order    | Đơn mua hàng          |
| Quotation         | Báo giá               |
| Work Order        | Lệnh sản xuất         |
| Job Card          | Phiếu công đoạn       |
| BOM               | Định mức nguyên liệu  |
| Stock Entry       | Phiếu kho             |
| Delivery Note     | Phiếu giao hàng       |
| Sales Invoice     | Hóa đơn bán hàng      |
| Purchase Invoice  | Hóa đơn mua hàng      |
| Payment Entry     | Phiếu thu/chi         |
| Material Request  | Yêu cầu vật tư        |
| Serial Number     | Số seri               |
| Batch             | Lô hàng               |
| Routing           | Quy trình SX          |
| Workstation       | Máy / Trạm SX         |
| Operation         | Công đoạn             |

### 12.3. Workspace (Giao diện sidebar)

| Sidebar   | Workspace          | Phòng ban   | Icon          |
| --------- | ------------------ | ----------- | ------------- |
| Tổng quan | Dashboard Giám đốc | GĐ          | chart-pie     |
| Bán hàng  | Kinh doanh         | KD, GĐ      | shopping-cart |
| Sản xuất  | Sản xuất           | SX, KHO, GĐ | tool          |
| Kho hàng  | Kho vật tư         | KHO, GĐ     | package       |
| Giao hàng | Giao hàng          | GH, KHO, GĐ | truck         |
| Mua hàng  | Mua hàng           | KHO, KT, GĐ | file-text     |
| Kế toán   | Kế toán            | KT, GĐ      | credit-card   |
| Cài đặt   | Cài đặt hệ thống   | Admin       | settings      |

---

## 13. Lộ trình triển khai

### 13.1. Kế hoạch theo giai đoạn (4 tuần)

> **Tổng thời gian: 4 tuần.** Tiến độ nhanh, nhiều công việc chạy song song.

| Giai đoạn                        | Tuần | Trọng tâm                                              | Kết quả                                                                |
| -------------------------------- | ---- | ------------------------------------------------------ | ---------------------------------------------------------------------- |
| **GĐ 1: Customize ERP**          | T1   | Phát triển app custom, giao diện xưởng, barcode, barem | App `duc_an_custom` hoàn chỉnh, giao diện SX cho công nhân, Việt hóa   |
| **GĐ 2: Chuẩn hóa & Cài đặt**    | T2   | Phân tích & chuẩn hóa dữ liệu master, cài đặt hệ thống | Company, Kho, Nhóm hàng, Workstation, BOM, Routing, Workflow, Telegram |
| **GĐ 3: Import dữ liệu**         | T3   | Import master data, tích hợp HĐĐT, kiểm thử end-to-end | Item Master, NCC, KH, tồn kho mở, số dư đầu kỳ, Mắt Bão                |
| **GĐ 4: Vận hành thử & Đào tạo** | T4   | Triển khai tại hiện trường, đào tạo, go-live           | Cài barcode tại xưởng, đào tạo từng phòng ban, chạy thử, go-live       |

### 13.2. Chi tiết từng tuần

**Tuần 1 — Customize ERP (song song):**

```
Nhóm A (Backend):
  • Tạo app duc_an_custom (scaffold)
  • DocType: Steel Barem, Telegram Settings, Material Claim
  • API: barem tính trọng lượng, truy xuất 2 chiều, Telegram
  • Override: Sales Order, Purchase Order, Stock Entry (cảnh báo tỷ lệ)
  • Custom Reports: truy xuất NVL→TP, TP→NVL, hao hụt, báo cáo SX ngày
  • Scheduled Jobs: tổng kết ngày, cảnh báo tồn kho thấp

Nhóm B (Frontend — Giao diện xưởng SX):
  • Giao diện xưởng SX cho công nhân (xem mục 13.4)
  • Giao diện in barcode (nhãn NVL, TP, PL)
  • Workspace: Dashboard GĐ, Kinh doanh, Sản xuất, Kho, Kế toán
  • Việt hóa toàn bộ label, menu, thông báo
  • Tối ưu mobile cho GĐ

Nhóm C (Dữ liệu — song song với dev):
  • Thu thập, phân tích dữ liệu master từ Đức An
  • Chuẩn hóa: mã sản phẩm, tên, thuộc tính, nhóm hàng
  • Chuẩn bị template import (Excel)
  • Nhận barem từ nhà SX, bảng TK từ Vacom/MISA
```

**Tuần 2 — Cài đặt hệ thống:**

```
  • Cài đặt Company, Currency, Fiscal Year, Warehouse
  • Cài đặt Item Group, Item Attributes
  • Cài đặt Workstation, Operation, Routing, BOM
  • Cài đặt Workflow (SO, PO, Payment)
  • Cài đặt Telegram Bot
  • Cài đặt hệ thống TK (TT99), Tax Template
  • Cài đặt Serial Number / Batch naming series
  • Cài đặt Print Format cho barcode
  • Kiểm thử nội bộ toàn bộ quy trình
```

**Tuần 3 — Import dữ liệu & Tích hợp:**

```
  • Import: Item Master (NVL, TP, BTP, PL, PK)
  • Import: Supplier, Customer
  • Import: Barem tỉ trọng theo nhóm SP
  • Import: Tồn kho mở (Stock Reconciliation)
  • Import: Số dư công nợ đầu kỳ (Opening Invoices)
  • Tích hợp Mắt Bão HĐĐT (app einvoice)
  • Kiểm thử end-to-end: Mua → SX → Bán → Kế toán
  • Sửa lỗi, điều chỉnh theo phản hồi
```

**Tuần 4 — Vận hành thử & Đào tạo tại hiện trường:**

```
  • Cài đặt thiết bị barcode (máy in, scanner) tại nhà máy
  • Đào tạo tại chỗ theo phòng ban:
    - Kho: nhập hàng, quét barcode, in nhãn
    - SX: lệnh SX, Job Card trên tablet, quét serial
    - KD: báo giá (barem), đơn hàng
    - KT: hóa đơn, thanh toán, HĐĐT
    - GĐ: dashboard, phê duyệt Telegram
  • Chạy song song (ERP + giấy) trong tuần 4
  • Sửa lỗi phát sinh thực tế
  • Go-live cuối tuần 4
  • Hỗ trợ từ xa sau go-live
```

### 13.3. Giao diện xưởng sản xuất (viết riêng cho công nhân)

> **Nguyên tắc thiết kế:** Giao diện xưởng SX phải **viết lại hoàn toàn**, không dùng form ERPNext mặc định. Công nhân ở xưởng trình độ thấp, thao tác trên tablet/điện thoại trong môi trường bụi bẩn, ồn ào. Giao diện cần **cực kỳ đơn giản, nút to, ít bước nhất có thể**.

#### A. Màn hình chính xưởng SX (Shop Floor Dashboard)

```
┌─────────────────────────────────────────────────┐
│           🏭  XƯỞNG SẢN XUẤT ĐỨC AN            │
│─────────────────────────────────────────────────│
│                                                 │
│   ┌─────────────────┐  ┌─────────────────┐     │
│   │  📋 LỆNH        │  │  📷 QUÉT        │     │
│   │  SẢN XUẤT       │  │  BARCODE        │     │
│   │  (3 lệnh chờ)   │  │                 │     │
│   └─────────────────┘  └─────────────────┘     │
│                                                 │
│   ┌─────────────────┐  ┌─────────────────┐     │
│   │  🏷️ IN NHÃN     │  │  📊 BÁO CÁO    │     │
│   │  BARCODE        │  │  SẢN XUẤT       │     │
│   │                 │  │                 │     │
│   └─────────────────┘  └─────────────────┘     │
│                                                 │
│─────────────────────────────────────────────────│
│  Hôm nay: SX 22 thanh xà gồ | 85 kg phế liệu  │
└─────────────────────────────────────────────────┘
```

- **4 nút lớn** chiều cao ≥80px, font ≥18px
- Badge đỏ hiển thị số lệnh SX đang chờ
- Footer tóm tắt sản lượng ngày

#### B. Màn hình Lệnh SX (danh sách đơn giản)

```
┌─────────────────────────────────────────────────┐
│  ← Quay lại          LỆNH SẢN XUẤT             │
│─────────────────────────────────────────────────│
│                                                 │
│  ┌─────────────────────────────────────────┐    │
│  │ 🟡 WO-0036                              │    │
│  │ Xà Gồ C450×50×20 — 2.0mm               │    │
│  │ KH: Cty Thành Đạt | 22 thanh           │    │
│  │ Cuộn: DA-NVL-20260325-001              │    │
│  │                        [▶ BẮT ĐẦU]      │    │
│  └─────────────────────────────────────────┘    │
│                                                 │
│  ┌─────────────────────────────────────────┐    │
│  │ 🟢 WO-0035 (đang chạy)                  │    │
│  │ Sàn Deck PM760 — 0.95mm                │    │
│  │ KH: Sản Phương Long | 90 tờ            │    │
│  │ Tiến độ: ████████░░ 72/90               │    │
│  │                     [📝 CẬP NHẬT]       │    │
│  └─────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
```

- Mỗi lệnh SX = 1 thẻ lớn, dễ bấm
- Thông tin: tên SP, quy cách, KH, số lượng, thanh tiến độ
- Mã màu: 🟡 Chờ, 🟢 Đang chạy, ✅ Xong

#### C. Màn hình Cập nhật công đoạn (Job Card đơn giản)

```
┌─────────────────────────────────────────────────┐
│  ← WO-0036        CÔNG ĐOẠN: CÁN XÀ GỒ        │
│─────────────────────────────────────────────────│
│                                                 │
│  Sản phẩm: Xà Gồ C450×50×20 — 2.0mm           │
│  Máy: Máy cán xà gồ                            │
│  Mục tiêu: 22 thanh                            │
│                                                 │
│  ┌──────────────────────┐                       │
│  │   Đã làm: [  15  ]   │  ← Ô nhập số lớn    │
│  └──────────────────────┘                       │
│                                                 │
│  ┌──────────────────────┐                       │
│  │  Phế liệu: [ 8.5 ] kg│  ← Ô nhập số        │
│  └──────────────────────┘                       │
│                                                 │
│  Cuộn NVL: DA-NVL-001  [📷 ĐỔI CUỘN]           │
│                                                 │
│  ┌───────────────────────────────────────┐      │
│  │          ✅  LƯU & TIẾP TỤC           │      │
│  └───────────────────────────────────────┘      │
│  ┌───────────────────────────────────────┐      │
│  │          🏁  HOÀN THÀNH               │      │
│  └───────────────────────────────────────┘      │
└─────────────────────────────────────────────────┘
```

- **Chỉ 2 ô nhập**: số lượng đã làm + phế liệu (kg)
- Nút **ĐỔI CUỘN**: quét barcode cuộn mới khi hết cuộn
- **LƯU & TIẾP TỤC**: lưu tạm, quay lại sau
- **HOÀN THÀNH**: kết thúc, tự động tạo Stock Entry (Manufacture)
- Ẩn toàn bộ field phức tạp của ERPNext (cost center, project, amendment...)

#### D. Màn hình In nhãn Barcode

```
┌─────────────────────────────────────────────────┐
│  ← Quay lại            IN NHÃN BARCODE         │
│─────────────────────────────────────────────────│
│                                                 │
│  Chọn loại:                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │ 📦 NVL   │  │ 📋 TP    │  │ ♻️ PL    │      │
│  │ (Cuộn)   │  │(Thành    │  │(Phế      │      │
│  │          │  │ phẩm)    │  │ liệu)    │      │
│  └──────────┘  └──────────┘  └──────────┘      │
│                                                 │
│  [📷 Quét serial có sẵn] hoặc [Tạo serial mới] │
│                                                 │
│  Xem trước nhãn:                                │
│  ┌─────────────────────────────┐                │
│  │ ▐▐▐▐▐▐▐▐▐▐▐▐▐▐▐▐▐▐▐▐▐▐▐▐ │                │
│  │ DA-TP-20260325-001         │                │
│  │ Xà Gồ C450×50×20 — 2.0mm  │                │
│  │ WO-0036 | KH: Thành Đạt   │                │
│  │ Ngày: 25/03/2026           │                │
│  └─────────────────────────────┘                │
│                                                 │
│  Số lượng nhãn: [ 22 ]                          │
│                                                 │
│  ┌───────────────────────────────────────┐      │
│  │          🖨️  IN NHÃN                  │      │
│  └───────────────────────────────────────┘      │
└─────────────────────────────────────────────────┘
```

- Chọn loại bằng nút lớn, xem trước nhãn trước khi in
- Nhãn gồm: barcode, serial, tên SP, quy cách, WO, KH, ngày
- In hàng loạt (nhập số lượng)

#### E. Yêu cầu kỹ thuật giao diện xưởng

| Yêu cầu      | Chi tiết                                                      |
| ------------ | ------------------------------------------------------------- |
| Nền tảng     | Frappe Page hoặc PWA, chạy trên trình duyệt tablet/điện thoại |
| Font size    | Tối thiểu 16px text, 20px số liệu, 18px nút bấm               |
| Nút bấm      | Chiều cao tối thiểu 56px (theo chuẩn touch target)            |
| Màu sắc      | Contrast cao, phân biệt rõ trạng thái (xanh/vàng/đỏ)          |
| Offline      | PWA với offline cache cho trường hợp mất Wi-Fi tạm            |
| Quét barcode | Camera tablet hoặc scanner Bluetooth                          |
| Ngôn ngữ     | 100% tiếng Việt, không hiển thị thuật ngữ Anh                 |
| Số bước      | Tối đa 3 bước cho bất kỳ thao tác nào                         |
| Xác nhận     | Không yêu cầu xác nhận kép trừ khi hoàn thành lệnh SX         |

### 13.4. Cấu trúc app custom

```
duc_an_custom/
├── duc_an_custom/
│   ├── hooks.py
│   ├── duc_an_steel/
│   │   └── doctype/
│   │       ├── telegram_settings/        # Cài đặt Telegram Bot
│   │       ├── steel_barem/              # Quản lý barem tỉ trọng
│   │       └── material_claim/           # Claim NCC
│   ├── api/
│   │   ├── telegram.py                   # Gửi tin Telegram
│   │   ├── barem.py                      # Tính trọng lượng theo barem
│   │   └── traceability.py              # API truy xuất 2 chiều
│   ├── tasks.py                          # Scheduled jobs
│   ├── overrides/                        # DocType event overrides
│   │   ├── sales_order.py
│   │   ├── purchase_order.py
│   │   ├── stock_entry.py               # Cảnh báo tỷ lệ
│   │   └── payment_entry.py
│   ├── report/
│   │   ├── forward_traceability/        # NVL → TP
│   │   ├── reverse_traceability/        # TP → NVL
│   │   ├── steel_scrap_analysis/        # Hao hụt
│   │   ├── gross_profit_by_project/     # Lãi gộp theo CT
│   │   ├── daily_production/            # Báo cáo SX ngày
│   │   └── barem_vs_actual/            # Chênh lệch barem
│   └── workspace/
│       ├── dashboard_giam_doc.json
│       ├── kinh_doanh.json
│       ├── san_xuat.json
│       └── ...
└── pyproject.toml
```

---

## 14. Phụ lục: Danh mục xác nhận

> Các hạng mục đánh dấu ⚠ cần Đức An xác nhận trước khi triển khai.

| #   | Hạng mục                             | Trạng thái      | Ghi chú                                                   |
| --- | ------------------------------------ | --------------- | --------------------------------------------------------- |
| 1   | ✅ Danh mục sản phẩm chính           | **ĐÃ XÁC NHẬN** | Deck, Xà gồ, Tôn, Thép hộp, Thép tấm, Kẻ bó, Chóp mái, PK |
| 2   | ✅ NCC chính                         | **ĐÃ XÁC NHẬN** | Hòa Phát + nhiều NCC khác                                 |
| 3   | ✅ Yêu cầu barcode/serial            | **ĐÃ XÁC NHẬN** | Toàn bộ NVL, TP, BTP, PL đều cần serial/lô                |
| 4   | ✅ Truy xuất 2 chiều                 | **ĐÃ XÁC NHẬN** | NVL→TP và TP→NVL                                          |
| 5   | ✅ Kế toán tích hợp                  | **ĐÃ XÁC NHẬN** | Thay MISA + Vacom, TT99                                   |
| 6   | ✅ HĐĐT qua Mắt Bão                  | **ĐÃ XÁC NHẬN** | App einvoice đã tích hợp                                  |
| 7   | ✅ Barem thép cho báo giá            | **ĐÃ XÁC NHẬN** | Barem do nhà SX cung cấp                                  |
| 8   | ✅ Cân thực tế khi xuất hóa đơn      | **ĐÃ XÁC NHẬN** | Hóa đơn theo số cân thực                                  |
| 9   | ✅ SX linh hoạt                      | **ĐÃ XÁC NHẬN** | Xả cuộn trước, quyết định SP sau                          |
| 10  | ✅ Đặt cọc NCC                       | **ĐÃ XÁC NHẬN** | Track trên công nợ                                        |
| 11  | ✅ Claim NCC                         | **ĐÃ XÁC NHẬN** | Phát sinh trong/sau SX                                    |
| 12  | ✅ Giao diện Việt hóa 100%           | **ĐÃ XÁC NHẬN** | Đặc thù ngành thép                                        |
| 13  | ⚠ Định mức NVL (BOM) thực tế         | `CHỜ`           | Kg NVL per đơn vị TP cho từng loại                        |
| 14  | ⚠ Hệ số hao hụt theo máy             | `CHỜ`           | Hiện ước tính 3–5%                                        |
| 15  | ⚠ Chi phí giờ máy (hour_rate)        | `CHỜ`           | Cần số liệu thực tế                                       |
| 16  | ⚠ Ngưỡng phê duyệt PO/Payment        | `CHỜ`           | Giả định PO: 100%, Payment: GĐ duyệt                      |
| 17  | ⚠ Tỷ lệ % cho phép (cảnh báo)        | `CHỜ`           | Cần GĐ xác nhận ngưỡng                                    |
| 18  | ⚠ Hệ thống tài khoản (TT99)          | `CHỜ`           | Cần export từ Vacom/MISA                                  |
| 19  | ⚠ Dữ liệu migrate (KH, NCC, tồn kho) | `CHỜ`           | Cần file Excel                                            |
| 20  | ⚠ Barem tỉ trọng chính xác           | `CHỜ`           | Cần bảng barem từ nhà SX                                  |
| 21  | ⚠ Thiết bị barcode (máy in, scanner) | `CHỜ`           | Cần mua mới                                               |
| 22  | ⚠ "Cách chao" là gì?                 | `CHỜ`           | Thuật ngữ trên bảng trắng SX                              |
| 23  | ⚠ Cơ cấu tổ chức chi tiết            | `CHỜ`           | Ai báo cáo ai                                             |

---

## Bảng thuật ngữ

| Viết tắt | Tiếng Việt           | English / ERPNext                      |
| -------- | -------------------- | -------------------------------------- |
| NVL      | Nguyên vật liệu      | Raw Material                           |
| BTP      | Bán thành phẩm       | Work-in-Progress (WIP) / Semi-finished |
| TP       | Thành phẩm           | Finished Goods                         |
| PL       | Phế liệu             | Scrap                                  |
| PK       | Phụ kiện             | Accessories                            |
| BOM      | Định mức nguyên liệu | Bill of Materials                      |
| SO       | Đơn hàng bán         | Sales Order                            |
| PO       | Đơn mua hàng         | Purchase Order                         |
| WO       | Lệnh sản xuất        | Work Order                             |
| DN       | Phiếu giao hàng      | Delivery Note                          |
| SI       | Hóa đơn bán hàng     | Sales Invoice                          |
| PI       | Hóa đơn mua hàng     | Purchase Invoice                       |
| SE       | Phiếu kho            | Stock Entry                            |
| MR       | Yêu cầu vật tư       | Material Request                       |
| GĐ       | Giám đốc             | Director                               |
| MTO      | Sản xuất theo đơn    | Make-to-Order                          |
| MTS      | Sản xuất tồn kho     | Make-to-Stock                          |
| GI       | Tôn mạ kẽm           | Galvanized Iron                        |
| HRC      | Thép cán nóng        | Hot Rolled Coil                        |
| CRC      | Thép cán nguội       | Cold Rolled Coil                       |
| PPGI     | Tôn mạ màu           | Pre-painted Galvanized Iron            |
| HĐĐT     | Hóa đơn điện tử      | E-Invoice                              |
| TT99     | Thông tư 99          | Circular 99 (Accounting Standard)      |
| QC       | Kiểm tra chất lượng  | Quality Control                        |
| KCN      | Khu công nghiệp      | Industrial Zone                        |

---

_— Hết tài liệu —_

_Phiên bản 2.0 | Ngày 27/03/2026_
_Dựa trên: Spec v1.0 + Khảo sát thực tế nhà máy ngày 25/03/2026 (26 ảnh) + 2 vòng Q&A với Đức An_
_Bước tiếp theo: Đức An phê duyệt → Xác nhận các mục CHỜ → Bắt đầu triển khai Giai đoạn 1_
