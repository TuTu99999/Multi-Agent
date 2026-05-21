import os
import requests
import getpass

# Yêu cầu người dùng nhập token một cách an toàn
print("🔑 Vui lòng dán GitHub Token của bạn vào đây và nhấn Enter:")
github_token = getpass.getpass()

endpoint = "https://models.github.ai/inference/chat/completions"

# Kiểm tra xem token có được nhập không
if not github_token:
    print("❌ Lỗi: Bạn chưa nhập token.")
    exit()

print(f"🔗 Endpoint: {endpoint}")

# Dữ liệu gửi đi (payload)
payload = {
    "model": "gpt-4o",
    "messages": [{"role": "user", "content": "Hello!"}],
    "max_tokens": 10
}

# Header chứa token xác thực
headers = {
    "Authorization": f"Bearer {github_token}",
    "Content-Type": "application/json"
}

print("\n🚀 Đang gửi yêu cầu test đến Azure AI...")

try:
    response = requests.post(endpoint, json=payload, headers=headers, timeout=15)

    # In ra status code và nội dung response
    print(f"\n✅ HTTP Status Code: {response.status_code}")
    
    try:
        response_json = response.json()
        print("📝 Response Body:")
        print(response_json)
    except requests.exceptions.JSONDecodeError:
        print("📝 Response Body (không phải JSON):")
        print(response.text)


    if response.status_code == 200:
        print("\n🎉 THÀNH CÔNG! Token và endpoint của bạn hợp lệ.")
    elif response.status_code == 401:
        print("\n🔥 LỖI 401: Unauthorized! Token bạn vừa dán KHÔNG hợp lệ. Hãy kiểm tra lại quyền 'copilot' hoặc tạo token mới.")
    elif response.status_code == 404:
         print("\n🔥 LỖI 404: Not Found! Endpoint có thể sai hoặc model không tồn tại.")
    else:
        print(f"\n🔥 LỖI {response.status_code}: Có lỗi xảy ra từ phía server.")

except requests.exceptions.RequestException as e:
    print(f"\n❌ Lỗi kết nối: Không thể kết nối đến endpoint. Vui lòng kiểm tra mạng hoặc firewall.")
    print(f"   Chi tiết: {e}")

