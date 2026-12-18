from fastapi import FastAPI

from routes import base, customer_files, health

app = FastAPI()
app.include_router(base.base_router)
app.include_router(customer_files.customer_files_router)
app.include_router(health.health_router)
