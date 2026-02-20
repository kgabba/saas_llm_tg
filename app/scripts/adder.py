from fastapi import APIRouter, UploadFile, File, Depends
from llm.deps import chunk_and_embed_file
from db.deps import conn_to_db

router_adder = APIRouter(prefix='/adder')

@router_adder.post("/add")
async def add(file: UploadFile = File(...), conn = Depends(conn_to_db)):
    """
    Принимаем файл → извлекаем текст → режем → считаем эмбеддинги → пишем в БД
    """

    file_bytes = await file.read()

    count = chunk_and_embed_file(
        file_bytes=file_bytes,
        filename=file.filename,
        conn=conn
    )

    return {"added_chunks": count}


