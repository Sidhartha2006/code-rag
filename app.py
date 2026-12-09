import uuid
import json
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
from auth import (
    USERS, hash_password, verify_password,
    create_token, get_current_user,
)
from retriever import get_retriever, _retriever_cache
from uploader import process_upload

app = FastAPI(title="Code RAG Service")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class QueryRequest(BaseModel):
    question: str


@app.get("/")
def root():
    return {"message": "Code RAG Service is running"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/v1/auth/register")
def register(req: RegisterRequest):
    if req.username in USERS:
        raise HTTPException(400, "User already exists")
    tenant_id = str(uuid.uuid4())[:8]
    USERS[req.username] = {
        "password": hash_password(req.password),
        "tenant": tenant_id,
    }
    return {"message": "registered", "tenant_id": tenant_id}


@app.post("/v1/auth/login")
def login(req: LoginRequest):
    u = USERS.get(req.username)
    if not u or not verify_password(req.password, u["password"]):
        raise HTTPException(401, "Invalid credentials")
    token = create_token(req.username, u["tenant"])
    return {"token": token, "tenant_id": u["tenant"]}


@app.post("/v1/upload")
async def upload_repo(
    file: UploadFile = File(...),
    user=Depends(get_current_user),
):
    tenant = user["tenant"]
    contents = await file.read()
    result = process_upload(tenant, contents)

    # Clear cache so next query loads the new chunks
    _retriever_cache.pop(tenant, None)

    return {
        "message": "uploaded and parsed",
        "tenant": tenant,
        "num_files": result["num_files"],
        "num_chunks": result["num_chunks"],
    }


@app.post("/query")
def query(req: QueryRequest, user=Depends(get_current_user)):
    retriever = get_retriever(user["tenant"])
    results = retriever.retrieve(req.question, top_k=3)
    answer = retriever.generate_answer(req.question, results)
    return {
        "user": user["username"],
        "tenant": user["tenant"],
        "question": req.question,
        "answer": answer,
        "sources": [
            {
                "file": r["file"],
                "name": r["name"],
                "start_line": r["start_line"],
                "end_line": r["end_line"],
            }
            for r in results
        ],
    }


@app.post("/query/stream")
def query_stream(req: QueryRequest, user=Depends(get_current_user)):
    retriever = get_retriever(user["tenant"])
    results = retriever.retrieve(req.question, top_k=3)

    def event_generator():
        metadata = {
            "user": user["username"],
            "tenant": user["tenant"],
            "question": req.question,
            "sources": [
                {"file": r["file"], "name": r["name"],
                 "start_line": r["start_line"], "end_line": r["end_line"]}
                for r in results
            ],
        }
        yield {"event": "metadata", "data": json.dumps(metadata)}
        for token in retriever.stream_answer(req.question, results):
            yield {"event": "token", "data": token}
        yield {"event": "done", "data": "[DONE]"}

    return EventSourceResponse(event_generator())
@app.get("/chat")
def chat_page():
    return FileResponse("static/index.html")

app.mount("/static", StaticFiles(directory="static"), name="static")