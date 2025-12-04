from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from workout_api.contrib.dependencies import get_session
from workout_api.atleta import models as atleta_models
from workout_api.atleta import schemas as atleta_schemas
from workout_api.categorias import models as categoria_models
from workout_api.centro_treinamento import models as centro_models

router = APIRouter()

@router.get('/', response_model=List[atleta_schemas.AtletaOut])
async def get_atletas(
    nome: Optional[str] = None,
    cpf: Optional[str] = None,
    limit: int = 10,
    offset: int = 0,
    session: AsyncSession = Depends(get_session)
):
    """
    Listar atletas com filtros opcionais: nome, cpf
    Paginação via limit/offset
    Retorna apenas: nome, centro_treinamento, categoria
    """
    # Monta a query base juntando as tabelas necessárias
    # Assumimos que AtletaModel tem as colunas: nome, cpf, categoria_id, centro_treinamento_id
    stmt = select(atleta_models.Atleta).outerjoin(
        categoria_models.Categoria, atleta_models.Atleta.categoria_id == categoria_models.Categoria.id
    ).outerjoin(
        centro_models.CentroTreinamento, atleta_models.Atleta.centro_treinamento_id == centro_models.CentroTreinamento.id
    )

    if nome:
        stmt = stmt.where(atleta_models.Atleta.nome.ilike(f"%{nome}%"))
    if cpf:
        stmt = stmt.where(atleta_models.Atleta.cpf == cpf)

    # Aplica limit e offset
    stmt = stmt.limit(limit).offset(offset)

    result = await session.execute(stmt)
    atletas = result.scalars().all()

    # Monta resposta customizada
    response = []
    for a in atletas:
        centro = None
        categoria = None
        # tenta obter nomes através das relações ou através de carregamento lazy
        try:
            centro = getattr(a, 'centro_treinamento', None)
            if centro is not None:
                centro = centro.nome if hasattr(centro, 'nome') else str(centro)
        except Exception:
            centro = None
        try:
            categoria_obj = getattr(a, 'categoria', None)
            if categoria_obj is not None:
                categoria = categoria_obj.nome if hasattr(categoria_obj, 'nome') else str(categoria_obj)
        except Exception:
            categoria = None

        response.append({
            "nome": getattr(a, "nome", None),
            "centro_treinamento": centro,
            "categoria": categoria
        })

    return response


@router.post('/', status_code=status.HTTP_201_CREATED)
async def create_atleta(atleta: atleta_schemas.AtletaCreate, session: AsyncSession = Depends(get_session)):
    novo = atleta_models.Atleta(
        nome=atleta.nome,
        cpf=atleta.cpf,
        categoria_id=atleta.categoria_id,
        centro_treinamento_id=atleta.centro_treinamento_id
    )
    session.add(novo)
    try:
        await session.commit()
        await session.refresh(novo)
    except IntegrityError:
        # Personaliza a mensagem conforme solicitado
        # Retorna status 303 com a mensagem pedida
        await session.rollback()
        raise HTTPException(status_code=303, detail=f"Já existe um atleta cadastrado com o cpf: {atleta.cpf}")
    return {"id": novo.id, "nome": novo.nome, "cpf": novo.cpf}
