from sql.is_exist_account import check_exist_account
from sql.get_account import get_decode_pwd
import bcrypt

def check_pwd(encode_pwd: str, decode_pwd: str):
    password_bytes = encode_pwd.encode("utf-8")

    hashed_password_bytes = decode_pwd.encode("utf-8")

    return bcrypt.checkpw(password_bytes, hashed_password_bytes)

async def login_check(account: str, pwd: str):
    if check_exist_account(account) == False:
        return "khong tim thay tai khoan"
    
    encode_pwd = get_decode_pwd(account)
    if check_pwd(pwd,encode_pwd) == False:
        return "sai mat khau"
    else:
        return "dang nhap thanh cong"