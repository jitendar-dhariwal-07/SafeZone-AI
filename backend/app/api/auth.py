from fastapi import APIRouter, Depends, HTTPException, status
from app.core.security import UserContext, create_access_token, get_current_user, verify_credentials
from app.schemas.schemas import LoginRequest, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    user = verify_credentials(payload.username, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_access_token(user)
    return TokenResponse(access_token=token, username=user.username, role=user.role)


@router.get("/me", response_model=UserContext)
def get_me(user: UserContext = Depends(get_current_user)):
    return user
