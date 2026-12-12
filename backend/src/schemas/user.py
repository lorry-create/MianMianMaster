from pydantic import BaseModel, EmailStr, ConfigDict, Field
from typing import Optional, List
from datetime import datetime


class PermissionBase(BaseModel):
    name: str
    description: Optional[str] = None


class Permission(PermissionBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None


class RoleCreate(RoleBase):
    permission_ids: List[int] = Field(default_factory=list)


class Role(RoleBase):
    id: int
    permissions: List[Permission] = Field(default_factory=list)
    model_config = ConfigDict(from_attributes=True)


class UserBase(BaseModel):
    username: str
    email: EmailStr
    name: Optional[str] = ""
    avatar: Optional[str] = ""
    skills: List[str] = Field(default_factory=list)
    major: Optional[str] = ""
    grade: Optional[str] = ""
    school: Optional[str] = ""
    phone: Optional[str] = ""
    bio: Optional[str] = ""
    is_active: bool = True


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    name: Optional[str] = ""
    avatar: Optional[str] = ""
    skills: List[str] = Field(default_factory=list)
    role_ids: List[int] = Field(default_factory=list)


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    avatar: Optional[str] = None
    skills: Optional[List[str]] = None
    major: Optional[str] = None
    grade: Optional[str] = None
    school: Optional[str] = None
    phone: Optional[str] = None
    bio: Optional[str] = None


class User(UserBase):
    id: int
    created_at: datetime
    roles: List[Role] = Field(default_factory=list)
    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None
