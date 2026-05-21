from tools.validate_tools import searchsploit_tool, curl_tool

def run_test():
    print("="*50)
    print("KIỂM TRA HỆ THỐNG VALIDATE TOOLS")
    print("="*50)

    # TEST 1: Kiểm tra Searchsploit với CVE (Sửa lỗi illegal option -- 2)
    print("\n[TEST 1] Tìm kiếm CVE-2024- (Xử lý dấu gạch ngang)")
    result_search = searchsploit_tool(query="2024-", mode="search")
    print("-" * 20)
    print(result_search)

    # TEST 2: Kiểm tra Searchsploit xem mã nguồn (Examine)
    # Thử xem ID 52331 (một exploit phổ biến)
    print("\n[TEST 2] Xem nội dung Exploit ID: 52331")
    result_examine = searchsploit_tool(query="52331", mode="examine")
    print("-" * 20)
    # In 300 ký tự đầu để kiểm tra xem có lấy được code không
    print(result_examine[:300] + "..." if len(result_examine) > 300 else result_examine)

    # TEST 3: Kiểm tra Curl GET
    print("\n[TEST 3] Thử nghiệm Curl GET (example.com)")
    result_get = curl_tool(url="http://example.com", method="GET")
    print("-" * 20)
    print(result_get[:150] + "...") # In header và một chút body

    # TEST 4: Kiểm tra Curl POST (Gửi payload)
    print("\n[TEST 4] Thử nghiệm Curl POST (Gửi dữ liệu giả lập)")
    result_post = curl_tool(
        url="https://httpbin.org/post", 
        method="POST", 
        data="cve=2024-test&status=validated"
    )
    print("-" * 20)
    print(result_post)

    print("\n" + "="*50)
    print("HOÀN TẤT KIỂM TRA")
    print("="*50)

if __name__ == "__main__":
    run_test()