"""Ước lượng chi phí token của chuỗi DOM bằng biểu thức chính quy."""

import re


class DOMTokenizer:
    """Ước lượng bằng regex; không phải tokenizer thực của bất kỳ mô hình nào."""

    # Tách cụm chữ số, dấu câu và khoảng trắng để áp dụng hệ số ước lượng.
    TOKEN_PATTERN = re.compile(r"\w+|[^\w\s]|\s+", re.UNICODE)

    @classmethod
    def count_tokens(cls, text: str) -> int:
        """Trả số token ước lượng, có hệ số riêng cho từ dài và khoảng trắng."""
        if not text:
            return 0
        matches = cls.TOKEN_PATTERN.findall(text)
        count = 0
        for token in matches:
            if token.isspace():
                # Mỗi bốn ký tự trắng được tính xấp xỉ một token; mỗi cụm tối thiểu một.
                count += max(1, len(token) // 4)
            elif len(token) > 8:
                # Từ dài có thể tách thành nhiều token, nên quy đổi theo từng nhóm bốn ký tự.
                count += (len(token) + 3) // 4
            else:
                count += 1
        return count

