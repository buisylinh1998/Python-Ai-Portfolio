"""NGÀY 1 — ĐÁP ÁN.

Chỉ mở file này sau khi TỰ LÀM xong, hoặc stuck quá 30 phút.
Mỗi khối có bình luận giải thích "tại sao" — đọc kỹ phần đó, quan trọng hơn code.
"""

CURRENT_YEAR = 2026

# ----------------------------------------------------------
# BÀI 1: Lời chào
# ----------------------------------------------------------
name = input("Tên bạn là gì? ")
age_text = input("Bạn bao nhiêu tuổi? ")
age = int(age_text)                # input() luôn trả CHUỖI — "25" != 25, phải đổi
birth_year = CURRENT_YEAR - age    # giờ mới nhân/chia/cộng được như số
print(f"Chào {name}, bạn {age} tuổi, sinh khoảng năm {birth_year}.")

# ----------------------------------------------------------
# BÀI 2: BMI
# ----------------------------------------------------------
weight = float(input("Cân nặng (kg)? "))    # float vì cân nặng có thể 65.5
height = float(input("Chiều cao (m)? "))    # 1.7 chẳng hạn — int() sẽ gãy
bmi = weight / (height * height)            # hoặc: weight / height ** 2
print(f"BMI của bạn: {bmi:.2f}")            # :.2f = làm tròn 2 chữ số thập phân
if bmi < 18.5:
    print("Đánh giá: Thiếu cân")
elif bmi <= 24.9:
    print("Đánh giá: Bình thường")
else:
    print("Đánh giá: Thừa cân")

# ----------------------------------------------------------
# BÀI 3: Đổi thời gian
# ----------------------------------------------------------
total_minutes = int(input("Số phút? "))
hours = total_minutes // 60       # // chia lấy nguyên — y hệt Go
minutes = total_minutes % 60      # % lấy dư
print(f"{total_minutes} phút = {hours} giờ {minutes} phút")

# ----------------------------------------------------------
# BÀI 4: Máy tính đơn giản
# ----------------------------------------------------------
a = float(input("Số thứ nhất: "))
b = float(input("Số thứ hai: "))
op = input("Phép toán (+ - * /): ")

if op == "+":
    print(f"{a} + {b} = {a + b}")
elif op == "-":
    print(f"{a} - {b} = {a - b}")
elif op == "*":
    print(f"{a} * {b} = {a * b}")
elif op == "/":
    if b == 0:
        print("Không chia được cho 0!")     # if thường — tuần 5 học try/except đúng chuẩn
    else:
        print(f"{a} / {b} = {a / b}")
else:
    print(f"Không hiểu phép toán '{op}'")
