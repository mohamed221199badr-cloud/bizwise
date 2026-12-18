from fastapi import FastAPI

from routes import base, customer_files

app = FastAPI()
app.include_router(base.base_router)
app.include_router(customer_files.customer_files_router)
