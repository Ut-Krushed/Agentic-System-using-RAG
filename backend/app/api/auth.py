from fastapi import APIRouter, Depends, HTTPException, status
from app.core.security import UserContext, authenticate, create_token, get_current_user
from app.schemas.auth import LoginRequest, MeResponse, TokenResponse
router=APIRouter(prefix='/api/v1/auth',tags=['auth'])
@router.post('/login',response_model=TokenResponse)
def login(request: LoginRequest) -> TokenResponse:
    user=authenticate(request.email,request.password)
    if not user: raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail='Incorrect email or password',headers={'WWW-Authenticate':'Bearer'})
    return TokenResponse(access_token=create_token(user))
@router.get('/me',response_model=MeResponse)
def me(user: UserContext=Depends(get_current_user)) -> MeResponse: return MeResponse(user_id=user.user_id,tenant_id=user.tenant_id,roles=sorted(user.roles))
