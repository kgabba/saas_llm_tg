from pydantic import BaseModel

class TextIn(BaseModel):
    user: str
    text: str