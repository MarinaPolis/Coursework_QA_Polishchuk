from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase, scoped_session

DATABASE_URL = "sqlite:///./app.db"

engine = create_engine(
    DATABASE_URL, 
    
    connect_args={"check_same_thread": False} 
)


db_session = scoped_session(
    sessionmaker(
        autocommit=False, 
        autoflush=False, 
        bind=engine
    )
)


class Base(DeclarativeBase):
    pass


def init_db():
    
    import models
    Base.metadata.create_all(bind=engine)