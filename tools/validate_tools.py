import subprocess
import shlex

def searchsploit_tool(query: str, mode: str = "search"):
    """
    Tìm kiếm hoặc xem mã khai thác từ Exploit-DB (Searchsploit).
    
    Args:
        query (str): CVE ID (ví dụ: '2023-1389') hoặc EDB-ID (ví dụ: '50592').
        mode (str): 
            - 'search': Tìm kiếm danh sách exploit dựa trên CVE/Keyword.
            - 'examine': Xem nội dung chi tiết của một mã khai thác (Yêu cầu query là số EDB-ID).
    """
    try:
        if mode == "search":
            # Xử lý để tránh lỗi 'illegal option -- 2' bằng cách bọc query vào list subprocess
            clean_query = query.upper().replace("CVE-", "")
            if "-" in clean_query:
                # Nếu có dấu gạch ngang, ép dùng flag --cve để tìm kiếm chính xác
                cmd = ["searchsploit", "--cve", clean_query]
            else:
                cmd = ["searchsploit", query]
        
        elif mode == "examine":
            # Chặn lỗi nếu Agent truyền vào chuỗi thay vì số ID
            if not query.isdigit():
                return "VALIDATION_ERROR: Chế độ 'examine' (-x) yêu cầu EDB-ID phải là số (ví dụ: 50592)."
            cmd = ["searchsploit", "-x", query]
        
        else:
            return "VALIDATION_ERROR: Mode không hợp lệ. Chỉ chấp nhận 'search' hoặc 'examine'."

        # Thực thi với PAGER=cat để output in thẳng ra console cho AI đọc
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30, env={'PAGER': 'cat'})

        if result.stderr and "illegal option" in result.stderr:
            return f"TERMINAL_ERROR: Sai cú pháp lệnh. Chi tiết: {result.stderr.strip()}"
        
        if "No Results" in result.stdout:
            return f"NOT_FOUND: Không tìm thấy kết quả cho '{query}'. Hãy chạy 'searchsploit -u' để cập nhật DB."

        return result.stdout

    except Exception as e:
        return f"SYSTEM_ERROR: Lỗi thực thi Searchsploit: {str(e)}"


def curl_tool(url: str, method: str = "GET", data: str = None, headers: str = None):
    """
    Gửi request HTTP (Curl) để thực thi payload hoặc kiểm tra mục tiêu.
    
    Args:
        url (str): URL mục tiêu.
        method (str): Phương thức (GET, POST, etc.).
        data (str): Payload gửi đi (cho POST).
        headers (str): Các header tùy chỉnh (định dạng 'Key: Value').
    """
    try:
        # -s: im lặng, -i: lấy cả header, -L: tự động chuyển hướng
        cmd = ["curl", "-s", "-i", "-L", "-X", method.upper(), url]
        
        if headers:
            for h in headers.split(';'):
                if ":" in h:
                    cmd.extend(["-H", h.strip()])
        
        if data:
            cmd.extend(["-d", data])

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=20)

        if not result.stdout:
            return f"CONNECTION_ERROR: {result.stderr if result.stderr else 'Không có phản hồi.'}"

        # Giới hạn output trả về cho AI (Tránh tràn context theo Rule 02)
        return result.stdout[:2000]

    except Exception as e:
        return f"SYSTEM_ERROR: Lỗi thực thi Curl: {str(e)}"