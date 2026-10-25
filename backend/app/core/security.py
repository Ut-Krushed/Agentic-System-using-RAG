from datetime import UTC, datetime, timedelta
from dataclasses import dataclass
import sqlite3
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from app.core.config import get_settings
password_hash = PasswordHash.recommended(); oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")
@dataclass(frozen=True)
class UserContext: tenant_id: str; user_id: str; roles: frozenset[str]
def _connection() -> sqlite3.Connection:
    con = sqlite3.connect(get_settings().database_path); con.row_factory = sqlite3.Row; return con
def initialize_users() -> None:
    settings = get_settings(); settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    with _connection() as con: con.execute('CREATE TABLE IF NOT EXISTS users (user_id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, tenant_id TEXT NOT NULL, roles TEXT NOT NULL, disabled INTEGER NOT NULL DEFAULT 0)')
    if settings.bootstrap_admin_email and settings.bootstrap_admin_password:
        with _connection() as con:
            existing = con.execute('SELECT user_id FROM users WHERE email=?',(settings.bootstrap_admin_email.lower(),)).fetchone()
            if not existing: con.execute('INSERT INTO users VALUES (?, ?, ?, ?, ?, 0)', (settings.bootstrap_admin_email.lower(), settings.bootstrap_admin_email.lower(), password_hash.hash(settings.bootstrap_admin_password), settings.bootstrap_admin_tenant_id, 'admin,employee'))
def authenticate(email: str, password: str) -> UserContext | None:
    with _connection() as con: row = con.execute('SELECT * FROM users WHERE email=?',(email.lower(),)).fetchone()
    if not row or row['disabled'] or not password_hash.verify(password, row['password_hash']): return None
    return UserContext(row['tenant_id'], row['user_id'], frozenset(row['roles'].split(',')))
def create_token(user: UserContext) -> str:
    s=get_settings(); now=datetime.now(UTC); return jwt.encode({'sub':user.user_id,'tenant_id':user.tenant_id,'roles':sorted(user.roles),'iat':now,'exp':now+timedelta(minutes=s.access_token_expire_minutes)},s.jwt_secret_key,algorithm=s.jwt_algorithm)
async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserContext:
    s=get_settings()
    try: claims=jwt.decode(token,s.jwt_secret_key,algorithms=[s.jwt_algorithm]); user_id=claims.get('sub'); tenant_id=claims.get('tenant_id'); roles=claims.get('roles')
    except InvalidTokenError as exc: raise HTTPException(status_code=401,detail='Could not validate credentials',headers={'WWW-Authenticate':'Bearer'}) from exc
    if not isinstance(user_id,str) or not isinstance(tenant_id,str) or not isinstance(roles,list): raise HTTPException(status_code=401,detail='Could not validate credentials',headers={'WWW-Authenticate':'Bearer'})
    return UserContext(tenant_id,user_id,frozenset(str(role) for role in roles))
async def require_admin(user: UserContext = Depends(get_current_user)) -> UserContext:
    if 'admin' not in user.roles: raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='Administrator role required.')
    return user
