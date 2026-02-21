from fastapi import APIRouter, UploadFile, File, Depends
from llm.deps import chunk_and_embed_file
from db.deps import conn_to_db, get_db_conn
from sqlalchemy.ext.asyncio import AsyncConnection

router_adder = APIRouter(prefix='/adder')

@router_adder.post("/add")
async def add(file: UploadFile = File(...), conn: AsyncConnection = Depends(get_db_conn)):  # ← типизация полезна
    try:
        file_bytes = await file.read()
        
        count = await chunk_and_embed_file(
            file_bytes=file_bytes,
            filename=file.filename,
            conn=conn
        )
        
        return {"added_chunks": count, "status": "ok"}
    except Exception as e:
        return {"error": str(e)}, 500   # ← чтобы бот не падал с ContentTypeError

