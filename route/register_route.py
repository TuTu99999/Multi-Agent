from sql.insert_new_user import insert_user
from sql.is_exist_account import check_exist_account
import bcrypt

import uuid

def hash_password(pwd: str) -> str:
    pwd_bytes = pwd.encode('utf-8')

    salt = bcrypt.gensalt()

    encode_pwd = bcrypt.hashpw(pwd_bytes, salt)

    return encode_pwd

async def register_route(account: str, pwd: str) -> str:
    try:
        if(check_exist_account(account=account)):
            return "tai khoan da ton tai"

        id = str(uuid.uuid4())[:8]

        insert_user(id, account=account, password=hash_password(pwd))

        return "dang ky tai khoan thanh cong"

    except Exception as err:
        print(err)