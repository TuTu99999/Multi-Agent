import os
from pathlib import Path

def get_filename_without_extension(file_path):
    """
    Trả về tên file không bao gồm phần mở rộng cuối cùng.
    Ví dụ:
        'a.txt' -> 'a'
        'abc.def.txt' -> 'abc.def'
    """
    return Path(file_path).stem
