from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class NewsArticleBase(BaseModel):
    title: str = Field(..., max_length=500)
    description: Optional[str] = ""
    content: Optional[str] = ""
    url: str
    link: Optional[str] = ""
    urlToImage: Optional[str] = ""
    publishedAt: str
    country: Optional[str] = ""
    source: Optional[str] = ""


class NewsArticle(NewsArticleBase):
    id: str
    created_at: Optional[datetime] = None
    is_active: bool = True


class AddEmailBase(BaseModel):
    email: EmailStr


class AddEmail(AddEmailBase):
    id: str
    subscribed_at: Optional[datetime] = None
    is_active: bool = True


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)


class HealthCheck(BaseModel):
    status: str
    message: str


class AddEmail(AddEmailBase):
    id: int
    subscribed_at: Optional[datetime] = None
    is_active: bool = True

    class Config:
        from_attributes = True


class CrisisLocationBase(BaseModel):
    country: str = Field(..., max_length=100)
    latitude: Optional[str] = None
    longitude: Optional[str] = None
    crisis_type: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    donation_link: Optional[str] = None

    class Config:
        from_attributes = True


class CrisisLocation(CrisisLocationBase):
    id: int
    last_updated: Optional[datetime] = None
    is_active: bool = True

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)


class HealthCheck(BaseModel):
    status: str
    database: str
    news_api: str
    message: str
