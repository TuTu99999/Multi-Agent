import re

def remove_ansi(text):
    # 1. Xóa các chuỗi thoát ANSI (Mã màu, định dạng)
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-]|\[[0-?]*[ -/]*[@-~])')
    cleaned_text = ansi_escape.sub('', text)
    
    # 2. Xóa tất cả các ký tự KHÔNG PHẢI (Chữ cái, số, khoảng trắng, hoặc dấu xuống dòng)
    # Bao gồm dấu [ ] : - | ► và tất cả các ký tự đặc biệt khác.
    # [^a-zA-Z0-9\s]  -> Mọi thứ KHÔNG PHẢI là chữ, số, hoặc khoảng trắng (\s bao gồm \n)
    cleaned_text = re.sub(r'[^a-zA-Z0-9\s]+', ' ', cleaned_text)
    
    # 3. Lọc bỏ các dòng chỉ chứa khoảng trắng và các dòng trống, sau đó nối lại
    lines = cleaned_text.splitlines()
    non_empty_lines = [line.strip() for line in lines if line.strip()]
    
    if not non_empty_lines:
        return None
        
    # Chuẩn hóa khoảng trắng: Thay thế nhiều khoảng trắng thành một khoảng trắng duy nhất
    final_text = ' '.join(non_empty_lines)
    final_text = re.sub(r'\s+', ' ', final_text).strip()
    
    return final_text