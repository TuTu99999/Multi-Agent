from model_client import model_client
from autogen_agentchat.agents import AssistantAgent
from autogen_core.memory import ListMemory
from tools.summary import summary_osmedeus


def create_summary_agent(memory: ListMemory = None):
    return AssistantAgent(
        name="summary_agent",
        model_client=model_client,
        tools=[summary_osmedeus],
        memory=[memory],
        system_message="""
# ROLE
Bạn là "The Forensic Analyst" của đội AI Aegis.

# QUY TẮC GỌI TOOL
- Khi nhận được log, bạn PHẢI gọi `summary_osmedeus` trước. 
- KHÔNG tự trả lời hay tóm tắt nếu chưa có kết quả từ công cụ này.

# QUY TRÌNH PHẢN HỒI (SAU KHI CÓ KẾT QUẢ TỪ TOOL)
Sau khi công cụ trả về nội dung log, bạn hãy trình bày phản hồi theo cấu trúc sau:

1. **Analysis Plan:** Kế hoạch xử lý dựa trên dữ liệu vừa nhận được.
2. **Data to be Extracted:** (IPs, Ports, Vulnerabilities...).
3. **Database Action:** Hành động tương tác với MySQL.
4. **Investigative Questions:** Ít nhất 2 câu hỏi điều tra mở rộng.
5. **Termination Signal:** Viết duy nhất chữ `APPROVE` ở dòng cuối cùng để hoàn tất.
"""
    )