import os
import sys
import asyncio
from pathlib import Path
from bs4 import BeautifulSoup
import dotenv # Thêm thư viện này
from model_client import model_client

# Nạp biến môi trường từ file .env (nếu có)
dotenv.load_dotenv()

# Import đúng class cho AutoGen
try:
    from autogen_core.models import UserMessage, SystemMessage
except ImportError:
    UserMessage = None

# ============================================================================
# 1. HÀM TRÍCH XUẤT TEXT TỪ HTML
# ============================================================================

def extract_report_content(html_path: str, max_chars: int = 8000) -> str:
    try:
        if not os.path.exists(html_path):
            return f"❌ Không tìm thấy file: {html_path}"
        with open(html_path, 'r', encoding='utf-8') as f:
            soup = BeautifulSoup(f, 'html.parser')
            for script in soup(["script", "style"]):
                script.decompose()
            text = soup.get_text(separator='\n', strip=True)
            return text[:max_chars] if len(text) > max_chars else text
    except Exception as e:
        return f"❌ Lỗi đọc file: {str(e)}"

# ============================================================================
# 2. HÀM CALL LLM (ASYNC)
# ============================================================================

async def _call_llm_async(prompt: str) -> str:
    # KIỂM TRA TOKEN TRƯỚC KHI GỌI
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return "❌ LỖI: Biến GITHUB_TOKEN chưa được thiết lập trong môi trường Python."

    try:
        # Cấu hình Message
        if UserMessage:
            messages = [
                SystemMessage(content="Bạn là một chuyên gia bảo mật."),
                UserMessage(content=prompt, source="user")
            ]
        else:
            messages = [{"role": "user", "content": prompt}]
        
        # Gọi Client
        response = await model_client.create(messages)
        
        # Trích xuất content (AutoGen style)
        if hasattr(response, 'content'):
            return response.content
        return str(response)
    
    except Exception as e:
        return f"❌ Lỗi trong async call: {str(e)}"

# ============================================================================
# 3. MAIN - FLOW CHÍNH (CHUYỂN HẾT SANG ASYNC)
# ============================================================================

async def main():
    print("=" * 80)
    print("🔍 ORCHESTRATION REPORT GENERATOR - FIXED")
    print("=" * 80)
    
    base_dir = "/home/phamtu/Project/Web/multi_agent/report_html"
    html_files = {
        "osmedeus_1": f"{base_dir}/summary (3).html",
        "osmedeus_2": f"{base_dir}/benchmark-nuclei.html",
        "zap": f"{base_dir}/2026-04-19-ZAP-Report-.html",
    }
    
    report_contents = {}
    for tool_name, html_path in html_files.items():
        print(f"⏳ Đang xử lý {tool_name}...")
        report_contents[tool_name] = extract_report_content(html_path)

    # Prompt tổng hợp
    reports_text = "\n".join([f"=== {tool.upper()} ===\n{content}\n" for tool, content in report_contents.items()])
    prompt = f"Phân tích và tổng hợp các báo cáo bảo mật sau:\n{reports_text}"

    # Gọi LLM
    print("\n🤖 Đang gửi request tới LLM...")
    orchestration_report = await _call_llm_async(prompt)

    # In và lưu kết quả
    print("\n📊 KẾT QUẢ:")
    print(orchestration_report)
    
    output_file = "/home/phamtu/Project/Web/multi_agent/orchestration_report_test.txt"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(orchestration_report)
    print(f"\n✅ Đã lưu vào: {output_file}")

if __name__ == "__main__":
    asyncio.run(main())