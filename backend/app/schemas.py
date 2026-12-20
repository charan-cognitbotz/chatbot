from pydantic import BaseModel, Field

class UploadInit(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    size: int = Field(gt=0)
    file_hash: str | None = None

class UploadChunk(BaseModel):
    upload_id: str
    chunk_index: int = Field(ge=0)
    offset: int = Field(ge=0)
    data: str | None = None

class UploadComplete(BaseModel):
    upload_id: str

class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10000)
    document_ids: list[str] = []
    session_id: str | None = None

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=160)
    phone: str | None = Field(default=None, max_length=20)
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128)

class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=128)

class OtpRequest(BaseModel):
    challenge_id: str = Field(min_length=16, max_length=80)
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")

class ResendOtpRequest(BaseModel):
    challenge_id: str = Field(min_length=16, max_length=80)

class ForgotPasswordRequest(BaseModel):
    email: str | None = Field(default=None, min_length=5, max_length=160)
    identifier: str | None = Field(default=None, min_length=5, max_length=160)

class ResetPasswordRequest(BaseModel):
    reset_token: str = Field(min_length=20, max_length=120)
    password: str = Field(min_length=8, max_length=128)

class AdminCreateUserRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    role: str = "user"
    is_active: bool = True

class AdminUpdateUserRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    email: str | None = Field(default=None, min_length=5, max_length=160)
    role: str | None = None
    is_active: bool | None = None

def clean_doc(d: dict) -> dict:
    if "_id" in d: d["_id"] = str(d["_id"])
    return d
