# Báo cáo giám sát giao dịch đa kênh

**Câu hỏi vận hành.** Với tối đa 12 lượt rà soát mỗi ngày, đội giám sát nên ưu tiên đối chiếu những dấu hiệu nào? Dữ liệu gồm 10.000 giao dịch mô phỏng, chấm điểm theo thông tin đã có tại thời điểm từng giao dịch. Một hồ sơ tương ứng với một khách hàng trong một ngày UTC.

## Kết quả kiểm tra độc lập theo thời gian

| 30 ngày cuối, cùng khách hàng và cùng giới hạn xử lý | So với giao dịch liền trước | Hồ sơ hành vi 30 ngày và quy tắc đa kênh |
|---|---:|---:|
| Hồ sơ được giao | 360 | 221 |
| Hồ sơ trùng sự kiện rủi ro mô phỏng | 61 | 95 |
| Cảnh báo trên hồ sơ thông thường | 299 | 126 |
| Precision | 16,94% | 42,99% |
| Recall | 46,92% | 73,08% |

Bộ quy tắc hành vi phát hiện thêm 34 hồ sơ với ít hơn 139 lượt rà soát. Trong 35 hồ sơ bị bỏ sót, 20 thuộc kịch bản giao dịch có ít dấu hiệu bất thường. Gỡ giới hạn 12 lượt/ngày đưa thêm ba hồ sơ vào hàng đợi và cả ba đều là hồ sơ thông thường.

## Quy tắc nào đóng góp vào quyết định?

Lần lượt bỏ điểm của từng tín hiệu rồi tính lại xếp hạng từ đầu, giữ ngưỡng 3 và tối đa 12 hồ sơ/ngày. Kết quả dưới đây tính trên cùng 30 ngày cuối. Đây là phân tích độ nhạy sau đánh giá. Một thay đổi quy tắc cần được kiểm tra trên giai đoạn mới.

| Tín hiệu bị bỏ | Số hồ sơ cần xem | Phát hiện đúng | Cảnh báo trên hồ sơ thông thường | Nhận xét |
|---|---:|---:|---:|---|
| Không bỏ tín hiệu | 221 | 95 | 126 | Mốc so sánh |
| Giao dịch dồn trong 10 phút | 188 | 73 | 115 | Mất 22 sự kiện khi tiết kiệm 33 lượt xem |
| Số tiền vượt thông lệ | 156 | 94 | 62 | Giảm 64 cảnh báo trên hồ sơ thông thường, bỏ sót thêm một sự kiện |
| Kênh mới | 198 | 95 | 103 | Giảm 23 lượt xem, giữ số phát hiện trên mẫu này |
| Mua nhỏ rồi rút tiền ATM | 221 | 95 | 126 | Quy tắc khác đã đủ đưa các hồ sơ này vào hàng đợi |

**Đề xuất để kiểm tra tiếp.** Thử yêu cầu thêm bằng chứng như người nhận mới khi chỉ có tín hiệu số tiền vượt thông lệ. Giữ tín hiệu giao dịch dồn làm ưu tiên rà soát. Không cộng các mức cải thiện trong bảng vì nhiều quy tắc cùng kích hoạt trên một hồ sơ. [Đủ chín thử nghiệm](rule_sensitivity.csv)

## Cách đọc số liệu

- Hàng đợi điều tra cả 90 ngày dùng ngưỡng cố định 5 điểm, tạo 185 hồ sơ. Hàng đợi backtest trong 30 ngày cuối dùng ngưỡng đã chọn trên 30 ngày hiệu chỉnh trước đó. Hai số lượng hồ sơ trả lời hai câu hỏi khác nhau.
- Nhãn rủi ro nằm ở cấp khách hàng–ngày. Một hồ sơ được tính là phát hiện đúng khi được giao và trùng khách hàng–ngày có sự kiện mô phỏng.
- Các chuỗi rút tiền ATM và giao dịch dồn được mô phỏng theo mẫu lặp. Kết quả phát hiện toàn bộ hai nhóm này phản ánh cấu trúc dữ liệu. Số sự kiện chỉ là số mô phỏng, không phải số vụ gian lận đã xác minh ngoài thực tế.
