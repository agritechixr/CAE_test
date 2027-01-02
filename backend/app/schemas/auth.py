from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.auth.validation import normalize_email, normalize_name, normalize_phone, validate_password


# What a new student says they prepare for (optional at signup).
PREPARING = ("GATE", "ICAR", "STATE_PCS", "PSU", "OTHER")
Preparing = Literal["GATE", "ICAR", "STATE_PCS", "PSU", "OTHER"]


class SignupIn(BaseModel):
    name: str = Field(max_length=200)
    email: str = Field(max_length=320)
    phone: str = Field(max_length=20)
    password: str = Field(max_length=128)
    preparing: Preparing | None = None

    @field_validator("preparing", mode="before")
    @classmethod
    def _preparing(cls, v):
        return v or None  # "" from the form: not chosen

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


class EmailCorrectIn(OtpRequestIn):
    """A mistyped sign-up email: the account (by email or mobile number), its password and the right address."""
    password: str = Field(max_length=128)
    new_email: str = Field(max_length=320)

    @field_validator("new_email")
    @classmethod
    def _new_email(cls, v: str) -> str:
        return normalize_email(v)


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    role: str
    email_verified: bool
    phone_verified: bool
    exam_codes: list[str] = []
    primary_exam: str | None = None
    home_path: str | None = None
    home_label: str | None = None
    created_at: str = ""
    preparing: str | None = None


class GoogleLoginIn(BaseModel):
    credential: str = Field(min_length=20, max_length=5000, description="The ID token from the Google button")
    phone: str | None = Field(default=None, max_length=20)  # asked once, for a new account
    preparing: Preparing | None = None  # optional, asked with the phone

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str | None) -> str | None:
        return normalize_phone(v) if v else None

    @field_validator("preparing", mode="before")
    @classmethod
    def _preparing(cls, v):
        return v or None


class GoogleLoginOut(BaseModel):
    user: UserOut | None = None
    # A new student: nothing is saved yet; send the same credential again with the mobile number.
    needs_phone: bool = False
    name: str = ""
    email: str = ""


class SignupOut(BaseModel):
    user: UserOut
    message: str


class OtpRequestOut(BaseModel):
    message: str
    channel: str
    destination: str
    expires_in_seconds: int
    resend_after_seconds: int
    can_correct_email: bool = False  # a new account that never entered a code: the email may be mistyped
    # Present only in development with console delivery, so the flow can be tested without SMS/email.
    dev_otp: str | None = None


Contact = Literal["email", "phone"]


class PasswordResetIn(OtpVerifyIn):
    new_password: str = Field(max_length=128)

    @field_validator("new_password")
    @classmethod
    def _new_password(cls, v: str) -> str:
        return validate_password(v)


class ProfileUpdateIn(BaseModel):
    name: str = Field(max_length=200)

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        return normalize_name(v)


class PasswordChangeIn(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(max_length=128)

    @field_validator("new_password")
    @classmethod
    def _new_password(cls, v: str) -> str:
        return validate_password(v)


class ContactChangeRequestIn(BaseModel):
    kind: Contact
    value: str = Field(max_length=320)
    current_password: str = Field(max_length=128)

    @model_validator(mode="after")
    def _normalise(self) -> "ContactChangeRequestIn":
        self.value = normalize_email(self.value) if self.kind == "email" else normalize_phone(self.value)
        return self


class ContactOtpIn(BaseModel):
    kind: Contact
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class VerifyRequestIn(BaseModel):
    kind: Contact


class ExamSelectionIn(BaseModel):
    exam_codes: list[str] = Field(max_length=10)
    primary_exam: str | None = None

    @model_validator(mode="after")
    def _check(self) -> "ExamSelectionIn":
        self.exam_codes = list(dict.fromkeys(c.strip().upper() for c in self.exam_codes if c.strip()))
        if self.primary_exam:
            self.primary_exam = self.primary_exam.strip().upper()
            if self.primary_exam not in self.exam_codes:
                raise ValueError("The main examination must be one of the selected examinations.")
        elif self.exam_codes:
            self.primary_exam = self.exam_codes[0]
        return self


class HomePaperIn(BaseModel):
    """The paper page a student keeps as theirs: a path on this site, never an outside link."""
    path: str = Field(max_length=120, pattern=r"^/exams/[A-Z0-9_]{2,40}(/[a-z0-9-]{1,60}){0,2}$")
    label: str = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def _clean(self) -> "HomePaperIn":
        self.label = " ".join(self.label.split())
        if not self.label:
            raise ValueError("The paper needs a name.")
        return self


class SelectedExamOut(BaseModel):
    code: str
    name: str
    short_name: str
    category: str | None


class MyExamsOut(BaseModel):
    primary_exam: str | None
    examinations: list[SelectedExamOut]


class AdminUserOut(UserOut):
    is_active: bool
    last_login_at: str  # the last time a login code was typed in
    last_seen_at: str  # the last visit; a login lasts for weeks, so this is often later


class AdminUserUpdateIn(BaseModel):
    is_active: bool | None = None
    role: Literal["student", "tester", "admin"] | None = None
