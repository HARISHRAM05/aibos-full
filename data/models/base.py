from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, String, DateTime
from sqlalchemy.sql import func
import uuid

class Base(DeclarativeBase):
    pass

def gen_uuid():
    return str(uuid.uuid4())
