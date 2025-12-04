from pydantic import BaseModel
from typing import Optional

class AtletaCreate(BaseModel):
    nome: str
    cpf: str
    categoria_id: int
    centro_treinamento_id: int

class AtletaUpdate(BaseModel):
    nome: Optional[str]
    cpf: Optional[str]
    categoria_id: Optional[int]
    centro_treinamento_id: Optional[int]

# Schema de saída customizado para GET ALL
class AtletaOut(BaseModel):
    nome: str
    centro_treinamento: Optional[str] = None
    categoria: Optional[str] = None

    class Config:
        orm_mode = True
