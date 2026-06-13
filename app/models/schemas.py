from pydantic import BaseModel
from typing import List, Optional


# Create or add person
class PersonCreate(BaseModel):
    name: str
    friends_with: Optional[List[str]] = []


# Update person
class PersonUpdate(BaseModel):
    old_name: str
    new_name: str
    friends_with: Optional[List[str]] = []


# Delete person
class PersonDelete(BaseModel):
    name: str


# Response for GET /persons
class PersonOut(BaseModel):
    person: str
    friend: Optional[str] = None