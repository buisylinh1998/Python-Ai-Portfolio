1. Dự án xuyên suốt: Expense Tracker API
Dự án thực hành đề xuất
Xây dựng API quản lý chi tiêu cá nhân.

Các chức năng:
- Tạo khoản chi tiêu.
- Lấy danh sách chi tiêu.
- Xem chi tiết một khoản chi.
- Cập nhật khoản chi.
- Xóa khoản chi.
- Tìm kiếm theo danh mục.
- Tính tổng chi tiêu.
- Thống kê chi tiêu theo tháng.
- Đăng ký, đăng nhập.
- Xác thực JWT.
Công nghệ:
Công nghệ	Mục đích
Python	Ngôn ngữ chính
FastAPI	Xây dựng REST API
Pydantic	Validate dữ liệu
SQLAlchemy	ORM
MySQL	Database
Pytest	Unit testing
JWT	Authentication
Docker	Môi trường chạy

2. Cấu trúc folder mục tiêu
Ban đầu chúng ta sẽ sử dụng cấu trúc 3 tầng bạn vừa đưa ra, sau đó mở rộng dần khi cần.

expense_tracker/
│
├── main.py
│
├── expense_tracker/
│   ├── __init__.py
│   ├── api.py
│   ├── service.py
│   ├── storage.py
│   ├── models.py
│   └── exceptions.py
│
├── tests/
│   ├── test_service.py
│   └── test_api.py
│
├── requirements.txt
├── .env
├── .gitignore
└── README.md



Khi chuyển từ CLI sang API, api.py sẽ đảm nhiệm vai trò giao tiếp HTTP thay cho cli.py. Service và Storage vẫn giữ trách nhiệm riêng.

Sau này, khi project lớn lên, chúng ta mới tách api.py thành nhiều endpoint, models.py thành model database và schema API riêng.
3. Lộ trình bài tập thực hành
Mình chia thành 6 cấp độ. Mỗi cấp độ có bài tập Python và yêu cầu ứng dụng API.
Cấp độ 1 – Python Foundation
Nền tảng
Mục tiêu: Hiểu cú pháp Python trước khi xây dựng API.
Bài	Nội dung	Bài tập thực hành
1	Variables, Data Types	Tạo thông tin khoản chi
2	If/Else	Phân loại chi tiêu
3	For, While	Duyệt danh sách chi tiêu
4	List, Tuple	Quản lý nhiều khoản chi
5	Dictionary, Set	Thống kê theo category
6	Functions	Viết hàm tính tổng
7	Exception	Xử lý số tiền không hợp lệ
8	File JSON	Lưu và đọc dữ liệu

Ví dụ bài tập:
expenses = [    {"id": 1, "name": "Coffee", "amount": 30000},    {"id": 2, "name": "Lunch", "amount": 50000},    {"id": 3, "name": "Taxi", "amount": 70000}]



Yêu cầu:
- Tính tổng chi tiêu.
- Tìm khoản chi lớn nhất.
- Lọc khoản chi trên 40.000.
- Thống kê tổng tiền.
- Tìm khoản chi theo ID.
Cấp độ 2 – OOP và Architecture
Mục tiêu: Hiểu cách tổ chức code thành nhiều file, class và module.
Bài	Nội dung	Bài tập
9	Class, Object	Tạo class Expense
10	Constructor	Khởi tạo Expense
11	Instance Method	Viết phương thức tính toán
12	Inheritance	Tạo loại chi tiêu
13	Encapsulation	Bảo vệ dữ liệu
14	Import, Module	Tách code thành nhiều file
15	Layered Architecture	CLI → Service → Storage
16	Pytest	Test service

Kết quả: Hoàn thành Expense Tracker chạy bằng terminal, lưu dữ liệu JSON.
Cấp độ 3 – REST API với FastAPI
Bắt đầu làm API thực tế
Đây là giai đoạn rất quan trọng.
Bài	Nội dung	API/bài tập
17	HTTP, REST, JSON	Hiểu request/response
18	FastAPI cơ bản	Tạo GET /health
19	Path Parameters	GET /expenses/{id}
20	Query Parameters	GET /expenses?category=food
21	POST	POST /expenses
22	PUT, PATCH	Cập nhật chi tiêu
23	DELETE	Xóa chi tiêu
24	Pydantic	Validate request body
25	HTTP Status Codes	200, 201, 400, 404, 422, 500
26	Exception Handling	Xử lý lỗi thống nhất

Ví dụ API cần hoàn thành:
Method	Endpoint	Chức năng
GET	/expenses	Danh sách
GET	/expenses/{id}	Chi tiết
POST	/expenses	Tạo mới
PUT	/expenses/{id}	Cập nhật
DELETE	/expenses/{id}	Xóa
GET	/expenses/stats	Thống kê

Kết quả: Bạn có một REST API chạy được và có thể test bằng Swagger UI.
Cấp độ 4 – Database và Repository
Làm việc với dữ liệu thực tế
Chuyển từ lưu JSON sang MySQL.
Bài	Nội dung	Bài tập
27	SQL cơ bản	SELECT, INSERT, UPDATE, DELETE
28	SQLAlchemy	Kết nối MySQL
29	Database Model	Tạo bảng Expense
30	Repository	Tách truy vấn DB
31	CRUD Database	Thực hiện CRUD thật
32	Relationship	Expense – Category
33	Transaction	Commit, Rollback
34	Pagination	Phân trang danh sách
35	Filtering, Sorting	Lọc và sắp xếp

Cấu trúc lúc này mở rộng thành:
expense_tracker/
│
├── api/
│   ├── expense.py
│   └── category.py
│
├── models/
│   ├── expense.py
│   └── category.py
│
├── schemas/
│   ├── expense.py
│   └── category.py
│
├── repositories/
│   ├── expense_repository.py
│   └── category_repository.py
│
├── services/
│   ├── expense_service.py
│   └── category_service.py
│
├── core/
│   ├── database.py
│   └── config.py
│
└── main.py


Đây là lúc bạn cần hiểu rõ sự khác nhau giữa:
- Model: cấu trúc bảng database.
- Schema: dữ liệu API nhận vào và trả ra.
- Repository: truy vấn database.
- Service: xử lý nghiệp vụ.
- API: nhận HTTP request và trả response.
Cấp độ 5 – Authentication và Advanced API
Bài	Nội dung	Bài tập
36	Password Hashing	Hash mật khẩu bằng bcrypt
37	Register	POST /auth/register
38	Login	POST /auth/login
39	JWT	Tạo và xác minh token
40	Middleware/Dependencies	Xác thực request
41	Authorization	Phân quyền user
42	CORS	Cho phép frontend truy cập
43	Background Tasks	Xử lý tác vụ nền
44	Async/Await	Xử lý bất đồng bộ
45	API Testing	Test toàn bộ API

Cấp độ 6 – Chuyển sang AI Engineer
Mục tiêu nghề nghiệp
Sau khi đã hiểu Python và API, chúng ta bắt đầu tích hợp AI.
Bài	Nội dung	Bài tập thực tế
46	NumPy	Xử lý dữ liệu số
47	Pandas	Đọc và phân tích dữ liệu
48	Machine Learning	Dự đoán chi tiêu
49	LLM API	Tích hợp mô hình ngôn ngữ
50	Prompt Engineering	Xây dựng prompt phân tích
51	Embeddings	Chuyển văn bản thành vector
52	Vector Database	Lưu trữ embedding
53	RAG	Hỏi đáp trên tài liệu
54	AI Agent	Agent sử dụng tools
55	AI Backend	Hoàn thiện AI REST API

Ví dụ tính năng AI cuối dự án:

Người dùng gửi:
{
    "question": "Tháng này tôi tiêu nhiều tiền nhất vào đâu?"
}


API trả về:
{
    "answer": "Bạn chi tiêu nhiều nhất vào ăn uống.",
    "analysis": {
        "food": 3500000,
        "transport": 1200000,
        "shopping": 2000000
    }
}


Đây là ứng dụng kết hợp dữ liệu thực tế từ database với LLM để phân tích và diễn giải. LLM không nên tự bịa ra số liệu; phần tính toán phải được thực hiện từ dữ liệu đáng tin cậy.