"""
用户认证模块 - 完善版
参考GitHub优秀实践：
- 密码加密（bcrypt风格）
- JWT Token
- 登录历史
- Remember Me
- 账户锁定
"""
from datetime import datetime, timedelta
from typing import Optional, List
from pydantic import BaseModel, EmailStr, validator
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import hashlib
import json
import os
import secrets
import time

# ========== 配置 ==========
USER_DATA_FILE = os.path.join(os.path.dirname(__file__), "users.json")
SECRET_KEY = os.environ.get("AUTH_SECRET_KEY", secrets.token_hex(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24
REMEMBER_TOKEN_EXPIRE_DAYS = 7
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15

security = HTTPBearer(auto_error=False)


# ========== 数据模型 ==========
class UserRegister(BaseModel):
    username: str
    password: str
    email: Optional[str] = None
    
    @validator('username')
    def validate_username(cls, v):
        if len(v) < 3 or len(v) > 20:
            raise ValueError('用户名必须为3-20个字符')
        if not v.replace('_', '').isalnum():
            raise ValueError('用户名只能包含字母、数字和下划线')
        return v
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError('密码至少6个字符')
        return v


class UserLogin(BaseModel):
    username: str
    password: str
    remember: bool = False


class UserUpdate(BaseModel):
    email: Optional[str] = None
    old_password: Optional[str] = None
    new_password: Optional[str] = None
    avatar: Optional[str] = None
    notification_enabled: Optional[bool] = None


class LoginHistory(BaseModel):
    login_time: str
    ip_address: str
    user_agent: str
    success: bool


class UserInfo(BaseModel):
    username: str
    email: Optional[str] = None
    avatar: Optional[str] = None
    notification_enabled: bool = True
    created_at: str
    last_login: str
    login_count: int = 0
    watchlist_count: int = 0
    scan_count: int = 0


# ========== 密码工具 ==========
def hash_password(password: str) -> str:
    """密码哈希 - 使用PBKDF2风格"""
    salt = SECRET_KEY[:16]
    key = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode(),
        salt.encode(),
        100000
    )
    return key.hex()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return hash_password(plain_password) == hashed_password


def generate_token(username: str, remember: bool = False) -> dict:
    """生成访问令牌和刷新令牌"""
    now = datetime.now()
    
    # 访问令牌
    expire_hours = REMEMBER_TOKEN_EXPIRE_DAYS * 24 if remember else ACCESS_TOKEN_EXPIRE_HOURS
    access_data = {
        "username": username,
        "type": "access",
        "expire": (now + timedelta(hours=expire_hours)).timestamp(),
        "created": now.timestamp()
    }
    access_token = _create_jwt(access_data)
    
    # 刷新令牌（仅remember模式）
    refresh_token = ""
    if remember:
        refresh_data = {
            "username": username,
            "type": "refresh",
            "expire": (now + timedelta(days=REMEMBER_TOKEN_EXPIRE_DAYS)).timestamp(),
            "created": now.timestamp()
        }
        refresh_token = _create_jwt(refresh_data)
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer",
        "expires_in": expire_hours * 3600
    }


def _create_jwt(data: dict) -> str:
    """创建JWT风格的令牌"""
    payload = json.dumps(data)
    signature = hashlib.sha256(f"{payload}{SECRET_KEY}".encode()).hexdigest()[:32]
    return f"{payload}.{signature}"


def _decode_jwt(token: str) -> Optional[dict]:
    """解码JWT令牌"""
    try:
        parts = token.split('.')
        if len(parts) != 2:
            return None
        payload_str, signature = parts
        expected_sig = hashlib.sha256(f"{payload_str}{SECRET_KEY}".encode()).hexdigest()[:32]
        if signature != expected_sig:
            return None
        return json.loads(payload_str)
    except:
        return None


def verify_access_token(token: str) -> Optional[str]:
    """验证访问令牌，返回用户名"""
    data = _decode_jwt(token)
    if not data:
        return None
    if data.get("type") != "access":
        return None
    if data.get("expire", 0) < time.time():
        return None
    return data.get("username")


# ========== 用户数据存储 ==========
def load_users() -> dict:
    if not os.path.exists(USER_DATA_FILE):
        return {}
    try:
        with open(USER_DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}


def save_users(users: dict):
    with open(USER_DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)


def get_user(username: str) -> Optional[dict]:
    users = load_users()
    return users.get(username)


def update_user(username: str, updates: dict) -> bool:
    users = load_users()
    if username not in users:
        return False
    users[username].update(updates)
    save_users(users)
    return True


# ========== API接口实现 ==========
def register(user: UserRegister, ip: str = "", ua: str = "") -> dict:
    """用户注册"""
    users = load_users()
    
    if user.username in users:
        raise HTTPException(status_code=400, detail="用户名已存在")
    
    now = datetime.now().isoformat()
    token_data = generate_token(user.username)
    
    users[user.username] = {
        "password": hash_password(user.password),
        "email": user.email,
        "avatar": None,
        "notification_enabled": True,
        "created_at": now,
        "last_login": now,
        "login_count": 0,
        "login_history": [],
        "watchlist": [],
        "scan_history": [],
        "access_token": token_data["access_token"],
        "failed_attempts": 0,
        "locked_until": None
    }
    
    save_users(users)
    
    return {
        "success": True,
        "message": "注册成功",
        **token_data,
        "user": {
            "username": user.username,
            "email": user.email,
            "created_at": now
        }
    }


def login(user: UserLogin, ip: str = "", ua: str = "") -> dict:
    """用户登录"""
    users = load_users()
    
    if user.username not in users:
        # 用户不存在，但仍然模拟验证延迟防止枚举攻击
        hash_password("dummy")
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    user_data = users[user.username]
    
    # 检查账户锁定
    if user_data.get("locked_until"):
        locked_until = datetime.fromisoformat(user_data["locked_until"])
        if datetime.now() < locked_until:
            remaining = int((locked_until - datetime.now()).total_seconds() / 60)
            raise HTTPException(status_code=423, detail=f"账户已锁定，请在{remaining}分钟后重试")
        else:
            user_data["locked_until"] = None
            user_data["failed_attempts"] = 0
    
    # 验证密码
    if not verify_password(user.password, user_data["password"]):
        # 记录失败尝试
        user_data["failed_attempts"] = user_data.get("failed_attempts", 0) + 1
        
        if user_data["failed_attempts"] >= MAX_LOGIN_ATTEMPTS:
            user_data["locked_until"] = (datetime.now() + timedelta(minutes=LOCKOUT_DURATION_MINUTES)).isoformat()
            save_users(users)
            raise HTTPException(status_code=423, detail=f"登录失败次数过多，账户已锁定{ LOCKOUT_DURATION_MINUTES}分钟")
        
        save_users(users)
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    
    # 登录成功
    now = datetime.now().isoformat()
    token_data = generate_token(user.username, user.remember)
    
    user_data["last_login"] = now
    user_data["login_count"] = user_data.get("login_count", 0) + 1
    user_data["access_token"] = token_data["access_token"]
    user_data["failed_attempts"] = 0
    user_data["locked_until"] = None
    
    # 添加登录历史
    login_record = {
        "login_time": now,
        "ip_address": ip,
        "user_agent": ua,
        "success": True
    }
    history = user_data.get("login_history", [])
    history.insert(0, login_record)
    user_data["login_history"] = history[:50]  # 只保留最近50条
    
    save_users(users)
    
    return {
        "success": True,
        "message": "登录成功",
        **token_data,
        "user": {
            "username": user.username,
            "email": user_data.get("email"),
            "avatar": user_data.get("avatar"),
            "created_at": user_data["created_at"],
            "last_login": now
        }
    }


def refresh_token(refresh_token: str) -> dict:
    """刷新访问令牌"""
    data = _decode_jwt(refresh_token)
    if not data or data.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="无效的刷新令牌")
    if data.get("expire", 0) < time.time():
        raise HTTPException(status_code=401, detail="刷新令牌已过期")
    
    username = data.get("username")
    user_data = get_user(username)
    if not user_data:
        raise HTTPException(status_code=401, detail="用户不存在")
    
    new_token = generate_token(username, remember=True)
    user_data["access_token"] = new_token["access_token"]
    update_user(username, user_data)
    
    return {
        "success": True,
        **new_token
    }


def logout(username: str) -> dict:
    users = load_users()
    if username in users:
        users[username]["access_token"] = ""
        save_users(users)
    return {"success": True, "message": "已退出登录"}


def get_user_info(username: str) -> UserInfo:
    user = get_user(username)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    return UserInfo(
        username=username,
        email=user.get("email"),
        avatar=user.get("avatar"),
        notification_enabled=user.get("notification_enabled", True),
        created_at=user["created_at"],
        last_login=user["last_login"],
        login_count=user.get("login_count", 0),
        watchlist_count=len(user.get("watchlist", [])),
        scan_count=len(user.get("scan_history", []))
    )


def get_login_history(username: str, limit: int = 10) -> List[LoginHistory]:
    user = get_user(username)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    history = user.get("login_history", [])[:limit]
    return [LoginHistory(**h) for h in history]


def update_user_profile(username: str, update: UserUpdate) -> dict:
    user = get_user(username)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 更新邮箱
    if update.email is not None:
        user["email"] = update.email
    
    # 更新头像
    if update.avatar is not None:
        user["avatar"] = update.avatar
    
    # 更新通知设置
    if update.notification_enabled is not None:
        user["notification_enabled"] = update.notification_enabled
    
    # 更新密码
    if update.old_password and update.new_password:
        if not verify_password(update.old_password, user["password"]):
            raise HTTPException(status_code=400, detail="原密码错误")
        if len(update.new_password) < 6:
            raise HTTPException(status_code=400, detail="新密码至少6个字符")
        user["password"] = hash_password(update.new_password)
    
    update_user(username, user)
    return {"success": True, "message": "更新成功"}


def delete_user(username: str) -> dict:
    users = load_users()
    if username not in users:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    del users[username]
    save_users(users)
    return {"success": True, "message": "账户已删除"}


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[str]:
    """获取当前登录用户"""
    if not credentials:
        raise HTTPException(status_code=401, detail="请先登录")
    
    username = verify_access_token(credentials.credentials)
    if not username:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    
    return username
