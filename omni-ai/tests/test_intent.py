"""G3 test — Intent Detection: rule-based, bỏ dấu, ranh giới từ."""
import pytest

from omni_ai.intent.service import assert_supported, detect_intent


@pytest.mark.parametrize("question,expected", [
    ("Phân tích dữ liệu bán hàng giúp tôi", "data_analysis"),
    ("Vẽ biểu đồ doanh thu", "data_analysis"),
    ("Tìm trên mạng tin tức mới nhất về AI", "web_research"),
    ("Đọc tài liệu PDF tôi vừa upload", "document_qa"),
    ("Viết code python tạo hàm tính tổng", "coding"),
    ("Đặt lịch tự động chạy báo cáo", "automation"),
    ("Xin chào", "general_qa"),
    ("Hôm nay ăn gì tốt", "general_qa"),
])
def test_detect_intent(question, expected):
    assert detect_intent(question) == expected


def test_deaccented_question_still_detected():
    assert detect_intent("phan tich du lieu giup toi") == "data_analysis"


def test_assert_supported_rejects_unknown():
    import pytest as _pytest
    with _pytest.raises(Exception):
        assert_supported("khong-ton-tai")
