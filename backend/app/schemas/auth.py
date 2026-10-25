from pydantic import BaseModel, EmailStr, Field
class LoginRequest(BaseModel): email: EmailStr; password: str = Field(min_length=8,max_length=256)
class TokenResponse(BaseModel): access_token: str; token_type: str = 'bearer'
class MeResponse(BaseModel): user_id: str; tenant_id: str; roles: list[str]
