from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from app.routes.persons import router as persons_router

app = FastAPI()

app.include_router(persons_router)

# Serve static folder
app.mount("/static", StaticFiles(directory="app/static"), name="static")


# Serve HTML dashboard
@app.get("/", response_class=HTMLResponse)
def dashboard():
    with open("app/static/index.html") as f:
        return f.read()