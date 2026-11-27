# Hồ sơ điều tra mẫu

Ba biên bản minh họa từ sổ giao dịch mặc định. Thời gian hiển thị theo UTC.

## #1111 · Thanh toán nhỏ và rút tiền

KH 365 · 14 điểm · 5 giao dịch trước đó, trung bình 593,477 VND.

| Mã | Thời điểm UTC | Kênh | VND | Đối tác hoặc ATM | Điểm |
|---:|---|---|---:|---|---:|
| 209 | 02/01 19:02:19 | Web | 1,914,224 | B365-4 | 0 |
| 332 | 04/01 08:05:42 | E-commerce | 866,255 | M003 | 0 |
| 581 | 06/01 09:47:00 | Mobile | 121,907 | B365-3 | 0 |
| 1108 | 10/01 20:09:37 | E-commerce | 25,000 | M030 | 0 |
| 1109 | 10/01 20:13:37 | iPOS | 40,000 | M001 | 0 |
| 1111 | 10/01 20:18:37 | ATM | 4,000,000 | ATM-Ha Noi-14 | 14 |

**Tín hiệu tại giao dịch đại diện** · new_channel, amount_outlier, burst, cross_channel_cashout.

**Hướng xử lý.** Chuyển điều tra. Đối chiếu xác nhận của chủ thẻ ở cả ba thời điểm và mã ATM. Năm giao dịch lịch sử là mẫu nhỏ để ước lượng mức chi tiêu thường lệ.

## #6954 · Thiết bị và người nhận dùng chung

KH 443 · 12 điểm · 6 giao dịch trước đó, trung bình 1,394,589 VND.

| Mã | Thời điểm UTC | Kênh | VND | Đối tác hoặc ATM | Điểm |
|---:|---|---|---:|---|---:|
| 4047 | 06/02 17:07:57 | E-commerce | 575,807 | M077 | 2 |
| 4372 | 09/02 18:20:32 | iPOS | 4,438,483 | M100 | 3 |
| 4870 | 14/02 10:34:32 | iPOS | 1,448,910 | M036 | 0 |
| 5449 | 19/02 15:30:43 | Web | 424,070 | B443-2 | 1 |
| 6075 | 25/02 09:41:42 | iPOS | 1,250,305 | M054 | 0 |
| 6887 | 03/03 20:19:13 | Web | 229,959 | B443-2 | 2 |
| 6954 | 04/03 13:39:40 | Mobile | 629,180 | BEN-2 | 12 |

**Tín hiệu tại giao dịch đại diện** · new_device, new_ip, new_channel, shared_device, linked_beneficiary.

Giao dịch liên quan #6953 của KH 118 có thiết bị POOL-2 và người nhận BEN-2.

Giao dịch liên quan #6949 của KH 139 có thiết bị POOL-2 và người nhận BEN-2.

Giao dịch liên quan #6931 của KH 395 có thiết bị POOL-2 và người nhận BEN-2.

**Hướng xử lý.** Chuyển điều tra quan hệ giữa hai tài khoản và người nhận. Số tiền thấp hơn bình quân lịch sử. Xác minh khả năng dùng chung thiết bị hợp lệ trước khi kết luận.

## #1479 · Cảnh báo có bằng chứng đối trọng

KH 337 · 7 điểm · 6 giao dịch trước đó, trung bình 3,246,973 VND.

| Mã | Thời điểm UTC | Kênh | VND | Đối tác hoặc ATM | Điểm |
|---:|---|---|---:|---|---:|
| 42 | 01/01 13:01:20 | POS | 783,812 | M002 | 0 |
| 157 | 02/01 13:02:18 | ATM | 543,603 | ATM-Hai Phong-6 | 0 |
| 158 | 02/01 13:03:48 | ATM | 543,603 | ATM-Hai Phong-15 | 0 |
| 159 | 02/01 13:05:18 | ATM | 543,603 | ATM-Hai Phong-18 | 0 |
| 757 | 07/01 17:57:08 | iPOS | 752,854 | M025 | 0 |
| 798 | 08/01 11:29:51 | POS | 16,314,361 | M087 | 3 |
| 1479 | 14/01 10:27:00 | Mobile | 15,349,481 | B337-3 | 7 |

**Tín hiệu tại giao dịch đại diện** · new_device, new_ip, new_channel, amount_outlier.

**Hướng xử lý.** Yêu cầu xác minh người nhận và thiết bị. Giao dịch POS trước đó cho thấy khách từng chi số tiền tương tự. Nhãn mô phỏng sau rà soát là giao dịch thông thường.
