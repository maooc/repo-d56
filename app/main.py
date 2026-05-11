from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.sql import func
from app.db.database import Base, engine, get_db
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Configuration Center", version="1.0.0")


class Config(Base):
    __tablename__ = "configs"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(255), unique=True, index=True)
    value = Column(Text)
    environment = Column(String(50), default="development")
    version = Column(Integer, default=1)
    is_encrypted = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ConfigCreate(BaseModel):
    key: str
    value: str
    environment: str = "development"
    is_encrypted: bool = False


class ConfigResponse(BaseModel):
    id: int
    key: str
    value: str
    environment: str
    version: int
    is_encrypted: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


@app.post("/api/configs", response_model=ConfigResponse, status_code=201)
def create_config(config: ConfigCreate, db=Depends(get_db)):
    db_config = Config(key=config.key, value=config.value, environment=config.environment, is_encrypted=config.is_encrypted)
    db.add(db_config)
    db.commit()
    db.refresh(db_config)
    return db_config


@app.get("/api/configs", response_model=List[ConfigResponse])
def list_configs(environment: Optional[str] = None, db=Depends(get_db)):
    query = db.query(Config)
    if environment:
        query = query.filter(Config.environment == environment)
    return query.all()


@app.get("/api/configs/{key}", response_model=ConfigResponse)
def get_config(key: str, environment: str = "development", db=Depends(get_db)):
    config = db.query(Config).filter(Config.key == key, Config.environment == environment).first()
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    return config


@app.put("/api/configs/{key}", response_model=ConfigResponse)
def update_config(key: str, config: ConfigCreate, db=Depends(get_db)):
    db_config = db.query(Config).filter(Config.key == key, Config.environment == config.environment).first()
    if not db_config:
        raise HTTPException(status_code=404, detail="Config not found")
    db_config.value = config.value
    db_config.version += 1
    db_config.is_encrypted = config.is_encrypted
    db.commit()
    db.refresh(db_config)
    return db_config


@app.delete("/api/configs/{key}", status_code=204)
def delete_config(key: str, environment: str = "development", db=Depends(get_db)):
    config = db.query(Config).filter(Config.key == key, Config.environment == environment).first()
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    db.delete(config)
    db.commit()


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/")
def root():
    return {"message": "Configuration Center is running"}


from app.db.database import get_db

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
