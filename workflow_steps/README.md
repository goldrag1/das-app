# Workflow Steps

Visual workflow progress panel cho ERPNext v16. Hiển thị các bước phê duyệt trực quan trên sidebar phải của form, giúp người dùng biết document đang ở bước nào, ai đã duyệt, và thao tác duyệt/từ chối trực tiếp.

## Tính năng

- **Tự động phát hiện** DocType nào có Workflow và hiển thị panel
- **4 trạng thái hiển thị**: Hoàn thành (xanh lá), Đang xử lý (xanh dương), Chờ (xám), Bị từ chối (đỏ)
- **Lịch sử phê duyệt**: Hiển thị ai đã duyệt từng bước và khi nào
- **Nút hành động**: Duyệt/Từ chối ngay trong sidebar, không cần tìm nút trên toolbar
- **Tùy chỉnh label**: Đổi tên hiển thị cho từng bước (ví dụ: "Pending Approval" -> "Trưởng BP duyệt")
- **Không xung đột**: Toolbar workflow actions của ERPNext vẫn hoạt động bình thường
- **Zero backend**: Không tạo DocType, không API, không trang web. Thuần JS + CSS

## Cài đặt

```bash
# Tải app
bench get-app https://github.com/your-org/workflow_steps.git

# Cài đặt trên site
bench --site your-site.localhost install-app workflow_steps

# Chạy migrate để sync Custom Fields
bench --site your-site.localhost migrate
```

## Cách sử dụng

### Bước 1: Tạo Workflow cho DocType

Vào **Setup > Workflow** và tạo workflow cho DocType bạn muốn (ví dụ: Purchase Order, Sales Invoice...).

Ví dụ workflow "PO Approval":

| State            | Doc Status | Allow Edit       |
| ---------------- | ---------- | ---------------- |
| Draft            | 0          | Purchase User    |
| Pending Approval | 0          | Purchase Manager |
| Approved         | 1          | Purchase Manager |
| Rejected         | 0          | Purchase User    |

Transitions:

| State            | Action              | Next State       | Allowed          |
| ---------------- | ------------------- | ---------------- | ---------------- |
| Draft            | Submit for Approval | Pending Approval | Purchase User    |
| Pending Approval | Approve             | Approved         | Purchase Manager |
| Pending Approval | Reject              | Rejected         | Purchase Manager |
| Rejected         | Revise              | Draft            | Purchase User    |

### Bước 2: Mở document

Mở bất kỳ document nào thuộc DocType đã cấu hình Workflow. Panel workflow steps sẽ **tự động xuất hiện** ở trên cùng sidebar phải.

### Bước 3: Thao tác

- **Xem tiến trình**: Panel hiển thị tất cả các bước, bước nào đã hoàn thành (check xanh), bước nào đang chờ (xanh dương)
- **Duyệt/Từ chối**: Nếu bạn có quyền thao tác ở bước hiện tại, nút hành động sẽ xuất hiện ngay trong panel
- **Xem lịch sử**: Các bước đã hoàn thành hiển thị tên người duyệt và thời gian

## Tùy chỉnh

### Đổi tên hiển thị cho từng bước

Mặc định, panel hiển thị tên state từ Workflow (ví dụ: "Pending Approval"). Để hiển thị tên tiếng Việt thân thiện hơn:

1. Vào **Setup > Workflow > [Tên Workflow]**
2. Trong bảng **States**, mỗi state row có 2 trường mới:
   - **Step Label**: Tên hiển thị thay thế (ví dụ: "Trưởng BP duyệt")
   - **Step Description**: Mô tả ngắn hiển thị dưới tên bước (tùy chọn)
3. Lưu Workflow

Ví dụ:

| State            | Step Label      | Step Description             |
| ---------------- | --------------- | ---------------------------- |
| Draft            | Tạo nháp        | Nhân viên tạo đơn mua hàng   |
| Pending Approval | Trưởng BP duyệt | Chờ trưởng bộ phận phê duyệt |
| Approved         | Đã duyệt        | Đơn hàng được chấp thuận     |
| Rejected         | Bị từ chối      | Cần chỉnh sửa và gửi lại     |

### Phân biệt nút Duyệt và Từ chối

App tự động phân biệt action nào là "duyệt" (nút xanh) và action nào là "từ chối" (nút đỏ) dựa trên:

1. Action chuyển document **lùi về** state trước trong danh sách -> Từ chối (đỏ)
2. Tên action chứa từ khóa `reject`, `cancel`, `từ chối`, `hủy` -> Từ chối (đỏ)
3. Tất cả action khác -> Duyệt (xanh)

Không cần cấu hình gì thêm.

## Cơ chế hoạt động

### Kiến trúc

```
workflow_steps/
  hooks.py                    # Khai báo app_include_js/css và fixtures
  fixtures/
    custom_field.json         # 2 Custom Fields trên Workflow Document State
  public/
    js/workflow_steps.js      # Toàn bộ logic (~280 dòng)
    css/workflow_steps.css    # Styles cho stepper (~200 dòng)
```

### Luồng xử lý

```
1. Frappe load trang form
   |
2. workflow_steps.js được include qua app_include_js
   |
3. init() đăng ký listener cho page-change event + polling
   |
4. Khi phát hiện cur_frm có sidebar:
   - Kiểm tra DocType có Workflow không (frappe.workflow.get_state_fieldname)
   - Nếu không có -> bỏ qua
   |
5. Nếu có Workflow:
   - Đọc workflow states từ frappe.workflow.workflows[doctype]
   - Đọc trạng thái hiện tại từ frm.doc[workflow_state_field]
   - Fetch lịch sử phê duyệt từ Comment (type=Workflow)
   - Fetch transitions cho user hiện tại từ frappe.model.workflow.get_transitions
   |
6. Build danh sách steps:
   - States trước current_idx -> completed (xanh)
   - State tại current_idx -> current (xanh dương)
   - States sau current_idx -> pending (xám)
   - Document bị cancelled -> current state hiện rejected (đỏ)
   |
7. Render HTML stepper và inject vào sidebar
   - Insert sau section đầu tiên (tên document)
   - Bind click handlers cho action buttons
   |
8. Khi user click action button:
   - Gọi frappe.model.workflow.apply_workflow
   - Reload form -> panel tự cập nhật
```

### Nguồn dữ liệu

| Dữ liệu                   | Nguồn             | Cách lấy                                                                |
| ------------------------- | ----------------- | ----------------------------------------------------------------------- |
| Danh sách states          | Workflow metadata | `frappe.workflow.workflows[doctype].states` (pre-loaded trong bootinfo) |
| Trạng thái hiện tại       | Document field    | `frm.doc[workflow_state_field]`                                         |
| Ai đã duyệt, khi nào      | Comment DocType   | `frappe.client.get_list` filter `comment_type=Workflow`                 |
| Actions cho user hiện tại | Server API        | `frappe.model.workflow.get_transitions`                                 |
| Label tùy chỉnh           | Custom Field      | `state_doc.workflow_step_label` (trên Workflow Document State)          |

### Custom Fields

App tạo 2 Custom Fields trên DocType `Workflow Document State` (child table của Workflow):

| Field                       | Type       | Mục đích                        |
| --------------------------- | ---------- | ------------------------------- |
| `workflow_step_label`       | Data       | Tên hiển thị thay thế cho state |
| `workflow_step_description` | Small Text | Mô tả ngắn dưới tên bước        |

Các fields này được sync qua fixture khi chạy `bench migrate`.

### Phát hiện form và injection

Frappe v16 SPA không có global hook đáng tin cậy cho `app_include_js` khi form load. App sử dụng kết hợp:

1. **`page-change` event**: Phát hiện khi user chuyển trang trong SPA
2. **Polling**: Kiểm tra `cur_frm` mỗi 500ms trong 10 giây đầu sau page load
3. **Dedup**: Ghi nhớ `doctype:docname:state` đã render, tránh render lại không cần thiết

Panel được inject vào `frm.sidebar.sidebar` bằng jQuery, sau section đầu tiên (tên document) và trước các section Assign/Attachments/Tags/Share.

## Hiệu suất

- **Không gọi API thêm** ngoài 2 calls nhẹ: fetch Comment history + get_transitions
- Workflow metadata đã được pre-load trong bootinfo (không tốn request)
- Panel chỉ render khi mở form có Workflow, không ảnh hưởng form khác
- Dedup rendering: cùng document + cùng state thì không render lại

## Các trường hợp đặc biệt

| Trường hợp                        | Hành vi                                                               |
| --------------------------------- | --------------------------------------------------------------------- |
| DocType không có Workflow         | Panel không hiển thị. Không ảnh hưởng gì                              |
| Document mới (chưa lưu)           | Hiển thị state đầu tiên là current, không có lịch sử                  |
| Document đã hủy (Cancelled)       | Bước hiện tại hiển thị biểu tượng đỏ (rejected)                       |
| User không có quyền thao tác      | Panel vẫn hiện tiến trình (read-only), không có nút action            |
| Workflow có điều kiện (condition) | Chỉ hiện actions mà server cho phép (conditions đánh giá server-side) |
| Chuyển nhanh giữa các document    | Panel tự cập nhật cho document mới, không bị stuck                    |

## Gỡ cài đặt

```bash
bench --site your-site.localhost uninstall-app workflow_steps
```

Custom Fields sẽ bị xóa tự động. Workflow data không bị ảnh hưởng.

## Yêu cầu

- Frappe v16+
- ERPNext v16+ (tùy chọn, cần nếu dùng với DocTypes ERPNext)

## Giấy phép

MIT - DCNet (info@dcnet.vn)
