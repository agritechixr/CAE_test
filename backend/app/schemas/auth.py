from pydantic import BaseModel, Field, field_validator

from app.auth.validation import normalize_email, normalize_name, normalize_phone, validate_password


class SignupIn(BaseModel):
    name: str = Field(max_length=200)
    email: str = Field(max_length=320)
    phone: str = Field(max_length=20)
    password: str = Field(max_length=128)

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        return normalize_name(v)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        return normalize_email(v)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("password")
    @classmethod
    def _password(cls, v: str) -> str:
        return validate_password(v)


class OtpRequestIn(BaseModel):
    identifier: str = Field(max_length=320, description="Registered email or mobile number")


class OtpVerifyIn(OtpRequestIn):
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    role: str
    email_verified: bool
    phone_verified: bool


class SignupOut(BaseModel):
    user: UserOut
    message: str


class OtpRequestOut(BaseModel):
    message: str
    channel: str
    destination: str
    expires_in_seconds: int
    resend_after_seconds: int
    # Present only in development with console delivery, so the flow can be tested without SMS/email.
    dev_otp: str | None = None
