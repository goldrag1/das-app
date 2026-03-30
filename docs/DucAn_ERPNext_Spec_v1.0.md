# Đức An Steel Company — ERPNext Implementation Spec v1.0

> **Status:** DRAFT — Chờ khách hàng xác nhận
> **Date:** 2026-03-27
> **Consultant:** Larry — ERPNext/Frappe Consultant
> **ERPNext Version:** v15+
> **Company Abbr:** `DA`

---

## Table of Contents

1. [Company Profile](#1-company-profile)
2. [Items & Materials](#2-items--materials)
3. [Business Process Flows](#3-business-process-flows)
4. [Manufacturing Setup](#4-manufacturing-setup)
5. [Workspace & Sidebar Design](#5-workspace--sidebar-design)
6. [Approval Workflows](#6-approval-workflows)
7. [Telegram Bot Integration](#7-telegram-bot-integration)
8. [Reports & Dashboards](#8-reports--dashboards)
9. [Roles & Permissions](#9-roles--permissions)
10. [Deployment Roadmap](#10-deployment-roadmap)
11. [Appendix: Confirmation Checklist](#11-appendix-confirmation-checklist)

---

## 1. Company Profile

| Field | Value |
|---|---|
| Company Name | Công ty Thép Đức An |
| Abbreviation | `DA` |
| Industry | Steel processing / fabrication |
| Products | Floor deck, C/Z purlin, roofing sheets, accessories |
| Production Model | **Hybrid MTO + MTS** (Make-to-Order for project-based + Make-to-Stock for standard items) |
| Locations | 1 factory (includes raw material warehouse, production floor, finished goods warehouse) |
| ERPNext Users | 20–50 |
| Key Constraint | Director travels frequently → needs remote management (Telegram alerts, mobile approval) |
| Currency | VND |
| Fiscal Year | 01/01 – 31/12 |
| Default UOM | Kg (raw materials), Cái/Thanh/Tấm (finished goods) |

### Departments & User Allocation

| Department | Code | Est. Users | Primary ERPNext Modules |
|---|---|---|---|
| Ban Giám đốc (Director) | `BGD` | 2–3 | Dashboard, Approval, Reports |
| Kinh doanh (Sales) | `KD` | 5–8 | Selling, CRM |
| Kế toán (Accounting) | `KT` | 3–5 | Accounts |
| Kho / Vật tư (Warehouse) | `KHO` | 4–6 | Stock, Buying |
| Sản xuất (Production) | `SX` | 5–10 | Manufacturing |
| Giao hàng (Delivery) | `GH` | 3–5 | Stock (Delivery Note) |

---

## 2. Items & Materials

### 2.1. Item Groups Hierarchy

```
All Item Groups
├── Nguyên Vật Liệu (Raw Materials)
│   ├── Cuộn tôn mạ kẽm (GI Coils)
│   ├── Cuộn tôn mạ màu (PPGI/PPGL Coils)
│   ├── Cuộn thép cán nóng (HRC)
│   ├── Cuộn thép cán nguội (CRC)
│   └── Phụ kiện (Accessories - bolts, screws, gaskets)
├── Bán Thành Phẩm (WIP / Semi-finished)
│   ├── Thanh cắt dọc (Slit Strips)
│   └── Tấm cắt (Cut-to-length Sheets)
├── Thành Phẩm (Finished Goods)
│   ├── Sàn Deck (Floor Deck)
│   ├── Xà Gồ C (C Purlin)
│   ├── Xà Gồ Z (Z Purlin)
│   ├── Tôn Lợp / Tôn Sóng (Roofing Sheets)
│   └── Phụ kiện thành phẩm (Finished Accessories)
└── Phế Liệu (Scrap)
    ├── Biên cắt (Edge Trim)
    └── Đầu thừa (End Cuts)
```

### 2.2. Item Code Convention

| Category | Format | Example | Description |
|---|---|---|---|
| Raw - GI Coil | `NVL-GI-{thickness}-{width}` | `NVL-GI-050-1219` | GI coil 0.5mm × 1219mm |
| Raw - PPGI Coil | `NVL-PPGI-{thickness}-{color}` | `NVL-PPGI-045-RAL5015` | Color coil 0.45mm blue |
| Raw - HRC | `NVL-HRC-{thickness}-{width}` | `NVL-HRC-200-1250` | HRC 2.0mm × 1250mm |
| Raw - CRC | `NVL-CRC-{thickness}-{width}` | `NVL-CRC-080-1000` | CRC 0.8mm × 1000mm |
| WIP - Strip | `BTP-STRIP-{thickness}-{width}` | `BTP-STRIP-050-200` | Slit strip 0.5mm × 200mm |
| FG - Deck | `TP-DECK-{profile}-{thickness}` | `TP-DECK-75-100` | Deck 75mm profile, 1.0mm |
| FG - Purlin C | `TP-XG-C{height}-{thickness}` | `TP-XG-C200-20` | C purlin 200mm, 2.0mm |
| FG - Purlin Z | `TP-XG-Z{height}-{thickness}` | `TP-XG-Z200-20` | Z purlin 200mm, 2.0mm |
| FG - Roofing | `TP-TON-{wave}-{thickness}-{color}` | `TP-TON-5S-045-XANH` | 5-wave 0.45mm blue |
| Scrap | `PL-{type}` | `PL-BIEN-CAT` | Edge trim scrap |

### 2.3. Sample Items for Data Import

```json
[
  {
    "item_code": "NVL-GI-050-1219",
    "item_name": "Cuộn tôn mạ kẽm GI 0.5mm x 1219mm",
    "item_group": "Cuộn tôn mạ kẽm",
    "stock_uom": "Kg",
    "is_stock_item": 1,
    "include_item_in_manufacturing": 1,
    "default_warehouse": "DA-NVL - DA",
    "reorder_level": 5000,
    "reorder_qty": 10000,
    "valuation_method": "FIFO",
    "description": "Cuộn tôn mạ kẽm nhúng nóng, độ dày 0.5mm, khổ rộng 1219mm"
  },
  {
    "item_code": "TP-DECK-75-100",
    "item_name": "Sàn Deck 75mm - 1.0mm",
    "item_group": "Sàn Deck",
    "stock_uom": "Mét",
    "is_stock_item": 1,
    "include_item_in_manufacturing": 1,
    "default_warehouse": "DA-TP - DA",
    "description": "Tấm sàn deck thép liên hợp, profile 75mm, độ dày 1.0mm"
  },
  {
    "item_code": "TP-XG-C200-20",
    "item_name": "Xà Gồ C200 - 2.0mm",
    "item_group": "Xà Gồ C",
    "stock_uom": "Thanh",
    "is_stock_item": 1,
    "include_item_in_manufacturing": 1,
    "default_warehouse": "DA-TP - DA",
    "description": "Xà gồ thép tiết diện chữ C, cao 200mm, dày 2.0mm"
  },
  {
    "item_code": "PL-BIEN-CAT",
    "item_name": "Phế liệu biên cắt",
    "item_group": "Phế Liệu",
    "stock_uom": "Kg",
    "is_stock_item": 1,
    "default_warehouse": "DA-PL - DA",
    "description": "Thép vụn biên cắt từ công đoạn slitting"
  }
]
```

### 2.4. Warehouse Structure

```
Công ty Thép Đức An - DA (Company)
├── DA-NVL - DA          # Kho Nguyên Vật Liệu (Raw Materials)
├── DA-BTP - DA          # Kho Bán Thành Phẩm (WIP / Semi-finished)
├── DA-TP - DA           # Kho Thành Phẩm (Finished Goods)
├── DA-PL - DA           # Kho Phế Liệu (Scrap)
├── DA-PK - DA           # Kho Phụ Kiện (Accessories)
└── DA-WIP - DA          # Work-in-Progress (on production floor)
```

> ⚠ **CONFIRM:** Đức An có tách kho phụ kiện riêng không, hay gộp vào DA-NVL?

---

## 3. Business Process Flows

### 3.1. Make-to-Order Flow (Project-Based)

```
[Customer Request / Bản vẽ công trình]
    │
    ▼
┌─────────────┐     ┌──────────────┐     ┌──────────────┐
│ Opportunity │────▶│  Quotation   │────▶│ Sales Order  │
│   (CRM)     │     │ (Báo giá)    │     │ (Đơn hàng)   │
└─────────────┘     └──────────────┘     └──────┬───────┘
                     Approve: Trưởng KD          │ Approve: GĐ (Telegram)
                                                 │
                    ┌────────────────────────────┤
                    ▼                            ▼
            ┌──────────────┐           ┌─────────────────┐
            │ Work Order   │           │ Material Request │ (nếu thiếu NVL)
            │ (Lệnh SX)   │           │ → Purchase Order │
            └──────┬───────┘           └─────────────────┘
                   │
                   ▼
            ┌──────────────┐
            │  Job Card    │ (per Operation)
            │ (Công đoạn)  │
            └──────┬───────┘
                   │
                   ▼
            ┌──────────────────────┐
            │ Stock Entry          │
            │ (type: Manufacture)  │
            │ NVL consumed → TP in │
            └──────┬───────────────┘
                   │
                   ▼
            ┌──────────────┐     ┌────────────────┐     ┌───────────────┐
            │ Delivery Note│────▶│ Sales Invoice  │────▶│ Payment Entry │
            │ (Giao hàng)  │     │ (Hóa đơn)      │     │ (Thu tiền)    │
            └──────────────┘     └────────────────┘     └───────────────┘
```

**Key Doctype chain:** `Opportunity → Quotation → Sales Order → Work Order → Job Card → Stock Entry (Manufacture) → Delivery Note → Sales Invoice → Payment Entry`

### 3.2. Make-to-Stock Flow

```
[Kế hoạch SX / Reorder Level trigger]
    │
    ▼
┌───────────────────────────────┐
│ Material Request (Manufacture)│
└──────────┬────────────────────┘
           ▼
    ┌──────────────┐
    │ Work Order   │  (không gắn Sales Order)
    └──────┬───────┘
           ▼
    ┌──────────────────────┐
    │ Stock Entry          │
    │ (type: Manufacture)  │
    │ → Nhập kho DA-TP     │
    └──────────────────────┘

[Khi có đơn hàng]
    │
    ▼
┌──────────────┐     ┌──────────────┐
│ Sales Order  │────▶│ Delivery Note│  (giao từ tồn kho, không SX)
└──────────────┘     └──────────────┘
```

### 3.3. Buying Flow

```
[Material Request]                    (Trigger: manual / reorder level / Work Order shortage)
    │
    ▼
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│ Purchase Order  │────▶│ Purchase Receipt │────▶│ Purchase Invoice │
│ (Đơn mua)       │     │ (Nhận hàng + QC) │     │ (Hóa đơn NCC)    │
└─────────────────┘     └──────────────────┘     └──────────────────┘
  Approve: GĐ (>100M)                              │
  Approve: Trưởng Kho (≤100M)                      ▼
                                            ┌───────────────┐
                                            │ Payment Entry │
                                            │ (Trả NCC)     │
                                            └───────────────┘
                                              Approve: GĐ
```

> ⚠ **CONFIRM:** Ngưỡng phê duyệt PO: 100 triệu VND (giả định). Ngưỡng Payment: 50 triệu VND (giả định).

### 3.4. Stock Entry Types

| Purpose | Stock Entry Type | Source Warehouse | Target Warehouse |
|---|---|---|---|
| Nhận NVL từ NCC | Material Receipt | — | `DA-NVL` |
| Chuyển NVL vào xưởng SX | Material Transfer for Manufacture | `DA-NVL` | `DA-WIP` |
| Nhập thành phẩm từ SX | Manufacture | (consume from `DA-WIP`) | `DA-TP` |
| Chuyển kho nội bộ | Material Transfer | Any | Any |
| Xuất phế liệu | Material Issue → Material Receipt | `DA-WIP` | `DA-PL` |
| Điều chỉnh tồn kho | Stock Reconciliation | — | — |

---

## 4. Manufacturing Setup

### 4.1. Production Stages Overview

```
┌─────────────┐   ┌──────────────┐   ┌────────────────┐   ┌─────────────┐   ┌──────────┐   ┌──────────┐
│ 1. Xả cuộn  │──▶│ 2. Cắt dọc   │──▶│ 3. Cán định    │──▶│ 4. Cắt theo │──▶│ 5. Đột   │──▶│ 6. Đóng  │
│  (Uncoil)   │   │  (Slitting)  │   │    hình        │   │  chiều dài  │   │  lỗ/Dập  │   │  gói     │
│             │   │              │   │ (Roll Forming) │   │ (Cut-to-len)│   │ (Punch)  │   │ (Pack)   │
└─────────────┘   └──────────────┘   └────────────────┘   └─────────────┘   └──────────┘   └──────────┘
  Decoiler          Slitter            Roll Former          Flying Shear      Punch Press   Manual/Semi
```

> Not all products go through all stages. See Routing section (4.4) for product-specific flows.

### 4.2. Workstations

```json
[
  {
    "name": "WS-DECOILER",
    "workstation_name": "Máy xả cuộn",
    "production_capacity": 5,
    "hour_rate": 150000,
    "hour_rate_consumable": 10000,
    "hour_rate_electricity": 50000,
    "description": "Máy xả cuộn tôn/thép, công suất 5 tấn/giờ"
  },
  {
    "name": "WS-SLITTER",
    "workstation_name": "Máy cắt dọc (Slitter)",
    "production_capacity": 3,
    "hour_rate": 200000,
    "hour_rate_consumable": 15000,
    "hour_rate_electricity": 80000,
    "description": "Máy cắt dọc cuộn thành dải strip, công suất 3 tấn/giờ"
  },
  {
    "name": "WS-ROLLFORM-DECK",
    "workstation_name": "Máy cán sàn deck",
    "production_capacity": 900,
    "hour_rate": 300000,
    "hour_rate_consumable": 20000,
    "hour_rate_electricity": 120000,
    "description": "Máy cán định hình sàn deck, công suất 15 m/phút = 900 m/giờ"
  },
  {
    "name": "WS-ROLLFORM-PURLIN",
    "workstation_name": "Máy cán xà gồ C/Z",
    "production_capacity": 720,
    "hour_rate": 250000,
    "hour_rate_consumable": 18000,
    "hour_rate_electricity": 100000,
    "description": "Máy cán xà gồ C/Z purlin, công suất 12 m/phút = 720 m/giờ"
  },
  {
    "name": "WS-ROLLFORM-TON",
    "workstation_name": "Máy cán tôn lợp/sóng",
    "production_capacity": 1200,
    "hour_rate": 200000,
    "hour_rate_consumable": 12000,
    "hour_rate_electricity": 80000,
    "description": "Máy cán tôn sóng, công suất 20 m/phút = 1200 m/giờ"
  },
  {
    "name": "WS-PUNCH",
    "workstation_name": "Máy đột lỗ / dập",
    "production_capacity": 600,
    "hour_rate": 180000,
    "hour_rate_consumable": 25000,
    "hour_rate_electricity": 60000,
    "description": "Máy đột lỗ bu lông, dập gân tăng cứng, 10 SP/phút"
  },
  {
    "name": "WS-PACKING",
    "workstation_name": "Trạm đóng gói",
    "production_capacity": 3,
    "hour_rate": 100000,
    "hour_rate_consumable": 5000,
    "hour_rate_electricity": 10000,
    "description": "Trạm đóng bó sản phẩm, dán nhãn, thủ công/bán tự động"
  }
]
```

> ⚠ **CONFIRM:** Chi phí giờ máy (hour_rate) là ước tính. Cần Đức An cung cấp số liệu thực tế.

### 4.3. Operations

```json
[
  {
    "name": "OP-UNCOIL",
    "description": "Xả cuộn & duỗi phẳng tôn/thép",
    "default_workstation": "WS-DECOILER",
    "time_in_mins": 15,
    "batch_size": 1,
    "description_detail": "Đưa cuộn tôn lên giá xả, luồn qua bộ duỗi phẳng (leveler). 1 cuộn ~ 15 phút."
  },
  {
    "name": "OP-SLIT",
    "description": "Cắt dọc cuộn thành dải strip theo chiều rộng yêu cầu",
    "default_workstation": "WS-SLITTER",
    "time_in_mins": 30,
    "batch_size": 1,
    "description_detail": "Cắt cuộn rộng (914–1219mm) thành nhiều dải hẹp. Sinh phế liệu biên cắt (PL-BIEN-CAT)."
  },
  {
    "name": "OP-ROLLFORM",
    "description": "Cán định hình qua hệ thống con lăn",
    "default_workstation": "WS-ROLLFORM-DECK",
    "time_in_mins": 0.5,
    "batch_size": 1,
    "description_detail": "Dải thép đi qua 15–25 cặp con lăn tạo hình profile. Thời gian tính per mét sản phẩm. Workstation thay đổi tùy sản phẩm (DECK/PURLIN/TON)."
  },
  {
    "name": "OP-CUT",
    "description": "Cắt sản phẩm theo chiều dài yêu cầu",
    "default_workstation": "WS-ROLLFORM-DECK",
    "time_in_mins": 0.1,
    "batch_size": 1,
    "description_detail": "Flying shear tích hợp trong dây chuyền cán. Cắt tự động theo chiều dài đặt trước."
  },
  {
    "name": "OP-PUNCH",
    "description": "Đột lỗ bu lông / dập gân tăng cứng",
    "default_workstation": "WS-PUNCH",
    "time_in_mins": 0.1,
    "batch_size": 1,
    "description_detail": "Đột lỗ liên kết cho xà gồ, dập gân cho sàn deck (nếu cần). Chỉ áp dụng cho một số sản phẩm."
  },
  {
    "name": "OP-PACK",
    "description": "Đóng bó sản phẩm, dán nhãn, chuẩn bị giao",
    "default_workstation": "WS-PACKING",
    "time_in_mins": 20,
    "batch_size": 1,
    "description_detail": "Xếp chồng, bó dây đai thép, dán nhãn mã sản phẩm + đơn hàng + công trình."
  }
]
```

### 4.4. Routings (per Product Line)

| Routing Name | Product Line | Operations (in order) |
|---|---|---|
| `RT-DECK` | Sàn Deck | `OP-UNCOIL` → `OP-ROLLFORM` (WS-ROLLFORM-DECK) → `OP-CUT` → `OP-PACK` |
| `RT-PURLIN` | Xà Gồ C/Z | `OP-UNCOIL` → `OP-SLIT` → `OP-ROLLFORM` (WS-ROLLFORM-PURLIN) → `OP-CUT` → `OP-PUNCH` → `OP-PACK` |
| `RT-TON` | Tôn lợp/sóng | `OP-UNCOIL` → `OP-ROLLFORM` (WS-ROLLFORM-TON) → `OP-CUT` → `OP-PACK` |
| `RT-SLIT-ONLY` | Bán thành phẩm strip | `OP-UNCOIL` → `OP-SLIT` |

```json
[
  {
    "name": "RT-DECK",
    "routing_name": "Quy trình sản xuất Sàn Deck",
    "operations": [
      {"operation": "OP-UNCOIL", "workstation": "WS-DECOILER", "time_in_mins": 15, "sequence_id": 1},
      {"operation": "OP-ROLLFORM", "workstation": "WS-ROLLFORM-DECK", "time_in_mins": 0.5, "sequence_id": 2},
      {"operation": "OP-CUT", "workstation": "WS-ROLLFORM-DECK", "time_in_mins": 0.1, "sequence_id": 3},
      {"operation": "OP-PACK", "workstation": "WS-PACKING", "time_in_mins": 20, "sequence_id": 4}
    ]
  },
  {
    "name": "RT-PURLIN",
    "routing_name": "Quy trình sản xuất Xà Gồ C/Z",
    "operations": [
      {"operation": "OP-UNCOIL", "workstation": "WS-DECOILER", "time_in_mins": 15, "sequence_id": 1},
      {"operation": "OP-SLIT", "workstation": "WS-SLITTER", "time_in_mins": 30, "sequence_id": 2},
      {"operation": "OP-ROLLFORM", "workstation": "WS-ROLLFORM-PURLIN", "time_in_mins": 0.5, "sequence_id": 3},
      {"operation": "OP-CUT", "workstation": "WS-ROLLFORM-PURLIN", "time_in_mins": 0.1, "sequence_id": 4},
      {"operation": "OP-PUNCH", "workstation": "WS-PUNCH", "time_in_mins": 0.1, "sequence_id": 5},
      {"operation": "OP-PACK", "workstation": "WS-PACKING", "time_in_mins": 20, "sequence_id": 6}
    ]
  },
  {
    "name": "RT-TON",
    "routing_name": "Quy trình sản xuất Tôn Lợp/Sóng",
    "operations": [
      {"operation": "OP-UNCOIL", "workstation": "WS-DECOILER", "time_in_mins": 15, "sequence_id": 1},
      {"operation": "OP-ROLLFORM", "workstation": "WS-ROLLFORM-TON", "time_in_mins": 0.5, "sequence_id": 2},
      {"operation": "OP-CUT", "workstation": "WS-ROLLFORM-TON", "time_in_mins": 0.1, "sequence_id": 3},
      {"operation": "OP-PACK", "workstation": "WS-PACKING", "time_in_mins": 20, "sequence_id": 4}
    ]
  },
  {
    "name": "RT-SLIT-ONLY",
    "routing_name": "Cắt dọc cuộn (Bán thành phẩm)",
    "operations": [
      {"operation": "OP-UNCOIL", "workstation": "WS-DECOILER", "time_in_mins": 15, "sequence_id": 1},
      {"operation": "OP-SLIT", "workstation": "WS-SLITTER", "time_in_mins": 30, "sequence_id": 2}
    ]
  }
]
```

### 4.5. BOMs (Bill of Materials)

#### BOM: Sàn Deck 75mm - 1.0mm (per 1 Mét)

```json
{
  "item": "TP-DECK-75-100",
  "item_name": "Sàn Deck 75mm - 1.0mm",
  "quantity": 1,
  "uom": "Mét",
  "routing": "RT-DECK",
  "with_operations": 1,
  "items": [
    {
      "item_code": "NVL-GI-100-1000",
      "item_name": "Cuộn tôn mạ kẽm GI 1.0mm x 1000mm",
      "qty": 12.5,
      "uom": "Kg",
      "rate": 18000,
      "source_warehouse": "DA-NVL - DA",
      "include_in_scrap": 0
    }
  ],
  "scrap_items": [
    {
      "item_code": "PL-BIEN-CAT",
      "item_name": "Phế liệu biên cắt",
      "qty": 0.5,
      "uom": "Kg",
      "rate": 8000,
      "stock_qty": 0.5
    }
  ],
  "process_loss_percentage": 3.5,
  "remarks": "Hệ số hao hụt 3–5% bao gồm đầu/cuối cuộn và sai số cán. CẦN XÁC NHẬN với Đức An."
}
```

#### BOM: Xà Gồ C200 - 2.0mm (per 1 Thanh dài 8m)

```json
{
  "item": "TP-XG-C200-20",
  "item_name": "Xà Gồ C200 - 2.0mm",
  "quantity": 1,
  "uom": "Thanh",
  "routing": "RT-PURLIN",
  "with_operations": 1,
  "items": [
    {
      "item_code": "NVL-HRC-200-1250",
      "item_name": "Cuộn thép cán nóng HRC 2.0mm x 1250mm",
      "qty": 22.8,
      "uom": "Kg",
      "rate": 16000,
      "source_warehouse": "DA-NVL - DA"
    }
  ],
  "scrap_items": [
    {
      "item_code": "PL-BIEN-CAT",
      "item_name": "Phế liệu biên cắt",
      "qty": 1.2,
      "uom": "Kg",
      "rate": 8000
    }
  ],
  "process_loss_percentage": 4.0,
  "remarks": "Xà gồ cần slitting trước khi cán → hao hụt cao hơn deck. CẦN XÁC NHẬN."
}
```

#### BOM: Tôn lợp 5 sóng - 0.45mm (per 1 Mét)

```json
{
  "item": "TP-TON-5S-045-XANH",
  "item_name": "Tôn lợp 5 sóng 0.45mm xanh",
  "quantity": 1,
  "uom": "Mét",
  "routing": "RT-TON",
  "with_operations": 1,
  "items": [
    {
      "item_code": "NVL-PPGI-045-RAL5015",
      "item_name": "Cuộn tôn mạ màu PPGI 0.45mm xanh RAL5015",
      "qty": 5.2,
      "uom": "Kg",
      "rate": 22000,
      "source_warehouse": "DA-NVL - DA"
    }
  ],
  "scrap_items": [
    {
      "item_code": "PL-BIEN-CAT",
      "item_name": "Phế liệu biên cắt",
      "qty": 0.15,
      "uom": "Kg",
      "rate": 8000
    }
  ],
  "process_loss_percentage": 3.0,
  "remarks": "Tôn sóng ít hao hụt nhất vì không cần slitting. CẦN XÁC NHẬN."
}
```

### 4.6. Scrap & Process Loss Management

**Strategy:**
1. **BOM-level scrap %**: Set `process_loss_percentage` on each BOM (3–5% for steel processing)
2. **Scrap Items in BOM**: Define scrap output items (PL-BIEN-CAT, PL-DAU-THUA) → auto-create Stock Entry to `DA-PL`
3. **Actual vs Standard tracking**: Compare actual NVL consumed (Stock Entry) vs BOM standard → Custom Report
4. **Periodic Reconciliation**: Monthly `Stock Reconciliation` for coil weights (coil weight has inherent measurement error ±1–2%)
5. **Scrap Revenue**: Sell scrap via normal Sales cycle (Customer = Scrap Dealer) → track scrap recovery rate

---

## 5. Workspace & Sidebar Design

### 5.1. Design Principles

- **Role-based visibility**: Each department sees only what they need
- **Vietnamese labels**: All UI labels in Vietnamese
- **Dashboard-first**: Workspace opens to KPIs, not menu lists
- **Mobile-optimized**: Director must use on phone while traveling

### 5.2. Sidebar Structure

```yaml
sidebar:
  - label: "📊 Tổng quan"
    workspace: "Dashboard Giám đốc"
    roles: [GD]
    icon: "chart-pie"

  - label: "💰 Bán hàng"
    workspace: "Kinh doanh"
    roles: [KD, GD]
    icon: "shopping-cart"

  - label: "🛠 Sản xuất"
    workspace: "Sản xuất"
    roles: [SX, KHO, GD]
    icon: "tool"

  - label: "📦 Kho hàng"
    workspace: "Kho vật tư"
    roles: [KHO, GD]
    icon: "package"

  - label: "🚚 Giao hàng"
    workspace: "Giao hàng"
    roles: [GH, KHO, GD]
    icon: "truck"

  - label: "📝 Mua hàng"
    workspace: "Mua hàng"
    roles: [KHO, KT, GD]
    icon: "file-text"

  - label: "💳 Kế toán"
    workspace: "Kế toán"
    roles: [KT, GD]
    icon: "credit-card"

  - label: "👤 Nhân sự"
    workspace: "Nhân sự"
    roles: [KT, GD]
    icon: "users"

  - label: "⚙️ Cài đặt"
    workspace: "Cài đặt hệ thống"
    roles: [Admin]
    icon: "settings"
```

### 5.3. Workspace Detail: Dashboard Giám đốc

```yaml
workspace: "Dashboard Giám đốc"
description: "Tổng quan hoạt động kinh doanh & sản xuất — xem hàng ngày trên điện thoại"

number_cards:
  - label: "Doanh thu hôm nay"
    doctype: "Sales Invoice"
    function: "Sum"
    aggregate_function_based_on: "grand_total"
    filters: {"posting_date": ["=", "Today"], "docstatus": 1}
    color: "#2E86C1"

  - label: "Doanh thu tháng này"
    doctype: "Sales Invoice"
    function: "Sum"
    aggregate_function_based_on: "grand_total"
    filters: {"posting_date": ["between", ["month_start", "today"]], "docstatus": 1}
    color: "#1ABC9C"

  - label: "Sản lượng SX hôm nay (kg)"
    doctype: "Work Order"
    function: "Sum"
    aggregate_function_based_on: "produced_qty"
    filters: {"actual_end_date": ["=", "Today"], "docstatus": 1}
    color: "#E67E22"

  - label: "Đơn hàng chờ duyệt"
    doctype: "Sales Order"
    function: "Count"
    filters: {"workflow_state": "Pending Approval"}
    color: "#E74C3C"

  - label: "Công nợ phải thu"
    doctype: "Sales Invoice"
    function: "Sum"
    aggregate_function_based_on: "outstanding_amount"
    filters: {"docstatus": 1, "outstanding_amount": [">", 0]}
    color: "#9B59B6"

  - label: "PO chờ duyệt"
    doctype: "Purchase Order"
    function: "Count"
    filters: {"workflow_state": "Pending Approval"}
    color: "#F39C12"

shortcuts:
  - label: "Phê duyệt Đơn hàng"
    link: "/api/method/frappe.client.get_list?doctype=Sales Order&filters={\"workflow_state\":\"Pending Approval\"}"
    type: "List"

  - label: "Phê duyệt Mua hàng"
    link: "/api/method/frappe.client.get_list?doctype=Purchase Order&filters={\"workflow_state\":\"Pending Approval\"}"
    type: "List"

  - label: "Lệnh SX đang chạy"
    link: "/app/work-order?status=In Process"
    type: "List"

charts:
  - label: "Doanh thu 30 ngày"
    chart_type: "Line"
    doctype: "Sales Invoice"
    based_on: "posting_date"
    value_based_on: "grand_total"
    timespan: "Last Month"
    timeseries: 1

  - label: "Top 5 khách hàng tháng này"
    chart_type: "Bar"
    doctype: "Sales Invoice"
    based_on: "customer"
    value_based_on: "grand_total"
    filters: {"posting_date": ["between", ["month_start", "today"]], "docstatus": 1}
    number_of_groups: 5

  - label: "Sản lượng theo dòng SP"
    chart_type: "Donut"
    doctype: "Work Order"
    based_on: "item_group"  # custom: needs item_group fetch from production_item
    value_based_on: "produced_qty"
    timespan: "This Month"
```

### 5.4. Workspace Detail: Kinh doanh

```yaml
workspace: "Kinh doanh"
shortcuts:
  - label: "Tạo báo giá mới"
    link: "/app/quotation/new"
    type: "Link"
    color: "#2E86C1"

  - label: "Báo giá chờ duyệt"
    link: "/app/quotation?docstatus=0&_assign=[\"like\",\"%{user}%\"]"
    type: "List"

  - label: "Đơn hàng đang chạy"
    link: "/app/sales-order?status=To Deliver and Bill"
    type: "List"

  - label: "Danh sách khách hàng"
    link: "/app/customer"
    type: "List"

reports:
  - label: "Doanh số cá nhân"
    report_name: "Sales Analytics"
    filters: {"range": "Monthly", "based_on": "Sales Person"}

  - label: "Đơn hàng theo công trình"
    report_name: "Sales Order Trends"
    filters: {"group_by": "Project"}
```

### 5.5. Workspace Detail: Sản xuất

```yaml
workspace: "Sản xuất"
shortcuts:
  - label: "Tạo lệnh SX mới"
    link: "/app/work-order/new"
    type: "Link"
    color: "#E67E22"

  - label: "Lệnh SX đang chạy"
    link: "/app/work-order?status=In Process"
    type: "List"

  - label: "Job Card hôm nay"
    link: "/app/job-card?started_time=[\"between\",[\"today\",\"today\"]]"
    type: "List"

  - label: "Quản lý BOM"
    link: "/app/bom"
    type: "List"

  - label: "Routing"
    link: "/app/routing"
    type: "List"

  - label: "Workstation"
    link: "/app/workstation"
    type: "List"

number_cards:
  - label: "WO đang chạy"
    doctype: "Work Order"
    function: "Count"
    filters: {"status": "In Process"}

  - label: "Hoàn thành hôm nay"
    doctype: "Work Order"
    function: "Count"
    filters: {"status": "Completed", "actual_end_date": ["=", "Today"]}
```

---

## 6. Approval Workflows

### 6.1. Sales Order Workflow

```json
{
  "workflow_name": "Sales Order Approval",
  "document_type": "Sales Order",
  "is_active": 1,
  "send_email_alert": 1,
  "states": [
    {"state": "Draft", "doc_status": 0, "allow_edit": "Sales User"},
    {"state": "Pending Approval", "doc_status": 0, "allow_edit": "Sales Manager"},
    {"state": "Approved", "doc_status": 1, "allow_edit": "Sales Manager"},
    {"state": "Rejected", "doc_status": 0, "allow_edit": "Sales User"}
  ],
  "transitions": [
    {"state": "Draft", "action": "Submit for Approval", "next_state": "Pending Approval", "allowed": "Sales User", "condition": ""},
    {"state": "Pending Approval", "action": "Approve", "next_state": "Approved", "allowed": "Director", "condition": ""},
    {"state": "Pending Approval", "action": "Reject", "next_state": "Rejected", "allowed": "Director", "condition": ""},
    {"state": "Rejected", "action": "Revise & Resubmit", "next_state": "Pending Approval", "allowed": "Sales User", "condition": ""}
  ]
}
```

### 6.2. Purchase Order Workflow

```json
{
  "workflow_name": "Purchase Order Approval",
  "document_type": "Purchase Order",
  "is_active": 1,
  "states": [
    {"state": "Draft", "doc_status": 0, "allow_edit": "Stock User"},
    {"state": "Pending Approval", "doc_status": 0, "allow_edit": "Stock Manager"},
    {"state": "Approved", "doc_status": 1, "allow_edit": "Stock Manager"},
    {"state": "Rejected", "doc_status": 0, "allow_edit": "Stock User"}
  ],
  "transitions": [
    {"state": "Draft", "action": "Submit for Approval", "next_state": "Pending Approval", "allowed": "Stock User"},
    {"state": "Pending Approval", "action": "Approve", "next_state": "Approved", "allowed": "Stock Manager", "condition": "doc.grand_total <= 100000000"},
    {"state": "Pending Approval", "action": "Approve", "next_state": "Approved", "allowed": "Director", "condition": ""},
    {"state": "Pending Approval", "action": "Reject", "next_state": "Rejected", "allowed": "Director"}
  ]
}
```

### 6.3. Payment Entry Workflow

```json
{
  "workflow_name": "Payment Approval",
  "document_type": "Payment Entry",
  "is_active": 1,
  "states": [
    {"state": "Draft", "doc_status": 0, "allow_edit": "Accounts User"},
    {"state": "Pending Approval", "doc_status": 0, "allow_edit": "Accounts Manager"},
    {"state": "Approved", "doc_status": 1, "allow_edit": "Accounts Manager"}
  ],
  "transitions": [
    {"state": "Draft", "action": "Submit for Approval", "next_state": "Pending Approval", "allowed": "Accounts User"},
    {"state": "Pending Approval", "action": "Approve", "next_state": "Approved", "allowed": "Accounts Manager", "condition": "doc.paid_amount <= 50000000"},
    {"state": "Pending Approval", "action": "Approve", "next_state": "Approved", "allowed": "Director", "condition": ""}
  ]
}
```

---

## 7. Telegram Bot Integration

### 7.1. Architecture

```
ERPNext Server
    │
    ├── Server Script (DocEvent: on_update)
    │   └── Triggers on workflow_state change
    │
    ├── Scheduled Job (daily 18:00)
    │   └── End-of-day summary
    │
    └── Telegram Bot API
        └── POST https://api.telegram.org/bot{TOKEN}/sendMessage
            ├── chat_id: Director's Telegram ID
            ├── text: Formatted message with deep link
            └── parse_mode: HTML
```

### 7.2. Telegram Settings DocType (Custom)

```json
{
  "doctype": "DocType",
  "name": "Telegram Settings",
  "module": "Duc An Custom",
  "issingle": 1,
  "fields": [
    {"fieldname": "bot_token", "fieldtype": "Password", "label": "Bot Token"},
    {"fieldname": "director_chat_id", "fieldtype": "Data", "label": "Director Chat ID"},
    {"fieldname": "manager_chat_id", "fieldtype": "Data", "label": "Manager Chat ID"},
    {"fieldname": "erp_base_url", "fieldtype": "Data", "label": "ERP Base URL", "default": "https://erp.ducan.vn"},
    {"fieldname": "enable_notifications", "fieldtype": "Check", "label": "Enable Notifications", "default": 1},
    {"fieldname": "daily_report_time", "fieldtype": "Time", "label": "Daily Report Time", "default": "18:00:00"}
  ]
}
```

### 7.3. Notification Events

| Event | Trigger | Recipients | Priority | Message Format |
|---|---|---|---|---|
| New SO pending approval | `Sales Order.workflow_state == "Pending Approval"` | Director | 🔴 High | `📋 Đơn hàng mới: {customer} - {grand_total:,.0f} VND - {project}\n🔗 {link}` |
| New PO pending approval | `Purchase Order.workflow_state == "Pending Approval"` AND `grand_total > 100M` | Director | 🔴 High | `🛒 Mua NVL: {supplier} - {grand_total:,.0f} VND\n🔗 {link}` |
| Payment pending | `Payment Entry.workflow_state == "Pending Approval"` AND `paid_amount > 50M` | Director | 🔴 High | `💰 Thanh toán: {party} - {paid_amount:,.0f} VND\n🔗 {link}` |
| Production complete | `Work Order.status == "Completed"` | Director, Manager | 🟡 Medium | `✅ Hoàn thành SX: {production_item_name} x {produced_qty} - WO {name}` |
| Delivery complete | `Delivery Note.docstatus == 1` | Director | 🟡 Medium | `🚚 Đã giao: {customer} - {project} - DN {name}` |
| Low stock alert | `Bin.actual_qty < Item.reorder_level` | Director, Warehouse | 🔴 High | `⚠️ Cảnh báo: {item_name} chỉ còn {actual_qty} kg < mức tối thiểu {reorder_level} kg` |
| Daily summary | Scheduled Job @ 18:00 | Director | 🟡 Medium | See template below |

### 7.4. Server Script: Sales Order Approval Notification

```python
# Server Script
# DocType: Sales Order
# DocEvent: on_update

import frappe
import requests
import json

def send_telegram(chat_id, message, bot_token):
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        frappe.log_error(f"Telegram Error: {str(e)}", "Telegram Notification")

# Only trigger when workflow_state changes to "Pending Approval"
if doc.workflow_state == "Pending Approval" and doc.has_value_changed("workflow_state"):
    settings = frappe.get_single("Telegram Settings")
    if settings.enable_notifications and settings.bot_token:
        base_url = settings.erp_base_url or "https://erp.ducan.vn"
        link = f"{base_url}/app/sales-order/{doc.name}"
        project_name = doc.project or "Không có công trình"

        message = (
            f"📋 <b>Đơn hàng mới chờ duyệt</b>\n\n"
            f"Khách hàng: <b>{doc.customer_name}</b>\n"
            f"Công trình: {project_name}\n"
            f"Giá trị: <b>{doc.grand_total:,.0f} VND</b>\n"
            f"Ngày giao dự kiến: {doc.delivery_date or 'Chưa có'}\n\n"
            f"🔗 <a href='{link}'>Mở để phê duyệt</a>"
        )

        send_telegram(settings.director_chat_id, message, settings.bot_token)
```

### 7.5. Scheduled Job: Daily Summary

```python
# Scheduled Job: daily at 18:00
# Method: duc_an_custom.tasks.send_daily_summary

import frappe
from frappe.utils import today, getdate, flt
import requests

def send_daily_summary():
    settings = frappe.get_single("Telegram Settings")
    if not (settings.enable_notifications and settings.bot_token):
        return

    date = today()

    # Revenue today
    revenue_today = frappe.db.sql("""
        SELECT COALESCE(SUM(grand_total), 0) as total
        FROM `tabSales Invoice`
        WHERE posting_date = %s AND docstatus = 1
    """, date, as_dict=True)[0].total

    # Production today (kg)
    production_today = frappe.db.sql("""
        SELECT COALESCE(SUM(produced_qty), 0) as total
        FROM `tabWork Order`
        WHERE actual_end_date = %s AND docstatus = 1
    """, date, as_dict=True)[0].total

    # Deliveries today
    deliveries_today = frappe.db.count("Delivery Note", {
        "posting_date": date, "docstatus": 1
    })

    # Pending approvals
    pending_so = frappe.db.count("Sales Order", {"workflow_state": "Pending Approval"})
    pending_po = frappe.db.count("Purchase Order", {"workflow_state": "Pending Approval"})
    pending_pay = frappe.db.count("Payment Entry", {"workflow_state": "Pending Approval"})

    # Outstanding receivables
    outstanding = frappe.db.sql("""
        SELECT COALESCE(SUM(outstanding_amount), 0) as total
        FROM `tabSales Invoice`
        WHERE docstatus = 1 AND outstanding_amount > 0
    """, as_dict=True)[0].total

    message = (
        f"📊 <b>Tổng kết ngày {date}</b>\n\n"
        f"💰 Doanh thu: <b>{flt(revenue_today):,.0f} VND</b>\n"
        f"🏭 Sản lượng SX: <b>{flt(production_today):,.0f} kg</b>\n"
        f"🚚 Đơn giao hàng: <b>{deliveries_today}</b>\n\n"
        f"⏳ <b>Chờ duyệt:</b>\n"
        f"  • Đơn hàng: {pending_so}\n"
        f"  • Mua hàng: {pending_po}\n"
        f"  • Thanh toán: {pending_pay}\n\n"
        f"💳 Công nợ phải thu: <b>{flt(outstanding):,.0f} VND</b>"
    )

    url = f"https://api.telegram.org/bot{settings.bot_token}/sendMessage"
    requests.post(url, json={
        "chat_id": settings.director_chat_id,
        "text": message,
        "parse_mode": "HTML"
    }, timeout=10)
```

### 7.6. Low Stock Alert (Scheduler)

```python
# Scheduled Job: daily at 08:00
# Method: duc_an_custom.tasks.check_low_stock

import frappe
import requests

def check_low_stock():
    settings = frappe.get_single("Telegram Settings")
    if not (settings.enable_notifications and settings.bot_token):
        return

    low_items = frappe.db.sql("""
        SELECT
            b.item_code,
            i.item_name,
            b.actual_qty,
            i.reorder_level
        FROM `tabBin` b
        JOIN `tabItem` i ON b.item_code = i.name
        WHERE b.actual_qty < i.reorder_level
            AND i.reorder_level > 0
            AND b.warehouse LIKE 'DA-NVL%%'
        ORDER BY (b.actual_qty / i.reorder_level) ASC
    """, as_dict=True)

    if not low_items:
        return

    message = "⚠️ <b>Cảnh báo NVL sắp hết</b>\n\n"
    for item in low_items:
        pct = (item.actual_qty / item.reorder_level * 100) if item.reorder_level else 0
        message += (
            f"• <b>{item.item_name}</b>\n"
            f"  Tồn: {item.actual_qty:,.0f} kg / Min: {item.reorder_level:,.0f} kg ({pct:.0f}%)\n"
        )

    url = f"https://api.telegram.org/bot{settings.bot_token}/sendMessage"
    requests.post(url, json={
        "chat_id": settings.director_chat_id,
        "text": message,
        "parse_mode": "HTML"
    }, timeout=10)
```

---

## 8. Reports & Dashboards

### 8.1. Director Reports

| Report Name | Frequency | Data Source | Delivery |
|---|---|---|---|
| Tổng kết doanh thu | Daily/Weekly/Monthly | Sales Invoice (grand_total by customer, project, item_group) | Dashboard + Telegram |
| Báo cáo sản xuất | Daily | Work Order (produced_qty by item, workstation) | Dashboard + Telegram |
| Công nợ phải thu | Weekly | Accounts Receivable (aging buckets) | Report + Email |
| Tồn kho NVL | Real-time | Stock Balance by Warehouse | Dashboard + Telegram alert |
| Hiệu suất sản xuất | Monthly | Actual consumption vs BOM standard | Custom Report |
| Lãi/lỗ theo công trình | Per project completion | SI revenue - (NVL + SX + VC) per Project | Custom Report |
| Doanh thu theo Sale | Monthly | Sales Invoice by Sales Person | Report |

### 8.2. Custom Reports (Script Reports)

#### Report: Hệ số hao hụt thực tế

```python
# Report: Steel Scrap Analysis
# report_type: Script Report
# ref_doctype: Work Order

def execute(filters=None):
    columns = [
        {"fieldname": "work_order", "label": "Lệnh SX", "fieldtype": "Link", "options": "Work Order", "width": 120},
        {"fieldname": "production_item", "label": "Sản phẩm", "fieldtype": "Link", "options": "Item", "width": 200},
        {"fieldname": "bom_qty", "label": "Định mức NVL (kg)", "fieldtype": "Float", "width": 130},
        {"fieldname": "actual_qty", "label": "Thực tế tiêu hao (kg)", "fieldtype": "Float", "width": 140},
        {"fieldname": "scrap_qty", "label": "Phế liệu (kg)", "fieldtype": "Float", "width": 110},
        {"fieldname": "loss_pct", "label": "Hao hụt %", "fieldtype": "Percent", "width": 100},
        {"fieldname": "variance", "label": "Chênh lệch %", "fieldtype": "Percent", "width": 110},
    ]

    data = frappe.db.sql("""
        SELECT
            wo.name as work_order,
            wo.production_item,
            (wo.qty * bom_item.qty) as bom_qty,
            COALESCE(se_total.consumed, 0) as actual_qty,
            COALESCE(se_scrap.scrap_total, 0) as scrap_qty,
            CASE WHEN (wo.qty * bom_item.qty) > 0
                THEN ((COALESCE(se_total.consumed, 0) - wo.qty * bom_item.qty)
                    / (wo.qty * bom_item.qty) * 100)
                ELSE 0
            END as loss_pct,
            CASE WHEN bom.process_loss_percentage > 0
                THEN (((COALESCE(se_total.consumed, 0) - wo.qty * bom_item.qty)
                    / (wo.qty * bom_item.qty) * 100) - bom.process_loss_percentage)
                ELSE 0
            END as variance
        FROM `tabWork Order` wo
        JOIN `tabBOM` bom ON wo.bom_no = bom.name
        JOIN `tabBOM Item` bom_item ON bom_item.parent = bom.name AND bom_item.idx = 1
        LEFT JOIN (
            SELECT sed.work_order, SUM(sed.qty) as consumed
            FROM `tabStock Entry Detail` sed
            JOIN `tabStock Entry` se ON se.name = sed.parent
            WHERE se.stock_entry_type = 'Manufacture' AND se.docstatus = 1 AND sed.s_warehouse IS NOT NULL
            GROUP BY sed.work_order
        ) se_total ON se_total.work_order = wo.name
        LEFT JOIN (
            SELECT sed.work_order, SUM(sed.qty) as scrap_total
            FROM `tabStock Entry Detail` sed
            JOIN `tabStock Entry` se ON se.name = sed.parent
            WHERE se.stock_entry_type = 'Manufacture' AND se.docstatus = 1
                AND sed.t_warehouse LIKE '%%PL%%'
            GROUP BY sed.work_order
        ) se_scrap ON se_scrap.work_order = wo.name
        WHERE wo.docstatus = 1 AND wo.status = 'Completed'
        ORDER BY wo.creation DESC
    """, as_dict=True)

    return columns, data
```

#### Report: Lãi gộp theo công trình

```python
# Report: Gross Profit by Project
# report_type: Script Report
# ref_doctype: Project

def execute(filters=None):
    columns = [
        {"fieldname": "project", "label": "Công trình", "fieldtype": "Link", "options": "Project", "width": 200},
        {"fieldname": "customer", "label": "Khách hàng", "fieldtype": "Link", "options": "Customer", "width": 180},
        {"fieldname": "revenue", "label": "Doanh thu", "fieldtype": "Currency", "width": 150},
        {"fieldname": "material_cost", "label": "Chi phí NVL", "fieldtype": "Currency", "width": 150},
        {"fieldname": "production_cost", "label": "Chi phí SX", "fieldtype": "Currency", "width": 130},
        {"fieldname": "delivery_cost", "label": "Chi phí VC", "fieldtype": "Currency", "width": 120},
        {"fieldname": "gross_profit", "label": "Lãi gộp", "fieldtype": "Currency", "width": 150},
        {"fieldname": "margin_pct", "label": "Biên lãi %", "fieldtype": "Percent", "width": 100},
    ]

    data = frappe.db.sql("""
        SELECT
            p.name as project,
            p.customer,
            COALESCE(rev.total, 0) as revenue,
            COALESCE(mat.total, 0) as material_cost,
            COALESCE(prod.total, 0) as production_cost,
            0 as delivery_cost,
            (COALESCE(rev.total, 0) - COALESCE(mat.total, 0) - COALESCE(prod.total, 0)) as gross_profit,
            CASE WHEN COALESCE(rev.total, 0) > 0
                THEN ((COALESCE(rev.total, 0) - COALESCE(mat.total, 0) - COALESCE(prod.total, 0))
                    / COALESCE(rev.total, 0) * 100)
                ELSE 0
            END as margin_pct
        FROM `tabProject` p
        LEFT JOIN (
            SELECT project, SUM(grand_total) as total
            FROM `tabSales Invoice` WHERE docstatus = 1
            GROUP BY project
        ) rev ON rev.project = p.name
        LEFT JOIN (
            SELECT wo.project, SUM(sed.amount) as total
            FROM `tabStock Entry Detail` sed
            JOIN `tabStock Entry` se ON se.name = sed.parent
            JOIN `tabWork Order` wo ON se.work_order = wo.name
            WHERE se.stock_entry_type = 'Manufacture' AND se.docstatus = 1 AND sed.s_warehouse IS NOT NULL
            GROUP BY wo.project
        ) mat ON mat.project = p.name
        LEFT JOIN (
            SELECT wo.project, SUM(wo.total_operating_cost) as total
            FROM `tabWork Order` wo WHERE wo.docstatus = 1
            GROUP BY wo.project
        ) prod ON prod.project = p.name
        WHERE p.status != 'Cancelled'
        ORDER BY revenue DESC
    """, as_dict=True)

    return columns, data
```

---

## 9. Roles & Permissions

### 9.1. Role Profiles

```json
[
  {
    "name": "GD - Giám đốc",
    "roles": ["Director", "Sales Manager", "Stock Manager", "Manufacturing Manager",
              "Accounts Manager", "HR Manager", "Report Manager", "Dashboard Manager"]
  },
  {
    "name": "KD - Kinh doanh",
    "roles": ["Sales User", "Sales Manager"]
  },
  {
    "name": "KT - Kế toán",
    "roles": ["Accounts User", "Accounts Manager"]
  },
  {
    "name": "KHO - Kho vật tư",
    "roles": ["Stock User", "Stock Manager", "Purchase User"]
  },
  {
    "name": "SX - Sản xuất",
    "roles": ["Manufacturing User", "Manufacturing Manager"]
  },
  {
    "name": "GH - Giao hàng",
    "roles": ["Stock User"]
  },
  {
    "name": "CN - Công nhân",
    "roles": ["Manufacturing User"]
  }
]
```

### 9.2. Permission Matrix (Key Doctypes)

| Doctype | GD | KD | KT | KHO | SX | GH | CN |
|---|---|---|---|---|---|---|---|
| Sales Order | R/Approve | CRUD | R | R | R | R | — |
| Quotation | R | CRUD | — | — | — | — | — |
| Purchase Order | R/Approve | — | R | CRUD | R | — | — |
| Purchase Receipt | R | — | R | CRUD | — | — | — |
| Sales Invoice | R | R | CRUD | — | — | — | — |
| Purchase Invoice | R | — | CRUD | R | — | — | — |
| Payment Entry | R/Approve | — | CRUD | — | — | — | — |
| Work Order | R | R | — | R | CRUD | — | R |
| Job Card | R | — | — | — | CRUD | — | R/W own |
| BOM | R | R | — | R | CRUD | — | R |
| Stock Entry | R | — | — | CRUD | CRU | — | — |
| Delivery Note | R | R | R | CRUD | — | CRUD | — |
| Item | R | R | R | CRUD | R | — | — |
| Customer | R | CRUD | R | — | — | — | — |
| Supplier | R | — | R | CRUD | — | — | — |

Legend: C=Create, R=Read, U=Update, D=Delete

### 9.3. User Permissions (Data-Level Restrictions)

```python
# Sales Person sees only their customers
{
    "user": "{sales_user}",
    "allow": "Sales Person",
    "for_value": "{their_sales_person_name}",
    "apply_to_all_doctypes": 1
}

# Workers see only their Job Cards
{
    "user": "{worker_user}",
    "allow": "Workstation",
    "for_value": "{their_assigned_workstation}",
    "apply_to_all_doctypes": 0,
    "applicable_for": "Job Card"
}
```

### 9.4. Security Settings

```json
{
  "two_factor_auth": {
    "enabled_for": ["Director", "Accounts Manager"],
    "method": "OTP App (TOTP)"
  },
  "session_expiry": {
    "office_users": "08:00:00",
    "production_floor": "02:00:00"
  },
  "password_policy": {
    "min_length": 8,
    "require_special_char": true
  },
  "data_export": {
    "allowed_roles": ["Director", "Accounts Manager"],
    "restricted_doctypes": ["Payment Entry", "Journal Entry"]
  }
}
```

---

## 10. Deployment Roadmap

### 10.1. Phase Plan

| Phase | Weeks | Focus | Key Deliverables |
|---|---|---|---|
| **Phase 1: Foundation** | W1–W4 | Setup, Stock, Buying | Company setup, Item Master, Warehouse, Supplier, Purchase flow |
| **Phase 2: Selling** | W3–W6 | Selling, CRM | Customer, Quotation → SO → DN flow, Approval Workflow |
| **Phase 3: Manufacturing** | W5–W8 | Manufacturing | BOM, Routing, Workstation, Work Order, Job Card |
| **Phase 4: Accounting** | W7–W10 | Accounts | Chart of Accounts (VAS), Invoice, Payment, Financial Reports |
| **Phase 5: Automation** | W9–W12 | Workflow, Telegram, Reports | All approval flows, Telegram bot, Custom reports, Dashboards |
| **Phase 6: Go-live** | W11–W14 | UAT, Migration, Training | Data migration, User training, Go-live, Hyper-care support |

### 10.2. Module Setup Sequence

```
Week 1-2:  Company → Currency → Fiscal Year → Warehouse → Item Group
Week 2-3:  Item Master (NVL + TP + BTP + PL) → Supplier → Customer
Week 3-4:  Purchase Order → Purchase Receipt → Stock Entry basics
Week 4-5:  Quotation → Sales Order → Delivery Note → Project
Week 5-6:  Workstation → Operation → Routing → BOM
Week 6-8:  Work Order → Job Card → Stock Entry (Manufacture)
Week 7-9:  Chart of Accounts → Tax Template → Sales Invoice → Purchase Invoice
Week 9-10: Payment Entry → Bank Reconciliation → Financial Statements
Week 10-12: Workflows → Telegram Bot → Custom Reports → Workspace
Week 12-14: Data migration → UAT → Training → Go-live
```

### 10.3. Custom App Structure

```
duc_an_custom/
├── duc_an_custom/
│   ├── __init__.py
│   ├── hooks.py
│   ├── duc_an_custom/
│   │   └── doctype/
│   │       └── telegram_settings/
│   │           ├── telegram_settings.py
│   │           └── telegram_settings.json
│   ├── api/
│   │   └── telegram.py          # Telegram send helper
│   ├── tasks.py                  # Scheduled jobs (daily summary, low stock)
│   ├── overrides/                # DocType event overrides
│   │   ├── sales_order.py
│   │   ├── purchase_order.py
│   │   └── payment_entry.py
│   ├── report/
│   │   ├── steel_scrap_analysis/
│   │   │   ├── steel_scrap_analysis.py
│   │   │   └── steel_scrap_analysis.js
│   │   ├── gross_profit_by_project/
│   │   │   ├── gross_profit_by_project.py
│   │   │   └── gross_profit_by_project.js
│   │   └── production_by_workstation/
│   │       ├── production_by_workstation.py
│   │       └── production_by_workstation.js
│   └── workspace/
│       ├── dashboard_giam_doc.json
│       ├── kinh_doanh.json
│       ├── san_xuat.json
│       ├── kho_vat_tu.json
│       ├── giao_hang.json
│       ├── mua_hang.json
│       └── ke_toan.json
├── setup.py
└── requirements.txt
```

---

## 11. Appendix: Confirmation Checklist

> Items marked ⚠ require confirmation from Đức An before implementation.

| # | Item | Status | Notes |
|---|---|---|---|
| 1 | ⚠ Danh mục sản phẩm đầy đủ (ngoài deck, xà gồ, tôn) | `PENDING` | Có kèo thép nhẹ, thép hộp, mái cách nhiệt không? |
| 2 | ⚠ Danh sách NVL chính và NCC | `PENDING` | Nhập khẩu hay mua trong nước? |
| 3 | ⚠ Định mức NVL (BOM) thực tế cho từng SP | `PENDING` | **Quan trọng nhất** — cần kg NVL per đơn vị TP |
| 4 | ⚠ Hệ số hao hụt thực tế theo từng máy | `PENDING` | Hiện tại dùng ước tính 3–5% |
| 5 | ⚠ Cơ cấu tổ chức chi tiết (ai báo cáo ai) | `PENDING` | Cần để thiết kế Workflow |
| 6 | ⚠ Ngưỡng phê duyệt mua hàng / thanh toán | `PENDING` | Giả định PO: 100M, Payment: 50M |
| 7 | ⚠ Danh sách máy móc và công suất thực tế | `PENDING` | Hiện dùng ước tính chuẩn ngành |
| 8 | ⚠ Hệ thống tài khoản kế toán hiện tại | `PENDING` | Đang dùng phần mềm kế toán nào? (MISA?) |
| 9 | ⚠ Dữ liệu cần migrate (KH, NCC, tồn kho mở) | `PENDING` | Format Excel? |
| 10 | ⚠ Yêu cầu báo cáo đặc thù khác | `PENDING` | |

---

## Glossary

| Abbreviation | Vietnamese | English / ERPNext |
|---|---|---|
| NVL | Nguyên vật liệu | Raw Material |
| BTP | Bán thành phẩm | Work-in-Progress (WIP) |
| TP | Thành phẩm | Finished Goods |
| PL | Phế liệu | Scrap |
| BOM | Bảng định mức nguyên liệu | Bill of Materials |
| SO | Đơn hàng bán | Sales Order |
| PO | Đơn hàng mua | Purchase Order |
| WO | Lệnh sản xuất | Work Order |
| DN | Phiếu xuất kho giao hàng | Delivery Note |
| SI | Hóa đơn bán hàng | Sales Invoice |
| PI | Hóa đơn mua hàng | Purchase Invoice |
| SE | Phiếu kho | Stock Entry |
| MR | Yêu cầu vật tư | Material Request |
| GD | Giám đốc | Director |
| MTO | Sản xuất theo đơn hàng | Make-to-Order |
| MTS | Sản xuất sẵn tồn kho | Make-to-Stock |
| GI | Tôn mạ kẽm nhúng nóng | Galvanized Iron |
| HRC | Thép cán nóng | Hot Rolled Coil |
| CRC | Thép cán nguội | Cold Rolled Coil |
| PPGI | Tôn mạ màu | Pre-painted Galvanized Iron |

---

*— End of Document —*
*Version 1.0 | Generated 2026-03-27 | Next: Update after Đức An confirms Appendix items*
